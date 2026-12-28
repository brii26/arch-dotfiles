hl.monitor({
    output = "",
    mode = "preferred",
    position = "auto",
    scale = "auto",
    bitdepth = 10,
})

hl.monitor({
    output = "HDMI-A-1",
    mode = "preferred",
    position = "auto",
    scale = 1,
    transform = 0,
    mirror = "", -- Independent display for workspaces 8, 9 and 10.
})
