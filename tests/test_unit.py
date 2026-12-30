from decimal import Decimal
import hashlib
import importlib.util
import io
import json
import mimetypes
import os
from pathlib import Path
import re
import sys
import time
import types
import unittest
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLES_DIR = REPO_ROOT / "tests" / "samples"
PROCESSOR_DIR = REPO_ROOT / "lambda" / "processor"
DLQ_DIR = REPO_ROOT / "lambda" / "dlq_notifier"
GALLERY_DIR = REPO_ROOT / "lambda" / "gallery_api"
TEMPLATE_PATH = REPO_ROOT / "infra" / "template.yaml"


def load_module_from_path(module_name: str, file_path: Path):
    # Nạp độc lập từng file handler.py tránh xung đột tên module giữa 3 hàm Lambda
    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


class FakeS3Body:
    def __init__(self, data: bytes):
        self._data = data

    def read(self) -> bytes:
        return self._data


class FakeS3Client:
    def __init__(self):
        self.objects = {}
        self.get_object_calls = []

    def seed(self, bucket: str, key: str, data: bytes, content_type: str):
        self.objects[(bucket, key)] = {"Body": data, "ContentType": content_type}

    def head_object(self, Bucket: str, Key: str):
        obj = self.objects[(Bucket, Key)]
        return {"ContentType": obj["ContentType"], "ContentLength": len(obj["Body"])}

    def get_object(self, Bucket: str, Key: str):
        self.get_object_calls.append((Bucket, Key))
        obj = self.objects[(Bucket, Key)]
        return {"Body": FakeS3Body(obj["Body"]), "ContentType": obj["ContentType"]}

    def put_object(self, Bucket: str, Key: str, Body: bytes, ContentType: str):
        self.objects[(Bucket, Key)] = {"Body": Body, "ContentType": ContentType}

    def generate_presigned_url(self, ClientMethod: str, Params: dict, ExpiresIn: int):
        return f"https://{Params['Bucket']}.s3.amazonaws.com/{Params['Key']}?expires={ExpiresIn}"


class FakeDynamoTable:
    def __init__(self):
        self.items = {}
        self.fail_writes = False

    def put_item(self, Item: dict):
        if self.fail_writes:
            raise RuntimeError("Simulated DynamoDB failure")
        self.items[Item["image_id"]] = Item

    def scan(self, **kwargs):
        # Trả về dạng Decimal cho trường số giống DynamoDB thật
        out = []
        for item in self.items.values():
            cloned = dict(item)
            if "file_size_bytes" in cloned:
                cloned["file_size_bytes"] = Decimal(str(cloned["file_size_bytes"]))
            if "processing_time_ms" in cloned:
                cloned["processing_time_ms"] = Decimal(str(cloned["processing_time_ms"]))
            out.append(cloned)
        return {"Items": out}


class FakeSNSClient:
    def __init__(self):
        self.published = []
        self.fail_on_key = None

    def publish(self, TopicArn: str, Subject: str, Message: str):
        if len(Subject) > 100:
            raise ValueError(f"SNS Subject exceeds 100 chars: {len(Subject)}")
        if self.fail_on_key and self.fail_on_key in Message:
            raise RuntimeError("Simulated SNS outage")
        msg_id = f"sns-{len(self.published) + 1}"
        self.published.append({
            "TopicArn": TopicArn,
            "Subject": Subject,
            "Message": Message,
            "MessageId": msg_id,
        })
        return {"MessageId": msg_id}


class FakeConfig:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


fake_s3 = FakeS3Client()
fake_table = FakeDynamoTable()
fake_sns = FakeSNSClient()


def install_fake_aws():
    # Thiết lập mock boto3/botocore và biến môi trường trước khi nạp các handler Lambda
    os.environ["OUTPUT_BUCKET"] = "imgproc-output-24110206"
    os.environ["DYNAMODB_TABLE"] = "ImageMetadata"
    os.environ["MAX_SIZE_BYTES"] = str(5 * 1024 * 1024)
    os.environ["WATERMARK_TEXT"] = "ServerlessPipeline"
    os.environ["SNS_TOPIC_ARN"] = "arn:aws:sns:us-east-1:493359774881:imgproc-alerts"
    os.environ["PRESIGNED_URL_TTL"] = "3600"

    fake_boto3 = types.ModuleType("boto3")
    fake_boto3.client = lambda service, **kwargs: fake_s3 if service == "s3" else fake_sns
    fake_boto3.resource = lambda service, **kwargs: types.SimpleNamespace(Table=lambda name: fake_table)
    fake_botocore = types.ModuleType("botocore")
    fake_botocore_cfg = types.ModuleType("botocore.config")
    fake_botocore_cfg.Config = FakeConfig

    sys.modules["boto3"] = fake_boto3
    sys.modules["botocore"] = fake_botocore
    sys.modules["botocore.config"] = fake_botocore_cfg


