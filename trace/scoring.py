"""Единый скоринг операций и счетов, сборка дел (кейсов) для интерфейса и results.csv."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from trace.config import (
    CONTEXT_RULES,
    DEFAULT_CONFIG,
    RULE_TITLES_RU,
    STRONG_RULES,
    TraceConfig,
)
from trace.explain import benign_explanations, analyst_checklist, risk_level_ru
from trace.loader import format_tenge
from trace.rules import RuleFinding, run_all_rules


@dataclass
class RiskCase:
    """Объединённое дело (кейс) для очереди аналитика."""

    case_id: str
    case_type: str  # ring | split_gather | transit_chain | structuring | collector | night_burst | anomaly_amount | payroll
    title_ru: str
    risk_score: int
    risk_level: str
    tx_ids: list[str]
    ordered_tx_ids: list[str]
    accounts: list[str]
    total_amount: float
    head_amount: float
    start_ts: str
    end_ts: str
    summary_reason: str
    reasons: list[dict[str, object]]
    benign_notes: list[str]
    checklist: list[str]
    is_payroll: bool = False
    meta: dict[str, object] = field(default_factory=dict)


@dataclass
class ScoreResult:
    """Полный результат анализа датасета (используется и UI, и export_results.py)."""

    tx_df: pd.DataFrame
    account_df: pd.DataFrame
    cases: list[RiskCase]
    findings: list[RuleFinding]
    stats: dict[str, object]


def _compute_iforest_bonus(df: pd.DataFrame, cfg: TraceConfig) -> np.ndarray:
    """Небольшая добавка от Isolation Forest (0..iforest_max_bonus баллов).

    Никогда не может сама поднять операцию до 70+.
    """
    n = len(df)
    if n < 20:
        return np.zeros(n, dtype=int)

    hours = df["timestamp"].dt.hour.to_numpy(dtype=float)
    is_night = ((hours >= cfg.night_start_hour) & (hours < cfg.night_end_hour)).astype(float)
    log_amt = np.log1p(df["amount"].to_numpy(dtype=float))
    log_age = np.log1p(df["sender_account_age_days"].to_numpy(dtype=float))

    sender_counts = df["sender_account"].map(df["sender_account"].value_counts()).to_numpy(dtype=float)
    sender_medians = df.groupby("sender_account")["amount"].transform("median").to_numpy(dtype=float)
    ratio_to_med = np.where(sender_medians > 0, df["amount"].to_numpy(dtype=float) / sender_medians, 1.0)
    log_ratio = np.log1p(np.clip(ratio_to_med, 0.0, 100.0))

    X = np.column_stack([log_amt, hours, is_night, log_age, np.log1p(sender_counts), log_ratio])

    model = IsolationForest(
        n_estimators=100,
        contamination=cfg.iforest_contamination,
        random_state=cfg.iforest_random_state,
    )
    model.fit(X)
    raw_scores = model.decision_function(X)  # ниже = аномальнее

    # Переводим только отрицательные/хвостовые значения в 0..max_bonus
    cutoff = float(np.quantile(raw_scores, 0.15))
    min_score = float(np.min(raw_scores))
    bonuses = np.zeros(n, dtype=int)
    if cutoff > min_score:
        norm = np.clip((cutoff - raw_scores) / (cutoff - min_score), 0.0, 1.0)
        bonuses = np.round(norm * cfg.iforest_max_bonus).astype(int)
    return bonuses


def _combine_with_diminishing(points_list: list[int]) -> list[int]:
    """Возвращает реальные вклады каждого правила с убывающим эффектом."""
    if not points_list:
        return []
    decays = [1.0, 0.30, 0.18, 0.10, 0.06]
    contribs: list[int] = []
    for idx, pts in enumerate(points_list):
        d = decays[idx] if idx < len(decays) else 0.04
        contribs.append(int(round(pts * d)))
    return contribs


def score_transactions(df: pd.DataFrame, cfg: TraceConfig = DEFAULT_CONFIG) -> ScoreResult:
    """Главная единая функция скоринга для интерфейса и ``results.csv``."""
    work_df = df.sort_values(["timestamp", "transaction_id"], kind="mergesort").reset_index(drop=True)
    findings = run_all_rules(work_df, cfg=cfg)
    iforest_bonus = _compute_iforest_bonus(work_df, cfg=cfg)

    # Индекс находок по transaction_id
    by_tx: dict[str, list[RuleFinding]] = defaultdict(list)
    for f in findings:
        for tid in f.tx_ids:
            by_tx[tid].append(f)

    # Строим дела (сначала сильные схемы, затем крупные одиночные, затем массовые выплаты)
    case_priority = {
        "split_gather": 0,
        "ring": 1,
        "collector": 2,
        "transit_chain": 3,
        "structuring": 4,
        "night_burst": 5,
        "anomaly_amount": 6,
        "payroll": 7,
    }
    case_tx_map: dict[str, str] = {}
    cases: list[RiskCase] = []
    tx_lookup = work_df.set_index("transaction_id")

    case_findings = [f for f in findings if f.rule_id in STRONG_RULES or f.rule_id in {"anomaly_amount", "payroll"}]
    case_findings.sort(key=lambda f: (case_priority.get(f.rule_id, 99), -f.points, -float(f.meta.get("amount_head", 0))))

    risk_scores: list[int] = []
    risk_levels: list[str] = []
    top_rules_col: list[str] = []
    reasons_list_col: list[list[dict[str, object]]] = []
    reasons_summary_col: list[str] = []
    is_payroll_col: list[bool] = []
    iforest_col: list[int] = []

    tx_score_map: dict[str, int] = {}

    for row_idx, row in enumerate(work_df.itertuples(index=False)):
        tid = str(row.transaction_id)
        tx_findings = by_tx.get(tid, [])

        # Дедупликация по rule_id (берём самую сильную находку каждого типа)
        best_by_rule: dict[str, RuleFinding] = {}
        for f in tx_findings:
            prev = best_by_rule.get(f.rule_id)
            if prev is None or f.points > prev.points:
                best_by_rule[f.rule_id] = f

        is_payroll = "payroll" in best_by_rule
        active_rules = [f for rid, f in best_by_rule.items() if rid != "payroll"]
        active_rules.sort(key=lambda f: f.points, reverse=True)

        has_strong = any(f.rule_id in STRONG_RULES for f in active_rules)
        has_anomaly = any(f.rule_id == "anomaly_amount" for f in active_rules)

        contribs = _combine_with_diminishing([f.points for f in active_rules])
        raw_total = sum(contribs)

        # Защита от ложных тревог и ограничения
        reason_entries: list[dict[str, object]] = []
        for f, c in zip(active_rules, contribs):
            text = f.per_tx_reason.get(tid, f.reason_ru)
            reason_entries.append(
                {
                    "rule_id": f.rule_id,
                    "title_ru": RULE_TITLES_RU.get(f.rule_id, f.rule_id),
                    "text": text,
                    "contribution": c,
                }
            )

        if_b = int(iforest_bonus[row_idx])
        if is_payroll:
            # Массовые выплаты получают пометку и не уходят в высокий риск
            score = min(raw_total, cfg.payroll_score_cap)
            payroll_f = best_by_rule["payroll"]
            reason_entries.insert(
                0,
                {
                    "rule_id": "payroll",
                    "title_ru": RULE_TITLES_RU["payroll"],
                    "text": payroll_f.per_tx_reason.get(tid, payroll_f.reason_ru),
                    "contribution": 0,
                },
            )
            if_b = 0
        elif has_strong:
            score = min(100, raw_total + min(if_b, 100 - raw_total))
            if if_b >= 4:
                reason_entries.append(
                    {
                        "rule_id": "iforest",
                        "title_ru": RULE_TITLES_RU["iforest"],
                        "text": f"Добавка модели Isolation Forest за нетипичное сочетание признаков (+{if_b} б.).",
                        "contribution": if_b,
                    }
                )
        elif has_anomaly:
            # Одиночная крупная операция без схемы -> средний риск, не высокий
            score = min(raw_total + if_b, cfg.single_large_purchase_cap)
            score = max(score, cfg.medium_threshold)
            if if_b >= 4 and score < cfg.single_large_purchase_cap:
                reason_entries.append(
                    {
                        "rule_id": "iforest",
                        "title_ru": RULE_TITLES_RU["iforest"],
                        "text": f"Добавка модели Isolation Forest (+{if_b} б., сама не повышает до высокого риска).",
                        "contribution": if_b,
                    }
                )
        else:
            # Только контекстные признаки + небольшая добавка IF -> максимум 39
            if active_rules:
                context_sum = sum(
                    int(round(f.points * d))
                    for f, d in zip(active_rules, [1.0, 0.5, 0.3])
                )
                score = min(context_sum + if_b, cfg.context_cap)
            else:
                score = min(if_b, cfg.context_cap)
                if if_b >= 5:
                    reason_entries.append(
                        {
                            "rule_id": "iforest",
                            "title_ru": RULE_TITLES_RU["iforest"],
                            "text": f"Небольшая статистическая аномалия (Isolation Forest, +{if_b} б.).",
                            "contribution": if_b,
                        }
                    )

        score = int(max(0, min(100, score)))
        level = risk_level_ru(score)

        # Ограничиваем 1–3 причинами в кратком описании
        top_reasons = reason_entries[:3]
        if not top_reasons or (score < cfg.medium_threshold and not is_payroll and not active_rules):
            top_reasons = [
                {
                    "rule_id": "none",
                    "title_ru": "Без замечаний",
                    "text": "Подозрительных признаков нет.",
                    "contribution": 0,
                }
            ]
        summary_text = " ".join(str(r["text"]) for r in top_reasons)

        tx_score_map[tid] = score
        risk_scores.append(score)
        risk_levels.append(level)
        top_rules_col.append(
            "payroll"
            if is_payroll
            else (active_rules[0].rule_id if active_rules else "none")
        )
        reasons_list_col.append(top_reasons)
        reasons_summary_col.append(summary_text)
        is_payroll_col.append(is_payroll)
        iforest_col.append(if_b)

    tx_df = work_df.copy()
    tx_df["risk_score"] = risk_scores
    tx_df["risk_level"] = risk_levels
    tx_df["top_rule"] = top_rules_col
    tx_df["reasons"] = reasons_list_col
    tx_df["reasons_summary"] = reasons_summary_col
    tx_df["is_payroll"] = is_payroll_col
    tx_df["iforest_bonus"] = iforest_col

    # Собираем дела для очереди
    for idx, f in enumerate(case_findings, start=1):
        # Для одиночной аномалии пропускаем, если операция уже входит в сильную схему
        if f.rule_id == "anomaly_amount" and any(tid in case_tx_map for tid in f.tx_ids):
            continue
        case_id = f"CASE-{idx:03d}"
        case_scores = [tx_score_map[tid] for tid in f.tx_ids if tid in tx_score_map]
        case_score = max(case_scores) if case_scores else min(100, f.points)
        if f.rule_id == "payroll":
            case_score = min(case_score, cfg.payroll_score_cap)

        ordered_ids = list(f.meta.get("ordered_tx_ids", f.tx_ids))
        label_ru = str(f.meta.get("label_ru", RULE_TITLES_RU.get(f.rule_id, f.rule_id)))
        start_ts = str(f.meta.get("start_ts", tx_lookup.loc[f.tx_ids[0], "timestamp"].strftime("%Y-%m-%d %H:%M:%S")))
        end_ts = str(f.meta.get("end_ts", tx_lookup.loc[f.tx_ids[-1], "timestamp"].strftime("%Y-%m-%d %H:%M:%S")))
        head_amt = float(f.meta.get("amount_head", sum(float(tx_lookup.loc[t, "amount"]) for t in f.tx_ids)))
        total_amt = float(f.meta.get("amount_sum", head_amt))

        # Собираем агрегированные причины дела
        case_reasons = [
            {
                "rule_id": f.rule_id,
                "title_ru": RULE_TITLES_RU.get(f.rule_id, f.rule_id),
                "text": f.reason_ru,
                "contribution": 0 if f.rule_id == "payroll" else min(case_score, f.points),
            }
        ]
        # Добавляем до 2 сопутствующих признаков (например, молодой счёт / смена города)
        seen_rids = {f.rule_id}
        extra_findings: list[RuleFinding] = []
        for tid in f.tx_ids:
            for rf in by_tx.get(tid, ()):
                if rf.rule_id not in seen_rids and rf.rule_id != "payroll":
                    extra_findings.append(rf)
                    seen_rids.add(rf.rule_id)
        extra_findings.sort(key=lambda r: r.points, reverse=True)
        for ef in extra_findings[:2]:
            case_reasons.append(
                {
                    "rule_id": ef.rule_id,
                    "title_ru": RULE_TITLES_RU.get(ef.rule_id, ef.rule_id),
                    "text": ef.reason_ru,
                    "contribution": int(round(ef.points * 0.25)),
                }
            )

        rc = RiskCase(
            case_id=case_id,
            case_type=f.rule_id,
            title_ru=label_ru,
            risk_score=int(case_score),
            risk_level=risk_level_ru(int(case_score)),
            tx_ids=list(dict.fromkeys(f.tx_ids)),
            ordered_tx_ids=list(dict.fromkeys(ordered_ids)),
            accounts=list(dict.fromkeys(f.accounts)),
            total_amount=total_amt,
            head_amount=head_amt,
            start_ts=start_ts,
            end_ts=end_ts,
            summary_reason=f.reason_ru,
            reasons=case_reasons,
            benign_notes=benign_explanations(f.rule_id),
            checklist=analyst_checklist(f.rule_id),
            is_payroll=(f.rule_id == "payroll"),
            meta=dict(f.meta),
        )
        cases.append(rc)
        if f.rule_id != "payroll":
            for tid in f.tx_ids:
                if tid not in case_tx_map:
                    case_tx_map[tid] = case_id

    cases.sort(key=lambda c: (c.is_payroll, -c.risk_score, -c.head_amount, c.start_ts))
    # Перенумеровываем дела в порядке отображения очереди
    id_remap: dict[str, str] = {}
    for new_idx, c in enumerate(cases, start=1):
        new_id = f"CASE-{new_idx:03d}"
        id_remap[c.case_id] = new_id
        c.case_id = new_id
    tx_df["case_id"] = tx_df["transaction_id"].map(
        lambda t: id_remap.get(case_tx_map[t], "") if t in case_tx_map else ""
    )

    # Балл по счетам
    all_accounts = sorted(set(tx_df["sender_account"]) | set(tx_df["receiver_account"]))
    acc_rows: list[dict[str, object]] = []
    cases_by_acc: dict[str, list[RiskCase]] = defaultdict(list)
    for c in cases:
        for a in c.accounts:
            cases_by_acc[a].append(c)

    for acc in all_accounts:
        mask_in = tx_df["receiver_account"] == acc
        mask_out = tx_df["sender_account"] == acc
        sub = tx_df[mask_in | mask_out]
        in_amt = float(tx_df.loc[mask_in, "amount"].sum())
        out_amt = float(tx_df.loc[mask_out, "amount"].sum())
        max_score = int(sub["risk_score"].max()) if not sub.empty else 0
        high_cnt = int((sub["risk_score"] >= cfg.high_threshold).sum())

        acc_cases = [c for c in cases_by_acc.get(acc, []) if not c.is_payroll]
        is_payroll_sender = bool(tx_df.loc[mask_out, "is_payroll"].any()) and not acc_cases

        if is_payroll_sender:
            acc_score = min(max_score, cfg.payroll_score_cap)
        else:
            acc_score = max_score

        top_reasons: list[str] = []
        if acc_cases:
            for c in acc_cases[:2]:
                top_reasons.append(c.summary_reason)
        elif is_payroll_sender:
            pc = [c for c in cases_by_acc.get(acc, []) if c.is_payroll]
            if pc:
                top_reasons.append(pc[0].summary_reason)
        elif acc_score >= cfg.medium_threshold:
            best_row = sub.sort_values("risk_score", ascending=False).iloc[0]
            top_reasons.append(str(best_row["reasons_summary"]))
        else:
            top_reasons.append("Подозрительных признаков нет.")

        acc_rows.append(
            {
                "account": acc,
                "risk_score": int(acc_score),
                "risk_level": risk_level_ru(int(acc_score)),
                "tx_count": int(len(sub)),
                "in_amount": in_amt,
                "out_amount": out_amt,
                "high_tx_count": high_cnt,
                "is_payroll_sender": is_payroll_sender,
                "case_ids": [c.case_id for c in cases_by_acc.get(acc, [])],
                "top_reasons": top_reasons,
            }
        )

    account_df = pd.DataFrame(acc_rows).sort_values(
        ["risk_score", "high_tx_count", "out_amount"], ascending=[False, False, False]
    ).reset_index(drop=True)

    high_mask = tx_df["risk_score"] >= cfg.high_threshold
    med_mask = (tx_df["risk_score"] >= cfg.medium_threshold) & (~high_mask)
    rule_breakdown = tx_df.loc[high_mask, "top_rule"].value_counts().to_dict()

    stats: dict[str, object] = {
        "tx_total": int(len(tx_df)),
        "high_tx_count": int(high_mask.sum()),
        "medium_tx_count": int(med_mask.sum()),
        "low_tx_count": int((~high_mask & ~med_mask).sum()),
        "high_amount_sum": float(tx_df.loc[high_mask, "amount"].sum()),
        "attention_amount_sum": float(tx_df.loc[tx_df["risk_score"] >= cfg.medium_threshold, "amount"].sum()),
        "high_cases_count": sum(1 for c in cases if not c.is_payroll and c.risk_score >= cfg.high_threshold),
        "total_cases_count": sum(1 for c in cases if not c.is_payroll),
        "payroll_cases_count": sum(1 for c in cases if c.is_payroll),
        "high_rule_breakdown": rule_breakdown,
        "high_accounts_count": int((account_df["risk_score"] >= cfg.high_threshold).sum()),
    }

    return ScoreResult(
        tx_df=tx_df,
        account_df=account_df,
        cases=cases,
        findings=findings,
        stats=stats,
    )


def build_results_dataframe(score_result: ScoreResult) -> pd.DataFrame:
    """Формирует DataFrame строго в формате results.csv: TRANSACTION_ID,RISK_SCORE."""
    out = score_result.tx_df[["transaction_id", "risk_score"]].copy()
    out = out.sort_values("transaction_id", kind="mergesort").reset_index(drop=True)
    out.columns = ["TRANSACTION_ID", "RISK_SCORE"]
    out["RISK_SCORE"] = out["RISK_SCORE"].astype(int)
    return out
