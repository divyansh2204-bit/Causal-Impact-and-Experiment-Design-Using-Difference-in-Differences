"""Configuration loading. All paths are resolved relative to the repository root."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO_ROOT / "configs" / "config.yaml"


@dataclass(frozen=True)
class EventWindow:
    """Dates defining one event design. Week bounds refer to week-start Mondays."""

    name: str
    description: str
    announcement_date: pd.Timestamp
    effective_date: pd.Timestamp
    event_week: pd.Timestamp
    pre_start: pd.Timestamp
    pre_end: pd.Timestamp
    anticipation_weeks: tuple[pd.Timestamp, ...]
    post_end: pd.Timestamp

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "EventWindow":
        ts = pd.Timestamp
        ew = cls(
            name=d["name"],
            description=d.get("description", ""),
            announcement_date=ts(d["announcement_date"]),
            effective_date=ts(d["effective_date"]),
            event_week=ts(d["event_week"]),
            pre_start=ts(d["pre_start"]),
            pre_end=ts(d["pre_end"]),
            anticipation_weeks=tuple(ts(x) for x in d.get("anticipation_weeks", [])),
            post_end=ts(d["post_end"]),
        )
        ew.validate()
        return ew

    def validate(self) -> None:
        for label in ("event_week", "pre_start"):
            if getattr(self, label).dayofweek != 0:
                raise ValueError(f"{self.name}: {label} must be a Monday")
        if not (self.pre_start <= self.pre_end < self.event_week <= self.post_end):
            raise ValueError(f"{self.name}: windows must satisfy pre_start <= pre_end < event_week <= post_end")
        for w in self.anticipation_weeks:
            if not (self.pre_end < w < self.event_week):
                raise ValueError(f"{self.name}: anticipation week {w.date()} must lie between pre_end and event_week")

    def shifted(self, weeks: int, name: str | None = None) -> "EventWindow":
        """Return the same design shifted by ``weeks`` (used for placebo dates)."""
        off = pd.Timedelta(weeks=weeks)
        return EventWindow(
            name=name or f"{self.name}_shift{weeks:+d}w",
            description=f"{self.description} (shifted {weeks:+d} weeks)",
            announcement_date=self.announcement_date + off,
            effective_date=self.effective_date + off,
            event_week=self.event_week + off,
            pre_start=self.pre_start + off,
            pre_end=self.pre_end + off,
            anticipation_weeks=tuple(w + off for w in self.anticipation_weeks),
            post_end=self.post_end + off,
        )


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    path = Path(path) if path else DEFAULT_CONFIG
    with open(path) as fh:
        cfg = yaml.safe_load(fh)
    cfg["_root"] = REPO_ROOT
    return cfg


def resolve(cfg: dict[str, Any], key: str) -> Path:
    """Absolute path for a key in ``cfg['paths']``."""
    return Path(cfg["_root"]) / cfg["paths"][key]


def get_event(cfg: dict[str, Any], key: str = "primary") -> EventWindow:
    return EventWindow.from_dict(cfg["events"][key])
