import io
import posixpath
from PIL import Image, ImageDraw, ImageFont, ImageOps

THUMBNAIL_SIZES = {
    "small": (320, 320),
    "medium": (800, 800),
    "large": (1600, 1600),
}


def add_watermark(img: Image.Image, text: str) -> Image.Image:
    # Gắn chữ watermark bán trong suốt ở góc dưới bên phải
    base = img.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_size = max(14, min(base.width, base.height) // 18)
    font = ImageFont.load_default(size=font_size)

    bbox = draw.textbbox((0, 0), text, font=font)
    text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    margin = max(10, font_size // 2)
    x = max(margin, base.width - text_w - margin)
    y = max(margin, base.height - text_h - margin)

    # Đổ bóng đen nhẹ + chữ trắng để dễ đọc trên cả nền sáng và tối
    draw.text((x + 1, y + 1), text, font=font, fill=(0, 0, 0, 160))
    draw.text((x, y), text, font=font, fill=(255, 255, 255, 210))
    return Image.alpha_composite(base, overlay)


def process_and_upload_thumbnails(
    s3_client,
    raw_bytes: bytes,
    key: str,
    pil_format: str,
    content_type: str,
    output_bucket: str,
    watermark_text: str,
) -> dict:
    # Tạo 3 kích thước thumbnail có watermark và ghi sang Output Bucket
    base_name = posixpath.basename(key)
    thumbnails = {}

    with Image.open(io.BytesIO(raw_bytes)) as opened_img:
        src_img = ImageOps.exif_transpose(opened_img)
        for size_name, max_dim in THUMBNAIL_SIZES.items():
            resized = src_img.copy()
            resized.thumbnail(max_dim, Image.Resampling.LANCZOS)
            watermarked = add_watermark(resized, watermark_text)

            # JPEG không hỗ trợ kênh alpha, chuyển về RGB trước khi lưu
            if pil_format == "JPEG":
                watermarked = watermarked.convert("RGB")

            buf = io.BytesIO()
            save_kwargs = {"quality": 85} if pil_format in ("JPEG", "WEBP") else {}
            watermarked.save(buf, format=pil_format, **save_kwargs)

            out_key = f"thumbnails/{size_name}/{base_name}"
            s3_client.put_object(
                Bucket=output_bucket,
                Key=out_key,
                Body=buf.getvalue(),
                ContentType=content_type,
            )
            thumbnails[size_name] = out_key

    return thumbnails
