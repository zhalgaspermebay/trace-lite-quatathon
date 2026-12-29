"""Формирование выгрузок CSV и PDF-отчётов по делу с графом и кириллицей."""

from __future__ import annotations

import io
import math
import os
from pathlib import Path

# Безопасная настройка кэша matplotlib (чтобы не было предупреждений в read-only окружении)
os.environ.setdefault("MPLCONFIGDIR", "/tmp/trace_mpl_cache")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
from matplotlib.patches import FancyArrowPatch
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from trace.config import RULE_TITLES_RU
from trace.explain import risk_color
from trace.loader import format_tenge
from trace.scoring import RiskCase, ScoreResult, build_results_dataframe

_FONT_REGISTERED = False


def get_cyrillic_font_paths() -> tuple[str, str]:
    """Возвращает пути к TTF-шрифтам DejaVuSans (кириллица, казахские буквы, ₸)."""
    ttf_dir = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    regular = ttf_dir / "DejaVuSans.ttf"
    bold = ttf_dir / "DejaVuSans-Bold.ttf"
    return str(regular), str(bold)


def ensure_pdf_fonts() -> tuple[str, str]:
    """Регистрирует кириллические шрифты для ReportLab (один раз)."""
    global _FONT_REGISTERED
    if not _FONT_REGISTERED:
        reg_path, bold_path = get_cyrillic_font_paths()
        pdfmetrics.registerFont(TTFont("TraceSans", reg_path))
        pdfmetrics.registerFont(TTFont("TraceSansBold", bold_path))
        _FONT_REGISTERED = True
    return "TraceSans", "TraceSansBold"


def results_csv_bytes(score_result: ScoreResult) -> bytes:
    """Возвращает байты CSV строго формата results.csv (TRANSACTION_ID,RISK_SCORE)."""
    df = build_results_dataframe(score_result)
    return df.to_csv(index=False).encode("utf-8")


