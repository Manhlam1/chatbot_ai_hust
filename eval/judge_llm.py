"""Client gọi LLM chấm điểm / sinh bộ test (tương thích OpenAI API).

Đọc biến môi trường từ .env:
- JUDGE_BASE_URL, JUDGE_API_KEY, JUDGE_MODEL (nếu để trống sẽ tự rơi về LLM_BASE_URL, LLM_API_KEY, LLM_MODEL)
- EVAL_SLEEP: số giây nghỉ giữa các lần gọi (mặc định 0, hữu ích với gói miễn phí Gemini/Groq)

Lưu ý bảo mật: không bao giờ in API key ra màn hình hay ghi vào file log/kết quả.
"""
import json
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

_JSON_BLOCK_RE = re.compile(r"\{.*\}", flags=re.DOTALL)


def _env(name, fallback=""):
    return os.getenv(name, "").strip() or os.getenv(fallback, "").strip() if fallback else os.getenv(name, "").strip()


def _is_retryable(err):
    """Kiểm tra lỗi tạm thời (429 rate limit, 5xx máy chủ, timeout/kết nối) nên thử lại."""
    status = getattr(err, "status_code", None)
    if status in (408, 409, 429) or (isinstance(status, int) and status >= 500):
        return True
    name = type(err).__name__.lower()
    msg = str(err).lower()
    if any(k in name for k in ("ratelimit", "timeout", "connection", "internalserver", "apistatus")):
        return True
    return any(k in msg for k in ("429", "rate limit", "quota", "resource_exhausted", "500", "502", "503", "504", "timed out"))


def extract_json(text):
    """Bóc đối tượng JSON đầu tiên từ văn bản trả về (kể cả khi model bọc trong ```json ... ```)."""
    if not text:
        raise ValueError("Phản hồi rỗng, không thể parse JSON")
    s = text.strip()
    # Bỏ khung code block nếu có
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.IGNORECASE)
        s = re.sub(r"\s*```$", "", s)
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    m = _JSON_BLOCK_RE.search(s)
    if not m:
        raise ValueError(f"Không tìm thấy khối JSON hợp lệ trong phản hồi: {s[:200]}")
    # Thử parse từ dấu '{' đầu tiên đến dấu '}' khớp bằng raw_decode
    decoder = json.JSONDecoder()
    start = s.find("{")
    while start != -1:
        try:
            obj, _ = decoder.raw_decode(s[start:])
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass
        start = s.find("{", start + 1)
    raise ValueError(f"Không thể parse JSON từ phản hồi: {s[:200]}")


class JudgeLLM:
    """Wrapper gọi LLM cho tác vụ eval có retry backoff và nghỉ giữa các request."""

    def __init__(self, base_url=None, api_key=None, model=None, sleep=None, timeout=180.0, max_retries=6):
        self.base_url = (base_url or _env("JUDGE_BASE_URL", "LLM_BASE_URL")).strip()
        self._api_key = (api_key or _env("JUDGE_API_KEY", "LLM_API_KEY")).strip()
        self.model = (model or _env("JUDGE_MODEL", "LLM_MODEL")).strip()
        missing = [k for k, v in (("JUDGE_BASE_URL/LLM_BASE_URL", self.base_url),
                                  ("JUDGE_API_KEY/LLM_API_KEY", self._api_key),
                                  ("JUDGE_MODEL/LLM_MODEL", self.model)) if not v]
        if missing:
            raise RuntimeError(f"Thiếu cấu hình Judge LLM trong .env: {', '.join(missing)}")
        self.sleep = float(os.getenv("EVAL_SLEEP", "0")) if sleep is None else float(sleep)
        self.max_retries = int(max_retries)
        self.client = OpenAI(base_url=self.base_url, api_key=self._api_key, timeout=timeout, max_retries=0)
        self._last_call = 0.0
        self._use_completion_tokens = False
        self._omit_temperature = False

    @property
    def name(self):
        return f"judge:{self.model}"

    def _pace(self):
        if self.sleep > 0 and self._last_call > 0:
            wait = self.sleep - (time.time() - self._last_call)
            if wait > 0:
                time.sleep(wait)

    def _build_kwargs(self, messages, temperature, max_tokens):
        kw = {"model": self.model, "messages": messages}
        if self._use_completion_tokens:
            # Model đời mới tính cả reasoning tokens vào max_completion_tokens nên cần ngân sách dư
            kw["max_completion_tokens"] = max(int(max_tokens), 2000)
        else:
            kw["max_tokens"] = max_tokens
        if not self._omit_temperature and temperature is not None:
            kw["temperature"] = temperature
        return kw

    def chat(self, prompt, system=None, temperature=0.0, max_tokens=800):
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        delay = 2.0
        attempt = 0
        last_err = None
        while True:
            self._pace()
            self._last_call = time.time()
            try:
                resp = self.client.chat.completions.create(
                    **self._build_kwargs(messages, temperature, max_tokens)
                )
                choice = resp.choices[0]
                text = (choice.message.content or "").strip()
                if not text and getattr(choice, "finish_reason", None) == "length":
                    raise RuntimeError(
                        f"Gọi {self.name} trả về rỗng vì hết ngân sách token (finish_reason=length), hãy tăng max_tokens."
                    )
                return text
            except RuntimeError:
                raise
            except Exception as e:
                last_err = e
                status = getattr(e, "status_code", None)
                is_bad_req = status == 400 or type(e).__name__ == "BadRequestError"
                if is_bad_req:
                    msg = str(e).lower()
                    if "max_tokens" in msg and "max_completion_tokens" in msg and not self._use_completion_tokens:
                        self._use_completion_tokens = True
                        print("[judge] model không hỗ trợ max_tokens, tự chuyển sang max_completion_tokens.", file=sys.stderr)
                        continue
                    if "temperature" in msg and not self._omit_temperature:
                        self._omit_temperature = True
                        print("[judge] model không hỗ trợ temperature tuỳ chỉnh, tự bỏ tham số temperature.", file=sys.stderr)
                        continue
                attempt += 1
                if attempt >= self.max_retries or not _is_retryable(e):
                    raise RuntimeError(f"Gọi {self.name} thất bại: {type(e).__name__}: {e}") from None
                print(f"[retry {attempt}/{self.max_retries}] {type(e).__name__}, đợi {delay:.0f}s...", file=sys.stderr)
                time.sleep(delay)
                delay = min(delay * 2.0, 64.0)

    def chat_json(self, prompt, system=None, temperature=0.0, max_tokens=800):
        """Gọi LLM yêu cầu trả JSON và parse thành dict. Thử lại 1 lần nếu model trả sai định dạng."""
        sys_msg = (system or "") + ("\n" if system else "") + (
            "Luôn trả về DUY NHẤT một đối tượng JSON hợp lệ, không thêm lời giải thích ngoài JSON."
        )
        raw = self.chat(prompt, system=sys_msg, temperature=temperature, max_tokens=max_tokens)
        try:
            return extract_json(raw)
        except ValueError:
            # Nhắc lại ngắn gọn để sửa định dạng JSON
            fix_prompt = f"{prompt}\n\nLưu ý quan trọng: CHỈ in một đối tượng JSON hợp lệ duy nhất."
            raw2 = self.chat(fix_prompt, system=sys_msg, temperature=0.0, max_tokens=max_tokens)
            return extract_json(raw2)


_JUDGE = None


def get_judge(sleep=None):
    """Lấy instance JudgeLLM dùng chung."""
    global _JUDGE
    if _JUDGE is None or sleep is not None:
        _JUDGE = JudgeLLM(sleep=sleep)
    return _JUDGE
