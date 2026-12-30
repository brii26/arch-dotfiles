#!/usr/bin/env python3
"""Generate crisp 3:2 color palette preview cards for the Rofi theme picker."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

THEME_DIR = Path(__file__).resolve().parent
PALETTES_FILE = THEME_DIR / "palettes.json"
PREVIEWS_DIR = THEME_DIR / "previews"
WIDTH = 480
HEIGHT = 320


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    h = value.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def relative_luminance(value: str) -> float:
    r, g, b = (c / 255.0 for c in hex_to_rgb(value))
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_on(bg_hex: str, dark: str = "#111111", light: str = "#ffffff") -> str:
    return dark if relative_luminance(bg_hex) > 0.38 else light


def pick_swatches(theme: dict) -> list[str]:
    ansi = theme["ansi"]
    is_dark = theme["mode"] == "dark"
    red = ansi[9] if is_dark else ansi[1]
    yellow = ansi[3] if theme["id"] == "synthwave-84" else (ansi[11] if is_dark else ansi[3])
    green = ansi[10] if is_dark else ansi[2]
    cyan = ansi[14] if is_dark else ansi[6]
    blue = ansi[12] if is_dark else ansi[4]
    magenta = ansi[13] if is_dark else ansi[5]

    ordered = [
        theme["surface_high"],
        theme["primary"],
        red,
        yellow,
        green,
        cyan,
        blue,
        magenta,
        theme["secondary"],
        theme["tertiary"],
        theme["foreground"],
    ]

    # Deduplicate near-identical colors while preserving order, keeping surface_high first and foreground last.
    result = [theme["surface_high"]]
    for color in ordered[1:-1]:
        if all(color.lower() != existing.lower() for existing in result):
            result.append(color)
        if len(result) == 7:
            break
    while len(result) < 7:
        result.append(theme["secondary"])
    result.append(theme["foreground"])
    return result


def render_svg(theme: dict) -> str:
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
    err = theme["error"]
    warn = theme["warning"]
    ok = theme["success"]
    on_primary = contrast_on(primary)
    swatches = pick_swatches(theme)

    # 8 rounded swatch tiles across the bottom: x=22..458 (total width 436)
    gap = 10
    swatch_w = (436 - gap * 7) / 8  # 45.75
    swatch_y = 220
    swatch_h = 74
    swatch_rects = []
    for idx, color in enumerate(swatches):
        x = 22 + idx * (swatch_w + gap)
        stroke = border if idx == 0 else "none"
        stroke_w = "1.5" if idx == 0 else "0"
        swatch_rects.append(
            f'  <rect x="{x:.2f}" y="{swatch_y}" width="{swatch_w:.2f}" height="{swatch_h}" '
            f'rx="11" fill="{color}" stroke="{stroke}" stroke-width="{stroke_w}"/>'
        )
    swatch_markup = "\n".join(swatch_rects)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">
  <!-- Card base -->
  <rect x="2" y="2" width="{WIDTH - 4}" height="{HEIGHT - 4}" rx="22" fill="{bg}" stroke="{border}" stroke-width="3"/>

  <!-- Mini Waybar mockup -->
  <rect x="22" y="20" width="96" height="24" rx="12" fill="{surface}" stroke="{surface_highest}" stroke-width="1.2"/>
  <rect x="34" y="28" width="32" height="8" rx="4" fill="{fg_muted}"/>
  <rect x="74" y="28" width="32" height="8" rx="4" fill="{secondary}"/>

  <rect x="166" y="20" width="148" height="24" rx="12" fill="{surface}" stroke="{surface_highest}" stroke-width="1.2"/>
  <circle cx="192" cy="32" r="4.5" fill="{surface_highest}"/>
  <rect x="206" y="27.5" width="28" height="9" rx="4.5" fill="{primary}"/>
  <circle cx="246" cy="32" r="4.5" fill="{surface_highest}"/>
  <circle cx="264" cy="32" r="4.5" fill="{surface_highest}"/>
  <circle cx="282" cy="32" r="4.5" fill="{surface_highest}"/>

  <rect x="362" y="20" width="96" height="24" rx="12" fill="{surface}" stroke="{surface_highest}" stroke-width="1.2"/>
  <rect x="376" y="28" width="26" height="8" rx="4" fill="{tertiary}"/>
  <rect x="410" y="28" width="34" height="8" rx="4" fill="{fg}"/>

  <!-- Mini active Hyprland window -->
  <rect x="22" y="60" width="276" height="142" rx="14" fill="{surface}" stroke="{primary}" stroke-width="2.5"/>
  <!-- Window header dots -->
  <circle cx="42" cy="78" r="5" fill="{err}"/>
  <circle cx="58" cy="78" r="5" fill="{warn}"/>
  <circle cx="74" cy="78" r="5" fill="{ok}"/>
  <rect x="234" y="73" width="46" height="10" rx="5" fill="{surface_high}"/>
  <line x1="34" y1="94" x2="286" y2="94" stroke="{surface_high}" stroke-width="1.5"/>

  <!-- Stylized code / UI lines inside window -->
  <rect x="38" y="108" width="44" height="9" rx="4.5" fill="{primary}"/>
  <rect x="90" y="108" width="88" height="9" rx="4.5" fill="{fg}"/>
  <rect x="186" y="108" width="54" height="9" rx="4.5" fill="{tertiary}"/>

  <rect x="54" y="128" width="64" height="9" rx="4.5" fill="{secondary}"/>
  <rect x="126" y="128" width="112" height="9" rx="4.5" fill="{fg_muted}"/>

  <rect x="54" y="148" width="38" height="9" rx="4.5" fill="{ok}"/>
  <rect x="100" y="148" width="96" height="9" rx="4.5" fill="{fg}"/>
  <rect x="204" y="148" width="42" height="9" rx="4.5" fill="{warn}"/>

  <rect x="38" y="168" width="52" height="9" rx="4.5" fill="{err}"/>
  <rect x="98" y="168" width="74" height="9" rx="4.5" fill="{primary}"/>
  <rect x="180" y="168" width="62" height="9" rx="4.5" fill="{surface_highest}"/>

  <!-- Mini secondary panel (accent card) -->
  <rect x="312" y="60" width="146" height="142" rx="14" fill="{surface_high}" stroke="{surface_highest}" stroke-width="1.5"/>
  <rect x="328" y="76" width="114" height="36" rx="10" fill="{primary}"/>
  <rect x="344" y="89" width="56" height="10" rx="5" fill="{on_primary}"/>
  <circle cx="424" cy="94" r="6" fill="{on_primary}"/>

  <rect x="328" y="124" width="114" height="24" rx="8" fill="{surface}"/>
  <rect x="340" y="132" width="48" height="8" rx="4" fill="{secondary}"/>
  <rect x="396" y="132" width="34" height="8" rx="4" fill="{fg_muted}"/>

  <rect x="328" y="158" width="114" height="28" rx="8" fill="{surface}"/>
  <rect x="340" y="167" width="62" height="10" rx="5" fill="{tertiary}"/>
  <circle cx="424" cy="172" r="5" fill="{ok}"/>

  <!-- 8-color palette strip -->
{swatch_markup}
</svg>
'''


def main() -> int:
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    themes = json.loads(PALETTES_FILE.read_text(encoding="utf-8"))
    rsvg = shutil.which("rsvg-convert")
    if not rsvg:
        print("rsvg-convert not found; please install librsvg", file=sys.stderr)
        return 1

    valid_files: set[str] = set()
    for theme in themes:
        svg_data = render_svg(theme).encode("utf-8")
        out_path = PREVIEWS_DIR / f"{theme['id']}.png"
        valid_files.add(out_path.name)
        proc = subprocess.run(
            [rsvg, "-w", str(WIDTH), "-h", str(HEIGHT), "-f", "png", "-o", str(out_path)],
            input=svg_data,
            check=False,
        )
        if proc.returncode != 0:
            print(f"Failed to render preview for {theme['id']}", file=sys.stderr)
            return proc.returncode

    # Clean stale preview files not in palettes.json.
    for existing in PREVIEWS_DIR.glob("*.png"):
        if existing.name not in valid_files:
            existing.unlink()

    print(f"Generated {len(themes)} palette previews in {PREVIEWS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
