# -*- coding: utf-8 -*-
"""Page 3 — Luis de la Fuente: EURO 2024 and the 2026 World Cup."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from utils import config as C
from utils import era_page, ui

ui.page_setup("Luis de la Fuente", icon="🟠")

era_page.render(C.ERAS[1], page_no=3, key_prefix="ldlf")
