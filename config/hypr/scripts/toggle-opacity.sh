#!/bin/sh
# usage: toggle-opacity.sh [opacity]  (default 1.0)
# Toggle opacity window aktif (aktif + inaktif); panggil lagi -> balik ke awal.
target="${1:-1.0}"
state_dir="${XDG_RUNTIME_DIR:-/tmp}/hypr-opacity"
mkdir -p "$state_dir"

addr=$(hyprctl activewindow -j | jq -r '.address')
[ -z "$addr" ] || [ "$addr" = "null" ] && exit 0
state="$state_dir/$addr"

set_op() {
    hyprctl dispatch "hl.dsp.window.set_prop({ prop = \"opacity\", value = \"$1\" })" >/dev/null
    hyprctl dispatch "hl.dsp.window.set_prop({ prop = \"opacity_inactive\", value = \"$2\" })" >/dev/null
}

if [ -f "$state" ]; then
    set_op $(cat "$state")
    rm -f "$state"
else
    a=$(hyprctl getprop active opacity -j | jq -r '.opacity')
    i=$(hyprctl getprop active opacity_inactive -j | jq -r '.opacity_inactive')
    echo "$a $i" > "$state"
    set_op "$target" "$target"
fi
