from datetime import datetime, timezone
import hashlib
import json
import logging
import os
import posixpath
import time
import urllib.parse
import boto3

from image_utils import process_and_upload_thumbnails
from validator import validate_object

logger = logging.getLogger()
logger.setLevel(logging.INFO)

AWS_REGION = os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION", "us-east-1"))
OUTPUT_BUCKET = os.environ["OUTPUT_BUCKET"]
DYNAMODB_TABLE = os.environ.get("DYNAMODB_TABLE", "ImageMetadata")
MAX_SIZE_BYTES = int(os.environ.get("MAX_SIZE_BYTES", str(5 * 1024 * 1024)))
WATERMARK_TEXT = os.environ.get("WATERMARK_TEXT", "ServerlessPipeline")

s3 = boto3.client("s3", region_name=AWS_REGION)
dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
metadata_table = dynamodb.Table(DYNAMODB_TABLE)


def build_image_id(bucket: str, key: str, etag: str) -> str:
    # Sinh image_id ổn định theo object + eTag để tránh trùng bản ghi khi Lambda retry
    stem = posixpath.splitext(posixpath.basename(key))[0] or "object"
    clean_etag = (etag or "").strip('"')
    if clean_etag:
        return f"{stem}-{clean_etag[:8]}"
    digest = hashlib.sha256(f"{bucket}/{key}".encode("utf-8")).hexdigest()[:8]
    return f"{stem}-{digest}"


def save_metadata(
    *,
    image_id: str,
    original_key: str,
    content_type: str,
    file_size_bytes: int,
    status: str,
    thumbnails: dict,
    processing_time_ms: int,
    error_message: str = "",
) -> None:
    # Ghi metadata kết quả xử lý vào bảng DynamoDB ImageMetadata
    item = {
        "image_id": image_id,
        "original_key": original_key,
        "content_type": content_type,
        "file_size_bytes": int(file_size_bytes),
        "status": status,
        "thumbnails": thumbnails,
        "processing_time_ms": int(processing_time_ms),
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "error_message": error_message,
    }
    metadata_table.put_item(Item=item)


def safe_save_error_metadata(
    *,
    image_id: str,
    original_key: str,
    meta: dict,
    status: str,
    processing_time_ms: int,
    error_message: str,
) -> None:
    # Ghi trạng thái REJECTED/FAILED vào DynamoDB nhưng không che khuất exception gốc
    try:
        save_metadata(
            image_id=image_id,
            original_key=original_key,
            content_type=meta.get("content_type", "unknown"),
            file_size_bytes=meta.get("file_size_bytes", 0),
            status=status,
            thumbnails={},
            processing_time_ms=processing_time_ms,
            error_message=error_message,
        )
    except Exception as db_err:
        logger.error(
            "DYNAMODB_WRITE_FAILED | image_id=%s | key=%s | reason=%s",
            image_id, original_key, db_err,
        )


def lambda_handler(event, context):
    logger.info("Received event: %s", json.dumps(event))

    processed = []
    for record in event.get("Records", []):
        start_time = time.perf_counter()
        bucket = record["s3"]["bucket"]["name"]
        s3_obj = record["s3"]["object"]
        key = urllib.parse.unquote_plus(s3_obj["key"])
        etag = s3_obj.get("eTag", "")
        image_id = build_image_id(bucket, key, etag)
        meta = {
            "content_type": "unknown",
            "file_size_bytes": int(s3_obj.get("size", 0)),
        }

        logger.info("EVENT_RECEIVED | image_id=%s | bucket=%s | key=%s", image_id, bucket, key)

        try:
            raw_bytes, content_type, file_size, pil_format = validate_object(
                s3,
                bucket,
                key,
                OUTPUT_BUCKET,
                MAX_SIZE_BYTES,
                meta,
            )
            thumbnails = process_and_upload_thumbnails(
                s3,
                raw_bytes,
                key,
                pil_format,
                content_type,
                OUTPUT_BUCKET,
                WATERMARK_TEXT,
            )
            elapsed_ms = int((time.perf_counter() - start_time) * 1000)

            save_metadata(
                image_id=image_id,
                original_key=key,
                content_type=content_type,
                file_size_bytes=file_size,
                status="SUCCESS",
                thumbnails=thumbnails,
                processing_time_ms=elapsed_ms,
                error_message="",
            )
            logger.info(
                "PROCESSING_SUCCESS | image_id=%s | key=%s | content_type=%s | size=%d | "
                "processing_time_ms=%d | thumbnails=%s",
                image_id, key, content_type, file_size, elapsed_ms, json.dumps(thumbnails),
            )
            processed.append({"image_id": image_id, "thumbnails": thumbnails})
        except ValueError as err:
            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            logger.error(
                "VALIDATION_REJECTED | image_id=%s | key=%s | content_type=%s | size=%d | reason=%s",
                image_id, key, meta["content_type"], meta["file_size_bytes"], err,
            )
            safe_save_error_metadata(
                image_id=image_id,
                original_key=key,
                meta=meta,
                status="REJECTED",
                processing_time_ms=elapsed_ms,
                error_message=str(err),
            )
            # Bắt buộc re-raise ValueError để Lambda đánh dấu lỗi thật và đẩy event sang imgproc-dlq
            raise
        except Exception as err:
            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            logger.exception(
                "PROCESSING_FAILED | image_id=%s | key=%s | reason=%s",
                image_id, key, err,
            )
            safe_save_error_metadata(
                image_id=image_id,
                original_key=key,
                meta=meta,
                status="FAILED",
                processing_time_ms=elapsed_ms,
                error_message=str(err),
            )
            raise

    return {
        "statusCode": 200,
        "body": json.dumps({"message": "Thumbnails generated", "processed": processed}),
    }
