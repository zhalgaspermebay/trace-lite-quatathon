"""Генерация results.csv в корне проекта через единую функцию скоринга."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path or sys.path[0] != str(ROOT):
    sys.path.insert(0, str(ROOT))
_cached_trace = sys.modules.get("trace")
if _cached_trace is not None and not hasattr(_cached_trace, "__path__"):
    del sys.modules["trace"]

from trace.config import RULE_TITLES_RU
from trace.loader import format_tenge, load_transactions
from trace.scoring import build_results_dataframe, score_transactions


def main() -> int:
    input_path = ROOT / "transactions.csv"
    output_path = ROOT / "results.csv"

    load_res = load_transactions(str(input_path))
    if not load_res.ok or load_res.df is None:
        print("Ошибка загрузки transactions.csv:", file=sys.stderr)
        for err in load_res.errors:
            print(" -", err.format_ru(), file=sys.stderr)
        return 1

    score_res = score_transactions(load_res.df)
    results_df = build_results_dataframe(score_res)
    results_df.to_csv(output_path, index=False)

    st = score_res.stats
    print(f"Сохранено: {output_path} ({len(results_df)} строк)")
    print(
        f"Высокий (70–100): {st['high_tx_count']} опер. | "
        f"Средний (40–69): {st['medium_tx_count']} опер. | "
        f"Низкий (0–39): {st['low_tx_count']} опер."
    )
    print(f"Сумма под высоким риском: {format_tenge(float(st['high_amount_sum']))}")
    print(f"Дел высокого риска: {st['high_cases_count']} | Массовых выплат: {st['payroll_cases_count']}")
    print("Разбивка 70+ по ведущему правилу:")
    for rule_id, cnt in st["high_rule_breakdown"].items():
        print(f"  - {RULE_TITLES_RU.get(rule_id, rule_id)} ({rule_id}): {cnt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
