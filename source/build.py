#!/usr/bin/env python3
"""Génère le pack de thème KDE Plasma 6 « Ayo » (style sketchnote 3D).

Toutes les pièces graphiques sont produites ici à partir de la même géométrie :
contour encre + ombre pleine décalée vers le bas-droite, sans flou.
"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out" / "ayo-kde-theme"
FONTS_SRC = Path("/tmp/fonts")

# Palette (identique aux maquettes)
INK = "#22223A"
PAPER = "#FBF7EE"
WHITE = "#FFFFFF"
MANDARINE = "#FF8A3D"
LAGON = "#2BB3A3"
BEURRE = "#FFD86B"
LILAS = "#B9A6F5"
ROSE = "#FF9FB2"
POSTIT = "#FFE58F"
TITRE = "#FFF1E2"

AUTHOR = {"Name": "Fréjus Bouraima", "Email": ""}
VERSION = "1.0"


def f(v):
    return f"{v:g}"


def write(path, text):
    path = OUT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    # newline="\n" : fins de ligne Unix même si le build tourne sous Windows
    path.write_text(text, encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------
# Cadres 9 parties (FrameSvg) : contour + ombre pleine
# ---------------------------------------------------------------------------

def _arc(r, x, y):
    return f"A{f(r)},{f(r)} 0 0 1 {f(x)},{f(y)}" if r > 0 else f"L{f(x)},{f(y)}"


def _rect(x, y, w, h):
    if w <= 0 or h <= 0:
        return None
    return f"M{f(x)},{f(y)} h{f(w)} v{f(h)} h{f(-w)} Z"


def frame_pieces(rt, rb, b, s, fill, ink=INK, edge=8):
    """Retourne {nom_piece: (largeur, hauteur, [(couleur, path), ...])}.

    rt / rb : rayon des coins hauts / bas ; b : épaisseur du contour ;
    s : décalage de l'ombre pleine (vers la droite et le bas).
    """
    K = max(max(rt, rb) + s, b + s + 1)
    R = K - s  # bord droit de la carte dans les pièces de droite
    B = K - s  # bord bas de la carte dans les pièces du bas
    E = edge
    p = {}

    r = rt
    ri = max(r - b, 0)
    p["topleft"] = (K, K, [
        (ink, f"M0,{f(K)} V{f(r)} {_arc(r, r, 0)} H{f(K)} V{f(K)} Z"),
        (fill, f"M{f(b)},{f(K)} V{f(b + ri)} {_arc(ri, b + ri, b)} H{f(K)} V{f(K)} Z"),
    ])
    p["topright"] = (K, K, [
        (ink, f"M0,{f(s)} H{f(K - r)} {_arc(r, K, s + r)} V{f(K)} H0 Z") if s > 0 else None,
        (ink, f"M0,0 H{f(R - r)} {_arc(r, R, r)} V{f(K)} H0 Z"),
        (fill, f"M0,{f(b)} H{f(R - b - ri)} {_arc(ri, R - b, b + ri)} V{f(K)} H0 Z"),
    ])
    r = rb
    ri = max(r - b, 0)
    p["bottomleft"] = (K, K, [
        (ink, f"M{f(s)},0 H{f(K)} V{f(K)} H{f(s + r)} {_arc(r, s, K - r)} Z") if s > 0 else None,
        (ink, f"M0,0 H{f(K)} V{f(B)} H{f(r)} {_arc(r, 0, B - r)} Z"),
        (fill, f"M{f(b)},0 H{f(K)} V{f(B - b)} H{f(b + ri)} {_arc(ri, b, B - b - ri)} Z"),
    ])
    p["bottomright"] = (K, K, [
        (ink, f"M0,0 H{f(K)} V{f(K - r)} {_arc(r, K - r, K)} H0 Z") if s > 0 else None,
        (ink, f"M0,0 H{f(R)} V{f(B - r)} {_arc(r, R - r, B)} H0 Z"),
        (fill, f"M0,0 H{f(R - b)} V{f(B - b - ri)} {_arc(ri, R - b - ri, B - b)} H0 Z"),
    ])
    p["top"] = (E, K, [(ink, _rect(0, 0, E, b)), (fill, _rect(0, b, E, K - b))])
    p["bottom"] = (E, K, [(fill, _rect(0, 0, E, B - b)), (ink, _rect(0, B - b, E, K - B + b))])
    p["left"] = (K, E, [(ink, _rect(0, 0, b, E)), (fill, _rect(b, 0, K - b, E))])
    p["right"] = (K, E, [(fill, _rect(0, 0, R - b, E)), (ink, _rect(R - b, 0, K - R + b, E))])
    p["center"] = (E, E, [(fill, _rect(0, 0, E, E))])
    for k, (w, h, shapes) in p.items():
        p[k] = (w, h, [sh for sh in shapes if sh and sh[1]])
    return p, K


def _fill(c):
    """'#RRGGBB' ou '#RRGGBB@opacité' -> attributs de remplissage."""
    if "@" in c:
        c, op = c.split("@")
        return f'fill="{c}" fill-opacity="{op}"'
    return f'fill="{c}"'


def frame_svg(groups, extra="", elements=()):
    """groups : liste de (prefixe, pieces, marges dict|None[, retraits dict|None]).

    Les retraits (hint-*-inset) disent de combien un cadre « anneau » déborde
    autour de l'élément (survol, focus). elements : éléments simples
    [(id, largeur, hauteur, contenu_svg)] placés sous les cadres.
    """
    body = []
    y = 0
    width = 0
    for group in groups:
        prefix, pieces, margins = group[:3]
        insets = group[3] if len(group) > 3 else None
        x = 0
        row_h = 0
        for name in ["topleft", "top", "topright", "left", "center", "right",
                     "bottomleft", "bottom", "bottomright"]:
            w, h, shapes = pieces[name]
            inner = [f'<rect width="{f(w)}" height="{f(h)}" fill="#000000" fill-opacity="0"/>']
            inner += [f'<path d="{d}" {_fill(c)}' + (' fill-rule="evenodd"' if " M" in d else "") + "/>"
                      for c, d in shapes]
            body.append(f'<g id="{prefix}{name}" transform="translate({f(x)},{f(y)})">'
                        + "".join(inner) + "</g>")
            x += w + 10
            row_h = max(row_h, h)
        for kind, hints in (("margin", margins), ("inset", insets)):
            for side, val in (hints or {}).items():
                ww, hh = (1, val) if side in ("top", "bottom") else (val, 1)
                body.append(f'<rect id="{prefix}hint-{side}-{kind}" x="{f(x)}" y="{f(y)}" '
                            f'width="{f(ww)}" height="{f(hh)}" fill="none"/>')
                x += max(ww, 1) + 10
        width = max(width, x)
        y += row_h + 20
    if elements:
        x, row_h = 0, 0
        for eid, w, h, inner in elements:
            body.append(_element(eid, x, y, w, h, inner))
            x += w + 10
            row_h = max(row_h, h)
        width = max(width, x)
        y += row_h
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{f(width)}" height="{f(y)}" '
            f'viewBox="0 0 {f(width)} {f(y)}">\n' + "\n".join(body) + extra + "\n</svg>\n")


def plasma_frame(rt, rb, b, s, fill, pad):
    pieces, K = frame_pieces(rt, rb, b, s, fill)
    margins = {"top": b + pad, "left": b + pad, "right": b + s + pad, "bottom": b + s + pad}
    return frame_svg([("", pieces, margins)])


# ---------------------------------------------------------------------------
# Cadres à couches : boutons, champs, tâches du dock, éléments de liste
# ---------------------------------------------------------------------------
# Un cadre est un empilement de rectangles arrondis, chacun donné par ses
# retraits depuis les bords du cadre : (gauche, haut, droite, bas, rayon).
# Un calque peut avoir un trou (rectangle intérieur) pour dessiner un anneau.

PIECE_E = 8  # taille des pièces étirables (bords et centre)


def _rr_cells(L, T, R, B, rect):
    """Découpe un rectangle arrondi en 9 tracés (coordonnées locales de chaque pièce).

    Chaque coin arrondi doit tenir dans sa pièce de coin : il + r <= L, etc.
    """
    E = PIECE_E
    il, it, ir, ib, r = rect
    xr, yb = R - ir, B - ib  # bord droit / bas dans les pièces de droite / du bas
    return {
        "topleft": f"M{f(il)},{f(T)} V{f(it + r)} {_arc(r, il + r, it)} H{f(L)} V{f(T)} Z",
        "top": f"M0,{f(it)} H{f(E)} V{f(T)} H0 Z",
        "topright": f"M0,{f(it)} H{f(xr - r)} {_arc(r, xr, it + r)} V{f(T)} H0 Z",
        "left": f"M{f(il)},0 H{f(L)} V{f(E)} H{f(il)} Z",
        "center": f"M0,0 H{f(E)} V{f(E)} H0 Z",
        "right": f"M0,0 H{f(xr)} V{f(E)} H0 Z",
        "bottomleft": f"M{f(il)},0 H{f(L)} V{f(yb)} H{f(il + r)} {_arc(r, il, yb - r)} Z",
        "bottom": f"M0,0 H{f(E)} V{f(yb)} H0 Z",
        "bottomright": f"M0,0 H{f(xr)} V{f(yb - r)} {_arc(r, xr - r, yb)} H0 Z",
    }


def layered_pieces(K, layers):
    """layers : [(couleur, rect_exterieur, rect_interieur | None)] -> pièces pour frame_svg."""
    E = PIECE_E
    sizes = {"topleft": (K, K), "top": (E, K), "topright": (K, K), "left": (K, E), "center": (E, E),
             "right": (K, E), "bottomleft": (K, K), "bottom": (E, K), "bottomright": (K, K)}
    p = {name: (w, h, []) for name, (w, h) in sizes.items()}
    for color, outer, inner in layers:
        for rect in (outer, inner):
            if rect:
                il, it, ir, ib, r = rect
                assert max(il, ir) + r <= K and max(it, ib) + r <= K, (rect, K)
        o = _rr_cells(K, K, K, K, outer)
        i = _rr_cells(K, K, K, K, inner) if inner else None
        for name in p:
            if i and name == "center":
                continue  # le trou de l'anneau couvre tout le centre
            p[name][2].append((color, o[name] + (" " + i[name] if i else "")))
    return p


def raised(b, s, r, fill, ink=INK):
    """Carte en relief : ombre pleine décalée de s, contour b, coins r."""
    return [(ink, (s, s, 0, 0, r), None),
            (ink, (0, 0, s, s, r), None),
            (fill, (b, b, s + b, s + b, max(r - b, 0)), None)]


def sunk(b, s, r, fill, ink=INK):
    """Même carte enfoncée : décalée de s vers le bas-droite, sans ombre."""
    return [(ink, (s, s, 0, 0, r), None),
            (fill, (s + b, s + b, b, b, max(r - b, 0)), None)]


def ring(w, g, s, r, color):
    """Anneau de largeur w, à g pixels autour d'une carte de rayon r (ombre s).

    Le cadre déborde de t = g + w autour de l'élément : marges et retraits = t.
    """
    t = g + w
    layer = (color, (0, 0, s, s, r + t), (w, w, s + w, s + w, r + g))
    return [layer], t


def outset(t):
    return {side: t for side in ("top", "left", "right", "bottom")}


def content_margins(b, s, pad, pressed=False):
    near, far = b + pad, b + s + pad
    if pressed:
        near, far = far, near
    return {"top": near, "left": near, "right": far, "bottom": far}


def _element(eid, x, y, w, h, inner):
    """Élément simple : un rectangle transparent fixe sa taille, que Plasma lit comme taille naturelle."""
    return (f'<g id="{eid}" transform="translate({f(x)},{f(y)})">'
            f'<rect width="{f(w)}" height="{f(h)}" fill="#000000" fill-opacity="0"/>{inner}</g>')


def elements_svg(elements):
    """SVG fait seulement d'éléments simples : [(id, largeur, hauteur, contenu_svg)]."""
    return frame_svg([], elements=elements)