install_fake_aws()
if str(PROCESSOR_DIR) not in sys.path:
    sys.path.insert(0, str(PROCESSOR_DIR))

processor_handler = load_module_from_path("processor_handler", PROCESSOR_DIR / "handler.py")
dlq_handler = load_module_from_path("dlq_handler", DLQ_DIR / "handler.py")
gallery_handler = load_module_from_path("gallery_handler", GALLERY_DIR / "handler.py")


def make_s3_event(bucket: str, key: str, size: int, etag: str = "abcd1234ef567890"):
    return {
        "Records": [{
            "s3": {
                "bucket": {"name": bucket},
                "object": {"key": key, "size": size, "eTag": etag},
            }
        }]
    }


class TestProcessorLambda(unittest.TestCase):
    def setUp(self):
        fake_s3.objects.clear()
        fake_s3.get_object_calls.clear()
        fake_table.items.clear()
        fake_table.fail_writes = False

    def _seed_sample(self, filename: str):
        data = (SAMPLES_DIR / filename).read_bytes()
        mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        key = f"uploads/{filename}"
        etag = hashlib.md5(data).hexdigest()
        fake_s3.seed("imgproc-input-24110206", key, data, mime)
        return key, len(data), etag, mime

    def test_valid_samples_generate_three_thumbnails_and_metadata(self):
        for filename, expected_fmt in [
            ("valid_small.jpg", "JPEG"),
            ("valid_medium.png", "PNG"),
            ("valid_large.webp", "WEBP"),
        ]:
            key, size, etag, mime = self._seed_sample(filename)
            resp = processor_handler.lambda_handler(
                make_s3_event("imgproc-input-24110206", key, size, etag), None
            )
            self.assertEqual(resp["statusCode"], 200)

            for sz in ("small", "medium", "large"):
                out_key = f"thumbnails/{sz}/{filename}"
                self.assertIn(("imgproc-output-24110206", out_key), fake_s3.objects)
                with Image.open(io.BytesIO(fake_s3.objects[("imgproc-output-24110206", out_key)]["Body"])) as im:
                    self.assertEqual(im.format, expected_fmt)

            image_id = f"{Path(filename).stem}-{etag[:8]}"
            item = fake_table.items[image_id]
            self.assertEqual(item["status"], "SUCCESS")
            self.assertEqual(item["content_type"], mime)
            self.assertEqual(set(item["thumbnails"].keys()), {"small", "medium", "large"})

    def test_invalid_samples_raise_value_error_and_save_rejected(self):
        for filename, expected_fragment in [
            ("unsupported.pdf", "Unsupported file extension"),
            ("fake_image.jpg", "Invalid or corrupted image file"),
            ("oversized_6mb.jpg", "exceeds limit"),
        ]:
            key, size, etag, _ = self._seed_sample(filename)
            with self.assertRaises(ValueError) as ctx:
                processor_handler.lambda_handler(
                    make_s3_event("imgproc-input-24110206", key, size, etag), None
                )
            self.assertIn(expected_fragment, str(ctx.exception))
            image_id = f"{Path(filename).stem}-{etag[:8]}"
            self.assertEqual(fake_table.items[image_id]["status"], "REJECTED")

    def test_infinite_loop_guard_rejects_output_bucket(self):
        with self.assertRaises(ValueError) as ctx:
            processor_handler.lambda_handler(
                make_s3_event("imgproc-output-24110206", "thumbnails/small/a.jpg", 100), None
            )
        self.assertIn("Infinite loop prevented", str(ctx.exception))


