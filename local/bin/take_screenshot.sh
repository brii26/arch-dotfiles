#!/usr/bin/env bash
set -euo pipefail

mkdir -p "$HOME/Pictures/Screenshots"
grim -g "$(slurp)" "$HOME/Pictures/Screenshots/screenshot-$(date '+%Y-%m-%d-%H%M%S').png"