# Bouton rond (curseur, interrupteur, radio) dans une boîte de 24 :
# face centrée en 11, ombre pleine décalée de 2, anneau de survol / focus autour.
KNOB_BOX = 24
KNOB_SHADOW = f'<circle cx="13" cy="13" r="9" fill="{INK}"/>'


def knob(fill, pressed=False):
    d = 2 if pressed else 0
    return f'<circle cx="{11 + d}" cy="{11 + d}" r="8" fill="{fill}" stroke="{INK}" stroke-width="2"/>'


def knob_ring(color):
    return f'<circle cx="11" cy="11" r="10.5" fill="none" stroke="{color}" stroke-width="2"/>'


def rail(r, fill):
    """Rail creusé (interrupteur, curseur, progression) : contour encre, coins r."""
    return layered_pieces(r, [(INK, (0, 0, 0, 0, r), None), (fill, (2, 2, 2, 2, r - 2), None)])


def bar_pieces(h, at_bottom):
    """Trait mandarine de h px aux bouts arrondis, dans la rangée du bas (ou du haut) d'un cadre."""
    E, q = PIECE_E, h / 2
    left = f"M{f(q)},0 H{f(h)} V{f(h)} H{f(q)} A{f(q)},{f(q)} 0 0 1 0,{f(q)} A{f(q)},{f(q)} 0 0 1 {f(q)},0 Z"
    mid = f"M0,0 H{f(E)} V{f(h)} H0 Z"
    right = f"M0,0 H{f(q)} A{f(q)},{f(q)} 0 0 1 {f(h)},{f(q)} A{f(q)},{f(q)} 0 0 1 {f(q)},{f(h)} H0 Z"
    row = "bottom" if at_bottom else "top"
    sizes = {"topleft": (h, h), "top": (E, h), "topright": (h, h), "left": (h, E), "center": (E, E),
             "right": (h, E), "bottomleft": (h, h), "bottom": (E, h), "bottomright": (h, h)}
    shapes = {f"{row}left": left, row: mid, f"{row}right": right}
    return {n: (w, hh, [(MANDARINE, shapes[n])] if n in shapes else []) for n, (w, hh) in sizes.items()}


def build_small_controls():
    """Cases à cocher, radio, interrupteur, curseur, défilement, onglets, progression, en-têtes."""
    base = "desktoptheme/ayo/widgets"
    B = KNOB_BOX
    PAPER_DARK = "#F4EEE1"

    # Case à cocher : Plasma dessine la case avec button.svg (cadre « normal ») et pose
    # l'élément « checkbox » par-dessus quand c'est coché (à 50 % si partiel).
    # La face du bouton occupe le haut-gauche ; l'ombre prend le bas-droite.
    write(f"{base}/checkmarks.svg", elements_svg([
        ("checkbox", 16, 16, f'<path d="M3.6,7 L6,9.6 L10.6,4" fill="none" stroke="{INK}" '
                             f'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'),
    ]))

    # Bouton radio : éléments empilés de même taille
    write(f"{base}/radiobutton.svg", elements_svg([
        ("hint-size", B, B, ""),
        ("shadow", B, B, KNOB_SHADOW),
        ("normal", B, B, knob(WHITE)),
        ("checked", B, B, knob(WHITE)),
        ("hover", B, B, knob_ring(LAGON)),
        ("focus", B, B, knob_ring(MANDARINE)),
        ("symbol", B, B, f'<circle cx="11" cy="11" r="4.2" fill="{MANDARINE}" stroke="{INK}" stroke-width="1.6"/>'),
    ]))

    # Interrupteur : rail de 18 creusé, mandarine quand actif ; bouton rond en relief
    write(f"{base}/switch.svg", frame_svg([
        ("inactive-", rail(9, PAPER_DARK), None),
        ("active-", rail(9, MANDARINE), None),
    ], elements=[
        ("hint-bar-size", 40, 18, ""),
        ("handle", B, B, knob(WHITE)),
        ("handle-active", B, B, knob(WHITE)),
        ("handle-hover", B, B, knob(TITRE)),
        ("handle-pressed", B, B, knob(WHITE, pressed=True)),
        ("handle-shadow", B, B, KNOB_SHADOW),
        ("handle-focus", B, B, knob_ring(MANDARINE)),
    ]))

    # Curseur : rail de 8, partie remplie mandarine, même bouton rond
    handles = []
    for o in ("horizontal", "vertical"):
        handles += [(f"{o}-slider-handle", B, B, knob(WHITE)),
                    (f"{o}-slider-shadow", B, B, KNOB_SHADOW),
                    (f"{o}-slider-hover", B, B, knob_ring(LAGON)),
                    (f"{o}-slider-focus", B, B, knob_ring(MANDARINE))]
    write(f"{base}/slider.svg", frame_svg([
        ("groove-", rail(4, PAPER_DARK), None),
        ("groove-highlight-", rail(4, MANDARINE), None),
    ], elements=handles))

    # Barre de défilement (12 px) : pastille encre discrète, mandarine cernée au survol
    k = 6
    track = [(INK + "@0.07", (1, 1, 1, 1, 5), None)]
    thumb = [(INK + "@0.45", (3, 3, 3, 3, 3), None)]
    thumb_hover = [(INK, (2, 2, 2, 2, 4), None), (MANDARINE, (3.5, 3.5, 3.5, 3.5, 2.5), None)]
    write(f"{base}/scrollbar.svg", frame_svg([
        ("background-vertical-", layered_pieces(k, track), None),
        ("background-horizontal-", layered_pieces(k, track), None),
        ("slider-", layered_pieces(k, thumb), None),
        ("mouseover-slider-", layered_pieces(k, thumb_hover), None),
    ], elements=[("hint-scrollbar-size", 12, 12, "")]))

    # Onglet actif : trait mandarine sous l'onglet (au-dessus quand les onglets sont en bas)
    write(f"{base}/tabbar.svg", frame_svg([
        ("north-active-tab-", bar_pieces(5, at_bottom=True), None),
        ("south-active-tab-", bar_pieces(5, at_bottom=False), None),
    ]))

    # Barre de progression : rail de 10 creusé, remplissage mandarine
    write(f"{base}/bar_meter_horizontal.svg", frame_svg([
        ("bar-inactive-", rail(5, PAPER_DARK), None),
        ("bar-active-", rail(5, MANDARINE), None),
    ]))

    # En-têtes et pieds des popups : bandeau crème cerné d'encre
    write(f"{base}/plasmoidheading.svg", frame_svg([
        ("header-", rail(8, TITRE), None),
        ("footer-", rail(8, TITRE), None),
    ]))


