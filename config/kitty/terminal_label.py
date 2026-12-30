"""Kitty watcher: show top-left label bar when labeled/multi-tab, and lock OS title to the label."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from kitty.fast_data_types import is_tab_bar_visible, set_os_window_title, sync_os_window_title
from kitty.tabs import TabManager

_PATCH_ATTR = "_brian_label_tab_bar_patched"
_STATE_FILE = Path(os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local/state")) / "kitty-labels/labels.json"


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


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _persist_labels(boss: Any) -> None:
    """Persist active explicit labels per Kitty PID so multiple Kitty processes never clobber each other."""
    try:
        labels: list[str] = []
        for tm in boss.os_window_map.values():
            for tab in tm.tabs:
                name = (tab.name or "").strip()
                if name and name not in labels:
                    labels.append(name)

        by_pid: dict[str, list[str]] = {}
        if _STATE_FILE.is_file():
            try:
                existing = json.loads(_STATE_FILE.read_text(encoding="utf-8"))
                raw_map = existing.get("by_pid")
                if isinstance(raw_map, dict):
                    for k, v in raw_map.items():
                        if k.isdigit() and _pid_alive(int(k)) and isinstance(v, list):
                            by_pid[k] = [str(x).strip() for x in v if str(x).strip()]
            except Exception:
                pass

        my_pid = str(os.getpid())
        if labels:
            by_pid[my_pid] = labels
        else:
            by_pid.pop(my_pid, None)

        _STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".labels.", dir=_STATE_FILE.parent)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump({"by_pid": by_pid}, fh)
        os.replace(tmp_name, _STATE_FILE)
    except Exception:
        pass


def _sync_tab_window_titles(tab: Any, label: str) -> None:
    """Lock each window's override_title to the label (or unlock when cleared) so child OSC 0/2 can't clobber it."""
    if tab is None:
        return
    clean = label.strip()
    for w in tab:
        w.set_title(clean if clean else "")


def _sync_os_title(tm: TabManager | None) -> None:
    if tm is None:
        return
    active_tab = tm.active_tab
    label = (active_tab.name or "").strip() if active_tab is not None else ""
    if active_tab is not None:
        _sync_tab_window_titles(active_tab, label)
    set_os_window_title(tm.os_window_id, label)
    sync_os_window_title(tm.os_window_id)


def apply_tab_label(boss: Any, tab: Any, label: str) -> None:
    ensure_patched()
    if tab is None:
        return
    tm = boss.os_window_map.get(tab.os_window_id)
    visible_before = is_tab_bar_visible(tm.os_window_id) if tm is not None else False
    clean = label.strip()
    tab.set_title(clean)
    _sync_tab_window_titles(tab, clean)
    if tm is not None and tm.active_tab is tab:
        set_os_window_title(tm.os_window_id, clean)
        sync_os_window_title(tm.os_window_id)
    _persist_labels(boss)
    if tm is None or tm.tab_bar_hidden:
        return
    visible_after = tm.tab_bar_should_be_visible
    if visible_before != visible_after:
        tm.layout_tab_bar()
        tm.update_tab_bar_data()
        tm.resize(only_tabs=True)
    else:
        tm.update_tab_bar_data()
        tm.mark_tab_bar_dirty()


def on_load(boss: Any, data: dict[str, Any]) -> None:
    ensure_patched()
    for window in boss.window_id_map.values():
        for hook_name, fn in (
            ("on_set_user_var", on_set_user_var),
            ("on_focus_change", on_focus_change),
            ("on_close", on_close),
        ):
            lst = getattr(window.watchers, hook_name)
            if fn not in lst:
                lst.append(fn)
    for tm in boss.os_window_map.values():
        for tab in tm.tabs:
            existing = (tab.name or "").strip()
            if existing:
                _sync_tab_window_titles(tab, existing)
        _sync_os_title(tm)
        if tm.tab_bar_hidden:
            continue
        if is_tab_bar_visible(tm.os_window_id) != tm.tab_bar_should_be_visible:
            tm.layout_tab_bar()
            tm.update_tab_bar_data()
            tm.resize(only_tabs=True)
        else:
            tm.mark_tab_bar_dirty()
    _persist_labels(boss)


def on_set_user_var(boss: Any, window: Any, data: dict[str, Any]) -> None:
    if data.get("key") != "terminal_label":
        return
    tab = window.tabref()
    value = data.get("value") or ""
    apply_tab_label(boss, tab, str(value))


def on_focus_change(boss: Any, window: Any, data: dict[str, Any]) -> None:
    if not data.get("focused"):
        return
    tm = boss.os_window_map.get(window.os_window_id)
    _sync_os_title(tm)


def on_close(boss: Any, window: Any, data: dict[str, Any]) -> None:
    _persist_labels(boss)
