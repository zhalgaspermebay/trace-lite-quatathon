"""Детекторы схем и признаков риска для TRACE Lite.

Все пороги берутся из ``TraceConfig``. В модуле нет ни одного зашитого
ID счёта или операции — логика полностью обобщается на новые CSV.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from trace.config import DEFAULT_CONFIG, TraceConfig
from trace.loader import format_tenge


@dataclass
class RuleFinding:
    """Одна находка правила (схема, серия или одиночный признак)."""

    rule_id: str
    tx_ids: list[str]
    accounts: list[str]
    reason_ru: str
    points: int
    per_tx_reason: dict[str, str] = field(default_factory=dict)
    meta: dict[str, object] = field(default_factory=dict)


@dataclass
class _TxRec:
    tx_id: str
    ts: float  # seconds since epoch
    ts_str: str
    date_str: str
    hour: int
    sender: str
    receiver: str
    amount: float
    channel: str
    city: str
    age: int


def _plural_ru(n: int, one: str, few: str, many: str) -> str:
    n_abs = abs(int(n))
    if 11 <= n_abs % 100 <= 14:
        return many
    rem = n_abs % 10
    if rem == 1:
        return one
    if 2 <= rem <= 4:
        return few
    return many


def _to_records(df: pd.DataFrame) -> list[_TxRec]:
    # Независимо от разрешения datetime64 (s/ms/us/ns) в pandas 2.x / 3.x
    ts_sec = ((df["timestamp"] - pd.Timestamp("1970-01-01")) / pd.Timedelta("1s")).to_numpy(dtype=float)
    ts_strs = df["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S").tolist()
    date_strs = df["timestamp"].dt.strftime("%d.%m").tolist()
    hours = df["timestamp"].dt.hour.tolist()
    records: list[_TxRec] = []
    for i, row in enumerate(df.itertuples(index=False)):
        records.append(
            _TxRec(
                tx_id=str(row.transaction_id),
                ts=float(ts_sec[i]),
                ts_str=ts_strs[i],
                date_str=date_strs[i],
                hour=int(hours[i]),
                sender=str(row.sender_account),
                receiver=str(row.receiver_account),
                amount=float(row.amount),
                channel=str(row.channel),
                city=str(row.city),
                age=int(row.sender_account_age_days),
            )
        )
    records.sort(key=lambda r: (r.ts, r.tx_id))
    return records


def _build_out_index(records: list[_TxRec]) -> dict[str, list[_TxRec]]:
    out_idx: dict[str, list[_TxRec]] = defaultdict(list)
    for r in records:
        out_idx[r.sender].append(r)
    return out_idx


def _build_in_index(records: list[_TxRec]) -> dict[str, list[_TxRec]]:
    in_idx: dict[str, list[_TxRec]] = defaultdict(list)
    for r in records:
        in_idx[r.receiver].append(r)
    return in_idx


def _fmt_gap(seconds: float) -> str:
    mins = max(1, round(seconds / 60))
    if mins < 60:
        return f"{mins} мин"
    hours = mins // 60
    rem = mins % 60
    return f"{hours} ч {rem} мин" if rem else f"{hours} ч"


def _detect_rings(
    records: list[_TxRec], out_idx: dict[str, list[_TxRec]], cfg: TraceConfig
) -> list[RuleFinding]:
    """Свой признак: кольцевой возврат средств через 3–5 переводов."""
    max_gap_s = cfg.ring_max_gap_hours * 3600
    tol = cfg.ring_max_amount_diff_ratio
    seen_sigs: set[tuple[str, ...]] = set()
    findings: list[RuleFinding] = []

    for start in records:
        origin = start.sender
        if start.receiver == origin:
            continue

        def dfs(path: list[_TxRec], visited: set[str]) -> None:
            curr = path[-1]
            depth = len(path)
            if depth >= cfg.ring_max_len:
                return
            for nxt in out_idx.get(curr.receiver, ()):
                gap = nxt.ts - curr.ts
                if gap <= 0:
                    continue
                if gap > max_gap_s:
                    break
                # Проверка близости суммы к стартовой (<= 5%)
                if abs(nxt.amount - start.amount) > tol * start.amount:
                    continue
                # Замыкание кольца
                if nxt.receiver == origin:
                    if depth + 1 < cfg.ring_min_len:
                        continue
                    cycle = path + [nxt]
                    amts = [t.amount for t in cycle]
                    if (max(amts) - min(amts)) > tol * max(amts):
                        continue
                    sig = tuple(sorted(t.tx_id for t in cycle))
                    if sig in seen_sigs:
                        continue
                    seen_sigs.add(sig)

                    accounts = [t.sender for t in cycle] + [origin]
                    total_dur = cycle[-1].ts - cycle[0].ts
                    diff_pct = (max(amts) - min(amts)) / max(amts) * 100
                    tx_ids = [t.tx_id for t in cycle]
                    reason = (
                        f"Кольцевой возврат из {len(cycle)} переводов на {origin}: "
                        f"старт {format_tenge(cycle[0].amount)}, возврат {format_tenge(cycle[-1].amount)} "
                        f"(разброс {diff_pct:.1f}%) за {_fmt_gap(total_dur)} ({', '.join(tx_ids)})."
                    )
                    per_tx: dict[str, str] = {}
                    for idx, t in enumerate(cycle, start=1):
                        per_tx[t.tx_id] = (
                            f"Шаг {idx} из {len(cycle)} в кольце к {origin}: "
                            f"{t.sender}→{t.receiver} {format_tenge(t.amount)} "
                            f"(разброс сумм {diff_pct:.1f}%, окно {_fmt_gap(total_dur)})."
                        )
                    findings.append(
                        RuleFinding(
                            rule_id="ring",
                            tx_ids=tx_ids,
                            accounts=accounts,
                            reason_ru=reason,
                            points=cfg.weights["ring"],
                            per_tx_reason=per_tx,
                            meta={
                                "label_ru": f"Кольцо из {len(cycle)} счетов, {format_tenge(cycle[0].amount)}",
                                "cycle_len": len(cycle),
                                "amount_sum": sum(amts),
                                "amount_head": cycle[0].amount,
                                "diff_pct": round(diff_pct, 2),
                                "duration_sec": total_dur,
                                "start_ts": cycle[0].ts_str,
                                "end_ts": cycle[-1].ts_str,
                                "ordered_tx_ids": tx_ids,
                            },
                        )
                    )
                    continue

                if nxt.receiver in visited:
                    continue
                dfs(path + [nxt], visited | {nxt.receiver})

        dfs([start], {origin, start.receiver})

    return findings


def _detect_split_gather(
    records: list[_TxRec], out_idx: dict[str, list[_TxRec]], cfg: TraceConfig
) -> list[RuleFinding]:
    """Свой признак: крупный приход расщепляется на 3+ счёта и за 2 ч собирается в один."""
    win_s = cfg.split_max_window_hours * 3600
    seen_sigs: set[tuple[str, ...]] = set()
    findings: list[RuleFinding] = []

    for tx0 in records:
        if tx0.amount < cfg.split_min_inflow_amount:
            continue
        hub = tx0.receiver
        source = tx0.sender
        if hub == source:
            continue

        # Выходы с hub в пределах окна
        splits = [
            t
            for t in out_idx.get(hub, ())
            if 0 < (t.ts - tx0.ts) <= win_s and t.receiver != source and t.receiver != hub
        ]
        if len(splits) < cfg.split_min_branches:
            continue

        # Для каждого посредника собираем его быстрые дальнейшие переводы
        by_sink: dict[str, list[tuple[_TxRec, _TxRec]]] = defaultdict(list)
        for sp in splits:
            mid = sp.receiver
            for ga in out_idx.get(mid, ()):
                if ga.ts <= sp.ts:
                    continue
                if ga.ts - tx0.ts > win_s:
                    break
                if ga.receiver in {hub, mid, source}:
                    continue
                ratio = ga.amount / sp.amount if sp.amount > 0 else 0
                if cfg.split_branch_fwd_ratio_min <= ratio <= cfg.split_branch_fwd_ratio_max:
                    by_sink[ga.receiver].append((sp, ga))

        for sink, pairs in by_sink.items():
            # Уникальные посредники (берём ближайший по времени перевод для каждого)
            best_by_mid: dict[str, tuple[_TxRec, _TxRec]] = {}
            for sp, ga in pairs:
                if sp.receiver not in best_by_mid or ga.ts < best_by_mid[sp.receiver][1].ts:
                    best_by_mid[sp.receiver] = (sp, ga)
            if len(best_by_mid) < cfg.split_min_branches:
                continue

            chosen = sorted(best_by_mid.values(), key=lambda p: p[0].ts)
            split_sum = sum(p[0].amount for p in chosen)
            gather_sum = sum(p[1].amount for p in chosen)
            split_ratio = split_sum / tx0.amount
            if not (cfg.split_out_ratio_min <= split_ratio <= cfg.split_out_ratio_max):
                continue

            ordered_txs = [tx0] + [p[0] for p in chosen] + sorted([p[1] for p in chosen], key=lambda t: t.ts)
            sig = tuple(sorted(t.tx_id for t in ordered_txs))
            if sig in seen_sigs:
                continue
            seen_sigs.add(sig)

            mids = [p[0].receiver for p in chosen]
            accounts = [source, hub] + mids + [sink]
            tx_ids = [t.tx_id for t in ordered_txs]
            total_dur = ordered_txs[-1].ts - tx0.ts
            gather_pct = gather_sum / tx0.amount * 100

            reason = (
                f"Схема «расщепление и сбор»: {format_tenge(tx0.amount)} ({tx0.tx_id}) на {hub} "
                f"разбито на {len(chosen)} счёта ({', '.join(mids)}) и за {_fmt_gap(total_dur)} "
                f"собрано на {sink} ({format_tenge(gather_sum)}, {gather_pct:.0f}% от входа)."
            )
            per_tx: dict[str, str] = {
                tx0.tx_id: (
                    f"Вход схемы расщепления: {format_tenge(tx0.amount)} на {hub}, "
                    f"затем разбито на {len(chosen)} счёта и собрано на {sink} за {_fmt_gap(total_dur)}."
                )
            }
            for sp, ga in chosen:
                fwd_pct = ga.amount / sp.amount * 100
                per_tx[sp.tx_id] = (
                    f"Расщепление {format_tenge(tx0.amount)} ({tx0.tx_id}) через {hub}: "
                    f"{format_tenge(sp.amount)} на посредника {sp.receiver}, который вывел {fwd_pct:.0f}% на {sink}."
                )
                per_tx[ga.tx_id] = (
                    f"Сбор на {sink}: {sp.receiver} перевёл {format_tenge(ga.amount)} "
                    f"({fwd_pct:.0f}% от прихода {sp.tx_id}) через {_fmt_gap(ga.ts - sp.ts)}."
                )

            findings.append(
                RuleFinding(
                    rule_id="split_gather",
                    tx_ids=tx_ids,
                    accounts=accounts,
                    reason_ru=reason,
                    points=cfg.weights["split_gather"],
                    per_tx_reason=per_tx,
                    meta={
                        "label_ru": (
                            f"Расщепление и сбор ({len(chosen)} "
                            f"{_plural_ru(len(chosen), 'посредник', 'посредника', 'посредников')}), "
                            f"{format_tenge(tx0.amount)}"
                        ),
                        "amount_head": tx0.amount,
                        "amount_sum": tx0.amount + gather_sum,
                        "duration_sec": total_dur,
                        "hub": hub,
                        "sink": sink,
                        "mids": mids,
                        "start_ts": tx0.ts_str,
                        "end_ts": ordered_txs[-1].ts_str,
                        "ordered_tx_ids": tx_ids,
                    },
                )
            )

    return findings


def _detect_transit_chains(
    records: list[_TxRec],
    out_idx: dict[str, list[_TxRec]],
    cfg: TraceConfig,
    excluded_tx_ids: set[str],
) -> list[RuleFinding]:
    """Транзитная цепочка A→B→C→D... (3+ перевода, пауза ≤ 60 мин, 85–100% суммы)."""
    max_gap_s = cfg.chain_max_gap_minutes * 60
    candidate_chains: list[list[_TxRec]] = []

    for start in records:
        if start.tx_id in excluded_tx_ids or start.sender == start.receiver:
            continue

        def dfs(path: list[_TxRec], visited: set[str]) -> None:
            curr = path[-1]
            extended = False
            if len(path) < cfg.chain_max_search_depth:
                for nxt in out_idx.get(curr.receiver, ()):
                    if nxt.tx_id in excluded_tx_ids:
                        continue
                    gap = nxt.ts - curr.ts
                    if gap <= 0:
                        continue
                    if gap > max_gap_s:
                        break
                    if nxt.receiver in visited:
                        continue
                    ratio = nxt.amount / curr.amount if curr.amount > 0 else 0
                    if cfg.chain_min_ratio <= ratio <= cfg.chain_max_ratio:
                        extended = True
                        dfs(path + [nxt], visited | {nxt.receiver})
            if not extended and len(path) >= cfg.chain_min_hops:
                candidate_chains.append(path)

        dfs([start], {start.sender, start.receiver})

    # Оставляем только максимальные цепочки (не являющиеся подпоследовательностью более длинной)
    candidate_chains.sort(key=len, reverse=True)
    maximal: list[list[_TxRec]] = []
    used_sets: list[set[str]] = []
    for ch in candidate_chains:
        s = {t.tx_id for t in ch}
        if any(s.issubset(u) for u in used_sets):
            continue
        maximal.append(ch)
        used_sets.append(s)

    findings: list[RuleFinding] = []
    for ch in maximal:
        accounts = [ch[0].sender] + [t.receiver for t in ch]
        tx_ids = [t.tx_id for t in ch]
        total_dur = ch[-1].ts - ch[0].ts
        retention = ch[-1].amount / ch[0].amount * 100
        reason = (
            f"Транзитная цепочка из {len(ch)} переводов ({' → '.join(accounts)}): "
            f"{format_tenge(ch[0].amount)} дошли до {ch[-1].receiver} как {format_tenge(ch[-1].amount)} "
            f"({retention:.0f}%) за {_fmt_gap(total_dur)} ({', '.join(tx_ids)})."
        )
        per_tx: dict[str, str] = {}
        for idx, t in enumerate(ch):
            if idx == 0:
                nxt = ch[1]
                pct = nxt.amount / t.amount * 100
                per_tx[t.tx_id] = (
                    f"Старт цепочки из {len(ch)} шагов: {format_tenge(t.amount)} → {t.receiver}, "
                    f"через {_fmt_gap(nxt.ts - t.ts)} ушло {pct:.0f}% дальше ({nxt.tx_id})."
                )
            else:
                prev = ch[idx - 1]
                pct = t.amount / prev.amount * 100
                per_tx[t.tx_id] = (
                    f"Шаг {idx + 1} из {len(ch)}: получил {format_tenge(prev.amount)} ({prev.tx_id}) "
                    f"и через {_fmt_gap(t.ts - prev.ts)} отправил {pct:.0f}% дальше."
                )

        findings.append(
            RuleFinding(
                rule_id="transit_chain",
                tx_ids=tx_ids,
                accounts=accounts,
                reason_ru=reason,
                points=cfg.weights["transit_chain"],
                per_tx_reason=per_tx,
                meta={
                    "label_ru": (
                        f"Транзитная цепочка ({len(ch)} "
                        f"{_plural_ru(len(ch), 'шаг', 'шага', 'шагов')}), "
                        f"{format_tenge(ch[0].amount)}"
                    ),
                    "hops": len(ch),
                    "amount_head": ch[0].amount,
                    "amount_sum": sum(t.amount for t in ch),
                    "retention_pct": round(retention, 1),
                    "duration_sec": total_dur,
                    "start_ts": ch[0].ts_str,
                    "end_ts": ch[-1].ts_str,
                    "ordered_tx_ids": tx_ids,
                },
            )
        )

    return findings


def _detect_structuring(records: list[_TxRec], cfg: TraceConfig) -> list[RuleFinding]:
    """Дробление: 3+ перевода одной паре за 6 ч на 90–100% ниже круглого порога."""
    win_s = cfg.struct_window_hours * 3600
    by_pair: dict[tuple[str, str], list[_TxRec]] = defaultdict(list)
    for r in records:
        by_pair[(r.sender, r.receiver)].append(r)

    findings: list[RuleFinding] = []
    for (sender, receiver), txs in by_pair.items():
        for thr in cfg.struct_thresholds:
            low = thr * cfg.struct_band_low
            band = [t for t in txs if low <= t.amount < thr]
            if len(band) < cfg.struct_min_count:
                continue

            # Собираем перекрывающиеся окна по 6 ч, где >= min_count операций
            qualifying: list[list[_TxRec]] = []
            i = 0
            while i < len(band):
                j = i
                while j < len(band) and band[j].ts - band[i].ts <= win_s:
                    j += 1
                if j - i >= cfg.struct_min_count:
                    if qualifying and band[i].ts <= qualifying[-1][-1].ts:
                        # Объединяем перекрывающееся окно
                        existing_ids = {t.tx_id for t in qualifying[-1]}
                        for t in band[i:j]:
                            if t.tx_id not in existing_ids:
                                qualifying[-1].append(t)
                                existing_ids.add(t.tx_id)
                    else:
                        qualifying.append(list(band[i:j]))
                i += 1

            for cluster in qualifying:
                cluster.sort(key=lambda t: t.ts)
                total = sum(t.amount for t in cluster)
                tx_ids = [t.tx_id for t in cluster]
                dur = cluster[-1].ts - cluster[0].ts
                reason = (
                    f"Дробление под порог {format_tenge(thr)}: {len(cluster)} "
                    f"{_plural_ru(len(cluster), 'перевод', 'перевода', 'переводов')} "
                    f"{sender}→{receiver} на сумму {format_tenge(total)} за {_fmt_gap(dur)} "
                    f"({', '.join(tx_ids)})."
                )
                per_tx = {
                    t.tx_id: (
                        f"Сумма {format_tenge(t.amount)} чуть ниже порога {format_tenge(thr)} "
                        f"({t.amount / thr * 100:.1f}%): серия из {len(cluster)} переводов на {format_tenge(total)}."
                    )
                    for t in cluster
                }
                findings.append(
                    RuleFinding(
                        rule_id="structuring",
                        tx_ids=tx_ids,
                        accounts=[sender, receiver],
                        reason_ru=reason,
                        points=cfg.weights["structuring"],
                        per_tx_reason=per_tx,
                        meta={
                            "label_ru": f"Дробление под {format_tenge(thr)} ({len(cluster)} опер.), {format_tenge(total)}",
                            "threshold": thr,
                            "count": len(cluster),
                            "amount_head": total,
                            "amount_sum": total,
                            "duration_sec": dur,
                            "start_ts": cluster[0].ts_str,
                            "end_ts": cluster[-1].ts_str,
                            "ordered_tx_ids": tx_ids,
                        },
                    )
                )

    return findings


def _detect_collectors(
    records: list[_TxRec],
    in_idx: dict[str, list[_TxRec]],
    out_idx: dict[str, list[_TxRec]],
    cfg: TraceConfig,
    excluded_tx_ids: set[str],
) -> list[RuleFinding]:
    """Сборщик: 8+ разных отправителей за 24 ч, затем 70%+ собранного уходит дальше за 6 ч."""
    in_win_s = cfg.collector_in_window_hours * 3600
    out_win_s = cfg.collector_out_window_hours * 3600
    findings: list[RuleFinding] = []

    for acc, outs in out_idx.items():
        ins = [t for t in in_idx.get(acc, ()) if t.tx_id not in excluded_tx_ids]
        if len(ins) < cfg.collector_min_senders:
            continue

        used_out_ids: set[str] = set()
        for out_tx in outs:
            if out_tx.tx_id in used_out_ids or out_tx.tx_id in excluded_tx_ids:
                continue

            # Входящие за 24 ч до вывода
            in_window = [
                t for t in ins if 0 < (out_tx.ts - t.ts) <= in_win_s
            ]
            senders = {t.sender for t in in_window}
            if len(senders) < cfg.collector_min_senders:
                continue

            last_in_ts = max(t.ts for t in in_window)
            # Запрещаем слишком поздний вывод (> 6 ч после последнего входящего)
            if out_tx.ts - last_in_ts > out_win_s:
                continue

            in_sum = sum(t.amount for t in in_window)
            # Учитываем все исходящие в окне 6 ч после последнего входящего (начиная с out_tx)
            out_cluster = [
                t
                for t in outs
                if t.tx_id not in excluded_tx_ids
                and last_in_ts < t.ts <= last_in_ts + out_win_s
                and t.ts >= out_tx.ts - 60
            ]
            out_sum = sum(t.amount for t in out_cluster)
            if in_sum <= 0 or out_sum < cfg.collector_min_out_ratio * in_sum:
                continue

            # Пропускаем, если вывод — просто часть крошечной суммы (страховка)
            if len(out_cluster) > len(senders) and out_sum < 100_000:
                continue

            for t in out_cluster:
                used_out_ids.add(t.tx_id)

            all_txs = sorted(in_window + out_cluster, key=lambda t: t.ts)
            tx_ids = [t.tx_id for t in all_txs]
            out_pct = out_sum / in_sum * 100
            receivers = list(dict.fromkeys(t.receiver for t in out_cluster))
            accounts = list(dict.fromkeys([t.sender for t in in_window] + [acc] + receivers))

            reason = (
                f"Сборщик {acc}: получил {format_tenge(in_sum)} от {len(senders)} отправителей за 24 ч, "
                f"затем вывел {format_tenge(out_sum)} ({out_pct:.0f}%) на {', '.join(receivers)} "
                f"через {_fmt_gap(out_cluster[0].ts - last_in_ts)}."
            )
            per_tx: dict[str, str] = {}
            for t in in_window:
                per_tx[t.tx_id] = (
                    f"Входящий в сбор на {acc}: {len(senders)} отправителей собрали {format_tenge(in_sum)}, "
                    f"затем {out_pct:.0f}% выведено на {', '.join(receivers)} ({out_cluster[0].tx_id})."
                )
            for t in out_cluster:
                per_tx[t.tx_id] = (
                    f"Вывод собранных средств с {acc}: {format_tenge(t.amount)} "
                    f"({out_pct:.0f}% от {format_tenge(in_sum)}, собранных от {len(senders)} счетов за 24 ч)."
                )

            findings.append(
                RuleFinding(
                    rule_id="collector",
                    tx_ids=tx_ids,
                    accounts=accounts,
                    reason_ru=reason,
                    points=cfg.weights["collector"],
                    per_tx_reason=per_tx,
                    meta={
                        "label_ru": f"Сборщик на {acc} ({len(senders)} отпр.), {format_tenge(in_sum)}",
                        "collector_account": acc,
                        "sender_count": len(senders),
                        "out_pct": round(out_pct, 1),
                        "amount_head": in_sum,
                        "amount_sum": in_sum + out_sum,
                        "in_tx_ids": [t.tx_id for t in in_window],
                        "out_tx_ids": [t.tx_id for t in out_cluster],
                        "start_ts": all_txs[0].ts_str,
                        "end_ts": all_txs[-1].ts_str,
                        "ordered_tx_ids": tx_ids,
                    },
                )
            )

    return findings


def _detect_night_bursts(records: list[_TxRec], cfg: TraceConfig) -> list[RuleFinding]:
    """Ночная серия: 00:00–05:00, 4+ переводов за 30 мин с суммами выше обычных для счёта."""
    win_s = cfg.night_window_minutes * 60
    by_sender: dict[str, list[_TxRec]] = defaultdict(list)
    for r in records:
        by_sender[r.sender].append(r)

    global_median = float(np.median([r.amount for r in records])) if records else 0.0
    findings: list[RuleFinding] = []

    for sender, txs in by_sender.items():
        day_amts = [t.amount for t in txs if not (cfg.night_start_hour <= t.hour < cfg.night_end_hour)]
        base_median = float(np.median(day_amts)) if len(day_amts) >= 2 else global_median
        min_amt = max(cfg.night_min_abs_amount, cfg.night_median_multiplier * base_median)

        night_txs = [
            t
            for t in txs
            if (cfg.night_start_hour <= t.hour < cfg.night_end_hour) and t.amount >= min_amt
        ]
        if len(night_txs) < cfg.night_min_count:
            continue

        qualifying: list[list[_TxRec]] = []
        i = 0
        while i < len(night_txs):
            j = i
            while j < len(night_txs) and night_txs[j].ts - night_txs[i].ts <= win_s:
                j += 1
            if j - i >= cfg.night_min_count:
                if qualifying and night_txs[i].ts <= qualifying[-1][-1].ts:
                    seen = {t.tx_id for t in qualifying[-1]}
                    for t in night_txs[i:j]:
                        if t.tx_id not in seen:
                            qualifying[-1].append(t)
                            seen.add(t.tx_id)
                else:
                    qualifying.append(list(night_txs[i:j]))
            i += 1

        for cluster in qualifying:
            cluster.sort(key=lambda t: t.ts)
            total = sum(t.amount for t in cluster)
            avg_amt = total / len(cluster)
            mult = avg_amt / base_median if base_median > 0 else 0
            dur = cluster[-1].ts - cluster[0].ts
            tx_ids = [t.tx_id for t in cluster]
            accounts = list(dict.fromkeys([sender] + [t.receiver for t in cluster]))
            reason = (
                f"Ночная серия с {sender}: {len(cluster)} переводов с "
                f"{cluster[0].ts_str[11:16]} до {cluster[-1].ts_str[11:16]} "
                f"(за {_fmt_gap(dur)}) на сумму {format_tenge(total)} — "
                f"в {mult:.1f}× выше обычной суммы ({format_tenge(base_median)})."
            )
            per_tx = {
                t.tx_id: (
                    f"Ночная операция в {t.ts_str[11:16]}: часть серии из {len(cluster)} переводов "
                    f"на {format_tenge(total)} ({t.amount / base_median:.1f}× выше медианы {format_tenge(base_median)})."
                )
                for t in cluster
            }
            findings.append(
                RuleFinding(
                    rule_id="night_burst",
                    tx_ids=tx_ids,
                    accounts=accounts,
                    reason_ru=reason,
                    points=cfg.weights["night_burst"],
                    per_tx_reason=per_tx,
                    meta={
                        "label_ru": f"Ночная серия ({len(cluster)} опер.), {format_tenge(total)}",
                        "count": len(cluster),
                        "amount_head": total,
                        "amount_sum": total,
                        "median_base": round(base_median, 0),
                        "multiplier": round(mult, 1),
                        "duration_sec": dur,
                        "start_ts": cluster[0].ts_str,
                        "end_ts": cluster[-1].ts_str,
                        "ordered_tx_ids": tx_ids,
                    },
                )
            )

    return findings


def _detect_payroll(
    records: list[_TxRec], out_idx: dict[str, list[_TxRec]], cfg: TraceConfig
) -> list[RuleFinding]:
    """Детектор массовых выплат (зарплата / бонусы) для подавления ложных тревог."""
    win_s = cfg.payroll_window_hours * 3600
    fwd_win_s = cfg.payroll_forward_window_hours * 3600
    findings: list[RuleFinding] = []

    for sender, txs in out_idx.items():
        day_old = [
            t
            for t in txs
            if t.age >= cfg.payroll_min_age_days
            and cfg.payroll_start_hour <= t.hour < cfg.payroll_end_hour
        ]
        if len(day_old) < cfg.payroll_min_receivers:
            continue

        clusters: list[list[_TxRec]] = []
        i = 0
        while i < len(day_old):
            j = i
            while j < len(day_old) and day_old[j].ts - day_old[i].ts <= win_s:
                j += 1
            sub = day_old[i:j]
            if len({t.receiver for t in sub}) >= cfg.payroll_min_receivers:
                if clusters and sub[0].ts <= clusters[-1][-1].ts:
                    seen = {t.tx_id for t in clusters[-1]}
                    for t in sub:
                        if t.tx_id not in seen:
                            clusters[-1].append(t)
                            seen.add(t.tx_id)
                else:
                    clusters.append(list(sub))
            i += 1

        for cluster in clusters:
            unique_recs = len({t.receiver for t in cluster})
            forwarded = 0
            for t in cluster:
                fwd_sum = sum(
                    o.amount
                    for o in out_idx.get(t.receiver, ())
                    if 0 < (o.ts - t.ts) <= fwd_win_s
                )
                if fwd_sum >= cfg.payroll_forward_ratio * t.amount:
                    forwarded += 1
            fwd_share = forwarded / len(cluster)
            if fwd_share >= cfg.payroll_max_forward_share:
                continue

            total = sum(t.amount for t in cluster)
            tx_ids = [t.tx_id for t in cluster]
            reason = (
                f"Похоже на массовую выплату: старый счёт {sender} ({cluster[0].age} дн.) "
                f"днём перевёл {format_tenge(total)} на {unique_recs} разных счетов; "
                f"дальше деньги быстро переслали только {forwarded} из {len(cluster)} ({fwd_share * 100:.0f}%)."
            )
            per_tx = {
                t.tx_id: (
                    f"Похоже на массовую выплату: {unique_recs} получателей днём со счёта {sender} "
                    f"({t.age} дн.), дальнейшего транзита нет ({forwarded} из {len(cluster)})."
                )
                for t in cluster
            }
            findings.append(
                RuleFinding(
                    rule_id="payroll",
                    tx_ids=tx_ids,
                    accounts=[sender],
                    reason_ru=reason,
                    points=0,
                    per_tx_reason=per_tx,
                    meta={
                        "label_ru": f"Массовая выплата ({unique_recs} получ.), {format_tenge(total)}",
                        "receiver_count": unique_recs,
                        "forward_share": round(fwd_share, 2),
                        "amount_head": total,
                        "amount_sum": total,
                        "start_ts": cluster[0].ts_str,
                        "end_ts": cluster[-1].ts_str,
                        "ordered_tx_ids": tx_ids,
                    },
                )
            )

    return findings


def _detect_anomaly_amounts(
    records: list[_TxRec],
    out_idx: dict[str, list[_TxRec]],
    cfg: TraceConfig,
    payroll_tx_ids: set[str],
) -> list[RuleFinding]:
    """Аномальная сумма относительно прошлых операций счёта."""
    findings: list[RuleFinding] = []
    for sender, txs in out_idx.items():
        past_amounts: list[float] = []
        for idx, t in enumerate(txs):
            if t.tx_id in payroll_tx_ids:
                continue
            ref_amounts = (
                past_amounts
                if len(past_amounts) >= cfg.anomaly_min_history
                else [o.amount for j, o in enumerate(txs) if j != idx and o.tx_id not in payroll_tx_ids]
            )
            median_amt = float(np.median(ref_amounts)) if len(ref_amounts) >= cfg.anomaly_min_history else 0.0
            ratio = (t.amount / median_amt) if median_amt > 0 else 0.0

            is_large_abs = t.amount >= cfg.anomaly_abs_large
            is_high_ratio = median_amt > 0 and ratio >= cfg.anomaly_ratio_medium and t.amount >= 100_000

            if is_large_abs or is_high_ratio:
                if median_amt > 0 and ratio >= cfg.anomaly_ratio_medium:
                    reason = (
                        f"Сумма {format_tenge(t.amount)} в {ratio:.1f}× выше обычной "
                        f"для счёта {sender} (медиана {format_tenge(median_amt)})."
                    )
                    if is_large_abs:
                        pts = 56
                    elif ratio >= cfg.anomaly_ratio_high:
                        pts = 50
                    else:
                        pts = 44
                else:
                    reason = (
                        f"Крупный разовый перевод {format_tenge(t.amount)} "
                        f"без признаков дальнейшего вывода."
                    )
                    pts = cfg.weights["anomaly_amount"] + 12

                findings.append(
                    RuleFinding(
                        rule_id="anomaly_amount",
                        tx_ids=[t.tx_id],
                        accounts=[sender, t.receiver],
                        reason_ru=reason,
                        points=pts,
                        per_tx_reason={t.tx_id: reason},
                        meta={
                            "label_ru": f"Крупная сумма, {format_tenge(t.amount)}",
                            "ratio": round(ratio, 1),
                            "median_base": round(median_amt, 0),
                            "amount_head": t.amount,
                            "amount_sum": t.amount,
                            "start_ts": t.ts_str,
                            "end_ts": t.ts_str,
                            "ordered_tx_ids": [t.tx_id],
                        },
                    )
                )
            past_amounts.append(t.amount)
    return findings


def _detect_context(
    records: list[_TxRec], out_idx: dict[str, list[_TxRec]], cfg: TraceConfig
) -> list[RuleFinding]:
    """Контекстные признаки (молодой счёт, новый получатель, смена города).

    Сами по себе ограничены потолком ``cfg.context_cap`` (39 баллов).
    """
    city_win_s = cfg.city_change_hours * 3600
    findings: list[RuleFinding] = []

    for sender, txs in out_idx.items():
        seen_receivers: set[str] = set()
        prev_tx: _TxRec | None = None
        for idx, t in enumerate(txs):
            if t.age <= cfg.young_account_days:
                reason = f"Молодой счёт отправителя ({t.age} дн.)."
                findings.append(
                    RuleFinding(
                        rule_id="young_account",
                        tx_ids=[t.tx_id],
                        accounts=[sender, t.receiver],
                        reason_ru=reason,
                        points=cfg.weights["young_account"],
                        per_tx_reason={t.tx_id: reason},
                    )
                )

            if idx >= 1 and t.receiver not in seen_receivers:
                reason = f"Новый получатель для счёта {sender}: {t.receiver}."
                findings.append(
                    RuleFinding(
                        rule_id="new_receiver",
                        tx_ids=[t.tx_id],
                        accounts=[sender, t.receiver],
                        reason_ru=reason,
                        points=cfg.weights["new_receiver"],
                        per_tx_reason={t.tx_id: reason},
                    )
                )

            if (
                prev_tx is not None
                and t.city != prev_tx.city
                and 0 < (t.ts - prev_tx.ts) <= city_win_s
            ):
                reason = (
                    f"Смена города за {_fmt_gap(t.ts - prev_tx.ts)}: "
                    f"{prev_tx.city} ({prev_tx.tx_id}) → {t.city}."
                )
                findings.append(
                    RuleFinding(
                        rule_id="city_change",
                        tx_ids=[t.tx_id],
                        accounts=[sender, t.receiver],
                        reason_ru=reason,
                        points=cfg.weights["city_change"],
                        per_tx_reason={t.tx_id: reason},
                    )
                )

            seen_receivers.add(t.receiver)
            prev_tx = t

    return findings


def run_all_rules(df: pd.DataFrame, cfg: TraceConfig = DEFAULT_CONFIG) -> list[RuleFinding]:
    """Запускает все правила риска и детектор массовых выплат."""
    records = _to_records(df)
    out_idx = _build_out_index(records)
    in_idx = _build_in_index(records)

    payroll = _detect_payroll(records, out_idx, cfg)
    payroll_tx_ids = {tid for f in payroll for tid in f.tx_ids}

    rings = _detect_rings(records, out_idx, cfg)
    ring_tx_ids = {tid for f in rings for tid in f.tx_ids}

    split_gathers = _detect_split_gather(records, out_idx, cfg)
    split_tx_ids = {tid for f in split_gathers for tid in f.tx_ids}

    # Исключаем операции из колец и схем расщепления, чтобы не дублировать как транзитные цепочки
    chain_excl = ring_tx_ids | split_tx_ids | payroll_tx_ids
    chains = _detect_transit_chains(records, out_idx, cfg, excluded_tx_ids=chain_excl)

    structuring = _detect_structuring(records, cfg)
    collectors = _detect_collectors(records, in_idx, out_idx, cfg, excluded_tx_ids=payroll_tx_ids)
    night_bursts = _detect_night_bursts(records, cfg)
    anomalies = _detect_anomaly_amounts(records, out_idx, cfg, payroll_tx_ids=payroll_tx_ids)
    context = _detect_context(records, out_idx, cfg)

    return (
        rings
        + split_gathers
        + chains
        + structuring
        + collectors
        + night_bursts
        + anomalies
        + context
        + payroll
    )