def build_controls():
    """Boutons, champs de saisie, tâches du dock et éléments de liste."""
    base = "desktoptheme/ayo/widgets"

    # Boutons : carte blanche en relief, enfoncée au clic ; survol/focus = anneau autour.
    # Coins de 8 px au plus : Plasma dessine aussi les cases à cocher (16 px) avec ce cadre.
    b, s, r, pad = 2, 2, 6, 4
    K = r + s
    # l'anneau entoure tout le bouton, ombre comprise, sinon l'ombre le cache en bas à droite
    hover, t = ring(2, 1, 0, r, LAGON)
    focus, _ = ring(2, 1, 0, r, MANDARINE)
    Kr = r + t
    write(f"{base}/button.svg", frame_svg([
        ("normal-", layered_pieces(K, raised(b, s, r, WHITE)), content_margins(b, s, pad)),
        ("pressed-", layered_pieces(K, sunk(b, s, r, "#F4EEE1")), content_margins(b, s, pad, True)),
        ("toolbutton-hover-", layered_pieces(K, raised(b, s, r, TITRE)), content_margins(b, s, pad)),
        ("hover-", layered_pieces(Kr, hover), outset(t), outset(t)),
        ("focus-", layered_pieces(Kr, focus), outset(t), outset(t)),
    ]))

    # Champs de saisie : papier « creusé » (ombre intérieure en haut à gauche)
    b, r, pad, sh = 2, 8, 5, 3
    K = r + sh + 2
    field = [(INK, (0, 0, 0, 0, r), None),
             (PAPER, (b, b, b, b, r - b), None),
             (INK + "@0.14", (b, b, b, b, r - b), None),
             (PAPER, (b + sh, b + sh, b, b, r - b), None)]
    hover, t = ring(2, 1, 0, r, LAGON)
    focus, _ = ring(2, 1, 0, r, MANDARINE)
    Kr = r + t
    write(f"{base}/lineedit.svg", frame_svg([
        ("base-", layered_pieces(K, field), {side: b + pad for side in ("top", "left", "right", "bottom")}),
        ("hover-", layered_pieces(Kr, hover), outset(t), outset(t)),
        ("focus-", layered_pieces(Kr, focus), outset(t), outset(t)),
    ]))

    # Tâches du dock : tuile en relief au survol, beurre pour la fenêtre active,
    # rose quand une appli demande l'attention, contour léger si réduite.
    # Mêmes marges partout pour que l'icône ne bouge pas d'un état à l'autre.
    b, s, r, pad = 3, 4, 12, 4
    K = r + s
    m = content_margins(b, s, pad)
    minimized = [(INK + "@0.35", (0, 0, s, s, r), (2, 2, s + 2, s + 2, r - 2))]
    write(f"{base}/tasks.svg", frame_svg([
        ("normal-", layered_pieces(K, []), m),
        ("hover-", layered_pieces(K, raised(b, s, r, WHITE)), m),
        ("focus-", layered_pieces(K, raised(b, s, r, BEURRE)), m),
        ("focus-hover-", layered_pieces(K, raised(b, s, r, BEURRE)), m),
        ("attention-", layered_pieces(K, raised(b, s, r, ROSE)), m),
        ("attention-hover-", layered_pieces(K, raised(b, s, r, ROSE)), m),
        ("minimized-", layered_pieces(K, minimized), m),
    ]))

    # Éléments de liste (lanceur, menus Plasma) : crème au survol, mandarine sélectionné
    b, s, r, pad = 2, 3, 8, 4
    K = r + s
    m = content_margins(b, s, pad)
    write(f"{base}/viewitem.svg", frame_svg([
        ("normal-", layered_pieces(K, []), m),
        ("hover-", layered_pieces(K, raised(b, s, r, TITRE)), m),
        ("selected-", layered_pieces(K, raised(b, s, r, MANDARINE)), m),
        ("selected+hover-", layered_pieces(K, raised(b, s, r, MANDARINE)), m),
    ]))


# ---------------------------------------------------------------------------
# Schéma de couleurs
# ---------------------------------------------------------------------------

def rgb(h):
    h = h.lstrip("#")
    return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def color_scheme():
    ink, paper, white = rgb(INK), rgb(PAPER), rgb(WHITE)
    common = {
        "DecorationFocus": rgb(MANDARINE),
        "DecorationHover": rgb(LAGON),
        "ForegroundActive": rgb("#B4400E"),
        "ForegroundInactive": "90,90,112",
        "ForegroundLink": "19,118,107",
        "ForegroundNegative": "192,57,43",
        "ForegroundNeutral": "168,90,0",
        "ForegroundNormal": ink,
        "ForegroundPositive": "30,123,69",
        "ForegroundVisited": "110,80,180",
    }
    sets = {
        "Window": (paper, "244,238,225"),
        "View": (white, paper),
        "Button": (white, "244,238,225"),
        "Header": (rgb(TITRE), "255,233,210"),
        "Tooltip": (rgb(POSTIT), "255,236,170"),
        "Selection": (rgb(MANDARINE), "255,160,100"),
    }
    out = ["[ColorEffects:Disabled]", "Color=56,56,56", "ColorAmount=0", "ColorEffect=0",
           "ContrastAmount=0.55", "ContrastEffect=1", "IntensityAmount=0.1", "IntensityEffect=2", "",
           "[ColorEffects:Inactive]", "ChangeSelectionColor=true", "Color=112,111,110",
           "ColorAmount=0.025", "ColorEffect=2", "ContrastAmount=0.1", "ContrastEffect=2",
           "Enable=false", "IntensityAmount=0", "IntensityEffect=0", ""]
    for name, (bg, alt) in sets.items():
        out.append(f"[Colors:{name}]")
        out.append(f"BackgroundAlternate={alt}")
        out.append(f"BackgroundNormal={bg}")
        for k, v in common.items():
            out.append(f"{k}={v}")
        out.append("")
        if name == "Header":
            out.append("[Colors:Header][Inactive]")
            out.append(f"BackgroundAlternate={paper}")
            out.append(f"BackgroundNormal={paper}")
            for k, v in common.items():
                out.append(f"{k}={v}")
            out.append("")
    # Zones « complémentaires » (OSD, écran de verrouillage) : papier sur encre.
    # Toutes les couleurs de texte sont éclaircies pour rester lisibles sur l'encre
    # (contraste ≥ 4,5:1 sur INK).
    complementary = {
        **common,
        "ForegroundActive": rgb(MANDARINE),
        "ForegroundInactive": "190,188,204",
        "ForegroundLink": "110,215,200",
        "ForegroundNegative": "255,128,112",
        "ForegroundNeutral": rgb(BEURRE),
        "ForegroundNormal": paper,
        "ForegroundPositive": "120,215,140",
        "ForegroundVisited": rgb(LILAS),
    }
    out.append("[Colors:Complementary]")
    out.append("BackgroundAlternate=48,48,74")
    out.append(f"BackgroundNormal={ink}")
    for k, v in complementary.items():
        out.append(f"{k}={v}")
    out.append("")
    out += ["[General]", "ColorScheme=Ayo", "Name=Ayo", "shadeSortColumn=true", "",
            "[KDE]", "contrast=4", "",
            "[WM]", f"activeBackground={rgb(TITRE)}", "activeBlend=255,255,255",
            f"activeForeground={ink}", f"inactiveBackground={paper}",
            "inactiveBlend=255,255,255", "inactiveForeground=90,90,112", ""]
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Thème Plasma (desktoptheme)
# ---------------------------------------------------------------------------

