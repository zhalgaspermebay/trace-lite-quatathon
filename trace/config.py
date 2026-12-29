"""Единый конфиг порогов, окон и весов для TRACE Lite.

ВАЖНО: в конфиге и правилах нет ни одного конкретного ID счёта или операции —
логика работает одинаково на любых новых CSV с транзакциями.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TraceConfig:
    # Уровни риска
    medium_threshold: int = 40
    high_threshold: int = 70

    # 1. Транзитная цепочка (A -> B -> C -> D...)
    chain_min_hops: int = 3
    chain_max_gap_minutes: int = 60
    chain_min_ratio: float = 0.85
    chain_max_ratio: float = 1.00
    chain_max_search_depth: int = 7

    # 2. Кольцо (деньги возвращаются отправителю через 3–5 переводов)
    ring_min_len: int = 3
    ring_max_len: int = 5
    ring_max_gap_hours: float = 6.0
    ring_max_amount_diff_ratio: float = 0.05  # <= 5% от начальной суммы

    # 3. Расщепление и сбор (X -> hub -> 3+ счёта -> common_sink)
    split_min_branches: int = 3
    split_max_window_hours: float = 2.0
    split_min_inflow_amount: float = 200_000.0
    split_out_ratio_min: float = 0.70  # hub расщепляет >= 70% прихода
    split_out_ratio_max: float = 1.05
    split_branch_fwd_ratio_min: float = 0.70  # каждый посредник переводит >= 70% дальше
    split_branch_fwd_ratio_max: float = 1.05

    # 4. Дробление под порог (structuring)
    struct_thresholds: tuple[int, ...] = (50_000, 100_000, 500_000)
    struct_band_low: float = 0.90  # 90–100% ниже порога
    struct_band_high: float = 1.00  # строго меньше порога
    struct_window_hours: float = 6.0
    struct_min_count: int = 3

    # 5. Сборщик (много входящих от разных людей + быстрый вывод)
    collector_min_senders: int = 8
    collector_in_window_hours: float = 24.0
    collector_out_window_hours: float = 6.0
    collector_min_out_ratio: float = 0.70

    # 6. Ночная серия (00:00–05:00)
    night_start_hour: int = 0
    night_end_hour: int = 5  # не включительно: 00:00–04:59:59
    night_window_minutes: int = 30
    night_min_count: int = 4
    night_median_multiplier: float = 2.0  # суммы выше обычных для счёта
    night_min_abs_amount: float = 15_000.0

    # 7. Аномальная сумма (без дальнейшего движения — средний риск, не высокий)
    anomaly_min_history: int = 3
    anomaly_ratio_medium: float = 5.0
    anomaly_ratio_high: float = 12.0
    anomaly_abs_large: float = 1_000_000.0

    # 8. Контекстные признаки (сами по себе максимум 39 баллов)
    young_account_days: int = 30
    city_change_hours: float = 6.0
    context_cap: int = 39

    # Фильтр ложных тревог: массовые выплаты (похоже на зарплату)
    payroll_min_age_days: int = 180
    payroll_start_hour: int = 8
    payroll_end_hour: int = 20
    payroll_window_hours: float = 4.0
    payroll_min_receivers: int = 10
    payroll_max_forward_share: float = 0.25  # доля получателей, быстро отправивших деньги дальше
    payroll_forward_window_hours: float = 6.0
    payroll_forward_ratio: float = 0.50
    payroll_score_cap: int = 35  # не получает 70+ и остаётся в низком/умеренном диапазоне

    # Isolation Forest (только небольшая добавка)
    iforest_max_bonus: int = 10
    iforest_contamination: float = 0.05
    iforest_random_state: int = 42

    # Базовые веса правил (в баллах до убывающего сложения)
    weights: dict[str, int] = field(
        default_factory=lambda: {
            "ring": 82,              # сильная схема -> сама даёт 70+
            "split_gather": 86,      # сильная схема -> сама даёт 70+
            "transit_chain": 78,     # сильная схема -> сама даёт 70+
            "structuring": 75,       # сильная схема -> сама даёт 70+
            "collector": 79,         # сильная схема -> сама даёт 70+
            "night_burst": 74,       # сильная схема -> сама даёт 70+
            "anomaly_amount": 42,    # одна крупная покупка -> средний риск
            "young_account": 18,     # контекст (потолок context_cap=39)
            "new_receiver": 10,      # контекст
            "city_change": 16,       # контекст
        }
    )

    # Ограничение на одиночную аномальную сумму без сильной схемы
    single_large_purchase_cap: int = 62


DEFAULT_CONFIG = TraceConfig()

# Человекочитаемые названия схем и правил
RULE_TITLES_RU: dict[str, str] = {
    "ring": "Кольцевой возврат",
    "split_gather": "Расщепление и сбор",
    "transit_chain": "Транзитная цепочка",
    "structuring": "Дробление под порог",
    "collector": "Сборщик и вывод",
    "night_burst": "Ночная серия",
    "anomaly_amount": "Аномальная сумма",
    "young_account": "Молодой счёт",
    "new_receiver": "Новый получатель",
    "city_change": "Смена города",
    "iforest": "Статистическая аномалия (Isolation Forest)",
    "payroll": "Похоже на массовую выплату",
}

STRONG_RULES: frozenset[str] = frozenset(
    {
        "ring",
        "split_gather",
        "transit_chain",
        "structuring",
        "collector",
        "night_burst",
    }
)

CONTEXT_RULES: frozenset[str] = frozenset(
    {
        "young_account",
        "new_receiver",
        "city_change",
    }
)
