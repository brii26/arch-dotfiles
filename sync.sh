#!/usr/bin/env bash
# Snapshot live Arch configs, assets, and package lists into ~/.dotfiles.
set -euo pipefail

REPO_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PUSH=false
[[ "${1:-}" == "--push" ]] && PUSH=true

log() { printf '==> %s\n' "$1"; }

log "Syncing home & shell dotfiles"
for f in .zshrc .zshenv .p10k.zsh .dircolors .bashrc .bash_profile .profile .gitconfig; do
    [[ -f "$HOME/$f" ]] && cp -a "$HOME/$f" "$REPO_DIR/home/$f"
done
sed -i "s|$HOME|\$HOME|g" \
    "$REPO_DIR/home/.zshrc" \
    "$REPO_DIR/home/.bashrc" \
    "$REPO_DIR/home/.bash_profile" \
    "$REPO_DIR/home/.profile"

log "Syncing ~/.config"
rsync -a --delete --exclude='backups/' --exclude='lua_test/' "$HOME/.config/hypr/" "$REPO_DIR/config/hypr/"
for dir in matugen rofi kitty wal gtk-3.0 qt5ct Kvantum btop mako swaync; do
    [[ -d "$HOME/.config/$dir" ]] && rsync -a --delete --exclude='.gitignore' "$HOME/.config/$dir/" "$REPO_DIR/config/$dir/"
done
rsync -a --delete --exclude='__pycache__/' "$HOME/.config/waybar/" "$REPO_DIR/config/waybar/"
rsync -a --delete --exclude='__pycache__/' "$HOME/.config/thefuck/" "$REPO_DIR/config/thefuck/"
rsync -a --delete --exclude='gtk-bak.css' "$HOME/.config/gtk-4.0/" "$REPO_DIR/config/gtk-4.0/"
rsync -a --delete --exclude='.git/' "$HOME/.config/nvim/" "$REPO_DIR/config/nvim/"

# Real wlogout files only (skip broken symlinks)
rm -rf "$REPO_DIR/config/wlogout"
mkdir -p "$REPO_DIR/config/wlogout/icons"
find "$HOME/.config/wlogout" -maxdepth 1 -type f -exec cp -a {} "$REPO_DIR/config/wlogout/" \;
find "$HOME/.config/wlogout/icons" -maxdepth 1 -type f -exec cp -a {} "$REPO_DIR/config/wlogout/icons/" \;

# Active Spicetify theme only
rm -rf "$REPO_DIR/config/spicetify"
mkdir -p "$REPO_DIR/config/spicetify/Themes" "$REPO_DIR/config/spicetify/Extensions"
cp -a "$HOME/.config/spicetify/config-xpui.ini" "$REPO_DIR/config/spicetify/"
rsync -a "$HOME/.config/spicetify/Extensions/" "$REPO_DIR/config/spicetify/Extensions/"
rsync -a "$HOME/.config/spicetify/Themes/SharkBlue/" "$REPO_DIR/config/spicetify/Themes/SharkBlue/"

# fcitx5 + single config files
mkdir -p "$REPO_DIR/config/fcitx5/conf"
[[ -f "$HOME/.config/fcitx5/profile" ]] && cp -a "$HOME/.config/fcitx5/profile" "$REPO_DIR/config/fcitx5/"
[[ -f "$HOME/.config/fcitx5/conf/notifications.conf" ]] && cp -a "$HOME/.config/fcitx5/conf/notifications.conf" "$REPO_DIR/config/fcitx5/conf/"
for cf in chromium-flags.conf mimeapps.list; do
    [[ -f "$HOME/.config/$cf" ]] && cp -a "$HOME/.config/$cf" "$REPO_DIR/config/$cf"
done

log "Syncing ~/.local/bin scripts, fonts, and wallpapers"
for s in walset walset-backend themeset themeset-backend take_screenshot.sh dvim fvim gvim discord; do
    [[ -f "$HOME/.local/bin/$s" ]] && cp -a "$HOME/.local/bin/$s" "$REPO_DIR/local/bin/$s"
done
rsync -a --delete "$HOME/.local/share/fonts/" "$REPO_DIR/local/share/fonts/"
rm -rf "$REPO_DIR/assets/wallpapers"
mkdir -p "$REPO_DIR/assets/wallpapers"
find "$HOME/Pictures/Wallpaper" -maxdepth 1 -type f -exec cp -a {} "$REPO_DIR/assets/wallpapers/" \;

log "Syncing system themes & package manifests"
[[ -f /etc/default/grub ]] && cp -a /etc/default/grub "$REPO_DIR/system/etc/default/grub"
[[ -f /etc/sddm.conf.d/auto_login ]] && cp -a /etc/sddm.conf.d/auto_login "$REPO_DIR/system/etc/sddm.conf.d/auto_login"
[[ -d /usr/share/sddm/themes/Candy ]] && rsync -a --delete /usr/share/sddm/themes/Candy/ "$REPO_DIR/system/sddm/themes/Candy/"
[[ -d /usr/share/grub/themes/Xenlism-Arch ]] && rsync -a --delete /usr/share/grub/themes/Xenlism-Arch/ "$REPO_DIR/system/grub/themes/Xenlism-Arch/"

pacman -Qqen | sort > "$REPO_DIR/packages/pacman.txt"
{ pacman -Qqem; printf '%s\n' matugen-bin bibata-cursor-theme colloid-icon-theme-git; } | sort -u > "$REPO_DIR/packages/aur.txt"
flatpak list --app --columns=application | sort > "$REPO_DIR/packages/flatpak.txt"
systemctl list-unit-files --state=enabled --no-legend --no-pager | awk '{print $1}' | sort > "$REPO_DIR/packages/services.txt"

log "Validating syntax"
for f in "$REPO_DIR/config/hypr/hyprland.lua" "$REPO_DIR/config/hypr/config/"*.lua; do luac -p "$f"; done
for f in "$REPO_DIR/local/bin/"* "$REPO_DIR/config/hypr/scripts/"*.sh "$REPO_DIR/config/hypr/rotate-monitor.sh"; do bash -n "$f"; done
zsh -n "$REPO_DIR/home/.zshrc"

if "$PUSH"; then
    log "Committing & pushing"
    cd "$REPO_DIR"
    git add -A
    git commit -m "chore(sync): snapshot configs & packages ($(date '+%Y-%m-%d %H:%M'))" || { echo "Nothing to commit."; exit 0; }
    git push
else
    log "Sync complete. Review with: git -C \"$REPO_DIR\" status"
fi
