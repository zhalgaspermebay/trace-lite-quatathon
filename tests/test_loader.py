"""Тесты загрузки и валидации CSV (Этап 1)."""

from __future__ import annotations

from pathlib import Path

from trace.loader import REQUIRED_COLUMNS, format_tenge, load_transactions

ROOT = Path(__file__).resolve().parent.parent


def _csv_bytes(text: str) -> bytes:
    return text.encode("utf-8")


def test_load_demo_transactions() -> None:
    res = load_transactions(str(ROOT / "data" / "transactions.csv"))
    assert res.ok, [e.format_ru() for e in res.errors]
    assert res.df is not None
    assert len(res.df) == 1000
    assert list(res.df.columns[: len(REQUIRED_COLUMNS)]) == REQUIRED_COLUMNS
    assert res.summary["tx_count"] == 1000
    assert res.summary["account_count"] == 205
    assert res.summary["total_amount"] > 0


def test_missing_columns_reported_in_russian() -> None:
    data = "transaction_id,timestamp,amount\nT1,2026-11-01 10:00:00,1000\n"
    res = load_transactions(_csv_bytes(data))
    assert not res.ok
    msg = res.errors[0].format_ru()
    assert "Отсутствуют обязательные колонки" in msg
    assert "sender_account" in msg


def test_negative_amount_and_bad_date_and_duplicate_id() -> None:
    data = (
        "transaction_id,timestamp,sender_account,receiver_account,amount,channel,city,sender_account_age_days\n"
        "T001,2026-11-01 10:00:00,ACC1,ACC2,5000,mobile,Актобе,100\n"
        "T001,не_дата,ACC1,ACC2,-100,mobile,Актобе,100\n"
        "T003,2026-11-01 11:00:00,ACC1,,abc,mobile,Актобе,-5\n"
    )
    res = load_transactions(_csv_bytes(data))
    assert not res.ok
    full = "\n".join(e.format_ru() for e in res.errors)
    assert "Строка 3" in full
    assert "Дублируется ID" in full
    assert "Неверный формат даты" in full
    assert "больше нуля" in full
    assert "Пустое значение" in full
    assert "не может быть отрицательным" in full


def test_empty_file_and_semicolon_separator() -> None:
    assert not load_transactions(_csv_bytes("")).ok
    semi = "transaction_id;timestamp;amount\nT1;2026-11-01 10:00:00;1000\n"
    res = load_transactions(_csv_bytes(semi))
    assert not res.ok
    assert "точка с запятой" in res.errors[0].format_ru()


def test_format_tenge() -> None:
    assert format_tenge(49900) == "49 900 ₸"
    assert format_tenge(52570190) == "52 570 190 ₸"
