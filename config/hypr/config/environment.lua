-- Environment variables and workspace-to-monitor bindings.
hl.env("XCURSOR_SIZE", "24")
hl.env("HYPRCURSOR_SIZE", "24")
hl.env("XDG_CURRENT_DESKTOP", "Hyprland")
hl.env("ELECTRON_OZONE_PLATFORM_HINT", "auto")
hl.env("LIBVA_DRIVER_NAME", "radeonsi")
hl.env("QT_IM_MODULE", "fcitx")
hl.env("XMODIFIERS", "@im=fcitx")

for i = 1, 10 do
    hl.workspace_rule({
        workspace = tostring(i),
        monitor = i <= 7 and "eDP-1" or "HDMI-A-1",
        default = i == 1 or i == 8,
    })
end
