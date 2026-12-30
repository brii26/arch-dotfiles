#!/usr/bin/env bash
# End-to-end Arch Linux + Hyprland ricing restore script.
set -euo pipefail

REPO_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

log() { printf '\n==> %s\n' "$1"; }

install_yay() {
    command -v yay >/dev/null && return 0
    log "Installing yay (AUR helper)"
    sudo pacman -S --needed --noconfirm git base-devel
    local tmp
    tmp="$(mktemp -d)"
    git clone https://aur.archlinux.org/yay.git "$tmp/yay"
    (cd "$tmp/yay" && makepkg -si --noconfirm)
    rm -rf "$tmp"
}

install_packages() {
    log "Installing official Arch packages"
    mapfile -t pacman_pkgs < <(grep -vE '^\s*(#|$)' "$REPO_DIR/packages/pacman.txt")
    sudo pacman -Syu --needed --noconfirm "${pacman_pkgs[@]}"

    install_yay
    log "Installing AUR packages"
    mapfile -t aur_pkgs < <(grep -vE '^\s*(#|$)' "$REPO_DIR/packages/aur.txt")
    yay -S --needed --noconfirm "${aur_pkgs[@]}"

    if command -v flatpak >/dev/null && [[ -s "$REPO_DIR/packages/flatpak.txt" ]]; then
        log "Installing Flatpak apps"
        flatpak remote-add --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
        mapfile -t flatpak_apps < <(grep -vE '^\s*(#|$)' "$REPO_DIR/packages/flatpak.txt")
        flatpak install -y flathub "${flatpak_apps[@]}"
    fi
}

install_shell() {
    log "Setting up Zsh, Oh My Zsh, and Powerlevel10k"
    if [[ ! -d "$HOME/.oh-my-zsh" ]]; then
        RUNZSH=no CHSH=no KEEP_ZSHRC=yes sh -c \
            "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)"
    fi
    if [[ ! -d "$HOME/.p10k" ]]; then
        git clone --depth=1 https://github.com/romkatv/powerlevel10k.git "$HOME/.p10k"
    fi

    rsync -a "$REPO_DIR/home/" "$HOME/"

    if [[ "${SHELL:-}" != "/bin/zsh" && "${SHELL:-}" != "/usr/bin/zsh" ]]; then
        chsh -s "$(command -v zsh)"
    fi
}

install_configs() {
    log "Deploying ~/.config and ~/.local/bin"
    mkdir -p "$HOME/.config" "$HOME/.local/bin" "$HOME/Pictures/Screenshots"
    rsync -a "$REPO_DIR/config/" "$HOME/.config/"
    rsync -a "$REPO_DIR/local/bin/" "$HOME/.local/bin/"
    chmod +x "$HOME/.local/bin/"* "$HOME/.config/hypr/rotate-monitor.sh" "$HOME/.config/hypr/scripts/"*.sh "$HOME/.config/hypr/themes/"*.py

    # Adapt paths when restoring on a different username.
    for file in \
        "$HOME/.config/hypr/hyprpaper.conf" \
        "$HOME/.config/waybar/style.css" \
        "$HOME/.config/spicetify/config-xpui.ini"
    do
        [[ -f "$file" ]] && sed -i "s|/home/brianrt|$HOME|g" "$file"
    done
}

install_assets() {
    log "Installing fonts and wallpapers"
    mkdir -p "$HOME/.local/share/fonts" "$HOME/Pictures/Wallpaper"
    rsync -a "$REPO_DIR/local/share/fonts/" "$HOME/.local/share/fonts/"
    fc-cache -f

    rsync -a "$REPO_DIR/assets/wallpapers/" "$HOME/Pictures/Wallpaper/"
    local default_wall="$HOME/Pictures/Wallpaper/Arch.png"
    if [[ -f "$default_wall" ]]; then
        ln -sfn "$default_wall" "$HOME/Pictures/Wallpaper/.current_wallpaper"
        ln -sfn "$default_wall" "$HOME/Pictures/Wallpaper/.current_static_wallpaper"
    fi
    if [[ -x "$HOME/.local/bin/themeset-backend" ]]; then
        "$HOME/.local/bin/themeset-backend" "Catppuccin Mocha" || true
    fi
}

install_system() {
    log "Installing SDDM/GRUB themes and enabling services (sudo)"
    if [[ -d "$REPO_DIR/system/sddm/themes/Candy" ]]; then
        sudo mkdir -p /usr/share/sddm/themes
        sudo rsync -a "$REPO_DIR/system/sddm/themes/Candy/" /usr/share/sddm/themes/Candy/
    fi
    if [[ -f "$REPO_DIR/system/etc/sddm.conf.d/auto_login" ]]; then
        sudo mkdir -p /etc/sddm.conf.d
        sed "s/^User=.*/User=$USER/" "$REPO_DIR/system/etc/sddm.conf.d/auto_login" \
            | sudo tee /etc/sddm.conf.d/auto_login >/dev/null
    fi
    if [[ -d "$REPO_DIR/system/grub/themes/Xenlism-Arch" ]]; then
        sudo mkdir -p /usr/share/grub/themes
        sudo rsync -a "$REPO_DIR/system/grub/themes/Xenlism-Arch/" /usr/share/grub/themes/Xenlism-Arch/
    fi
    if [[ -f "$REPO_DIR/system/etc/default/grub" && -d /boot/grub ]]; then
        sudo cp -a "$REPO_DIR/system/etc/default/grub" /etc/default/grub
        sudo grub-mkconfig -o /boot/grub/grub.cfg
    fi

    for svc in NetworkManager bluetooth docker auto-cpufreq sshd tailscaled warp-svc fstrim.timer; do
        if systemctl list-unit-files "$svc" >/dev/null 2>&1; then
            sudo systemctl enable "$svc" || true
        fi
    done
}

usage() {
    cat <<'EOF'
Usage: ./install.sh [--all | --packages | --shell | --configs | --assets | --system]
EOF
}

if [[ $# -eq 0 ]]; then
    set -- --all
fi

for arg in "$@"; do
    case "$arg" in
        --all)
            install_packages
            install_shell
            install_configs
            install_assets
            install_system
            ;;
        --packages) install_packages ;;
        --shell)    install_shell ;;
        --configs)  install_configs ;;
        --assets)   install_assets ;;
        --system)   install_system ;;
        -h|--help)  usage; exit 0 ;;
        *)          usage >&2; exit 1 ;;
    esac
done

log "Done! Reboot or run 'start-hyprland' from TTY1."
