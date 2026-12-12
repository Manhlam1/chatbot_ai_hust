"""Lớp gọi LLM dùng chung. Hai nhà cung cấp, đổi qua lại được từng câu hỏi:

- ollama : Qwen (hoặc model khác) chạy local qua Ollama, endpoint tương thích OpenAI (mặc định)
- api    : bất kỳ API tương thích OpenAI (OpenAI, Gemini, Groq, OpenRouter, DeepSeek...) với
           LLM_BASE_URL, LLM_API_KEY, LLM_MODEL trong .env   ("openai" là tên cũ, vẫn dùng được)

Chọn mặc định bằng LLM_PROVIDER trong .env; ghi đè bằng `--provider` (CLI) hoặc menu trên web.
Lưu ý bảo mật: không bao giờ in LLM_API_KEY ra màn hình / log / trả về cho web.
"""
import sys
import threading
from pathlib import Path

from openai import OpenAI

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

ALIASES = {"openai": "api", "qwen": "ollama", "local": "ollama"}


def normalize(provider):
    p = (provider or config.LLM_PROVIDER or "ollama").lower().strip()
    return ALIASES.get(p, p)


def providers():
    """Danh sách nhà cung cấp cho giao diện chọn (không chứa key)."""
    api_ok = bool(config.LLM_BASE_URL and config.LLM_API_KEY and config.LLM_MODEL)
    return [
        {"id": "ollama", "label": f"Qwen local ({config.OLLAMA_MODEL})", "model": config.OLLAMA_MODEL,
         "available": True, "note": "Chạy trên máy qua Ollama"},
        {"id": "api", "label": f"API ({config.LLM_MODEL or 'chưa cấu hình'})", "model": config.LLM_MODEL,
         "available": api_ok,
         "note": "API tương thích OpenAI" if api_ok else "Điền LLM_BASE_URL, LLM_API_KEY, LLM_MODEL trong .env"},
    ]


class LLM:
    def __init__(self, provider=None):
        self.provider = normalize(provider)
        if self.provider == "ollama":
            self.model = config.OLLAMA_MODEL
            self.client = OpenAI(base_url=config.OLLAMA_BASE_URL, api_key="ollama",
                                 timeout=config.LLM_TIMEOUT, max_retries=1)
        elif self.provider == "api":
            missing = [n for n in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL") if not getattr(config, n)]
            if missing:
                raise RuntimeError(f"Chưa cấu hình API: thiếu {', '.join(missing)} trong file .env")
            self.model = config.LLM_MODEL
            self.client = OpenAI(base_url=config.LLM_BASE_URL, api_key=config.LLM_API_KEY,
                                 timeout=config.LLM_TIMEOUT, max_retries=2)
        else:
            raise RuntimeError(f"LLM_PROVIDER không hợp lệ: {self.provider} (chọn ollama | api)")

    @property
    def name(self):
        return f"{self.provider}:{self.model}"

    def _kwargs(self, messages, temperature, max_tokens):
        kw = dict(model=self.model, messages=messages, max_tokens=max_tokens,
                  temperature=config.LLM_TEMPERATURE if temperature is None else temperature)
        if self.provider == "ollama":
            # Ngữ cảnh mặc định của Ollama có thể chỉ 2048-4096 token -> prompt dài bị cắt âm thầm.
            kw["extra_body"] = {"options": {"num_ctx": config.OLLAMA_NUM_CTX}}
        return kw

    def _error(self, e):
        hint = (" (Ollama đã chạy chưa? đã `ollama pull " + self.model + "` chưa?)"
                if self.provider == "ollama" else "")
        # Chỉ in loại lỗi + thông điệp, không in cấu hình (tránh lộ key)
        return RuntimeError(f"Gọi LLM {self.name} thất bại: {type(e).__name__}: {e}{hint}")

    def chat(self, messages, temperature=None, max_tokens=800):
        try:
            resp = self.client.chat.completions.create(**self._kwargs(messages, temperature, max_tokens))
        except Exception as e:
            raise self._error(e) from None
        return (resp.choices[0].message.content or "").strip()

    def stream(self, messages, temperature=None, max_tokens=800):
        """Sinh dần từng mẩu chữ (dùng cho web hiển thị câu trả lời ngay khi đang viết)."""
        try:
            resp = self.client.chat.completions.create(stream=True, **self._kwargs(messages, temperature, max_tokens))
            for ev in resp:
                if ev.choices and ev.choices[0].delta and ev.choices[0].delta.content:
                    yield ev.choices[0].delta.content
        except Exception as e:
            raise self._error(e) from None


_CACHE, _CACHE_LOCK = {}, threading.Lock()


def get_llm(provider=None):
    """LLM dùng chung theo nhà cung cấp (tạo 1 lần)."""
    p = normalize(provider)
    with _CACHE_LOCK:
        if p not in _CACHE:
            _CACHE[p] = LLM(p)
        return _CACHE[p]


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    llm = LLM(sys.argv[1] if len(sys.argv) > 1 else None)
    print(llm.name, "->", llm.chat([{"role": "user", "content": "Chào bạn, trả lời đúng 1 câu tiếng Việt."}]))