def build_desktoptheme(colors):
    base = "desktoptheme/ayo"
    write(f"{base}/metadata.json", json.dumps({
        "KPlugin": {
            "Authors": [AUTHOR], "Category": "",
            "Description": "Papier, encre et ombres pleines : le style sketchnote 3D d'Ayo.",
            "EnabledByDefault": True, "Id": "ayo", "License": "GPL-2.0-or-later",
            "Name": "Ayo", "Version": VERSION, "Website": ""},
        "X-Plasma-API": "5.0"}, ensure_ascii=False, indent=4) + "\n")
    write(f"{base}/colors", colors)
    # Panneaux : blanc, coins très ronds, petite ombre
    write(f"{base}/widgets/panel-background.svg", plasma_frame(16, 16, 3, 5, WHITE, 4))
    # Popups (menus, lanceur, calendrier…)
    write(f"{base}/dialogs/background.svg", plasma_frame(18, 18, 3, 7, WHITE, 8))
    # Widgets posés sur le bureau
    write(f"{base}/widgets/background.svg", plasma_frame(18, 18, 3, 7, WHITE, 10))
    # Info-bulles façon post-it
    write(f"{base}/widgets/tooltip.svg", plasma_frame(10, 10, 3, 4, POSTIT, 6))
    build_controls()
    build_small_controls()


# ---------------------------------------------------------------------------
# Décoration de fenêtres Aurorae
# ---------------------------------------------------------------------------

B_WIN, S_WIN, R_WIN = 3, 6, 14


def build_aurorae():
    base = "aurorae/ayo"
    act, _ = frame_pieces(R_WIN, B_WIN, B_WIN, S_WIN, TITRE)
    ina, _ = frame_pieces(R_WIN, B_WIN, B_WIN, S_WIN, PAPER, ink="#4A4A62")
    maxi, _ = frame_pieces(0, 0, 0, 0, TITRE)
    maxi_ina, _ = frame_pieces(0, 0, 0, 0, PAPER)
    write(f"{base}/decoration.svg", frame_svg([
        ("decoration-", act, None),
        ("decoration-inactive-", ina, None),
        ("decoration-maximized-", maxi, None),
        ("decoration-maximized-inactive-", maxi_ina, None),
    ]))

    glyphs = {
        "close": '<path d="M8,8 L14,14 M14,8 L8,14" fill="none" stroke="{ink}" stroke-width="2.2" stroke-linecap="round"/>',
        "minimize": '<path d="M7.5,11 H14.5" fill="none" stroke="{ink}" stroke-width="2.2" stroke-linecap="round"/>',
        "maximize": '<rect x="7.5" y="7.5" width="7" height="7" rx="1.2" fill="none" stroke="{ink}" stroke-width="2"/>',
        "restore": '<rect x="9" y="7" width="6" height="6" rx="1" fill="none" stroke="{ink}" stroke-width="1.8"/>'
                   '<rect x="7" y="9" width="6" height="6" rx="1" fill="{fill}" stroke="{ink}" stroke-width="1.8"/>',
    }
    colors = {"close": MANDARINE, "minimize": BEURRE, "maximize": LAGON, "restore": LAGON}

    def state(prefix, fill, glyph, ink=INK, pressed=False, opacity=1.0, shadow=True):
        dx = 1.5 if pressed else 0
        parts = ['<rect width="22" height="22" fill="#000000" fill-opacity="0"/>']
        if shadow and not pressed:
            parts.append(f'<circle cx="12.5" cy="12.5" r="8" fill="{ink}"/>')
        parts.append(f'<g transform="translate({dx},{dx})">'
                     f'<circle cx="11" cy="11" r="8" fill="{fill}" stroke="{ink}" stroke-width="2.4"/>'
                     + (glyph.format(ink=ink, fill=fill) if glyph else "") + "</g>")
        op = f' opacity="{opacity}"' if opacity < 1 else ""
        return f'<g id="{prefix}-center" transform="translate(0,0)"{op}>' + "".join(parts) + "</g>"

    for name in ["close", "minimize", "maximize", "restore"]:
        c, g = colors[name], glyphs[name]
        items = [
            state("active", c, None),
            state("hover", c, g),
            state("pressed", c, g, pressed=True),
            state("inactive", PAPER, None, ink="#4A4A62"),
            state("deactivated", PAPER, None, ink="#4A4A62", opacity=0.4),
        ]
        # chaque état dans sa propre zone, pour des bornes nettes
        placed = []
        for i, it in enumerate(items):
            placed.append(it.replace('transform="translate(0,0)"', f'transform="translate({i * 30},0)"', 1))
        write(f"{base}/{name}.svg",
              '<svg xmlns="http://www.w3.org/2000/svg" width="150" height="22" viewBox="0 0 150 22">\n'
              + "\n".join(placed) + "\n</svg>\n")

    write(f"{base}/ayorc", f"""[General]
ActiveTextColor={rgb(INK)}
InactiveTextColor=90,90,112
TitleAlignment=Center
TitleVerticalAlignment=Center
Animation=120
UseTextShadow=false
Shadow=false

[Layout]
BorderLeft={B_WIN}
BorderRight={B_WIN}
BorderBottom={B_WIN}
TitleEdgeTop=7
TitleEdgeBottom=7
TitleEdgeLeft=14
TitleEdgeRight=14
TitleEdgeTopMaximized=4
TitleEdgeBottomMaximized=4
TitleEdgeLeftMaximized=10
TitleEdgeRightMaximized=10
TitleBorderLeft=10
TitleBorderRight=10
TitleHeight=24
ButtonWidth=22
ButtonHeight=22
ButtonSpacing=8
ButtonMarginTop=1
ExplicitButtonSpacer=10
PaddingTop=0
PaddingLeft=0
PaddingRight={S_WIN}
PaddingBottom={S_WIN}
""")
    write(f"{base}/metadata.desktop", f"""[Desktop Entry]
Name=Ayo
Comment=Bordures encre, pastilles colorées et ombre pleine (style sketchnote 3D)
X-KDE-PluginInfo-Author={AUTHOR['Name']}
X-KDE-PluginInfo-Name=ayo
X-KDE-PluginInfo-Version={VERSION}
X-KDE-PluginInfo-License=GPL-2.0-or-later
""")


# ---------------------------------------------------------------------------
# Fond d'écran (SVG, rastérisé ensuite par check.py)
# ---------------------------------------------------------------------------

