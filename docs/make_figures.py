"""Sinh bộ 8 biểu đồ & sơ đồ chất lượng cao (300 DPI) cho slide báo cáo HUST News RAG.

Toàn bộ số liệu lấy trực tiếp từ snapshot data/hust.db (eval/data/testset_meta.json)
và kết quả đánh giá 7 cấu hình (eval/results/report.md, 130/130 câu, 0 lỗi).

Chạy:
    python docs/make_figures.py
"""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon
import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUT_DIR = Path(__file__).resolve().parent / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Bảng màu chủ đạo (Đỏ Bách khoa + Xanh navy + Xám trung tính)
RED = "#B91C1C"
RED_LIGHT = "#FEE2E2"
RED_MID = "#EF4444"
NAVY = "#0F172A"
NAVY_MID = "#1E3A5F"
BLUE = "#2563EB"
BLUE_LIGHT = "#DBEAFE"
TEAL = "#0F766E"
TEAL_LIGHT = "#CCFBF1"
AMBER = "#D97706"
AMBER_LIGHT = "#FEF3C7"
SLATE = "#475569"
SLATE_LIGHT = "#94A3B8"
GRID = "#E2E8F0"
BG_CARD = "#F8FAFC"
BORDER = "#CBD5E1"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
    "axes.edgecolor": BORDER,
    "axes.linewidth": 0.9,
    "axes.titleweight": "bold",
    "axes.titlesize": 13,
    "axes.labelcolor": NAVY,
    "xtick.color": SLATE,
    "ytick.color": SLATE,
    "text.color": NAVY,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "savefig.dpi": 300,
})


def _box(ax, x, y, w, h, title, sub="", fc="white", ec=NAVY_MID, lw=1.4,
         title_color=NAVY, sub_color=SLATE, title_size=9.8, sub_size=8.0, radius=0.018):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.008,rounding_size={radius}",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3,
    )
    ax.add_patch(patch)
    if sub:
        ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color, zorder=4)
        ax.text(x + w / 2, y + h * 0.30, sub, ha="center", va="center",
                fontsize=sub_size, color=sub_color, linespacing=1.25, zorder=4)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color, zorder=4)


def _arrow(ax, x1, y1, x2, y2, color=SLATE, lw=1.6, ls="-", rad=0.0, label="", lx=None, ly=None):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=6,head_width=3.6",
        connectionstyle=f"arc3,rad={rad}",
        color=color, linewidth=lw, linestyle=ls, zorder=2,
    )
    ax.add_patch(arr)
    if label:
        ax.text(lx if lx is not None else (x1 + x2) / 2,
                ly if ly is not None else (y1 + y2) / 2,
                label, fontsize=7.6, color=color, ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.9), zorder=5)


def save(fig, name):
    p = OUT_DIR / name
    fig.savefig(p, dpi=300, bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)
    print(f"Saved: {p.name}")


