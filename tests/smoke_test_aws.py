import argparse
from datetime import datetime, timezone
import hashlib
import json
import mimetypes
from pathlib import Path
import sys
import time
import urllib.request

DEFAULT_REGION = "us-east-1"
SAMPLES_DIR = Path(__file__).resolve().parent / "samples"


def resolve_targets(args, cfn_client) -> dict:
    # Lấy tên tài nguyên từ CloudFormation Stack Outputs nếu truyền --stack-name
    targets = {
        "input_bucket": args.input_bucket,
        "output_bucket": args.output_bucket,
        "table": args.table,
        "gallery_url": args.gallery_url,
    }
    if args.stack_name:
        resp = cfn_client.describe_stacks(StackName=args.stack_name)
        outputs = {o["OutputKey"]: o["OutputValue"] for o in resp["Stacks"][0].get("Outputs", [])}
        targets["input_bucket"] = targets["input_bucket"] or outputs.get("InputBucketName")
        targets["output_bucket"] = targets["output_bucket"] or outputs.get("OutputBucketName")
        targets["table"] = targets["table"] or outputs.get("DynamoDBTableName")
        targets["gallery_url"] = targets["gallery_url"] or outputs.get("GalleryApiEndpoint", "")

    missing = [k for k in ("input_bucket", "output_bucket", "table") if not targets.get(k)]
    if missing:
        raise SystemExit(f"Thieu tham so muc tieu: {missing}. Truyen --stack-name hoac cac co --input-bucket/--output-bucket/--table.")
    return targets


def upload_sample(s3_client, bucket: str, prefix: str, filename: str) -> dict:
    # Upload 1 file mẫu vào S3 Input Bucket kèm ContentType thực tế
    file_path = SAMPLES_DIR / filename
    if not file_path.exists():
        raise SystemExit(f"Khong tim thay file mau: {file_path}")

    data = file_path.read_bytes()
    etag = hashlib.md5(data).hexdigest()
    mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    s3_key = f"{prefix.rstrip('/')}/{filename}"
    image_id = f"{file_path.stem}-{etag[:8]}"

    s3_client.upload_file(str(file_path), bucket, s3_key, ExtraArgs={"ContentType": mime})
    print(f"[UPLOAD] s3://{bucket}/{s3_key} ({len(data)} bytes, {mime}) -> expected image_id={image_id}")
    return {
        "filename": filename,
        "s3_key": s3_key,
        "image_id": image_id,
        "size_bytes": len(data),
        "content_type": mime,
    }


def wait_for_dynamodb_item(table, image_id: str, expected_key: str, timeout_sec: int) -> dict | None:
    # Chờ item khớp đúng original_key của lượt smoke test xuất hiện trên DynamoDB
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        resp = table.get_item(Key={"image_id": image_id})
        item = resp.get("Item")
        if item and item.get("original_key") == expected_key:
            return item
        time.sleep(3)
    return None


def verify_thumbnails_exist(s3_client, output_bucket: str, thumbnails: dict) -> list[str]:
    # Kiểm chứng cả 3 kích thước small/medium/large đều tồn tại và dung lượng > 0 trên Output Bucket
    errors = []
    for size_name in ("small", "medium", "large"):
        thumb_key = (thumbnails or {}).get(size_name)
        if not thumb_key:
            errors.append(f"Missing thumbnail key for size '{size_name}'")
            continue
        try:
            head = s3_client.head_object(Bucket=output_bucket, Key=thumb_key)
            if int(head.get("ContentLength", 0)) <= 0:
                errors.append(f"Thumbnail '{thumb_key}' has 0 bytes")
            else:
                print(f"  [OK] s3://{output_bucket}/{thumb_key} ({head['ContentLength']} bytes)")
        except Exception as exc:
            errors.append(f"Failed head_object for '{thumb_key}': {exc}")
    return errors


def verify_gallery_api(gallery_url: str, expected_image_id: str) -> list[str]:
    # Gọi HTTP GET kiểm chứng Gallery API trả về 200 OK và có chứa bản ghi vừa upload
    errors = []
    try:
        req = urllib.request.Request(f"{gallery_url.rstrip('/')}?limit=50", method="GET")
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status != 200:
                return [f"Gallery API returned HTTP {resp.status}"]
            payload = json.loads(resp.read().decode("utf-8"))
            ids = {item.get("image_id") for item in payload.get("items", [])}
            if expected_image_id not in ids:
                errors.append(f"Gallery API response did not include '{expected_image_id}'")
            else:
                print(f"  [OK] Gallery API HTTP 200 -> found '{expected_image_id}' (total={payload.get('summary', {}).get('total')})")
    except Exception as exc:
        errors.append(f"Gallery API check failed: {exc}")
    return errors


