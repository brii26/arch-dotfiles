# ~/.bashrc
[[ $- != *i* ]] && return

alias ls='ls --color=auto'
alias grep='grep --color=auto'
if command -v dircolors >/dev/null && [[ -r "$HOME/.dircolors" ]]; then
    eval "$(dircolors -b "$HOME/.dircolors")"
fi
PS1='[\u@\h \W]\$ '

[[ -r "$HOME/.cargo/env" ]] && . "$HOME/.cargo/env"
export PATH="$HOME/.local/bin:$HOME/.npm-global/bin:$HOME/Android/Sdk/emulator:$HOME/Android/Sdk/tools:$PATH"
