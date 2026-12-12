"""Cập nhật dữ liệu: crawl bài MỚI -> đọc file đính kèm mới -> cắt đoạn -> embed đoạn mới (tăng dần).

Lịch tự động lúc 12:00 hằng ngày có 2 cách (chọn 1, hoặc cả 2 – có khoá chống chạy trùng):
  1. Chạy web server (python web/app.py): server tự cập nhật lúc UPDATE_TIME (mặc định 12:00).
  2. Không bật server: gọi file này bằng Windows Task Scheduler,
     hoặc cron trên Linux:  0 12 * * *  cd /path/to/repo && .venv/bin/python update.py

Chạy tay:
    python update.py            # cập nhật bình thường
    python update.py --force    # tải lại cả bài đã có (cập nhật nội dung bị sửa)
    python update.py --refetch  # tải lại MỌI bài đã có theo URL (trích lại nội dung bằng crawler hiện tại)

Log mỗi lần chạy: logs/update-*.log ; trạng thái lần cuối: data/last_update.json
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from rag.updater import run_update  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="tải lại cả bài đã có")
    ap.add_argument("--refetch", action="store_true",
                    help="tải lại mọi bài đã có theo URL (nâng cấp từ bản cũ để trích lại bảng)")
    args = ap.parse_args()
    has_console = sys.stdout is not None  # pythonw (Task Scheduler) không có stdout
    if not has_console:  # thư viện (tqdm, transformers) vẫn ghi ra stdout/stderr -> chuyển vào devnull
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
    elif hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    status = run_update(force=args.force, log=print if has_console else None, refetch=args.refetch)
    if has_console:
        print(json.dumps(status, ensure_ascii=False, indent=2))
    return 0 if status["status"] in ("ok", "bỏ qua") else 1


if __name__ == "__main__":
    sys.exit(main())
