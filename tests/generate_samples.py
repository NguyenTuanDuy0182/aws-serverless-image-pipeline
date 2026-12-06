import os
import random
from pathlib import Path
from PIL import Image

# Cài tạm Pillow trên máy nếu chưa có: pip install Pillow
out_dir = Path("tests/samples")
out_dir.mkdir(parents=True, exist_ok=True)

def make_noise_image(width: int, height: int) -> Image.Image:
    # Tạo ảnh nhiễu ngẫu nhiên để ảnh nén không bị quá nhỏ
    raw = os.urandom(width * height * 3)
    return Image.frombytes("RGB", (width, height), raw)

# 1. valid_small.jpg (~300 KB)
make_noise_image(600, 500).save(out_dir / "valid_small.jpg", "JPEG", quality=85)

# 2. valid_medium.png (~1.2 MB)
make_noise_image(700, 600).save(out_dir / "valid_medium.png", "PNG")

# 3. valid_large.webp (~2.5 MB)
make_noise_image(1200, 1000).save(out_dir / "valid_large.webp", "WEBP", quality=95)

# 4. oversized_6mb.jpg (> 5 MB)
make_noise_image(2600, 2200).save(out_dir / "oversized_6mb.jpg", "JPEG", quality=98)

# 5. fake_image.jpg (file text đổi đuôi .jpg)
(out_dir / "fake_image.jpg").write_text("This is plain text disguised as a JPEG image.", encoding="utf-8")

# 6. unsupported.pdf (header PDF tối giản hợp lệ)
(out_dir / "unsupported.pdf").write_bytes(b"%PDF-1.4\n% Sample unsupported file for S3 filter test\n%%EOF\n")

for p in sorted(out_dir.iterdir()):
    if p.name != ".gitkeep":
        print(f"{p.name:20s} -> {p.stat().st_size / 1024:.1f} KB")