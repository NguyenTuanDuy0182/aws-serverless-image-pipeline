from datetime import datetime, timezone
import json
import logging
import os
import posixpath
import time
import urllib.parse
import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

AWS_REGION = os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION", "us-east-1"))
SNS_TOPIC_ARN = os.environ["SNS_TOPIC_ARN"]
SUBJECT_PREFIX = os.environ.get("ALERT_SUBJECT_PREFIX", "[ImgProc DLQ Alert]")

sns = boto3.client("sns", region_name=AWS_REGION)


def extract_s3_info(s3_event: dict) -> tuple[str, str, int, str]:
    # Trích xuất thông tin bucket, key, dung lượng và thời điểm sự kiện từ payload S3
    records = s3_event.get("Records") or []
    if not records:
        return "unknown", "unknown", 0, ""

    first = records[0]
    s3_block = first.get("s3") or {}
    bucket = (s3_block.get("bucket") or {}).get("name", "unknown")
    obj = s3_block.get("object") or {}
    raw_key = obj.get("key", "unknown")
    key = urllib.parse.unquote_plus(raw_key) if raw_key != "unknown" else "unknown"
    size = int(obj.get("size", 0) or 0)
    event_time = first.get("eventTime", "")
    return bucket, key, size, event_time


def get_message_attr(attrs: dict, name: str, default: str = "") -> str:
    # Lấy giá trị stringValue từ SQS messageAttributes nếu có
    entry = attrs.get(name) or {}
    return entry.get("stringValue") or entry.get("StringValue") or default


def parse_dlq_record(sqs_record: dict) -> dict:
    # Hỗ trợ cả 2 định dạng payload: Lambda On-failure Destination và Legacy SQS DLQ
    raw_body = sqs_record.get("body", "{}")
    try:
        body = json.loads(raw_body)
    except json.JSONDecodeError:
        body = {"rawBody": raw_body}

    msg_attrs = sqs_record.get("messageAttributes") or {}
    sqs_attrs = sqs_record.get("attributes") or {}

    if isinstance(body, dict) and "requestPayload" in body:
        # Định dạng Lambda Asynchronous Invocation On-failure Destination
        req_ctx = body.get("requestContext") or {}
        resp_payload = body.get("responsePayload") or {}
        bucket, key, size, event_time = extract_s3_info(body.get("requestPayload") or {})
        source_type = "on_failure_destination"
        request_id = req_ctx.get("requestId", "unknown")
        function_arn = req_ctx.get("functionArn", "unknown")
        condition = req_ctx.get("condition", "RetriesExhausted")
        error_type = resp_payload.get("errorType", "UnhandledError")
        error_message = resp_payload.get("errorMessage", "Unknown error")
        failed_at = body.get("timestamp") or event_time or ""
    elif isinstance(body, dict) and "Records" in body:
        # Định dạng Legacy Lambda Dead-Letter Queue (payload gốc S3 + lỗi trong messageAttributes)
        bucket, key, size, event_time = extract_s3_info(body)
        source_type = "legacy_dlq"
        request_id = get_message_attr(msg_attrs, "RequestID", "unknown")
        function_arn = get_message_attr(msg_attrs, "FunctionArn", "imgproc-processor")
        condition = f"ErrorCode={get_message_attr(msg_attrs, 'ErrorCode', 'unknown')}"
        error_type = "LambdaExecutionError"
        error_message = get_message_attr(msg_attrs, "ErrorMessage", "See CloudWatch Logs for details")
        failed_at = event_time or ""
    else:
        source_type = "raw_message"
        bucket, key, size = "unknown", "unknown", 0
        request_id = sqs_record.get("messageId", "unknown")
        function_arn = "unknown"
        condition = "UnknownPayload"
        error_type = "UnknownError"
        error_message = raw_body[:500]
        failed_at = ""

    sent_ts_str = sqs_attrs.get("SentTimestamp", "")
    sent_ts_ms = int(sent_ts_str) if sent_ts_str.isdigit() else 0
    now_ms = int(time.time() * 1000)
    dlq_wait_ms = max(0, now_ms - sent_ts_ms) if sent_ts_ms > 0 else -1

    return {
        "sqs_message_id": sqs_record.get("messageId", "unknown"),
        "source_type": source_type,
        "bucket": bucket,
        "key": key,
        "size": size,
        "request_id": request_id,
        "function_arn": function_arn,
        "condition": condition,
        "error_type": error_type,
        "error_message": error_message,
        "failed_at": failed_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dlq_wait_ms": dlq_wait_ms,
    }


