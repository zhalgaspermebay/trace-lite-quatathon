"""Тесты бонусных функций (Этап 4): PDF, Louvain, объяснение счёта."""

from __future__ import annotations

from pathlib import Path

from trace.explain import explain_account_safe
from trace.graph import detect_communities_louvain
from trace.loader import load_transactions
from trace.report import case_pdf_bytes
from trace.scoring import score_transactions

ROOT = Path(__file__).resolve().parent.parent


def test_case_pdf_generation() -> None:
    ld = load_transactions(str(ROOT / "data" / "transactions.csv"))
    assert ld.ok and ld.df is not None
    sc = score_transactions(ld.df)
    ring_case = next(c for c in sc.cases if c.case_type == "ring")
    pdf = case_pdf_bytes(sc, ring_case, analyst_comment="Проверить связь владельцев счетов.")
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 25_000


def test_louvain_communities() -> None:
    ld = load_transactions(str(ROOT / "data" / "transactions.csv"))
    assert ld.ok and ld.df is not None
    sc = score_transactions(ld.df)
    comms = detect_communities_louvain(sc.tx_df)
    assert len(comms) == 205
    assert len(set(comms.values())) >= 3


def test_explain_account_template_without_key() -> None:
    text, source = explain_account_safe(
        account="ACC_TEST",
        score=88,
        level="Высокий",
        tx_count=5,
        in_sum_str="500 000 ₸",
        out_sum_str="480 000 ₸",
        top_reasons=["Кольцевой возврат через 3 перевода"],
        linked_tx_ids=["TX1", "TX2", "TX3"],
        case_labels=["Кольцо из 3 счетов"],
        api_key=None,
    )
    assert source == "template"
    assert "Черновик для аналитика" in text
    assert "TX1" in text
