#!/usr/bin/env python3
"""Apply a curated color palette across Hyprland, Hyprlock, Waybar, Rofi, GTK, SwayNC, and Kitty."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

THEME_DIR = Path(__file__).resolve().parent
PALETTES_FILE = THEME_DIR / "palettes.json"
HOME = Path.home()
CONFIG_HOME = Path(os.environ.get("XDG_CONFIG_HOME") or (HOME / ".config"))
STATE_HOME = Path(os.environ.get("XDG_STATE_HOME") or (HOME / ".local/state"))


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    h = value.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    r, g, b = (max(0, min(255, int(round(c)))) for c in rgb)
    return f"#{r:02x}{g:02x}{b:02x}"


def blend(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return rgb_to_hex((r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t))


def relative_luminance(value: str) -> float:
    r, g, b = (c / 255.0 for c in hex_to_rgb(value))
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_text(bg_hex: str, dark_fg: str, light_fg: str) -> str:
    return dark_fg if relative_luminance(bg_hex) > 0.36 else light_fg


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def build_tokens(theme: dict) -> dict[str, str]:
    is_dark = theme["mode"] == "dark"
    bg = theme["background"]
    surface = theme["surface"]
    surface_high = theme["surface_high"]
    surface_highest = theme["surface_highest"]
    fg = theme["foreground"]
    fg_muted = theme["foreground_muted"]
    border = theme["border"]
    primary = theme["primary"]
    secondary = theme["secondary"]
    tertiary = theme["tertiary"]
    error = theme["error"]

    dark_ink = surface if is_dark else fg
    light_ink = fg if is_dark else "#ffffff"

    on_primary = contrast_text(primary, dark_ink, light_ink)
    on_secondary = contrast_text(secondary, dark_ink, light_ink)
    on_tertiary = contrast_text(tertiary, dark_ink, light_ink)
    on_error = contrast_text(error, dark_ink, light_ink)

    primary_container = blend(bg, primary, 0.28 if is_dark else 0.18)
    secondary_container = blend(bg, secondary, 0.26 if is_dark else 0.18)
    tertiary_container = blend(bg, tertiary, 0.26 if is_dark else 0.18)
    error_container = blend(bg, error, 0.30 if is_dark else 0.18)

    on_primary_container = fg if is_dark else blend(primary, fg, 0.45)
    on_secondary_container = fg if is_dark else blend(secondary, fg, 0.45)
    on_tertiary_container = fg if is_dark else blend(tertiary, fg, 0.45)
    on_error_container = fg if is_dark else blend(error, fg, 0.45)

    surface_lowest = blend(surface, "#000000", 0.22) if is_dark else "#ffffff"
    surface_low = surface
    surface_container = blend(bg, surface_high, 0.45)
    surface_bright = blend(surface_highest, fg, 0.12) if is_dark else bg
    outline_variant = blend(border, bg, 0.42)

    primary_fixed = blend(primary, "#ffffff", 0.28) if is_dark else primary
    primary_fixed_dim = primary
    secondary_fixed = blend(secondary, "#ffffff", 0.25) if is_dark else secondary
    tertiary_fixed = blend(tertiary, "#ffffff", 0.25) if is_dark else tertiary

    return {
        "background": bg,
        "error": error,
        "error_container": error_container,
        "inverse_on_surface": bg,
        "inverse_primary": primary_container,
        "inverse_surface": fg,
        "on_background": fg,
        "on_error": on_error,
        "on_error_container": on_error_container,
        "on_primary": on_primary,
        "on_primary_container": on_primary_container,
        "on_primary_fixed": on_primary,
        "on_primary_fixed_variant": primary_container,
        "on_secondary": on_secondary,
        "on_secondary_container": on_secondary_container,
        "on_secondary_fixed": on_secondary,
        "on_secondary_fixed_variant": secondary_container,
        "on_surface": fg,
        "on_surface_variant": fg_muted,
        "on_tertiary": on_tertiary,
        "on_tertiary_container": on_tertiary_container,
        "on_tertiary_fixed": on_tertiary,
        "on_tertiary_fixed_variant": tertiary_container,
        "outline": border,
        "outline_variant": outline_variant,
        "primary": primary,
        "primary_container": primary_container,
        "primary_fixed": primary_fixed,
        "primary_fixed_dim": primary_fixed_dim,
        "scrim": "#000000",
        "secondary": secondary,
        "secondary_container": secondary_container,
        "secondary_fixed": secondary_fixed,
        "secondary_fixed_dim": secondary,
        "shadow": "#000000",
        "source_color": primary,
        "surface": surface,
        "surface_bright": surface_bright,
        "surface_container": surface_container,
        "surface_container_high": surface_high,
        "surface_container_highest": surface_highest,
        "surface_container_low": surface_low,
        "surface_container_lowest": surface_lowest,
        "surface_dim": surface,
        "surface_tint": primary,
        "surface_variant": surface_highest,
        "tertiary": tertiary,
        "tertiary_container": tertiary_container,
        "tertiary_fixed": tertiary_fixed,
        "tertiary_fixed_dim": tertiary,
    }


def write_hypr_lua(theme: dict, tokens: dict[str, str]) -> None:
    lines = [f"-- Generated by themeset ({theme['name']}).", "return {"]
    for key in sorted(tokens):
        hex_stripped = tokens[key].lstrip("#")
        lines.append(f'    ["{key}"] = "rgba({hex_stripped}ff)",')
    lines.append("}")
    lines.append("")
    atomic_write(CONFIG_HOME / "hypr/colors.lua", "\n".join(lines))


def write_hypr_conf(theme: dict, tokens: dict[str, str]) -> None:
    lines = [f"# Generated by themeset ({theme['name']})."]
    for key in sorted(tokens):
        hex_stripped = tokens[key].lstrip("#")
        lines.append(f"${key} = rgba({hex_stripped}ff)")
    lines.append("")
    atomic_write(CONFIG_HOME / "hypr/colors.conf", "\n".join(lines))


def write_waybar_css(theme: dict, tokens: dict[str, str]) -> None:
    lines = [f"/* Generated by themeset ({theme['name']}) */"]
    for key in sorted(tokens):
        lines.append(f"@define-color {key} {tokens[key]};")
    lines.append("")
    atomic_write(CONFIG_HOME / "waybar/colors.css", "\n".join(lines))


def write_rofi_rasi(theme: dict, tokens: dict[str, str]) -> None:
    content = f"""/*
 * Rofi Colors – {theme['name']}
 * Generated by themeset
 */

