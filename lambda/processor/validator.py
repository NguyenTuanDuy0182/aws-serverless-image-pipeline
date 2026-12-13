import io
import posixpath
from PIL import Image, UnidentifiedImageError

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
EXPECTED_PIL_FORMAT_BY_MIME = {
    "image/jpeg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
}
ALLOWED_EXTENSIONS_BY_PIL_FORMAT = {
    "JPEG": {".jpg", ".jpeg"},
    "PNG": {".png"},
    "WEBP": {".webp"},
}


def validate_object(
    s3_client,
    bucket: str,
    key: str,
    output_bucket: str,
    max_size_bytes: int,
    meta: dict,
) -> tuple[bytes, str, int, str]:
    # Kiểm tra chống vòng lặp, đuôi file, Content-Type, dung lượng và magic bytes ảnh
    if bucket == output_bucket:
        raise ValueError(f"Infinite loop prevented: source bucket matches OUTPUT_BUCKET ({bucket})")

    if not key or key.endswith("/"):
        raise ValueError(f"S3 key '{key}' is a folder marker, not an image file")

    head = s3_client.head_object(Bucket=bucket, Key=key)
    content_type = (head.get("ContentType") or "").split(";")[0].strip().lower()
    file_size = int(head.get("ContentLength", meta.get("file_size_bytes", 0)))
    meta["content_type"] = content_type or "unknown"
    meta["file_size_bytes"] = file_size

    ext = posixpath.splitext(key)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file extension '{ext or '<none>'}' for '{key}'. "
            f"Allowed: {sorted(ALLOWED_EXTENSIONS)}"
        )

    if content_type not in ALLOWED_CONTENT_TYPES:
        raise ValueError(
            f"Unsupported Content-Type '{content_type}' for '{key}'. "
            f"Allowed: {sorted(ALLOWED_CONTENT_TYPES)}"
        )

    if file_size <= 0:
        raise ValueError(f"Empty file ({file_size} bytes) is not allowed for '{key}'")

    if file_size > max_size_bytes:
        raise ValueError(
            f"File size {file_size} bytes exceeds limit {max_size_bytes} bytes for '{key}'"
        )

    raw_bytes = s3_client.get_object(Bucket=bucket, Key=key)["Body"].read()
    actual_size = len(raw_bytes)
    meta["file_size_bytes"] = actual_size
    if actual_size <= 0 or actual_size > max_size_bytes:
        raise ValueError(
            f"Actual payload size {actual_size} bytes is outside allowed range "
            f"(1..{max_size_bytes}) for '{key}'"
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            pil_format = (img.format or "").upper()
            img.verify()
        # Mở lại và giải mã toàn bộ pixel để phát hiện ảnh bị cắt cụt
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.load()
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError(f"Invalid or corrupted image file '{key}': {exc}") from exc

    expected_format = EXPECTED_PIL_FORMAT_BY_MIME.get(content_type)
    if pil_format != expected_format:
        raise ValueError(
            f"MIME/content mismatch for '{key}': Content-Type '{content_type}' expects "
            f"'{expected_format}', but decoded image is '{pil_format}'"
        )

    if ext not in ALLOWED_EXTENSIONS_BY_PIL_FORMAT.get(pil_format, set()):
        raise ValueError(
            f"Extension/content mismatch for '{key}': extension '{ext}' does not match "
            f"decoded format '{pil_format}'"
        )

    return raw_bytes, content_type, actual_size, pil_format
