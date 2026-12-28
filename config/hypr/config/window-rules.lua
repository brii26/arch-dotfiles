hl.window_rule({
    name = "suppress_event_maximize",
    match = {
        class = ".*",
    },
    suppress_event = "maximize",
})

hl.window_rule({
    name = "fix_xwayland_drags",
    match = {
        class = "^$",
        title = "^$",
        xwayland = true,
        float = true,
        fullscreen = false,
        pin = false,
    },
    no_focus = true,
})

-- Launch each app when its special workspace is created empty.
local workspace_apps = {
    ["special:music"] = "spotify",
    ["special:trades"] = "tradingview",
    ["special:code"] = "code",
}

hl.on("workspace.created", function(workspace)
    local app = workspace_apps[workspace.addressable_name]
    if app and workspace.is_empty then
        hl.exec_cmd(app, { workspace = workspace.addressable_name })
    end
end)

hl.window_rule({
    name = "explorer_opacity_0",
    match = {
        class = "^(explorer\\.exe)$",
        title = "^$",
    },
    opacity = "0.0 override",
})

hl.window_rule({
    name = "explorer_no_focus",
    match = {
        class = "^(explorer\\.exe)$",
        title = "^$",
    },
    no_focus = true,
})

hl.window_rule({
    name = "explorer_border_size_0",
    match = {
        class = "^(explorer\\.exe)$",
        title = "^$",
    },
    border_size = 0,
})

hl.window_rule({
    name = "explorer_no_blur",
    match = {
        class = "^(explorer\\.exe)$",
        title = "^$",
    },
    no_blur = true,
})

hl.window_rule({
    name = "workspace_special_music",
    match = {
        initial_title = "^(Spotify.*)$",
    },
    workspace = "special:music",
})

hl.window_rule({
    name = "workspace_special_trades",
    match = {
        initial_title = "^(TradingView.*)$",
    },
    workspace = "special:trades",
})

hl.window_rule({
    name = "workspace_special_code",
    match = {
        initial_title = "^(.*Visual Studio Code.*)$",
    },
    workspace = "special:code",
})

hl.window_rule({
    name = "opacity_0_7_kitty",
    match = {
        class = "^(kitty)$",
    },
    opacity = "0.9 override 0.9 override 0.9 override",
})

hl.window_rule({
    name = "line_tile",
    match = {
        class = "^(line\\.exe)$",
    },
    tile = true,
})
