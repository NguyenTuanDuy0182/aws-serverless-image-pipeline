import base64
from decimal import Decimal
import json
import logging
import os
import posixpath
import re
import boto3
from botocore.config import Config

logger = logging.getLogger()
logger.setLevel(logging.INFO)

AWS_REGION = os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION", "us-east-1"))
INPUT_BUCKET = os.environ.get("INPUT_BUCKET", "imgproc-input-24110206")
OUTPUT_BUCKET = os.environ.get("OUTPUT_BUCKET", "imgproc-output-24110206")
DYNAMODB_TABLE = os.environ.get("DYNAMODB_TABLE", "ImageMetadata")
PRESIGNED_URL_TTL = int(os.environ.get("PRESIGNED_URL_TTL", "3600"))
UPLOAD_URL_TTL = int(os.environ.get("UPLOAD_URL_TTL", "300"))
CORS_ALLOW_ORIGIN = os.environ.get("CORS_ALLOW_ORIGIN", "*")
ENABLE_APP_CORS = os.environ.get("ENABLE_APP_CORS", "true").lower() == "true"
DEFAULT_LIMIT = 60
MAX_LIMIT = 200
SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")

s3 = boto3.client("s3", region_name=AWS_REGION, config=Config(signature_version="s3v4"))
dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
metadata_table = dynamodb.Table(DYNAMODB_TABLE)


def to_json_safe(value):
    # Chuyển Decimal từ DynamoDB sang int hoặc float để json.dumps không bị lỗi
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    if isinstance(value, dict):
        return {k: to_json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [to_json_safe(v) for v in value]
    return value


def build_headers() -> dict:
    # Tạo HTTP headers chuẩn JSON và kèm CORS (hỗ trợ GET, POST upload, OPTIONS preflight)
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Cache-Control": "no-store",
    }
    if ENABLE_APP_CORS:
        headers["Access-Control-Allow-Origin"] = CORS_ALLOW_ORIGIN
        headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
        headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    return headers


def get_http_method(event: dict) -> str:
    # Hỗ trợ cả Lambda Function URL / HTTP API v2 và API Gateway REST API v1
    req_ctx = event.get("requestContext") or {}
    http_block = req_ctx.get("http") or {}
    if http_block.get("method"):
        return str(http_block["method"]).upper()
    if event.get("httpMethod"):
        return str(event["httpMethod"]).upper()
    return "GET"


def parse_json_body(event: dict) -> dict:
    # Giải mã body JSON của request POST (hỗ trợ cả trường hợp isBase64Encoded)
    raw = (event or {}).get("body") or "{}"
    if (event or {}).get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8")
    if isinstance(raw, dict):
        return raw
    return json.loads(raw)


def sanitize_filename(filename: str) -> str:
    # Chuẩn hóa tên file an toàn, tránh path traversal khi ghi vào prefix uploads/
    base = posixpath.basename(str(filename or "").replace("\\", "/")).strip()
    cleaned = SAFE_NAME_RE.sub("_", base).strip("._")
    if not cleaned:
        raise ValueError("Invalid or empty filename")
    return cleaned


def handle_upload_post(event: dict) -> dict:
    # Xử lý POST upload trực tiếp (base64 <= 4MB) hoặc cấp Presigned PUT URL cho file lớn hơn
    body = parse_json_body(event)
    action = str(body.get("action") or "upload").strip().lower()
    safe_name = sanitize_filename(body.get("filename", ""))
    content_type = str(body.get("content_type") or "application/octet-stream").split(";")[0].strip().lower()
    s3_key = f"uploads/{safe_name}"

    if action == "presign":
        upload_url = s3.generate_presigned_url(
            "put_object",
            Params={"Bucket": INPUT_BUCKET, "Key": s3_key, "ContentType": content_type},
            ExpiresIn=UPLOAD_URL_TTL,
        )
        logger.info("UPLOAD_PRESIGN_OK | bucket=%s | key=%s | content_type=%s", INPUT_BUCKET, s3_key, content_type)
        return {
            "statusCode": 200,
            "headers": build_headers(),
            "body": json.dumps({
                "mode": "presign",
                "bucket": INPUT_BUCKET,
                "key": s3_key,
                "content_type": content_type,
                "upload_url": upload_url,
                "expires_in": UPLOAD_URL_TTL,
            }),
        }

    data_b64 = body.get("data_base64")
    if not data_b64:
        return {
            "statusCode": 400,
            "headers": build_headers(),
            "body": json.dumps({"error": "Missing data_base64 for direct upload"}),
        }

    raw_bytes = base64.b64decode(data_b64)
    s3.put_object(
        Bucket=INPUT_BUCKET,
        Key=s3_key,
        Body=raw_bytes,
        ContentType=content_type,
    )
    logger.info(
        "UPLOAD_DIRECT_OK | bucket=%s | key=%s | content_type=%s | size=%d",
        INPUT_BUCKET, s3_key, content_type, len(raw_bytes),
    )
    return {
        "statusCode": 201,
        "headers": build_headers(),
        "body": json.dumps({
            "mode": "direct",
            "bucket": INPUT_BUCKET,
            "key": s3_key,
            "size_bytes": len(raw_bytes),
            "content_type": content_type,
            "message": "Uploaded to S3 Input Bucket; Lambda processor triggered",
        }),
    }


