"""Sinh bộ biểu đồ và sơ đồ chất lượng cao (300 DPI) cho báo cáo và slide HUST News RAG.

Toàn bộ số liệu lấy trực tiếp từ kho dữ liệu data/hust.db (407 bài, 3.215 đoạn)
và kết quả đánh giá 7 cấu hình trong eval/results/ (130 câu, chấm bằng gpt-6.1-terra).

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
    "axes.titlesize": 12.5,
    "axes.labelsize": 11,
    "axes.labelcolor": NAVY,
    "xtick.color": SLATE,
    "ytick.color": SLATE,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "text.color": NAVY,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "savefig.dpi": 300,
})


def vn(val, decimals=1):
    """Định dạng số thập phân theo quy ước dấu phẩy tiếng Việt."""
    return f"{val:.{decimals}f}".replace(".", ",")


def _box(ax, x, y, w, h, title, sub="", fc="white", ec=NAVY_MID, lw=1.4,
         title_color=NAVY, sub_color=SLATE, title_size=10.5, sub_size=8.8, radius=0.018):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.008,rounding_size={radius}",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3,
    )
    ax.add_patch(patch)
    if sub:
        ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color, zorder=4)
        ax.text(x + w / 2, y + h * 0.29, sub, ha="center", va="center",
                fontsize=sub_size, color=sub_color, linespacing=1.25, zorder=4)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color, zorder=4)


def _arrow(ax, x1, y1, x2, y2, color=SLATE, lw=1.6, ls="-", rad=0.0, label="", lx=None, ly=None, lsize=8.6):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=6.5,head_width=3.8",
        connectionstyle=f"arc3,rad={rad}",
        color=color, linewidth=lw, linestyle=ls, zorder=2,
    )
    ax.add_patch(arr)
    if label:
        ax.text(lx if lx is not None else (x1 + x2) / 2,
                ly if ly is not None else (y1 + y2) / 2,
                label, fontsize=lsize, color=color, ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.92), zorder=5)


def save(fig, name):
    p = OUT_DIR / name
    fig.savefig(p, dpi=300, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    print(f"Saved: {p.name}")


# ------------------------------------------------------------------ 1. Kiến trúc tổng thể
def make_fig1_architecture():
    fig, ax = plt.subplots(figsize=(13.6, 6.4))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 0.94)
    ax.axis("off")

    # Khung Offline
    off = FancyBboxPatch((0.018, 0.56), 0.964, 0.355, boxstyle="round,pad=0.01,rounding_size=0.02",
                         fc="#F8FAFC", ec="#CBD5E1", lw=1.2, ls="--", zorder=1)
    ax.add_patch(off)
    ax.text(0.036, 0.885, "1. Luồng thu thập và lập chỉ mục tăng dần (Offline)",
            fontsize=10.8, fontweight="bold", color=NAVY_MID)

    _box(ax, 0.036, 0.64, 0.132, 0.18, "hust.edu.vn", "15 chuyên mục\ntối đa 50 bài/mục", fc=RED_LIGHT, ec=RED, title_color=RED)
    _box(ax, 0.200, 0.64, 0.150, 0.18, "Thu thập & bảng", "HTML tĩnh\nkhử trùng ID", fc="white", ec=NAVY_MID)
    _box(ax, 0.382, 0.64, 0.155, 0.18, "Tệp đính kèm", "PDF, DOCX\nđọc trong RAM", fc="white", ec=NAVY_MID)
    _box(ax, 0.568, 0.64, 0.158, 0.18, "Cắt đoạn văn bản", "văn bản ~400 từ\nbảng ≤ 250 từ", fc="white", ec=TEAL)
    _box(ax, 0.748, 0.735, 0.190, 0.115, "Biểu diễn vector", "multilingual-e5-small\n384 chiều (L2)", fc=BLUE_LIGHT, ec=BLUE, title_size=10.0, sub_size=8.4)
    _box(ax, 0.748, 0.585, 0.190, 0.115, "Chỉ mục BM25", "pyvi (word+syllable)\n+ chuẩn hoá số", fc=TEAL_LIGHT, ec=TEAL, title_size=10.0, sub_size=8.4)

    _arrow(ax, 0.176, 0.73, 0.192, 0.73)
    _arrow(ax, 0.358, 0.73, 0.374, 0.73)
    _arrow(ax, 0.545, 0.73, 0.560, 0.73)
    _arrow(ax, 0.734, 0.755, 0.742, 0.785)
    _arrow(ax, 0.734, 0.700, 0.742, 0.645)

    # Kho SQLite ở giữa
    _box(ax, 0.20, 0.40, 0.52, 0.115,
         "Cơ sở dữ liệu SQLite duy nhất (WAL + FTS5)",
         "407 bài viết  •  451 tệp đính kèm  •  3.215 đoạn  •  vector float32  •  BM25  •  31,3 MB",
         fc=AMBER_LIGHT, ec=AMBER, lw=1.8, title_size=10.8, sub_size=8.6)

    # Mũi tên từ Tệp đính kèm/bài viết, BM25 và đường vuông góc sạch từ Embedding vào SQLite
    _arrow(ax, 0.460, 0.632, 0.460, 0.523, color=SLATE, lw=1.5)
    _arrow(ax, 0.810, 0.577, 0.728, 0.478, color=TEAL, lw=1.7, label="lưu chỉ mục BM25", lx=0.812, ly=0.530, lsize=8.3)
    ax.plot([0.946, 0.968, 0.968], [0.792, 0.792, 0.435], color=BLUE, lw=1.7, zorder=2)
    _arrow(ax, 0.968, 0.435, 0.728, 0.435, color=BLUE, lw=1.7, label="lưu vector", lx=0.885, ly=0.435, lsize=8.3)

    # Khung Online (đẩy nhẹ xuống dưới để mũi tên không cắt qua tiêu đề)
    on = FancyBboxPatch((0.018, 0.03), 0.964, 0.305, boxstyle="round,pad=0.01,rounding_size=0.02",
                        fc="#FFFDFD", ec="#FECACA", lw=1.2, ls="--", zorder=1)
    ax.add_patch(on)
    ax.text(0.036, 0.302, "2. Luồng hỏi đáp thời gian thực (Online)",
            fontsize=10.8, fontweight="bold", color=RED)

    _box(ax, 0.036, 0.085, 0.125, 0.175, "Người dùng", "Web (3 tab)\nhoặc dòng lệnh", fc=RED_LIGHT, ec=RED, title_color=RED)
    _box(ax, 0.188, 0.085, 0.148, 0.175, "Tiền xử lý", "viết lại câu nối tiếp\ntách ≤ 3 câu con", fc="white", ec=NAVY_MID, title_size=10.0)
    _box(ax, 0.362, 0.085, 0.162, 0.175, "Tầng 1: Hybrid", "0,6 Vector + 0,4 BM25\nlấy Top 15 ứng viên", fc=BLUE_LIGHT, ec=BLUE, title_size=10.0)
    _box(ax, 0.550, 0.085, 0.162, 0.175, "Tầng 2: Rerank", "0,7 CE + 0,3 Hybrid\n+ độ mới → Top 5", fc=TEAL_LIGHT, ec=TEAL, title_size=10.0)
    _box(ax, 0.738, 0.085, 0.122, 0.175, "Sinh câu trả lời", "Qwen2.5-7B\nhoặc API", fc=RED, ec=RED, title_color="white", sub_color="#FEE2E2", title_size=10.0)
    _box(ax, 0.884, 0.085, 0.084, 0.175, "Phản hồi", "kèm [n]\n+ link gốc", fc=RED_LIGHT, ec=RED, title_color=RED, title_size=10.0)

    _arrow(ax, 0.169, 0.172, 0.180, 0.172)
    _arrow(ax, 0.344, 0.172, 0.354, 0.172)
    _arrow(ax, 0.532, 0.172, 0.542, 0.172)
    _arrow(ax, 0.720, 0.172, 0.730, 0.172)
    _arrow(ax, 0.868, 0.172, 0.876, 0.172)

    # Mũi tên truy vấn từ SQLite xuống Tầng 1 và Tầng 2 (nằm ở x=0.443 và x=0.631, hoàn toàn bên phải tiêu đề Online!)
    _arrow(ax, 0.443, 0.392, 0.443, 0.268, color=AMBER, lw=1.7, ls="--", label="truy vấn", lx=0.492, ly=0.362, lsize=8.5)
    _arrow(ax, 0.631, 0.392, 0.631, 0.268, color=AMBER, lw=1.7, ls="--", label="đọc nội dung Top 15", lx=0.715, ly=0.362, lsize=8.5)

    save(fig, "fig1_architecture.png")


# ------------------------------------------------------------------ 2. Cơ cấu kho dữ liệu
def make_fig2_data_corpus():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.7), gridspec_kw={"width_ratios": [1.0, 1.25]})

    # Donut 3.215 đoạn văn
    labels = ["Bảng số liệu", "Văn bản bài viết", "Tệp đính kèm"]
    sizes = [1369, 1114, 732]
    colors = [RED, NAVY_MID, TEAL]
    wedges, texts, autotexts = ax1.pie(
        sizes, labels=labels, colors=colors, startangle=90, counterclock=False,
        autopct=lambda p: f"{vn(p, 1)}%\n({f'{int(round(p * sum(sizes) / 100)):,}'.replace(',', '.')})",
        pctdistance=0.75, labeldistance=1.14,
        wedgeprops=dict(width=0.48, edgecolor="white", linewidth=2.2),
        textprops=dict(fontsize=10.2, color=NAVY),
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontweight("bold")
        at.set_fontsize(8.8)
    ax1.text(0, 0, "3.215\nđoạn văn", ha="center", va="center",
             fontsize=11.0, fontweight="bold", color=NAVY)
    ax1.set_title("(a) Phân bố 3.215 đoạn theo loại", pad=12)

    # Bar 451 tệp đính kèm
    cats = ["Vượt 20 MB", "Lỗi tải / đọc", "Tệp .doc cũ",
            "PDF ảnh scan", "Đọc thành công"]
    vals = [1, 2, 26, 52, 370]
    bcols = [SLATE_LIGHT, RED_MID, AMBER, "#F59E0B", TEAL]
    bars = ax2.barh(cats, vals, color=bcols, height=0.58, edgecolor="none")
    ax2.set_xlim(0, 465)
    ax2.grid(axis="x", color=GRID, linestyle="--", linewidth=0.8)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    for b, v in zip(bars, vals):
        ax2.text(v + 7, b.get_y() + b.get_height() / 2,
                 f"{v} ({vn(v / 451 * 100, 1)}%)", va="center", fontsize=10.0, fontweight="bold", color=NAVY)
    ax2.set_xlabel("Số lượng tệp (tổng 451 tệp)")
    ax2.set_title("(b) Trạng thái xử lý tệp đính kèm", pad=12)

    fig.tight_layout()
    save(fig, "fig2_data_corpus.png")


# ------------------------------------------------------------------ 3. Minh hoạ xử lý bảng (nhất quán 100%)
def make_fig3_table_transform():
    fig, ax = plt.subplots(figsize=(13.6, 5.0))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 0.92)
    ax.axis("off")

    # Card 1: Bảng gốc (minh họa rút gọn)
    c1 = FancyBboxPatch((0.015, 0.06), 0.295, 0.80, boxstyle="round,pad=0.01,rounding_size=0.02",
                        fc=BG_CARD, ec=NAVY_MID, lw=1.4)
    ax.add_patch(c1)
    ax.text(0.162, 0.81, "1. Bảng gốc (minh họa rút gọn)", ha="center", fontsize=10.8, fontweight="bold", color=NAVY_MID)
    ax.text(0.030, 0.72, "4. Vị trí tuyển dụng đợt 2/2026", fontsize=8.8, fontweight="bold", color=NAVY)

    cols = [0.030, 0.060, 0.168, 0.268, 0.298]
    headers = ["TT", "Đơn vị", "Vị trí tuyển dụng", "SL"]
    rows = [
        ["1", "CNTT & TT", "Khoa học máy tính", "01"],
        ["2", "Điện - Điện tử", "Kỹ thuật Điện", "01"],
        ["2", "Điện - Điện tử", "Kỹ thuật Y sinh", "01"],
        ["3", "Vật liệu", "Kỹ thuật Dệt", "01"],
    ]
    y_top, rh = 0.67, 0.105
    for j, h in enumerate(headers):
        rect = plt.Rectangle((cols[j], y_top - rh), cols[j + 1] - cols[j], rh, fc=NAVY_MID, ec="white", lw=0.8)
        ax.add_patch(rect)
        ax.text((cols[j] + cols[j + 1]) / 2, y_top - rh / 2, h, color="white", fontsize=7.8,
                fontweight="bold", ha="center", va="center")
    for i, r in enumerate(rows):
        yy = y_top - (i + 2) * rh
        fc = "white" if i % 2 == 0 else "#EFF6FF"
        for j, val in enumerate(r):
            rect = plt.Rectangle((cols[j], yy), cols[j + 1] - cols[j], rh, fc=fc, ec=BORDER, lw=0.7)
            ax.add_patch(rect)
            ax.text((cols[j] + cols[j + 1]) / 2, yy + rh / 2, val, color=NAVY, fontsize=7.6,
                    ha="center", va="center")

    # Card 2: Chunk Markdown (giữ nguyên tên cột & giá trị khớp 100% Card 1 và Card 3)
    c2 = FancyBboxPatch((0.348, 0.06), 0.308, 0.80, boxstyle="round,pad=0.01,rounding_size=0.02",
                        fc=BG_CARD, ec=TEAL, lw=1.4)
    ax.add_patch(c2)
    ax.text(0.502, 0.81, "2. Đoạn bảng Markdown (≤ 250 từ)", ha="center", fontsize=10.8, fontweight="bold", color=TEAL)
    md_code = (
        "[Thông báo tuyển dụng Đề án Tạo nguồn]\n"
        "(2026-08-28)\n\n"
        "4. Vị trí tuyển dụng đợt 2/2026\n"
        "| TT | Đơn vị | Vị trí tuyển dụng | SL |\n"
        "|---|---|---|---|\n"
        "| 1 | CNTT & TT | Khoa học máy tính | 01 |\n"
        "| 2 | Điện - Điện tử | Kỹ thuật Điện | 01 |\n"
        "| 2 | Điện - Điện tử | Kỹ thuật Y sinh | 01 |\n"
        "| 3 | Vật liệu | Kỹ thuật Dệt | 01 |"
    )
    ax.text(0.360, 0.43, md_code, fontsize=7.6, family="Consolas", color=NAVY,
            va="center", linespacing=1.45,
            bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=BORDER, lw=0.8))

    # Card 3: Dạng tuyến tính đưa vào LLM
    c3 = FancyBboxPatch((0.692, 0.06), 0.292, 0.80, boxstyle="round,pad=0.01,rounding_size=0.02",
                        fc="#FFF5F5", ec=RED, lw=1.4)
    ax.add_patch(c3)
    ax.text(0.838, 0.81, "3. Dạng tuyến tính đưa vào LLM", ha="center", fontsize=10.8, fontweight="bold", color=RED)
    lin_code = (
        "BẢNG (cột: TT | Đơn vị |\n"
        "      Vị trí tuyển dụng | SL)\n\n"
        "- TT: 1; Đơn vị: CNTT & TT;\n"
        "  Vị trí tuyển dụng: Khoa học máy tính;\n"
        "  SL: 01\n\n"
        "- TT: 2; Đơn vị: Điện - Điện tử;\n"
        "  Vị trí tuyển dụng: Kỹ thuật Điện;\n"
        "  SL: 01"
    )
    ax.text(0.704, 0.43, lin_code, fontsize=7.8, family="Consolas", color=NAVY,
            va="center", linespacing=1.40,
            bbox=dict(boxstyle="round,pad=0.45", fc="white", ec="#FECACA", lw=0.8))

    _arrow(ax, 0.318, 0.46, 0.340, 0.46, color=NAVY_MID, lw=2.2)
    _arrow(ax, 0.664, 0.46, 0.684, 0.46, color=TEAL, lw=2.2)
    save(fig, "fig3_table_transform.png")


# ------------------------------------------------------------------ 4. Phễu tìm kiếm 2 tầng (cho slide)
def make_fig4_retrieval_funnel():
    fig, ax = plt.subplots(figsize=(12.2, 5.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 0.94)
    ax.axis("off")

    stages = [
        (0.74, 0.135, 0.78, 0.69, NAVY, "Kho dữ liệu: 3.215 đoạn văn (407 bài và 370 tệp đọc được)",
         "Lưu sẵn vector float32 và chỉ mục BM25 FTS5 trong SQLite"),
        (0.57, 0.135, 0.69, 0.59, BLUE, "Tầng 1: Top 100 Vector và Top 100 BM25",
         "multilingual-e5-small (cosine)  |  SQLite FTS5 + pyvi + chuẩn hoá số"),
        (0.40, 0.135, 0.59, 0.49, NAVY_MID, "Trộn Hybrid → Top 15 ứng viên",
         "0,6 × vector chuẩn hoá + 0,4 × BM25 chuẩn hoá"),
        (0.23, 0.135, 0.49, 0.40, TEAL, "Tầng 2: Cross-Encoder Rerank",
         "0,7 × điểm tái xếp hạng + 0,3 × điểm Hybrid + độ mới"),
        (0.06, 0.135, 0.40, 0.33, RED, "Top 5 đoạn → Qwen2.5-7B",
         "tối đa 2 đoạn/bài (ngoại lệ ≥ 0,8) · xoay vòng câu con"),
    ]
    cx = 0.50
    for y, h, wt, wb, col, title, sub in stages:
        pts = [(cx - wt / 2, y + h), (cx + wt / 2, y + h), (cx + wb / 2, y), (cx - wb / 2, y)]
        ax.add_patch(Polygon(pts, closed=True, facecolor=col, edgecolor="white", linewidth=2.2))
        ax.text(cx, y + h * 0.63, title, ha="center", va="center", color="white", fontsize=10.4, fontweight="bold")
        ax.text(cx, y + h * 0.27, sub, ha="center", va="center", color="#F1F5F9", fontsize=8.8)

    save(fig, "fig4_retrieval_funnel.png")


# ------------------------------------------------------------------ 5. Phân bố bộ test 130 câu
def make_fig5_testset_dist():
    fig, ax = plt.subplots(figsize=(10.6, 4.7))
    labels = ["factoid\n(sự kiện)", "number\n(số liệu)", "table\n(bảng biểu)",
              "attachment\n(PDF/DOCX)", "unanswerable\n(không đáp án)", "multi\n(nhiều ý)"]
    x = np.arange(len(labels))
    base_vals = [34, 25, 21, 20, 15, 10]
    top_vals = [0, 0, 0, 0, 5, 0]
    cols = [NAVY_MID, BLUE, AMBER, TEAL, RED, "#7C3AED"]

    ax.bar(x, base_vals, width=0.58, color=cols)
    ax.bar(x, top_vals, width=0.58, bottom=base_vals, color=SLATE_LIGHT, hatch="//", edgecolor="white")

    ax.text(4, 7.5, "15\nnear_miss", ha="center", va="center", color="white", fontsize=9.2, fontweight="bold")
    ax.text(4, 17.5, "5 ngoài phạm vi", ha="center", va="center", color=NAVY, fontsize=7.8, fontweight="bold")

    totals = [a + b for a, b in zip(base_vals, top_vals)]
    for i, t in enumerate(totals):
        ax.text(i, t + 0.8, f"{t} ({vn(t / 130 * 100, 1)}%)", ha="center", va="bottom",
                fontsize=9.8, fontweight="bold", color=NAVY)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10.0)
    ax.set_ylim(0, 40)
    ax.set_ylabel("Số lượng câu hỏi")
    ax.grid(axis="y", color=GRID, linestyle="--", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    save(fig, "fig5_testset_dist.png")


# ------------------------------------------------------------------ 6. Ablation tầng Tìm kiếm (trục tung từ 0!)
def make_fig6_retrieval_ablation():
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.2, 4.9))

    names = ["Hybrid\n+ Rerank", "BM25\n+ Rerank", "Hybrid\n(tắt Rerank)", "Vector\n+ Rerank"]
    x = np.arange(len(names))
    w = 0.27

    # (a) Hit@5 theo bài, Hit@5 theo đoạn và MRR (trục tung bắt đầu từ 0!)
    art_h5 = [97.3, 98.2, 97.3, 92.7]
    chk_h5 = [87.3, 88.2, 84.5, 78.2]
    mrr = [91.6, 90.8, 91.1, 85.2]
    r1 = ax1.bar(x - w, art_h5, w, color=NAVY_MID, label="Hit@5 bài (%)")
    r2 = ax1.bar(x, chk_h5, w, color=TEAL, label="Hit@5 đoạn (%)")
    r3 = ax1.bar(x + w, mrr, w, color=RED, label="MRR (×100)")
    for bars in (r1, r2, r3):
        for b in bars:
            ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2, vn(b.get_height(), 1),
                     ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax1.set_ylim(0, 128)
    ax1.set_ylabel("Tỉ lệ (%) / điểm ×100")
    ax1.set_xticks(x); ax1.set_xticklabels(names, fontsize=9.2)
    ax1.set_title("(a) Hit@5 (bài, đoạn) và MRR")
    ax1.legend(loc="upper center", ncol=2, fontsize=8.0, frameon=True, framealpha=0.95)
    ax1.grid(axis="y", color=GRID, ls="--"); ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False); ax1.spines["right"].set_visible(False)

    # (b) Hit@1 theo bài trên nhóm factoid và table (trục tung bắt đầu từ 0!)
    w2 = 0.36
    h1_fac = [97.1, 94.1, 97.1, 85.3]
    h1_tab = [85.7, 81.0, 71.4, 81.0]
    r1 = ax2.bar(x - w2 / 2, h1_fac, w2, color=NAVY_MID, label="factoid (n=34)")
    r2 = ax2.bar(x + w2 / 2, h1_tab, w2, color=AMBER, label="table (n=21)")
    for bars in (r1, r2):
        for b in bars:
            ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5, vn(b.get_height(), 1),
                     ha="center", va="bottom", fontsize=8.4, fontweight="bold")
    ax2.set_ylim(0, 122)
    ax2.set_ylabel("Hit@1 theo bài (%)")
    ax2.set_xticks(x); ax2.set_xticklabels(names, fontsize=9.2)
    ax2.set_title("(b) Hit@1 nhóm factoid và table")
    ax2.legend(loc="upper center", ncol=2, fontsize=8.5, frameon=True, framealpha=0.95)
    ax2.grid(axis="y", color=GRID, ls="--"); ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False); ax2.spines["right"].set_visible(False)

    # (c) Thời gian tìm kiếm trung bình (trục tung bắt đầu từ 0!)
    lat = [2.40, 1.88, 0.13, 1.61]
    lcols = [NAVY_MID, SLATE, TEAL, SLATE_LIGHT]
    rb = ax3.bar(x, lat, width=0.52, color=lcols)
    for b in rb:
        ax3.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.06, f"{vn(b.get_height(), 2)} s",
                 ha="center", va="bottom", fontsize=9.2, fontweight="bold")
    ax3.set_ylim(0, 2.95)
    ax3.set_ylabel("Thời gian trung bình (giây/câu)")
    ax3.set_xticks(x); ax3.set_xticklabels(names, fontsize=9.2)
    ax3.set_title("(c) Thời gian tìm kiếm trên CPU")
    ax3.grid(axis="y", color=GRID, ls="--"); ax3.set_axisbelow(True)
    ax3.spines["top"].set_visible(False); ax3.spines["right"].set_visible(False)

    fig.tight_layout()
    save(fig, "fig6_retrieval_ablation.png")


# ------------------------------------------------------------------ 7. Ablation Qwen2.5-7B (trục tung từ 0, đúng -14,3!)
def make_fig7_qwen_ablation():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.0), gridspec_kw={"width_ratios": [1.3, 1.0]})

    # (a) 4 chỉ số tổng quan (trục tung bắt đầu từ 0!)
    cfgs = ["Mặc định\n(6,72 s/câu)", "Tắt tách câu\n(4,33 s/câu)", "Bật tự soát\n(8,05 s/câu)"]
    x = np.arange(len(cfgs))
    w = 0.19
    series = [
        ("Đúng đủ ý (corr=2)", [75.4, 74.6, 73.8], RED),
        ("Correctness (0–1)", [78.5, 77.7, 78.8], NAVY_MID),
        ("Faithfulness (0–1)", [76.2, 79.2, 78.8], TEAL),
        ("Refusal F1", [78.3, 75.0, 78.3], AMBER),
    ]
    for idx, (lbl, vals, col) in enumerate(series):
        bars = ax1.bar(x + (idx - 1.5) * w, vals, w, color=col, label=lbl)
        for b in bars:
            ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2, vn(b.get_height(), 1),
                     ha="center", va="bottom", fontsize=8.0, fontweight="bold")
    ax1.set_ylim(0, 108)
    ax1.set_ylabel("Tỉ lệ (%)")
    ax1.set_xticks(x); ax1.set_xticklabels(cfgs, fontsize=9.8)
    ax1.set_title("(a) Bốn chỉ số tổng quan trên 130 câu")
    ax1.legend(loc="upper center", ncol=2, fontsize=8.5, frameon=True, framealpha=0.95)
    ax1.grid(axis="y", color=GRID, ls="--"); ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False); ax1.spines["right"].set_visible(False)

    # (b) Bật/tắt tách câu kèm số câu đúng (tính hiệu từ phân số chính xác: 9/21 - 12/21 = -14,3!)
    cats = ["multi\nĐúng đủ ý (n=10)", "multi\nRecall@5 bài (n=10)", "table\nĐúng đủ ý (n=21)", "Từ chối nhầm\n(n=110)"]
    y = np.arange(len(cats))
    h = 0.35
    off_v = [10.0, 70.0, 12 / 21 * 100, 10 / 110 * 100]
    on_v = [40.0, 100.0, 9 / 21 * 100, 8 / 110 * 100]
    off_lbls = ["10,0% (1/10)", "70,0%", "57,1% (12/21)", "9,1% (10/110)"]
    on_lbls = ["40,0% (4/10)", "100,0%", "42,9% (9/21)", "7,3% (8/110)"]

    b_off = ax2.barh(y - h / 2, off_v, h, color=SLATE_LIGHT, label="Tắt tách câu")
    b_on = ax2.barh(y + h / 2, on_v, h, color=RED, label="Bật tách câu (mặc định)")
    for b, lbl in zip(b_off, off_lbls):
        ax2.text(b.get_width() + 1.8, b.get_y() + b.get_height() / 2, lbl,
                 va="center", fontsize=8.8, color=SLATE, fontweight="bold")
    for i, (b, lbl) in enumerate(zip(b_on, on_lbls)):
        ax2.text(b.get_width() + 1.8, b.get_y() + b.get_height() / 2, lbl,
                 va="center", fontsize=8.8, color=RED if i != 2 else AMBER, fontweight="bold")
    ax2.set_yticks(y); ax2.set_yticklabels(cats, fontsize=9.4)
    ax2.set_xlim(0, 136)
    ax2.set_xlabel("Tỉ lệ (%)")
    ax2.set_title("(b) So sánh khi bật và tắt bước tách câu")
    ax2.legend(loc="lower right", fontsize=8.8, frameon=True)
    ax2.grid(axis="x", color=GRID, ls="--"); ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False); ax2.spines["right"].set_visible(False)

    fig.tight_layout()
    save(fig, "fig7_qwen_ablation.png")


# ------------------------------------------------------------------ 8. Hit@5 bài, Hit@5 đoạn và Đúng đủ ý
def make_fig8_hit_vs_accuracy():
    fig, ax = plt.subplots(figsize=(11.6, 5.6))
    groups = [
        "table (n=21)\nBảng số liệu",
        "multi (n=10)\nNhiều ý",
        "attachment (n=20)\nTệp PDF/DOCX",
        "number (n=25)\nSố liệu, ngày",
        "unanswerable (n=20)\nKhông có đáp án",
        "factoid (n=34)\nSự kiện, nhân vật",
    ]
    art_h5 = [100.0, 100.0, 95.0, 92.0, np.nan, 100.0]
    chk_h5 = [90.5, 100.0, 60.0, 84.0, np.nan, 94.1]
    acc = [42.9, 40.0, 70.0, 88.0, 90.0, 91.2]
    acc_cnt = ["9/21", "4/10", "14/20", "22/25", "18/20", "31/34"]

    y = np.arange(len(groups))
    h = 0.26

    for i in range(len(groups)):
        if not np.isnan(art_h5[i]):
            ax.barh(y[i] + h, art_h5[i], h, color=NAVY_MID, label="Hit@5 theo bài (%)" if i == 0 else "")
            ax.text(art_h5[i] + 1.0, y[i] + h, f"{vn(art_h5[i], 1)}%", va="center", fontsize=8.6, fontweight="bold", color=NAVY_MID)

            ax.barh(y[i], chk_h5[i], h, color=TEAL, label="Hit@5 theo đoạn (%)" if i == 0 else "")
            ax.text(chk_h5[i] + 1.0, y[i], f"{vn(chk_h5[i], 1)}%", va="center", fontsize=8.6, fontweight="bold", color=TEAL)

            ax.barh(y[i] - h, acc[i], h, color=RED, label="Trả lời đúng đủ ý (%)" if i == 0 else "")
            ax.text(acc[i] + 1.0, y[i] - h, f"{vn(acc[i], 1)}% ({acc_cnt[i]})", va="center", fontsize=8.6, fontweight="bold", color=RED)
        else:
            ax.barh(y[i], acc[i], h * 1.35, color=AMBER, label="Từ chối đúng câu không có đáp án (%)" if i == 4 else "")
            ax.text(acc[i] + 1.0, y[i], f"{vn(acc[i], 1)}% (18/20; near_miss 13/15)", va="center", fontsize=8.8, fontweight="bold", color=AMBER)

    ax.set_yticks(y); ax.set_yticklabels(groups, fontsize=9.8)
    ax.set_xlim(0, 122)
    ax.set_ylim(-0.55, 5.65)
    ax.set_xlabel("Tỉ lệ (%)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.48, -0.11), ncol=2, fontsize=9.0, frameon=True)
    ax.grid(axis="x", color=GRID, ls="--"); ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)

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
