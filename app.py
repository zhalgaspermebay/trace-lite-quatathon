"""TRACE Lite — редизайн рабочего места антифрод-аналитика (ветка redesign)."""

from __future__ import annotations

import base64
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path or sys.path[0] != str(APP_DIR):
    sys.path.insert(0, str(APP_DIR))
_cached_trace = sys.modules.get("trace")
if _cached_trace is not None and not hasattr(_cached_trace, "__path__"):
    del sys.modules["trace"]

import streamlit as st

from components.trace_ui import get_trace_ui_component
from components.trace_ui.payload import build_investigation_payload
from trace.config import DEFAULT_CONFIG
from trace.explain import explain_account_safe
from trace.graph import detect_communities_louvain
from trace.loader import format_tenge, load_transactions
from trace.scoring import ScoreResult, score_transactions

DEMO_CSV_PATH = APP_DIR / "data" / "transactions.csv"
FONT_PATH = APP_DIR / "assets" / "fonts" / "GolosText-Variable.ttf"

st.set_page_config(
    page_title="TRACE Lite — антифрод-центр",
    page_icon="T",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_data(show_spinner=False)
def _font_base64() -> str:
    return base64.b64encode(FONT_PATH.read_bytes()).decode("ascii")


@st.cache_data(show_spinner=False)
def _load_and_score(raw_bytes: bytes) -> tuple[object, ScoreResult | None]:
    res = load_transactions(raw_bytes)
    if not res.ok or res.df is None:
        return res, None
    return res, score_transactions(res.df, DEFAULT_CONFIG)


def _inject_global_chrome() -> None:
    font_b64 = _font_base64()
    st.markdown(
        f"""
        <style>
        @font-face {{
            font-family: 'Golos Text';
            src: url('data:font/ttf;base64,{font_b64}') format('truetype');
            font-weight: 400 900;
            font-style: normal;
            font-display: swap;
        }}
        html, body, .stApp {{
            background-color: #0A0F1F !important;
            color: #E8EDF9 !important;
            font-family: 'Golos Text', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
            overflow-x: hidden;
        }}
        /* Скрываем стандартные шапку, меню, тулбар, футер и отступы Streamlit */
        header[data-testid="stHeader"],
        #MainMenu,
        footer,
        [data-testid="stToolbar"],
        [data-testid="stDecoration"],
        [data-testid="stStatusWidget"] {{
            display: none !important;
            visibility: hidden !important;
            height: 0 !important;
        }}
        .block-container,
        [data-testid="stMainBlockContainer"] {{
            padding: 0 !important;
            margin: 0 !important;
            max-width: 100% !important;
        }}
        [data-testid="stVerticalBlock"] {{
            gap: 0 !important;
        }}
        [data-testid="stAppViewContainer"] > .main {{
            background: #0A0F1F !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _get_llm_settings() -> tuple[str | None, str, str]:
    try:
        api_key = st.secrets.get("OPENAI_API_KEY", None)
        api_base = st.secrets.get("OPENAI_API_BASE", "https://api.openai.com/v1")
        model = st.secrets.get("OPENAI_MODEL", "gpt-4o-mini")
        return (str(api_key).strip() or None) if api_key else None, str(api_base), str(model)
    except Exception:
        return None, "https://api.openai.com/v1", "gpt-4o-mini"


def _ensure_initial_state() -> None:
    if "last_score_result" not in st.session_state:
        raw_bytes = DEMO_CSV_PATH.read_bytes()
        load_res, score_res = _load_and_score(raw_bytes)
        st.session_state["last_load_result"] = load_res
        st.session_state["last_score_result"] = score_res
        st.session_state["last_source_name"] = "data/transactions.csv (демо)"
    st.session_state.setdefault("ui_screen", "investigate")
    st.session_state.setdefault("ui_selected_case_id", None)
    st.session_state.setdefault("ui_selected_node_id", None)
    st.session_state.setdefault("ui_hops", 0)
    st.session_state.setdefault("ui_risk_filter", "all")
    st.session_state.setdefault("ui_search_query", "")
    st.session_state.setdefault("analyst_notes", {})
    st.session_state.setdefault("ui_ask_reply", None)
    st.session_state.setdefault("ui_last_action_ts", 0)
    st.session_state.setdefault("ui_day_filter", "")


@st.dialog("Загрузка CSV с операциями")
def _upload_dialog() -> None:
    st.caption(
        "Обязательные колонки: `transaction_id, timestamp, sender_account, receiver_account, "
        "amount, channel, city, sender_account_age_days`."
    )
    uploaded = st.file_uploader("Перетащите CSV-файл или выберите на компьютере", type=["csv"], key="dlg_csv_uploader")
    if uploaded is not None:
        raw_bytes = uploaded.getvalue()
        load_res, score_res = _load_and_score(raw_bytes)
        if not load_res.ok:
            st.error(f"Файл «{uploaded.name}» не прошёл проверку ({len(load_res.errors)} ошибок).")
            for err in load_res.errors[:10]:
                st.markdown(f"- {err.format_ru()}")
        else:
            st.session_state["last_load_result"] = load_res
            st.session_state["last_score_result"] = score_res
            st.session_state["last_source_name"] = uploaded.name
            st.session_state["ui_louvain_map"] = None
            st.session_state["ui_day_filter"] = ""
            st.session_state["ui_selected_case_id"] = None
            st.session_state["ui_ask_reply"] = None
            st.success(f"Загружено {load_res.summary['tx_count']} операций.")
            st.rerun()

    if st.button("Открыть демо-данные (1 000 операций)", type="primary", width="stretch"):
        raw_bytes = DEMO_CSV_PATH.read_bytes()
        load_res, score_res = _load_and_score(raw_bytes)
        st.session_state["last_load_result"] = load_res
        st.session_state["last_score_result"] = score_res
        st.session_state["last_source_name"] = "data/transactions.csv (демо)"
        st.session_state["ui_louvain_map"] = None
        st.session_state["ui_day_filter"] = ""
        st.session_state["ui_selected_case_id"] = None
        st.session_state["ui_ask_reply"] = None
        st.rerun()


def _handle_action(action: dict[str, object], score_res: ScoreResult) -> bool:
    """Обрабатывает двусторонний сигнал из компонента. Возвращает True, если нужен rerun."""
    ts = int(action.get("_ts", 0) or 0)
    if ts and ts == st.session_state.get("ui_last_action_ts"):
        return False
    if ts:
        st.session_state["ui_last_action_ts"] = ts

    atype = str(action.get("type", ""))
    if atype == "navigate":
        st.session_state["ui_screen"] = str(action.get("screen", "investigate"))
        return True
    if atype == "set_day_filter":
        st.session_state["ui_day_filter"] = str(action.get("day", ""))
        return True
    if atype in {"select_case", "open_case"}:
        st.session_state["ui_selected_case_id"] = str(action.get("caseId", ""))
        if atype == "open_case":
            st.session_state["ui_screen"] = "investigate"
        st.session_state["ui_selected_node_id"] = None
        st.session_state["ui_ask_reply"] = None
        return True
    if atype == "select_node":
        st.session_state["ui_selected_node_id"] = str(action.get("nodeId", ""))
        return False
    if atype == "set_hops":
        st.session_state["ui_hops"] = max(0, min(2, int(action.get("hops", 0))))
        return True
    if atype == "set_filter":
        st.session_state["ui_risk_filter"] = str(action.get("riskFilter", "all"))
        st.session_state["ui_search_query"] = str(action.get("searchQuery", ""))
        return True
    if atype == "mark_status":
        cid = str(action.get("caseId", ""))
        new_status = str(action.get("status", ""))
        notes = st.session_state["analyst_notes"]
        prev = notes.get(cid, {})
        toggled = "" if prev.get("status") == new_status else new_status
        notes[cid] = {"status": toggled, "comment": prev.get("comment", "")}
        return True
    if atype == "ask_case":
        cid = str(action.get("caseId", ""))
        case = next((c for c in score_res.cases if c.case_id == cid), None)
        if case is None:
            return False
        account = case.accounts[0] if case.accounts else ""
        acc_df = score_res.account_df
        row_matches = acc_df[acc_df["account"] == account]
        if not row_matches.empty:
            row = row_matches.iloc[0]
            in_str = format_tenge(float(row["in_amount"]))
            out_str = format_tenge(float(row["out_amount"]))
            tx_cnt = int(row["tx_count"])
        else:
            in_str, out_str, tx_cnt = "—", "—", len(case.tx_ids)

        api_key, api_base, model = _get_llm_settings()
        text, source = explain_account_safe(
            account=account,
            score=case.risk_score,
            level=case.risk_level,
            tx_count=tx_cnt,
            in_sum_str=in_str,
            out_sum_str=out_str,
            top_reasons=[str(r["text"]) for r in case.reasons],
            linked_tx_ids=case.tx_ids,
            case_labels=[f"{case.case_id}: {case.title_ru}"],
            api_key=api_key,
            api_base=api_base,
            model=model,
        )
        badge = "LLM · Черновик для аналитика" if source == "llm" else "Шаблон без API-ключа · Черновик для аналитика"
        st.session_state["ui_ask_reply"] = {
            "caseId": cid,
            "badge": badge,
            "text": text.replace("**", "").replace("`", "").replace("_", ""),
        }
        return True
    if atype == "clear_ask":
        st.session_state["ui_ask_reply"] = None
        return True
    if atype == "open_upload":
        _upload_dialog()
        return False
    return False


def main() -> None:
    _inject_global_chrome()
    _ensure_initial_state()

    score_res: ScoreResult | None = st.session_state.get("last_score_result")
    if score_res is None:
        st.error("Не удалось загрузить данные. Откройте диалог загрузки CSV.")
        if st.button("Загрузить CSV"):
            _upload_dialog()
        return

    screen = str(st.session_state.get("ui_screen", "investigate"))
    louvain_map = None
    if screen == "data":
        louvain_map = st.session_state.get("ui_louvain_map")
        if louvain_map is None:
            louvain_map = detect_communities_louvain(score_res.tx_df)
            st.session_state["ui_louvain_map"] = louvain_map

    payload = build_investigation_payload(
        score_res=score_res,
        selected_case_id=st.session_state.get("ui_selected_case_id"),
        hops=int(st.session_state.get("ui_hops", 0)),
        analyst_notes=st.session_state.get("analyst_notes", {}),
        ask_reply=st.session_state.get("ui_ask_reply"),
        risk_filter=str(st.session_state.get("ui_risk_filter", "all")),
        search_query=str(st.session_state.get("ui_search_query", "")),
        active_screen=screen,
        day_filter=str(st.session_state.get("ui_day_filter", "")),
        louvain_map=louvain_map,
        source_name=str(st.session_state.get("last_source_name", "data/transactions.csv (демо)")),
        selected_node_id=st.session_state.get("ui_selected_node_id"),
    )

    trace_ui = get_trace_ui_component()
    result = trace_ui(
        key="trace_lite_main",
        data=payload,
        on_action_change=lambda: None,
    )

    action = getattr(result, "action", None)
    if isinstance(action, dict):
        if _handle_action(action, score_res):
            st.rerun()


if __name__ == "__main__":
    main()