def scan_all_metadata() -> list[dict]:
    # Quét toàn bộ bảng ImageMetadata (xử lý phân trang LastEvaluatedKey)
    items = []
    scan_kwargs = {}
    while True:
        resp = metadata_table.scan(**scan_kwargs)
        items.extend(resp.get("Items") or [])
        last_key = resp.get("LastEvaluatedKey")
        if not last_key:
            break
        scan_kwargs["ExclusiveStartKey"] = last_key
    return [to_json_safe(item) for item in items]


def attach_presigned_urls(item: dict) -> dict:
    # Sinh S3 Presigned URL cho 3 kích thước small/medium/large mà không cần mở public Output Bucket
    thumbnails = item.get("thumbnails") or {}
    urls = {}
    if item.get("status") == "SUCCESS" and isinstance(thumbnails, dict):
        for size_name in ("small", "medium", "large"):
            s3_key = thumbnails.get(size_name)
            if s3_key:
                urls[size_name] = s3.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": OUTPUT_BUCKET, "Key": s3_key},
                    ExpiresIn=PRESIGNED_URL_TTL,
                )
    return {**item, "thumbnail_urls": urls}


def compute_summary(all_items: list[dict]) -> dict:
    # Tính thống kê tổng quan cho phần KPI trên giao diện Gallery
    success_items = [i for i in all_items if i.get("status") == "SUCCESS"]
    rejected_count = sum(1 for i in all_items if i.get("status") == "REJECTED")
    failed_count = sum(1 for i in all_items if i.get("status") == "FAILED")
    proc_times = [
        float(i["processing_time_ms"])
        for i in success_items
        if isinstance(i.get("processing_time_ms"), (int, float))
    ]
    avg_ms = round(sum(proc_times) / len(proc_times), 1) if proc_times else 0.0

    return {
        "total": len(all_items),
        "success": len(success_items),
        "rejected": rejected_count,
        "failed": failed_count,
        "avg_processing_time_ms": avg_ms,
    }


def lambda_handler(event, context):
    method = get_http_method(event or {})
    if method == "OPTIONS":
        return {"statusCode": 204, "headers": build_headers(), "body": ""}

    if method == "POST":
        try:
            return handle_upload_post(event or {})
        except ValueError as err:
            return {
                "statusCode": 400,
                "headers": build_headers(),
                "body": json.dumps({"error": str(err)}),
            }
        except Exception as exc:
            logger.exception("UPLOAD_API_ERROR | reason=%s", exc)
            return {
                "statusCode": 500,
                "headers": build_headers(),
                "body": json.dumps({"error": "Upload failed", "detail": str(exc)}),
            }

    if method != "GET":
        return {
            "statusCode": 405,
            "headers": build_headers(),
            "body": json.dumps({"error": f"Method {method} not allowed"}),
        }

    try:
        params = (event or {}).get("queryStringParameters") or {}
        status_filter = (params.get("status") or "ALL").strip().upper()
        search_query = (params.get("q") or "").strip().lower()
        try:
            limit = int(params.get("limit", DEFAULT_LIMIT))
        except (TypeError, ValueError):
            limit = DEFAULT_LIMIT
        limit = max(1, min(limit, MAX_LIMIT))

        all_items = scan_all_metadata()
        # Sắp xếp mới nhất lên trước theo created_at ISO-8601 UTC
        all_items.sort(key=lambda x: str(x.get("created_at") or ""), reverse=True)
        summary = compute_summary(all_items)

        filtered = all_items
        if status_filter in ("SUCCESS", "REJECTED", "FAILED"):
            filtered = [i for i in filtered if i.get("status") == status_filter]
        if search_query:
            filtered = [
                i for i in filtered
                if search_query in str(i.get("original_key", "")).lower()
                or search_query in str(i.get("image_id", "")).lower()
            ]

        page_items = [attach_presigned_urls(item) for item in filtered[:limit]]
        logger.info(
            "GALLERY_API_OK | total=%d | matched=%d | returned=%d | status_filter=%s",
            len(all_items), len(filtered), len(page_items), status_filter,
        )

        payload = {
            "input_bucket": INPUT_BUCKET,
            "bucket": OUTPUT_BUCKET,
            "table": DYNAMODB_TABLE,
            "presigned_ttl_sec": PRESIGNED_URL_TTL,
            "summary": summary,
            "matched_count": len(filtered),
            "returned_count": len(page_items),
            "items": page_items,
        }
        return {
            "statusCode": 200,
            "headers": build_headers(),
            "body": json.dumps(payload, ensure_ascii=False),
        }
    except Exception as exc:
        logger.exception("GALLERY_API_ERROR | reason=%s", exc)
        return {
            "statusCode": 500,
            "headers": build_headers(),
            "body": json.dumps({"error": "Failed to load gallery metadata", "detail": str(exc)}),
        }