def wallpaper_svg(w=3840, h=2160, doodles=True):
    sc = w / 3840
    step = 48 * sc
    parts = [f'<rect width="{w}" height="{h}" fill="{PAPER}"/>']
    dots = []
    y = step / 2
    while y < h:
        x = step / 2
        while x < w:
            dots.append(f'<circle cx="{f(round(x, 1))}" cy="{f(round(y, 1))}" r="{f(round(2.4 * sc, 2))}"/>')
            x += step
        y += step
    parts.append(f'<g fill="{INK}" fill-opacity="0.13">' + "".join(dots) + "</g>")
    if doodles:
        t = lambda v: f(round(v * sc, 1))
        sw = t(7)
        # soleil souriant en haut à droite
        cx, cy, r = 3300, 430, 118
        rays = []
        for i in range(8):
            import math
            a = i * math.pi / 4
            x1, y1 = cx + math.cos(a) * (r + 40), cy + math.sin(a) * (r + 40)
            x2, y2 = cx + math.cos(a) * (r + 95), cy + math.sin(a) * (r + 95)
            rays.append(f"M{t(x1)},{t(y1)} L{t(x2)},{t(y2)}")
        parts.append(f'<g fill="none" stroke="{INK}" stroke-width="{sw}" stroke-linecap="round">'
                     f'<circle cx="{t(cx + 14)}" cy="{t(cy + 14)}" r="{t(r)}" fill="{INK}" stroke="none"/>'
                     f'<circle cx="{t(cx)}" cy="{t(cy)}" r="{t(r)}" fill="{BEURRE}"/>'
                     f'<path d="{" ".join(rays)}"/>'
                     f'<path d="M{t(cx - 52)},{t(cy - 10)} q{t(16)},{t(-20)} {t(32)},0 '
                     f'M{t(cx + 20)},{t(cy - 10)} q{t(16)},{t(-20)} {t(32)},0 '
                     f'M{t(cx - 44)},{t(cy + 38)} q{t(44)},{t(44)} {t(88)},0"/></g>')
        # nuage
        nx, ny = 2700, 640
        cloud = (f"M{t(nx)},{t(ny + 130)} h{t(330)} a{t(70)},{t(70)} 0 0 0 {t(0)},{t(-140)} "
                 f"a{t(105)},{t(105)} 0 0 0 {t(-200)},{t(-30)} a{t(80)},{t(80)} 0 0 0 {t(-130)},{t(170)} z")
        parts.append(f'<g stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round">'
                     f'<path d="{cloud}" fill="{INK}" transform="translate({t(12)},{t(12)})"/>'
                     f'<path d="{cloud}" fill="{WHITE}"/></g>')
        # vague turquoise en bas à gauche
        wx, wy = 260, 1800
        wave = f"M{t(wx)},{t(wy)} " + " ".join(
            f"q{t(55)},{t(-70 if i % 2 == 0 else 70)} {t(110)},0" for i in range(8))
        parts.append(f'<path d="{wave}" fill="none" stroke="{LAGON}" stroke-width="{t(12)}" stroke-linecap="round"/>')
        # petites croix lilas et mandarine
        for (x, y_, c) in [(520, 420, LILAS), (3500, 1650, MANDARINE), (1900, 1950, LILAS), (3000, 1100, ROSE)]:
            parts.append(f'<path d="M{t(x - 22)},{t(y_)} h{t(44)} M{t(x)},{t(y_ - 22)} v{t(44)}" '
                         f'stroke="{c}" stroke-width="{t(10)}" stroke-linecap="round"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            + "".join(parts) + "</svg>\n")


# ---------------------------------------------------------------------------
# Logo (lettre « a » de Kalam convertie en tracé)
# ---------------------------------------------------------------------------

def logo_svg():
    from fontTools.ttLib import TTFont
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.boundsPen import BoundsPen
    font = TTFont(FONTS_SRC / "ofl_kalam_Kalam-Bold.ttf")
    gs = font.getGlyphSet()
    gname = font.getBestCmap()[ord("a")]
    pen = SVGPathPen(gs)
    gs[gname].draw(pen)
    bp = BoundsPen(gs)
    gs[gname].draw(bp)
    x0, y0, x1, y1 = bp.bounds
    gw, gh = x1 - x0, y1 - y0
    target = 30.0
    k = target / max(gw, gh)
    tx = 31 - (x0 + gw / 2) * k
    ty = 31 + (y0 + gh / 2) * k + 1
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">'
            f'<circle cx="34" cy="34" r="27" fill="{INK}"/>'
            f'<circle cx="31" cy="31" r="27" fill="{MANDARINE}" stroke="{INK}" stroke-width="3.5"/>'
            f'<path d="{pen.getCommands()}" fill="{INK}" '
            f'transform="translate({f(round(tx, 2))},{f(round(ty, 2))}) scale({f(round(k, 5))},{f(round(-k, 5))})"/>'
            f'</svg>\n')


# ---------------------------------------------------------------------------
# Thème global (look-and-feel)
# ---------------------------------------------------------------------------

LAYOUT_JS = r"""// Disposition Ayo : barre du haut + dock flottant centré
var desktopsArray = desktopsForActivity(currentActivity());
for (var j = 0; j < desktopsArray.length; j++) {
    desktopsArray[j].wallpaperPlugin = "org.kde.image";
}

// Barre du haut
var top = new Panel;
top.location = "top";
top.height = 2 * Math.ceil(gridUnit * 2.6 / 2);
top.floating = true;

var kickoff = top.addWidget("org.kde.plasma.kickoff");
kickoff.currentConfigGroup = ["General"];
kickoff.writeConfig("icon", "ayo-logo");
top.addWidget("org.kde.plasma.pager");
top.addWidget("org.kde.plasma.panelspacer");
var clock = top.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);
// 1 = date à côté de l'heure (0 = adaptatif, 2 = en dessous) ; Plasma attend le numéro
clock.writeConfig("dateDisplayFormat", 1);
clock.writeConfig("dateFormat", "custom");
clock.writeConfig("customDateFormat", "ddd d MMM");
top.addWidget("org.kde.plasma.panelspacer");
top.addWidget("org.kde.plasma.systemtray");

// Dock flottant
var dock = new Panel;
dock.location = "bottom";
dock.height = 2 * Math.ceil(gridUnit * 3.6 / 2);
dock.lengthMode = "fit";
dock.alignment = "center";
dock.floating = true;
dock.hiding = "dodgewindows";

var tasks = dock.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "applications:org.kde.dolphin.desktop",
    "preferred://browser",
    "applications:org.kde.konsole.desktop",
    "applications:org.kde.kate.desktop",
    "applications:org.kde.discover.desktop",
    "applications:systemsettings.desktop"
]);
"""


def build_lookandfeel():
    base = "look-and-feel/org.ayo.desktop"
    write(f"{base}/metadata.json", json.dumps({
        "KPackageStructure": "Plasma/LookAndFeel",
        "KPlugin": {
            "Authors": [AUTHOR], "Category": "",
            "Description": "Ayo : papier, encre et objets en relief. Style sketchnote 3D.",
            "Id": "org.ayo.desktop", "License": "GPL-2.0-or-later",
            "Name": "Ayo", "Version": VERSION, "Website": ""},
        "X-Plasma-APIVersion": "2"}, ensure_ascii=False, indent=4) + "\n")
    write(f"{base}/contents/defaults", """[kdeglobals][General]
ColorScheme=Ayo

[kdeglobals][KDE]
widgetStyle=Breeze

[plasmarc][Theme]
name=ayo

[kwinrc][org.kde.kdecoration2]
library=org.kde.kwin.aurorae
theme=__aurorae__svg__ayo

[ksplashrc][KSplash]
Engine=KSplashQML
Theme=org.ayo.desktop
""")
    write(f"{base}/contents/layouts/org.kde.plasma.desktop-layout.js", LAYOUT_JS)
    # Écran de démarrage ; son logo PNG est rastérisé par check.py
    (OUT / base / "contents/splash").mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "splash" / "Splash.qml", OUT / base / "contents/splash/Splash.qml")


# ---------------------------------------------------------------------------
# Kvantum : le style à l'intérieur des applis (boutons, champs, onglets, menus…)
# ---------------------------------------------------------------------------
# Kvantum lit un SVG dont les éléments s'appellent « élément-état-partie »
# (button-normal-topleft…) pour les cadres, « élément-état » pour l'intérieur,
# et « indicateur-état » pour les petits dessins (checkbox-checked-normal…).
# États : normal, focused (survol), pressed, toggled (enfoncé / sélectionné), disabled.

KV_PARTS = ["topleft", "top", "topright", "left", "right", "bottomleft", "bottom", "bottomright"]
PAPER_DARK = "#F4EEE1"


def _shapes(shapes):
    return "".join(f'<path d="{d}" {_fill(c)}' + (' fill-rule="evenodd"' if " M" in d else "") + "/>"
                   for c, d in shapes)


def kv_frame(element, state, pieces):
    """Pièces de layered_pieces -> éléments Kvantum (8 bords + intérieur)."""
    out = [(f"{element}-{state}-{part}", *pieces[part][:2], _shapes(pieces[part][2])) for part in KV_PARTS]
    w, h, shapes = pieces["center"]
    out.append((f"{element}-{state}", w, h, _shapes(shapes)))
    return out