# ------------------------------------------------------------------ 1. Kiến trúc tổng thể
def make_fig1_architecture():
    fig, ax = plt.subplots(figsize=(14, 7.0))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.955, "KIẾN TRÚC TỔNG THỂ HỆ THỐNG HUST NEWS RAG",
            ha="center", va="center", fontsize=15.5, fontweight="bold", color=NAVY)
    ax.text(0.5, 0.915, "Hai luồng độc lập: Thu thập & lập chỉ mục tăng dần (Offline)  •  Hỏi đáp RAG thời gian thực (Online)",
            ha="center", va="center", fontsize=9.8, color=SLATE)

    # Khung Offline
    off = FancyBboxPatch((0.02, 0.54), 0.96, 0.33, boxstyle="round,pad=0.01,rounding_size=0.02",
                         fc="#F8FAFC", ec="#CBD5E1", lw=1.2, ls="--", zorder=1)
    ax.add_patch(off)
    ax.text(0.038, 0.842, "1. LUỒNG OFFLINE — THU THẬP & LẬP CHỈ MỤC (update.py • lịch 12:00 hằng ngày)",
            fontsize=9.5, fontweight="bold", color=NAVY_MID)

    _box(ax, 0.04, 0.63, 0.135, 0.16, "hust.edu.vn", "15 chuyên mục\ntối đa 50 bài/mục", fc=RED_LIGHT, ec=RED, title_color=RED)
    _box(ax, 0.21, 0.63, 0.155, 0.16, "Crawler & Bảng", "requests + BS4\nkhử trùng ID · delay 1–2s", fc="white", ec=NAVY_MID)
    _box(ax, 0.40, 0.63, 0.155, 0.16, "Tệp đính kèm", "pdfplumber · python-docx\nđọc trong RAM -> Markdown", fc="white", ec=NAVY_MID)
    _box(ax, 0.59, 0.63, 0.16, 0.16, "Cắt đoạn (Chunk)", "text ~400 từ (ov 50)\nbảng ≤250 từ + header", fc="white", ec=TEAL)
    _box(ax, 0.785, 0.70, 0.175, 0.105, "Embedding (Vector)", "multilingual-e5-small\n384d (chuẩn hoá L2)", fc=BLUE_LIGHT, ec=BLUE, title_size=9.2)
    _box(ax, 0.785, 0.57, 0.175, 0.105, "BM25 (Tiếng Việt)", "pyvi (word+syllable)\n+ number_tokens", fc=TEAL_LIGHT, ec=TEAL, title_size=9.2)

    _arrow(ax, 0.183, 0.71, 0.202, 0.71)
    _arrow(ax, 0.373, 0.71, 0.392, 0.71)
    _arrow(ax, 0.563, 0.71, 0.582, 0.71)
    _arrow(ax, 0.758, 0.735, 0.777, 0.752)
    _arrow(ax, 0.758, 0.68, 0.777, 0.622)

    # Kho SQLite ở giữa
    _box(ax, 0.24, 0.395, 0.52, 0.105,
         "data/hust.db — 1 file SQLite duy nhất (WAL + FTS5)",
         "articles (407)  •  attachments (451)  •  chunks (3.215)  •  vectors float32  •  fts_word_syllable  •  31.3 MB",
         fc=AMBER_LIGHT, ec=AMBER, lw=1.8, title_size=10.0, sub_size=7.7)
    _arrow(ax, 0.87, 0.562, 0.768, 0.455, color=AMBER, lw=1.7, label="cập nhật tăng dần", lx=0.845, ly=0.495)
    _arrow(ax, 0.477, 0.622, 0.477, 0.508, color=SLATE, lw=1.3)

    # Khung Online
    on = FancyBboxPatch((0.02, 0.04), 0.96, 0.31, boxstyle="round,pad=0.01,rounding_size=0.02",
                        fc="#FFFDFD", ec="#FECACA", lw=1.2, ls="--", zorder=1)
    ax.add_patch(on)
    ax.text(0.038, 0.322, "2. LUỒNG ONLINE — HỎI ĐÁP RAG (rag/ask.py • FastAPI + SSE streaming)",
            fontsize=9.5, fontweight="bold", color=RED)

    _box(ax, 0.04, 0.10, 0.125, 0.165, "Người dùng", "Web UI (3 tab)\nhoặc CLI", fc=RED_LIGHT, ec=RED, title_color=RED)
    _box(ax, 0.195, 0.10, 0.145, 0.165, "Tiền xử lý câu hỏi", "condense (3 lượt)\ndecompose (≤3 câu con)", fc="white", ec=NAVY_MID, title_size=9.2)
    _box(ax, 0.37, 0.10, 0.155, 0.165, "Tầng 1: Hybrid", "0.6×Vector + 0.4×BM25\nlấy Top 15 ứng viên", fc=BLUE_LIGHT, ec=BLUE, title_size=9.3)
    _box(ax, 0.555, 0.10, 0.155, 0.165, "Tầng 2: Rerank", "0.7×CE + 0.3×Hybrid\n+ Recency -> Top 5", fc=TEAL_LIGHT, ec=TEAL, title_size=9.3)
    _box(ax, 0.74, 0.10, 0.115, 0.165, "LLM", "Qwen 2.5 7B\n(Ollama) / API", fc=RED, ec=RED, title_color="white", sub_color="#FEE2E2", title_size=9.8)
    _box(ax, 0.88, 0.10, 0.085, 0.165, "Trả lời", "kèm [n]\n+ link gốc", fc=RED_LIGHT, ec=RED, title_color=RED, title_size=9.2)

    _arrow(ax, 0.173, 0.182, 0.187, 0.182)
    _arrow(ax, 0.348, 0.182, 0.362, 0.182)
    _arrow(ax, 0.533, 0.182, 0.547, 0.182)
    _arrow(ax, 0.718, 0.182, 0.732, 0.182, label="linearize\nbảng", lx=0.725, ly=0.285)
    _arrow(ax, 0.863, 0.182, 0.872, 0.182)
    _arrow(ax, 0.447, 0.387, 0.447, 0.273, color=AMBER, lw=1.6, ls="--", label="truy vấn", lx=0.492, ly=0.368)
    _arrow(ax, 0.632, 0.387, 0.632, 0.273, color=AMBER, lw=1.6, ls="--", label="đọc text top 15", lx=0.702, ly=0.368)

    ax.text(0.84, 0.062, "*Bước verify (tự soát) mặc định TẮT cho Qwen 7B", fontsize=7.6, style="italic", color=SLATE, ha="center")
    save(fig, "fig1_architecture.png")


