"""Построение графов связей (NetworkX + pyvis with cdn_resources='in_line')."""

from __future__ import annotations

import json
import math
import re
from collections import defaultdict

import networkx as nx
import pandas as pd
from pyvis.network import Network

from trace.explain import risk_color, risk_level_ru
from trace.loader import format_tenge


def build_transaction_graph(tx_df: pd.DataFrame) -> nx.MultiDiGraph:
    """Строит направленный мультиграф переводов для анализа соседей."""
    G = nx.MultiDiGraph()
    for row in tx_df.itertuples(index=False):
        G.add_edge(
            str(row.sender_account),
            str(row.receiver_account),
            transaction_id=str(row.transaction_id),
            timestamp=row.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            amount=float(row.amount),
            channel=str(row.channel),
            city=str(row.city),
            risk_score=int(getattr(row, "risk_score", 0)),
        )
    return G


def build_undirected_weighted_graph(tx_df: pd.DataFrame) -> nx.Graph:
    """Ненаправленный взвешенный граф (агрегированный по паре счетов)."""
    G = nx.Graph()
    pair_weights: dict[tuple[str, str], float] = defaultdict(float)
    pair_counts: dict[tuple[str, str], int] = defaultdict(int)
    for row in tx_df.itertuples(index=False):
        a, b = str(row.sender_account), str(row.receiver_account)
        if a == b:
            continue
        key = (a, b) if a < b else (b, a)
        pair_weights[key] += float(row.amount)
        pair_counts[key] += 1
    for (a, b), w in pair_weights.items():
        G.add_edge(a, b, weight=w, count=pair_counts[(a, b)])
    return G


def detect_communities_louvain(tx_df: pd.DataFrame, seed: int = 42) -> dict[str, int]:
    """Поиск сообществ тесно связанных счетов методом Louvain (Бонус)."""
    G = build_undirected_weighted_graph(tx_df)
    if G.number_of_nodes() == 0:
        return {}
    comms = nx.community.louvain_communities(G, weight="weight", seed=seed)
    # Сортируем по убыванию размера сообщества
    comms_sorted = sorted(comms, key=len, reverse=True)
    mapping: dict[str, int] = {}
    for cid, nodes in enumerate(comms_sorted, start=1):
        for n in nodes:
            mapping[str(n)] = cid
    return mapping


def _extract_vis_inlined_assets() -> tuple[str, str]:
    """Извлекает inline JS/CSS библиотеки vis-network из pyvis (без CDN)."""
    net = Network(height="300px", width="100%", directed=True, cdn_resources="in_line")
    net.add_node("A", label="A")
    html = net.generate_html()

    # pyvis с cdn_resources='in_line' встраивает <script> и <style> теги прямо в HTML
    vis_scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, flags=re.S)
    vis_styles = re.findall(r"<style[^>]*>(.*?)</style>", html, flags=re.S)
    js_lib = ""
    for sc in vis_scripts:
        if "vis" in sc and len(sc) > 50_000:
            js_lib = sc
            break
    css_lib = "\n".join(s for s in vis_styles if "vis-" in s or len(s) > 1000)
    return js_lib, css_lib


def _node_style(score: int, is_focus: bool = False) -> dict[str, object]:
    color = risk_color(score)
    bg = "#FDECEE" if score >= 70 else ("#FDF4E7" if score >= 40 else "#EAF5EF")
    return {
        "color": {
            "background": bg,
            "border": color,
            "highlight": {"background": bg, "border": "#3448C5"},
            "hover": {"background": bg, "border": "#3448C5"},
        },
        "borderWidth": 3 if is_focus else 2,
        "font": {"color": "#172033", "face": "Golos Text, Arial, sans-serif", "size": 13},
    }


def _edge_width(amount: float, max_amount: float) -> float:
    if max_amount <= 0:
        return 1.5
    ratio = math.log1p(max(amount, 0.0)) / math.log1p(max_amount)
    return round(1.5 + 5.5 * ratio, 2)


