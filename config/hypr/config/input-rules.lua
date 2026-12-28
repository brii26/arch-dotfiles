-- Input devices and touchpad gestures.
hl.config({
    input = {
        kb_layout = "us",
        kb_variant = "",
        kb_model = "",
        kb_options = "",
        kb_rules = "",
        repeat_rate = 50,
        repeat_delay = 300,
        follow_mouse = 1,
        sensitivity = 0,
        touchpad = {
            natural_scroll = true,
        },
    },
    gestures = {
        workspace_swipe_distance = 150,
        workspace_swipe_min_speed_to_force = 7,
        workspace_swipe_cancel_ratio = 0.15,
    },
})

hl.gesture({ fingers = 3, direction = "horizontal", action = "workspace" })
hl.gesture({ fingers = 3, direction = "swipe", mods = "SUPER", action = "move" })
hl.gesture({ fingers = 4, direction = "swipe", mods = "SUPER", action = "resize" })

-- Laptop touchpad sensitivity override (leaves external mice at default).
hl.device({
    name = "asue140d:00-04f3:31b9-touchpad",
    sensitivity = 0.55,
    accel_profile = "adaptive",
})