def kv_svg(items, row_width=1200):
    """Range les éléments en rangées ; chaque élément garde sa taille naturelle."""
    body, x, y, row_h, width = [], 0, 0, 0, 0
    for eid, w, h, inner in items:
        if x and x + w > row_width:
            x, y, row_h = 0, y + row_h + 10, 0
        body.append(_element(eid, x, y, w, h, inner))
        x += w + 10
        row_h = max(row_h, h)
        width = max(width, x)
    height = y + row_h
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{f(width)}" height="{f(height)}" '
            f'viewBox="0 0 {f(width)} {f(height)}">\n' + "\n".join(body) + "\n</svg>\n")


def _box_indicator(face, mark="", pressed=False, disabled=False, round_=False):
    """Case (ou radio) de 20 px : face en relief avec ombre pleine, éventuellement une marque."""
    d = 2 if pressed else 0
    ink = INK + "@0.35" if disabled else INK
    col, op = (ink.split("@") + ["1"])[:2]
    shadow = "" if (pressed or disabled) else (
        f'<circle cx="11" cy="11" r="7.5" fill="{INK}"/>' if round_
        else f'<rect x="4" y="4" width="14" height="14" rx="4" fill="{INK}"/>')
    shape = (f'<circle cx="{9 + d}" cy="{9 + d}" r="7"' if round_
             else f'<rect x="{2 + d}" y="{2 + d}" width="14" height="14" rx="4"')
    return (shadow + shape + f' fill="{face}" stroke="{col}" stroke-opacity="{op}" stroke-width="2"/>'
            + (f'<g transform="translate({d},{d})">{mark}</g>' if mark else ""))


CHECK = f'<path d="M5.5,9.2 L8,11.6 L12.6,6.2" fill="none" stroke="{INK}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
DASH = f'<path d="M5.5,9 H12.5" stroke="{INK}" stroke-width="2.4" stroke-linecap="round"/>'
DOT = f'<circle cx="9" cy="9" r="3.4" fill="{MANDARINE}" stroke="{INK}" stroke-width="1.5"/>'


def kvantum_config():
    """Ayo.kvconfig. Les couleurs de texte sont données partout : celles par défaut
    de Kvantum sont blanches (thème sombre) et passeraient sinon par héritage."""
    ink = INK
    text = {f"text.{k}.color": ink for k in ("normal", "focus", "press", "toggle")}
    text["text.shadow"] = "false"

    def sec(name, **kv):
        kv = {k.replace("__", "."): v for k, v in kv.items()}
        return [f"[{name}]"] + [f"{k}={v}" for k, v in kv.items()] + [""]

    def frame(el, w, interior=True, ielement=None, **extra):
        d = {"frame": "true", "frame.element": el, "interior": "true" if interior else "false",
             "interior.element": ielement or el}
        d.update({f"frame.{s}": w for s in ("top", "bottom", "left", "right")})
        d.update(extra)
        return d

    out = []
    out += sec("%General", **{
        "author": AUTHOR["Name"], "comment": "Ayo : papier, encre et relief (style sketchnote 3D)",
        "respect_DE": "true", "x11drag": "true", "alt_mnemonic": "true", "composite": "true",
        "left_tabs": "false", "attach_active_tab": "true", "joined_inactive_tabs": "false",
        "group_toolbar_buttons": "false", "menu_shadow_depth": "0", "tooltip_shadow_depth": "0",
        "splitter_width": "6", "scroll_width": "12", "scroll_arrows": "false", "transient_scrollbar": "false",
        "slider_width": "8", "slider_handle_width": "24", "slider_handle_length": "24",
        "check_size": "20", "button_contents_shift": "true", "animate_states": "true",
        "layout_spacing": "6", "layout_margin": "10", "menu_separator_height": "10",
        "spin_button_width": "18", "small_icon_size": "16", "large_icon_size": "32",
        "button_icon_size": "16", "toolbar_icon_size": "22", "translucent_windows": "false",
        "popup_blurring": "false", "no_inactiveness": "true",
    })
    out += sec("GeneralColors", **{
        "window.color": PAPER, "base.color": WHITE, "alt.base.color": PAPER, "button.color": WHITE,
        "light.color": WHITE, "mid.light.color": PAPER_DARK, "dark.color": "#4A4A62", "mid.color": "#D8D2C4",
        "highlight.color": MANDARINE, "inactive.highlight.color": "#FFB98A", "tooltip.base.color": POSTIT,
        "text.color": ink, "window.text.color": ink, "button.text.color": ink, "disabled.text.color": "#9A98A6",
        "tooltip.text.color": ink, "highlight.text.color": ink, "link.color": "#13766B",
        "link.visited.color": "#6E50B4", "progress.indicator.text.color": ink,
    })
    out += sec("Hacks", respect_darkness="true")
    out += sec("PanelButtonCommand", **frame("button", 8), **text, **{
        "indicator.element": "arrow", "indicator.size": "12", "text.margin.top": "3", "text.margin.bottom": "3",
        "text.margin.left": "6", "text.margin.right": "6", "text.iconspacing": "6", "min_width": "4font"})
    out += sec("PanelButtonTool", inherits="PanelButtonCommand", **text)
    out += sec("ToolbarButton", inherits="PanelButtonCommand", **frame("tbutton", 8), **text)
    out += sec("ComboBox", inherits="PanelButtonCommand", **text)
    out += sec("DropDownButton", inherits="PanelButtonCommand", **{"indicator.element": "arrow-down"})
    out += sec("IndicatorArrow", **{"indicator.element": "arrow", "indicator.size": "12"})
    out += sec("IndicatorSpinBox", inherits="PanelButtonCommand", frame="false", interior="false",
               **{"indicator.element": "arrow", "indicator.size": "12"})
    out += sec("LineEdit", inherits="PanelButtonCommand", **frame("lineedit", 8), **text)
    out += sec("CheckBox", inherits="PanelButtonCommand", frame="false", interior="true",
               **{"interior.element": "checkbox", "text.margin.top": "2", "text.margin.bottom": "2",
                  "text.margin.left": "4", "text.margin.right": "4"}, **text)
    out += sec("RadioButton", inherits="PanelButtonCommand", frame="false", interior="true",
               **{"interior.element": "radio", "text.margin.top": "2", "text.margin.bottom": "2",
                  "text.margin.left": "4", "text.margin.right": "4"}, **text)
    out += sec("Focus", inherits="PanelButtonCommand", **frame("focus", 4, interior=False))
    out += sec("GenericFrame", inherits="PanelButtonCommand", **frame("common", 6, interior=False))
    out += sec("GroupBox", inherits="GenericFrame", **frame("group", 8, interior=False),
               **{"text.margin": "0"}, **text)
    out += sec("TabBarFrame", inherits="GenericFrame", frame="false", interior="false")
    out += sec("Tab", inherits="PanelButtonCommand", **frame("tab", 8), **text, **{
        "text.margin.left": "10", "text.margin.right": "10", "text.bold": "true"})
    out += sec("TabFrame", inherits="PanelButtonCommand", **frame("tabframe", 10, interior=False))
    out += sec("ToolboxTab", inherits="PanelButtonCommand", **text)
    out += sec("TreeExpander", inherits="PanelButtonCommand", frame="false", interior="false",
               **{"indicator.element": "arrow", "indicator.size": "10"})
    out += sec("HeaderSection", inherits="PanelButtonCommand", **frame("header", 4), **text, **{
        "text.bold": "true", "text.margin.left": "6", "text.margin.right": "6"})
    out += sec("SizeGrip", **{"indicator.element": "sizegrip"})
    out += sec("Toolbar", inherits="PanelButtonCommand", frame="false", interior="false", **text)
    out += sec("Slider", inherits="PanelButtonCommand", **frame("slider", 4))
    out += sec("SliderCursor", inherits="PanelButtonCommand", frame="false", interior="true",
               **{"interior.element": "slidercursor"})
    out += sec("Progressbar", inherits="PanelButtonCommand", **frame("progress", 5), **text, **{
        "text.bold": "true"})
    out += sec("ProgressbarContents", inherits="PanelButtonCommand", **frame("progress-pattern", 5))
    out += sec("ItemView", inherits="PanelButtonCommand", **frame("itemview", 4), **text, **{
        "text.margin": "0"})
    out += sec("Splitter", inherits="PanelButtonCommand", frame="false", interior="false")
    out += sec("Scrollbar", inherits="PanelButtonCommand", frame="false", interior="false",
               **{"indicator.element": "arrow", "indicator.size": "10"})
    out += sec("ScrollbarSlider", inherits="PanelButtonCommand", **frame("scrollbarslider", 6),
               **{"indicator.element": "grip"})
    out += sec("ScrollbarGroove", inherits="PanelButtonCommand", **frame("sgroove", 6))
    out += sec("Menu", inherits="PanelButtonCommand", **frame("menu", 10), **text)
    out += sec("MenuItem", inherits="PanelButtonCommand", **frame("menuitem", 6), **text, **{
        "indicator.element": "arrow", "min_height": "1.6font", "text.margin.top": "2",
        "text.margin.bottom": "2", "text.margin.left": "6", "text.margin.right": "6"})
    out += sec("MenuBar", inherits="PanelButtonCommand", frame="false", interior="false")
    out += sec("MenuBarItem", inherits="PanelButtonCommand", **frame("menubaritem", 6), **text)
    out += sec("TitleBar", inherits="PanelButtonCommand", frame="false", interior="false", **text)
    out += sec("Dock", inherits="PanelButtonCommand", frame="false", interior="false")
    out += sec("DockTitle", inherits="PanelButtonCommand", frame="false", interior="false", **text, **{
        "text.bold": "true"})
    out += sec("ToolTip", inherits="GenericFrame", **frame("tooltip", 10), **text, **{"text.margin": "2"})
    out += sec("StatusBar", inherits="GenericFrame", frame="false", interior="false")
    out += sec("Window", interior="false")
    return "\n".join(out)