def run_smoke_test(args) -> int:
    try:
        import boto3
    except ImportError as exc:
        raise SystemExit("Can cai dat boto3 truoc khi chay smoke test: pip install boto3") from exc

    s3 = boto3.client("s3", region_name=args.region)
    cfn = boto3.client("cloudformation", region_name=args.region)
    dynamodb = boto3.resource("dynamodb", region_name=args.region)

    targets = resolve_targets(args, cfn)
    table = dynamodb.Table(targets["table"])
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    prefix = f"uploads/ci_smoke_{run_id}"

    print(f"=== AWS SMOKE TEST ({run_id}) ===")
    print(f"Input Bucket : {targets['input_bucket']}")
    print(f"Output Bucket: {targets['output_bucket']}")
    print(f"DynamoDB     : {targets['table']}")
    if targets.get("gallery_url"):
        print(f"Gallery API  : {targets['gallery_url']}")

    valid_info = upload_sample(s3, targets["input_bucket"], prefix, "valid_small.jpg")
    invalid_info = upload_sample(s3, targets["input_bucket"], prefix, "fake_image.jpg")

    failures = []

    # 1. Kiểm chứng ảnh hợp lệ -> DynamoDB SUCCESS + 3 thumbnail trên S3 Output
    print("\n[CHECK 1] Valid image -> DynamoDB SUCCESS & 3 S3 thumbnails")
    valid_item = wait_for_dynamodb_item(table, valid_info["image_id"], valid_info["s3_key"], args.timeout)
    if not valid_item:
        failures.append(f"Timeout waiting DynamoDB item for {valid_info['image_id']}")
    else:
        print(f"  [OK] DynamoDB item: status={valid_item.get('status')}, processing_time_ms={valid_item.get('processing_time_ms')}")
        if valid_item.get("status") != "SUCCESS":
            failures.append(f"Expected SUCCESS for valid_small.jpg, got {valid_item.get('status')}")
        failures.extend(verify_thumbnails_exist(s3, targets["output_bucket"], valid_item.get("thumbnails")))

    # 2. Kiểm chứng file giả mạo -> DynamoDB REJECTED + không sinh thumbnail
    print("\n[CHECK 2] Invalid image (fake_image.jpg) -> DynamoDB REJECTED")
    invalid_item = wait_for_dynamodb_item(table, invalid_info["image_id"], invalid_info["s3_key"], args.timeout)
    if not invalid_item:
        failures.append(f"Timeout waiting DynamoDB item for {invalid_info['image_id']}")
    else:
        print(f"  [OK] DynamoDB item: status={invalid_item.get('status')}, error_message={invalid_item.get('error_message')}")
        if invalid_item.get("status") != "REJECTED":
            failures.append(f"Expected REJECTED for fake_image.jpg, got {invalid_item.get('status')}")
        if not invalid_item.get("error_message"):
            failures.append("Expected non-empty error_message for REJECTED item")
        if invalid_item.get("thumbnails"):
            failures.append(f"Expected empty thumbnails for REJECTED item, got {invalid_item.get('thumbnails')}")

    # 3. Kiểm chứng Gallery API nếu có URL
    if targets.get("gallery_url"):
        print("\n[CHECK 3] Gallery API endpoint")
        failures.extend(verify_gallery_api(targets["gallery_url"], valid_info["image_id"]))

    # Dọn 2 object đầu vào tạm nếu bật --cleanup
    if args.cleanup:
        for info in (valid_info, invalid_info):
            s3.delete_object(Bucket=targets["input_bucket"], Key=info["s3_key"])
        print("\n[CLEANUP] Deleted temporary smoke-test input objects.")

    if failures:
        print("\n=== SMOKE TEST FAILED ===")
        for err in failures:
            print(f"  - {err}")
        return 1

    print("\n=== SMOKE TEST PASSED (ALL CHECKS OK) ===")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Automated E2E upload smoke test on AWS")
    parser.add_argument("--stack-name", default="", help="CloudFormation stack name to auto-read Outputs")
    parser.add_argument("--input-bucket", default="", help="Input S3 bucket name")
    parser.add_argument("--output-bucket", default="", help="Output S3 bucket name")
    parser.add_argument("--table", default="", help="DynamoDB ImageMetadata table name")
    parser.add_argument("--gallery-url", default="", help="Optional Gallery API URL to verify HTTP 200")
    parser.add_argument("--region", default=DEFAULT_REGION)
    parser.add_argument("--timeout", type=int, default=120, help="Max seconds to wait for DynamoDB records")
    parser.add_argument("--cleanup", action="store_true", help="Delete smoke-test input objects after test")
    return parser


if __name__ == "__main__":
    sys.exit(run_smoke_test(build_parser().parse_args()))
