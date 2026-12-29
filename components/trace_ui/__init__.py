"""Регистрация двустороннего компонента TRACE Lite через st.components.v2."""

from __future__ import annotations

import streamlit as st

from components.trace_ui.script import build_trace_ui_js
from components.trace_ui.styles import TRACE_UI_CSS

_COMPONENT = None


def get_trace_ui_component():
    """Регистрирует компонент один раз за жизнь процесса."""
    global _COMPONENT
    if _COMPONENT is None:
        _COMPONENT = st.components.v2.component(
            "trace_lite_redesign_ui",
            html="",
            css=TRACE_UI_CSS,
            js=build_trace_ui_js(),
            isolate_styles=True,
        )
    return _COMPONENT