# ------------------------------------------------------------------ 2. Cơ cấu kho dữ liệu
def make_fig2_data_corpus():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9), gridspec_kw={"width_ratios": [1.0, 1.25]})
    fig.suptitle("Cơ cấu kho dữ liệu snapshot (407 bài viết • 2016–2026 • data/hust.db = 31.3 MB)",
                 fontsize=13.5, fontweight="bold", y=0.98)

    # Donut 3.215 chunks
    labels = ["Bảng số liệu\n(table)", "Văn bản bài viết\n(text)", "Tệp đính kèm\n(attachment)"]
    sizes = [1369, 1114, 732]
    colors = [RED, NAVY_MID, TEAL]
    wedges, texts, autotexts = ax1.pie(
        sizes, labels=labels, colors=colors, startangle=90, counterclock=False,
        autopct=lambda p: f"{p:.1f}%\n({int(round(p * sum(sizes) / 100)):,})".replace(",", "."),
        pctdistance=0.76, labeldistance=1.15,
        wedgeprops=dict(width=0.48, edgecolor="white", linewidth=2.2),
        textprops=dict(fontsize=9.1, color=NAVY),
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontweight("bold")
        at.set_fontsize(7.9)
    ax1.text(0, 0, "3.215\nđoạn văn\n(100% embedded)", ha="center", va="center",
             fontsize=9.3, fontweight="bold", color=NAVY)
    ax1.set_title("Phân bố 3.215 chunks theo loại", pad=12)

    # Bar 451 attachments
    cats = ["Quá dung lượng (>20 MB)", "Lỗi tải / đọc (error)", "File .doc cũ (cần LibreOffice)",
            "PDF scan ảnh (no_text)", "Đọc thành công (ok)"]
    vals = [1, 2, 26, 52, 370]
    bcols = [SLATE_LIGHT, RED_MID, AMBER, "#F59E0B", TEAL]
    bars = ax2.barh(cats, vals, color=bcols, height=0.58, edgecolor="none")
    ax2.set_xlim(0, 445)
    ax2.grid(axis="x", color=GRID, linestyle="--", linewidth=0.8)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    for b, v in zip(bars, vals):
        ax2.text(v + 7, b.get_y() + b.get_height() / 2,
                 f"{v}  ({v / 451 * 100:.1f}%)", va="center", fontsize=9.3, fontweight="bold", color=NAVY)
    ax2.set_xlabel("Số tệp đính kèm (tổng 451 file)")
    ax2.set_title("Trạng thái xử lý 451 tệp đính kèm PDF/DOCX", pad=12)

    fig.tight_layout(rect=[0, 0, 1, 0.93])
    save(fig, "fig2_data_corpus.png")


# ------------------------------------------------------------------ 3. Ví dụ biến đổi bảng thật
def make_fig3_table_transform():
    fig, ax = plt.subplots(figsize=(13.6, 5.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.94, "QUY TRÌNH XỬ LÝ BẢNG BIỂU THỰC TẾ (TỪ BÀI TUYỂN DỤNG HUST ĐỢT 2/2026)",
            ha="center", va="center", fontsize=13.5, fontweight="bold", color=NAVY)
    ax.text(0.5, 0.885, "Ví dụ thật từ data/hust.db (hust-su-kien-noi-bat-654834#1) — giữ nguyên quan hệ hàng–cột cho mô hình nhỏ (Qwen 7B)",
            ha="center", va="center", fontsize=9.0, color=SLATE)

    # Card 1: Bảng gốc HTML
    c1 = FancyBboxPatch((0.02, 0.10), 0.285, 0.72, boxstyle="round,pad=0.01,rounding_size=0.02",
                        fc=BG_CARD, ec=NAVY_MID, lw=1.4)
    ax.add_patch(c1)
    ax.text(0.162, 0.775, "1. Bảng gốc (HTML / PDF)", ha="center", fontsize=10.5, fontweight="bold", color=NAVY_MID)
    ax.text(0.036, 0.705, "4. Vị trí và số lượng tuyển dụng đợt 2/2026", fontsize=7.9, fontweight="bold", color=NAVY)

    cols = [0.036, 0.068, 0.175, 0.253, 0.290]
    headers = ["TT", "Tên đơn vị", "Vị trí tuyển dụng", "SL"]
    rows = [
        ["1", "Trường CNTT & TT", "Khoa học máy tính", "01"],
        ["2", "Trường Điện - Điện tử", "Kỹ thuật Điện", "01"],
        ["2", "Trường Điện - Điện tử", "Kỹ thuật Y sinh", "01"],
        ["3", "Trường Vật liệu", "Kỹ thuật Dệt", "01"],
    ]
    y_top, rh = 0.655, 0.088
    for j, h in enumerate(headers):
        rect = plt.Rectangle((cols[j], y_top - rh), cols[j + 1] - cols[j], rh, fc=NAVY_MID, ec="white", lw=0.8)
        ax.add_patch(rect)
        ax.text((cols[j] + cols[j + 1]) / 2, y_top - rh / 2, h, color="white", fontsize=6.8,
                fontweight="bold", ha="center", va="center")
    for i, r in enumerate(rows):
        yy = y_top - (i + 2) * rh
        fc = "white" if i % 2 == 0 else "#EFF6FF"
        for j, val in enumerate(r):
            rect = plt.Rectangle((cols[j], yy), cols[j + 1] - cols[j], rh, fc=fc, ec=BORDER, lw=0.7)
            ax.add_patch(rect)
            ax.text((cols[j] + cols[j + 1]) / 2, yy + rh / 2, val, color=NAVY, fontsize=6.9,
                    ha="center", va="center")
    ax.text(0.162, 0.155, "Nếu làm phẳng thông thường:\n\"1\", \"Trường CNTT\", \"01\" -> mất liên kết!",
            ha="center", va="center", fontsize=7.7, style="italic", color=RED)

    # Card 2: Markdown chunk
    c2 = FancyBboxPatch((0.355, 0.10), 0.295, 0.72, boxstyle="round,pad=0.01,rounding_size=0.02",
                        fc=BG_CARD, ec=TEAL, lw=1.4)
    ax.add_patch(c2)
    ax.text(0.502, 0.775, "2. Chunk Markdown (rag/chunk.py)", ha="center", fontsize=10.5, fontweight="bold", color=TEAL)
    md_code = (
        "[Thông báo tuyển dụng Đề án Tạo nguồn...]\n"
        "(2026-08-28)  ← gắn tiêu đề + ngày\n\n"
        "4. Vị trí và số lượng tuyển dụng đợt 2/2026\n"
        "| TT | Tên đơn vị | Vị trí | SL |\n"
        "|---|---|---|---|\n"
        "| 1 | Trường CNTT & TT | KHMT | 01 |\n"
        "| 2 | Trường Điện - ĐT | KT Điện | 01 |\n"
        "| 2 | Trường Điện - ĐT | KT Y sinh | 01 |\n"
        "| 3 | Trường Vật liệu | KT Dệt | 01 |"
    )
    ax.text(0.368, 0.48, md_code, fontsize=7.5, family="Consolas", color=NAVY,
            va="center", linespacing=1.45,
            bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=BORDER, lw=0.8))
    ax.text(0.502, 0.155, "Lưu trong SQLite (≤ 250 từ/đoạn)\nLuôn lặp lại chú thích + hàng tiêu đề cột",
            ha="center", va="center", fontsize=7.8, color=TEAL, fontweight="bold")

    # Card 3: Linearize tables
    c3 = FancyBboxPatch((0.70, 0.10), 0.28, 0.72, boxstyle="round,pad=0.01,rounding_size=0.02",
                        fc="#FFF5F5", ec=RED, lw=1.4)
    ax.add_patch(c3)
    ax.text(0.84, 0.775, "3. Đưa vào LLM (linearize_tables)", ha="center", fontsize=10.5, fontweight="bold", color=RED)
    lin_code = (
        "BẢNG (cột: TT | Tên đơn vị |\n"
        "      Vị trí tuyển dụng | Số lượng)\n\n"
        "- TT: 1; Tên đơn vị: Trường CNTT & TT;\n"
        "  Vị trí: Khoa học máy tính; SL: 01\n\n"
        "- TT: 2; Tên đơn vị: Trường Điện - ĐT;\n"
        "  Vị trí: Kỹ thuật Điện; SL: 01\n\n"
        "- TT: 2; Tên đơn vị: Trường Điện - ĐT;\n"
        "  Vị trí: Kỹ thuật Y sinh; SL: 01"
    )
    ax.text(0.713, 0.48, lin_code, fontsize=7.5, family="Consolas", color=NAVY,
            va="center", linespacing=1.38,
            bbox=dict(boxstyle="round,pad=0.45", fc="white", ec="#FECACA", lw=0.8))
    ax.text(0.84, 0.155, "Mỗi con số đi kèm đúng tên cột,\nbỏ ô trống -> giảm đọc lệch cột ở Qwen 7B",
            ha="center", va="center", fontsize=7.8, color=RED, fontweight="bold")

    _arrow(ax, 0.312, 0.46, 0.348, 0.46, color=NAVY_MID, lw=2.2)
    _arrow(ax, 0.658, 0.46, 0.692, 0.46, color=TEAL, lw=2.2)
    save(fig, "fig3_table_transform.png")


# ------------------------------------------------------------------ 4. Phễu tìm kiếm 2 tầng
def make_fig4_retrieval_funnel():
    fig, ax = plt.subplots(figsize=(12.6, 5.6))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.94, "PHỄU TÌM KIẾM 2 TẦNG (HYBRID RETRIEVAL + CROSS-ENCODER RERANK)",
            ha="center", va="center", fontsize=13.5, fontweight="bold", color=NAVY)

    stages = [
        (0.74, 0.13, 0.78, 0.69, NAVY, "KHO DỮ LIỆU: 3.215 ĐOẠN VĂN (407 BÀI + 370 FILE)",
         "Lưu sẵn vector float32 + chỉ mục BM25 FTS5 trong SQLite"),
        (0.57, 0.13, 0.69, 0.59, BLUE, "TẦNG 1A: TOP 100 VECTOR  +  TẦNG 1B: TOP 100 BM25",
         "multilingual-e5-small (cosine)  |  SQLite FTS5 + pyvi + number_tokens"),
        (0.40, 0.13, 0.59, 0.49, NAVY_MID, "TRỘN HYBRID  →  TOP 15 ỨNG VIÊN",
         "hybrid = 0.6 × vector_norm + 0.4 × bm25_norm  (chuẩn hoá 0..1)"),
        (0.23, 0.13, 0.49, 0.40, TEAL, "TẦNG 2: CROSS-ENCODER RERANK",
         "0.7 × rerank_norm + 0.3 × hybrid_norm + Recency"),
        (0.06, 0.13, 0.40, 0.33, RED, "TOP 5 ĐOẠN → LLM",
         "≤ 2 đoạn/bài (bypass ≥ 0.8) · xoay vòng đa câu con"),
    ]
    cx = 0.42
    for y, h, wt, wb, col, title, sub in stages:
        pts = [(cx - wt / 2, y + h), (cx + wt / 2, y + h), (cx + wb / 2, y), (cx - wb / 2, y)]
        ax.add_patch(Polygon(pts, closed=True, facecolor=col, edgecolor="white", linewidth=2.2))
        ax.text(cx, y + h * 0.62, title, ha="center", va="center", color="white", fontsize=9.6, fontweight="bold")
        ax.text(cx, y + h * 0.27, sub, ha="center", va="center", color="#F1F5F9", fontsize=7.9)

    # Nhãn chú thích bên phải (có mũi tên ngắn nối vào tầng tương ứng)
    ax.text(0.825, 0.635, "Chỉ ~0.13s/câu\n(nếu tắt Rerank)", fontsize=8.4, color=BLUE, fontweight="bold",
            va="center", bbox=dict(boxstyle="round,pad=0.38", fc=BLUE_LIGHT, ec=BLUE, lw=0.9))
    _arrow(ax, 0.745, 0.635, 0.815, 0.635, color=BLUE, lw=1.2)

    ax.text(0.75, 0.295, "Tăng table Hit@1\ntừ 71.4% → 85.7%\n(+14.3%)", fontsize=8.4, color=TEAL, fontweight="bold",
            va="center", bbox=dict(boxstyle="round,pad=0.38", fc=TEAL_LIGHT, ec=TEAL, lw=0.9))
    _arrow(ax, 0.65, 0.295, 0.74, 0.295, color=TEAL, lw=1.2)

    ax.text(0.70, 0.125, "Hit@5 = 97.3%\nMRR = 0.916", fontsize=9.4, color=RED, fontweight="bold",
            va="center", bbox=dict(boxstyle="round,pad=0.40", fc=RED_LIGHT, ec=RED, lw=1.1))
    _arrow(ax, 0.608, 0.125, 0.69, 0.125, color=RED, lw=1.2)

    save(fig, "fig4_retrieval_funnel.png")