def full_scored_csv_bytes(score_result: ScoreResult) -> bytes:
    """Полная таблица операций с риск-скорами и причинами."""
    cols = [
        "transaction_id",
        "timestamp",
        "sender_account",
        "receiver_account",
        "amount",
        "channel",
        "city",
        "sender_account_age_days",
        "risk_score",
        "risk_level",
        "top_rule",
        "case_id",
        "is_payroll",
        "reasons_summary",
    ]
    out = score_result.tx_df[[c for c in cols if c in score_result.tx_df.columns]].copy()
    out["timestamp"] = out["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    return out.to_csv(index=False).encode("utf-8-sig")


def case_csv_bytes(score_result: ScoreResult, case: RiskCase) -> bytes:
    """CSV по операциям выбранного дела."""
    sub = score_result.tx_df[score_result.tx_df["transaction_id"].isin(case.tx_ids)].copy()
    sub = sub.sort_values(["timestamp", "transaction_id"])
    cols = [
        "transaction_id",
        "timestamp",
        "sender_account",
        "receiver_account",
        "amount",
        "channel",
        "city",
        "sender_account_age_days",
        "risk_score",
        "risk_level",
        "reasons_summary",
    ]
    out = sub[cols].copy()
    out["timestamp"] = out["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    return out.to_csv(index=False).encode("utf-8-sig")


def render_case_graph_png(score_result: ScoreResult, case: RiskCase) -> bytes:
    """Рендерит аккуратную схему графа дела в PNG для вставки в PDF."""
    sub_df = score_result.tx_df[score_result.tx_df["transaction_id"].isin(case.tx_ids)].copy()
    sub_df = sub_df.sort_values(["timestamp", "transaction_id"]).reset_index(drop=True)
    account_scores = dict(zip(score_result.account_df["account"], score_result.account_df["risk_score"]))

    nodes: list[str] = []
    for row in sub_df.itertuples(index=False):
        for acc in (str(row.sender_account), str(row.receiver_account)):
            if acc not in nodes:
                nodes.append(acc)
    if not nodes:
        nodes = list(case.accounts)

    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.axis("off")

    n = max(len(nodes), 1)
    pos: dict[str, tuple[float, float]] = {}
    if n == 2:
        pos[nodes[0]] = (-1.1, 0.0)
        pos[nodes[1]] = (1.1, 0.0)
    else:
        for i, node in enumerate(nodes):
            angle = math.pi / 2 - 2 * math.pi * i / n
            pos[node] = (1.55 * math.cos(angle), 0.95 * math.sin(angle))

    # Стрелки с номерами шагов
    edge_pair_count: dict[tuple[str, str], int] = {}
    for step_idx, row in enumerate(sub_df.itertuples(index=False), start=1):
        src, dst = str(row.sender_account), str(row.receiver_account)
        if src not in pos or dst not in pos:
            continue
        x1, y1 = pos[src]
        x2, y2 = pos[dst]
        pair_k = edge_pair_count.get((src, dst), 0)
        edge_pair_count[(src, dst)] = pair_k + 1
        rad = 0.16 + 0.12 * pair_k

        sc = int(row.risk_score)
        e_col = risk_color(sc) if sc >= 40 else "#3448C5"
        arrow = FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>,head_length=7,head_width=4",
            linewidth=1.8,
            color=e_col,
            shrinkA=22,
            shrinkB=22,
            zorder=2,
        )
        ax.add_patch(arrow)

        # Короткая подпись шага для первых 8 рёбер (чтобы не было каши)
        if len(sub_df) <= 8 or step_idx in {1, len(sub_df)}:
            mx = (x1 + x2) / 2 - (y2 - y1) * rad * 0.55
            my = (y1 + y2) / 2 + (x2 - x1) * rad * 0.55
            ax.text(
                mx,
                my,
                f"{step_idx}. {format_tenge(float(row.amount))}",
                fontsize=6.6,
                color="#172033",
                ha="center",
                va="center",
                bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor="#E4E9F1", linewidth=0.7),
                zorder=4,
            )

    for node in nodes:
        x, y = pos[node]
        sc = int(account_scores.get(node, 0))
        border = risk_color(sc)
        bg = "#FDECEE" if sc >= 70 else ("#FDF4E7" if sc >= 40 else "#EAF5EF")
        ax.text(
            x,
            y,
            f"{node}\n({sc})",
            fontsize=7.6,
            fontweight="bold",
            color="#172033",
            ha="center",
            va="center",
            bbox=dict(boxstyle="round,pad=0.42", facecolor=bg, edgecolor=border, linewidth=1.6),
            zorder=5,
        )

    ax.set_xlim(-2.15, 2.15)
    ax.set_ylim(-1.45, 1.45)
    ax.set_title(
        f"Схема связей: {case.case_id} ({RULE_TITLES_RU.get(case.case_type, case.case_type)})",
        fontsize=9.5,
        fontweight="bold",
        color="#172033",
        pad=8,
    )
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", pad_inches=0.15, facecolor="#FFFFFF")
    plt.close(fig)
    return buf.getvalue()


