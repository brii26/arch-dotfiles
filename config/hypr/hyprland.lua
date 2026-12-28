-- Hyprland 0.57+ Lua entry point.
local config_dir = (os.getenv("XDG_CONFIG_HOME") or (os.getenv("HOME") .. "/.config")) .. "/hypr"
package.path = config_dir .. "/?.lua;" .. package.path

require("config.monitors")
require("config.variables")
require("config.environment")
require("config.permissions")
require("config.aesthetics")
require("config.input-rules")
require("config.keybindings")
require("config.window-rules")
require("config.autostart")
