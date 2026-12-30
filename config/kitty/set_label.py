"""Kitty kitten: prompt for a top-left terminal label without interrupting running commands."""

from __future__ import annotations

import json
import os
import runpy
import tempfile
from pathlib import Path
from typing import Any

from kittens.tui.handler import result_handler
from kitty.constants import config_dir
from kitty.fast_data_types import is_tab_bar_visible, set_os_window_title, sync_os_window_title
from kitty.tabs import TabManager

_PATCH_ATTR = "_brian_label_tab_bar_patched"
_STATE_FILE = Path(os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local/state")) / "kitty-labels/labels.json"


def _ensure_patched() -> None:
    if getattr(TabManager, _PATCH_ATTR, False):
        return
    orig_fget = TabManager.tab_bar_should_be_visible.fget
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
    if tab is None:
        return
    clean = label.strip()
    for w in tab:
        w.set_title(clean if clean else "")


def _sync_all_existing_labels(boss: Any) -> None:
    """Backfill OS window titles for any tabs that were already labeled before this update."""
    for tm in boss.os_window_map.values():
        for tab in tm.tabs:
            existing = (tab.name or "").strip()
            if existing:
                _sync_tab_window_titles(tab, existing)
        active = tm.active_tab
        if active is not None:
            existing = (active.name or "").strip()
            if existing:
                set_os_window_title(tm.os_window_id, existing)
                sync_os_window_title(tm.os_window_id)
    _persist_labels(boss)


def _refresh_watcher_cache(boss: Any) -> None:
    """Ensure live windows use the latest terminal_label.py handlers."""
    try:
        from kitty.launch import watcher_modules
        from kitty.window import global_watchers

        path = os.path.join(config_dir, "terminal_label.py")
        fresh = runpy.run_path(path, run_name="__kitty_watcher__")
        watcher_modules[path] = fresh
        global_watchers.options_spec = None
        for hook in ("on_set_user_var", "on_focus_change", "on_close"):
            handler = fresh.get(hook)
            if not callable(handler):
                continue
            for w in boss.window_id_map.values():
                lst = getattr(w.watchers, hook)
                lst[:] = [fn for fn in lst if getattr(fn, "__name__", "") != hook]
                lst.append(handler)
    except Exception:
        pass


def _apply_tab_label(boss: Any, tab: Any, label: str) -> None:
    _ensure_patched()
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


def main(args: list[str]) -> None:
    pass


@result_handler(no_ui=True)
def handle_result(args: list[str], answer: str, target_window_id: int, boss: Any) -> None:
    _ensure_patched()
    _refresh_watcher_cache(boss)
    _sync_all_existing_labels(boss)
    window = boss.window_id_map.get(target_window_id)
    if window is None:
        return
    tab = window.tabref()
    if tab is None:
        return

    # Optional direct argument: `kitten set_label.py "FE Admin"` or `kitten set_label.py ""`.
    if len(args) > 1:
        _apply_tab_label(boss, tab, " ".join(args[1:]))
        return

    tab_id = tab.id
    prefilled = (tab.name or "").strip()
    cancelled = True
    response: str = ""

    def on_answer(res: dict[str, Any], _window_id: int, _boss: Any) -> None:
        nonlocal cancelled, response
        val = res.get("response")
        if val is not None:
            cancelled = False
            response = str(val)

    def on_close(_wid: int, current_boss: Any) -> None:
        if cancelled:
            return
        target_tab = current_boss.tab_for_id(tab_id)
        if target_tab is not None:
            _apply_tab_label(current_boss, target_tab, response)

    cmd = [
        "--type",
        "line",
        "--message",
        "Insert label name:",
        "--prompt",
        "● ",
        "--title",
        "Terminal Label",
    ]
    if prefilled:
        cmd.append("--default=" + prefilled)

    boss.run_kitten_with_metadata(
        "ask",
        cmd,
        window=window,
        custom_callback=on_answer,
        default_data={"response": None},
        action_on_removal=on_close,
    )