# ------------------------------------------------------------------ 5. Phân bố bộ test 130 câu
def make_fig5_testset_dist():
    fig, ax = plt.subplots(figsize=(10.8, 5.0))
    labels = ["factoid\n(sự kiện)", "number\n(số liệu)", "table\n(bảng biểu)",
              "attachment\n(PDF/DOCX)", "unanswerable\n(không có đáp án)", "multi\n(nhiều ý)"]
    x = np.arange(len(labels))
    base_vals = [34, 25, 21, 20, 15, 10]
    top_vals = [0, 0, 0, 0, 5, 0]
    cols = [NAVY_MID, BLUE, AMBER, TEAL, RED, "#7C3AED"]

    b1 = ax.bar(x, base_vals, width=0.58, color=cols, label="Câu hỏi có đáp án / near_miss")
    b2 = ax.bar(x, top_vals, width=0.58, bottom=base_vals, color=SLATE_LIGHT, hatch="//", edgecolor="white")

    # Chú thích trong cột unanswerable
    ax.text(4, 7.5, "15\nnear_miss\n(bẫy gần đúng)", ha="center", va="center", color="white", fontsize=8.0, fontweight="bold")
    ax.text(4, 17.5, "5 out-of-scope", ha="center", va="center", color=NAVY, fontsize=7.2, fontweight="bold")

    totals = [a + b for a, b in zip(base_vals, top_vals)]
    for i, t in enumerate(totals):
        ax.text(i, t + 0.9, f"{t} câu\n({t / 130 * 100:.1f}%)", ha="center", va="bottom",
                fontsize=9.0, fontweight="bold", color=NAVY)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.4)
    ax.set_ylim(0, 41)
    ax.set_ylabel("Số lượng câu hỏi")
    ax.grid(axis="y", color=GRID, linestyle="--", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_title("Phân bố bộ câu hỏi kiểm thử chuẩn (N = 130 • seed = 42 • sinh bằng gpt-6.1-terra)", pad=14)
    ax.text(0.99, 0.93, "110 câu có đáp án  |  20 câu phải từ chối\n0/130 câu dính từ phụ thuộc ngày chạy",
            transform=ax.transAxes, ha="right", va="top", fontsize=8.6, color=SLATE,
            bbox=dict(boxstyle="round,pad=0.38", fc=BG_CARD, ec=BORDER))

    fig.tight_layout()
    save(fig, "fig5_testset_dist.png")


# ------------------------------------------------------------------ 6. Ablation tầng Tìm kiếm
def make_fig6_retrieval_ablation():
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.2, 4.9))
    fig.suptitle("Thí nghiệm 1: Ablation tầng Tìm kiếm (4 cấu hình retrieval-only • 110 câu có đáp án)",
                 fontsize=13.5, fontweight="bold", y=0.99)

    names = ["Hybrid\n+ Rerank", "BM25\n+ Rerank", "Hybrid\n(no rerank)", "Vector\n+ Rerank"]
    x = np.arange(len(names))
    w = 0.36

    # (a) Hit@5 & MRR
    hit5 = [97.3, 98.2, 97.3, 92.7]
    mrr = [91.6, 90.8, 91.1, 85.2]
    r1 = ax1.bar(x - w / 2, hit5, w, color=NAVY_MID, label="Hit@5 (%)")
    r2 = ax1.bar(x + w / 2, mrr, w, color=RED, label="MRR (×100%)")
    for bars in (r1, r2):
        for b in bars:
            ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.5, f"{b.get_height():.1f}",
                     ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    ax1.set_ylim(78, 103)
    ax1.set_xticks(x); ax1.set_xticklabels(names, fontsize=8.5)
    ax1.set_title("(a) Hit@5 & MRR tổng thể")
    ax1.legend(loc="lower left", fontsize=8.2, frameon=True)
    ax1.grid(axis="y", color=GRID, ls="--"); ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False); ax1.spines["right"].set_visible(False)

    # (b) Hit@1 trên factoid vs table
    h1_fac = [97.1, 94.1, 97.1, 85.3]
    h1_tab = [85.7, 81.0, 71.4, 81.0]
    r1 = ax2.bar(x - w / 2, h1_fac, w, color=TEAL, label="factoid Hit@1 (%)")
    r2 = ax2.bar(x + w / 2, h1_tab, w, color=AMBER, label="table Hit@1 (%)")
    for bars in (r1, r2):
        for b in bars:
            ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.7, f"{b.get_height():.1f}",
                     ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    ax2.annotate("+14.3% vs\nno rerank", xy=(0 + w / 2, 89.0), xytext=(2.18, 79.0),
                 arrowprops=dict(arrowstyle="->", color=RED, lw=1.3, connectionstyle="arc3,rad=0.22"),
                 fontsize=7.3, fontweight="bold", color=RED, ha="center",
                 bbox=dict(boxstyle="round,pad=0.20", fc=RED_LIGHT, ec=RED, lw=0.7))
    ax2.set_ylim(60, 108)
    ax2.set_xticks(x); ax2.set_xticklabels(names, fontsize=8.5)
    ax2.set_title("(b) Hit@1 theo nhóm factoid vs table")
    ax2.legend(loc="upper center", ncol=2, fontsize=7.8, frameon=True)
    ax2.grid(axis="y", color=GRID, ls="--"); ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False); ax2.spines["right"].set_visible(False)

    # (c) Thời gian TB (đo đồng nhất trên cùng CPU máy RTX 4060)
    lat = [2.40, 1.88, 0.13, 1.61]
    lcols = [NAVY_MID, SLATE, TEAL, SLATE_LIGHT]
    rb = ax3.bar(x, lat, width=0.52, color=lcols)
    for b in rb:
        ax3.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.06, f"{b.get_height():.2f}s",
                 ha="center", va="bottom", fontsize=8.6, fontweight="bold")
    ax3.text(2, 0.72, "Nhanh ~18×\n(cùng CPU)", ha="center", fontsize=7.8, fontweight="bold", color=TEAL,
             bbox=dict(boxstyle="round,pad=0.22", fc=TEAL_LIGHT, ec=TEAL, lw=0.7))
    ax3.set_ylim(0, 2.95)
    ax3.set_ylabel("Giây / câu")
    ax3.set_xticks(x); ax3.set_xticklabels(names, fontsize=8.5)
    ax3.set_title("(c) Thời gian tìm kiếm TB (CPU)")
    ax3.grid(axis="y", color=GRID, ls="--"); ax3.set_axisbelow(True)
    ax3.spines["top"].set_visible(False); ax3.spines["right"].set_visible(False)

    fig.text(0.5, 0.005, "Ghi chú: Cả 4 cấu hình đo đồng nhất trên cùng máy Windows (NVIDIA RTX 4060 8 GB; tầng tìm kiếm chạy CPU để chừa trọn VRAM cho LLM).",
             ha="center", fontsize=8.0, style="italic", color=SLATE)
    fig.tight_layout(rect=[0, 0.03, 1, 0.93])
    save(fig, "fig6_retrieval_ablation.png")


