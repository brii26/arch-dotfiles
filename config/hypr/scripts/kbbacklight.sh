#!/usr/bin/env bash
set -euo pipefail

ICON_DIR="$HOME/.config/mako/icons"

get_backlight() {
    local info
    info="$(brightnessctl I)"
    if [[ "$info" =~ \((.*)\) ]]; then
        printf '%s\n' "${BASH_REMATCH[1]}"
    fi
}

get_icon() {
    local current
    current="$(cat /sys/class/leds/*::kbd_backlight/brightness)"
    if (( current <= 1 )); then
        icon="$ICON_DIR/brightness-20.png"
    elif (( current <= 2 )); then
        icon="$ICON_DIR/brightness-60.png"
    else
        icon="$ICON_DIR/brightness-100.png"
    fi
}

notify_user() {
    local percentage
    percentage="$(get_backlight)"
    notify-send \
        -h string:x-canonical-private-synchronous:sys-notify \
        -h "int:value:${percentage}" \
        -u low \
        -i "$icon" \
        "Keyboard Brightness: ${percentage}"
}

case "${1:-}" in
    --get)  brightnessctl -d '*::kbd_backlight' g ;;
    --inc)  brightnessctl set 5%+ && get_icon && notify_user ;;
    --dec)  brightnessctl set 5%- && get_icon && notify_user ;;
    --zero) brightnessctl set 0% ;;
    --full) brightnessctl set 100% ;;
    *)      get_backlight ;;
esac
