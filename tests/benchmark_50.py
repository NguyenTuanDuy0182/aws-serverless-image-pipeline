import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import time
from PIL import Image

# Đơn giá tham khảo AWS us-east-1 dùng để ước tính chi phí
LAMBDA_GB_SECOND_PRICE = 0.0000166667
LAMBDA_REQUEST_PRICE = 0.20 / 1_000_000
S3_PUT_PRICE = 0.005 / 1_000
S3_GET_PRICE = 0.0004 / 1_000
DYNAMODB_WRITE_PRICE = 0.625 / 1_000_000

DEFAULT_BUCKET = "imgproc-input-24110206"
DEFAULT_TABLE = "ImageMetadata"
DEFAULT_LOG_GROUP = "/aws/lambda/imgproc-processor"
DEFAULT_REGION = "us-east-1"

REPORT_PATTERN = re.compile(
    r"REPORT RequestId:\s+(?P<req_id>\S+)\s+"
    r"Duration:\s+(?P<duration>[0-9.]+)\s+ms\s+"
    r"Billed Duration:\s+(?P<billed>\d+)\s+ms\s+"
    r"Memory Size:\s+(?P<mem_size>\d+)\s+MB\s+"
    r"Max Memory Used:\s+(?P<max_mem>\d+)\s+MB"
)

# Cấu hình sinh ảnh nhiễu theo 3 nhóm kích thước (nhỏ / vừa / lớn < 5 MB) và 3 định dạng hợp lệ
IMAGE_PROFILES = [
    ("small", "jpg", "JPEG", "image/jpeg", (550, 450), {"quality": 85}),
    ("small", "png", "PNG", "image/png", (360, 300), {}),
    ("small", "webp", "WEBP", "image/webp", (500, 420), {"quality": 90}),
    ("medium", "jpg", "JPEG", "image/jpeg", (1100, 900), {"quality": 90}),
    ("medium", "png", "PNG", "image/png", (700, 580), {}),
    ("medium", "webp", "WEBP", "image/webp", (980, 820), {"quality": 92}),
    ("large", "jpg", "JPEG", "image/jpeg", (1750, 1400), {"quality": 92}),
    ("large", "png", "PNG", "image/png", (1050, 850), {}),
    ("large", "webp", "WEBP", "image/webp", (1500, 1200), {"quality": 95}),
]