* {{
    bg0: {tokens['background']};
    bg1: {tokens['surface']};
    bg2: {tokens['surface_container_high']};
    bg3: {tokens['surface_container_highest']};

    fg0: {tokens['on_background']};
    fg1: {tokens['on_surface']};
    fg2: {tokens['on_surface_variant']};
    fg3: {tokens['outline_variant']};

    accent: {tokens['primary']};
    accent-fg: {tokens['on_primary']};
    accent-alt: {tokens['primary_container']};

    secondary: {tokens['secondary']};
    tertiary: {tokens['tertiary']};

    active: {tokens['primary']};
    active-fg: {tokens['on_primary']};
    urgent: {tokens['error']};
    urgent-fg: {tokens['on_error']};
    warning: {tokens['error_container']};
    success: {tokens['tertiary']};
    info: {tokens['secondary']};

    hover-bg: {tokens['surface_container_high']};
    hover-fg: {tokens['on_surface']};
    selected-bg: {tokens['primary_container']};
    selected-fg: {tokens['on_primary_container']};
    disabled-bg: {tokens['surface_container_lowest']};
    disabled-fg: {tokens['outline_variant']};

    border: {tokens['outline']};
    border-focus: {tokens['primary']};
    border-active: {tokens['secondary']};
    border-urgent: {tokens['error']};

    highlight: {tokens['tertiary_fixed_dim']};
    shadow: {tokens['shadow']};
    selection-outline: {tokens['primary']};
}}
"""
    atomic_write(CONFIG_HOME / "rofi/colors.rasi", content)


def write_gtk_css(theme: dict, tokens: dict[str, str]) -> None:
    lines = [f"/* Generated by themeset ({theme['name']}) */"]
    for key in sorted(tokens):
        lines.append(f"@define-color {key} {tokens[key]};")

    # Map curated palette onto adw-gtk3 / Libadwaita named colors.
    lines.extend([
        "",
        f"@define-color accent_bg_color {tokens['primary']};",
        f"@define-color accent_fg_color {tokens['on_primary']};",
        f"@define-color accent_color {tokens['primary']};",
        f"@define-color destructive_bg_color {tokens['error']};",
        f"@define-color destructive_fg_color {tokens['on_error']};",
        f"@define-color destructive_color {tokens['error']};",
        f"@define-color success_bg_color {theme['success']};",
        f"@define-color success_color {theme['success']};",
        f"@define-color warning_bg_color {theme['warning']};",
        f"@define-color warning_color {theme['warning']};",
        f"@define-color window_bg_color {tokens['background']};",
        f"@define-color window_fg_color {tokens['on_background']};",
        f"@define-color view_bg_color {tokens['surface']};",
        f"@define-color view_fg_color {tokens['on_surface']};",
        f"@define-color headerbar_bg_color {tokens['surface_container']};",
        f"@define-color headerbar_fg_color {tokens['on_surface']};",
        f"@define-color headerbar_border_color {tokens['outline_variant']};",
        f"@define-color sidebar_bg_color {tokens['surface_container_low']};",
        f"@define-color sidebar_fg_color {tokens['on_surface']};",
        f"@define-color sidebar_backdrop_color {tokens['surface']};",
        f"@define-color card_bg_color {tokens['surface_container_high']};",
        f"@define-color card_fg_color {tokens['on_surface']};",
        f"@define-color dialog_bg_color {tokens['surface_container_high']};",
        f"@define-color dialog_fg_color {tokens['on_surface']};",
        f"@define-color popover_bg_color {tokens['surface_container_high']};",
        f"@define-color popover_fg_color {tokens['on_surface']};",
        "",
    ])
    css = "\n".join(lines)
    atomic_write(CONFIG_HOME / "gtk-3.0/colors.css", css)
    atomic_write(CONFIG_HOME / "gtk-4.0/colors.css", css)

    gtk_theme = "adw-gtk3" if theme["mode"] == "light" else "adw-gtk3-dark"
    prefer_dark = "0" if theme["mode"] == "light" else "1"
    for rel in ("gtk-3.0/settings.ini", "gtk-4.0/settings.ini"):
        ini_path = CONFIG_HOME / rel
        if not ini_path.is_file():
            continue
        out_lines = []
        seen_theme = False
        seen_dark = False
        for line in ini_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("gtk-theme-name="):
                out_lines.append(f"gtk-theme-name={gtk_theme}")
                seen_theme = True
            elif line.startswith("gtk-application-prefer-dark-theme="):
                out_lines.append(f"gtk-application-prefer-dark-theme={prefer_dark}")
                seen_dark = True
            else:
                out_lines.append(line)
        if not seen_theme:
            out_lines.append(f"gtk-theme-name={gtk_theme}")
        if not seen_dark:
            out_lines.append(f"gtk-application-prefer-dark-theme={prefer_dark}")
        atomic_write(ini_path, "\n".join(out_lines) + "\n")


def write_swaync_css(theme: dict, tokens: dict[str, str]) -> bool:
    swaync_dir = CONFIG_HOME / "swaync"
    style_path = swaync_dir / "style.css"
    style_created = not style_path.exists()

    bg_r, bg_g, bg_b = hex_to_rgb(tokens["background"])
    surf_r, surf_g, surf_b = hex_to_rgb(tokens["surface_container"])
    hi_r, hi_g, hi_b = hex_to_rgb(tokens["surface_container_high"])
    pri_r, pri_g, pri_b = hex_to_rgb(tokens["primary"])
    fg_r, fg_g, fg_b = hex_to_rgb(tokens["on_surface"])
    mut_r, mut_g, mut_b = hex_to_rgb(tokens["on_surface_variant"])
    brd_r, brd_g, brd_b = hex_to_rgb(tokens["outline"])

    colors_css = f"""/* Generated by themeset ({theme['name']}) */
