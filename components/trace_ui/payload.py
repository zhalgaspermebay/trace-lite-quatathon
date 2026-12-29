"""Формирование JSON-данных для двустороннего компонента TRACE Lite.

Не изменяет правила или скоринг — использует готовый ScoreResult.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime

import pandas as pd

from trace.config import RULE_TITLES_RU
from trace.explain import risk_color, risk_level_ru
from trace.graph import detect_communities_louvain
from trace.loader import format_tenge
from trace.scoring import RiskCase, ScoreResult


def _fmt_duration(start_ts: str, end_ts: str) -> str:
    try:
        dt1 = datetime.strptime(start_ts, "%Y-%m-%d %H:%M:%S")
        dt2 = datetime.strptime(end_ts, "%Y-%m-%d %H:%M:%S")
        secs = max(0, int((dt2 - dt1).total_seconds()))
        if secs < 60:
            return f"{secs} сек"
        mins = round(secs / 60)
        if mins < 60:
            return f"{mins} мин"
        h = mins // 60
        m = mins % 60
        return f"{h} ч {m} мин" if m else f"{h} ч"
    except Exception:
        return "—"


def _build_case_graph_payload(
    score_res: ScoreResult,
    case: RiskCase,
    account_scores: dict[str, int],
    hops: int = 0,
    max_extra_neighbors: int = 6,
) -> dict[str, object]:
    """Строит граф дела (с опциональными соседями 1–2 шага и свёрнутым узлом «+N счетов»)."""
    tx_df = score_res.tx_df
    case_tx_set = set(case.tx_ids)
    case_acc_set = set(case.accounts)

    case_sub = tx_df[tx_df["transaction_id"].isin(case_tx_set)].copy()
    case_sub = case_sub.sort_values(["timestamp", "transaction_id"]).reset_index(drop=True)

    # Соседи (если hops >= 1)
    extra_nodes: list[str] = []
    collapsed_nodes: list[str] = []
    neighbor_edges_df = tx_df.iloc[0:0]

    if hops >= 1 and case_acc_set:
        frontier = set(case_acc_set)
        discovered: set[str] = set()
        for _ in range(min(hops, 2)):
            cand = tx_df[
                tx_df["sender_account"].isin(frontier)
                | tx_df["receiver_account"].isin(frontier)
            ]
            new_accs = (set(cand["sender_account"]) | set(cand["receiver_account"])) - case_acc_set - discovered
            discovered.update(new_accs)
            frontier = new_accs
            if len(discovered) > 60:
                break

        # Сортируем соседей по риску и объёму операций с делом
        neighbor_weight: dict[str, float] = defaultdict(float)
        cand_df = tx_df[
            (tx_df["sender_account"].isin(case_acc_set) & tx_df["receiver_account"].isin(discovered))
            | (tx_df["receiver_account"].isin(case_acc_set) & tx_df["sender_account"].isin(discovered))
            | (tx_df["sender_account"].isin(discovered) & tx_df["receiver_account"].isin(discovered))
        ]
        for row in cand_df.itertuples(index=False):
            if row.sender_account in discovered:
                neighbor_weight[str(row.sender_account)] += float(row.amount)
            if row.receiver_account in discovered:
                neighbor_weight[str(row.receiver_account)] += float(row.amount)

        ranked = sorted(
            discovered,
            key=lambda a: (-(account_scores.get(a, 0)), -neighbor_weight.get(a, 0.0), a),
        )
        extra_nodes = ranked[:max_extra_neighbors]
        collapsed_nodes = ranked[max_extra_neighbors:]
        visible_extra = set(extra_nodes)
        neighbor_edges_df = cand_df[
            (~cand_df["transaction_id"].isin(case_tx_set))
            & (
                cand_df["sender_account"].isin(case_acc_set | visible_extra)
                & cand_df["receiver_account"].isin(case_acc_set | visible_extra)
            )
        ].sort_values(["risk_score", "amount"], ascending=[False, False]).head(18)

    # Упорядочиваем узлы по ролям/слоям для красивой раскладки
    step_order_map: dict[str, int] = {}
    for idx, tid in enumerate(case.ordered_tx_ids, start=1):
        step_order_map[tid] = idx

    node_meta_role: dict[str, str] = {}
    node_layer: dict[str, int] = {}

    if case.case_type == "split_gather":
        mids = list(case.meta.get("mids", []))
        hub = str(case.meta.get("hub", ""))
        sink = str(case.meta.get("sink", ""))
        src = case.accounts[0] if case.accounts else ""
        if src:
            node_layer[src] = 0
            node_meta_role[src] = "Источник"
        if hub:
            node_layer[hub] = 1
            node_meta_role[hub] = "Расщепление"
        for m in mids:
            node_layer[m] = 2
            node_meta_role[m] = "Посредник"
        if sink:
            node_layer[sink] = 3
            node_meta_role[sink] = "Сбор"
    elif case.case_type == "collector":
        col_acc = str(case.meta.get("collector_account", ""))
        in_txs = set(case.meta.get("in_tx_ids", []))
        out_txs = set(case.meta.get("out_tx_ids", []))
        for row in case_sub.itertuples(index=False):
            if row.transaction_id in in_txs:
                node_layer[str(row.sender_account)] = 0
                node_meta_role[str(row.sender_account)] = "Отправитель"
            if row.transaction_id in out_txs:
                node_layer[str(row.receiver_account)] = 2
                node_meta_role[str(row.receiver_account)] = "Вывод"
        if col_acc:
            node_layer[col_acc] = 1
            node_meta_role[col_acc] = "Сборщик"
    elif case.case_type == "transit_chain":
        for i, acc in enumerate(case.accounts):
            node_layer[acc] = i
            node_meta_role[acc] = "Старт" if i == 0 else ("Финиш" if i == len(case.accounts) - 1 else f"Шаг {i}")
    elif case.case_type == "ring":
        for i, acc in enumerate(case.accounts):
            if acc not in node_layer:
                node_layer[acc] = i
                node_meta_role[acc] = "Старт / возврат" if i == 0 else f"Узел {i + 1}"
    else:
        # night_burst / structuring / anomaly_amount / payroll
        first_src = str(case_sub.iloc[0]["sender_account"]) if not case_sub.empty else (case.accounts[0] if case.accounts else "")
        for acc in case.accounts:
            if acc == first_src:
                node_layer[acc] = 0
                node_meta_role[acc] = "Отправитель"
            else:
                node_layer[acc] = 1
                node_meta_role[acc] = "Получатель"

    # Узлы дела + соседи + свёрнутый узел
    acc_tx_counts = defaultdict(int)
    acc_total_amt = defaultdict(float)
    for row in case_sub.itertuples(index=False):
        acc_tx_counts[str(row.sender_account)] += 1
        acc_tx_counts[str(row.receiver_account)] += 1
        acc_total_amt[str(row.sender_account)] += float(row.amount)
        acc_total_amt[str(row.receiver_account)] += float(row.amount)

    nodes_payload: list[dict[str, object]] = []
    seen_nodes: set[str] = set()
    for acc in case.accounts:
        if acc in seen_nodes:
            continue
        seen_nodes.add(acc)
        sc = int(account_scores.get(acc, 0))
        nodes_payload.append(
            {
                "id": acc,
                "label": acc,
                "score": sc,
                "level": risk_level_ru(sc),
                "color": risk_color(sc),
                "role": node_meta_role.get(acc, "Счёт дела"),
                "layer": int(node_layer.get(acc, 1)),
                "isCore": True,
                "isCollapsed": False,
                "txCount": acc_tx_counts.get(acc, 0),
                "amountStr": format_tenge(acc_total_amt.get(acc, 0.0)),
            }
        )

    for acc in extra_nodes:
        if acc in seen_nodes:
            continue
        seen_nodes.add(acc)
        sc = int(account_scores.get(acc, 0))
        nodes_payload.append(
            {
                "id": acc,
                "label": acc,
                "score": sc,
                "level": risk_level_ru(sc),
                "color": risk_color(sc),
                "role": "Сосед",
                "layer": 4,
                "isCore": False,
                "isCollapsed": False,
                "txCount": int((tx_df["sender_account"] == acc).sum() + (tx_df["receiver_account"] == acc).sum()),
                "amountStr": "соседняя связь",
            }
        )

    collapsed_anchor = None
    collapsed_id = None
    if collapsed_nodes:
        collapsed_id = "__COLLAPSED__"
        # Привязываем свёрнутый узел к самому крупному ядру дела
        collapsed_anchor = str(case.accounts[0]) if case.accounts else ""
        nodes_payload.append(
            {
                "id": collapsed_id,
                "label": f"+{len(collapsed_nodes)} счетов",
                "score": max((account_scores.get(a, 0) for a in collapsed_nodes), default=0),
                "level": "Свёрнуто",
                "color": "#93A0C0",
                "role": f"Скрыто {len(collapsed_nodes)} соседних счетов",
                "layer": 4,
                "isCore": False,
                "isCollapsed": True,
                "collapsedList": collapsed_nodes[:20],
                "collapsedCount": len(collapsed_nodes),
                "txCount": len(collapsed_nodes),
                "amountStr": "нажмите, чтобы увидеть список",
            }
        )

    # Рёбра дела (в хронологическом порядке для воспроизведения!)
    edges_payload: list[dict[str, object]] = []
    max_amt = float(case_sub["amount"].max()) if not case_sub.empty else 1.0
    for idx, row in enumerate(case_sub.itertuples(index=False), start=1):
        tid = str(row.transaction_id)
        sc = int(row.risk_score)
        edges_payload.append(
            {
                "id": tid,
                "txId": tid,
                "source": str(row.sender_account),
                "target": str(row.receiver_account),
                "amount": float(row.amount),
                "amountStr": format_tenge(float(row.amount)),
                "ts": row.timestamp.strftime("%d.%m %H:%M:%S"),
                "tsShort": row.timestamp.strftime("%H:%M"),
                "channel": str(row.channel),
                "city": str(row.city),
                "score": sc,
                "level": risk_level_ru(sc),
                "color": risk_color(sc) if sc >= 40 else "#3D7BFF",
                "step": idx,
                "isCore": True,
                "maxAmt": max_amt,
                "reason": str(row.reasons_summary),
            }
        )

    for row in neighbor_edges_df.itertuples(index=False):
        tid = str(row.transaction_id)
        sc = int(row.risk_score)
        edges_payload.append(
            {
                "id": f"nb_{tid}",
                "txId": tid,
                "source": str(row.sender_account),
                "target": str(row.receiver_account),
                "amount": float(row.amount),
                "amountStr": format_tenge(float(row.amount)),
                "ts": row.timestamp.strftime("%d.%m %H:%M"),
                "tsShort": row.timestamp.strftime("%H:%M"),
                "channel": str(row.channel),
                "city": str(row.city),
                "score": sc,
                "level": risk_level_ru(sc),
                "color": "#3B4B75",
                "step": 0,
                "isCore": False,
                "maxAmt": max_amt,
                "reason": str(row.reasons_summary),
            }
        )

    if collapsed_id and collapsed_anchor:
        edges_payload.append(
            {
                "id": "nb_collapsed",
                "txId": "",
                "source": collapsed_anchor,
                "target": collapsed_id,
                "amount": 0.0,
                "amountStr": f"+{len(collapsed_nodes)} счетов",
                "ts": "",
                "tsShort": "",
                "channel": "",
                "city": "",
                "score": 0,
                "level": "",
                "color": "#3B4B75",
                "step": 0,
                "isCore": False,
                "isCollapsedEdge": True,
                "maxAmt": max_amt,
                "reason": "",
            }
        )

    return {
        "layoutType": case.case_type,
        "nodes": nodes_payload,
        "edges": edges_payload,
        "totalSteps": int(len(case_sub)),
        "collapsedCount": int(len(collapsed_nodes)),
    }


def _build_overview_payload(score_res: ScoreResult, day_filter: str = "") -> dict[str, object]:
    """Данные для экрана «Обзор» (ECharts: дни, кольцо схем, топ-5 дел, тепловая карта)."""
    tx = score_res.tx_df.copy()
    tx["date_iso"] = tx["timestamp"].dt.strftime("%Y-%m-%d")
    tx["date_lbl"] = tx["timestamp"].dt.strftime("%d.%m")
    tx["hour"] = tx["timestamp"].dt.hour
    tx["weekday"] = tx["timestamp"].dt.dayofweek  # 0=Пн .. 6=Вс

    # Ежедневная динамика (обычные vs подозрительные 70+)
    all_dates = sorted(tx["date_iso"].unique().tolist())
    daily_norm: list[float] = []
    daily_high: list[float] = []
    daily_cnt: list[int] = []
    daily_high_cnt: list[int] = []
    date_labels: list[str] = []
    for d in all_dates:
        sub = tx[tx["date_iso"] == d]
        date_labels.append(d[8:10] + "." + d[5:7])
        h_mask = sub["risk_score"] >= 70
        daily_norm.append(round(float(sub.loc[~h_mask, "amount"].sum()), 0))
        daily_high.append(round(float(sub.loc[h_mask, "amount"].sum()), 0))
        daily_cnt.append(int(len(sub)))
        daily_high_cnt.append(int(h_mask.sum()))

    # Кольцевая диаграмма типов схем (высокий и средний риск без массовых выплат)
    type_counts: dict[str, int] = defaultdict(int)
    for c in score_res.cases:
        if c.is_payroll:
            continue
        if day_filter and c.start_ts[:10] != day_filter:
            continue
        type_counts[c.case_type] += 1

    palette = {
        "split_gather": "#FF5A67",
        "ring": "#FF8B5A",
        "transit_chain": "#3D7BFF",
        "structuring": "#FFB547",
        "collector": "#8E6CFF",
        "night_burst": "#E85D9E",
        "anomaly_amount": "#3FD69B",
    }
    donut = [
        {
            "name": RULE_TITLES_RU.get(k, k),
            "value": int(v),
            "key": k,
            "color": palette.get(k, "#3D7BFF"),
        }
        for k, v in sorted(type_counts.items(), key=lambda kv: -kv[1])
    ]

    # Топ-5 дел «Проверить первым»
    candidates = [c for c in score_res.cases if not c.is_payroll]
    if day_filter:
        candidates = [c for c in candidates if c.start_ts[:10] == day_filter or c.end_ts[:10] == day_filter]
    top5 = [
        {
            "caseId": c.case_id,
            "title": c.title_ru,
            "typeRu": RULE_TITLES_RU.get(c.case_type, c.case_type),
            "score": int(c.risk_score),
            "level": c.risk_level,
            "color": risk_color(c.risk_score),
            "amountStr": format_tenge(c.head_amount),
            "dateShort": c.start_ts[8:10] + "." + c.start_ts[5:7],
            "txCount": len(c.tx_ids),
        }
        for c in candidates[:5]
    ]

    # Тепловая карта активности (День недели × Час 0..23)
    wd_names = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    hm_counts: dict[tuple[int, int], int] = defaultdict(int)
    hm_high: dict[tuple[int, int], int] = defaultdict(int)
    for row in tx.itertuples(index=False):
        key = (int(row.hour), int(row.weekday))
        hm_counts[key] += 1
        if int(row.risk_score) >= 70:
            hm_high[key] += 1
    heatmap = [
        [h, wd, int(hm_counts.get((h, wd), 0)), int(hm_high.get((h, wd), 0))]
        for wd in range(7)
        for h in range(24)
    ]
    max_hm = max((item[2] for item in heatmap), default=1)

    return {
        "dayFilter": day_filter,
        "datesIso": all_dates,
        "dateLabels": date_labels,
        "dailyNorm": daily_norm,
        "dailyHigh": daily_high,
        "dailyCnt": daily_cnt,
        "dailyHighCnt": daily_high_cnt,
        "donut": donut,
        "top5": top5,
        "weekdays": wd_names,
        "heatmap": heatmap,
        "heatmapMax": int(max_hm),
        "totalAccounts": int(len(score_res.account_df)),
        "totalVolume": format_tenge(float(tx["amount"].sum())),
    }


def _build_operations_payload(score_res: ScoreResult, limit: int = 1000) -> list[dict[str, object]]:
    """Плотная таблица операций с полоской риска и причинами."""
    tx = score_res.tx_df.sort_values(["risk_score", "timestamp"], ascending=[False, False]).head(limit)
    rows: list[dict[str, object]] = []
    for r in tx.itertuples(index=False):
        sc = int(r.risk_score)
        rows.append(
            {
                "txId": str(r.transaction_id),
                "ts": r.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "tsShort": r.timestamp.strftime("%d.%m %H:%M"),
                "sender": str(r.sender_account),
                "receiver": str(r.receiver_account),
                "amount": float(r.amount),
                "amountStr": format_tenge(float(r.amount)),
                "channel": str(r.channel),
                "city": str(r.city),
                "age": int(r.sender_account_age_days),
                "score": sc,
                "level": str(r.risk_level),
                "color": risk_color(sc),
                "caseId": str(getattr(r, "case_id", "")),
                "isPayroll": bool(getattr(r, "is_payroll", False)),
                "topRule": RULE_TITLES_RU.get(str(getattr(r, "top_rule", "none")), "Без замечаний"),
                "reason": str(r.reasons_summary),
            }
        )
    return rows


def _build_data_info_payload(score_res: ScoreResult, louvain_map: dict[str, int] | None = None) -> dict[str, object]:
    """Сводка по загруженному CSV, каналам, городам и сообществам Louvain."""
    tx = score_res.tx_df
    ch_vc = tx["channel"].value_counts()
    city_vc = tx["city"].value_counts()

    communities: list[dict[str, object]] = []
    if louvain_map:
        acc_scores = dict(zip(score_res.account_df["account"], score_res.account_df["risk_score"]))
        groups: dict[int, list[str]] = defaultdict(list)
        for acc, cid in louvain_map.items():
            groups[cid].append(acc)
        for cid, members in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            m_set = set(members)
            sub_tx = tx[tx["sender_account"].isin(m_set) & tx["receiver_account"].isin(m_set)]
            communities.append(
                {
                    "id": int(cid),
                    "accountsCount": len(members),
                    "highAccounts": sum(1 for a in members if acc_scores.get(a, 0) >= 70),
                    "maxScore": max((acc_scores.get(a, 0) for a in members), default=0),
                    "volumeStr": format_tenge(float(sub_tx["amount"].sum())),
                    "sample": ", ".join(sorted(members, key=lambda a: -acc_scores.get(a, 0))[:4]),
                }
            )

    return {
        "txCount": int(len(tx)),
        "accountCount": int(len(score_res.account_df)),
        "totalVolume": format_tenge(float(tx["amount"].sum())),
        "avgAmount": format_tenge(float(tx["amount"].mean())),
        "channels": [{"name": str(k), "value": int(v)} for k, v in ch_vc.items()],
        "cities": [{"name": str(k), "value": int(v)} for k, v in city_vc.items()],
        "communities": communities[:12],
        "communityTotal": len(communities),
    }


def _build_reports_payload(score_res: ScoreResult) -> dict[str, object]:
    """Статистика для экрана «Отчёты»."""
    bd = score_res.stats["high_rule_breakdown"]
    return {
        "highTx": int(score_res.stats["high_tx_count"]),
        "medTx": int(score_res.stats["medium_tx_count"]),
        "lowTx": int(score_res.stats["low_tx_count"]),
        "highAmount": format_tenge(float(score_res.stats["high_amount_sum"])),
        "breakdown": [
            {"name": RULE_TITLES_RU.get(k, k), "value": int(v)}
            for k, v in sorted(bd.items(), key=lambda kv: -kv[1])
        ],
    }


def build_investigation_payload(
    score_res: ScoreResult,
    selected_case_id: str | None,
    hops: int,
    analyst_notes: dict[str, dict[str, str]],
    ask_reply: dict[str, str] | None,
    risk_filter: str = "all",
    search_query: str = "",
    active_screen: str = "investigate",
    source_name: str = "data/transactions.csv (демо)",
    selected_node_id: str | None = None,
    day_filter: str = "",
    louvain_map: dict[str, int] | None = None,
    pending_download: dict[str, str] | None = None,
) -> dict[str, object]:
    """Собирает единый JSON-пейлоад для компонента TRACE Lite."""
    account_scores = dict(zip(score_res.account_df["account"], score_res.account_df["risk_score"]))
    d_min = score_res.tx_df["timestamp"].min().strftime("%d.%m.%Y")
    d_max = score_res.tx_df["timestamp"].max().strftime("%d.%m.%Y")

    # Список дел для левой очереди
    cases_list: list[dict[str, object]] = []
    for c in score_res.cases:
        note = analyst_notes.get(c.case_id, {})
        cases_list.append(
            {
                "caseId": c.case_id,
                "caseType": c.case_type,
                "typeRu": RULE_TITLES_RU.get(c.case_type, c.case_type),
                "title": c.title_ru,
                "score": int(c.risk_score),
                "level": c.risk_level,
                "color": risk_color(c.risk_score),
                "amount": float(c.head_amount),
                "amountStr": format_tenge(c.head_amount),
                "txCount": len(c.tx_ids),
                "accCount": len(c.accounts),
                "accounts": c.accounts,
                "txIds": c.tx_ids,
                "dateShort": c.start_ts[8:10] + "." + c.start_ts[5:7],
                "isPayroll": bool(c.is_payroll),
                "status": note.get("status", ""),
            }
        )

    # Выбранное дело
    selected_case = None
    if selected_case_id:
        selected_case = next((c for c in score_res.cases if c.case_id == selected_case_id), None)
    if selected_case is None and score_res.cases:
        selected_case = score_res.cases[0]

    detail: dict[str, object] | None = None
    graph: dict[str, object] | None = None
    if selected_case is not None:
        note = analyst_notes.get(selected_case.case_id, {})
        sub_df = score_res.tx_df[score_res.tx_df["transaction_id"].isin(selected_case.tx_ids)].sort_values(
            ["timestamp", "transaction_id"]
        )
        timeline = [
            {
                "step": idx,
                "txId": str(r.transaction_id),
                "ts": r.timestamp.strftime("%d.%m %H:%M:%S"),
                "from": str(r.sender_account),
                "to": str(r.receiver_account),
                "amountStr": format_tenge(float(r.amount)),
                "channel": str(r.channel),
                "city": str(r.city),
                "score": int(r.risk_score),
                "color": risk_color(int(r.risk_score)),
            }
            for idx, r in enumerate(sub_df.itertuples(index=False), start=1)
        ]
        detail = {
            "caseId": selected_case.case_id,
            "caseType": selected_case.case_type,
            "typeRu": RULE_TITLES_RU.get(selected_case.case_type, selected_case.case_type),
            "title": selected_case.title_ru,
            "score": int(selected_case.risk_score),
            "level": selected_case.risk_level,
            "color": risk_color(selected_case.risk_score),
            "period": f"{selected_case.start_ts} — {selected_case.end_ts}",
            "duration": _fmt_duration(selected_case.start_ts, selected_case.end_ts),
            "txCount": len(selected_case.tx_ids),
            "accCount": len(selected_case.accounts),
            "headAmountStr": format_tenge(selected_case.head_amount),
            "summaryReason": selected_case.summary_reason,
            "reasons": [
                {
                    "title": str(r["title_ru"]),
                    "text": str(r["text"]),
                    "contribution": int(r.get("contribution", 0)),
                }
                for r in selected_case.reasons
            ],
            "timeline": timeline,
            "benignNotes": selected_case.benign_notes,
            "checklist": selected_case.checklist,
            "isPayroll": bool(selected_case.is_payroll),
            "status": note.get("status", ""),
            "comment": note.get("comment", ""),
            "accounts": selected_case.accounts,
        }
        graph = _build_case_graph_payload(
            score_res=score_res,
            case=selected_case,
            account_scores=account_scores,
            hops=hops,
        )

    # Информация о выбранном узле (если кликнули по счёту)
    selected_node_info = None
    if selected_node_id and selected_node_id in account_scores:
        row = score_res.account_df[score_res.account_df["account"] == selected_node_id].iloc[0]
        selected_node_info = {
            "account": str(selected_node_id),
            "score": int(row["risk_score"]),
            "level": str(row["risk_level"]),
            "color": risk_color(int(row["risk_score"])),
            "txCount": int(row["tx_count"]),
            "inStr": format_tenge(float(row["in_amount"])),
            "outStr": format_tenge(float(row["out_amount"])),
            "topReason": str(row["top_reasons"][0]) if row["top_reasons"] else "Подозрительных признаков нет.",
        }

    return {
        "screen": active_screen,
        "sourceName": source_name,
        "period": f"{d_min} – {d_max}",
        "stats": {
            "txTotal": int(score_res.stats["tx_total"]),
            "highTx": int(score_res.stats["high_tx_count"]),
            "highCases": int(score_res.stats["high_cases_count"]),
            "attentionSum": format_tenge(float(score_res.stats["attention_amount_sum"])),
            "totalCases": int(score_res.stats["total_cases_count"]),
            "payrollCases": int(score_res.stats["payroll_cases_count"]),
        },
        "riskFilter": risk_filter,
        "searchQuery": search_query,
        "hops": int(hops),
        "cases": cases_list,
        "selectedCase": detail,
        "graph": graph,
        "selectedNode": selected_node_info,
        "askReply": ask_reply,
        "dayFilter": day_filter,
        "pendingDownload": pending_download,
        "overview": _build_overview_payload(score_res, day_filter=day_filter) if active_screen == "overview" else None,
        "operations": _build_operations_payload(score_res) if active_screen == "operations" else None,
        "dataInfo": _build_data_info_payload(score_res, louvain_map=louvain_map) if active_screen == "data" else None,
        "reports": _build_reports_payload(score_res) if active_screen == "reports" else None,
    }