def get_ego_subgraph_tx(
    tx_df: pd.DataFrame,
    center_account: str,
    hops: int = 1,
    max_edges: int = 90,
) -> tuple[set[str], pd.DataFrame]:
    """Возвращает узлы и операции в окрестности 1–2 шага от выбранного счёта."""
    G = build_transaction_graph(tx_df)
    if center_account not in G:
        return {center_account}, tx_df.iloc[0:0].copy()

    visited = {center_account}
    frontier = {center_account}
    for _ in range(max(1, min(hops, 2))):
        nxt: set[str] = set()
        for node in frontier:
            nxt.update(G.successors(node))
            nxt.update(G.predecessors(node))
        nxt -= visited
        visited.update(nxt)
        frontier = nxt
        if len(visited) > 45:
            break

    sub = tx_df[
        tx_df["sender_account"].isin(visited) & tx_df["receiver_account"].isin(visited)
    ].copy()
    if len(sub) > max_edges:
        # Оставляем самые рискованные и крупные операции, чтобы граф оставался читаемым
        sub = sub.sort_values(["risk_score", "amount"], ascending=[False, False]).head(max_edges)
        sub = sub.sort_values(["timestamp", "transaction_id"]).reset_index(drop=True)
        used = set(sub["sender_account"]) | set(sub["receiver_account"]) | {center_account}
        visited = used
    return visited, sub


def render_subgraph_pyvis_html(
    sub_df: pd.DataFrame,
    account_scores: dict[str, int],
    highlight_tx_order: list[str] | None = None,
    focus_accounts: set[str] | None = None,
    height_px: int = 440,
    community_map: dict[str, int] | None = None,
) -> str:
    """Рендерит интерактивный граф с pyvis (cdn_resources='in_line').

    Показывает стрелки с суммой и временем, толщину по сумме, цвет по риску
    и нумерацию шагов схемы (1, 2, 3...).
    """
    net = Network(
        height=f"{height_px}px",
        width="100%",
        directed=True,
        bgcolor="#FFFFFF",
        font_color="#172033",
        cdn_resources="in_line",
    )

    highlight_tx_order = highlight_tx_order or []
    step_map = {tid: idx + 1 for idx, tid in enumerate(highlight_tx_order)}
    focus_accounts = focus_accounts or set()

    nodes: set[str] = set(focus_accounts)
    if not sub_df.empty:
        nodes.update(sub_df["sender_account"].astype(str).tolist())
        nodes.update(sub_df["receiver_account"].astype(str).tolist())

    if not nodes:
        return "<div style='padding:24px;color:#5D6A82;font-family:sans-serif;'>Нет связей для отображения.</div>"

    max_amt = float(sub_df["amount"].max()) if not sub_df.empty else 1.0

    # Координаты не фиксируем вручную, включаем аккуратную физику с автостопом
    palette = ["#3448C5", "#2F7D5B", "#B86E00", "#7C3AED", "#0E7490", "#BE123C", "#4D7C0F"]
    for node in sorted(nodes):
        sc = int(account_scores.get(node, 0))
        lvl = risk_level_ru(sc)
        is_focus = node in focus_accounts
        if community_map is not None and node in community_map:
            cid = community_map[node]
            border = palette[(cid - 1) % len(palette)]
            bg = "#EEF1FB"
            title = f"{node}\nРиск: {sc}/100 ({lvl})\nГруппа (Louvain): #{cid}"
            label = f"{node}\nГр.{cid}"
        else:
            style = _node_style(sc, is_focus=is_focus)
            border = style["color"]["border"]
            bg = style["color"]["background"]
            title = f"{node}\nРиск: {sc}/100 ({lvl})"
            label = f"{node}\n({sc})"

        net.add_node(
            node,
            label=label,
            title=title,
            shape="box",
            margin=10,
            borderWidth=3 if is_focus else 2,
            color={
                "background": bg,
                "border": border,
                "highlight": {"background": bg, "border": "#3448C5"},
                "hover": {"background": bg, "border": "#3448C5"},
            },
            font={"color": "#172033", "face": "Golos Text, Arial, sans-serif", "size": 12},
            shadow=False,
        )

    for row in sub_df.itertuples(index=False):
        tid = str(row.transaction_id)
        src = str(row.sender_account)
        dst = str(row.receiver_account)
        amt = float(row.amount)
        ts_full = row.timestamp.strftime("%d.%m %H:%M")
        sc = int(getattr(row, "risk_score", 0))
        step_num = step_map.get(tid)

        width = _edge_width(amt, max_amt)
        if step_num is not None:
            color = "#C62F3B" if sc >= 70 else "#3448C5"
            label = f"{step_num}. {format_tenge(amt)}\n{ts_full}"
            dashes = False
            width = max(width, 3.2)
            font_cfg = {"color": "#172033", "size": 11, "background": "#FFFFFF", "strokeWidth": 0, "align": "horizontal"}
        else:
            color = risk_color(sc) if sc >= 40 else "#94A3B8"
            label = f"{format_tenge(amt)}"
            dashes = sc < 40
            font_cfg = {"color": "#64748B", "size": 9, "background": "#FFFFFF", "strokeWidth": 0, "align": "horizontal"}

        title = (
            f"Операция: {tid}\n"
            f"Маршрут: {src} → {dst}\n"
            f"Сумма: {format_tenge(amt)}\n"
            f"Время: {row.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"Канал / город: {row.channel}, {row.city}\n"
            f"Риск: {sc}/100 ({risk_level_ru(sc)})"
        )
        net.add_edge(
            src,
            dst,
            title=title,
            label=label,
            width=width,
            color={"color": color, "highlight": "#3448C5"},
            arrows={"to": {"enabled": True, "scaleFactor": 0.75}},
            smooth={"enabled": True, "type": "curvedCW", "roundness": 0.14},
            dashes=dashes,
            font=font_cfg,
        )

    options = {
        "interaction": {
            "hover": True,
            "tooltipDelay": 120,
            "navigationButtons": False,
            "zoomView": True,
        },
        "physics": {
            "enabled": True,
            "barnesHut": {
                "gravitationalConstant": -3200,
                "centralGravity": 0.35,
                "springLength": 165,
                "springConstant": 0.04,
                "damping": 0.25,
                "avoidOverlap": 0.6,
            },
            "stabilization": {"enabled": True, "iterations": 180},
        },
        "layout": {"improvedLayout": True, "randomSeed": 42},
    }
    net.set_options(json.dumps(options))
    html = net.generate_html()
    # Удаляем необязательные CDN-ссылки Bootstrap из шаблона pyvis 0.3.2 (сам vis-network уже встроен inline)
    html = re.sub(r"<link[^>]*cdn\.jsdelivr\.net[^>]*>", "", html, flags=re.I)
    html = re.sub(r"<script[^>]*cdn\.jsdelivr\.net[^>]*>.*?</script>", "", html, flags=re.I | re.S)
    # Аккуратная рамка без лишних отступов
    html = html.replace(
        "<head>",
        "<head><style>body{margin:0;background:#FFFFFF;font-family:'Golos Text',Arial,sans-serif;}#mynetwork{border:1px solid #E4E9F1 !important;border-radius:10px;}</style>",
        1,
    )
    return html