def build_kvantum():
    items = []
    states4 = ("normal", "focused", "pressed", "toggled")

    # Boutons : relief blanc, crème au survol, enfoncé au clic, beurre si enclenché
    K = 8
    btn = {"normal": raised(2, 2, 6, WHITE), "focused": raised(2, 2, 6, TITRE),
           "pressed": sunk(2, 2, 6, PAPER_DARK), "toggled": sunk(2, 2, 6, BEURRE),
           "disabled": [(INK + "@0.3", (0, 0, 2, 2, 6), None), (PAPER, (2, 2, 4, 4, 4), None)]}
    for st, layers in btn.items():
        items += kv_frame("button", st, layered_pieces(K, layers))
    # Boutons d'outils (barres d'outils) : invisibles au repos
    tb = dict(btn, normal=[])
    for st, layers in tb.items():
        items += kv_frame("tbutton", st, layered_pieces(K, layers))

    # Champs de saisie : papier creusé ; contour mandarine quand on y écrit
    def field(edge, paper=PAPER, shade=True):
        return ([(edge, (0, 0, 0, 0, 6), None), (paper, (2, 2, 2, 2, 4), None)]
                + ([(INK + "@0.12", (2, 2, 2, 2, 4), None), (paper, (4, 4, 2, 2, 4), None)] if shade else []))
    for st, layers in {"normal": field(INK), "focused": field(MANDARINE),
                       "disabled": field(INK + "@0.3", PAPER_DARK, shade=False)}.items():
        items += kv_frame("lineedit", st, layered_pieces(K, layers))

    # Onglets : l'onglet actif est une carte blanche en relief, crème au survol
    for st, layers in {"normal": [], "focused": [(INK + "@0.3", (0, 0, 2, 2, 6), None),
                                                 (TITRE, (2, 2, 4, 4, 4), None)],
                       "toggled": raised(2, 2, 6, WHITE), "pressed": raised(2, 2, 6, WHITE)}.items():
        items += kv_frame("tab", st, layered_pieces(K, layers))
    items += kv_frame("tabframe", "normal", layered_pieces(10, raised(2, 3, 7, WHITE)))

    # Cadres génériques et groupes : simple trait d'encre arrondi
    items += kv_frame("common", "normal", layered_pieces(6, [(INK + "@0.8", (0, 0, 0, 0, 6), (2, 2, 2, 2, 4))]))
    items += kv_frame("group", "normal", layered_pieces(8, [(INK + "@0.3", (0, 0, 0, 0, 8), (2, 2, 2, 2, 6))]))

    # Listes et arbres : crème au survol, mandarine sélectionné
    for st, layers in {"normal": [], "focused": [(TITRE, (0, 0, 0, 0, 4), None)],
                       "toggled": [(MANDARINE, (0, 0, 0, 0, 4), None)],
                       "pressed": [(MANDARINE, (0, 0, 0, 0, 4), None)]}.items():
        items += kv_frame("itemview", st, layered_pieces(4, layers))

    # Menus et info-bulles : carte cernée avec son ombre pleine dessinée dans le cadre
    # (les ombres de Kvantum se posent à côté du cadre, sans décalage possible)
    items += kv_frame("menu", "normal", layered_pieces(10, raised(2, 4, 6, WHITE)))
    items += kv_frame("tooltip", "normal", layered_pieces(10, raised(2, 4, 6, POSTIT)))
    hover_item = [(INK, (0, 0, 0, 0, 6), None), (MANDARINE, (2, 2, 2, 2, 4), None)]
    for el in ("menuitem", "menubaritem"):
        items += kv_frame(el, "normal", layered_pieces(6, []))
        for st in ("focused", "pressed", "toggled"):
            items += kv_frame(el, st, layered_pieces(6, hover_item))

    # En-têtes de colonnes : papier foncé, trait d'encre en bas
    for st, fill in {"normal": PAPER_DARK, "focused": TITRE, "pressed": BEURRE, "toggled": PAPER_DARK}.items():
        E = PIECE_E
        rows = {}
        for part in KV_PARTS + ["center"]:
            w = 4 if part in ("left", "right", "topleft", "topright", "bottomleft", "bottomright") else E
            h = 4 if part in ("top", "bottom", "topleft", "topright", "bottomleft", "bottomright") else E
            shapes = [(fill, f"M0,0 H{w} V{h} H0 Z")]
            if part.startswith("bottom"):
                shapes.append((INK, f"M0,{h - 2} H{w} V{h} H0 Z"))
            rows[part] = (w, h, shapes)
        items += kv_frame("header", st, rows)

    # Curseurs : rail creusé, partie parcourue mandarine, bouton rond en relief
    items += kv_frame("slider", "normal", rail(4, PAPER_DARK))
    items += kv_frame("slider", "toggled", rail(4, MANDARINE))
    items += kv_frame("slider", "disabled", rail(4, PAPER))
    for st, inner in {"normal": KNOB_SHADOW + knob(WHITE), "focused": KNOB_SHADOW + knob(TITRE),
                      "pressed": knob(WHITE, pressed=True),
                      "disabled": f'<circle cx="11" cy="11" r="8" fill="{PAPER}" stroke="{INK}" '
                                  f'stroke-opacity="0.35" stroke-width="2"/>'}.items():
        items.append((f"slidercursor-{st}", KNOB_BOX, KNOB_BOX, inner))

    # Barres de défilement : rail à peine visible, pastille encre ; mandarine au survol
    items += kv_frame("sgroove", "normal", layered_pieces(6, [(INK + "@0.07", (1, 1, 1, 1, 5), None)]))
    thumb_hover = [(INK, (2, 2, 2, 2, 4), None), (MANDARINE, (3.5, 3.5, 3.5, 3.5, 2.5), None)]
    for st, layers in {"normal": [(INK + "@0.45", (3, 3, 3, 3, 3), None)], "focused": thumb_hover,
                       "pressed": thumb_hover, "disabled": [(INK + "@0.15", (3, 3, 3, 3, 3), None)]}.items():
        items += kv_frame("scrollbarslider", st, layered_pieces(6, layers))

    # Barres de progression
    items += kv_frame("progress", "normal", rail(5, PAPER_DARK))
    items += kv_frame("progress-pattern", "normal", rail(5, MANDARINE))

    # Cadre de focus clavier : anneau mandarine (les deux noms possibles)
    ring_pieces = layered_pieces(4, [(MANDARINE, (0, 0, 0, 0, 4), (2, 2, 2, 2, 2))])
    items += kv_frame("focus", "normal", ring_pieces)
    items += [(eid.replace("focus-normal-", "focus-"), w, h, inner)
              for eid, w, h, inner in kv_frame("focus", "normal", ring_pieces) if eid != "focus-normal"]

    # Cases à cocher et boutons radio (20 px)
    for kind, round_, marks in (("checkbox", False, {"checked": CHECK, "tristate": DASH}),
                                ("radio", True, {"checked": DOT})):
        for st in ("normal", "focused", "pressed", "disabled"):
            face = TITRE if st == "focused" else (PAPER if st == "disabled" else WHITE)
            items.append((f"{kind}-{st}", 20, 20, _box_indicator(face, pressed=st == "pressed",
                                                                 disabled=st == "disabled", round_=round_)))
            for name, mark in marks.items():
                mface = face if round_ else (MANDARINE if name == "checked" else BEURRE)
                if st == "disabled":
                    mface = PAPER
                items.append((f"{kind}-{name}-{st}", 20, 20, _box_indicator(
                    mface, mark, pressed=st == "pressed", disabled=st == "disabled", round_=round_)))

    # Flèches (listes déroulantes, compteurs, arbres) : chevrons à l'encre
    chevrons = {"down": "M3,4.5 L6,7.5 L9,4.5", "up": "M3,7.5 L6,4.5 L9,7.5",
                "left": "M7.5,3 L4.5,6 L7.5,9", "right": "M4.5,3 L7.5,6 L4.5,9",
                "plus": "M6,2.5 V9.5 M2.5,6 H9.5", "minus": "M2.5,6 H9.5"}
    for name, d in chevrons.items():
        for st in ("normal", "focused", "pressed", "toggled", "disabled"):
            op = ' stroke-opacity="0.35"' if st == "disabled" else ""
            col = MANDARINE if st in ("pressed",) else INK
            items.append((f"arrow-{name}-{st}", 12, 12,
                          f'<path d="{d}" fill="none" stroke="{col}"{op} stroke-width="2.2" '
                          f'stroke-linecap="round" stroke-linejoin="round"/>'))

    write("kvantum/Ayo/Ayo.svg", kv_svg(items))
    write("kvantum/Ayo/Ayo.kvconfig", kvantum_config())
