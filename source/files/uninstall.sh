#!/usr/bin/env bash
# Revient au thème Breeze et retire les fichiers Ayo de l'utilisateur.
set -uo pipefail

DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
need() { command -v "$1" >/dev/null 2>&1; }

if need plasma-apply-lookandfeel; then
    plasma-apply-lookandfeel --apply org.kde.breeze.desktop
fi
if need kwriteconfig6; then
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.breeze
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme Breeze
    kwriteconfig6 --file kdeglobals --group General --key font --delete
    kwriteconfig6 --file kdeglobals --group General --key menuFont --delete
    kwriteconfig6 --file kdeglobals --group General --key toolBarFont --delete
    kwriteconfig6 --file kdeglobals --group General --key smallestReadableFont --delete
    kwriteconfig6 --file kdeglobals --group WM --key activeFont --delete
fi
need qdbus6 && qdbus6 org.kde.KWin /KWin reconfigure >/dev/null 2>&1

# Kvantum : on ne touche à sa config que si Ayo y était choisi
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"
if grep -qs '^theme=Ayo$' "$CONF/Kvantum/kvantum.kvconfig"; then
    need kwriteconfig6 && kwriteconfig6 --file Kvantum/kvantum.kvconfig --group General --key theme --delete
fi
rm -rf "$CONF/Kvantum/Ayo"

rm -rf "$DATA/plasma/desktoptheme/ayo" "$DATA/aurorae/themes/ayo" "$DATA/wallpapers/Ayo" \
       "$DATA/plasma/look-and-feel/org.ayo.desktop" "$DATA/fonts/ayo" \
       "$DATA/color-schemes/Ayo.colors" "$DATA/icons/hicolor/scalable/apps/ayo-logo.svg" \
       "$DATA/konsole/Ayo.colorscheme" "$DATA/konsole/AyoNuit.colorscheme" \
       "$DATA/konsole/Ayo.profile" "$DATA/konsole/Ayo Nuit.profile"

echo "Ayo est désinstallé. Tes anciennes configs restent dans ~/.config/ayo-sauvegarde-*"
echo "Si tes panneaux ont été remplacés, tu peux recopier plasma-org.kde.plasma.desktop-appletsrc"
echo "depuis la sauvegarde puis relancer Plasma : plasmashell --replace &"
echo "Écran de connexion : sudo rm -f /etc/sddm.conf.d/zz-ayo.conf && sudo rm -rf /usr/share/sddm/themes/ayo"
