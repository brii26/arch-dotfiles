# ~/.bash_profile
[[ -f "$HOME/.bashrc" ]] && . "$HOME/.bashrc"
[[ -r "$HOME/.cargo/env" ]] && . "$HOME/.cargo/env"
export PATH="$HOME/.local/bin:$PATH"

if [[ -z "${DISPLAY:-}" && "${XDG_VTNR:-0}" -eq 1 ]]; then
    exec start-hyprland
fi
