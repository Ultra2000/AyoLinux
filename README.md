# Ayo — thème KDE Plasma 6 (style sketchnote 3D)

Papier pointillé, contours à l'encre et ombres pleines décalées : chaque élément a l'air posé sur la page.

## Aperçus

![Bureau Ayo : barre du haut, fenêtre, réglages rapides et info-bulle](docs/bureau.png)

| Écran de connexion (SDDM) | Écran de démarrage |
|---|---|
| ![Écran de connexion Ayo](docs/connexion.png) | ![Écran de démarrage Ayo](docs/demarrage.png) |

![Style des applis (Kvantum) : boutons, champs, cases, curseurs, listes et menus](docs/applis.png)

> Ces images sont des rendus des vrais fichiers du thème, assemblés hors de KDE : les morceaux SVG
> pour le bureau et les applis, les fichiers QML pour la connexion et le démarrage. Dans Plasma,
> les icônes, le texte des applis et quelques espacements peuvent différer légèrement.

## Contenu

| Dossier | Ce que c'est | Où ça s'installe |
|---|---|---|
| `color-schemes/Ayo.colors` | Couleurs des applis (papier, encre, mandarine pour la sélection) | `~/.local/share/color-schemes/` |
| `desktoptheme/ayo/` | Thème Plasma : panneaux, menus, popups, info-bulles « post-it », boutons, champs de saisie, tâches du dock, listes du lanceur | `~/.local/share/plasma/desktoptheme/` |
| `aurorae/ayo/` | Bordures de fenêtres : barre de titre crème, pastilles colorées, ombre pleine | `~/.local/share/aurorae/themes/` |
| `wallpapers/Ayo/` | Fond d'écran papier avec soleil, nuage et gribouillis | `~/.local/share/wallpapers/` |
| `look-and-feel/org.ayo.desktop/` | Thème global qui regroupe tout + disposition (barre du haut + dock flottant) + écran de démarrage (le logo rebondit, des tuiles se remplissent) | `~/.local/share/plasma/look-and-feel/` |
| `kvantum/Ayo/` | Style des applis (Kvantum) : boutons en relief, champs creusés, onglets, menus, cases à cocher, curseurs | `~/.config/Kvantum/` |
| `konsole/` | Couleurs du terminal : « Ayo » (papier) et « Ayo Nuit » (encre), avec un profil pour chacune | `~/.local/share/konsole/` |
| `sddm/ayo/` | Écran de connexion (QML, Qt 6) | `/usr/share/sddm/themes/` |
| `fonts/` | Kalam, Nunito, Caveat (licence SIL OFL) | `~/.local/share/fonts/ayo/` |
| `src/wallpaper.svg` | Source vectorielle du fond d'écran | — |

## Installation

```bash
git clone https://github.com/Ultra2000/AyoLinux.git && cd AyoLinux
./install.sh            # thème pour ton utilisateur (pose des questions avant chaque changement)
sudo ./install-sddm.sh  # écran de connexion (optionnel)
```

Le script sauvegarde d'abord ta config dans `~/.config/ayo-sauvegarde-<date>/`.
Il te demande ensuite séparément :

1. d'appliquer le style (couleurs, thème Plasma, fenêtres, fond d'écran) ;
2. d'utiliser les polices Ayo ;
3. d'appliquer la disposition Ayo. **Celle-ci remplace tes panneaux actuels.**
4. d'habiller l'intérieur des applis avec Kvantum, s'il est installé (paquet `qt6-style-kvantum` ou `kvantum`).

Tu peux aussi tout choisir à la main dans *Configuration du système* : Couleurs, Thème Plasma, Décorations de fenêtres, Thème global.

Tester l'écran de connexion sans te déconnecter :

```bash
sddm-greeter-qt6 --test-mode --theme /usr/share/sddm/themes/ayo
```

## Désinstaller

```bash
./uninstall.sh
```

## Conseils

- **Icônes** : Ayo ne fournit pas encore son propre jeu d'icônes. Papirus (variante claire) se marie bien avec.
- **Konsole** : *Configuration > Gérer les profils*, choisis « Ayo » ou « Ayo Nuit » et clique sur *Définir par défaut*. Le script ne change pas ton profil tout seul.
- **Style des applis** : avec Kvantum, les applis Qt (Dolphin, Kate, Konsole, Réglages…) prennent les boutons en relief, les champs creusés et les menus Ayo. Sans Kvantum, elles gardent le style Breeze recoloré avec la palette Ayo. Pour revenir à Breeze seulement pour les applis : *Configuration du système > Couleurs et thèmes > Style des applications*.
- **Boutons de fenêtre à gauche (façon maquette)** : Configuration du système > Décorations de fenêtres > Boutons de la barre de titre.
- **Teste d'abord dans une VM** (KDE neon ou Fedora KDE) avant ta machine principale.

## Modifier le thème

Tout est généré par `build.py` (dans le projet source) à partir de quelques constantes : couleurs, épaisseur du trait, décalage de l'ombre, rayons. Change une valeur, relance le script, réinstalle.

## Licences

- Thème : GPL-2.0-or-later
- Fond d'écran : CC-BY-SA-4.0
- Polices Kalam, Nunito, Caveat : SIL Open Font License 1.1 (voir `fonts/OFL-*.txt`)
