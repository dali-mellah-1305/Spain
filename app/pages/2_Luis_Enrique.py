# -*- coding: utf-8 -*-
"""Page 2 — Luis Enrique: EURO 2020 and the 2022 World Cup."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from utils import config as C
from utils import era_page, ui

ui.page_setup("Luis Enrique", icon="🔵")

era_page.render(C.ERAS[0], page_no=2, key_prefix="le")