def build_sns_payload(info: dict) -> tuple[str, str]:
    # Tạo tiêu đề (giới hạn <= 100 ký tự theo quy định AWS SNS) và nội dung cảnh báo chi tiết
    filename = posixpath.basename(info["key"]) if info["key"] != "unknown" else info["sqs_message_id"]
    raw_subject = f"{SUBJECT_PREFIX} Failed object: {filename}"
    subject = raw_subject[:100]

    lines = [
        "Serverless Image Processing Pipeline - DLQ Failure Notification",
        "================================================================",
        f"Time (UTC)     : {info['failed_at']}",
        f"Source Type    : {info['source_type']}",
        f"Input Bucket   : {info['bucket']}",
        f"Object Key     : {info['key']}",
        f"File Size (B)  : {info['size']}",
        f"Error Type     : {info['error_type']}",
        f"Error Message  : {info['error_message']}",
        f"Condition      : {info['condition']}",
        f"Request ID     : {info['request_id']}",
        f"Function ARN   : {info['function_arn']}",
        f"SQS Message ID : {info['sqs_message_id']}",
        f"DLQ Wait (ms)  : {info['dlq_wait_ms']}",
    ]
    return subject, "\n".join(lines)


def lambda_handler(event, context):
    # Đọc từng message lỗi từ SQS imgproc-dlq, gửi cảnh báo lên SNS imgproc-alerts và báo partial failure nếu lỗi
    records = event.get("Records") or []
    batch_item_failures = []
    succeeded = 0
    total_wait_ms = []

    logger.info("DLQ_BATCH_RECEIVED | count=%d", len(records))

    for record in records:
        start_time = time.perf_counter()
        msg_id = record.get("messageId", "unknown")
        try:
            info = parse_dlq_record(record)
            subject, message = build_sns_payload(info)
            resp = sns.publish(
                TopicArn=SNS_TOPIC_ARN,
                Subject=subject,
                Message=message,
            )
            handle_time_ms = int((time.perf_counter() - start_time) * 1000)
            succeeded += 1
            if info["dlq_wait_ms"] >= 0:
                total_wait_ms.append(info["dlq_wait_ms"])

            logger.info(
                "DLQ_ALERT_SENT | sqs_message_id=%s | sns_message_id=%s | source=%s | "
                "bucket=%s | key=%s | error_type=%s | dlq_wait_ms=%d | handle_time_ms=%d",
                msg_id,
                resp.get("MessageId", "unknown"),
                info["source_type"],
                info["bucket"],
                info["key"],
                info["error_type"],
                info["dlq_wait_ms"],
                handle_time_ms,
            )
        except Exception as exc:
            logger.exception("DLQ_ALERT_FAILED | sqs_message_id=%s | reason=%s", msg_id, exc)
            batch_item_failures.append({"itemIdentifier": msg_id})

    avg_wait_ms = int(sum(total_wait_ms) / len(total_wait_ms)) if total_wait_ms else -1
    logger.info(
        "DLQ_BATCH_SUMMARY | total=%d | succeeded=%d | failed=%d | avg_dlq_wait_ms=%d",
        len(records), succeeded, len(batch_item_failures), avg_wait_ms,
    )

    return {"batchItemFailures": batch_item_failures}
