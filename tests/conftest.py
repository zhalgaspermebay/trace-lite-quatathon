"""Обеспечивает приоритет локального пакета trace над модулем stdlib trace."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = str(Path(__file__).resolve().parent.parent)
if sys.path[:1] != [ROOT]:
    sys.path.insert(0, ROOT)
# Если stdlib trace уже был импортирован до conftest, сбрасываем его из кэша
_mod = sys.modules.get("trace")
if _mod is not None and not hasattr(_mod, "__path__"):
    del sys.modules["trace"]
