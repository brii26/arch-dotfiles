local apps = require("config.variables")

hl.bind("SUPER + Q", hl.dsp.exec_cmd(apps.terminal))
hl.bind("SUPER + E", hl.dsp.window.close())
hl.bind("SUPER + X", function()
    local window = hl.get_active_window()
    if not window then
        return
    end
    -- Kitty's single-instance windows share a process: close only this window.
    if window.class:lower() == "kitty" or window.initial_class:lower() == "kitty" then
        hl.dispatch(hl.dsp.window.close({ window = window }))
    else
        hl.dispatch(hl.dsp.window.kill({ window = window }))
    end
end)
hl.bind("SUPER + M", hl.dsp.exit())
hl.bind("SUPER + F", hl.dsp.exec_cmd(apps.fileManager))
hl.bind("SUPER + R", function()
    local window = hl.get_active_window()
    if window and (window.class:lower() == "kitty" or window.initial_class:lower() == "kitty") then
        hl.dispatch(hl.dsp.pass({ window = window }))
    end
    -- Reload through IPC after this Lua callback returns; avoid a nested config load.
    hl.dispatch(hl.dsp.exec_cmd("hyprctl reload"))
end)
hl.bind("SUPER + V", hl.dsp.window.float())
hl.bind("SUPER + space", hl.dsp.exec_cmd(apps.menu))
hl.bind("SUPER + P", hl.dsp.exec_cmd("~/.config/hypr/scripts/popup-term.sh"))
hl.bind("SUPER + O", hl.dsp.exec_cmd("~/.config/hypr/scripts/toggle-opacity.sh 1.0"))
hl.bind("PRINT", hl.dsp.exec_cmd("hyprshot -m region -o $HOME/Pictures/Screenshots/"))
hl.bind("SUPER + SHIFT + S", hl.dsp.exec_cmd("hyprshot -m region -o $HOME/Pictures/Screenshots/"))
hl.bind("SUPER + B", hl.dsp.exec_cmd("pkill waybar || waybar"))
hl.bind("SUPER + W", hl.dsp.exec_cmd("bash -ic walset"))
hl.bind("SUPER + T", hl.dsp.exec_cmd("bash -ic themeset"))
hl.bind("SUPER + SHIFT + l", hl.dsp.exec_cmd("~/.config/hypr/scripts/lock.sh"))
-- hl.bind("SUPER + j", hl.dsp.window.resize({ x = -50, y = 0, relative = true }))
-- hl.bind("SUPER + l", hl.dsp.window.resize({ x = 50, y = 0, relative = true }))
-- hl.bind("SUPER + i", hl.dsp.window.resize({ x = 0, y = 50, relative = true }))
-- hl.bind("SUPER + k", hl.dsp.window.resize({ x = 0, y = -50, relative = true }))

-- Hold SUPER + L to peek active workspaces & windows at top-left; hides as soon as
-- either SUPER or L is released (regardless of release order).
local workspace_hud_visible = false
local function hide_workspace_hud()
    if not workspace_hud_visible then
        return
    end
    workspace_hud_visible = false
    hl.dispatch(hl.dsp.exec_cmd("~/.config/hypr/scripts/workspace-hud-ctl hide"))