def percentile(values: list[float], p: float) -> float:
    # Tính phân vị p (0..100) theo nội suy tuyến tính
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    k = (len(ordered) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return float(ordered[int(k)])
    return float(ordered[f] * (c - k) + ordered[c] * (k - f))


def estimate_batch_cost(
    *,
    num_images: int,
    memory_mb: int,
    billed_durations_ms: list[float],
) -> dict:
    # Ước tính chi phí cho 1 lô xử lý ảnh (Lambda + S3 + DynamoDB) và quy đổi 10,000 ảnh
    total_gb_seconds = sum((d_ms / 1000.0) * (memory_mb / 1024.0) for d_ms in billed_durations_ms)
    lambda_compute = total_gb_seconds * LAMBDA_GB_SECOND_PRICE
    lambda_requests = num_images * LAMBDA_REQUEST_PRICE
    # Mỗi ảnh hợp lệ gồm: 1 PUT input + 1 HEAD + 1 GET input + 3 PUT thumbnails
    s3_cost = num_images * (4 * S3_PUT_PRICE + 2 * S3_GET_PRICE)
    dynamodb_cost = num_images * DYNAMODB_WRITE_PRICE
    total_cost = lambda_compute + lambda_requests + s3_cost + dynamodb_cost
    scale_10k = (total_cost / num_images) * 10_000 if num_images > 0 else 0.0

    return {
        "total_gb_seconds": round(total_gb_seconds, 4),
        "lambda_compute_usd": round(lambda_compute, 8),
        "lambda_requests_usd": round(lambda_requests, 8),
        "s3_cost_usd": round(s3_cost, 8),
        "dynamodb_cost_usd": round(dynamodb_cost, 8),
        "total_batch_cost_usd": round(total_cost, 6),
        "cost_per_10k_images_usd": round(scale_10k, 4),
    }


def make_seeded_noise_image(width: int, height: int, rng: random.Random) -> Image.Image:
    # Sinh ảnh nhiễu lặp lại được bằng seed để các lần đo 256/512/1024 MB dùng đúng cùng tập ảnh
    raw = rng.randbytes(width * height * 3)
    return Image.frombytes("RGB", (width, height), raw)


def generate_dataset(out_dir: Path, count: int, seed: int) -> list[dict]:
    # Tạo bộ count ảnh đa kích thước (40% nhỏ, 40% vừa, 20% lớn) và ghi manifest.json
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)

    small_profiles = [p for p in IMAGE_PROFILES if p[0] == "small"]
    medium_profiles = [p for p in IMAGE_PROFILES if p[0] == "medium"]
    large_profiles = [p for p in IMAGE_PROFILES if p[0] == "large"]

    n_small = int(count * 0.4)
    n_medium = int(count * 0.4)
    n_large = count - n_small - n_medium

    schedule = (
        [small_profiles[i % len(small_profiles)] for i in range(n_small)]
        + [medium_profiles[i % len(medium_profiles)] for i in range(n_medium)]
        + [large_profiles[i % len(large_profiles)] for i in range(n_large)]
    )

    manifest = []
    for idx, (tier, ext, pil_fmt, mime, (w, h), save_kwargs) in enumerate(schedule, start=1):
        filename = f"bench_{idx:03d}_{tier}.{ext}"
        file_path = out_dir / filename
        img = make_seeded_noise_image(w, h, rng)
        img.save(file_path, format=pil_fmt, **save_kwargs)

        data = file_path.read_bytes()
        etag = hashlib.md5(data).hexdigest()
        manifest.append({
            "index": idx,
            "filename": filename,
            "tier": tier,
            "content_type": mime,
            "size_bytes": len(data),
            "md5": etag,
        })

    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    total_mb = sum(item["size_bytes"] for item in manifest) / (1024 * 1024)
    print(f"Generated {len(manifest)} images ({total_mb:.2f} MB) in {out_dir}")
    return manifest


def upload_one(s3_client, bucket: str, prefix: str, file_path: Path, item: dict) -> dict:
    # Upload 1 file lên S3 kèm ContentType chuẩn để kích hoạt imgproc-processor
    key = f"{prefix.rstrip('/')}/{item['filename']}"
    s3_client.upload_file(
        str(file_path),
        bucket,
        key,
        ExtraArgs={"ContentType": item["content_type"]},
    )
    stem = Path(item["filename"]).stem
    return {
        **item,
        "s3_key": key,
        "image_id": f"{stem}-{item['md5'][:8]}",
    }


def poll_dynamodb_results(table, expected_ids: list[str], timeout_sec: int) -> dict[str, dict]:
    # Chờ toàn bộ item của lô benchmark xuất hiện trên bảng DynamoDB ImageMetadata
    deadline = time.time() + timeout_sec
    found: dict[str, dict] = {}
    remaining = set(expected_ids)

    while remaining and time.time() < deadline:
        for image_id in list(remaining):
            resp = table.get_item(Key={"image_id": image_id})
            item = resp.get("Item")
            if item:
                found[image_id] = item
                remaining.remove(image_id)
        if remaining:
            print(f"Waiting DynamoDB: {len(found)}/{len(expected_ids)} completed...")
            time.sleep(3)

    return found


