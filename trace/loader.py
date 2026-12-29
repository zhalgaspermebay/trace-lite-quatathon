"""Загрузка и валидация CSV-файлов с транзакциями."""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from typing import BinaryIO

import pandas as pd

REQUIRED_COLUMNS: list[str] = [
    "transaction_id",
    "timestamp",
    "sender_account",
    "receiver_account",
    "amount",
    "channel",
    "city",
    "sender_account_age_days",
]

COLUMN_LABELS_RU: dict[str, str] = {
    "transaction_id": "ID операции",
    "timestamp": "Дата и время",
    "sender_account": "Счёт отправителя",
    "receiver_account": "Счёт получателя",
    "amount": "Сумма, ₸",
    "channel": "Канал",
    "city": "Город",
    "sender_account_age_days": "Возраст счёта (дней)",
}


@dataclass
class ValidationIssue:
    """Описание одной ошибки или предупреждения валидации."""

    severity: str  # "error" | "warning"
    row_number: int | None  # Номер строки в CSV (2 = первая строка данных)
    column: str | None
    message: str
    hint: str

    def format_ru(self) -> str:
        prefix = f"Строка {self.row_number}" if self.row_number is not None else "Файл"
        col = f" (колонка «{self.column}»)" if self.column else ""
        return f"{prefix}{col}: {self.message} Что исправить: {self.hint}"


@dataclass
class LoadResult:
    """Результат загрузки и проверки CSV."""

    df: pd.DataFrame | None
    errors: list[ValidationIssue] = field(default_factory=list)
    warnings: list[ValidationIssue] = field(default_factory=list)
    summary: dict[str, object] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.df is not None and not self.errors


def _read_raw_csv(source: str | bytes | BinaryIO) -> tuple[pd.DataFrame | None, ValidationIssue | None]:
    """Читает CSV с автоподбором кодировки (UTF-8 / UTF-8-SIG / CP1251)."""
    if isinstance(source, str):
        try:
            with open(source, "rb") as f:
                raw_bytes = f.read()
        except FileNotFoundError:
            return None, ValidationIssue(
                severity="error",
                row_number=None,
                column=None,
                message="Файл не найден.",
                hint="Проверьте путь к файлу или загрузите CSV вручную.",
            )
        except OSError as exc:
            return None, ValidationIssue(
                severity="error",
                row_number=None,
                column=None,
                message=f"Не удалось прочитать файл ({exc}).",
                hint="Проверьте права доступа к файлу.",
            )
    elif isinstance(source, (bytes, bytearray)):
        raw_bytes = bytes(source)
    else:
        raw_bytes = source.read()
        if isinstance(raw_bytes, str):
            raw_bytes = raw_bytes.encode("utf-8")

    if not raw_bytes or not raw_bytes.strip():
        return None, ValidationIssue(
            severity="error",
            row_number=None,
            column=None,
            message="Файл пуст.",
            hint="Загрузите непустой CSV с заголовком и хотя бы одной строкой операций.",
        )

    decoded_text: str | None = None
    for encoding in ("utf-8-sig", "utf-8", "cp1251"):
        try:
            decoded_text = raw_bytes.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    if decoded_text is None:
        return None, ValidationIssue(
            severity="error",
            row_number=None,
            column=None,
            message="Не удалось распознать кодировку файла.",
            hint="Сохраните CSV в кодировке UTF-8.",
        )

    # Проверка разделителя: если в первой строке нет запятых, но есть ';'
    first_line = decoded_text.splitlines()[0] if decoded_text.splitlines() else ""
    sep = ","
    if "," not in first_line and ";" in first_line:
        return None, ValidationIssue(
            severity="error",
            row_number=1,
            column=None,
            message="Похоже, в файле использована точка с запятой «;» вместо запятой «,».",
            hint="Пересохраните CSV с разделителем «запятая» (UTF-8 CSV).",
        )

    try:
        df = pd.read_csv(
            io.StringIO(decoded_text),
            sep=sep,
            dtype=str,
            keep_default_na=False,
        )
    except pd.errors.EmptyDataError:
        return None, ValidationIssue(
            severity="error",
            row_number=None,
            column=None,
            message="В файле нет данных.",
            hint="Добавьте строку заголовков и строки с операциями.",
        )
    except Exception as exc:
        return None, ValidationIssue(
            severity="error",
            row_number=None,
            column=None,
            message=f"Не удалось разобрать структуру CSV ({exc}).",
            hint="Проверьте, что каждая строка содержит одинаковое число полей и кавычки закрыты.",
        )

    return df, None