end
hl.bind("SUPER + l", function()
    if workspace_hud_visible then
        return
    end
    workspace_hud_visible = true
    hl.dispatch(hl.dsp.exec_cmd("~/.config/hypr/scripts/workspace-hud-ctl show"))
end)
hl.bind("l", hide_workspace_hud, { release = true, non_consuming = true, ignore_mods = true })
hl.bind("Super_L", hide_workspace_hud, { release = true, non_consuming = true, ignore_mods = true })
hl.bind("Super_R", hide_workspace_hud, { release = true, non_consuming = true, ignore_mods = true })
hl.on("input.keyboard.key", function()
    if not workspace_hud_visible then
        return
    end
    if not (hl.is_key_down("l") and (hl.is_key_down("Super_L") or hl.is_key_down("Super_R"))) then
        hide_workspace_hud()
    end
end)
hl.bind("SUPER + SHIFT + c", function()
    hl.dispatch(hl.dsp.window.float())
    hl.dispatch(hl.dsp.window.resize({ x = -200, y = -20, relative = true }))
    hl.dispatch(hl.dsp.window.move({ x = 100, y = 0, relative = true }))
end)
hl.bind("SUPER + SHIFT + i", function()
    hl.dispatch(hl.dsp.window.resize({ x = 0, y = -800, relative = true }))
    hl.dispatch(hl.dsp.window.move({ x = 0, y = -400, relative = true }))
end)
hl.bind("SUPER + SHIFT + k", function()
    hl.dispatch(hl.dsp.window.resize({ x = 0, y = 800, relative = true }))
    hl.dispatch(hl.dsp.window.move({ x = 0, y = 400, relative = true }))
end)
hl.bind("SUPER + TAB", function()
    if workspace_hud_visible then
        hl.dispatch(hl.dsp.exec_cmd("~/.config/hypr/scripts/workspace-hud-ctl next"))
    else
        hl.dispatch(hl.dsp.window.cycle_next({ next = true }))
    end
end)
hl.bind("SUPER + SHIFT + TAB", function()
    if workspace_hud_visible then
        hl.dispatch(hl.dsp.exec_cmd("~/.config/hypr/scripts/workspace-hud-ctl prev"))
    else
        hl.dispatch(hl.dsp.window.cycle_next({ next = false }))
    end
end)
hl.bind("SUPER + 1", hl.dsp.focus({ workspace = "1" }))
hl.bind("SUPER + 2", hl.dsp.focus({ workspace = "2" }))
hl.bind("SUPER + 3", hl.dsp.focus({ workspace = "3" }))
hl.bind("SUPER + 4", hl.dsp.focus({ workspace = "4" }))
hl.bind("SUPER + 5", hl.dsp.focus({ workspace = "5" }))
hl.bind("SUPER + 6", hl.dsp.focus({ workspace = "6" }))
hl.bind("SUPER + 7", hl.dsp.focus({ workspace = "7" }))
hl.bind("SUPER + 8", hl.dsp.focus({ workspace = "8" }))
hl.bind("SUPER + 9", hl.dsp.focus({ workspace = "9" }))
hl.bind("SUPER + 0", hl.dsp.focus({ workspace = "10" }))
hl.bind("SUPER + SHIFT + 1", hl.dsp.window.move({ workspace = "1", follow = true }))
hl.bind("SUPER + SHIFT + 2", hl.dsp.window.move({ workspace = "2", follow = true }))
hl.bind("SUPER + SHIFT + 3", hl.dsp.window.move({ workspace = "3", follow = true }))
hl.bind("SUPER + SHIFT + 4", hl.dsp.window.move({ workspace = "4", follow = true }))
hl.bind("SUPER + SHIFT + 5", hl.dsp.window.move({ workspace = "5", follow = true }))
hl.bind("SUPER + SHIFT + 6", hl.dsp.window.move({ workspace = "6", follow = true }))
hl.bind("SUPER + SHIFT + 7", hl.dsp.window.move({ workspace = "7", follow = true }))
hl.bind("SUPER + SHIFT + 8", hl.dsp.window.move({ workspace = "8", follow = true }))
hl.bind("SUPER + SHIFT + 9", hl.dsp.window.move({ workspace = "9", follow = true }))
hl.bind("SUPER + SHIFT + 0", hl.dsp.window.move({ workspace = "10", follow = true }))
hl.bind("SUPER + S", hl.dsp.workspace.toggle_special("music"))
hl.bind("SUPER + C", hl.dsp.workspace.toggle_special("code"))
hl.bind("SUPER + mouse_down", hl.dsp.focus({ workspace = "e+1" }))
hl.bind("SUPER + mouse_up", hl.dsp.focus({ workspace = "e-1" }))
hl.bind("SUPER + mouse:272", hl.dsp.window.drag(), { mouse = true })
hl.bind("SUPER + mouse:273", hl.dsp.window.resize(), { mouse = true })
hl.bind(
    "XF86AudioRaiseVolume",
    hl.dsp.exec_cmd("wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+"),
    { repeating = true, locked = true }
)
hl.bind(
    "XF86AudioLowerVolume",
    hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"),
    { repeating = true, locked = true }
)
hl.bind(
    "XF86AudioMute",
    hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"),
    { repeating = true, locked = true }
)
hl.bind(
    "XF86AudioMicMute",
    hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"),
    { repeating = true, locked = true }
)
hl.bind("XF86MonBrightnessUp", hl.dsp.exec_cmd("brightnessctl set 5%+"))
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd("brightnessctl set 5%-"))
hl.bind("XF86AudioNext", hl.dsp.exec_cmd("playerctl next"), { locked = true })
hl.bind("XF86AudioPause", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPlay", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPrev", hl.dsp.exec_cmd("playerctl previous"), { locked = true })
hl.bind("SUPER + SHIFT + R", hl.dsp.exec_cmd("systemctl reboot"))
hl.bind("SUPER + SHIFT + Q", hl.dsp.exec_cmd("systemctl poweroff"))
hl.bind("SUPER + z", hl.dsp.exec_cmd("~/.config/hypr/scripts/zoom.sh"))