# ------------------------------------------------------------------ 7. Ablation 3 cấu hình Qwen
def make_fig7_qwen_ablation():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.1), gridspec_kw={"width_ratios": [1.35, 1.0]})
    fig.suptitle("Thí nghiệm 2: Ablation pipeline Qwen 2.5 7B (Ollama RTX 4060 8 GB • chấm bằng gpt-6.1-terra)",
                 fontsize=13.5, fontweight="bold", y=0.98)

    # (a) 4 chỉ số tổng thể
    cfgs = ["qwen_default\n(6.72s/câu)", "qwen_nodecompose\n(4.33s/câu)", "qwen_verify\n(8.05s/câu)"]
    x = np.arange(len(cfgs))
    w = 0.19
    series = [
        ("Accuracy (corr=2)", [75.4, 74.6, 73.8], RED),
        ("Correctness (0–1)", [78.5, 77.7, 78.8], NAVY_MID),
        ("Faithfulness (0–1)", [76.2, 79.2, 78.8], TEAL),
        ("Refusal F1", [78.3, 75.0, 78.3], AMBER),
    ]
    for idx, (lbl, vals, col) in enumerate(series):
        bars = ax1.bar(x + (idx - 1.5) * w, vals, w, color=col, label=lbl)
        for b in bars:
            ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.5, f"{b.get_height():.1f}",
                     ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax1.set_ylim(60, 88)
    ax1.set_ylabel("Điểm (%)")
    ax1.set_xticks(x); ax1.set_xticklabels(cfgs, fontsize=9.2)
    ax1.set_title("(a) So sánh 4 chỉ số tổng quan (N = 130)")
    ax1.legend(loc="upper center", ncol=4, fontsize=7.6, frameon=True)
    ax1.grid(axis="y", color=GRID, ls="--"); ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False); ax1.spines["right"].set_visible(False)

    # (b) Tác động bật/tắt QUERY_DECOMPOSE
    cats = ["multi\nAccuracy", "multi\nRecall@5", "table\nAccuracy", "False Refusal\n(càng thấp càng tốt)"]
    y = np.arange(len(cats))
    h = 0.35
    off_v = [10.0, 70.0, 57.1, 9.1]
    on_v = [40.0, 100.0, 42.9, 7.3]
    b_off = ax2.barh(y - h / 2, off_v, h, color=SLATE_LIGHT, label="Tắt decompose")
    b_on = ax2.barh(y + h / 2, on_v, h, color=RED, label="Bật decompose (mặc định)")
    for b in b_off:
        ax2.text(b.get_width() + 1.5, b.get_y() + b.get_height() / 2, f"{b.get_width():.1f}%",
                 va="center", fontsize=8.2, color=SLATE, fontweight="bold")
    for i, b in enumerate(b_on):
        diff = on_v[i] - off_v[i]
        sign = "+" if diff > 0 else ""
        ax2.text(b.get_width() + 1.5, b.get_y() + b.get_height() / 2, f"{b.get_width():.1f}% ({sign}{diff:.1f})",
                 va="center", fontsize=8.2, color=RED if i != 2 else AMBER, fontweight="bold")
    ax2.set_yticks(y); ax2.set_yticklabels(cats, fontsize=8.8)
    ax2.set_xlim(0, 130)
    ax2.set_xlabel("Tỉ lệ (%)")
    ax2.set_title("(b) Đánh đổi của QUERY_DECOMPOSE")
    ax2.legend(loc="lower right", fontsize=8.2, frameon=True)
    ax2.grid(axis="x", color=GRID, ls="--"); ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False); ax2.spines["right"].set_visible(False)

    fig.tight_layout(rect=[0, 0, 1, 0.93])
    save(fig, "fig7_qwen_ablation.png")


