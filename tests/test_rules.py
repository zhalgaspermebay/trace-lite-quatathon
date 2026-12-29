"""Тесты правил риска, скоринга, ложных тревог и работы на новых ID."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from trace.loader import load_transactions
from trace.scoring import build_results_dataframe, score_transactions

ROOT = Path(__file__).resolve().parent.parent


def _make_df(rows: list[tuple]) -> pd.DataFrame:
    df = pd.DataFrame(
        rows,
        columns=[
            "transaction_id",
            "timestamp",
            "sender_account",
            "receiver_account",
            "amount",
            "channel",
            "city",
            "sender_account_age_days",
        ],
    )
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["amount"] = df["amount"].astype(float)
    df["sender_account_age_days"] = df["sender_account_age_days"].astype(int)
    return df


def _ts(base: datetime, minutes: float = 0) -> str:
    return (base + timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M:%S")


def test_ring_detected_on_new_ids() -> None:
    t0 = datetime(2026, 12, 1, 14, 0, 0)
    df = _make_df(
        [
            ("NEW_R1", _ts(t0, 0), "USR_A", "USR_B", 300_000, "web", "Астана", 500),
            ("NEW_R2", _ts(t0, 90), "USR_B", "USR_C", 295_000, "web", "Алматы", 400),
            ("NEW_R3", _ts(t0, 180), "USR_C", "USR_A", 291_000, "web", "Актобе", 350),
        ]
    )
    res = score_transactions(df)
    ring_cases = [c for c in res.cases if c.case_type == "ring"]
    assert len(ring_cases) == 1
    assert ring_cases[0].risk_score >= 70
    assert set(ring_cases[0].tx_ids) == {"NEW_R1", "NEW_R2", "NEW_R3"}


def test_split_gather_detected_on_new_ids() -> None:
    t0 = datetime(2026, 12, 2, 11, 0, 0)
    df = _make_df(
        [
            ("SG0", _ts(t0, 0), "SRC_1", "HUB_1", 900_000, "web", "Актобе", 800),
            ("SG1", _ts(t0, 10), "HUB_1", "MID_1", 300_000, "mobile", "Актобе", 12),
            ("SG2", _ts(t0, 15), "HUB_1", "MID_2", 290_000, "mobile", "Актобе", 12),
            ("SG3", _ts(t0, 20), "HUB_1", "MID_3", 285_000, "mobile", "Актобе", 12),
            ("SG4", _ts(t0, 40), "MID_1", "END_1", 294_000, "mobile", "Алматы", 15),
            ("SG5", _ts(t0, 45), "MID_2", "END_1", 284_000, "mobile", "Алматы", 15),
            ("SG6", _ts(t0, 50), "MID_3", "END_1", 279_000, "mobile", "Алматы", 15),
        ]
    )
    res = score_transactions(df)
    sg_cases = [c for c in res.cases if c.case_type == "split_gather"]
    assert len(sg_cases) == 1
    assert sg_cases[0].risk_score >= 70
    assert len(sg_cases[0].tx_ids) == 7


def test_transit_chain_detected_on_new_ids() -> None:
    t0 = datetime(2026, 12, 3, 15, 0, 0)
    df = _make_df(
        [
            ("CH1", _ts(t0, 0), "X1", "X2", 500_000, "mobile", "Актобе", 600),
            ("CH2", _ts(t0, 20), "X2", "X3", 480_000, "mobile", "Актобе", 14),
            ("CH3", _ts(t0, 45), "X3", "X4", 460_000, "mobile", "Астана", 10),
            ("CH4", _ts(t0, 65), "X4", "X5", 440_000, "atm", "Алматы", 9),
        ]
    )
    res = score_transactions(df)
    chain_cases = [c for c in res.cases if c.case_type == "transit_chain"]
    assert len(chain_cases) == 1
    assert chain_cases[0].risk_score >= 70
    assert set(chain_cases[0].tx_ids) == {"CH1", "CH2", "CH3", "CH4"}


def test_structuring_detected_on_new_ids() -> None:
    t0 = datetime(2026, 12, 4, 12, 0, 0)
    df = _make_df(
        [
            ("ST1", _ts(t0, 0), "P1", "P2", 49_800, "mobile", "Астана", 500),
            ("ST2", _ts(t0, 30), "P1", "P2", 49_700, "mobile", "Астана", 500),
            ("ST3", _ts(t0, 65), "P1", "P2", 49_900, "mobile", "Астана", 500),
        ]
    )
    res = score_transactions(df)
    st_cases = [c for c in res.cases if c.case_type == "structuring"]
    assert len(st_cases) == 1
    assert st_cases[0].risk_score >= 70


def test_collector_detected_and_gift_not_high() -> None:
    t0 = datetime(2026, 12, 5, 10, 0, 0)
    collector_rows = [
        (f"CL{i}", _ts(t0, i * 60), f"SND_{i}", "COL_A", 20_000, "mobile", "Актобе", 400)
        for i in range(9)
    ]
    collector_rows.append(("CL_OUT", _ts(t0, 9 * 60 + 30), "COL_A", "EXIT_Z", 160_000, "mobile", "Актобе", 10))
    # Сбор на подарок (9 переводов по 5 000 без вывода)
    gift_rows = [
        (f"GF{i}", _ts(t0, i * 25), f"FR_{i}", "BDAY_B", 5_000, "mobile", "Астана", 700)
        for i in range(9)
    ]
    res = score_transactions(_make_df(collector_rows + gift_rows))
    col_cases = [c for c in res.cases if c.case_type == "collector"]
    assert len(col_cases) == 1
    assert "COL_A" in col_cases[0].accounts
    gift_scores = res.tx_df[res.tx_df["receiver_account"] == "BDAY_B"]["risk_score"]
    assert gift_scores.max() < 70


def test_night_burst_detected_on_new_ids() -> None:
    t0 = datetime(2026, 12, 6, 12, 0, 0)
    rows = [
        (f"DAY{i}", _ts(t0, i * 180), "N_ACC", f"M_{i}", 5_000, "card", "Актобе", 900)
        for i in range(4)
    ]
    tn = datetime(2026, 12, 7, 2, 30, 0)
    rows.extend(
        [
            ("NT1", _ts(tn, 0), "N_ACC", "Z1", 60_000, "mobile", "Актобе", 900),
            ("NT2", _ts(tn, 5), "N_ACC", "Z2", 75_000, "mobile", "Актобе", 900),
            ("NT3", _ts(tn, 10), "N_ACC", "Z3", 82_000, "mobile", "Актобе", 900),
            ("NT4", _ts(tn, 15), "N_ACC", "Z4", 90_000, "mobile", "Актобе", 900),
        ]
    )
    res = score_transactions(_make_df(rows))
    night_cases = [c for c in res.cases if c.case_type == "night_burst"]
    assert len(night_cases) == 1
    assert night_cases[0].risk_score >= 70


def test_payroll_not_high_risk_and_flagged() -> None:
    t0 = datetime(2026, 12, 8, 10, 0, 0)
    rows = [
        (f"PAY{i}", _ts(t0, i * 4), "CORP_1", f"EMP_{i}", 250_000 + i * 1000, "web", "Астана", 1200)
        for i in range(14)
    ]
    res = score_transactions(_make_df(rows))
    assert res.tx_df["is_payroll"].all()
    assert res.tx_df["risk_score"].max() < 70
    assert any("Похоже на массовую выплату" in s for s in res.tx_df["reasons_summary"])


def test_single_large_purchase_medium_not_high() -> None:
    t0 = datetime(2026, 12, 9, 13, 0, 0)
    rows = [
        (f"SM{i}", _ts(t0, i * 120), "BUYER", f"SH_{i}", 10_000, "card", "Алматы", 900)
        for i in range(5)
    ]
    rows.append(("BIG1", _ts(t0, 800), "BUYER", "CAR_DEALER", 4_200_000, "web", "Алматы", 900))
    res = score_transactions(_make_df(rows))
    big = res.tx_df[res.tx_df["transaction_id"] == "BIG1"].iloc[0]
    assert 40 <= big["risk_score"] < 70


def test_context_only_capped_at_39() -> None:
    t0 = datetime(2026, 12, 10, 12, 0, 0)
    rows = [
        ("C1", _ts(t0, 0), "YOUNG", "R1", 5_000, "mobile", "Актобе", 3),
        ("C2", _ts(t0, 60), "YOUNG", "R2", 6_000, "web", "Алматы", 3),
    ]
    res = score_transactions(_make_df(rows))
    assert res.tx_df["risk_score"].max() <= 39


def test_demo_control_hypotheses_and_results_csv() -> None:
    load_res = load_transactions(str(ROOT / "data" / "transactions.csv"))
    assert load_res.ok and load_res.df is not None
    res = score_transactions(load_res.df)

    # Кольца
    ring_accs = [set(c.accounts) for c in res.cases if c.case_type == "ring"]
    assert any({"ACC0071", "ACC0144", "ACC0066"}.issubset(s) for s in ring_accs)
    assert any({"ACC0188", "ACC0007", "ACC0018", "ACC0005"}.issubset(s) for s in ring_accs)

    # Расщепление и сбор
    sg_accs = [set(c.accounts) for c in res.cases if c.case_type == "split_gather"]
    assert any({"ACC0217", "ACC0223", "ACC0137"}.issubset(s) for s in sg_accs)

    # Цепочки
    chain_starts = {c.accounts[0] for c in res.cases if c.case_type == "transit_chain"}
    assert {"ACC0214", "ACC0054", "ACC0076", "ACC0158", "ACC0207"}.issubset(chain_starts)

    # Дробление
    st_pairs = {(c.accounts[0], c.accounts[1]) for c in res.cases if c.case_type == "structuring"}
    assert {("ACC0210", "ACC0205"), ("ACC0090", "ACC0199"), ("ACC0080", "ACC0090")}.issubset(st_pairs)

    # Сборщик
    col_accs = [c.meta.get("collector_account") for c in res.cases if c.case_type == "collector"]
    assert "ACC0126" in col_accs

    # Ночные серии
    night_senders = {c.accounts[0] for c in res.cases if c.case_type == "night_burst"}
    assert {"ACC0078", "ACC0076", "ACC0188"}.issubset(night_senders)

    # Ложные тревоги не должны быть 70+
    for acc, day in [("ACC0094", "2026-11-05"), ("ACC0056", "2026-11-10"), ("ACC0033", "2026-11-25")]:
        sub = res.tx_df[(res.tx_df["sender_account"] == acc) & (res.tx_df["timestamp"].dt.strftime("%Y-%m-%d") == day)]
        assert len(sub) >= 10
        assert sub["is_payroll"].all()
        assert sub["risk_score"].max() < 70

    t277 = res.tx_df[res.tx_df["transaction_id"] == "T000277"].iloc[0]
    assert 40 <= t277["risk_score"] < 70

    gift = res.tx_df[
        (res.tx_df["receiver_account"] == "ACC0058")
        & (res.tx_df["timestamp"].dt.strftime("%Y-%m-%d") == "2026-11-16")
    ]
    assert gift["risk_score"].max() < 70

    # Проверка формата results.csv и совпадения с единой функцией скоринга
    results_path = ROOT / "results.csv"
    assert results_path.exists()
    csv_df = pd.read_csv(results_path)
    expected = build_results_dataframe(res)
    assert list(csv_df.columns) == ["TRANSACTION_ID", "RISK_SCORE"]
    assert len(csv_df) == 1000
    assert csv_df.equals(expected)
