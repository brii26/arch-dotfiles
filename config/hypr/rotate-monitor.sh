#!/usr/bin/env bash
set -euo pipefail

config_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/config"
active="$config_dir/monitors.lua"
current="$(readlink -- "$active")"

case "$current" in
    monitors-horizontal.lua) orientation=vertical ;;
    monitors-vertical.lua) orientation=horizontal ;;
    *) printf 'Unknown monitor profile: %s\n' "$current" >&2; exit 1 ;;
esac

profile="monitors-$orientation.lua"
[[ -r "$config_dir/$profile" ]] || {
    printf 'Missing monitor profile: %s\n' "$config_dir/$profile" >&2
    exit 1
}

temporary="$config_dir/.monitors.lua.$$"
trap 'rm -f -- "$temporary"' EXIT
ln -s -- "$profile" "$temporary"
mv -Tf -- "$temporary" "$active"

if [[ -n "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]]; then
    if ! hyprctl reload; then
        ln -s -- "$current" "$temporary"
        mv -Tf -- "$temporary" "$active"
        hyprctl reload >&2 || true
        printf 'Reload failed; restored %s.\n' "$current" >&2
        exit 1
    fi
    printf 'HDMI: %s (extended; workspaces 8, 9, 10).\n' "$orientation"
else
    printf 'HDMI: %s (extended; workspaces 8, 9, 10); saved for the next Hyprland session.\n' "$orientation"
fi
