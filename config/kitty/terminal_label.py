"""Kitty watcher: show the top-left tab bar only when a window has a label or multiple tabs."""

from __future__ import annotations

from typing import Any

from kitty.fast_data_types import is_tab_bar_visible
from kitty.tabs import TabManager

_PATCH_ATTR = "_brian_label_tab_bar_patched"


def ensure_patched() -> None:
    """Idempotently teach TabManager to show the tab bar whenever any tab has an explicit label."""
    if getattr(TabManager, _PATCH_ATTR, False):
        return

    orig_prop = TabManager.tab_bar_should_be_visible
    orig_fget = orig_prop.fget
    if orig_fget is None:
        return

    def _tab_bar_should_be_visible(self: TabManager) -> bool:
        if any((t.name or "").strip() for t in self.tabs):
            return True
        return bool(orig_fget(self))

    TabManager.tab_bar_should_be_visible = property(_tab_bar_should_be_visible)
    setattr(TabManager, _PATCH_ATTR, True)


def refresh_tab_manager(tm: TabManager | None) -> None:
    if tm is None or tm.tab_bar_hidden:
        return
    visible_before = is_tab_bar_visible(tm.os_window_id)
    visible_after = tm.tab_bar_should_be_visible
    if visible_before != visible_after:
        tm.layout_tab_bar()
        tm.resize(only_tabs=True)
    else:
        tm.mark_tab_bar_dirty()


def apply_tab_label(boss: Any, tab: Any, label: str) -> None:
    ensure_patched()
    if tab is None:
        return
    clean = label.strip()
    tab.set_title(clean)
    tm = boss.os_window_map.get(tab.os_window_id)
    refresh_tab_manager(tm)


def on_load(boss: Any, data: dict[str, Any]) -> None:
    ensure_patched()
    # Attach user-var watcher to already-open windows (e.g. after live SIGUSR1 config reload).
    for window in boss.window_id_map.values():
        if on_set_user_var not in window.watchers.on_set_user_var:
            window.watchers.on_set_user_var.append(on_set_user_var)
    for tm in boss.os_window_map.values():
        refresh_tab_manager(tm)


def on_set_user_var(boss: Any, window: Any, data: dict[str, Any]) -> None:
    if data.get("key") != "terminal_label":
        return
    tab = window.tabref()
    value = data.get("value") or ""
    apply_tab_label(boss, tab, str(value))
