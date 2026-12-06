$ErrorActionPreference = "Stop"

# Xóa bản build cũ nếu có
if (Test-Path "layer/python") { Remove-Item -Recurse -Force "layer/python" }
if (Test-Path "layer/pillow-layer.zip") { Remove-Item -Force "layer/pillow-layer.zip" }

# Tải Pillow bản biên dịch sẵn cho Amazon Linux x86_64 (AWS Lambda)
pip install Pillow `
    --platform manylinux2014_x86_64 `
    --target=layer/python `
    --implementation cp `
    --python-version 3.12 `
    --only-binary=:all: `
    --upgrade

# Nén thư mục python thành pillow-layer.zip
Push-Location layer
Compress-Archive -Path "python" -DestinationPath "pillow-layer.zip" -Force
Pop-Location

Write-Host "Build thanh cong: layer/pillow-layer.zip"