"""Custom Kitty tab title formatter: show explicit terminal label, or fallback to folder name."""

from __future__ import annotations

from typing import Any

from kitty.boss import get_boss


def draw_title(data: dict[str, Any]) -> str:
    boss = get_boss()
    tab = boss.tab_for_id(data["tab_id"]) if boss is not None else None
    label = (tab.name or "").strip() if tab is not None else ""
    if label:
        return f" ● {label} "
    wd = data["tab"].active_wd or ""
    folder = wd.rstrip("/").rsplit("/", 1)[-1] if wd else ""
    return f" {folder or data['title']} "
