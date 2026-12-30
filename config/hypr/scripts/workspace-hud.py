#!/usr/bin/env python3
"""Persistent hold-to-peek Hyprland Workspace HUD (GtkLayerShell, top-left, pitch-black opaque).

Controlled via POSIX signals for <3ms response:
  - SIGUSR1: refresh active workspaces/windows and show HUD
  - SIGUSR2: hide HUD immediately
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import signal
import socket
import sys
from pathlib import Path
from typing import Any

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gio", "2.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")

from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, GtkLayerShell, Pango


HOME = Path.home()
CONFIG_HOME = Path(os.environ.get("XDG_CONFIG_HOME") or (HOME / ".config"))
STATE_HOME = Path(os.environ.get("XDG_STATE_HOME") or (HOME / ".local/state"))
RUNTIME_DIR = Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp")

PID_FILE = RUNTIME_DIR / "hypr-workspace-hud.pid"
LOCK_FILE = RUNTIME_DIR / "hypr-workspace-hud.lock"
FIFO_FILE = RUNTIME_DIR / "hypr-workspace-hud.fifo"
THEME_CSS_PATH = CONFIG_HOME / "waybar/colors.css"
KITTY_LABELS_FILE = STATE_HOME / "kitty-labels/labels.json"

TERMINAL_CLASSES = {
    "kitty",
    "alacritty",
    "foot",
    "footclient",
    "org.wezfurlong.wezterm",
    "wezterm",
    "com.mitchellh.ghostty",
    "ghostty",
}

# Friendly display names for known desktop apps (matched case-insensitively on class / initialClass).
APP_NAME_MAP: dict[str, str] = {
    "chromium": "Chromium",
    "chromium-browser": "Chromium",
    "google-chrome": "Chrome",
    "firefox": "Firefox",
    "firefox-developer-edition": "Firefox Dev",
    "brave-browser": "Brave",
    "zen": "Zen Browser",
    "teams-for-linux": "Microsoft Teams",
    "microsoft teams - preview": "Microsoft Teams",
    "dev.zed.zed": "Zed",
    "code": "VS Code",
    "code-oss": "VS Code",
    "code-url-handler": "VS Code",
    "vscodium": "VSCodium",
    "cursor": "Cursor",
    "spotify": "Spotify",
    "discord": "Discord",
    "vesktop": "Discord",
    "webcord": "Discord",
    "github desktop": "GitHub Desktop",
    "thunar": "Thunar",
    "org.gnome.nautilus": "Files",
    "dolphin": "Dolphin",
    "obsidian": "Obsidian",
    "notion": "Notion",
    "notion-app": "Notion",
    "clickup": "ClickUp",
    "zoom": "Zoom",
    "tradingview": "TradingView",
    "pavucontrol": "Volume Control",
    "org.pulseaudio.pavucontrol": "Volume Control",
    "com.obsproject.studio": "OBS Studio",
    "obs": "OBS Studio",
    "mpv": "MPV",
    "vlc": "VLC",
    "gimp": "GIMP",
    "krita": "Krita",
    "inkscape": "Inkscape",
    "libreoffice-writer": "LibreOffice Writer",
    "libreoffice-calc": "LibreOffice Calc",
    "libreoffice-impress": "LibreOffice Impress",
    "libreoffice-startcenter": "LibreOffice",
    "org.telegram.desktop": "Telegram",
    "telegramdesktop": "Telegram",
    "slack": "Slack",
    "postman": "Postman",
    "insomnia": "Insomnia",
    "dbeaver": "DBeaver",
    "android-studio": "Android Studio",
    "jetbrains-studio": "Android Studio",
    "jetbrains-idea": "IntelliJ IDEA",
}

# Preferred Colloid / system SVG icon names per normalized window class (order = fallback chain).
APP_ICON_MAP: dict[str, list[str]] = {
    "chromium": ["chromium", "chromium-browser"],
    "chromium-browser": ["chromium", "chromium-browser"],
    "google-chrome": ["google-chrome"],
    "firefox": ["firefox"],
    "firefox-developer-edition": ["firefox-developer-edition", "firefox"],
    "brave-browser": ["brave-browser", "brave"],
    "zen": ["zen-browser", "firefox"],
    "teams-for-linux": ["teams-for-linux", "teams", "microsoft-teams"],
    "microsoft teams - preview": ["teams-for-linux", "teams"],
    "dev.zed.zed": ["dev.zed.Zed", "zed"],
    "code": ["visual-studio-code", "code"],
    "code-oss": ["visual-studio-code", "code-oss"],
    "code-url-handler": ["visual-studio-code", "code"],
    "vscodium": ["vscodium", "visual-studio-code"],
    "cursor": ["cursor", "visual-studio-code"],
    "spotify": ["spotify", "spotify-client"],
    "discord": ["discord", "com.discordapp.Discord"],
    "vesktop": ["discord", "vesktop"],
    "webcord": ["discord", "webcord"],
    "github desktop": ["github-desktop", "io.github.shiftey.Desktop", "github"],
    "thunar": ["thunar", "org.xfce.thunar"],
    "org.gnome.nautilus": ["org.gnome.Nautilus", "system-file-manager"],
    "dolphin": ["system-file-manager", "dolphin"],
    "obsidian": ["obsidian"],
    "notion": ["notion", "notion-app"],
    "notion-app": ["notion", "notion-app"],
    "clickup": ["clickup", "ClickUp"],
    "zoom": ["Zoom", "zoom", "zoom-desktop"],
    "tradingview": ["tradingview", "TradingView"],
    "pavucontrol": ["org.pulseaudio.pavucontrol", "multimedia-volume-control"],
    "org.pulseaudio.pavucontrol": ["org.pulseaudio.pavucontrol", "multimedia-volume-control"],
    "com.obsproject.studio": ["com.obsproject.Studio", "obs"],
    "obs": ["com.obsproject.Studio", "obs"],
    "mpv": ["mpv"],
    "vlc": ["vlc"],
    "gimp": ["gimp"],
    "krita": ["krita"],
    "inkscape": ["inkscape"],
    "libreoffice-writer": ["libreoffice-writer"],
    "libreoffice-calc": ["libreoffice-calc"],
    "libreoffice-impress": ["libreoffice-impress"],
    "libreoffice-startcenter": ["libreoffice-startcenter"],
    "org.telegram.desktop": ["telegram", "org.telegram.desktop"],
    "telegramdesktop": ["telegram", "org.telegram.desktop"],
    "slack": ["slack"],
    "postman": ["postman"],
    "insomnia": ["insomnia"],
    "dbeaver": ["dbeaver"],
    "steam": ["steam"],
    "android-studio": ["android-studio"],
    "jetbrains-studio": ["android-studio"],
    "jetbrains-idea": ["intellij-idea", "idea"],
}

TERMINAL_ICON_CANDIDATES = ["kitty", "utilities-terminal", "terminal"]
FALLBACK_APP_ICONS = ["application-x-executable", "applications-other"]
ICON_SIZE = 16

DEFAULT_TOKENS: dict[str, str] = {
    "primary": "#7aa2f7",
    "on_primary": "#0b0c10",
    "secondary": "#bb9af7",
    "tertiary": "#7dcfff",
    "outline": "#3f4454",
    "outline_variant": "#232630",
    "on_surface": "#f4f4f6",
    "on_surface_variant": "#9ca3af",
}


def hypr_ipc_raw(command: str) -> str:
    sig = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
    if not sig:
        return ""
    sock_path = RUNTIME_DIR / "hypr" / sig / ".socket.sock"
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        s.connect(str(sock_path))
        s.sendall(command.encode("utf-8"))
        chunks: list[bytes] = []
        while True:
            data = s.recv(65536)
            if not data:
                break
            chunks.append(data)
    return b"".join(chunks).decode("utf-8", errors="replace")


def hypr_ipc_json(command: str) -> Any:
    raw = hypr_ipc_raw(command)
    return json.loads(raw) if raw else None


def parse_theme_tokens() -> dict[str, str]:
    tokens = dict(DEFAULT_TOKENS)
    if not THEME_CSS_PATH.is_file():
        return tokens
    pattern = re.compile(r"@define-color\s+([a-zA-Z0-9_-]+)\s+(#[0-9a-fA-F]{6})\s*;")
    try:
        for line in THEME_CSS_PATH.read_text(encoding="utf-8").splitlines():
            m = pattern.search(line)
            if m and m.group(1) in tokens:
                tokens[m.group(1)] = m.group(2)
    except OSError:
        pass
    return tokens


def read_explicit_kitty_labels() -> tuple[dict[str, set[str]], set[str]]:
    if not KITTY_LABELS_FILE.is_file():
        return {}, set()
    try:
        data = json.loads(KITTY_LABELS_FILE.read_text(encoding="utf-8"))
        by_pid: dict[str, set[str]] = {}
        raw_map = data.get("by_pid")
        if isinstance(raw_map, dict):
            for k, v in raw_map.items():
                if isinstance(v, list):
                    by_pid[str(k)] = {str(x).strip() for x in v if str(x).strip()}
        flat = {str(x).strip() for x in data.get("labels", []) if str(x).strip()}
        return by_pid, flat
    except Exception:
        return {}, set()


def is_labeled_terminal(client: dict[str, Any], labels_by_pid: dict[str, set[str]], flat_labels: set[str]) -> bool:
    title = (client.get("title") or "").strip()
    if not title:
        return False
    pid = str(client.get("pid") or "")
    if pid and pid in labels_by_pid:
        return title in labels_by_pid[pid]
    return title in flat_labels


def is_terminal_client(client: dict[str, Any]) -> bool:
    cls = (client.get("class") or "").strip().lower()
    init_cls = (client.get("initialClass") or "").strip().lower()
    if cls in TERMINAL_CLASSES or init_cls in TERMINAL_CLASSES:
        return True
    if cls.startswith("popup-") or init_cls.startswith("popup-"):
        return True
    return False


def truncate_text(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def format_terminal_title(raw_title: str) -> str:
    title = raw_title.strip()
    if not title or title.lower() in {"kitty", "zsh", "bash"}:
        return "Shell"
    # Shorten long filesystem paths to their tail directory while keeping commands/labels intact.
    if title.startswith(("/", "~/", "..")) and " " not in title:
        tail = title.rstrip("/").rsplit("/", 1)[-1]
        return tail or title
    return title


def format_app_name(client: dict[str, Any]) -> str:
    cls = (client.get("class") or "").strip()
    init_cls = (client.get("initialClass") or "").strip()
    for candidate in (cls, init_cls):
        low = candidate.lower()
        if low in APP_NAME_MAP:
            return APP_NAME_MAP[low]
        if low.startswith("libreoffice-"):
            return "LibreOffice"
        if low.startswith("jetbrains-"):
            return candidate.split("-", 1)[1].title()

    raw = cls or init_cls or (client.get("initialTitle") or "").strip() or (client.get("title") or "").strip()
    if not raw:
        return "App"
    # Clean reverse-DNS IDs like org.gnome.Calculator -> Calculator.
    if "." in raw and " " not in raw:
        raw = raw.rsplit(".", 1)[-1]
    raw = re.sub(r"[-_]+", " ", raw).strip()
    if raw.islower():
        raw = raw.title()
    return raw


def build_css(tokens: dict[str, str]) -> str:
    return f"""