def case_pdf_bytes(score_result: ScoreResult, case: RiskCase, analyst_comment: str = "") -> bytes:
    """Формирует PDF-отчёт по выбранному делу с графом, причинами и дисклеймером."""
    font_reg, font_bold = ensure_pdf_fonts()
    buf = io.BytesIO()

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=f"TRACE Lite — Отчёт {case.case_id}",
    )

    styles = getSampleStyleSheet()
    s_title = ParagraphStyle("TTitle", parent=styles["Title"], fontName=font_bold, fontSize=16, leading=20, textColor=colors.HexColor("#172033"), alignment=0, spaceAfter=4)
    s_sub = ParagraphStyle("TSub", parent=styles["Normal"], fontName=font_reg, fontSize=9.2, leading=13, textColor=colors.HexColor("#536079"), spaceAfter=10)
    s_h2 = ParagraphStyle("TH2", parent=styles["Heading2"], fontName=font_bold, fontSize=11, leading=15, textColor=colors.HexColor("#3448C5"), spaceBefore=10, spaceAfter=5)
    s_body = ParagraphStyle("TBody", parent=styles["Normal"], fontName=font_reg, fontSize=8.8, leading=12.5, textColor=colors.HexColor("#172033"), spaceAfter=3)
    s_small = ParagraphStyle("TSmall", parent=styles["Normal"], fontName=font_reg, fontSize=7.8, leading=11, textColor=colors.HexColor("#5D6A82"))

    story = []
    story.append(Paragraph(f"TRACE Lite · Карточка дела {case.case_id}", s_title))
    story.append(
        Paragraph(
            f"{case.title_ru} · Тип: {RULE_TITLES_RU.get(case.case_type, case.case_type)} · "
            f"Период: {case.start_ts} — {case.end_ts}",
            s_sub,
        )
    )

    risk_hex = risk_color(case.risk_score)
    kpi_data = [
        ["Риск-скор дела", "Уровень", "Операций", "Счетов", "Базовая сумма"],
        [
            f"{case.risk_score} / 100",
            case.risk_level,
            str(len(case.tx_ids)),
            str(len(case.accounts)),
            format_tenge(case.head_amount),
        ],
    ]
    kpi_tbl = Table(kpi_data, colWidths=[33 * mm, 30 * mm, 25 * mm, 25 * mm, 63 * mm])
    kpi_tbl.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), font_reg),
                ("FONTNAME", (0, 1), (-1, 1), font_bold),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("FONTSIZE", (0, 1), (-1, 1), 10.5),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#5D6A82")),
                ("TEXTCOLOR", (0, 1), (1, 1), colors.HexColor(risk_hex)),
                ("TEXTCOLOR", (2, 1), (-1, 1), colors.HexColor("#172033")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F5F7FA")),
                ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#E4E9F1")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E4E9F1")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ]
        )
    )
    story.append(kpi_tbl)
    story.append(Spacer(1, 6))

    story.append(Paragraph("Причины выделения", s_h2))
    for r in case.reasons:
        contrib = int(r.get("contribution", 0))
        c_txt = f" (+{contrib} б.)" if contrib > 0 else ""
        story.append(Paragraph(f"• <b>{r['title_ru']}{c_txt}:</b> {r['text']}", s_body))

    # Граф дела
    story.append(Paragraph("Граф связей", s_h2))
    png_bytes = render_case_graph_png(score_result, case)
    img = RLImage(io.BytesIO(png_bytes), width=174 * mm, height=87 * mm)
    story.append(img)
    story.append(Spacer(1, 4))

    # Таблица операций дела
    story.append(Paragraph("Хронология операций", s_h2))
    sub_df = score_result.tx_df[score_result.tx_df["transaction_id"].isin(case.tx_ids)].copy()
    sub_df = sub_df.sort_values(["timestamp", "transaction_id"]).head(25)
    rows = [["ID", "Дата и время", "Отправитель", "Получатель", "Сумма", "Канал / город", "Балл"]]
    for row in sub_df.itertuples(index=False):
        rows.append(
            [
                str(row.transaction_id),
                row.timestamp.strftime("%d.%m %H:%M:%S"),
                str(row.sender_account),
                str(row.receiver_account),
                format_tenge(float(row.amount)),
                f"{row.channel}, {row.city}",
                f"{int(row.risk_score)}",
            ]
        )
    tx_tbl = Table(rows, colWidths=[19 * mm, 26 * mm, 25 * mm, 25 * mm, 29 * mm, 36 * mm, 16 * mm], repeatRows=1)
    tx_tbl.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), font_bold),
                ("FONTNAME", (0, 1), (-1, -1), font_reg),
                ("FONTSIZE", (0, 0), (-1, -1), 7.6),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF1FB")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#172033")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#E4E9F1")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("ALIGN", (4, 1), (4, -1), "RIGHT"),
                ("ALIGN", (6, 0), (6, -1), "CENTER"),
            ]
        )
    )
    story.append(tx_tbl)

    story.append(Paragraph("Что может объяснить это законно", s_h2))
    for item in case.benign_notes:
        story.append(Paragraph(f"• {item}", s_body))

    story.append(Paragraph("Что проверить аналитику", s_h2))
    for item in case.checklist:
        story.append(Paragraph(f"• {item}", s_body))

    if analyst_comment.strip():
        story.append(Paragraph("Комментарий аналитика", s_h2))
        story.append(Paragraph(analyst_comment.strip(), s_body))

    story.append(Spacer(1, 10))
    story.append(
        Paragraph(
            "Риск-скор — подсказка для проверки, а не доказательство вины. Решение всегда принимает человек. "
            "Все данные в демо-файле вымышленные. Follow the money. Reveal the network. Protect the people.",
            s_small,
        )
    )

    doc.build(story)
    return buf.getvalue()