def render_playback_html(
    ordered_df: pd.DataFrame,
    account_scores: dict[str, int],
    height_px: int = 440,
) -> str:
    """Интерактивное проигрывание движения денег (ползунок времени + Play/Pause).

    Использует локальный vis-network JS, извлечённый из ``pyvis(cdn_resources='in_line')``
    — никаких внешних CDN или запросов в интернет.
    """
    if ordered_df.empty:
        return "<div style='padding:24px;color:#5D6A82;font-family:sans-serif;'>Нет операций для проигрывания.</div>"

    js_lib, css_lib = _extract_vis_inlined_assets()
    if not js_lib:
        # Запасной вариант: обычный статический pyvis-граф
        return render_subgraph_pyvis_html(
            ordered_df,
            account_scores=account_scores,
            highlight_tx_order=ordered_df["transaction_id"].astype(str).tolist(),
            height_px=height_px,
        )

    ordered_df = ordered_df.sort_values(["timestamp", "transaction_id"]).reset_index(drop=True)
    max_amt = float(ordered_df["amount"].max()) if not ordered_df.empty else 1.0

    # Детерминированные аккуратные позиции (по кругу / слева направо)
    nodes_ordered: list[str] = []
    for row in ordered_df.itertuples(index=False):
        s, d = str(row.sender_account), str(row.receiver_account)
        if s not in nodes_ordered:
            nodes_ordered.append(s)
        if d not in nodes_ordered:
            nodes_ordered.append(d)

    n = max(len(nodes_ordered), 1)
    nodes_payload = []
    for idx, node in enumerate(nodes_ordered):
        sc = int(account_scores.get(node, 0))
        color = risk_color(sc)
        bg = "#FDECEE" if sc >= 70 else ("#FDF4E7" if sc >= 40 else "#EAF5EF")
        angle = 2 * math.pi * idx / n - math.pi / 2
        radius_x = 290 if n > 4 else 230
        radius_y = 140 if n > 4 else 110
        nodes_payload.append(
            {
                "id": node,
                "label": f"{node}\n({sc})",
                "title": f"{node} · Риск {sc}/100 ({risk_level_ru(sc)})",
                "x": round(radius_x * math.cos(angle)),
                "y": round(radius_y * math.sin(angle)),
                "shape": "box",
                "margin": 10,
                "borderWidth": 2.5,
                "color": {"background": bg, "border": color},
                "font": {"color": "#172033", "size": 12, "face": "Golos Text, Arial, sans-serif"},
            }
        )

    edges_payload = []
    steps_payload = []
    for idx, row in enumerate(ordered_df.itertuples(index=False), start=1):
        tid = str(row.transaction_id)
        src = str(row.sender_account)
        dst = str(row.receiver_account)
        amt = float(row.amount)
        ts_str = row.timestamp.strftime("%d.%m.%Y %H:%M:%S")
        ts_short = row.timestamp.strftime("%H:%M:%S")
        sc = int(getattr(row, "risk_score", 0))
        edges_payload.append(
            {
                "id": f"e{idx}",
                "step": idx,
                "from": src,
                "to": dst,
                "label": f"{idx}. {format_tenge(amt)}\n{ts_short}",
                "title": f"{tid}: {src} → {dst}, {format_tenge(amt)} ({ts_str})",
                "width": max(_edge_width(amt, max_amt), 2.8),
                "color": {"color": risk_color(sc) if sc >= 40 else "#3448C5"},
                "arrows": {"to": {"enabled": True, "scaleFactor": 0.8}},
                "smooth": {"enabled": True, "type": "curvedCW", "roundness": 0.14 + (idx % 3) * 0.05},
                "font": {"color": "#172033", "size": 11, "background": "#FFFFFF", "strokeWidth": 0, "align": "horizontal"},
            }
        )
        steps_payload.append(
            {
                "step": idx,
                "tx_id": tid,
                "ts": ts_str,
                "from": src,
                "to": dst,
                "amount": format_tenge(amt),
                "channel": str(row.channel),
                "city": str(row.city),
                "score": sc,
                "level": risk_level_ru(sc),
            }
        )

    total_steps = len(steps_payload)
    nodes_json = json.dumps(nodes_payload, ensure_ascii=False)
    edges_json = json.dumps(edges_payload, ensure_ascii=False)
    steps_json = json.dumps(steps_payload, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<style>{css_lib}</style>
<style>
  body {{
    margin: 0;
    padding: 0;
    font-family: -apple-system, BlinkMacSystemFont, 'Golos Text', 'Segoe UI', Arial, sans-serif;
    background: #FFFFFF;
    color: #172033;
  }}
  .wrap {{
    border: 1px solid #E4E9F1;
    border-radius: 10px;
    overflow: hidden;
    background: #FFFFFF;
  }}
  #pb-network {{
    width: 100%;
    height: {height_px}px;
    background: #FFFFFF;
  }}
  .controls {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 14px;
    background: #F5F7FA;
    border-top: 1px solid #E4E9F1;
    flex-wrap: wrap;
  }}
  button.btn {{
    background: #3448C5;
    color: #FFFFFF;
    border: none;
    border-radius: 7px;
    padding: 6px 12px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
  }}
  button.btn.secondary {{
    background: #FFFFFF;
    color: #172033;
    border: 1px solid #D5DCE6;
  }}
  button.btn:hover {{ opacity: 0.92; }}
  input[type=range] {{
    flex: 1;
    min-width: 160px;
    accent-color: #3448C5;
  }}
  .step-badge {{
    font-size: 12px;
    font-weight: 600;
    color: #3448C5;
    background: #EEF1FB;
    padding: 4px 9px;
    border-radius: 999px;
  }}
  .caption {{
    padding: 10px 14px;
    font-size: 13px;
    border-top: 1px solid #E4E9F1;
    background: #FFFFFF;
    color: #172033;
    min-height: 22px;
  }}
  .muted {{ color: #5D6A82; }}
</style>
</head>
<body>
<div class="wrap">
  <div id="pb-network"></div>
  <div class="controls">
    <button class="btn" id="btn-play">▶ Проиграть</button>
    <button class="btn secondary" id="btn-prev">◀</button>
    <button class="btn secondary" id="btn-next">▶</button>
    <button class="btn secondary" id="btn-all">Все шаги</button>
    <input type="range" id="step-slider" min="0" max="{total_steps}" value="{total_steps}" step="1">
    <span class="step-badge" id="step-label">Шаг {total_steps} / {total_steps}</span>
  </div>
  <div class="caption" id="step-caption"></div>
</div>
<script>{js_lib}</script>
<script>
  const allNodes = {nodes_json};
  const allEdges = {edges_json};
  const steps = {steps_json};
  const totalSteps = {total_steps};

  const nodesDS = new vis.DataSet(allNodes);
  const edgesDS = new vis.DataSet(allEdges);

  const container = document.getElementById('pb-network');
  const network = new vis.Network(container, {{ nodes: nodesDS, edges: edgesDS }}, {{
    interaction: {{ hover: true, tooltipDelay: 100 }},
    physics: {{ enabled: false }},
    layout: {{ improvedLayout: false }}
  }});
  setTimeout(() => network.fit({{ animation: false, padding: 36 }}), 60);

  const slider = document.getElementById('step-slider');
  const stepLabel = document.getElementById('step-label');
  const caption = document.getElementById('step-caption');
  const btnPlay = document.getElementById('btn-play');
  let timer = null;

  function applyStep(k) {{
    k = Math.max(0, Math.min(totalSteps, k));
    slider.value = k;
    stepLabel.textContent = 'Шаг ' + k + ' / ' + totalSteps;

    edgesDS.clear();
    const visible = allEdges.filter(e => e.step <= k).map(e => {{
      const isCurrent = (e.step === k);
      return Object.assign({{}}, e, {{
        color: {{ color: isCurrent ? '#C62F3B' : '#3448C5', opacity: isCurrent ? 1.0 : 0.72 }},
        width: isCurrent ? e.width + 1.5 : e.width
      }});
    }});
    edgesDS.add(visible);

    const activeAccounts = new Set();
    steps.slice(0, k).forEach(s => {{ activeAccounts.add(s.from); activeAccounts.add(s.to); }});
    const cur = k > 0 ? steps[k - 1] : null;
    allNodes.forEach(n => {{
      const inCur = cur && (n.id === cur.from || n.id === cur.to);
      const isSeen = activeAccounts.has(n.id);
      nodesDS.update({{
        id: n.id,
        opacity: (k === 0 || isSeen) ? 1.0 : 0.3,
        borderWidth: inCur ? 4 : 2
      }});
    }});

    if (!cur) {{
      caption.innerHTML = '<span class="muted">Нажмите «Проиграть» или передвиньте ползунок, чтобы увидеть движение денег шаг за шагом.</span>';
    }} else {{
      caption.innerHTML =
        '<strong>Шаг ' + cur.step + ' из ' + totalSteps + '</strong> · ' +
        '<span class="muted">' + cur.ts + '</span> · ' +
        '<strong>' + cur.from + ' → ' + cur.to + '</strong> · ' +
        '<strong>' + cur.amount + '</strong> · ' +
        'операция <code>' + cur.tx_id + '</code> (' + cur.channel + ', ' + cur.city + ') — риск ' +
        '<strong>' + cur.score + '/100 (' + cur.level + ')</strong>';
    }}
  }}

  function stopPlay() {{
    if (timer) {{ clearInterval(timer); timer = null; }}
    btnPlay.textContent = '▶ Проиграть';
  }}

  btnPlay.addEventListener('click', () => {{
    if (timer) {{ stopPlay(); return; }}
    let cur = parseInt(slider.value, 10);
    if (cur >= totalSteps) cur = 0;
    applyStep(cur);
    btnPlay.textContent = '⏸ Пауза';
    timer = setInterval(() => {{
      cur += 1;
      applyStep(cur);
      if (cur >= totalSteps) stopPlay();
    }}, 1300);
  }});
  document.getElementById('btn-prev').addEventListener('click', () => {{ stopPlay(); applyStep(parseInt(slider.value, 10) - 1); }});
  document.getElementById('btn-next').addEventListener('click', () => {{ stopPlay(); applyStep(parseInt(slider.value, 10) + 1); }});
  document.getElementById('btn-all').addEventListener('click', () => {{ stopPlay(); applyStep(totalSteps); }});
  slider.addEventListener('input', () => {{ stopPlay(); applyStep(parseInt(slider.value, 10)); }});

  applyStep(totalSteps);
</script>
</body>
</html>"""
