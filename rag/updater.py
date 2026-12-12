"""Lượt cập nhật dữ liệu: crawl bài MỚI -> đọc file đính kèm mới -> cắt đoạn -> embed đoạn mới. Dùng chung cho:
- update.py (chạy tay / Windows Task Scheduler / cron)
- web server: lịch tự động hằng ngày (mặc định 12:00) và nút "Cập nhật ngay"

Khoá file data/.update.lock đảm bảo không có 2 lượt chạy chồng nhau, kể cả giữa 2 tiến trình
(vd. web server và Task Scheduler cùng kích hoạt lúc 12:00).
"""
import collections
import json
import os
import sys
import threading
import time
import traceback
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

KEEP_LOGS = 30
STALE_LOCK_SECS = 3 * 3600  # khoá cũ hơn 3 giờ: lượt trước bị treo / tắt máy giữa chừng


def _now():
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def _acquire_lock():
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    lock = config.LOCK_PATH
    if lock.exists() and time.time() - lock.stat().st_mtime > STALE_LOCK_SECS:
        lock.unlink(missing_ok=True)
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)  # tạo nguyên tử: chỉ 1 tiến trình thắng
    except FileExistsError:
        return False
    os.write(fd, str(os.getpid()).encode())
    os.close(fd)
    return True


def is_locked():
    lock = config.LOCK_PATH
    return lock.exists() and time.time() - lock.stat().st_mtime < STALE_LOCK_SECS


def last_status():
    try:
        return json.loads(config.STATUS_PATH.read_text(encoding="utf-8-sig"))
    except (FileNotFoundError, ValueError):
        return None


def _cleanup_logs():
    for f in sorted(config.LOG_DIR.glob("update-*.log"))[:-KEEP_LOGS]:
        f.unlink(missing_ok=True)


def run_update(force=False, log=None, categories=None, refetch=False):
    """Chạy 1 lượt cập nhật. Trả về dict trạng thái (cũng được ghi vào data/last_update.json).
    log: hàm nhận 1 dòng chữ (ngoài việc ghi file log).
    refetch: tải lại mọi bài đã có theo URL (dùng 1 lần khi nâng cấp cách trích nội dung)."""
    from crawler.attachments import fetch_attachments
    from crawler.crawl import crawl, load_categories
    from rag import store
    from rag.index import build_index

    if not _acquire_lock():
        msg = "Đang có một lượt cập nhật khác chạy -> bỏ qua."
        if log:
            log(msg)
        return {"status": "bỏ qua", "reason": msg}

    config.LOG_DIR.mkdir(exist_ok=True)
    log_path = config.LOG_DIR / f"update-{datetime.now():%Y-%m-%d_%H%M%S}.log"
    status = {"started_at": _now(), "log": str(log_path)}
    t0 = time.time()
    f = log_path.open("w", encoding="utf-8")

    def L(line=""):
        f.write(str(line) + "\n")
        f.flush()
        if log:
            log(str(line))

    try:
        L(f"Cập nhật dữ liệu bắt đầu {status['started_at']}")
        L("===== 1. Crawl bài mới =====")
        tot = crawl(categories or load_categories(), skip_existing=not force, log=L, refetch=refetch)
        status.update(new_articles=tot["new"], updated_articles=tot["updated"], failed=tot["failed"],
                      total_articles=tot["total"])
        if tot["category_errors"] and tot["category_errors"] == len(categories or load_categories()):
            raise RuntimeError("không crawl được chuyên mục nào (mất mạng hoặc website đổi cấu trúc?)")

        if config.ATTACHMENTS_ENABLED:
            L("\n===== 2. File đính kèm (PDF/DOCX) =====")
            with store.writer() as conn:
                att = fetch_attachments(conn, log=L)
            status["attachments_processed"] = att.get("processed", 0)
            status["attachments_ok"] = att.get("ok", 0)

        L("\n===== 3. Cắt đoạn + embed (tăng dần) =====")
        summ = build_index(log=L)
        if tot["categorized"] and not summ["articles_chunked"]:
            with store.writer() as conn:  # chỉ đổi chuyên mục của bài cũ -> vẫn báo web nạp lại bộ lọc
                store.bump_index_version(conn)
        status.update(chunks=summ["chunks"], chunks_embedded=summ["chunks_embedded"],
                      index="đã cập nhật" if (summ["articles_chunked"] or summ["chunks_embedded"]) else "giữ nguyên")
        status["status"] = "ok"
        L(f"\nHOÀN TẤT sau {(time.time() - t0) / 60:.1f} phút: {tot['new']} bài mới, "
          f"{summ['chunks_embedded']} đoạn được embed.")
    except Exception as e:
        status["status"] = "lỗi"
        status["error"] = f"{type(e).__name__}: {e}"
        L(f"\nLỖI: {e}\n{traceback.format_exc()}")
    finally:
        status["finished_at"] = _now()
        status["secs"] = round(time.time() - t0, 1)
        f.close()
        config.STATUS_PATH.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
        config.LOCK_PATH.unlink(missing_ok=True)
        _cleanup_logs()
    return status


