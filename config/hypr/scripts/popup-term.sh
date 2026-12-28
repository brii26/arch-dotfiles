#!/usr/bin/env bash
# Per-workspace floating terminal popup (toggle), on the SAME layer as normal windows.
# If a special workspace (e.g. SUPER+C = special:code) is open, the popup is dedicated
# to it and floats on top of it; otherwise it belongs to the active normal workspace.
# Visible -> floating window on the target workspace.
# Hidden  -> parked on an invisible special workspace (process/session stays alive).
# Default size = 80 columns x 15 rows, centered, used until a size/position has been saved
# for that workspace. Size + position are saved whenever the popup is hidden.
COLS=80
ROWS=15
WIDTH=""    # pixel size; filled from the saved state below
HEIGHT=""
POSX=""     # saved position (global coords); empty = center
POSY=""
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/hypr-popup"

target=$(hyprctl monitors -j | jq -r '[.[] | select(.focused)][0].specialWorkspace.name // ""')
[ -z "$target" ] && target=$(hyprctl activeworkspace -j | jq -r .name)

key=${target//:/-}
class="popup-$key"
park="special:popup-$key"

# restore the last saved geometry for this workspace ("w h x y"; old .size files hold only "w h")
mkdir -p "$STATE_DIR"
for f in "$STATE_DIR/$key.geom" "$STATE_DIR/$key.size"; do
  if [ -f "$f" ]; then
    read -r sw sh sx sy < "$f"
    # ignore garbage (e.g. a window caught mid-resize): need a sane size
    if [ "$sw" -ge 150 ] 2>/dev/null && [ "$sh" -ge 80 ] 2>/dev/null; then
      WIDTH=$sw
      HEIGHT=$sh
      if [[ "$sx" =~ ^-?[0-9]+$ && "$sy" =~ ^-?[0-9]+$ ]]; then
        POSX=$sx
        POSY=$sy
      fi
      break
    fi
  fi
done

win=$(hyprctl clients -j | jq -r --arg c "$class" '[.[] | select(.class == $c)][0] | "\(.address // "") \(.workspace.name // "")"')
addr=${win%% *}
wsname=${win#* }

if [ -z "$addr" ]; then
  if [ -n "$WIDTH" ]; then
    # saved size (pixels), at the saved position if we have one, else centered
    if [ -n "$POSX" ]; then
      hyprctl dispatch "hl.dsp.exec_cmd('kitty --class $class', { workspace = '$target', float = true, size = '$WIDTH $HEIGHT', move = '$POSX $POSY' })"
    else
      hyprctl dispatch "hl.dsp.exec_cmd('kitty --class $class', { workspace = '$target', float = true, size = '$WIDTH $HEIGHT', center = true })"
    fi
  else
    # no saved size yet: let kitty open at COLS x ROWS cells
    hyprctl dispatch "hl.dsp.exec_cmd('kitty --class $class -o initial_window_width=${COLS}c -o initial_window_height=${ROWS}c -o remember_window_size=no', { workspace = '$target', float = true, center = true })"
  fi
elif [ "$wsname" = "$target" ]; then
  # hiding: remember the current size + position first
  geom=$(hyprctl clients -j | jq -r --arg a "$addr" '.[] | select(.address == $a) | select(.size[0] >= 150 and .size[1] >= 80) | "\(.size[0]) \(.size[1]) \(.at[0]) \(.at[1])"')
  [ -n "$geom" ] && echo "$geom" > "$STATE_DIR/$key.geom"
  hyprctl dispatch "hl.dsp.window.move({ workspace = '$park', follow = false, window = 'address:$addr' })"
else
  hyprctl dispatch "hl.dsp.window.move({ workspace = '$target', follow = false, window = 'address:$addr' })"
  if [ -n "$WIDTH" ]; then
    hyprctl dispatch "hl.dsp.window.resize({ x = $WIDTH, y = $HEIGHT, exact = true, window = 'address:$addr' })"
  fi
  if [ -n "$POSX" ]; then
    hyprctl dispatch "hl.dsp.window.move({ x = $POSX, y = $POSY, exact = true, window = 'address:$addr' })"
  else
    hyprctl dispatch "hl.dsp.window.center({ window = 'address:$addr' })"
  fi
  hyprctl dispatch "hl.dsp.focus({ window = 'address:$addr' })"
fi
