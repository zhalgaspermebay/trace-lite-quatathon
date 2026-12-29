"""Дизайн-система TRACE Lite (тёмный антифрод-центр) для компонента st.components.v2."""

TRACE_UI_CSS = """
:host, *, *::before, *::after {
  box-sizing: border-box;
}

:host {
  display: block;
  width: 100%;
  font-family: 'Golos Text', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  font-size: 14px;
  color: #E8EDF9;
  background: #0A0F1F;
  font-variant-numeric: tabular-nums;
}

.app-shell {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100vh;
  max-height: 100vh;
  overflow: hidden;
  background: #0A0F1F;
  color: #E8EDF9;
}

/* ---------- Top Command Bar ---------- */
.topbar {
  height: 56px;
  flex: 0 0 56px;
  background: #0E1529;
  border-bottom: 1px solid #243052;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 16px;
  gap: 16px;
}

.brand-group {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.brand-mark {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: linear-gradient(135deg, #3D7BFF 0%, #2452CC 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.brand-title {
  font-size: 16px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: #E8EDF9;
  white-space: nowrap;
}

.brand-title span {
  color: #3D7BFF;
}

.brand-sub {
  font-size: 12px;
  color: #93A0C0;
  border-left: 1px solid #243052;
  padding-left: 12px;
  white-space: nowrap;
}

.topbar-controls {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  justify-content: flex-end;
  min-width: 0;
}

.search-box {
  position: relative;
  width: 260px;
  max-width: 34vw;
}

.search-box svg {
  position: absolute;
  left: 10px;
  top: 50%;
  transform: translateY(-50%);
  color: #93A0C0;
  pointer-events: none;
}

.search-input {
  width: 100%;
  height: 34px;
  background: #121A30;
  border: 1px solid #243052;
  border-radius: 8px;
  color: #E8EDF9;
  font-family: inherit;
  font-size: 13px;
  padding: 0 12px 0 34px;
  outline: none;
  transition: border-color 0.15s ease;
}

.search-input::placeholder { color: #6E7CA0; }
.search-input:focus { border-color: #3D7BFF; }

.period-pill {
  height: 34px;
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 0 12px;
  border-radius: 8px;
  background: #121A30;
  border: 1px solid #243052;
  color: #C7D1E8;
  font-size: 12.5px;
  white-space: nowrap;
}

.btn {
  height: 34px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  padding: 0 13px;
  border-radius: 8px;
  font-family: inherit;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  border: 1px solid #243052;
  background: #121A30;
  color: #E8EDF9;
  transition: all 0.15s ease;
  white-space: nowrap;
}

.btn:hover {
  border-color: #3D7BFF;
  background: #182342;
}

.btn-primary {
  background: #3D7BFF;
  border-color: #3D7BFF;
  color: #FFFFFF;
}

.btn-primary:hover {
  background: #2F6DF2;
  border-color: #2F6DF2;
}

.btn-sm {
  height: 30px;
  padding: 0 10px;
  font-size: 12px;
  border-radius: 7px;
}

.btn-icon {
  width: 30px;
  height: 30px;
  padding: 0;
  border-radius: 7px;
}

.btn.active {
  background: rgba(61, 123, 255, 0.18);
  border-color: #3D7BFF;
  color: #E8EDF9;
}

.btn-risk-high.active,
.btn-risk-high:hover {
  border-color: #FF5A67;
  background: rgba(255, 90, 103, 0.14);
  color: #FFD5D8;
}

/* ---------- Main Body = Left Rail + Workspace ---------- */
.body-row {
  display: flex;
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

.nav-rail {
  width: 104px;
  flex: 0 0 104px;
  background: #0D1426;
  border-right: 1px solid #243052;
  display: flex;
  flex-direction: column;
  padding: 12px 7px;
  gap: 6px;
}

.nav-item {
  width: 100%;
  border: 1px solid transparent;
  background: transparent;
  color: #93A0C0;
  border-radius: 10px;
  padding: 10px 4px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  font-family: inherit;
  font-size: 10.5px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s ease;
  text-align: center;
  white-space: nowrap;
}

.nav-item:hover {
  color: #E8EDF9;
  background: rgba(61, 123, 255, 0.08);
}

.nav-item.active {
  color: #FFFFFF;
  background: rgba(61, 123, 255, 0.16);
  border-color: rgba(61, 123, 255, 0.5);
}

.workspace {
  flex: 1;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
  padding: 12px;
  display: flex;
  flex-direction: column;
}

/* ---------- 3-Column Investigation Grid ---------- */
.inv-grid {
  display: grid;
  grid-template-columns: minmax(252px, 22%) minmax(0, 1fr) minmax(308px, 28%);
  grid-template-rows: minmax(0, 1fr);
  gap: 12px;
  flex: 1;
  min-height: 0;
  height: 100%;
  overflow: hidden;
}

.panel {
  background: #121A30;
  border: 1px solid #243052;
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}

.panel-head {
  padding: 12px 14px;
  border-bottom: 1px solid #243052;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-shrink: 0;
}

.panel-title {
  font-size: 13.5px;
  font-weight: 700;
  color: #E8EDF9;
  display: flex;
  align-items: center;
  gap: 8px;
}

.count-chip {
  font-size: 11px;
  font-weight: 600;
  color: #93A0C0;
  background: #1A2542;
  border: 1px solid #243052;
  border-radius: 999px;
  padding: 1px 8px;
}

.panel-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
}

.panel-scroll::-webkit-scrollbar { width: 6px; }
.panel-scroll::-webkit-scrollbar-track { background: transparent; }
.panel-scroll::-webkit-scrollbar-thumb { background: #263356; border-radius: 3px; }
.panel-scroll::-webkit-scrollbar-thumb:hover { background: #364775; }

/* ---------- Left Queue ---------- */
.filter-pills {
  display: flex;
  gap: 4px;
  padding: 8px 10px;
  border-bottom: 1px solid #243052;
  flex-wrap: nowrap;
}

.fpill {
  height: 24px;
  padding: 0 8px;
  border-radius: 999px;
  border: 1px solid #243052;
  background: #0E1529;
  color: #93A0C0;
  font-family: inherit;
  font-size: 10.5px;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
}

.fpill.active {
  background: rgba(61, 123, 255, 0.2);
  border-color: #3D7BFF;
  color: #E8EDF9;
}

.case-item {
  position: relative;
  width: 100%;
  text-align: left;
  background: #0F172B;
  border: 1px solid #1E2947;
  border-radius: 10px;
  padding: 10px 10px 10px 13px;
  margin-bottom: 8px;
  cursor: pointer;
  color: #E8EDF9;
  font-family: inherit;
  transition: all 0.14s ease;
  overflow: hidden;
  display: block;
}

.case-item::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 3px;
  background: var(--rc, #3FD69B);
}

.case-item:hover {
  border-color: #344878;
  background: #15203B;
}

.case-item.active {
  border-color: #3D7BFF;
  background: #162344;
  box-shadow: 0 0 0 1px rgba(61, 123, 255, 0.35), 0 0 18px rgba(61, 123, 255, 0.14);
}

.ci-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.ci-type {
  font-size: 11px;
  font-weight: 600;
  color: #93A0C0;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ci-score {
  font-size: 14px;
  font-weight: 700;
  color: var(--rc, #E8EDF9);
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  padding: 1px 7px;
  border-radius: 6px;
  flex-shrink: 0;
}

.ci-title {
  font-size: 13px;
  font-weight: 600;
  color: #E8EDF9;
  line-height: 1.3;
  margin-bottom: 6px;
}

.ci-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 11.5px;
  color: #93A0C0;
  gap: 6px;
}

.ci-amount {
  font-weight: 600;
  color: #C7D1E8;
}

.status-pill {
  display: inline-block;
  font-size: 10px;
  font-weight: 600;
  padding: 2px 6px;
  border-radius: 999px;
  background: rgba(61, 123, 255, 0.18);
  color: #9EC0FF;
  border: 1px solid rgba(61, 123, 255, 0.4);
  margin-top: 5px;
}

.status-pill.fp {
  background: rgba(63, 214, 155, 0.14);
  color: #7BE6BC;
  border-color: rgba(63, 214, 155, 0.35);
}

/* ---------- Center Graph Canvas ---------- */
.graph-panel {
  position: relative;
}

.graph-toolbar {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: nowrap;
  flex-shrink: 0;
}

.seg-group {
  display: inline-flex;
  background: #0A0F1F;
  border: 1px solid #243052;
  border-radius: 7px;
  padding: 2px;
  gap: 2px;
}

.seg-btn {
  height: 24px;
  padding: 0 8px;
  border: none;
  border-radius: 5px;
  background: transparent;
  color: #93A0C0;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
}

.seg-btn.active {
  background: #3D7BFF;
  color: #FFFFFF;
}

.canvas-wrap {
  position: relative;
  flex: 1;
  min-height: 280px;
  overflow: hidden;
  background-color: #0A0F1F;
  background-image: radial-gradient(rgba(147, 160, 192, 0.16) 1px, transparent 1px);
  background-size: 22px 22px;
}

#cy-container {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

#anim-svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 4;
}

.graph-legend {
  position: absolute;
  top: 10px;
  left: 12px;
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  padding: 5px 10px;
  background: rgba(18, 26, 48, 0.88);
  border: 1px solid #243052;
  border-radius: 8px;
  font-size: 11px;
  color: #B4C0DB;
  z-index: 5;
  pointer-events: none;
}

.lg-item {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.lg-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
}

.node-tooltip {
  position: absolute;
  bottom: 12px;
  right: 12px;
  max-width: 280px;
  background: rgba(18, 26, 48, 0.96);
  border: 1px solid #3D7BFF;
  border-radius: 10px;
  padding: 10px 12px;
  font-size: 12px;
  color: #E8EDF9;
  z-index: 6;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
}

.node-tooltip .nt-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  font-weight: 700;
  margin-bottom: 4px;
}

/* ---------- Playback Timeline ---------- */
.playback-bar {
  background: #0E1529;
  border-top: 1px solid #243052;
  padding: 10px 14px;
  flex-shrink: 0;
}

.pb-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.pb-slider {
  flex: 1;
  accent-color: #3D7BFF;
  height: 4px;
  cursor: pointer;
}

.pb-badge {
  font-size: 11.5px;
  font-weight: 600;
  color: #9EC0FF;
  background: rgba(61, 123, 255, 0.14);
  border: 1px solid rgba(61, 123, 255, 0.35);
  padding: 3px 9px;
  border-radius: 999px;
  white-space: nowrap;
}

.pb-caption {
  margin-top: 7px;
  font-size: 12.5px;
  color: #C7D1E8;
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.pb-caption code {
  background: #1A2542;
  color: #9EC0FF;
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 11.5px;
}

/* ---------- Right Inspector ---------- */
.insp-hero {
  display: flex;
  align-items: center;
  gap: 14px;
  padding-bottom: 12px;
  border-bottom: 1px solid #243052;
  margin-bottom: 12px;
}

.gauge-wrap {
  position: relative;
  width: 78px;
  height: 78px;
  flex-shrink: 0;
}

.gauge-label {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  line-height: 1;
}

.gauge-num {
  font-size: 22px;
  font-weight: 700;
  color: #E8EDF9;
}

.gauge-of {
  font-size: 10px;
  color: #93A0C0;
  margin-top: 2px;
}

.hero-info { min-width: 0; flex: 1; }

.level-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11.5px;
  font-weight: 700;
  padding: 2px 9px;
  border-radius: 999px;
  margin-bottom: 5px;
}

.hero-title {
  font-size: 15px;
  font-weight: 700;
  color: #E8EDF9;
  line-height: 1.25;
}

.hero-sub {
  font-size: 11.5px;
  color: #93A0C0;
  margin-top: 3px;
}

.mini-kpis {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
  margin-bottom: 12px;
}

.mk-box {
  background: #0F172B;
  border: 1px solid #1E2947;
  border-radius: 8px;
  padding: 8px 10px;
}

.mk-lbl { font-size: 11px; color: #93A0C0; }
.mk-val { font-size: 14px; font-weight: 700; color: #E8EDF9; margin-top: 2px; }

.sec-block { margin-bottom: 12px; }
.sec-lbl {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: #93A0C0;
  margin-bottom: 6px;
}

.reason-card {
  background: #0F172B;
  border: 1px solid #1E2947;
  border-radius: 8px;
  padding: 9px 10px;
  margin-bottom: 6px;
  font-size: 12.5px;
  line-height: 1.4;
  color: #D7DFF2;
}

.rc-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 3px;
}

.rc-title { font-weight: 700; color: #E8EDF9; }
.rc-pts {
  font-size: 11px;
  font-weight: 700;
  color: #9EC0FF;
  background: rgba(61, 123, 255, 0.16);
  padding: 1px 6px;
  border-radius: 999px;
}

.tl-item {
  width: 100%;
  text-align: left;
  background: transparent;
  border: none;
  border-left: 2px solid #243052;
  padding: 4px 8px 6px 10px;
  margin-left: 4px;
  font-family: inherit;
  font-size: 12px;
  color: #C7D1E8;
  cursor: pointer;
  display: block;
  border-radius: 0 6px 6px 0;
  transition: background 0.12s ease;
}

.tl-item:hover { background: rgba(61, 123, 255, 0.08); }
.tl-item.active {
  border-left-color: #3D7BFF;
  background: rgba(61, 123, 255, 0.14);
  color: #FFFFFF;
}

details.clean-acc {
  background: #0F172B;
  border: 1px solid #1E2947;
  border-radius: 8px;
  margin-bottom: 7px;
  padding: 7px 10px;
}

details.clean-acc summary {
  cursor: pointer;
  font-size: 12.5px;
  font-weight: 600;
  color: #C7D1E8;
  list-style: none;
}

details.clean-acc summary::-webkit-details-marker { display: none; }
details.clean-acc ul {
  margin: 6px 0 2px 16px;
  padding: 0;
  font-size: 12px;
  color: #9EB0D4;
  line-height: 1.45;
}
details.clean-acc li { margin-bottom: 4px; }

.action-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin: 10px 0 8px 0;
}

.ask-area {
  border-top: 1px solid #243052;
  padding: 10px 12px;
  background: #0E1529;
  flex-shrink: 0;
}

.ask-reply {
  background: #141F3A;
  border: 1px solid #2C3F6E;
  border-radius: 8px;
  padding: 8px 10px;
  margin-bottom: 8px;
  font-size: 12px;
  color: #D7DFF2;
  line-height: 1.4;
  max-height: 130px;
  overflow-y: auto;
}

.ask-reply-tag {
  font-size: 10px;
  font-weight: 700;
  color: #9EC0FF;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  margin-bottom: 4px;
}

.ask-form {
  display: flex;
  gap: 6px;
}

.ask-input {
  flex: 1;
  height: 34px;
  background: #121A30;
  border: 1px solid #243052;
  border-radius: 8px;
  color: #E8EDF9;
  font-family: inherit;
  font-size: 12.5px;
  padding: 0 10px;
  outline: none;
}

.ask-input:focus { border-color: #3D7BFF; }
.ask-input::placeholder { color: #6E7CA0; }

/* ---------- Scrollable Non-Graph Screens (Обзор, Операции, Данные, Отчёты) ---------- */
.page-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding-right: 4px;
}

.page-scroll::-webkit-scrollbar { width: 6px; }
.page-scroll::-webkit-scrollbar-track { background: transparent; }
.page-scroll::-webkit-scrollbar-thumb { background: #263356; border-radius: 3px; }

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 12px;
}

.kpi-card {
  background: #121A30;
  border: 1px solid #243052;
  border-radius: 12px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.kpi-lbl {
  font-size: 12px;
  color: #93A0C0;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.kpi-val {
  font-size: 26px;
  font-weight: 700;
  color: #E8EDF9;
  line-height: 1.15;
  letter-spacing: -0.02em;
}

.kpi-sub {
  font-size: 11.5px;
  color: #6E7CA0;
}

.ov-row-2 {
  display: grid;
  grid-template-columns: minmax(0, 1.85fr) minmax(300px, 1fr);
  gap: 12px;
  margin-bottom: 12px;
}

.ov-row-3 {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.4fr);
  gap: 12px;
  margin-bottom: 12px;
}

.chart-box {
  width: 100%;
  height: 270px;
}

.chart-box-sm {
  width: 100%;
  height: 235px;
}

.top5-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.top5-item {
  width: 100%;
  background: #0F172B;
  border: 1px solid #1E2947;
  border-left: 3px solid var(--rc, #FF5A67);
  border-radius: 9px;
  padding: 10px 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  color: #E8EDF9;
  font-family: inherit;
  cursor: pointer;
  text-align: left;
  transition: all 0.14s ease;
}

.top5-item:hover {
  border-color: #3D7BFF;
  background: #162344;
}

.day-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11.5px;
  color: #9EC0FF;
  background: rgba(61, 123, 255, 0.16);
  border: 1px solid rgba(61, 123, 255, 0.45);
  border-radius: 999px;
  padding: 2px 9px;
  cursor: pointer;
}

/* ---------- Operations Dense Terminal Table ---------- */
.ops-shell {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 330px;
  gap: 12px;
  flex: 1;
  min-height: 0;
  height: 100%;
  overflow: hidden;
}

.ops-toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  padding: 10px 14px;
  border-bottom: 1px solid #243052;
  flex-shrink: 0;
}

.ops-select {
  height: 30px;
  background: #0E1529;
  border: 1px solid #243052;
  border-radius: 7px;
  color: #E8EDF9;
  font-family: inherit;
  font-size: 12px;
  padding: 0 8px;
  outline: none;
}

.ops-table-wrap {
  flex: 1;
  min-height: 0;
  overflow: auto;
}

table.fin-tbl {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

table.fin-tbl thead th {
  position: sticky;
  top: 0;
  z-index: 2;
  background: #0E1529;
  color: #93A0C0;
  font-weight: 600;
  font-size: 11.5px;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  text-align: left;
  padding: 9px 10px;
  border-bottom: 1px solid #243052;
  white-space: nowrap;
  cursor: pointer;
  user-select: none;
}

table.fin-tbl thead th:hover { color: #E8EDF9; }

table.fin-tbl tbody tr {
  border-bottom: 1px solid #1A2440;
  cursor: pointer;
  transition: background 0.1s ease;
}

table.fin-tbl tbody tr:hover { background: #17223E; }
table.fin-tbl tbody tr.active { background: rgba(61, 123, 255, 0.16); }

table.fin-tbl tbody td {
  padding: 7px 10px;
  color: #D7DFF2;
  white-space: nowrap;
}

table.fin-tbl td.num, table.fin-tbl th.num { text-align: right; }

.risk-bar-cell {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-width: 118px;
}

.risk-track {
  width: 56px;
  height: 6px;
  border-radius: 3px;
  background: #1E2947;
  overflow: hidden;
  flex-shrink: 0;
}

.risk-fill {
  height: 100%;
  border-radius: 3px;
}

/* ---------- Reports / Data Grids ---------- */
.report-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 12px;
}

.dl-card {
  background: #0F172B;
  border: 1px solid #1E2947;
  border-radius: 10px;
  padding: 14px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 10px;
}

.dl-card h4 {
  margin: 0;
  font-size: 14px;
  color: #E8EDF9;
}

.dl-card p {
  margin: 4px 0 0 0;
  font-size: 12px;
  color: #93A0C0;
  line-height: 1.4;
}

@media (max-width: 1100px) {
  .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .ov-row-2, .ov-row-3, .ops-shell, .report-grid { grid-template-columns: 1fr; }
}

/* ---------- Analytics screens ---------- */
.page-heading { display:flex; justify-content:space-between; align-items:center; gap:16px; margin-bottom:12px; }
.page-heading h1 { margin:0; color:#E8EDF9; font-size:20px; letter-spacing:-.02em; }
.page-heading p { margin:4px 0 0; color:#93A0C0; font-size:12px; }
.panel-sub { color:#6E7CA0; font-size:11px; margin-top:4px; }
.panel-body { padding:14px; }
.empty-state { padding:20px; color:#93A0C0; text-align:center; }
.ov-row-2 > .panel, .ov-row-3 > .panel, .report-grid > .panel { min-width:0; }
.ops-main { display:flex; flex-direction:column; min-width:0; min-height:0; }
.ops-detail .panel-body { display:flex; flex-direction:column; gap:10px; }
.ops-search { height:30px; flex:1; min-width:180px; background:#0E1529; border:1px solid #243052; border-radius:7px; color:#E8EDF9; padding:0 9px; font-family:inherit; font-size:12px; outline:none; }
.ops-search:focus { border-color:#3D7BFF; }
.ops-search::placeholder { color:#6E7CA0; }
.ops-table-wrap tr[hidden] { display:none; }
.ops-table-wrap tbody tr[data-case]:hover { cursor:pointer; }
.detail-note { background:#0F172B; border:1px solid #1E2947; border-radius:9px; padding:12px; }
.detail-note strong { font-size:12px; color:#DCE5F8; }
.detail-note p { margin:5px 0 0; color:#93A0C0; font-size:11.5px; line-height:1.45; }
.community-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; padding:12px; }
.community-card { background:#0F172B; border:1px solid #1E2947; border-radius:9px; padding:12px; min-width:0; }
.community-head { display:flex; justify-content:space-between; gap:8px; color:#E8EDF9; font-size:12px; }
.community-head span, .community-card small { color:#93A0C0; font-size:10.5px; }
.community-stats { display:grid; gap:6px; margin:12px 0 9px; color:#93A0C0; font-size:11px; }
.community-stats b { color:#E8EDF9; font-weight:600; }
.report-callout { padding:12px; border:1px solid rgba(61,123,255,.35); border-radius:8px; background:rgba(61,123,255,.09); color:#BDD1FF; font-size:12px; }
.muted-copy { color:#93A0C0; font-size:12px; line-height:1.5; margin:12px 0; }
.report-mini { display:flex; justify-content:space-between; padding:8px 0; border-top:1px solid #1E2947; color:#93A0C0; font-size:12px; }
.report-mini strong { color:#E8EDF9; }
.report-case-list { max-height:360px; overflow:auto; padding:0 12px 8px; }
.report-case { width:100%; display:flex; align-items:center; gap:10px; padding:9px 5px; border:0; border-bottom:1px solid #1A2440; background:transparent; color:#E8EDF9; text-align:left; cursor:pointer; }
.report-case:hover { background:#141E36; }
.report-case > span:nth-child(2) { flex:1; min-width:0; }
.report-case strong, .report-case small { display:block; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.report-case strong { font-size:12px; }
.report-case small { color:#93A0C0; font-size:10.5px; margin-top:3px; }
.report-score { width:30px; height:30px; display:grid; place-items:center; border-radius:8px; color:white; font-size:12px; font-weight:700; }
.report-amount { color:#B9C6E1; font-size:11.5px; white-space:nowrap; }
@media (max-width: 1100px) { .community-grid { grid-template-columns:repeat(2,minmax(0,1fr)); } }
@media (max-width: 700px) { .page-heading { align-items:flex-start; } .page-heading h1 { font-size:17px; } .community-grid { grid-template-columns:1fr; } .ops-shell { overflow:auto; } .ops-detail { min-height:180px; } }

/* ---------- Legacy placeholder styles (unused) ---------- */
.step3-card {
  background: #121A30;
  border: 1px solid #243052;
  border-radius: 12px;
  padding: 28px;
  max-width: 720px;
  margin: 28px auto;
  text-align: center;
}

.step3-card h2 {
  font-size: 19px;
  margin: 0 0 8px 0;
  color: #E8EDF9;
}

.step3-card p {
  font-size: 14px;
  color: #93A0C0;
  line-height: 1.5;
  margin: 0 0 16px 0;
}

/* ---------- Footer Disclaimer ---------- */
.footer-bar {
  height: 34px;
  flex: 0 0 34px;
  background: #0D1426;
  border-top: 1px solid #243052;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 16px;
  font-size: 11.5px;
  color: #93A0C0;
  gap: 12px;
}

.empty-state {
  padding: 28px 16px;
  text-align: center;
  color: #93A0C0;
  font-size: 13px;
}

/* ---------- Responsive (mobile / narrow) ---------- */
@media (max-width: 1100px) {
  .app-shell {
    height: auto;
    max-height: none;
    overflow: visible;
  }
  .body-row, .workspace {
    overflow: visible;
  }
  .inv-grid {
    grid-template-columns: 1fr;
    grid-template-rows: auto;
    height: auto;
    overflow: visible;
  }
  .panel { min-height: 320px; max-height: 620px; }
  .canvas-wrap { min-height: 400px; }
}

@media (max-width: 768px) {
  .body-row { flex-direction: column; }
  .nav-rail {
    width: 100%;
    flex: none;
    flex-direction: row;
    overflow-x: auto;
    border-right: none;
    border-bottom: 1px solid #243052;
    padding: 6px;
  }
  .nav-item { min-width: 72px; padding: 6px 4px; }
  .brand-sub, .period-pill { display: none; }
  .search-box { width: 150px; }
  .footer-bar { height: auto; padding: 8px 12px; flex-direction: column; text-align: center; }
}
"""
