"""Views of the harmonised matches and events for each page."""
from __future__ import annotations

from dataclasses import dataclass, replace

import pandas as pd

from . import config as C, data_loader as dl, metrics as M


@dataclass
class Selection:
    matches: pd.DataFrame

    @property
    def eras(self) -> list:
        return [era for era in C.ERAS if self.matches["era"].eq(era).any()]

    @property
    def tournaments(self) -> list:
        return [code for code in C.TOURNAMENTS if self.matches["tournament"].eq(code).any()]

    @property
    def both_eras(self) -> bool:
        return len(self.eras) == 2

    @property
    def single_era(self) -> str | None:
        return self.eras[0] if len(self.eras) == 1 else None

    @property
    def team_stats(self) -> pd.DataFrame:
        return M.with_per90(self.matches)

    def for_era(self, era: str) -> "Selection":
        return replace(self, matches=self.matches[self.matches["era"].eq(era)])

    def events(self, kind: str | None = None) -> pd.DataFrame:
        events = dl.load_events()
        mask = events["match_id"].isin(self.matches["match_id"]) & events["is_spain"]
        if kind is not None:
            mask &= events["event_type"].eq(kind)
        return events.loc[mask]

    def describe(self) -> str:
        parts = [", ".join(self.eras),
                 ", ".join(C.tournament_label(code) for code in self.tournaments)]
        count = len(self.matches)
        parts.append(f"{count} match{'es' if count != 1 else ''}")
        return " · ".join(part for part in parts if part)
