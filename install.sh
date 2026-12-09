#!/usr/bin/env bash
# Installe le thème Ayo pour KDE Plasma 6, pour l'utilisateur courant (sans sudo).
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"

ask() { # ask "question" -> 0 si oui
    local r
    read -r -p "$1 [o/N] " r || true
    [[ "${r:-}" =~ ^[oOyY]$ ]]
}

need() { command -v "$1" >/dev/null 2>&1; }

echo "== Thème Ayo pour KDE Plasma 6 =="

if ! need plasmashell; then
    echo "Plasma ne semble pas installé (plasmashell introuvable). Je copie quand même les fichiers."
fi

# 1. Sauvegarde de la config actuelle
BACKUP="$CONF/ayo-sauvegarde-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP"
for f in kdeglobals kwinrc plasmarc plasma-org.kde.plasma.desktop-appletsrc plasmashellrc; do
    [[ -f "$CONF/$f" ]] && cp "$CONF/$f" "$BACKUP/"
done
[[ -f "$CONF/Kvantum/kvantum.kvconfig" ]] && cp "$CONF/Kvantum/kvantum.kvconfig" "$BACKUP/"
true
echo "Ta config actuelle est sauvegardée dans : $BACKUP"

# 2. Copie des fichiers
mkdir -p "$DATA/color-schemes" "$DATA/plasma/desktoptheme" "$DATA/aurorae/themes" \
         "$DATA/wallpapers" "$DATA/plasma/look-and-feel" "$DATA/fonts/ayo" \
         "$DATA/icons/hicolor/scalable/apps" "$DATA/konsole"

cp "$DIR/color-schemes/Ayo.colors" "$DATA/color-schemes/"
rm -rf "$DATA/plasma/desktoptheme/ayo" "$DATA/aurorae/themes/ayo" \
       "$DATA/wallpapers/Ayo" "$DATA/plasma/look-and-feel/org.ayo.desktop"
cp -r "$DIR/desktoptheme/ayo" "$DATA/plasma/desktoptheme/ayo"
cp -r "$DIR/aurorae/ayo" "$DATA/aurorae/themes/ayo"
cp -r "$DIR/wallpapers/Ayo" "$DATA/wallpapers/Ayo"
cp -r "$DIR/look-and-feel/org.ayo.desktop" "$DATA/plasma/look-and-feel/org.ayo.desktop"
cp "$DIR"/fonts/*.ttf "$DIR"/fonts/OFL-*.txt "$DATA/fonts/ayo/"
cp "$DIR/icons/ayo-logo.svg" "$DATA/icons/hicolor/scalable/apps/"
# Konsole : couleurs + profils « Ayo » et « Ayo Nuit » (ton profil par défaut ne change pas)
cp "$DIR"/konsole/*.colorscheme "$DIR"/konsole/*.profile "$DATA/konsole/"
# Kvantum : thème « Ayo » pour l'intérieur des applis (activé plus bas, si tu veux)
mkdir -p "$CONF/Kvantum"
rm -rf "$CONF/Kvantum/Ayo"
cp -r "$DIR/kvantum/Ayo" "$CONF/Kvantum/Ayo"
need fc-cache && fc-cache -f "$DATA/fonts" >/dev/null 2>&1 || true
need kbuildsycoca6 && kbuildsycoca6 >/dev/null 2>&1 || true
echo "Fichiers installés dans $DATA"
echo

# 3. Application (optionnelle)
if ask "Appliquer le style Ayo maintenant (couleurs, thème Plasma, bordures de fenêtres, fond d'écran) ?"; then
    need plasma-apply-colorscheme && plasma-apply-colorscheme Ayo || true
    need plasma-apply-desktoptheme && plasma-apply-desktoptheme ayo || true
    if need kwriteconfig6; then
        kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.kwin.aurorae
        kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme __aurorae__svg__ayo
    fi
    if need qdbus6; then
        qdbus6 org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
    elif need dbus-send; then
        dbus-send --session --type=signal /KWin org.kde.KWin.reloadConfig >/dev/null 2>&1 || true
    fi
    need plasma-apply-wallpaperimage && \
        plasma-apply-wallpaperimage "$DATA/wallpapers/Ayo/contents/images/3840x2160.png" || true
    echo "Style appliqué."
fi
echo

if ask "Utiliser les polices Ayo (Nunito pour l'interface, Kalam pour les titres de fenêtres) ?"; then
    if need kwriteconfig6; then
        kwriteconfig6 --file kdeglobals --group General --key font "Nunito,10,-1,5,600,0,0,0,0,0,0,0,0,0,0,1"
        kwriteconfig6 --file kdeglobals --group General --key menuFont "Nunito,10,-1,5,600,0,0,0,0,0,0,0,0,0,0,1"
        kwriteconfig6 --file kdeglobals --group General --key toolBarFont "Nunito,9,-1,5,600,0,0,0,0,0,0,0,0,0,0,1"
        kwriteconfig6 --file kdeglobals --group General --key smallestReadableFont "Nunito,8,-1,5,600,0,0,0,0,0,0,0,0,0,0,1"
        kwriteconfig6 --file kdeglobals --group WM --key activeFont "Kalam,12,-1,5,700,0,0,0,0,0,0,0,0,0,0,1"
        echo "Polices réglées (elles s'appliquent pleinement après une reconnexion)."
    else
        echo "kwriteconfig6 introuvable : règle les polices dans Configuration du système > Texte et polices."
    fi
fi
echo

echo "La disposition Ayo remplace TES PANNEAUX ACTUELS par une barre en haut et un dock flottant."
if ask "Appliquer la disposition Ayo ?"; then
    if need plasma-apply-lookandfeel; then
        plasma-apply-lookandfeel --apply org.ayo.desktop --resetLayout
        need plasma-apply-wallpaperimage && \
            plasma-apply-wallpaperimage "$DATA/wallpapers/Ayo/contents/images/3840x2160.png" || true
    else
        echo "plasma-apply-lookandfeel introuvable : va dans Configuration du système > Thème global > Ayo."
    fi
fi

echo

# Kvantum (optionnel, en dernier : appliquer le thème global remet le style
# des applis par défaut) : boutons, champs, onglets et menus Ayo dans les applis
KVANTUM_OK=false
for d in /usr/lib/qt6/plugins/styles /usr/lib64/qt6/plugins/styles /usr/lib/*/qt6/plugins/styles; do
    ls "$d"/libkvantum* >/dev/null 2>&1 && KVANTUM_OK=true
done
if $KVANTUM_OK; then
    if ask "Habiller aussi l'intérieur des applis avec Kvantum (boutons, champs, onglets, menus) ?"; then
        if need kwriteconfig6; then
            kwriteconfig6 --file Kvantum/kvantum.kvconfig --group General --key theme Ayo
            kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle kvantum
            echo "Kvantum activé. Relance tes applis pour voir le changement."
        else
            echo "kwriteconfig6 introuvable : choisis Ayo dans « Kvantum Manager », puis le style kvantum dans Configuration du système > Style des applications."
        fi
    fi
else
    echo "Kvantum n'est pas installé : les applis gardent le style Breeze aux couleurs Ayo."
    echo "Pour les habiller aussi : installe le paquet kvantum (ex. sudo apt install qt6-style-kvantum), puis relance ./install.sh."
fi
echo

echo "Terminé. Pour l'écran de connexion : sudo ./install-sddm.sh"
echo "Pour revenir en arrière : ./uninstall.sh"