:root {{
  --cc-bg: rgba({bg_r}, {bg_g}, {bg_b}, 0.88);
  --noti-border-color: rgba({brd_r}, {brd_g}, {brd_b}, 0.55);
  --noti-bg: {surf_r}, {surf_g}, {surf_b};
  --noti-bg-alpha: 0.92;
  --noti-bg-darker: rgb({bg_r}, {bg_g}, {bg_b});
  --noti-bg-hover: rgb({hi_r}, {hi_g}, {hi_b});
  --noti-bg-focus: rgba({pri_r}, {pri_g}, {pri_b}, 0.25);
  --noti-close-bg: rgba({hi_r}, {hi_g}, {hi_b}, 0.85);
  --noti-close-bg-hover: rgb({pri_r}, {pri_g}, {pri_b});
  --text-color: rgb({fg_r}, {fg_g}, {fg_b});
  --text-color-disabled: rgb({mut_r}, {mut_g}, {mut_b});
  --bg-selected: rgb({pri_r}, {pri_g}, {pri_b});
}}

@define-color cc-bg rgba({bg_r}, {bg_g}, {bg_b}, 0.88);
@define-color noti-border-color rgba({brd_r}, {brd_g}, {brd_b}, 0.55);
@define-color noti-bg rgba({surf_r}, {surf_g}, {surf_b}, 0.92);
@define-color noti-bg-opaque rgb({surf_r}, {surf_g}, {surf_b});
@define-color noti-bg-darker rgb({bg_r}, {bg_g}, {bg_b});
@define-color noti-bg-hover rgb({hi_r}, {hi_g}, {hi_b});
@define-color noti-bg-hover-opaque rgb({hi_r}, {hi_g}, {hi_b});
@define-color noti-bg-focus rgba({pri_r}, {pri_g}, {pri_b}, 0.25);
@define-color noti-close-bg rgba({hi_r}, {hi_g}, {hi_b}, 0.85);
@define-color text-color rgb({fg_r}, {fg_g}, {fg_b});
@define-color text-color-disabled rgb({mut_r}, {mut_g}, {mut_b});
@define-color bg-selected rgb({pri_r}, {pri_g}, {pri_b});
"""
    atomic_write(swaync_dir / "colors.css", colors_css)

    if style_created:
        atomic_write(style_path, '@import "colors.css";\n')
    return style_created


def write_kitty_tab_colors(theme: dict, tokens: dict[str, str]) -> None:
    content = f"""# Generated by themeset ({theme['name']}).