window,
.hud-root {{
    background-color: transparent;
}}

.hud-card {{
    background-color: #050507;
    border: 1px solid {tokens['outline']};
    border-radius: 14px;
    padding: 12px 16px;
    color: {tokens['on_surface']};
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", "Radio Canada Big", sans-serif;
}}

.hud-header {{
    padding-bottom: 8px;
    margin-bottom: 8px;
    border-bottom: 1px solid #1d1f27;
}}

.hud-title {{
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 1px;
    color: {tokens['on_surface_variant']};
}}

.ws-section {{
    margin-bottom: 8px;
    padding: 3px 10px;
    border-left: 2px solid #1f222b;
}}

.ws-section.ws-active {{
    background-color: #181b24;
    border-radius: 8px;
    padding: 6px 10px;
    border-left: 2px solid {tokens['primary']};
}}

.ws-section.ws-last {{
    margin-bottom: 0px;
}}

.ws-header {{
    margin-bottom: 4px;
}}

.ws-badge {{
    background-color: #161820;
    color: {tokens['on_surface']};
    font-size: 11px;
    font-weight: 800;
    border-radius: 6px;
    padding: 1px 7px;
}}

.ws-badge.ws-badge-active {{
    background-color: {tokens['primary']};
    color: {tokens['on_primary']};
}}