class UpdateManager:
    """Chạy cập nhật trong luồng nền (cho web) và giữ log gần nhất để hiển thị."""

    def __init__(self):
        self.lock = threading.Lock()
        self.thread = None
        self.lines = collections.deque(maxlen=400)
        self.trigger = None
        self.last = last_status()

    @property
    def running(self):
        return (self.thread is not None and self.thread.is_alive()) or is_locked()

    def start(self, trigger="tay", force=False):
        with self.lock:
            if self.running:
                return False
            self.lines.clear()
            self.trigger = trigger
            self.thread = threading.Thread(target=self._run, args=(force,), daemon=True, name="hust-update")
            self.thread.start()
            return True

    def _run(self, force):
        self.lines.append(f"[{_now()}] Bắt đầu cập nhật ({self.trigger})")
        try:
            self.last = run_update(force=force, log=self.lines.append)
        except Exception as e:  # không để luồng nền chết im lặng
            self.lines.append(f"LỖI: {e}")
        self.lines.append(f"[{_now()}] Kết thúc: {self.last.get('status') if self.last else '?'}")

    def snapshot(self):
        return {"running": self.running, "trigger": self.trigger, "log": list(self.lines),
                "last": self.last or last_status()}


def parse_hhmm(s):
    h, m = s.strip().split(":")
    h, m = int(h), int(m)
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ValueError(f"UPDATE_TIME không hợp lệ: {s}")
    return h, m


def next_run_after(now, hhmm):
    h, m = parse_hhmm(hhmm)
    slot = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return slot if slot > now else slot + timedelta(days=1)


def missed_slot(now, hhmm, last_finished):
    """Đã qua mốc hôm nay mà lần cập nhật gần nhất lại trước mốc đó -> cần chạy bù."""
    h, m = parse_hhmm(hhmm)
    slot = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if now < slot:
        return False
    if not last_finished:
        return True
    try:
        return datetime.fromisoformat(last_finished) < slot
    except ValueError:
        return True


class DailyScheduler(threading.Thread):
    """Lịch chạy mỗi ngày lúc UPDATE_TIME (mặc định 12:00) trong tiến trình web server.
    Không phụ thuộc hệ điều hành (Windows / Linux / macOS)."""

    def __init__(self, manager, at=None, catch_up=None):
        super().__init__(daemon=True, name="hust-scheduler")
        self.manager = manager
        self.at = at or config.UPDATE_TIME
        parse_hhmm(self.at)  # kiểm tra định dạng ngay khi khởi động
        self.catch_up = config.UPDATE_CATCH_UP if catch_up is None else catch_up
        self.stop_event = threading.Event()
        self.next_run = next_run_after(datetime.now(), self.at)

    def run(self):
        st = last_status()
        if self.catch_up and missed_slot(datetime.now(), self.at, st and st.get("finished_at")):
            self.stop_event.wait(15)  # để server khởi động xong rồi mới chạy bù
            if not self.stop_event.is_set():
                self.manager.start(trigger="chạy bù lịch " + self.at)
        while not self.stop_event.is_set():
            self.next_run = next_run_after(datetime.now(), self.at)
            # ngủ từng quãng ngắn để còn dừng được và không lệch giờ khi máy ngủ/thức
            while not self.stop_event.is_set() and datetime.now() < self.next_run:
                self.stop_event.wait(min(30.0, max(0.5, (self.next_run - datetime.now()).total_seconds())))
            if self.stop_event.is_set():
                break
            self.manager.start(trigger="lịch " + self.at)

    def stop(self):
        self.stop_event.set()