# ------------------------------------------------------------------ 8. Hit@5 vs Accuracy (Hero chart)
def make_fig8_hit_vs_accuracy():
    fig, ax = plt.subplots(figsize=(11.6, 5.6))
    groups = [
        "table (n=21)\nBảng số liệu",
        "multi (n=10)\nNhiều ý (2 bài)",
        "attachment (n=20)\nPDF / DOCX",
        "number (n=25)\nSố liệu / mốc ngày",
        "unanswerable (n=20)\nTừ chối đúng (18/20)",
        "factoid (n=34)\nSự kiện / nhân vật",
    ]
    hit5 = [100.0, 100.0, 95.0, 92.0, np.nan, 100.0]
    acc = [42.9, 40.0, 70.0, 88.0, 90.0, 91.2]

    y = np.arange(len(groups))
    h = 0.36

    for i in range(len(groups)):
        if not np.isnan(hit5[i]):
            ax.barh(y[i] + h / 2, hit5[i], h, color=NAVY_MID, label="Hit@5 — Tìm trúng bài nguồn (%)" if i == 0 else "")
            ax.text(hit5[i] + 1.2, y[i] + h / 2, f"{hit5[i]:.1f}%", va="center", fontsize=8.8, fontweight="bold", color=NAVY_MID)
            bar_y = y[i] - h / 2
            bar_col = RED if i == 0 else "#DC2626"
        else:
            bar_y = y[i]
            bar_col = TEAL
        ax.barh(bar_y, acc[i], h, color=bar_col,
                label="Accuracy (corr=2) — Trả lời đúng hoàn toàn (%)" if i == 0 else ("Từ chối đúng câu bẫy (%)" if i == 4 else ""))

        # Với các nhóm có vẽ mũi tên khoảng hụt, đặt nhãn Accuracy vào trong thanh đỏ để không đè lên mũi tên
        if i in (0, 1, 2):
            ax.text(acc[i] - 1.5, bar_y, f"{acc[i]:.1f}%", va="center", ha="right",
                    fontsize=8.8, fontweight="bold", color="white")
            gap = hit5[i] - acc[i]
            ax.annotate("", xy=(acc[i] + 0.4, bar_y), xytext=(hit5[i] - 0.4, bar_y),
                        arrowprops=dict(arrowstyle="<->", color=AMBER, lw=1.4, ls=":"))
            ax.text((acc[i] + hit5[i]) / 2, bar_y, f"hụt {gap:.1f}%",
                    ha="center", va="center", fontsize=7.7, fontweight="bold", color="#92400E",
                    bbox=dict(boxstyle="round,pad=0.18", fc=AMBER_LIGHT, ec=AMBER, lw=0.75))
        else:
            ax.text(acc[i] + 1.2, bar_y, f"{acc[i]:.1f}%", va="center", fontsize=9.0, fontweight="bold", color=bar_col)

    ax.axvline(75.4, color=RED, linestyle="--", linewidth=1.1, alpha=0.6)
    ax.text(75.4, 5.52, "TB Accuracy = 75.4%", color=RED, fontsize=8.0, fontweight="bold", ha="center")

    ax.set_yticks(y); ax.set_yticklabels(groups, fontsize=9.3)
    ax.set_xlim(0, 111)
    ax.set_ylim(-0.6, 5.75)
    ax.set_xlabel("Tỉ lệ (%)")
    ax.set_title("Khoảng cách giữa Tìm kiếm (Hit@5) và Trả lời (Accuracy) — cấu hình qwen_default (RTX 4060)", pad=16)
    ax.legend(loc="upper center", bbox_to_anchor=(0.48, -0.12), ncol=3, fontsize=8.3, frameon=True)
    ax.grid(axis="x", color=GRID, ls="--"); ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)

    ax.text(0.5, -0.24, "Kết luận: Bộ tìm kiếm đạt 92–100% ở mọi nhóm; nút thắt chính nằm ở năng lực đọc bảng và tổng hợp nhiều ý của Qwen 2.5 7B.",
            transform=ax.transAxes, ha="center", fontsize=8.6, style="italic", color=SLATE)
    fig.tight_layout()
    save(fig, "fig8_hit_vs_accuracy.png")


def main():
    make_fig1_architecture()
    make_fig2_data_corpus()
    make_fig3_table_transform()
    make_fig4_retrieval_funnel()
    make_fig5_testset_dist()
    make_fig6_retrieval_ablation()
    make_fig7_qwen_ablation()
    make_fig8_hit_vs_accuracy()
    print(f"\n[xong] Đã tạo toàn bộ 8 hình trong {OUT_DIR}")


if __name__ == "__main__":
    main()