.ws-badge.ws-badge-special {{
    background-color: #1a1624;
    color: {tokens['tertiary']};
}}

.ws-badge.ws-badge-special-active {{
    background-color: {tokens['tertiary']};
    color: {tokens['on_primary']};
}}

.ws-now {{
    font-size: 9px;
    font-weight: 800;
    color: {tokens['primary']};
    letter-spacing: 0.6px;
}}

.ws-now.ws-now-muted {{
    color: {tokens['on_surface_variant']};
}}

.ws-divider {{
    margin: 6px 0 8px 0;
    border-top: 1px solid #1d1f27;
}}

.app-row {{
    padding: 2px 0px;
}}

.app-icon {{
    margin-right: 8px;
}}

.app-name {{
    font-size: 12px;
    font-weight: 500;
    color: #d6d9e2;
}}

.app-name.name-focused {{
    font-weight: 700;
    color: #ffffff;
}}

.app-name.name-labeled {{
    font-weight: 600;
    color: #f4f6fb;
}}

.term-tag {{
    font-size: 10px;
    font-weight: 600;
    color: {tokens['on_surface_variant']};
    margin-left: 4px;
}}

.term-tag.tag-labeled {{
    color: {tokens['primary']};
}}

.empty-label {{
    font-size: 12px;
    color: {tokens['on_surface_variant']};
    padding: 4px 2px;
}}
"""


class IconResolver:
    """Resolve and cache HiDPI SVG app logos from Colloid / system icon themes & desktop entries."""

    def __init__(self) -> None:
        self.themes: list[Gtk.IconTheme] = []
        for theme_name in ("Colloid-Dark", "Colloid"):
            t = Gtk.IconTheme.new()
            t.set_custom_theme(theme_name)
            self.themes.append(t)
        default_t = Gtk.IconTheme.get_default()
        if default_t is not None:
            self.themes.append(default_t)

        self.desktop_icons: dict[str, str] = {}
        try:
            for info in Gio.AppInfo.get_all():
                icon = info.get_icon()
                icon_str = icon.to_string() if icon else ""
                if not icon_str:
                    continue
                for raw_key in (info.get_id() or "", info.get_name() or ""):
                    k = raw_key.removesuffix(".desktop").strip().lower()
                    if k and k not in self.desktop_icons:
                        self.desktop_icons[k] = icon_str
        except Exception:
            pass

        self._surface_cache: dict[tuple[str, int], Any] = {}

    def _load_surface(self, icon_name: str, scale: int) -> Any:
        key = (icon_name, scale)
        if key in self._surface_cache:
            return self._surface_cache[key]

        pixbuf = None
        if os.path.isabs(icon_name) and os.path.isfile(icon_name):
            try:
                px = ICON_SIZE * scale
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(icon_name, px, px, True)
            except Exception:
                pixbuf = None
        else:
            flags = Gtk.IconLookupFlags.FORCE_SVG | Gtk.IconLookupFlags.FORCE_SIZE
            for theme in self.themes:
                try:
                    info = theme.lookup_icon_for_scale(icon_name, ICON_SIZE, scale, flags)
                    if info is not None:
                        pixbuf = info.load_icon()
                        break
                except Exception:
                    continue

        surface = None
        if pixbuf is not None:
            target_px = ICON_SIZE * scale
            if pixbuf.get_width() != target_px or pixbuf.get_height() != target_px:
                pixbuf = pixbuf.scale_simple(target_px, target_px, GdkPixbuf.InterpType.BILINEAR)
            if pixbuf is not None:
                surface = Gdk.cairo_surface_create_from_pixbuf(pixbuf, scale, None)

        self._surface_cache[key] = surface
        return surface

    def icon_for_client(self, client: dict[str, Any], is_terminal: bool, scale: int) -> Gtk.Image:
        candidates: list[str] = []
        if is_terminal:
            candidates.extend(TERMINAL_ICON_CANDIDATES)
        else:
            cls = (client.get("class") or "").strip()
            init_cls = (client.get("initialClass") or "").strip()
            for raw in (cls, init_cls):
                low = raw.lower()
                if not low:
                    continue
                if low in APP_ICON_MAP:
                    candidates.extend(APP_ICON_MAP[low])
                if low.startswith("libreoffice-"):
                    candidates.append(low)
                if low in self.desktop_icons:
                    candidates.append(self.desktop_icons[low])
                slug = re.sub(r"\s+", "-", low)
                if slug in self.desktop_icons:
                    candidates.append(self.desktop_icons[slug])
                candidates.extend([raw, low, slug])
                if "." in raw:
                    tail = raw.rsplit(".", 1)[-1]
                    candidates.extend([tail, tail.lower()])
        candidates.extend(FALLBACK_APP_ICONS)

        seen: set[str] = set()
        for name in candidates:
            if not name or name in seen:
                continue
            seen.add(name)
            surf = self._load_surface(name, scale)
            if surf is not None:
                img = Gtk.Image.new_from_surface(surf)
                img.set_valign(Gtk.Align.CENTER)
                img.get_style_context().add_class("app-icon")
                return img

        img = Gtk.Image.new_from_icon_name("application-x-executable", Gtk.IconSize.MENU)
        img.set_valign(Gtk.Align.CENTER)
        img.get_style_context().add_class("app-icon")
        return img


class WorkspaceHUD:
    def __init__(self) -> None:
        self.icons = IconResolver()
        self.win = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
        self.win.set_decorated(False)
        self.win.set_resizable(False)
        self.win.set_app_paintable(True)
        self.win.get_style_context().add_class("hud-root")

        screen = self.win.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None and screen.is_composited():
            self.win.set_visual(visual)

        GtkLayerShell.init_for_window(self.win)
        GtkLayerShell.set_namespace(self.win, "workspace-hud")
        GtkLayerShell.set_layer(self.win, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self.win, GtkLayerShell.KeyboardMode.NONE)
        GtkLayerShell.set_anchor(self.win, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_anchor(self.win, GtkLayerShell.Edge.LEFT, True)
        GtkLayerShell.set_margin(self.win, GtkLayerShell.Edge.TOP, 12)
        GtkLayerShell.set_margin(self.win, GtkLayerShell.Edge.LEFT, 12)

        self.css_provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(
            screen,
            self.css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )
        self._css_mtime: float = -1.0
        self._tokens: dict[str, str] = dict(DEFAULT_TOKENS)
        self._reload_theme_css(force=True)

        self.card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.card.get_style_context().add_class("hud-card")
        self.win.add(self.card)

        # Navigation state while HUD is held open (numbered workspaces only; special workspaces skipped).
        self._normal_ws_names: list[str] = []
        self._normal_ws_widgets: list[tuple[Gtk.Box, Gtk.Label, Gtk.Label, bool]] = []
        self._selected_idx: int | None = None
        self._navigated: bool = False
        self._active_special_short: str = ""
        self._visible: bool = False

    def _reload_theme_css(self, force: bool = False) -> None:
        try:
            mtime = THEME_CSS_PATH.stat().st_mtime
        except OSError:
            mtime = 0.0
        if not force and mtime == self._css_mtime:
            return
        self._css_mtime = mtime
        self._tokens = parse_theme_tokens()
        self.css_provider.load_from_data(build_css(self._tokens).encode("utf-8"))

    def _bind_focused_monitor(self, monitors: list[dict[str, Any]]) -> dict[str, Any] | None:
        focused = next((m for m in monitors if m.get("focused")), monitors[0] if monitors else None)
        if not focused:
            return None
        display = Gdk.Display.get_default()
        if display is None:
            return focused
        mx = int(focused.get("x", 0))
        my = int(focused.get("y", 0))
        chosen = None
        for idx in range(display.get_n_monitors()):
            gmon = display.get_monitor(idx)
            geom = gmon.get_geometry()
            if geom.x == mx and geom.y == my:
                chosen = gmon
                break
        if chosen is None and display.get_n_monitors() > 0:
            chosen = display.get_monitor(0)
        if chosen is not None:
            GtkLayerShell.set_monitor(self.win, chosen)
        return focused

    def _clear_card(self) -> None:
        for child in list(self.card.get_children()):
            self.card.remove(child)
            child.destroy()

    def _make_label(self, text: str, classes: list[str], ellipsize: bool = False, max_chars: int = 32) -> Gtk.Label:
        lbl = Gtk.Label(label=text)
        lbl.set_xalign(0.0)
        if ellipsize:
            lbl.set_ellipsize(Pango.EllipsizeMode.END)
            lbl.set_max_width_chars(max_chars)
        ctx = lbl.get_style_context()
        for cls in classes:
            ctx.add_class(cls)
        return lbl

    def _rebuild_content(self) -> None:
        self._reload_theme_css()
        self._clear_card()
        self._normal_ws_names = []
        self._normal_ws_widgets = []
        self._selected_idx = None
        self._navigated = False
        self._active_special_short = ""

        try:
            clients = hypr_ipc_json("j/clients") or []
            monitors = hypr_ipc_json("j/monitors") or []
            active_ws = hypr_ipc_json("j/activeworkspace") or {}
        except Exception:
            self.card.pack_start(self._make_label("Hyprland IPC unavailable", ["empty-label"]), False, False, 0)
            return

        focused_mon = self._bind_focused_monitor(monitors)
        active_normal_name = str(active_ws.get("name") or "")
        active_special_name = ""
        if focused_mon:
            sp = focused_mon.get("specialWorkspace") or {}
            active_special_name = str(sp.get("name") or "")
        if active_special_name.startswith("special:"):
            self._active_special_short = active_special_name.removeprefix("special:")

        focused_addr = ""
        try:
            active_win = hypr_ipc_json("j/activewindow") or {}
            focused_addr = str(active_win.get("address") or "")
        except Exception:
            pass

        labels_by_pid, flat_labels = read_explicit_kitty_labels()

        normal_groups: dict[int, tuple[str, list[dict[str, Any]]]] = {}
        special_groups: dict[str, list[dict[str, Any]]] = {}

        for client in clients:
            if not client.get("mapped", True):
                continue
            # Hide unlabeled terminals to keep the HUD noise-free.
            if is_terminal_client(client) and not is_labeled_terminal(client, labels_by_pid, flat_labels):
                continue
            ws = client.get("workspace") or {}
            ws_name = str(ws.get("name") or "")
            ws_id = ws.get("id")
            if not ws_name:
                continue

            if ws_name.startswith("special:"):
                # Skip legacy parked special:popup-* workspaces unless explicitly open right now.
                if ws_name.startswith("special:popup-") and ws_name != active_special_name:
                    continue
                special_groups.setdefault(ws_name, []).append(client)
            else:
                try:
                    num_id = int(ws_id) if ws_id is not None else int(ws_name)
                except (TypeError, ValueError):
                    num_id = 999
                normal_groups.setdefault(num_id, (ws_name, []))[1].append(client)

        sorted_normal = sorted(normal_groups.items(), key=lambda kv: kv[0])
        sorted_special = sorted(special_groups.items(), key=lambda kv: kv[0])

        total_ws = len(sorted_normal) + len(sorted_special)

        # Compact top header.
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        header.get_style_context().add_class("hud-header")
        header.pack_start(self._make_label("◈ WORKSPACES", ["hud-title"]), False, False, 0)
        self.card.pack_start(header, False, False, 0)

        if total_ws == 0:
            self.card.pack_start(self._make_label("No active windows", ["empty-label"]), False, False, 0)
            return

        sections: list[tuple[str, bool, bool, list[dict[str, Any]]]] = []
        for _, (ws_name, items) in sorted_normal:
            is_curr = (not active_special_name) and (ws_name == active_normal_name)
            if ws_name == active_normal_name and not active_special_name:
                self._selected_idx = len(self._normal_ws_names)
            self._normal_ws_names.append(ws_name)
            sections.append((ws_name, False, is_curr, items))
        for ws_name, items in sorted_special:
            short = ws_name.removeprefix("special:")
            is_curr = ws_name == active_special_name
            sections.append((short, True, is_curr, items))

        added_special_divider = False
        for idx, (label_text, is_special, is_curr, items) in enumerate(sections):
            if is_special and sorted_normal and not added_special_divider:
                div = Gtk.Box()
                div.get_style_context().add_class("ws-divider")
                self.card.pack_start(div, False, False, 0)
                added_special_divider = True

            sec = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            sec_ctx = sec.get_style_context()
            sec_ctx.add_class("ws-section")
            if is_curr:
                sec_ctx.add_class("ws-active")
            if idx == len(sections) - 1:
                sec_ctx.add_class("ws-last")

            ws_hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            ws_hdr.get_style_context().add_class("ws-header")
            badge_text = f"✦ {label_text}" if is_special else f"{label_text}"
            badge_classes = ["ws-badge"]
            if is_special:
                badge_classes.append("ws-badge-special-active" if is_curr else "ws-badge-special")
            elif is_curr:
                badge_classes.append("ws-badge-active")
            badge_lbl = self._make_label(badge_text, badge_classes)
            ws_hdr.pack_start(badge_lbl, False, False, 0)
            status_lbl = self._make_label("ACTIVE" if is_curr else "", ["ws-now"])
            if is_curr or not is_special:
                ws_hdr.pack_start(status_lbl, False, False, 0)
            if not is_special:
                self._normal_ws_widgets.append((sec, badge_lbl, status_lbl, is_curr))
            sec.pack_start(ws_hdr, False, False, 0)

            # Sort entries cleanly: natural visual top-left order (at[1], at[0]).
            scale = max(1, int(self.win.get_scale_factor() or 2))
            items_sorted = sorted(items, key=lambda c: (c.get("at", [0, 0])[1], c.get("at", [0, 0])[0]))
            for client in items_sorted:
                is_focused = bool(focused_addr and client.get("address") == focused_addr)
                row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
                row.get_style_context().add_class("app-row")

                if is_terminal_client(client):
                    raw_t = (client.get("title") or "").strip()
                    display = truncate_text(raw_t, 22)
                    name_cls = ["app-name", "name-focused" if is_focused else "name-labeled"]
                    tag_color = self._tokens["primary"]

                    row.pack_start(self.icons.icon_for_client(client, True, scale), False, False, 0)
                    lbl = Gtk.Label()
                    lbl.set_xalign(0.0)
                    lbl.set_valign(Gtk.Align.CENTER)
                    lbl.set_markup(
                        f'{GLib.markup_escape_text(display)} '
                        f'<span size="small" weight="semibold" foreground="{tag_color}">(terminal)</span>'
                    )
                    lbl_ctx = lbl.get_style_context()
                    for cls in name_cls:
                        lbl_ctx.add_class(cls)
                    row.pack_start(lbl, False, False, 0)
                else:
                    display = truncate_text(format_app_name(client), 28)
                    name_cls = ["app-name", "name-focused"] if is_focused else ["app-name"]
                    row.pack_start(self.icons.icon_for_client(client, False, scale), False, False, 0)
                    lbl = self._make_label(display, name_cls)
                    lbl.set_valign(Gtk.Align.CENTER)
                    row.pack_start(lbl, False, False, 0)

                sec.pack_start(row, False, False, 0)

            self.card.pack_start(sec, False, False, 0)

    def _apply_selection_styles(self) -> None:
        for i, (sec, badge_lbl, status_lbl, is_curr) in enumerate(self._normal_ws_widgets):
            is_sel = self._selected_idx == i
            sec_ctx = sec.get_style_context()
            badge_ctx = badge_lbl.get_style_context()
            status_ctx = status_lbl.get_style_context()

            if is_sel:
                sec_ctx.add_class("ws-active")
                badge_ctx.add_class("ws-badge-active")
                status_ctx.remove_class("ws-now-muted")
                status_lbl.set_text("ACTIVE" if is_curr else "")
            else:
                sec_ctx.remove_class("ws-active")
                badge_ctx.remove_class("ws-badge-active")
                if is_curr:
                    status_ctx.add_class("ws-now-muted")
                    status_lbl.set_text("ACTIVE")
                else:
                    status_ctx.remove_class("ws-now-muted")
                    status_lbl.set_text("")

    def step_selection(self, delta: int) -> None:
        if not self._visible or not self._normal_ws_names:
            return
        count = len(self._normal_ws_names)
        if self._selected_idx is None:
            self._selected_idx = 0 if delta >= 0 else count - 1
        else:
            self._selected_idx = (self._selected_idx + delta) % count
        self._navigated = True
        self._apply_selection_styles()
        self.win.resize(1, 1)

    def show_hud(self) -> None:
        self._rebuild_content()
        self._visible = True
        self.win.show_all()
        # Shrink/expand dynamically to fit current active workspaces cleanly.
        self.win.resize(1, 1)

    def hide_hud(self, commit: bool = True) -> None:
        target_ws = ""
        special_to_close = ""
        if commit and self._visible and self._navigated and self._selected_idx is not None:
            if 0 <= self._selected_idx < len(self._normal_ws_names):
                target_ws = self._normal_ws_names[self._selected_idx]
                special_to_close = self._active_special_short

        self._visible = False
        self._navigated = False
        self.win.hide()

        if target_ws:
            try:
                if special_to_close:
                    escaped_sp = special_to_close.replace("\\", "\\\\").replace('"', '\\"')
                    hypr_ipc_raw(f'dispatch hl.dsp.workspace.toggle_special("{escaped_sp}")')
                escaped_ws = target_ws.replace("\\", "\\\\").replace('"', '\\"')
                hypr_ipc_raw(f'dispatch hl.dsp.focus({{ workspace = "{escaped_ws}" }})')
            except Exception:
                pass


def acquire_single_instance() -> Any:
    lock_fh = open(LOCK_FILE, "w", encoding="utf-8")
    try:
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        # Another instance is already running.
        sys.exit(0)
    PID_FILE.write_text(f"{os.getpid()}\n", encoding="utf-8")
    return lock_fh


def main() -> int:
    lock_fh = acquire_single_instance()
    hud = WorkspaceHUD()

    # Control FIFO opened O_RDWR|O_NONBLOCK: zero-fork bash `printf s > fifo` wakes Gtk.main() in <1ms.
    try:
        FIFO_FILE.unlink(missing_ok=True)
    except OSError:
        pass
    os.mkfifo(FIFO_FILE, 0o600)
    fifo_fd = os.open(FIFO_FILE, os.O_RDWR | os.O_NONBLOCK | os.O_CLOEXEC)

    def on_fifo_readable(_fd: int, _cond: int) -> bool:
        try:
            data = os.read(fifo_fd, 256)
        except OSError:
            return True
        if not data:
            return True
        if b"q" in data:
            Gtk.main_quit()
            return False
        for byte in data:
            if byte == ord("s"):
                hud.show_hud()
            elif byte == ord("n"):
                hud.step_selection(1)
            elif byte == ord("p"):
                hud.step_selection(-1)
            elif byte == ord("h"):
                hud.hide_hud(commit=True)
            elif byte == ord("x"):
                hud.hide_hud(commit=False)
        return True

    GLib.io_add_watch(fifo_fd, GLib.IO_IN, on_fifo_readable)

    if "--show" in sys.argv[1:]:
        GLib.idle_add(lambda: (hud.show_hud(), False)[1])

    try:
        Gtk.main()
    finally:
        try:
            os.close(fifo_fd)
        except OSError:
            pass
        for path in (FIFO_FILE, PID_FILE):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
        lock_fh.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
