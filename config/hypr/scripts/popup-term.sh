#!/usr/bin/env bash
# Spawn a new floating Kitty terminal at the default popup size (80x15 cells), centered.
# Opens on the active special workspace if one is shown (e.g. Super+C), else the active workspace.
set -euo pipefail

COLS=80
ROWS=15

target="$(hyprctl monitors -j | jq -r '[.[] | select(.focused)][0].specialWorkspace.name // ""')"
[[ -z "$target" ]] && target="$(hyprctl activeworkspace -j | jq -r .name)"

hyprctl dispatch "hl.dsp.exec_cmd('kitty -o initial_window_width=${COLS}c -o initial_window_height=${ROWS}c -o remember_window_size=no', { workspace = '$target', float = true, center = true })"