# ---------------------------------------------------------------------------
# 8 couleurs ANSI normales puis 8 « intenses » : noir, rouge, vert, jaune, bleu, magenta, cyan, blanc.
# Version papier : teintes foncées pour rester lisibles sur le papier clair ;
# les « intenses » (texte en gras) sont encore plus foncées, pas plus claires.
KONSOLE = {
    "Ayo": {
        "bg": PAPER, "fg": INK, "bg_intense": WHITE, "fg_intense": "#000000",
        "normal": [INK, "#C0392B", "#1E7B45", "#A85A00", "#2F5FB3", "#7B4FC9", "#13766B", "#D8D2C4"],
        "intense": ["#5A5A70", "#A93226", "#176B3B", "#8F4D00", "#2450A0", "#6A3DB8", "#0F665C", "#FFFFFF"],
    },
    "AyoNuit": {
        "bg": INK, "fg": PAPER, "bg_intense": "#2C2C48", "fg_intense": WHITE,
        "normal": ["#3A3A58", "#FF8070", "#78D78C", BEURRE, "#8FB4FF", LILAS, "#6ED7C8", PAPER],
        "intense": ["#6A6A88", "#FFA090", "#9BE8AC", "#FFE58F", "#B3CCFF", "#D2C4FA", "#98E6DB", WHITE],
    },
}


def _faint(hex_color, toward):
    """Couleur « pâle » de Konsole : mélange à 40 % vers le fond."""
    a = [int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(toward[i:i + 2], 16) for i in (1, 3, 5)]
    return ",".join(str(round(x * 0.6 + y * 0.4)) for x, y in zip(a, b))


def build_konsole():
    names = {"Ayo": "Ayo", "AyoNuit": "Ayo Nuit"}
    for key, c in KONSOLE.items():
        out = []

        def entry(name, color):
            out.extend([f"[{name}]", f"Color={rgb(color)}", "",
                        f"[{name}Faint]", f"Color={_faint(color, c['bg'])}", ""])

        entry("Background", c["bg"])
        out.extend([f"[BackgroundIntense]", f"Color={rgb(c['bg_intense'])}", ""])
        for i, (n, it) in enumerate(zip(c["normal"], c["intense"])):
            entry(f"Color{i}", n)
            out.extend([f"[Color{i}Intense]", f"Color={rgb(it)}", ""])
        entry("Foreground", c["fg"])
        out.extend([f"[ForegroundIntense]", f"Color={rgb(c['fg_intense'])}", "",
                    "[General]", "Blur=false", "ColorRandomization=false",
                    f"Description={names[key]}", "Opacity=1", "Wallpaper=", ""])
        write(f"konsole/{key}.colorscheme", "\n".join(out))
        write(f"konsole/{names[key]}.profile", f"""[Appearance]
ColorScheme={key}

[General]
Name={names[key]}
Parent=FALLBACK/
""")


def build_wallpaper_meta():
    write("wallpapers/Ayo/metadata.json", json.dumps({
        "KPlugin": {"Authors": [AUTHOR], "Id": "Ayo", "License": "CC-BY-SA-4.0", "Name": "Ayo"}},
        ensure_ascii=False, indent=4) + "\n")


# ---------------------------------------------------------------------------
# Thème SDDM
# ---------------------------------------------------------------------------

ICON_SVGS = {
    "power": '<path d="M12 3v9M6.3 6.3a8 8 0 1 0 11.4 0"/>',
    "reboot": '<path d="M20 12a8 8 0 1 1-2.4-5.7M20 4v5h-5"/>',
    "suspend": '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "left": '<path d="M15 5l-7 7 7 7"/>',
    "right": '<path d="M9 5l7 7-7 7"/>',
    "session": '<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',
}


def build_sddm():
    base = "sddm/ayo"
    for name, body in ICON_SVGS.items():
        write(f"{base}/icons/{name}.svg",
              f'<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" '
              f'fill="none" stroke="{INK}" stroke-width="2.2" stroke-linecap="round" '
              f'stroke-linejoin="round">{body}</svg>\n')
    write(f"{base}/metadata.desktop", f"""[SddmGreeterTheme]
Name=Ayo
Description=Écran de connexion Ayo : papier, encre et relief
Author={AUTHOR['Name']}
Type=sddm-theme
Version={VERSION}
License=GPL-2.0-or-later
Screenshot=preview.png
MainScript=Main.qml
ConfigFile=theme.conf
Theme-Id=ayo
Theme-API=2.0
QtVersion=6
""")
    write(f"{base}/theme.conf", "[General]\nbackground=background.png\n")
    shutil.copy(ROOT / "sddm" / "Main.qml", OUT / base / "Main.qml")
    shutil.copy(OUT / "icons" / "ayo-logo.svg", OUT / base / "logo.svg")


# ---------------------------------------------------------------------------

def copy_fonts():
    # Nunito et Caveat sont des polices variables : on en tire des graisses fixes
    # (fontTools varLib.instancer) pour que Qt/fontconfig choisissent la bonne graisse.
    static = Path("/tmp/fonts-static")
    mapping = {
        FONTS_SRC / "ofl_kalam_Kalam-Bold.ttf": "Kalam-Bold.ttf",
        FONTS_SRC / "ofl_kalam_Kalam-Regular.ttf": "Kalam-Regular.ttf",
        static / "Nunito-Regular.ttf": "Nunito-Regular.ttf",
        static / "Nunito-SemiBold.ttf": "Nunito-SemiBold.ttf",
        static / "Nunito-ExtraBold.ttf": "Nunito-ExtraBold.ttf",
        static / "Caveat-Bold.ttf": "Caveat-Bold.ttf",
    }
    for dest in ["fonts", "sddm/ayo/fonts"]:
        (OUT / dest).mkdir(parents=True, exist_ok=True)
        for src, dst in mapping.items():
            shutil.copy(src, OUT / dest / dst)
    for dest in ["fonts", "sddm/ayo/fonts"]:
        for fam in ["kalam", "nunito", "caveat"]:
            shutil.copy(FONTS_SRC / f"ofl_{fam}_OFL.txt", OUT / dest / f"OFL-{fam.capitalize()}.txt")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    colors = color_scheme()
    write("color-schemes/Ayo.colors", colors)
    build_desktoptheme(colors)
    build_aurorae()
    build_wallpaper_meta()
    write("src/wallpaper.svg", wallpaper_svg())
    write("icons/ayo-logo.svg", logo_svg())
    build_lookandfeel()
    build_konsole()
    build_kvantum()
    copy_fonts()
    build_sddm()
    for name in ["install.sh", "install-sddm.sh", "uninstall.sh", "README.md"]:
        shutil.copy(ROOT / "files" / name, OUT / name)
        if name.endswith(".sh"):
            (OUT / name).chmod(0o755)
    print("OK ->", OUT)


if __name__ == "__main__":
    main()