def fetch_cw_report_metrics(logs_client, log_group: str, start_ms: int, end_ms: int) -> list[dict]:
    # Trích xuất các dòng REPORT của Lambda trong khoảng thời gian chạy benchmark
    reports = []
    next_token = None
    while True:
        kwargs = {
            "logGroupName": log_group,
            "startTime": start_ms,
            "endTime": end_ms,
            "filterPattern": '"REPORT RequestId:"',
        }
        if next_token:
            kwargs["nextToken"] = next_token

        resp = logs_client.filter_log_events(**kwargs)
        for ev in resp.get("events", []):
            match = REPORT_PATTERN.search(ev.get("message", ""))
            if match:
                reports.append({
                    "request_id": match.group("req_id"),
                    "duration_ms": float(match.group("duration")),
                    "billed_duration_ms": int(match.group("billed")),
                    "memory_size_mb": int(match.group("mem_size")),
                    "max_memory_used_mb": int(match.group("max_mem")),
                })
        next_token = resp.get("nextToken")
        if not next_token:
            break

    return reports


def run_benchmark(args) -> None:
    # Chạy upload lô ảnh thật lên AWS, thu thập số liệu DynamoDB & CloudWatch và xuất CSV/JSON
    try:
        import boto3
    except ImportError as exc:
        raise SystemExit("Can cai dat boto3 truoc khi chay che do 'run': pip install boto3") from exc

    sample_dir = Path(args.samples_dir)
    manifest_path = sample_dir / "manifest.json"
    if not manifest_path.exists():
        raise SystemExit(f"Khong tim thay {manifest_path}. Hay chay lenh 'generate' truoc.")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))[: args.count]
    if not manifest:
        raise SystemExit("Manifest rong, khong co anh de benchmark.")

    s3 = boto3.client("s3", region_name=args.region)
    dynamodb = boto3.resource("dynamodb", region_name=args.region)
    logs = boto3.client("logs", region_name=args.region)
    table = dynamodb.Table(args.table)

    prefix = f"uploads/bench_{args.label}"
    start_epoch_ms = int(time.time() * 1000) - 2000
    wall_start = time.perf_counter()

    print(
        f"Uploading {len(manifest)} images to s3://{args.bucket}/{prefix}/ "
        f"(workers={args.workers}, memory={args.memory_mb}MB)..."
    )
    uploaded = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [
            pool.submit(upload_one, s3, args.bucket, prefix, sample_dir / item["filename"], item)
            for item in manifest
        ]
        for fut in as_completed(futures):
            uploaded.append(fut.result())

    upload_elapsed = time.perf_counter() - wall_start
    print(f"Upload done in {upload_elapsed:.2f}s. Polling DynamoDB '{args.table}'...")

    expected_ids = [u["image_id"] for u in uploaded]
    db_items = poll_dynamodb_results(table, expected_ids, args.timeout)
    wall_total = time.perf_counter() - wall_start

    # Chờ thêm vài giây để CloudWatch flush đủ dòng REPORT cuối cùng
    time.sleep(8)
    end_epoch_ms = int(time.time() * 1000) + 5000
    cw_reports = fetch_cw_report_metrics(logs, args.log_group, start_epoch_ms, end_epoch_ms)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"benchmark_{args.label}.csv"
    summary_path = out_dir / f"benchmark_{args.label}_summary.json"

    proc_times = []
    success_count = 0
    rows = []
    for u in sorted(uploaded, key=lambda x: x["index"]):
        item = db_items.get(u["image_id"])
        status = item.get("status", "MISSING") if item else "MISSING"
        proc_ms = int(item.get("processing_time_ms", 0)) if item else 0
        if status == "SUCCESS":
            success_count += 1
            proc_times.append(float(proc_ms))
        rows.append({
            "index": u["index"],
            "image_id": u["image_id"],
            "filename": u["filename"],
            "tier": u["tier"],
            "content_type": u["content_type"],
            "file_size_bytes": u["size_bytes"],
            "status": status,
            "processing_time_ms": proc_ms,
        })

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    billed_list = [float(r["billed_duration_ms"]) for r in cw_reports] or proc_times
    max_mem_list = [r["max_memory_used_mb"] for r in cw_reports]
    throughput_per_min = (success_count / wall_total) * 60.0 if wall_total > 0 else 0.0
    cost_info = estimate_batch_cost(
        num_images=len(manifest),
        memory_mb=args.memory_mb,
        billed_durations_ms=billed_list,
    )

    summary = {
        "label": args.label,
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "memory_mb": args.memory_mb,
        "workers": args.workers,
        "total_images": len(manifest),
        "success_count": success_count,
        "missing_or_failed": len(manifest) - success_count,
        "p50_processing_ms": round(percentile(proc_times, 50), 1),
        "p95_processing_ms": round(percentile(proc_times, 95), 1),
        "avg_processing_ms": round(sum(proc_times) / len(proc_times), 1) if proc_times else 0.0,
        "cw_report_count": len(cw_reports),
        "avg_billed_duration_ms": round(sum(billed_list) / len(billed_list), 1) if billed_list else 0.0,
        "max_memory_used_mb": max(max_mem_list) if max_mem_list else 0,
        "wall_time_sec": round(wall_total, 2),
        "throughput_images_per_min": round(throughput_per_min, 2),
        **cost_info,
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n=== BENCHMARK SUMMARY ===")
    print(json.dumps(summary, indent=2))
    print(f"Saved CSV     : {csv_path}")
    print(f"Saved Summary : {summary_path}")


def compare_summaries(summary_files: list[str]) -> None:
    # Tổng hợp nhiều file *_summary.json thành bảng Markdown so sánh trực tiếp cho báo cáo
    headers = (
        "| Cấu hình | Số ảnh | Thành công | p50 (ms) | p95 (ms) | "
        "Avg Billed (ms) | Max Mem (MB) | Tổng thời gian (s) | Throughput (ảnh/phút) | "
        "Chi phí lô (USD) | Quy đổi 10,000 ảnh (USD) |"
    )
    sep = "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |"
    print(headers)
    print(sep)

    for path_str in summary_files:
        data = json.loads(Path(path_str).read_text(encoding="utf-8"))
        print(
            f"| `{data['label']}` ({data['memory_mb']} MB) | {data['total_images']} | "
            f"{data['success_count']}/{data['total_images']} | {data['p50_processing_ms']} | "
            f"{data['p95_processing_ms']} | {data['avg_billed_duration_ms']} | "
            f"{data['max_memory_used_mb']} | {data['wall_time_sec']} | "
            f"{data['throughput_images_per_min']} | ${data['total_batch_cost_usd']:.6f} | "
            f"${data['cost_per_10k_images_usd']:.4f} |"
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Benchmark 50+ images for AWS Serverless Image Pipeline")
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="Generate N varied test images locally")
    gen.add_argument("--count", type=int, default=50)
    gen.add_argument("--seed", type=int, default=42)
    gen.add_argument("--out-dir", default="tests/benchmark_samples")

    run = sub.add_parser("run", help="Upload dataset to S3, collect DynamoDB + CloudWatch metrics")
    run.add_argument("--label", required=True, help="Run label, e.g. 512mb_50imgs")
    run.add_argument("--memory-mb", type=int, required=True, help="Configured Lambda memory in MB")
    run.add_argument("--count", type=int, default=50)
    run.add_argument("--workers", type=int, default=10, help="Upload concurrency (<= 10)")
    run.add_argument("--timeout", type=int, default=300)
    run.add_argument("--samples-dir", default="tests/benchmark_samples")
    run.add_argument("--out-dir", default="docs/evidence/week3")
    run.add_argument("--bucket", default=DEFAULT_BUCKET)
    run.add_argument("--table", default=DEFAULT_TABLE)
    run.add_argument("--log-group", default=DEFAULT_LOG_GROUP)
    run.add_argument("--region", default=DEFAULT_REGION)

    cmp_cmd = sub.add_parser("compare", help="Print Markdown comparison table from summary JSON files")
    cmp_cmd.add_argument("files", nargs="+")

    return parser


if __name__ == "__main__":
    cli_args = build_parser().parse_args()
    if cli_args.command == "generate":
        generate_dataset(Path(cli_args.out_dir), cli_args.count, cli_args.seed)
    elif cli_args.command == "run":
        run_benchmark(cli_args)
    elif cli_args.command == "compare":
        compare_summaries(cli_args.files)