tab_bar_background {tokens['background']}
active_tab_background {tokens['primary']}
active_tab_foreground {tokens['on_primary']}
active_tab_font_style bold
inactive_tab_background {tokens['surface_container_high']}
inactive_tab_foreground {tokens['on_surface_variant']}
inactive_tab_font_style normal
"""
    atomic_write(CONFIG_HOME / "kitty/tab-colors.conf", content)


def write_pywal_theme(theme: dict) -> Path:
    mode_dir = "light" if theme["mode"] == "light" else "dark"
    out_path = CONFIG_HOME / "wal/colorschemes" / mode_dir / f"{theme['id']}.json"
    colors = {f"color{i}": color for i, color in enumerate(theme["ansi"])}
    payload = {
        "special": {
            "background": theme["background"],
            "foreground": theme["foreground"],
            "cursor": theme["primary"],
        },
        "colors": colors,
    }
    atomic_write(out_path, json.dumps(payload, indent=2) + "\n")
    return out_path


def run_quiet(cmd: list[str]) -> bool:
    if not shutil.which(cmd[0]):
        return True
    proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, check=False)
    if proc.returncode != 0 and proc.stderr:
        print(f"[warn] {' '.join(cmd)}: {proc.stderr.strip()}", file=sys.stderr)
    return proc.returncode == 0


def reload_components(theme: dict, pywal_json: Path, swaync_style_created: bool) -> bool:
    ok = True

    # 1. Pywal: export ~/.cache/wal/* and push live OSC sequences to open terminals.
    wal_cmd = ["wal", "--theme", str(pywal_json), "-n", "-t", "-e", "-q"]
    if theme["mode"] == "light":
        wal_cmd.append("-l")
    ok = run_quiet(wal_cmd) and ok

    # 2. Reload Kitty config (including hidden --single-instance server).
    if shutil.which("pkill"):
        subprocess.run(["pkill", "-SIGUSR1", "-x", "kitty"], check=False)

    # 3. Reload Hyprland config-only so colors.lua takes effect without rerunning autostart.
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") and shutil.which("hyprctl"):
        ok = run_quiet(["hyprctl", "reload", "config-only"]) and ok

    # 4. Reload Waybar CSS live.
    if shutil.which("pkill"):
        subprocess.run(["pkill", "-SIGUSR2", "-x", "waybar"], check=False)

    # 5. Reload SwayNC CSS (or restart via Hyprland if ~/.config/swaync/style.css was newly created).
    if shutil.which("pgrep") and subprocess.run(["pgrep", "-x", "swaync"], stdout=subprocess.DEVNULL, check=False).returncode == 0:
        if swaync_style_created:
            subprocess.run(["pkill", "-x", "swaync"], check=False)
            for _ in range(20):
                if subprocess.run(["pgrep", "-x", "swaync"], stdout=subprocess.DEVNULL, check=False).returncode != 0:
                    break
                import time
                time.sleep(0.05)
            if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") and shutil.which("hyprctl"):
                run_quiet(["hyprctl", "dispatch", 'hl.dsp.exec_cmd("swaync")'])
        elif shutil.which("swaync-client"):
            run_quiet(["swaync-client", "-rs"])

    # 6. Update GTK theme & color-scheme preference.
    if shutil.which("gsettings"):
        gtk_theme = "adw-gtk3" if theme["mode"] == "light" else "adw-gtk3-dark"
        color_scheme = "prefer-light" if theme["mode"] == "light" else "prefer-dark"
        run_quiet(["gsettings", "set", "org.gnome.desktop.interface", "gtk-theme", gtk_theme])
        run_quiet(["gsettings", "set", "org.gnome.desktop.interface", "color-scheme", color_scheme])

    # 7. Reload mako only if mako is running.
    mako_updater = CONFIG_HOME / "mako/update-colors.sh"
    if (
        mako_updater.is_file()
        and shutil.which("pgrep")
        and subprocess.run(["pgrep", "-x", "mako"], stdout=subprocess.DEVNULL, check=False).returncode == 0
    ):
        run_quiet(["bash", str(mako_updater)])

    return ok


def find_theme(themes: list[dict], query: str) -> dict | None:
    q = query.strip().lower()
    for theme in themes:
        if theme["id"].lower() == q or theme["name"].lower() == q:
            return theme
    return None


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply-theme.py <theme-id-or-name>", file=sys.stderr)
        return 2

    themes = json.loads(PALETTES_FILE.read_text(encoding="utf-8"))
    theme = find_theme(themes, sys.argv[1])
    if not theme:
        print(f"Theme tidak ditemukan: {sys.argv[1]}", file=sys.stderr)
        return 1

    tokens = build_tokens(theme)
    write_hypr_lua(theme, tokens)
    write_hypr_conf(theme, tokens)
    write_waybar_css(theme, tokens)
    write_rofi_rasi(theme, tokens)
    write_gtk_css(theme, tokens)
    write_kitty_tab_colors(theme, tokens)
    swaync_created = write_swaync_css(theme, tokens)
    pywal_json = write_pywal_theme(theme)

    state_dir = STATE_HOME / "themeset"
    atomic_write(state_dir / "current", theme["id"] + "\n")

    ok = reload_components(theme, pywal_json, swaync_created)
    print(f"Applied theme: {theme['name']} ({theme['id']})")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
