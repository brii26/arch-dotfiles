"""Kitty kitten: prompt for a top-left terminal label without interrupting running commands."""

from __future__ import annotations

import os
import runpy
from typing import Any

from kittens.tui.handler import result_handler
from kitty.constants import config_dir
from kitty.fast_data_types import is_tab_bar_visible
from kitty.tabs import TabManager

_PATCH_ATTR = "_brian_label_tab_bar_patched"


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


def _refresh_watcher_cache(boss: Any) -> None:
    """Ensure live windows use the latest terminal_label.py on_set_user_var handler."""
    try:
        from kitty.launch import watcher_modules
        from kitty.window import global_watchers

        path = os.path.join(config_dir, "terminal_label.py")
        fresh = runpy.run_path(path, run_name="__kitty_watcher__")
        watcher_modules[path] = fresh
        global_watchers.options_spec = None
        handler = fresh.get("on_set_user_var")
        if callable(handler):
            for w in boss.window_id_map.values():
                w.watchers.on_set_user_var = [
                    fn for fn in w.watchers.on_set_user_var
                    if getattr(fn, "__name__", "") != "on_set_user_var"
                ]
                w.watchers.on_set_user_var.append(handler)
    except Exception:
        pass


def _apply_tab_label(boss: Any, tab: Any, label: str) -> None:
    _ensure_patched()
    if tab is None:
        return
    tm = boss.os_window_map.get(tab.os_window_id)
    visible_before = is_tab_bar_visible(tm.os_window_id) if tm is not None else False
    tab.set_title(label.strip())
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
        "Terminal label (kosongkan + Enter untuk hapus, Esc untuk batal):",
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
