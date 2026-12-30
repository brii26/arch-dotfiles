# Hide Zsh partial-line marker and deduplicate search paths on reload.
typeset -g PROMPT_EOL_MARK=''
typeset -gU path PATH fpath

# Powerlevel10k instant prompt (must stay near top of ~/.zshrc).
if [[ -r "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh" ]]; then
    source "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh"
fi

# Oh My Zsh + Powerlevel10k (loaded once per shell; aliases reload on every source).
export ZSH="$HOME/.oh-my-zsh"
ZSH_THEME=""
ZSH_DISABLE_COMPFIX=true
zstyle ':omz:update' mode disabled
plugins=(git)

if [[ ${_BRIAN_ZSH_FRAMEWORK_LOADED:-0} != 1 ]]; then
    [[ -r "$ZSH/oh-my-zsh.sh" ]] && source "$ZSH/oh-my-zsh.sh"
    [[ -r "$HOME/.p10k/powerlevel10k.zsh-theme" ]] && source "$HOME/.p10k/powerlevel10k.zsh-theme"
    typeset -g _BRIAN_ZSH_FRAMEWORK_LOADED=1
fi

if [[ -r "$HOME/.p10k.zsh" ]]; then
    () {
        local config_content=$(<"$HOME/.p10k.zsh")
        if [[ ${_BRIAN_P10K_CONFIG_CONTENT-} != "$config_content" ]]; then
            source "$HOME/.p10k.zsh"
            typeset -g _BRIAN_P10K_CONFIG_CONTENT="$config_content"
        fi
    }
fi

# Environment & PATH
if (( $+commands[dircolors] )) && [[ -r "$HOME/.dircolors" ]]; then
    eval "$(dircolors -b "$HOME/.dircolors")"
fi

export NVM_DIR="$HOME/.nvm"
export PNPM_HOME="$HOME/.local/share/pnpm"
export PUB_CACHE="/opt/pub-cache"

path=(
    "$HOME/.local/bin"
    "$HOME/.npm-global/bin"
    "$PNPM_HOME"
    "$HOME/.opencode/bin"
    "/opt/flutter/bin"
    "/opt/pub-cache/bin"
    "${GOPATH:-$HOME/go}/bin"
    $path
)
export PATH

# Auto-start Hyprland on TTY1 login.
if [[ -z $DISPLAY && $XDG_VTNR -eq 1 && $SHLVL -eq 1 ]]; then
    exec start-hyprland
fi

# Aliases
alias c='clear'
alias con='nmcli connection up'
alias ff='fastfetch'
alias cf='cloudflared'
alias gp='graphify'
alias volup='pactl set-sink-volume @DEFAULT_SINK@ 150%'
alias voldown='pactl set-sink-volume @DEFAULT_SINK@ 100%'
alias volmax='pactl set-sink-volume @DEFAULT_SINK@ 200%'
alias vpnitb='~/vpnitb.sh'
alias rotate-monitor='"$HOME/.config/hypr/rotate-monitor.sh"'
alias devauto="$HOME/automations/personal-assistant/dev-auto.sh"
alias dot-sync="$HOME/.dotfiles/sync.sh"

# Set or clear the top-left Kitty terminal label (`label FE Admin`, or `label` to clear).
label() {
    local text="$*"
    if [[ "$text" == "-c" || "$text" == "--clear" ]]; then
        text=""
    fi
    local b64=""
    if [[ -n "$text" ]]; then
        b64="$(printf '%s' "$text" | base64 | tr -d '\n')"
    fi
    printf '\033]1337;SetUserVar=terminal_label=%s\007' "$b64"
}

# Reload .zshrc in-place on Kitty's Super+R escape sequence without losing typed input.
function _brian_reload_zsh_config() {
    local saved_buffer=$BUFFER saved_cursor=$CURSOR
    zle -I
    if source "$HOME/.zshrc"; then
        zle -M '.zshrc reloaded'
    else
        zle -M '.zshrc reload failed; check the error above'
    fi
    BUFFER=$saved_buffer
    CURSOR=$saved_cursor
    zle reset-prompt
}
zle -N reload-zsh-config _brian_reload_zsh_config
bindkey -M emacs $'\e[99~' reload-zsh-config
bindkey -M viins $'\e[99~' reload-zsh-config
bindkey -M vicmd $'\e[99~' reload-zsh-config

command -v thefuck >/dev/null && eval "$(thefuck --alias)"