class TestDlqNotifierLambda(unittest.TestCase):
    def setUp(self):
        fake_sns.published.clear()
        fake_sns.fail_on_key = None

    def test_handles_destination_legacy_and_partial_batch_failure(self):
        sent_ms = str(int(time.time() * 1000) - 500)
        dest_body = {
            "timestamp": "2026-12-29T06:00:00Z",
            "requestContext": {"requestId": "req-1", "condition": "RetriesExhausted"},
            "requestPayload": make_s3_event("imgproc-input-24110206", "uploads/fake_image.jpg", 45),
            "responsePayload": {"errorType": "ValueError", "errorMessage": "Invalid image"},
        }
        legacy_body = make_s3_event("imgproc-input-24110206", "uploads/unsupported.pdf", 63)
        fail_body = make_s3_event("imgproc-input-24110206", "uploads/sns_error.jpg", 45)
        fake_sns.fail_on_key = "sns_error.jpg"

        event = {
            "Records": [
                {"messageId": "m1", "body": json.dumps(dest_body), "attributes": {"SentTimestamp": sent_ms}},
                {
                    "messageId": "m2",
                    "body": json.dumps(legacy_body),
                    "attributes": {"SentTimestamp": sent_ms},
                    "messageAttributes": {"ErrorMessage": {"stringValue": "Unsupported .pdf"}},
                },
                {"messageId": "m3", "body": json.dumps(fail_body), "attributes": {"SentTimestamp": sent_ms}},
            ]
        }
        res = dlq_handler.lambda_handler(event, None)
        self.assertEqual(res, {"batchItemFailures": [{"itemIdentifier": "m3"}]})
        self.assertEqual(len(fake_sns.published), 2)


class TestGalleryApiLambda(unittest.TestCase):
    def setUp(self):
        fake_table.items.clear()
        fake_table.put_item({
            "image_id": "valid_small-7983e37f",
            "original_key": "uploads/valid_small.jpg",
            "content_type": "image/jpeg",
            "file_size_bytes": 230147,
            "status": "SUCCESS",
            "thumbnails": {
                "small": "thumbnails/small/valid_small.jpg",
                "medium": "thumbnails/medium/valid_small.jpg",
                "large": "thumbnails/large/valid_small.jpg",
            },
            "processing_time_ms": 693,
            "created_at": "2026-12-29T06:00:00Z",
            "error_message": "",
        })

    def test_get_returns_presigned_urls_and_cors(self):
        resp = gallery_handler.lambda_handler(
            {"requestContext": {"http": {"method": "GET"}}, "queryStringParameters": {"status": "SUCCESS"}},
            None,
        )
        self.assertEqual(resp["statusCode"], 200)
        self.assertEqual(resp["headers"]["Access-Control-Allow-Origin"], "*")
        body = json.loads(resp["body"])
        self.assertEqual(body["summary"]["success"], 1)
        self.assertEqual(set(body["items"][0]["thumbnail_urls"].keys()), {"small", "medium", "large"})

    def test_options_preflight(self):
        resp = gallery_handler.lambda_handler({"requestContext": {"http": {"method": "OPTIONS"}}}, None)
        self.assertEqual(resp["statusCode"], 204)
        self.assertIn("POST", resp["headers"]["Access-Control-Allow-Methods"])

    def test_post_direct_upload_and_presign(self):
        import base64
        sample_bytes = (SAMPLES_DIR / "valid_small.jpg").read_bytes()
        direct_event = {
            "requestContext": {"http": {"method": "POST"}},
            "body": json.dumps({
                "action": "upload",
                "filename": "../nested/test_upload.jpg",
                "content_type": "image/jpeg",
                "data_base64": base64.b64encode(sample_bytes).decode("ascii"),
            }),
        }
        resp = gallery_handler.lambda_handler(direct_event, None)
        self.assertEqual(resp["statusCode"], 201)
        body = json.loads(resp["body"])
        self.assertEqual(body["key"], "uploads/test_upload.jpg")
        self.assertIn(("imgproc-input-24110206", "uploads/test_upload.jpg"), fake_s3.objects)

        presign_event = {
            "requestContext": {"http": {"method": "POST"}},
            "body": json.dumps({
                "action": "presign",
                "filename": "oversized_6mb.jpg",
                "content_type": "image/jpeg",
            }),
        }
        presign_resp = gallery_handler.lambda_handler(presign_event, None)
        self.assertEqual(presign_resp["statusCode"], 200)
        presign_body = json.loads(presign_resp["body"])
        self.assertEqual(presign_body["key"], "uploads/oversized_6mb.jpg")
        self.assertIn("upload_url", presign_body)


class TestCloudFormationTemplate(unittest.TestCase):
    def test_template_rules_no_iam_and_not_breaching_alarms(self):
        text = TEMPLATE_PATH.read_text(encoding="utf-8")
        self.assertNotIn("AWS::IAM::", text)
        self.assertIn("TreatMissingData: notBreaching", text)
        self.assertIn("AWSTemplateFormatVersion:", text)
        # Kiểm tra không còn ký tự TAB gây lỗi YAML
        self.assertNotIn("\t", text)
        self.assertEqual(len(re.findall(r"Type:\s*AWS::CloudWatch::Alarm", text)), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
