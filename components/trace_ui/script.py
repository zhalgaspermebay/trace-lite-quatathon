"""JS-модуль компонента TRACE Lite (st.components.v2) с встроенным Cytoscape.js."""

from __future__ import annotations

from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent.parent.parent / "assets"

# Единый шаблон JS без внешних CDN: cytoscape.min.js встраивается прямо в модуль.
_APP_JS_TEMPLATE = r"""
const ICONS = {
  overview: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/></svg>',
  investigate: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="12" r="3"/><circle cx="18" cy="6" r="3"/><circle cx="18" cy="18" r="3"/><path d="M8.7 10.7l6.6-3.4M8.7 13.3l6.6 3.4"/></svg>',
  operations: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M9 4v16"/></svg>',
  data: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.66 3.58 3 8 3s8-1.34 8-3V5"/><path d="M4 12c0 1.66 3.58 3 8 3s8-1.34 8-3"/></svg>',
  reports: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h5"/></svg>',
  search: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
  calendar: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>',
  upload: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>',
  zoomIn: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="11" y1="8" x2="11" y2="14"/><line x1="8" y1="11" x2="14" y2="11"/></svg>',
  zoomOut: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="8" y1="11" x2="14" y2="11"/></svg>',
  fit: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg>',
  play: '<svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"/></svg>',
  pause: '<svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/></svg>',
  prev: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6"/></svg>',
  next: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"/></svg>',
  check: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
  xCircle: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><line x1="9" y1="9" x2="15" y2="15"/><line x1="15" y1="9" x2="9" y2="15"/></svg>',
  send: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>',
  brand: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="18" r="2.5"/><circle cx="12" cy="6" r="2.5"/><circle cx="18" cy="16" r="2.5"/><path d="M7.6 16l3.2-7.8M13.5 8l3.2 5.8"/></svg>',
  close: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>',
  alert: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 9v4M12 17h.01"/><path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/></svg>'
};

function esc(str) {
  return String(str ?? '').replace(/[&<>"']/g, s => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));
}

function computePositions(graph) {
  const nodes = graph.nodes || [];
  const coreNodes = nodes.filter(n => n.isCore);
  const extraNodes = nodes.filter(n => !n.isCore);
  const pos = {};
  const layoutType = graph.layoutType;

  if (layoutType === 'ring') {
    const n = Math.max(coreNodes.length, 1);
    const rx = n > 3 ? 210 : 185;
    const ry = n > 3 ? 135 : 120;
    coreNodes.forEach((node, i) => {
      const ang = -Math.PI / 2 + (2 * Math.PI * i) / n;
      pos[node.id] = { x: Math.round(rx * Math.cos(ang)), y: Math.round(ry * Math.sin(ang)) };
    });
  } else {
    // Послойная раскладка слева направо (веер для split_gather и collector, поток для chain)
    const layers = {};
    coreNodes.forEach(n => {
      const l = Number(n.layer ?? 0);
      if (!layers[l]) layers[l] = [];
      layers[l].push(n);
    });
    const keys = Object.keys(layers).map(Number).sort((a, b) => a - b);
    const numLayers = Math.max(keys.length, 1);
    const xStep = numLayers <= 2 ? 275 : (numLayers === 3 ? 245 : (numLayers === 4 ? 235 : 195));
    const startX = -((numLayers - 1) * xStep) / 2;

    keys.forEach((k, li) => {
      const group = layers[k];
      const m = group.length;
      const yStep = m > 7 ? 56 : (m > 4 ? 76 : 112);
      const startY = -((m - 1) * yStep) / 2;
      group.forEach((node, gi) => {
        // Лёгкая волна для длинных цепочек, чтобы подписи не сливались
        const wave = (numLayers >= 4 && m === 1) ? ((li % 2 === 0) ? -14 : 14) : 0;
        pos[node.id] = { x: Math.round(startX + li * xStep), y: Math.round(startY + gi * yStep + wave) };
      });
    });
  }

  // Внешние соседи и узел «+N счетов» аккуратно раскладываем дугой справа/сверху
  if (extraNodes.length > 0) {
    const coreXs = coreNodes.map(n => pos[n.id]?.x ?? 0);
    const maxX = Math.max(...coreXs, 120);
    const m = extraNodes.length;
    const yStep = m > 5 ? 62 : 76;
    const startY = -((m - 1) * yStep) / 2;
    extraNodes.forEach((node, i) => {
      pos[node.id] = { x: Math.round(maxX + 195), y: Math.round(startY + i * yStep) };
    });
  }

  return pos;
}

function edgeWidth(amount, maxAmt) {
  if (!maxAmt || maxAmt <= 0 || !amount) return 1.5;
  const r = Math.log1p(Math.max(amount, 0)) / Math.log1p(maxAmt);
  return Number((1.8 + 4.4 * r).toFixed(2));
}

function ringSvg(score, color) {
  const r = 32;
  const c = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(100, Number(score) || 0)) / 100;
  const dash = (c * pct).toFixed(1);
  return `
    <div class="gauge-wrap">
      <svg width="78" height="78" viewBox="0 0 78 78">
        <circle cx="39" cy="39" r="${r}" fill="none" stroke="#1E2A4A" stroke-width="7"/>
        <circle cx="39" cy="39" r="${r}" fill="none" stroke="${color}" stroke-width="7"
          stroke-linecap="round" stroke-dasharray="${dash} ${c.toFixed(1)}"
          transform="rotate(-90 39 39)"/>
      </svg>
      <div class="gauge-label">
        <div class="gauge-num">${score}</div>
        <div class="gauge-of">/ 100</div>
      </div>
    </div>`;
}

// Храним состояние на уровне экземпляра DOM, чтобы клики и панорама не прыгали
const INSTANCE_STATE = new WeakMap();

export default function(component) {
  const { data, setTriggerValue, parentElement } = component;
  if (!data) return;

  let st = INSTANCE_STATE.get(parentElement);
  if (!st) {
    st = {
      root: null,
      cy: null,
      lastGraphKey: '',
      step: null,
      playing: false,
      timer: null,
      animRaf: null,
      animStart: 0,
      tooltipNode: null,
      localSearch: data.searchQuery || '',
      localFilter: data.riskFilter || 'all',
      resizeObserver: null,
      chartObservers: [],
    };
    INSTANCE_STATE.set(parentElement, st);
  }

  function stopPlayback() {
    st.playing = false;
    if (st.timer) { clearInterval(st.timer); st.timer = null; }
    if (st.animRaf) { cancelAnimationFrame(st.animRaf); st.animRaf = null; }
    const svg = st.root?.querySelector('#anim-svg');
    if (svg) svg.innerHTML = '';
    const btn = st.root?.querySelector('#pb-play');
    if (btn) btn.innerHTML = ICONS.play + ' <span>Проиграть</span>';
  }

  function send(payload) {
    setTriggerValue('action', Object.assign({ _ts: Date.now() }, payload));
  }

  // Если сменилось дело — сбрасываем шаг и подсказку
  const caseId = data.selectedCase?.caseId || '';
  const graphKey = `${caseId}|hops:${data.hops}`;
  const isNewGraph = graphKey !== st.lastGraphKey;
  if (isNewGraph) {
    stopPlayback();
    st.step = data.graph?.totalSteps || 0;
    st.tooltipNode = null;
  }

  // Фильтрация очереди дел прямо на клиенте (мгновенный отклик без лагов)
  const q = (st.localSearch || '').trim().toUpperCase();
  const rf = st.localFilter || 'all';
  const filteredCases = (data.cases || []).filter(c => {
    if (rf === 'high' && c.score < 70) return false;
    if (rf === 'medium' && (c.score < 40 || c.score >= 70)) return false;
    if (rf === 'low' && c.score >= 40) return false;
    if (q) {
      const hay = [c.caseId, c.title, c.typeRu, ...(c.accounts || []), ...(c.txIds || [])].join(' ').toUpperCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  const navItems = [
    { id: 'overview', label: 'Обзор', icon: ICONS.overview },
    { id: 'investigate', label: 'Расследование', icon: ICONS.investigate },
    { id: 'operations', label: 'Операции', icon: ICONS.operations },
    { id: 'data', label: 'Данные', icon: ICONS.data },
    { id: 'reports', label: 'Отчёты', icon: ICONS.reports },
  ];

  (st.chartObservers || []).forEach(ro => ro.disconnect());
  st.chartObservers = [];
  const sc = data.selectedCase;
  const g = data.graph;

  let mainContentHtml = '';
  if (data.screen === 'investigate' && sc && g) {
    const badgeBg = sc.score >= 70 ? 'rgba(255,90,103,0.16)' : (sc.score >= 40 ? 'rgba(255,181,71,0.16)' : 'rgba(63,214,155,0.16)');
    const totalSteps = g.totalSteps || 0;
    const curStep = Math.max(0, Math.min(totalSteps, st.step ?? totalSteps));

    mainContentHtml = `
      <div class="inv-grid">
        <!-- LEFT: Case Queue (~22%) -->
        <section class="panel">
          <div class="panel-head">
            <div class="panel-title">Очередь дел <span class="count-chip">${filteredCases.length}</span></div>
          </div>
          <div class="filter-pills">
            <button class="fpill ${rf === 'all' ? 'active' : ''}" data-rf="all">Все</button>
            <button class="fpill ${rf === 'high' ? 'active' : ''}" data-rf="high">Высокий</button>
            <button class="fpill ${rf === 'medium' ? 'active' : ''}" data-rf="medium">Средний</button>
            <button class="fpill ${rf === 'low' ? 'active' : ''}" data-rf="low">Низкий</button>
          </div>
          <div class="panel-scroll" id="queue-scroll">
            ${filteredCases.length ? filteredCases.map(c => `
              <button class="case-item ${c.caseId === sc.caseId ? 'active' : ''}" data-case="${esc(c.caseId)}" style="--rc:${c.color};">
                <div class="ci-top">
                  <span class="ci-type">${esc(c.isPayroll ? 'Выплата' : c.typeRu)}</span>
                  <span class="ci-score">${c.score}</span>
                </div>
                <div class="ci-title">${esc(c.title)}</div>
                <div class="ci-meta">
                  <span class="ci-amount">${esc(c.amountStr)}</span>
                  <span>${esc(c.dateShort)} · ${c.txCount} опер.</span>
                </div>
                ${c.status ? `<div class="status-pill ${c.status === 'Ложная тревога' ? 'fp' : ''}">${esc(c.status)}</div>` : ''}
              </button>
            `).join('') : '<div class="empty-state">По фильтру дел не найдено.</div>'}
          </div>
        </section>

        <!-- CENTER: Interactive Graph Canvas -->
        <section class="panel graph-panel">
          <div class="panel-head" style="flex-wrap:nowrap;">
            <div class="panel-title" style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1;">
              <span>${esc(sc.caseId)}</span>
              <span style="font-weight:500;color:#93A0C0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(sc.typeRu)}</span>
            </div>
            <div class="graph-toolbar">
              <div class="seg-group" title="Соседи вокруг дела">
                <button class="seg-btn ${data.hops === 0 ? 'active' : ''}" data-hops="0">Дело</button>
                <button class="seg-btn ${data.hops === 1 ? 'active' : ''}" data-hops="1">1 шаг</button>
                <button class="seg-btn ${data.hops === 2 ? 'active' : ''}" data-hops="2">2 шага</button>
              </div>
              <button class="btn btn-icon" id="cy-zoom-out" title="Отдалить">${ICONS.zoomOut}</button>
              <button class="btn btn-icon" id="cy-zoom-in" title="Приблизить">${ICONS.zoomIn}</button>
              <button class="btn btn-icon" id="cy-fit" title="Вписать граф в экран">${ICONS.fit}</button>
            </div>
          </div>

          <div class="canvas-wrap">
            <div class="graph-legend">
              <span class="lg-item"><span class="lg-dot" style="background:#FF5A67;"></span>Высокий (70+)</span>
              <span class="lg-item"><span class="lg-dot" style="background:#FFB547;"></span>Средний (40–69)</span>
              <span class="lg-item"><span class="lg-dot" style="background:#3FD69B;"></span>Низкий (0–39)</span>
              <span class="lg-item" style="color:#6E7CA0;">Толщина стрелки = сумма</span>
            </div>
            <div id="cy-container"></div>
            <svg id="anim-svg"></svg>
            <div id="node-tooltip-slot"></div>
          </div>

          <div class="playback-bar">
            <div class="pb-row">
              <button class="btn btn-primary btn-sm" id="pb-play">${ICONS.play} <span>Проиграть</span></button>
              <button class="btn btn-icon" id="pb-prev" title="Шаг назад">${ICONS.prev}</button>
              <button class="btn btn-icon" id="pb-next" title="Шаг вперёд">${ICONS.next}</button>
              <button class="btn btn-sm" id="pb-all">Все</button>
              <input class="pb-slider" type="range" id="pb-slider" min="0" max="${totalSteps}" value="${curStep}" step="1">
              <span class="pb-badge" id="pb-badge">Шаг ${curStep} / ${totalSteps}</span>
            </div>
            <div class="pb-caption" id="pb-caption"></div>
          </div>
        </section>

        <!-- RIGHT: Inspector (~28%) -->
        <section class="panel">
          <div class="panel-head">
            <div class="panel-title">Карточка дела</div>
            ${sc.status ? `<span class="status-pill ${sc.status === 'Ложная тревога' ? 'fp' : ''}" style="margin:0;">${esc(sc.status)}</span>` : `<span class="count-chip">${esc(sc.typeRu)}</span>`}
          </div>
          <div class="panel-scroll">
            <div class="insp-hero">
              ${ringSvg(sc.score, sc.color)}
              <div class="hero-info">
                <div class="level-badge" style="background:${badgeBg};color:${sc.color};border:1px solid ${sc.color}55;">
                  ${esc(sc.level)} риск
                </div>
                <div class="hero-title">${esc(sc.title)}</div>
                <div class="hero-sub">${esc(sc.period)}</div>
              </div>
            </div>

            <div class="mini-kpis">
              <div class="mk-box"><div class="mk-lbl">Базовая сумма</div><div class="mk-val">${esc(sc.headAmountStr)}</div></div>
              <div class="mk-box"><div class="mk-lbl">Операций / счетов</div><div class="mk-val">${sc.txCount} / ${sc.accCount}</div></div>
              <div class="mk-box"><div class="mk-lbl">Длительность</div><div class="mk-val">${esc(sc.duration)}</div></div>
              <div class="mk-box"><div class="mk-lbl">Статус</div><div class="mk-val" style="font-size:12.5px;">${esc(sc.status || 'Ожидает проверки')}</div></div>
            </div>

            ${sc.isPayroll ? `<div class="reason-card" style="border-color:#3FD69B66;background:rgba(63,214,155,0.08);"><strong style="color:#7BE6BC;">Защита от ложной тревоги:</strong> похоже на массовую выплату (зарплата или премии). Балл снижен намеренно.</div>` : ''}

            <div class="sec-block">
              <div class="sec-lbl">Почему выделено (вклад правил)</div>
              ${sc.reasons.map(r => `
                <div class="reason-card">
                  <div class="rc-head">
                    <span class="rc-title">${esc(r.title)}</span>
                    ${r.contribution > 0 ? `<span class="rc-pts">+${r.contribution} б.</span>` : ''}
                  </div>
                  <div>${esc(r.text)}</div>
                </div>
              `).join('')}
            </div>

            <div class="sec-block">
              <div class="sec-lbl">Хронология (нажмите для перехода к шагу)</div>
              <div id="timeline-list">
                ${sc.timeline.map(t => `
                  <button class="tl-item ${t.step === curStep ? 'active' : ''}" data-step="${t.step}">
                    <strong>${t.step}.</strong> <span style="color:#93A0C0;">${esc(t.ts)}</span> · <strong>${esc(t.amountStr)}</strong><br>
                    <span style="color:#B4C0DB;">${esc(t.from)} → ${esc(t.to)}</span> <span style="color:#6E7CA0;">(${esc(t.txId)})</span>
                  </button>
                `).join('')}
              </div>
            </div>

            <details class="clean-acc" open>
              <summary>Законное объяснение</summary>
              <ul>${sc.benignNotes.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
            </details>

            <details class="clean-acc">
              <summary>Что проверить аналитику</summary>
              <ul>${sc.checklist.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
            </details>

            <div class="action-row">
              <button class="btn ${sc.status === 'На проверке' ? 'btn-primary' : ''}" id="act-review">${ICONS.check} <span>На проверку</span></button>
              <button class="btn ${sc.status === 'Ложная тревога' ? 'active' : ''}" id="act-fp">${ICONS.xCircle} <span>Ложная тревога</span></button>
            </div>
          </div>

          <div class="ask-area">
            ${data.askReply && data.askReply.caseId === sc.caseId ? `
              <div class="ask-reply">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:4px;">
                  <div class="ask-reply-tag" style="margin:0;">${esc(data.askReply.badge)}</div>
                  <button class="btn btn-icon" id="close-ask" style="width:20px;height:20px;">${ICONS.close}</button>
                </div>
                <div>${esc(data.askReply.text).replace(/\n/g, '<br>')}</div>
              </div>
            ` : ''}
            <form class="ask-form" id="ask-form">
              <input class="ask-input" id="ask-input" type="text" placeholder="Спросить об этом деле..." />
              <button class="btn btn-primary btn-icon" type="submit" title="Отправить вопрос">${ICONS.send}</button>
            </form>
          </div>
        </section>
      </div>
    `;
  } else if (data.screen === 'overview' && data.overview) {
    const o = data.overview;
    mainContentHtml = `
      <div class="page-scroll">
        <div class="page-heading"><div><h1>Обзор операций</h1><p>Динамика переводов, схемы и приоритет проверки</p></div>${data.dayFilter ? `<button class="day-chip" id="clear-day">${esc(data.dayFilter)} ×</button>` : ''}</div>
        <div class="kpi-grid">
          <div class="kpi-card"><div class="kpi-lbl">Операций <span>за период</span></div><div class="kpi-val">${o.dailyCnt.reduce((a,b)=>a+b,0).toLocaleString('ru-RU')}</div><div class="kpi-sub">в загруженном наборе</div></div>
          <div class="kpi-card"><div class="kpi-lbl">Счета</div><div class="kpi-val">${Number(o.totalAccounts).toLocaleString('ru-RU')}</div><div class="kpi-sub">уникальных участников</div></div>
          <div class="kpi-card"><div class="kpi-lbl">Оборот</div><div class="kpi-val">${esc(o.totalVolume)}</div><div class="kpi-sub">сумма всех переводов</div></div>
          <div class="kpi-card"><div class="kpi-lbl">Высокий риск</div><div class="kpi-val" style="color:#FF7580">${data.stats.highTx}</div><div class="kpi-sub">операций с баллом 70+</div></div>
        </div>
        <div class="ov-row-2">
          <section class="panel"><div class="panel-head"><div><div class="panel-title">Движение средств по дням</div><div class="panel-sub">Нажмите на день, чтобы посмотреть связанные дела</div></div></div><div id="chart-daily" class="chart-box"></div></section>
          <section class="panel"><div class="panel-head"><div class="panel-title">Типы выявленных схем</div></div><div id="chart-donut" class="chart-box"></div></section>
        </div>
        <div class="ov-row-3">
          <section class="panel"><div class="panel-head"><div class="panel-title">Проверить первым</div></div><div class="top5-list">${o.top5.length ? o.top5.map(c => `<button class="top5-item" data-open-case="${esc(c.caseId)}" style="--rc:${esc(c.color)}"><span><strong>${esc(c.title)}</strong><small style="display:block;color:#93A0C0;margin-top:4px">${esc(c.typeRu)} · ${esc(c.dateShort)} · ${c.txCount} оп.</small></span><span class="ci-score">${c.score}</span></button>`).join('') : '<div class="empty-state">Нет дел для выбранного периода</div>'}</div></section>
          <section class="panel"><div class="panel-head"><div><div class="panel-title">Активность по дням и часам</div><div class="panel-sub">Число операций; рамкой отмечены риск 70+</div></div></div><div id="chart-heatmap" class="chart-box-sm"></div></section>
        </div>
      </div>`;
  } else if (data.screen === 'operations' && data.operations) {
    mainContentHtml = `
      <div class="page-heading"><div><h1>Операции</h1><p>${data.operations.length.toLocaleString('ru-RU')} последних операций · сортировка по риску</p></div><button class="btn btn-sm" id="export-ops">Экспорт CSV</button></div>
      <div class="ops-shell">
        <section class="panel ops-main"><div class="ops-toolbar"><input class="ops-search" id="ops-search" placeholder="Счёт, ID операции или город…"><select class="ops-select" id="ops-risk"><option value="all">Все уровни риска</option><option value="high">Высокий · 70+</option><option value="medium">Средний · 40–69</option><option value="low">Низкий · 0–39</option></select><span class="kpi-sub" id="ops-count">${data.operations.length} операций</span></div><div class="ops-table-wrap"><table class="fin-tbl"><thead><tr><th data-sort="ts">Дата</th><th>ID / участники</th><th class="num" data-sort="amount">Сумма</th><th>Канал</th><th>Город</th><th data-sort="score">Риск</th><th>Причина</th></tr></thead><tbody>${data.operations.map(r => `<tr data-risk="${r.score >= 70 ? 'high' : r.score >= 40 ? 'medium' : 'low'}" data-search="${esc([r.txId,r.sender,r.receiver,r.city,r.topRule].join(' ').toLowerCase())}" data-case="${esc(r.caseId)}"><td>${esc(r.tsShort)}</td><td><strong>${esc(r.txId)}</strong><small style="display:block;color:#93A0C0">${esc(r.sender)} → ${esc(r.receiver)}</small></td><td class="num">${esc(r.amountStr)}</td><td>${esc(r.channel)}</td><td>${esc(r.city)}</td><td><span class="risk-bar-cell"><span>${r.score}</span><span class="risk-track"><span class="risk-fill" style="display:block;width:${r.score}%;background:${esc(r.color)}"></span></span></span></td><td title="${esc(r.reason)}">${esc(r.topRule)}</td></tr>`).join('')}</tbody></table></div></section>
        <aside class="panel ops-detail"><div class="panel-head"><div class="panel-title">Как читать таблицу</div></div><div class="panel-body"><div class="detail-note"><strong>Сначала — высокий риск</strong><p>Список отсортирован по баллу риска и времени. Балл помогает расставить приоритеты.</p></div><div class="detail-note"><strong>Связанные дела</strong><p>Нажмите строку, чтобы открыть дело в расследовании. Пустая связь означает, что операция не вошла в дело.</p></div><div class="detail-note"><strong>Поиск и фильтр</strong><p>Найдите ID, счёт, город или правило. Фильтр ограничивает уровень риска.</p></div></div></aside>
      </div>`;
  } else if (data.screen === 'data' && data.dataInfo) {
    const d = data.dataInfo;
    mainContentHtml = `
      <div class="page-scroll"><div class="page-heading"><div><h1>Данные и связи</h1><p>Источник: ${esc(data.sourceName)} · проверенные строки и структура набора</p></div><button class="btn btn-primary btn-sm" id="btn-upload-data">${ICONS.upload}<span>Загрузить CSV</span></button></div>
        <div class="kpi-grid"><div class="kpi-card"><div class="kpi-lbl">Операции</div><div class="kpi-val">${d.txCount.toLocaleString('ru-RU')}</div><div class="kpi-sub">в наборе данных</div></div><div class="kpi-card"><div class="kpi-lbl">Уникальные счета</div><div class="kpi-val">${d.accountCount.toLocaleString('ru-RU')}</div><div class="kpi-sub">отправители и получатели</div></div><div class="kpi-card"><div class="kpi-lbl">Общий оборот</div><div class="kpi-val">${esc(d.totalVolume)}</div><div class="kpi-sub">по всем операциям</div></div><div class="kpi-card"><div class="kpi-lbl">Средняя операция</div><div class="kpi-val">${esc(d.avgAmount)}</div><div class="kpi-sub">арифметическое среднее</div></div></div>
        <div class="ov-row-2"><section class="panel"><div class="panel-head"><div class="panel-title">Операции по каналам</div></div><div id="chart-channels" class="chart-box"></div></section><section class="panel"><div class="panel-head"><div class="panel-title">Города</div></div><div id="chart-cities" class="chart-box"></div></section></div>
        <section class="panel"><div class="panel-head"><div><div class="panel-title">Сообщества связанных счетов</div><div class="panel-sub">Группы найдены алгоритмом Louvain по сумме связей; это структура переводов, не вывод о нарушении</div></div><span class="count-chip">${d.communityTotal} групп</span></div>${d.communities.length ? `<div class="community-grid">${d.communities.map(c=>`<article class="community-card"><div class="community-head"><strong>Группа ${c.id}</strong><span>${c.accountsCount} счетов</span></div><div class="community-stats"><span><b>${c.highAccounts}</b> высокий риск</span><span><b>${c.maxScore}</b> макс. балл</span><span><b>${esc(c.volumeStr)}</b> оборот внутри</span></div><small>Примеры: ${esc(c.sample)}</small></article>`).join('')}</div>` : '<div class="panel-body empty-state">Сообщества не найдены</div>'}</section>
      </div>`;
  } else if (data.screen === 'reports' && data.reports) {
    const r = data.reports;
    mainContentHtml = `
      <div class="page-scroll"><div class="page-heading"><div><h1>Отчёты</h1><p>Сводные результаты скоринга · ${esc(data.period)}</p></div><button class="btn btn-sm" id="export-cases">Экспорт сводки CSV</button></div>
        <div class="kpi-grid"><div class="kpi-card"><div class="kpi-lbl">Высокий риск</div><div class="kpi-val" style="color:#FF7580">${r.highTx}</div><div class="kpi-sub">операций</div></div><div class="kpi-card"><div class="kpi-lbl">Средний риск</div><div class="kpi-val" style="color:#FFC568">${r.medTx}</div><div class="kpi-sub">операций</div></div><div class="kpi-card"><div class="kpi-lbl">Низкий риск</div><div class="kpi-val" style="color:#58D8A2">${r.lowTx}</div><div class="kpi-sub">операций</div></div><div class="kpi-card"><div class="kpi-lbl">Сумма высокого риска</div><div class="kpi-val">${esc(r.highAmount)}</div><div class="kpi-sub">не является оценкой ущерба</div></div></div>
        <div class="report-grid"><section class="panel"><div class="panel-head"><div class="panel-title">Причины высокого риска</div></div><div id="chart-rules" class="chart-box"></div></section><section class="panel"><div class="panel-head"><div class="panel-title">Интерпретация результатов</div></div><div class="panel-body"><div class="report-callout">Риск-скор — сигнал для проверки. Он не подтверждает мошенничество.</div><p class="muted-copy">Данные в отчёте описывают результат правил и статистической модели для текущего файла. Перед выводом аналитик проверяет контекст операций и возможные законные объяснения.</p><div class="report-mini"><span>Всего операций</span><strong>${data.stats.txTotal}</strong></div><div class="report-mini"><span>Дел в очереди</span><strong>${data.stats.totalCases}</strong></div><div class="report-mini"><span>Массовых выплат</span><strong>${data.stats.payrollCases}</strong></div></div></section></div>
        <section class="panel"><div class="panel-head"><div><div class="panel-title">Дела в очереди</div><div class="panel-sub">Экспорт включает название, балл, сумму, число операций и статус аналитика</div></div></div><div class="report-case-list">${data.cases.slice(0,12).map(c=>`<button class="report-case" data-open-case="${esc(c.caseId)}"><span class="report-score" style="background:${esc(c.color)}">${c.score}</span><span><strong>${esc(c.title)}</strong><small>${esc(c.typeRu)} · ${c.txCount} операций · ${esc(c.dateShort)}</small></span><span class="report-amount">${esc(c.amountStr)}</span></button>`).join('')}</div></section>
      </div>`;
  } else {
    mainContentHtml = `<div class="empty-state">Раздел пока недоступен. <button class="btn btn-sm" data-nav="investigate">Открыть расследование</button></div>`;
  }

  // Сохраняем старый Cytoscape instance, если граф тот же
  let preservedCyContainer = null;
  if (!isNewGraph && data.screen === 'investigate' && st.root && st.cy) {
    preservedCyContainer = st.root.querySelector('#cy-container');
  }

  if (!st.root) {
    st.root = document.createElement('div');
    st.root.className = 'app-shell';
    parentElement.appendChild(st.root);
  }

  st.root.innerHTML = `
    <header class="topbar">
      <div class="brand-group">
        <div class="brand-mark">${ICONS.brand}</div>
        <div class="brand-title">TRACE <span>Lite</span></div>
        <div class="brand-sub">Антифрод-центр · Что проверить первым?</div>
      </div>
      <div class="topbar-controls">
        <div class="search-box">
          ${ICONS.search}
          <input class="search-input" id="global-search" type="text" placeholder="Поиск по счёту или ID..." value="${esc(st.localSearch)}" />
        </div>
        <div class="period-pill">${ICONS.calendar} <span>${esc(data.period)}</span></div>
        <button class="btn btn-primary" id="btn-upload">${ICONS.upload} <span>Загрузить CSV</span></button>
      </div>
    </header>
    <div class="body-row">
      <nav class="nav-rail">
        ${navItems.map(n => `
          <button class="nav-item ${data.screen === n.id ? 'active' : ''}" data-nav="${n.id}">
            ${n.icon}
            <span>${esc(n.label)}</span>
          </button>
        `).join('')}
      </nav>
      <main class="workspace">${mainContentHtml}</main>
    </div>
    <footer class="footer-bar">
      <span>${ICONS.alert} &nbsp;Риск-скор — подсказка для проверки, а не доказательство вины. Решение всегда принимает человек.</span>
      <span style="color:#6E7CA0;">Источник: ${esc(data.sourceName)} · 70+: ${data.stats.highTx} опер. (${data.stats.highCases} дел)</span>
    </footer>
  `;

  // Если граф тот же — просто вставляем обратно сохранённый контейнер с Cytoscape
  if (preservedCyContainer && st.root.querySelector('#cy-container')) {
    const placeholder = st.root.querySelector('#cy-container');
    placeholder.replaceWith(preservedCyContainer);
  }

  // ---------- Helpers for playback + visual highlighting ----------
  function renderTooltip() {
    const slot = st.root.querySelector('#node-tooltip-slot');
    if (!slot) return;
    if (!st.tooltipNode) { slot.innerHTML = ''; return; }
    const n = st.tooltipNode;
    if (n.isCollapsed) {
      slot.innerHTML = `
        <div class="node-tooltip">
          <div class="nt-head">
            <span>Свёрнутые соседи (${n.collapsedCount})</span>
            <button class="btn btn-icon" id="close-nt" style="width:22px;height:22px;">${ICONS.close}</button>
          </div>
          <div style="color:#9EB0D4;line-height:1.45;">${esc((n.collapsedList || []).join(', '))}${n.collapsedCount > 20 ? ' …' : ''}</div>
        </div>`;
    } else {
      slot.innerHTML = `
        <div class="node-tooltip" style="border-color:${n.color};">
          <div class="nt-head">
            <span>${esc(n.label)}</span>
            <button class="btn btn-icon" id="close-nt" style="width:22px;height:22px;">${ICONS.close}</button>
          </div>
          <div style="color:${n.color};font-weight:700;margin-bottom:3px;">Риск ${n.score}/100 (${esc(n.level)})</div>
          <div style="color:#9EB0D4;">Роль: ${esc(n.role)} · Операций: ${n.txCount}</div>
          <div style="color:#9EB0D4;">Оборот: ${esc(n.amountStr)}</div>
        </div>`;
    }
    slot.querySelector('#close-nt')?.addEventListener('click', () => {
      st.tooltipNode = null;
      renderTooltip();
    });
  }

  function updateCaptionAndTimeline(k) {
    if (!sc || !g) return;
    const total = g.totalSteps || 0;
    const slider = st.root.querySelector('#pb-slider');
    const badge = st.root.querySelector('#pb-badge');
    const cap = st.root.querySelector('#pb-caption');
    if (slider) slider.value = String(k);
    if (badge) badge.textContent = `Шаг ${k} / ${total}`;

    st.root.querySelectorAll('.tl-item').forEach(btn => {
      btn.classList.toggle('active', Number(btn.dataset.step) === k);
    });

    if (!cap) return;
    if (k <= 0) {
      cap.innerHTML = '<span style="color:#93A0C0;">Нажмите «Проиграть» или передвиньте ползунок, чтобы увидеть движение денег шаг за шагом.</span>';
      return;
    }
    const item = sc.timeline.find(t => t.step === k);
    if (!item) return;
    cap.innerHTML = `
      <strong style="color:#E8EDF9;">Шаг ${item.step} из ${total}</strong>
      <span style="color:#93A0C0;">${esc(item.ts)}</span>
      <strong style="color:#E8EDF9;">${esc(item.from)} → ${esc(item.to)}</strong>
      <strong style="color:${item.color};">${esc(item.amountStr)}</strong>
      <code>${esc(item.txId)}</code>
      <span style="color:#93A0C0;">${esc(item.channel)}, ${esc(item.city)}</span>
    `;
  }

  function applyStepVisuals(k) {
    st.step = k;
    updateCaptionAndTimeline(k);
    if (!st.cy) return;
    st.cy.edges().forEach(e => {
      const isCore = e.data('isCore');
      if (!isCore) {
        e.style('opacity', 0.35);
        return;
      }
      const s = Number(e.data('step'));
      if (k === 0) {
        e.style({ opacity: 0.14, 'line-color': '#3B4B75', 'target-arrow-color': '#3B4B75' });
      } else if (s < k) {
        e.style({ opacity: 0.85, 'line-color': '#3D7BFF', 'target-arrow-color': '#3D7BFF', 'underlay-opacity': 0 });
      } else if (s === k) {
        const c = e.data('color') || '#FF5A67';
        e.style({ opacity: 1.0, 'line-color': c, 'target-arrow-color': c, 'underlay-color': c, 'underlay-opacity': 0.22, 'underlay-padding': 4 });
      } else {
        e.style({ opacity: 0.12, 'line-color': '#2B3A61', 'target-arrow-color': '#2B3A61', 'underlay-opacity': 0 });
      }
    });

    const activeIds = new Set();
    if (k > 0) {
      st.cy.edges().forEach(e => {
        if (e.data('isCore') && Number(e.data('step')) <= k) {
          activeIds.add(e.data('source'));
          activeIds.add(e.data('target'));
        }
      });
    }
    st.cy.nodes().forEach(n => {
      if (!n.data('isCore')) { n.style('opacity', 0.72); return; }
      n.style('opacity', (k === 0 || activeIds.has(n.id())) ? 1.0 : 0.32);
    });
  }

  function animateActiveEdgeDot(k) {
    if (st.animRaf) { cancelAnimationFrame(st.animRaf); st.animRaf = null; }
    const svg = st.root.querySelector('#anim-svg');
    if (!svg || !st.cy || k <= 0) {
      if (svg) svg.innerHTML = '';
      return;
    }
    const edge = st.cy.edges().filter(e => e.data('isCore') && Number(e.data('step')) === k)[0];
    if (!edge) { svg.innerHTML = ''; return; }

    const startTime = performance.now();
    const duration = 1150;
    const amtLabel = esc(edge.data('amountStr'));
    const dotColor = edge.data('color') || '#3D7BFF';

    function frame(now) {
      const t = Math.min(1, (now - startTime) / duration);
      const p0 = edge.source().renderedPosition();
      const p2 = edge.target().renderedPosition();
      const pm = edge.renderedMidpoint();
      // Контрольная точка квадратичной кривой Безье, проходящей через midpoint при t=0.5
      const cx = 2 * pm.x - 0.5 * (p0.x + p2.x);
      const cy = 2 * pm.y - 0.5 * (p0.y + p2.y);
      const omt = 1 - t;
      const x = omt * omt * p0.x + 2 * omt * t * cx + t * t * p2.x;
      const y = omt * omt * p0.y + 2 * omt * t * cy + t * t * p2.y;
      svg.innerHTML = `
        <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="10" fill="${dotColor}" opacity="0.28"/>
        <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="5" fill="#FFFFFF" stroke="${dotColor}" stroke-width="2.5"/>
        <g transform="translate(${x.toFixed(1)}, ${(y - 18).toFixed(1)})">
          <rect x="-40" y="-11" width="80" height="20" rx="10" fill="#121A30" stroke="${dotColor}" stroke-width="1.2"/>
          <text x="0" y="3" text-anchor="middle" fill="#E8EDF9" font-size="10.5" font-weight="700" font-family="Golos Text, sans-serif">${amtLabel}</text>
        </g>
      `;
      if (t < 1 && st.playing) {
        st.animRaf = requestAnimationFrame(frame);
      } else if (!st.playing) {
        svg.innerHTML = '';
      }
    }
    st.animRaf = requestAnimationFrame(frame);
  }

  // ---------- Mount Cytoscape if investigate screen & graph changed ----------
  if (data.screen === 'investigate' && sc && g) {
    const cyContainer = st.root.querySelector('#cy-container');
    if (isNewGraph || !st.cy) {
      if (st.cy) { try { st.cy.destroy(); } catch (_) {} st.cy = null; }
      if (st.resizeObserver) { try { st.resizeObserver.disconnect(); } catch (_) {} }

      const positions = computePositions(g);
      const elements = [];
      (g.nodes || []).forEach(n => {
        elements.push({
          group: 'nodes',
          data: Object.assign({}, n, {
            displayLabel: n.isCollapsed ? n.label : `${n.label}\n${n.score} · ${n.role}`,
          }),
          position: positions[n.id] || { x: 0, y: 0 },
        });
      });
      (g.edges || []).forEach(e => {
        elements.push({
          group: 'edges',
          data: Object.assign({}, e, {
            w: e.isCollapsedEdge ? 1.4 : (e.isCore ? edgeWidth(e.amount, e.maxAmt) : 1.3),
            edgeLabel: e.isCollapsedEdge ? '' : (e.isCore ? `${e.step}. ${e.amountStr}` : ''),
          }),
        });
      });

      const cy = window.cytoscape({
        container: cyContainer,
        elements,
        layout: { name: 'preset', fit: true, padding: 34 },
        minZoom: 0.35,
        maxZoom: 2.6,
        style: [
          {
            selector: 'node',
            style: {
              'shape': 'round-rectangle',
              'width': 134,
              'height': 48,
              'background-color': '#121A30',
              'border-width': 2,
              'border-color': 'data(color)',
              'label': 'data(displayLabel)',
              'text-wrap': 'wrap',
              'text-max-width': 124,
              'color': '#E8EDF9',
              'font-family': 'Golos Text, sans-serif',
              'font-size': 11,
              'font-weight': 600,
              'text-valign': 'center',
              'text-halign': 'center',
              'line-height': 1.25,
            },
          },
          {
            selector: 'node[?isCore]',
            style: {
              'background-color': '#15203A',
              'border-width': 2.2,
            },
          },
          {
            selector: 'node[!isCore]',
            style: {
              'width': 112,
              'height': 38,
              'background-color': '#0E1529',
              'border-width': 1.5,
              'font-size': 10,
              'color': '#B4C0DB',
            },
          },
          {
            selector: 'node[?isCollapsed]',
            style: {
              'width': 108,
              'height': 38,
              'border-style': 'dashed',
              'border-color': '#6E7CA0',
              'background-color': '#10182E',
              'color': '#C7D1E8',
              'font-size': 11,
            },
          },
          {
            selector: 'node:selected',
            style: {
              'border-color': '#3D7BFF',
              'border-width': 3.2,
              'background-color': '#1B2B54',
            },
          },
          {
            selector: 'edge',
            style: {
              'curve-style': 'bezier',
              'control-point-step-size': 36,
              'width': 'data(w)',
              'line-color': 'data(color)',
              'target-arrow-color': 'data(color)',
              'target-arrow-shape': 'triangle',
              'arrow-scale': 0.9,
              'label': 'data(edgeLabel)',
              'font-family': 'Golos Text, sans-serif',
              'font-size': 10,
              'font-weight': 600,
              'color': '#E8EDF9',
              'text-background-color': '#0E1529',
              'text-background-opacity': 0.92,
              'text-background-padding': '3px',
              'text-background-shape': 'roundrectangle',
              'text-border-width': 1,
              'text-border-color': '#243052',
              'text-border-opacity': 0.9,
            },
          },
          {
            selector: 'edge[!isCore]',
            style: {
              'line-style': 'dashed',
              'line-color': '#3B4B75',
              'target-arrow-color': '#3B4B75',
              'arrow-scale': 0.7,
              'opacity': 0.45,
            },
          },
        ],
      });

      if (g.layoutType === 'ring') {
        cy.edges('[?isCore]').style({ 'control-point-step-size': 42, 'curve-style': 'bezier' });
      }

      cy.on('tap', 'node', evt => {
        const d = evt.target.data();
        st.tooltipNode = d;
        renderTooltip();
        if (!d.isCollapsed) {
          send({ type: 'select_node', nodeId: d.id });
        }
      });

      cy.on('tap', 'edge', evt => {
        const d = evt.target.data();
        if (d.isCore && d.step) {
          stopPlayback();
          applyStepVisuals(Number(d.step));
        }
      });

      st.cy = cy;
      st.lastGraphKey = graphKey;

      requestAnimationFrame(() => {
        if (st.cy) {
          st.cy.resize();
          st.cy.fit(undefined, 34);
        }
      });

      st.resizeObserver = new ResizeObserver(() => {
        if (st.cy) {
          st.cy.resize();
        }
      });
      st.resizeObserver.observe(cyContainer);
    }

    renderTooltip();
    applyStepVisuals(st.step ?? (g.totalSteps || 0));

    // Toolbar controls
    st.root.querySelector('#cy-zoom-in')?.addEventListener('click', () => st.cy && st.cy.zoom(st.cy.zoom() * 1.2));
    st.root.querySelector('#cy-zoom-out')?.addEventListener('click', () => st.cy && st.cy.zoom(st.cy.zoom() * 0.82));
    st.root.querySelector('#cy-fit')?.addEventListener('click', () => st.cy && st.cy.fit(undefined, 34));

    st.root.querySelectorAll('[data-hops]').forEach(btn => {
      btn.addEventListener('click', () => {
        const h = Number(btn.dataset.hops);
        if (h !== data.hops) send({ type: 'set_hops', hops: h });
      });
    });

    // Playback controls
    const total = g.totalSteps || 0;
    st.root.querySelector('#pb-play')?.addEventListener('click', () => {
      if (st.playing) { stopPlayback(); return; }
      st.playing = true;
      const playBtn = st.root.querySelector('#pb-play');
      if (playBtn) playBtn.innerHTML = ICONS.pause + ' <span>Пауза</span>';
      let cur = (st.step ?? total) >= total ? 1 : (st.step + 1);
      applyStepVisuals(cur);
      animateActiveEdgeDot(cur);
      st.timer = setInterval(() => {
        cur += 1;
        if (cur > total) { stopPlayback(); return; }
        applyStepVisuals(cur);
        animateActiveEdgeDot(cur);
      }, 1250);
    });
    st.root.querySelector('#pb-prev')?.addEventListener('click', () => {
      stopPlayback();
      applyStepVisuals(Math.max(0, (st.step ?? total) - 1));
    });
    st.root.querySelector('#pb-next')?.addEventListener('click', () => {
      stopPlayback();
      applyStepVisuals(Math.min(total, (st.step ?? total) + 1));
    });
    st.root.querySelector('#pb-all')?.addEventListener('click', () => {
      stopPlayback();
      applyStepVisuals(total);
    });
    st.root.querySelector('#pb-slider')?.addEventListener('input', e => {
      stopPlayback();
      applyStepVisuals(Number(e.target.value));
    });

    st.root.querySelectorAll('.tl-item').forEach(btn => {
      btn.addEventListener('click', () => {
        stopPlayback();
        applyStepVisuals(Number(btn.dataset.step));
      });
    });

    // Analyst actions
    st.root.querySelector('#act-review')?.addEventListener('click', () => {
      send({ type: 'mark_status', caseId: sc.caseId, status: 'На проверке' });
    });
    st.root.querySelector('#act-fp')?.addEventListener('click', () => {
      send({ type: 'mark_status', caseId: sc.caseId, status: 'Ложная тревога' });
    });

    // Ask about case
    st.root.querySelector('#close-ask')?.addEventListener('click', () => {
      send({ type: 'clear_ask' });
    });
    st.root.querySelector('#ask-form')?.addEventListener('submit', e => {
      e.preventDefault();
      const inp = st.root.querySelector('#ask-input');
      const txt = (inp?.value || '').trim();
      send({ type: 'ask_case', caseId: sc.caseId, question: txt || 'Кратко объясни это дело' });
    });
  }

  // ---------- Global nav / queue / filter / upload listeners ----------
  st.root.querySelectorAll('[data-nav]').forEach(btn => {
    btn.addEventListener('click', () => {
      stopPlayback();
      send({ type: 'navigate', screen: btn.dataset.nav });
    });
  });

  st.root.querySelectorAll('[data-case]').forEach(btn => {
    btn.addEventListener('click', () => {
      if (btn.dataset.case !== sc?.caseId) {
        stopPlayback();
        send({ type: 'select_case', caseId: btn.dataset.case });
      }
    });
  });

  st.root.querySelectorAll('[data-rf]').forEach(btn => {
    btn.addEventListener('click', () => {
      st.localFilter = btn.dataset.rf;
      // Перерисовываем без лишнего запроса на Python
      send({ type: 'set_filter', riskFilter: st.localFilter, searchQuery: st.localSearch });
    });
  });

  const searchInp = st.root.querySelector('#global-search');
  if (searchInp) {
    let deb = null;
    searchInp.addEventListener('input', e => {
      st.localSearch = e.target.value;
      clearTimeout(deb);
      deb = setTimeout(() => {
        send({ type: 'set_filter', riskFilter: st.localFilter, searchQuery: st.localSearch });
      }, 280);
    });
  }

  st.root.querySelector('#btn-upload')?.addEventListener('click', () => {
    send({ type: 'open_upload' });
  });
  st.root.querySelector('#btn-upload-data')?.addEventListener('click', () => send({ type: 'open_upload' }));
  st.root.querySelector('#clear-day')?.addEventListener('click', () => send({ type: 'set_day_filter', day: '' }));
  st.root.querySelectorAll('[data-open-case]').forEach(btn => btn.addEventListener('click', () => send({ type: 'open_case', caseId: btn.dataset.openCase })));

  // Клиентские фильтры плотной таблицы операций
  const opsSearch = st.root.querySelector('#ops-search');
  const opsRisk = st.root.querySelector('#ops-risk');
  function filterOps() {
    const q = (opsSearch?.value || '').trim().toLowerCase();
    const risk = opsRisk?.value || 'all';
    let visible = 0;
    st.root.querySelectorAll('.fin-tbl tbody tr').forEach(row => {
      const ok = (risk === 'all' || row.dataset.risk === risk) && (!q || row.dataset.search.includes(q));
      row.hidden = !ok;
      if (ok) visible += 1;
    });
    const count = st.root.querySelector('#ops-count');
    if (count) count.textContent = `${visible} операций`;
  }
  opsSearch?.addEventListener('input', filterOps);
  opsRisk?.addEventListener('change', filterOps);
  st.root.querySelectorAll('.fin-tbl th[data-sort]').forEach(th => th.addEventListener('click', () => {
    const body = st.root.querySelector('.fin-tbl tbody');
    const rows = [...body.querySelectorAll('tr')];
    const key = th.dataset.sort;
    const asc = th.dataset.asc !== 'true';
    th.dataset.asc = String(asc);
    rows.sort((a,b) => {
      const av = key === 'ts' ? a.cells[0].textContent : key === 'amount' ? Number(a.cells[2].textContent.replace(/[^\d,.-]/g,'').replace(',','.')) : Number(a.cells[5].textContent.trim());
      const bv = key === 'ts' ? b.cells[0].textContent : key === 'amount' ? Number(b.cells[2].textContent.replace(/[^\d,.-]/g,'').replace(',','.')) : Number(b.cells[5].textContent.trim());
      return (typeof av === 'string' ? av.localeCompare(bv, 'ru') : av - bv) * (asc ? 1 : -1);
    });
    rows.forEach(row => body.appendChild(row));
  }));
  st.root.querySelectorAll('.fin-tbl tbody tr[data-case]').forEach(row => row.addEventListener('click', () => {
    if (row.dataset.case) send({ type: 'open_case', caseId: row.dataset.case });
  }));

  function saveCsv(filename, rows) {
    if (!rows?.length) return;
    const quote = value => `"${String(value ?? '').replace(/"/g, '""')}"`;
    const csv = '\ufeff' + rows.map(row => row.map(quote).join(';')).join('\r\n');
    const url = URL.createObjectURL(new Blob([csv], {type:'text/csv;charset=utf-8'}));
    const link = document.createElement('a'); link.href = url; link.download = filename;
    document.body.appendChild(link); link.click(); link.remove(); URL.revokeObjectURL(url);
  }
  st.root.querySelector('#export-ops')?.addEventListener('click', () => {
    const rows = [['ID','Дата','Отправитель','Получатель','Сумма','Канал','Город','Возраст счёта, дни','Риск','Уровень','Дело','Причина']];
    for (const x of data.operations || []) rows.push([x.txId,x.ts,x.sender,x.receiver,x.amount,x.channel,x.city,x.age,x.score,x.level,x.caseId,x.reason]);
    saveCsv('trace_operations.csv', rows);
  });
  st.root.querySelector('#export-cases')?.addEventListener('click', () => {
    const rows = [['ID дела','Дело','Тип','Риск','Сумма','Операций','Счетов','Дата','Статус']];
    for (const x of data.cases || []) rows.push([x.caseId,x.title,x.typeRu,x.score,x.amountStr,x.txCount,x.accCount,x.dateShort,x.status]);
    saveCsv('trace_cases.csv', rows);
  });

  function initChart(id, option, onClick) {
    const el = st.root.querySelector(`#${id}`);
    if (!el || !window.echarts) return;
    const chart = window.echarts.init(el, null, {renderer:'canvas'});
    chart.setOption(option);
    if (onClick) chart.on('click', onClick);
    st.chartObservers ||= [];
    const ro = new ResizeObserver(() => chart.resize()); ro.observe(el); st.chartObservers.push(ro);
  }
  const axisLabel = {color:'#93A0C0',fontSize:11};
  const gridColor = '#243052';
  if (data.screen === 'overview' && data.overview) {
    const o = data.overview;
    initChart('chart-daily', {
      tooltip:{trigger:'axis',backgroundColor:'#121A30',borderColor:'#35466E',textStyle:{color:'#E8EDF9'}},
      legend:{top:4,textStyle:{color:'#AEB9D2'},data:['Обычные операции','Высокий риск']},
      grid:{left:62,right:18,top:42,bottom:30},
      xAxis:{type:'category',data:o.dateLabels,axisLabel,axisLine:{lineStyle:{color:gridColor}},axisTick:{show:false}},
      yAxis:{type:'value',axisLabel,splitLine:{lineStyle:{color:gridColor}},axisLine:{show:false}},
      series:[{name:'Обычные операции',type:'bar',stack:'amount',barMaxWidth:24,data:o.dailyNorm,itemStyle:{color:'#3D7BFF',borderRadius:[3,3,0,0]}},{name:'Высокий риск',type:'bar',stack:'amount',barMaxWidth:24,data:o.dailyHigh,itemStyle:{color:'#FF5A67',borderRadius:[3,3,0,0]}}]
    }, params => { const d=o.datesIso[params.dataIndex]; if (d) send({type:'set_day_filter',day:d}); });
    initChart('chart-donut', {tooltip:{trigger:'item',backgroundColor:'#121A30',borderColor:'#35466E',textStyle:{color:'#E8EDF9'}},legend:{orient:'vertical',right:4,top:'middle',textStyle:{color:'#AEB9D2',fontSize:11},type:'scroll'},series:[{type:'pie',radius:['48%','72%'],center:['34%','52%'],avoidLabelOverlap:true,itemStyle:{borderColor:'#0A0F1F',borderWidth:3},label:{show:false},data:o.donut.map(x=>({name:x.name,value:x.value,itemStyle:{color:x.color}}))}]});
    initChart('chart-heatmap',{tooltip:{position:'top',backgroundColor:'#121A30',borderColor:'#35466E',textStyle:{color:'#E8EDF9'},formatter:p=>`${o.weekdays[p.value[1]]}, ${String(p.value[0]).padStart(2,'0')}:00<br>Операций: ${p.value[2]}<br>Высокий риск: ${p.value[3]}`},grid:{left:42,right:10,top:8,bottom:28},xAxis:{type:'category',data:Array.from({length:24},(_,i)=>String(i).padStart(2,'0')),axisLabel:{...axisLabel,interval:2},splitArea:{show:true,areaStyle:{color:['rgba(255,255,255,.012)','rgba(255,255,255,.025)']}},axisLine:{lineStyle:{color:gridColor}}},yAxis:{type:'category',data:o.weekdays,axisLabel,axisLine:{lineStyle:{color:gridColor}}},visualMap:{min:0,max:Math.max(1,o.heatmapMax),show:false,inRange:{color:['#10182B','#1D3E78','#3D7BFF']}},series:[{type:'heatmap',data:o.heatmap.map(x=>({value:x.slice(0,3),itemStyle:x[3]>0?{borderColor:'#FF5A67',borderWidth:1}:undefined})),emphasis:{itemStyle:{shadowBlur:8,shadowColor:'rgba(61,123,255,.4)'}}}]});
  }
  if (data.screen === 'data' && data.dataInfo) {
    const d=data.dataInfo;
    const barOption=(items,color)=>({tooltip:{trigger:'axis',axisPointer:{type:'shadow'},backgroundColor:'#121A30',borderColor:'#35466E',textStyle:{color:'#E8EDF9'}},grid:{left:82,right:22,top:12,bottom:24},xAxis:{type:'value',axisLabel,splitLine:{lineStyle:{color:gridColor}}},yAxis:{type:'category',data:items.map(x=>x.name).reverse(),axisLabel:{...axisLabel,width:95,overflow:'truncate'},axisLine:{show:false},axisTick:{show:false}},series:[{type:'bar',data:items.map(x=>x.value).reverse(),barMaxWidth:23,itemStyle:{color,borderRadius:[0,4,4,0]},label:{show:true,position:'right',color:'#AEB9D2'}}]});
    initChart('chart-channels',barOption(d.channels,'#3D7BFF'));
    initChart('chart-cities',barOption(d.cities,'#8E6CFF'));
  }
  if (data.screen === 'reports' && data.reports) {
    const b=data.reports.breakdown;
    initChart('chart-rules',{tooltip:{trigger:'axis',axisPointer:{type:'shadow'},backgroundColor:'#121A30',borderColor:'#35466E',textStyle:{color:'#E8EDF9'}},grid:{left:126,right:22,top:14,bottom:25},xAxis:{type:'value',axisLabel,splitLine:{lineStyle:{color:gridColor}}},yAxis:{type:'category',data:b.map(x=>x.name).reverse(),axisLabel:{...axisLabel,width:118,overflow:'truncate'},axisLine:{show:false},axisTick:{show:false}},series:[{type:'bar',data:b.map(x=>x.value).reverse(),barMaxWidth:23,itemStyle:{color:'#FF7580',borderRadius:[0,4,4,0]},label:{show:true,position:'right',color:'#AEB9D2'}}]});
  }
}
"""


def build_trace_ui_js() -> str:
    """Возвращает полный JS компонента со встроенным Cytoscape.js (100% офлайн)."""
    cy_path = ASSETS_DIR / "vendor" / "cytoscape.min.js"
    cy_src = cy_path.read_text(encoding="utf-8")
    echarts_path = ASSETS_DIR / "vendor" / "echarts.min.js"
    echarts_src = echarts_path.read_text(encoding="utf-8")
    # Обе визуальные библиотеки встроены локально, без CDN и сетевых запросов.
    bootstrap = (
        "if (!window.echarts) {\n" + echarts_src + "\n}\n"
        "if (!window.cytoscape) {\n"
        "  (function(module, exports, define) {\n"
        f"{cy_src}\n"
        "    if (module && module.exports && typeof module.exports === 'function') {\n"
        "      window.cytoscape = module.exports;\n"
        "    }\n"
        "  }).call(window, { exports: {} }, {}, undefined);\n"
        "}\n"
    )
    return bootstrap + "\n" + _APP_JS_TEMPLATE
