# Arch Linux + Hyprland Dotfiles

Centralized end-to-end backup of my Arch Linux setup: Hyprland (`0.57+` Lua), Waybar, Rofi, Kitty, Matugen/Pywal theming, Zsh + Oh My Zsh + Powerlevel10k, Neovim, fonts, wallpapers, SDDM/GRUB themes, and full package manifests.

## Structure

```text
~/.dotfiles/
├── install.sh        # Full fresh-device restore (--all | --packages | --shell | --configs | --assets | --system)
├── sync.sh           # Snapshot live configs & packages back into this repo (add --push to commit & push)
├── packages/         # pacman.txt, aur.txt, flatpak.txt, services.txt, extra-tools.txt
├── home/             # .zshrc, .zshenv, .p10k.zsh, .bashrc, .bash_profile, .profile, .gitconfig
├── config/           # hypr (Lua + hyprlock/hyprpaper), waybar, rofi, kitty, matugen, wal, gtk, qt, nvim, spicetify, ...
├── local/            # Custom ~/.local/bin scripts + ~/.local/share/fonts
├── assets/           # Static wallpapers (~/Pictures/Wallpaper)
└── system/           # /etc/default/grub, SDDM auto_login, Candy SDDM theme, Xenlism-Arch GRUB theme
```

## Setup on a New Arch Device

1. **Install base Arch Linux** (with `networkmanager`, `git`, `grub`, `efibootmgr`, `os-prober`, and a sudo user) and boot into TTY1.
2. **Clone this repo:**
   ```bash
   git clone https://github.com/brii26/arch-dotfiles.git ~/.dotfiles
   cd ~/.dotfiles
   ```
3. **Run the installer:**
   ```bash
   chmod +x install.sh sync.sh
   ./install.sh
   ```
   *(Or run stages individually: `./install.sh --packages`, `--shell`, `--configs`, `--assets`, `--system`.)*
4. **Optional extra dev tools** (listed in `packages/extra-tools.txt`):
   - `pipx install hyprconf2lua`
   - `uv tool install graphifyy`
   - `npm i -g pnpm @openai/codex @google/gemini-cli n8n`
5. **Reboot** — TTY1 auto-starts `start-hyprland`. Press `Super+W` to pick a wallpaper and regenerate all Matugen/Pywal colors.

## Refresh Backup Before Windows Updates

```bash
dot-sync          # or ~/.dotfiles/sync.sh (use --push to commit & push)
```

## GRUB Disappeared After a Windows Update?

Windows updates usually overwrite the UEFI boot entry rather than wiping your Linux partition. Boot an Arch Live ISO and restore GRUB in 4 commands (replace `<ROOT_PART>` and `<EFI_PART>` from `lsblk -f`):

```bash
mount /dev/<ROOT_PART> /mnt
mount /dev/<EFI_PART> /mnt/boot/efi   # or /mnt/boot if ESP is mounted there
arch-chroot /mnt grub-install --target=x86_64-efi --efi-directory=/boot/efi --bootloader-id=GRUB
arch-chroot /mnt grub-mkconfig -o /boot/grub/grub.cfg
```

Then `umount -R /mnt && reboot`.