def load_transactions(source: str | bytes | BinaryIO, max_reported_errors: int = 25) -> LoadResult:
    """Загружает и проверяет CSV с транзакциями.

    Никогда не выбрасывает исключения на пользовательских ошибках формата —
    все проблемы возвращаются в ``LoadResult.errors`` с объяснением на русском.
    """
    raw_df, read_err = _read_raw_csv(source)
    if read_err is not None or raw_df is None:
        return LoadResult(df=None, errors=[read_err] if read_err else [])

    # Нормализуем пробелы в названиях колонок
    raw_df.columns = [str(c).strip() for c in raw_df.columns]

    errors: list[ValidationIssue] = []
    warnings: list[ValidationIssue] = []

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in raw_df.columns]
    if missing_cols:
        missing_str = ", ".join(missing_cols)
        errors.append(
            ValidationIssue(
                severity="error",
                row_number=1,
                column=None,
                message=f"Отсутствуют обязательные колонки: {missing_str}.",
                hint=(
                    "Добавьте в первую строку файла все обязательные колонки: "
                    + ", ".join(REQUIRED_COLUMNS)
                    + "."
                ),
            )
        )
        return LoadResult(df=None, errors=errors)

    if len(raw_df) == 0:
        errors.append(
            ValidationIssue(
                severity="error",
                row_number=None,
                column=None,
                message="Заголовок найден, но в файле нет ни одной операции.",
                hint="Добавьте хотя бы одну строку с транзакцией ниже заголовка.",
            )
        )
        return LoadResult(df=None, errors=errors)

    extra_cols = [c for c in raw_df.columns if c not in REQUIRED_COLUMNS]
    if extra_cols:
        warnings.append(
            ValidationIssue(
                severity="warning",
                row_number=1,
                column=None,
                message=f"Найдены дополнительные колонки ({', '.join(extra_cols)}) — они будут сохранены, но не участвуют в базовой проверке.",
                hint="Если это опечатка в названии обязательной колонки, проверьте заголовок.",
            )
        )

    df = raw_df.copy()
    for col in REQUIRED_COLUMNS:
        df[col] = df[col].astype(str).str.strip()

    # 1. Пустые значения в обязательных колонках
    for col in REQUIRED_COLUMNS:
        empty_mask = df[col] == ""
        for idx in df.index[empty_mask].tolist():
            if len(errors) >= max_reported_errors:
                break
            errors.append(
                ValidationIssue(
                    severity="error",
                    row_number=int(idx) + 2,
                    column=col,
                    message="Пустое значение в обязательном поле.",
                    hint=f"Заполните поле «{COLUMN_LABELS_RU[col]}».",
                )
            )

    # 2. Дубли ID операций
    non_empty_ids = df["transaction_id"] != ""
    dup_mask = non_empty_ids & df["transaction_id"].duplicated(keep=False)
    if dup_mask.any():
        first_seen: dict[str, int] = {}
        for idx, tid in df.loc[dup_mask, "transaction_id"].items():
            csv_row = int(idx) + 2
            if tid not in first_seen:
                first_seen[tid] = csv_row
                continue
            if len(errors) >= max_reported_errors:
                break
            errors.append(
                ValidationIssue(
                    severity="error",
                    row_number=csv_row,
                    column="transaction_id",
                    message=f"Дублируется ID операции «{tid}» (уже встречался в строке {first_seen[tid]}).",
                    hint="Сделайте значение transaction_id уникальным для каждой строки.",
                )
            )

    # 3. Даты и время
    parsed_ts = pd.to_datetime(df["timestamp"], errors="coerce", format="mixed")
    bad_ts_mask = (df["timestamp"] != "") & parsed_ts.isna()
    for idx in df.index[bad_ts_mask].tolist():
        if len(errors) >= max_reported_errors:
            break
        raw_val = df.at[idx, "timestamp"]
        errors.append(
            ValidationIssue(
                severity="error",
                row_number=int(idx) + 2,
                column="timestamp",
                message=f"Неверный формат даты и времени: «{raw_val}».",
                hint="Используйте формат ГГГГ-ММ-ДД ЧЧ:ММ:СС, например 2026-11-14 03:12:45.",
            )
        )

    # 4. Суммы (число, строго > 0)
    amount_str = df["amount"].str.replace(" ", "", regex=False).str.replace(",", ".", regex=False)
    parsed_amt = pd.to_numeric(amount_str, errors="coerce")
    bad_amt_type = (df["amount"] != "") & parsed_amt.isna()
    for idx in df.index[bad_amt_type].tolist():
        if len(errors) >= max_reported_errors:
            break
        raw_val = df.at[idx, "amount"]
        errors.append(
            ValidationIssue(
                severity="error",
                row_number=int(idx) + 2,
                column="amount",
                message=f"Сумма «{raw_val}» не является числом.",
                hint="Укажите положительное число без валюты, например 49900.",
            )
        )

    neg_amt_mask = parsed_amt.notna() & (parsed_amt <= 0)
    for idx in df.index[neg_amt_mask].tolist():
        if len(errors) >= max_reported_errors:
            break
        raw_val = df.at[idx, "amount"]
        errors.append(
            ValidationIssue(
                severity="error",
                row_number=int(idx) + 2,
                column="amount",
                message=f"Сумма операции должна быть больше нуля (указано «{raw_val}»).",
                hint="Исправьте сумму на положительное значение или удалите ошибочную строку.",
            )
        )

    # 5. Возраст счёта отправителя (целое число >= 0)
    parsed_age = pd.to_numeric(df["sender_account_age_days"], errors="coerce")
    bad_age_type = (df["sender_account_age_days"] != "") & (
        parsed_age.isna() | (parsed_age % 1 != 0)
    )
    for idx in df.index[bad_age_type].tolist():
        if len(errors) >= max_reported_errors:
            break
        raw_val = df.at[idx, "sender_account_age_days"]
        errors.append(
            ValidationIssue(
                severity="error",
                row_number=int(idx) + 2,
                column="sender_account_age_days",
                message=f"Возраст счёта «{raw_val}» должен быть целым числом дней.",
                hint="Укажите целое неотрицательное число, например 12.",
            )
        )

    neg_age_mask = parsed_age.notna() & (parsed_age % 1 == 0) & (parsed_age < 0)
    for idx in df.index[neg_age_mask].tolist():
        if len(errors) >= max_reported_errors:
            break
        raw_val = df.at[idx, "sender_account_age_days"]
        errors.append(
            ValidationIssue(
                severity="error",
                row_number=int(idx) + 2,
                column="sender_account_age_days",
                message=f"Возраст счёта не может быть отрицательным (указано «{raw_val}»).",
                hint="Укажите число дней ≥ 0.",
            )
        )

    # Предупреждение о переводах самому себе
    self_tx = (
        (df["sender_account"] != "")
        & (df["receiver_account"] != "")
        & (df["sender_account"] == df["receiver_account"])
    )
    if self_tx.any():
        for idx in df.index[self_tx].tolist()[:5]:
            warnings.append(
                ValidationIssue(
                    severity="warning",
                    row_number=int(idx) + 2,
                    column="receiver_account",
                    message=f"Счёт отправителя и получателя совпадают ({df.at[idx, 'sender_account']}).",
                    hint="Проверьте, является ли это переводом между собственными счетами.",
                )
            )

    if errors:
        return LoadResult(df=None, errors=errors, warnings=warnings)

    df["timestamp"] = parsed_ts
    df["amount"] = parsed_amt.astype(float)
    df["sender_account_age_days"] = parsed_age.astype(int)
    df["channel"] = df["channel"].str.lower()

    df = df.sort_values(["timestamp", "transaction_id"], kind="mergesort").reset_index(drop=True)

    unique_accounts = len(set(df["sender_account"]) | set(df["receiver_account"]))
    summary: dict[str, object] = {
        "tx_count": int(len(df)),
        "account_count": int(unique_accounts),
        "total_amount": float(df["amount"].sum()),
        "avg_amount": float(df["amount"].mean()),
        "date_min": df["timestamp"].min(),
        "date_max": df["timestamp"].max(),
        "channels": df["channel"].value_counts().to_dict(),
        "cities": df["city"].value_counts().to_dict(),
    }

    return LoadResult(df=df, errors=[], warnings=warnings, summary=summary)


def format_tenge(amount: float | int) -> str:
    """Форматирует сумму с пробелами-разрядами и символом ₸."""
    rounded = round(float(amount))
    return f"{rounded:,}".replace(",", " ") + " ₸"
