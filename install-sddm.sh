#!/usr/bin/env bash
# Installe l'écran de connexion Ayo pour SDDM (nécessite sudo).
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST=/usr/share/sddm/themes/ayo

if [[ $EUID -ne 0 ]]; then
    echo "Lance ce script avec sudo : sudo ./install-sddm.sh"
    exit 1
fi

rm -rf "$DEST"
cp -r "$DIR/sddm/ayo" "$DEST"
chmod -R a+rX "$DEST"
echo "Thème copié dans $DEST"

echo "Pour le tester sans te déconnecter :"
echo "  sddm-greeter-qt6 --test-mode --theme $DEST"
echo

read -r -p "L'activer comme écran de connexion ? [o/N] " r || true
if [[ "${r:-}" =~ ^[oOyY]$ ]]; then
    mkdir -p /etc/sddm.conf.d
    printf '[Theme]\nCurrent=ayo\n' > /etc/sddm.conf.d/zz-ayo.conf
    echo "Activé (fichier /etc/sddm.conf.d/zz-ayo.conf). Visible à la prochaine connexion."
    echo "Pour revenir à Breeze : sudo rm /etc/sddm.conf.d/zz-ayo.conf"
fi
