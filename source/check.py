#!/usr/bin/env python3
"""Rastérise le fond d'écran, vérifie les SVG et le QML, fabrique les aperçus.

Rend les cadres exactement comme Plasma (9 parties via les id des éléments),
donc l'aperçu montre aussi si les pièces s'assemblent bien.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

from PySide6.QtCore import QRectF, QSize, Qt, QUrl, QObject, Signal, Slot, Property, QTimer, QPointF
from PySide6.QtGui import (QGuiApplication, QImage, QPainter, QColor, QFont, QFontDatabase,
                           QStandardItemModel, QStandardItem, QPen)
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out" / "ayo-kde-theme"
PREV = ROOT / "out" / "previews"
PREV.mkdir(parents=True, exist_ok=True)

app = QGuiApplication(sys.argv)
for ttf in (OUT / "fonts").glob("*.ttf"):
    QFontDatabase.addApplicationFont(str(ttf))

errors = []
PIECES = ["topleft", "top", "topright", "left", "center", "right", "bottomleft", "bottom", "bottomright"]


def render_svg(path, w, h, out):
    r = QSvgRenderer(str(path))
    assert r.isValid(), path
    img = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    r.render(p, QRectF(0, 0, w, h))
    p.end()
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(out))
    return img


class Frame:
    def __init__(self, path, prefix=""):
        self.r = QSvgRenderer(str(path))
        self.prefix = prefix
        if not self.r.isValid():
            errors.append(f"SVG invalide : {path}")
        for n in PIECES:
            if not self.r.elementExists(prefix + n):
                errors.append(f"{path.name}: élément manquant {prefix + n}")
        b = lambda n: self.r.boundsOnElement(prefix + n)
        self.lw, self.rw = b("left").width(), b("right").width()
        self.th, self.bh = b("top").height(), b("bottom").height()
        # cohérence des colonnes/rangées (exigence de FrameSvg)
        for n, (w, h) in {"topleft": (self.lw, self.th), "topright": (self.rw, self.th),
                          "bottomleft": (self.lw, self.bh), "bottomright": (self.rw, self.bh)}.items():
            bb = b(n)
            if abs(bb.width() - w) > 0.01 or abs(bb.height() - h) > 0.01:
                errors.append(f"{path.name}: {prefix + n} {bb.width()}x{bb.height()} ≠ {w}x{h}")
        self.margins = {}
        for side in ["top", "left", "right", "bottom"]:
            eid = f"{prefix}hint-{side}-margin"
            if self.r.elementExists(eid):
                bb = self.r.boundsOnElement(eid)
                self.margins[side] = bb.height() if side in ("top", "bottom") else bb.width()

    def draw(self, p, x, y, w, h):
        L, R, T, B = self.lw, self.rw, self.th, self.bh
        def e(n, rx, ry, rw, rh):
            # Une pièce de taille nulle serait dessinée sur toute l'image par QSvgRenderer
            # (Plasma, lui, la saute) : on fait comme Plasma.
            if rw > 0 and rh > 0:
                self.r.render(p, self.prefix + n, QRectF(rx, ry, rw, rh))
        e("center", x + L, y + T, w - L - R, h - T - B)
        e("top", x + L, y, w - L - R, T)
        e("bottom", x + L, y + h - B, w - L - R, B)
        e("left", x, y + T, L, h - T - B)
        e("right", x + w - R, y + T, R, h - T - B)
        e("topleft", x, y, L, T)
        e("topright", x + w - R, y, R, T)
        e("bottomleft", x, y + h - B, L, B)
        e("bottomright", x + w - R, y + h - B, R, B)

    def content(self, x, y, w, h):
        m = self.margins
        return (x + m.get("left", 0), y + m.get("top", 0),
                w - m.get("left", 0) - m.get("right", 0), h - m.get("top", 0) - m.get("bottom", 0))


# --- 1. Fond d'écran ---------------------------------------------------------
wsvg = OUT / "src" / "wallpaper.svg"
imgs = OUT / "wallpapers/Ayo/contents/images"
render_svg(wsvg, 3840, 2160, imgs / "3840x2160.png")
render_svg(wsvg, 1920, 1080, imgs / "1920x1080.png")
render_svg(wsvg, 2560, 1440, imgs / "2560x1440.png")
render_svg(wsvg, 400, 225, OUT / "wallpapers/Ayo/contents/screenshot.png")
render_svg(wsvg, 1920, 1080, OUT / "sddm/ayo/background.png")
wall = QImage(str(imgs / "1920x1080.png"))

# --- 2. Logo ----------------------------------------------------------------
render_svg(OUT / "icons/ayo-logo.svg", 256, 256, PREV / "logo.png")
render_svg(OUT / "icons/ayo-logo.svg", 300, 300,
           OUT / "look-and-feel/org.ayo.desktop/contents/splash/images/logo.png")

# --- 3. Cadres --------------------------------------------------------------
dt = OUT / "desktoptheme/ayo"
panel = Frame(dt / "widgets/panel-background.svg")
dialog = Frame(dt / "dialogs/background.svg")
widget = Frame(dt / "widgets/background.svg")
tooltip = Frame(dt / "widgets/tooltip.svg")
# Boutons, champs, tâches du dock, éléments de liste : chaque état est un cadre préfixé
for name, prefixes in {
    "button": ["normal-", "pressed-", "toolbutton-hover-", "hover-", "focus-"],
    "lineedit": ["base-", "hover-", "focus-"],
    "tasks": ["normal-", "hover-", "focus-", "focus-hover-", "attention-", "attention-hover-", "minimized-"],
    "viewitem": ["normal-", "hover-", "selected-", "selected+hover-"],
}.items():
    for pre in prefixes:
        Frame(dt / f"widgets/{name}.svg", pre)
# Interrupteur, curseur, défilement, onglets, progression, en-têtes : cadres
for name, prefixes in {
    "switch": ["inactive-", "active-"],
    "slider": ["groove-", "groove-highlight-"],
    "scrollbar": ["background-vertical-", "background-horizontal-", "slider-", "mouseover-slider-"],
    "tabbar": ["north-active-tab-", "south-active-tab-"],
    "bar_meter_horizontal": ["bar-inactive-", "bar-active-"],
    "plasmoidheading": ["header-", "footer-"],
}.items():
    for pre in prefixes:
        Frame(dt / f"widgets/{name}.svg", pre)
# Kvantum : le SVG doit se lire et contenir les éléments de base de chaque famille
kv = QSvgRenderer(str(OUT / "kvantum/Ayo/Ayo.svg"))
if not kv.isValid():
    errors.append("kvantum/Ayo/Ayo.svg invalide")
for base_id in ["button-normal", "button-pressed-topleft", "lineedit-focused-left", "tab-toggled-top",
                "tabframe-normal-bottomright", "menu-normal-right", "menuitem-focused", "itemview-toggled",
                "slider-toggled-left", "slidercursor-normal", "scrollbarslider-focused-top",
                "progress-pattern-normal", "checkbox-checked-normal", "radio-checked-normal",
                "arrow-down-normal", "focus-top", "header-normal-bottom", "tooltip-normal"]:
    if not kv.elementExists(base_id):
        errors.append(f"Ayo.svg (Kvantum) : élément manquant {base_id}")
# ... et éléments simples
for name, ids in {
    "checkmarks": ["checkbox"],
    "radiobutton": ["hint-size", "normal", "shadow", "checked", "hover", "focus", "symbol"],
    "switch": ["hint-bar-size", "handle", "handle-active", "handle-hover", "handle-pressed",
               "handle-shadow", "handle-focus"],
    "slider": [f"{o}-slider-{s}" for o in ("horizontal", "vertical")
               for s in ("handle", "shadow", "hover", "focus")],
    "scrollbar": ["hint-scrollbar-size"],
}.items():
    r = QSvgRenderer(str(dt / f"widgets/{name}.svg"))
    errors += [f"{name}.svg: élément manquant {i}" for i in ids if not r.elementExists(i)]
deco = Frame(OUT / "aurorae/ayo/decoration.svg", "decoration-")
deco_in = Frame(OUT / "aurorae/ayo/decoration.svg", "decoration-inactive-")
Frame(OUT / "aurorae/ayo/decoration.svg", "decoration-maximized-")
Frame(OUT / "aurorae/ayo/decoration.svg", "decoration-maximized-inactive-")
buttons = {}
for name in ["close", "minimize", "maximize", "restore"]:
    r = QSvgRenderer(str(OUT / f"aurorae/ayo/{name}.svg"))
    for st in ["active", "hover", "pressed", "inactive", "deactivated"]:
        if not r.elementExists(f"{st}-center"):
            errors.append(f"{name}.svg: {st}-center manquant")
    buttons[name] = r


def font(fam, px, weight=QFont.Bold):
    f = QFont(fam)
    f.setPixelSize(px)
    f.setWeight(weight)
    return f


INK = QColor("#22223A")


def tile(p, x, y, size, color, depth=4):
    p.setPen(Qt.NoPen)
    p.setBrush(INK)
    p.drawRoundedRect(QRectF(x + depth, y + depth, size, size), 13, 13)
    p.setBrush(QColor(color))
    p.setPen(QPen(INK, 3))
    p.drawRoundedRect(QRectF(x, y, size, size), 13, 13)


def window(p, frame, x, y, w, h, title, active=True, client="#FFFFFF"):
    """Fenêtre Aurorae : x,y,w,h = fenêtre sans la marge d'ombre."""
    s = 6
    frame.draw(p, x, y, w + s, h + s)
    title_h = 7 + 24 + 7
    # zone client
    p.fillRect(QRectF(x + 3, y + title_h, w - 6, h - title_h - 3), QColor(client))
    p.setPen(INK if active else QColor("#5A5A70"))
    p.setFont(font("Kalam", 17))
    p.drawText(QRectF(x, y + 7, w, 24), Qt.AlignCenter, title)
    bx = x + w - 14 - 22
    for name in ["close", "maximize", "minimize"]:
        st = ("hover" if name == "close" else "active") if active else "inactive"
        buttons[name].render(p, f"{st}-center", QRectF(bx, y + 8, 22, 22))
        bx -= 22 + 8
    return title_h


# --- 4. Aperçu plein écran --------------------------------------------------
W, H = 1920, 1080
img = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
p = QPainter(img)
p.setRenderHint(QPainter.Antialiasing)
p.setRenderHint(QPainter.TextAntialiasing)
p.drawImage(0, 0, wall)

# barre du haut (panneau flottant)
px, py, pw, ph = 12, 10, W - 24, 48
panel.draw(p, px, py, pw, ph)
cx, cy, cw, chh = panel.content(px, py, pw, ph)
QSvgRenderer(str(OUT / "icons/ayo-logo.svg")).render(p, QRectF(cx + 6, cy + (chh - 30) / 2, 30, 30))
p.setPen(INK)
p.setFont(font("Nunito", 15, QFont.ExtraBold))
p.drawText(QRectF(cx + 46, cy, 300, chh), Qt.AlignVCenter, "Applications")
p.drawText(QRectF(cx, cy, cw, chh), Qt.AlignCenter, "mer. 9 déc.   01:47")
p.drawText(QRectF(cx, cy, cw - 12, chh), Qt.AlignVCenter | Qt.AlignRight, "FR    🔊    87 %"
           .replace("🔊", "♪"))

# fenêtre inactive en arrière-plan
window(p, deco_in, 1080, 140, 640, 420, "Konsole", active=False, client="#22223A")
p.setPen(QColor("#FFD86B"))
p.setFont(font("DejaVu Sans Mono", 16, QFont.Normal))
p.drawText(QRectF(1100, 200, 600, 300), Qt.AlignLeft,
           "frejus@ayo:~$ neofetch --off\nOS: Ayo 1.0 (base Debian)\nDE: Plasma 6\nWM: KWin\n"
           "Thème: Ayo [Plasma], Ayo [Aurorae]\nfrejus@ayo:~$ ▌")

# fenêtre active : gestionnaire de fichiers
wx, wy, ww, wh = 150, 120, 820, 560
th = window(p, deco, wx, wy, ww, wh, "Dolphin — Projets")
# barre latérale
side_w = 190
p.fillRect(QRectF(wx + 3, wy + th, side_w, wh - th - 3), QColor("#FBF7EE"))
p.fillRect(QRectF(wx + 3 + side_w, wy + th, 3, wh - th - 3), INK)
p.setFont(font("Nunito", 15, QFont.Bold))
for i, label in enumerate(["Accueil", "Récents", "Projets", "Téléchargements", "Corbeille"]):
    ry = wy + th + 22 + i * 44
    if label == "Projets":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FF8A3D"))
        p.drawRoundedRect(QRectF(wx + 14, ry - 4, side_w - 22, 36), 10, 10)
    p.setPen(INK)
    p.drawText(QRectF(wx + 28, ry - 4, side_w, 36), Qt.AlignVCenter, label)
# grille de dossiers
colors = ["#FFD86B", "#FF9FB2", "#B9A6F5", "#8FD9CF", "#FFB98A", "#A8E0A0", "#CFE3FF", "#FFE58F"]
names = ["Documents", "Images", "Musique", "Vidéos", "Cours L3", "ayo-iso", "Téléchargem.", "Frecorp"]
gx0 = wx + side_w + 36
for i, (c, n) in enumerate(zip(colors, names)):
    gx = gx0 + (i % 4) * 140
    gy = wy + th + 30 + (i // 4) * 150
    tile(p, gx + 20, gy, 80, c)
    p.setPen(QPen(INK, 2.4))
    p.setBrush(Qt.NoBrush)
    p.drawPolyline([QPointF(gx + 38, gy + 30), QPointF(gx + 50, gy + 30), QPointF(gx + 55, gy + 35),
                    QPointF(gx + 82, gy + 35), QPointF(gx + 82, gy + 58), QPointF(gx + 38, gy + 58),
                    QPointF(gx + 38, gy + 30)])
    p.setPen(INK)
    p.setFont(font("Nunito", 14, QFont.Bold))
    p.drawText(QRectF(gx, gy + 92, 120, 24), Qt.AlignCenter, n)

# popup (calendrier / menu) + info-bulle
dx, dy, dw, dh = 1400, 600, 380, 260
dialog.draw(p, dx, dy, dw, dh)
ccx, ccy, ccw, cch = dialog.content(dx, dy, dw, dh)
p.setPen(INK)
p.setFont(font("Kalam", 30))
p.drawText(QRectF(ccx + 10, ccy + 4, ccw, 44), Qt.AlignVCenter, "Mercredi 9")
p.setFont(font("Nunito", 15, QFont.Bold))
p.drawText(QRectF(ccx + 10, ccy + 50, ccw - 20, 150), Qt.AlignLeft | Qt.TextWordWrap,
           "Popups, menus et calendrier\nutilisent le même cadre :\ncontour encre + ombre pleine.")
tooltip.draw(p, 1080, 640, 230, 52)
tx, ty, tw, tth = tooltip.content(1080, 640, 230, 52)
p.setFont(font("Nunito", 14, QFont.ExtraBold))
p.drawText(QRectF(tx, ty, tw, tth), Qt.AlignCenter, "Info-bulle « post-it »")

# widget posé sur le bureau (horloge)
widget.draw(p, 150, 740, 300, 150)
wcx, wcy, wcw, wch = widget.content(150, 740, 300, 150)
p.setFont(font("Kalam", 64))
p.drawText(QRectF(wcx, wcy - 4, wcw, 80), Qt.AlignCenter, "01:47")
p.setFont(font("Nunito", 16, QFont.ExtraBold))
p.drawText(QRectF(wcx, wcy + 72, wcw, 28), Qt.AlignCenter, "mercredi 9 décembre")

# dock flottant
dock_items = ["#FFD86B", "#8FD9CF", "#22223A", "#CFE3FF", "#FF9FB2", "#A8E0A0"]
n = len(dock_items)
tile_s, gap = 52, 16
dock_w = n * tile_s + (n - 1) * gap + 50
dock_h = 86
ddx, ddy = (W - dock_w) / 2, H - dock_h - 12
panel.draw(p, ddx, ddy, dock_w, dock_h)
ccx, ccy, ccw, cch = panel.content(ddx, ddy, dock_w, dock_h)
start = ccx + (ccw - (n * tile_s + (n - 1) * gap)) / 2
for i, c in enumerate(dock_items):
    tile(p, start + i * (tile_s + gap), ccy + (cch - tile_s) / 2 - 2, tile_s, c)
p.end()
img.save(str(PREV / "apercu-bureau.png"))

lnf = OUT / "look-and-feel/org.ayo.desktop/contents/previews"
lnf.mkdir(parents=True, exist_ok=True)
img.save(str(lnf / "fullscreenpreview.jpg"), "JPG", 90)
img.scaled(QSize(600, 338), Qt.KeepAspectRatio, Qt.SmoothTransformation).save(str(lnf / "preview.png"))

# planche de détail : boutons de fenêtre et cadres agrandis x3
zoom = QImage(900, 300, QImage.Format_ARGB32_Premultiplied)
zoom.fill(QColor("#FBF7EE"))
zp = QPainter(zoom)
zp.setRenderHint(QPainter.Antialiasing)
for row, st in enumerate(["active", "hover", "pressed"]):
    for col, name in enumerate(["close", "minimize", "maximize", "restore"]):
        buttons[name].render(zp, f"{st}-center", QRectF(30 + col * 90, 20 + row * 90, 66, 66))
tooltip.draw(zp, 420, 40, 420, 90)
panel.draw(zp, 420, 160, 420, 110)
zp.end()
zoom.save(str(PREV / "detail-boutons-cadres.png"))


# --- 5. Écran de connexion SDDM -------------------------------------------
from PySide6.QtQuick import QQuickView  # noqa: E402


class Sddm(QObject):
    loginFailed = Signal()
    loginSucceeded = Signal()

    def __init__(self):
        super().__init__()
        self.calls = []

    @Slot(str, str, int)
    def login(self, user, password, session):
        self.calls.append((user, password, session))
        self.loginFailed.emit()

    @Slot()
    def powerOff(self): pass

    @Slot()
    def reboot(self): pass

    @Slot()
    def suspend(self): pass

    def _t(self): return True
    canPowerOff = Property(bool, _t, constant=True)
    canReboot = Property(bool, _t, constant=True)
    canSuspend = Property(bool, _t, constant=True)


class Users(QStandardItemModel):
    def __init__(self, entries=(("frejus", "Fréjus Bouraima"), ("invite", "Invité")), last="frejus"):
        super().__init__()
        self._lastname = last
        self.setItemRoleNames({Qt.UserRole + 1: b"name", Qt.UserRole + 2: b"realName",
                               Qt.UserRole + 3: b"icon"})
        for n, rn in entries:
            it = QStandardItem()
            it.setData(n, Qt.UserRole + 1)
            it.setData(rn, Qt.UserRole + 2)
            it.setData("", Qt.UserRole + 3)
            self.appendRow(it)

    def _last(self): return self._lastname
    lastUser = Property(str, _last, constant=True)

    def _li(self): return 0
    lastIndex = Property(int, _li, constant=True)


class Sessions(QStandardItemModel):
    def __init__(self):
        super().__init__()
        self.setItemRoleNames({Qt.UserRole + 1: b"name"})
        for n in ["Plasma (Wayland)", "Plasma (X11)"]:
            it = QStandardItem()
            it.setData(n, Qt.UserRole + 1)
            self.appendRow(it)

    def _li(self): return 0
    lastIndex = Property(int, _li, constant=True)


class Config(QObject):
    def _bg(self): return "background.png"
    background = Property(str, _bg, constant=True)


sddm, users, sessions, config = Sddm(), Users(), Sessions(), Config()
view = QQuickView()
ctx = view.rootContext()
ctx.setContextProperty("sddm", sddm)
ctx.setContextProperty("userModel", users)
ctx.setContextProperty("sessionModel", sessions)
ctx.setContextProperty("config", config)
qml_warnings = []
view.engine().warnings.connect(lambda ws: qml_warnings.extend(w.toString() for w in ws))
view.setResizeMode(QQuickView.SizeRootObjectToView)
view.setSource(QUrl.fromLocalFile(str(OUT / "sddm/ayo/Main.qml")))
if view.status() != QQuickView.Ready:
    for e in view.errors():
        errors.append("QML: " + e.toString())
else:
    view.resize(1920, 1080)
    view.show()

    def shot(name):
        app.processEvents()
        view.grabWindow().save(str(PREV / name))

    def step1():
        shot("sddm-connexion.png")
        view.rootObject().setProperty("failed", True)
        QTimer.singleShot(200, step2)

    def step2():
        shot("sddm-erreur.png")
        # vérifie que doLogin appelle bien sddm.login
        view.rootObject().setProperty("failed", False)
        from PySide6.QtCore import QMetaObject
        QMetaObject.invokeMethod(view.rootObject(), "doLogin")
        QTimer.singleShot(200, step3)

    def step3():
        if not sddm.calls or sddm.calls[0][0] != "frejus":
            errors.append(f"sddm.login non appelé correctement : {sddm.calls}")
        view.resize(3840, 2160)
        QTimer.singleShot(300, step4)

    def step4():
        img4k = view.grabWindow()
        img4k.scaled(QSize(1920, 1080), Qt.KeepAspectRatio, Qt.SmoothTransformation).save(str(PREV / "sddm-4k-reduit.png"))
        no_user_list()

    # Sans liste d'utilisateurs (SDDM masque les comptes, LDAP…) : il faut un champ identifiant
    sddm2 = Sddm()
    view2 = QQuickView()
    ctx2 = view2.rootContext()
    ctx2.setContextProperty("sddm", sddm2)
    ctx2.setContextProperty("userModel", Users(entries=(), last=""))
    ctx2.setContextProperty("sessionModel", sessions)
    ctx2.setContextProperty("config", config)
    view2.engine().warnings.connect(lambda ws: qml_warnings.extend(w.toString() for w in ws))
    view2.setResizeMode(QQuickView.SizeRootObjectToView)

    def no_user_list():
        view2.setSource(QUrl.fromLocalFile(str(OUT / "sddm/ayo/Main.qml")))
        if view2.status() != QQuickView.Ready:
            errors.extend("QML (sans liste) : " + e.toString() for e in view2.errors())
            app.quit()
            return
        view2.resize(1920, 1080)
        view2.show()
        QTimer.singleShot(500, no_user_step1)

    def no_user_step1():
        from PySide6.QtCore import QMetaObject
        app.processEvents()
        root2 = view2.rootObject()
        field = root2.findChild(QObject, "userField")
        if field is None or not field.property("visible"):
            errors.append("Sans liste d'utilisateurs : champ identifiant absent ou caché")
            app.quit()
            return
        QMetaObject.invokeMethod(root2, "doLogin")
        if sddm2.calls:
            errors.append(f"Sans liste : sddm.login appelé avec un identifiant vide : {sddm2.calls}")
        field.setProperty("text", "alice")
        app.processEvents()
        view2.grabWindow().save(str(PREV / "sddm-sans-liste.png"))
        QMetaObject.invokeMethod(root2, "doLogin")
        QTimer.singleShot(200, no_user_step2)

    def no_user_step2():
        if not sddm2.calls or sddm2.calls[-1][0] != "alice":
            errors.append(f"Sans liste : sddm.login non appelé avec « alice » : {sddm2.calls}")
        app.quit()

    QTimer.singleShot(800, step1)
    app.exec()
    QImage(str(PREV / "sddm-connexion.png")).scaled(QSize(800, 450), Qt.KeepAspectRatio, Qt.SmoothTransformation)\
        .save(str(OUT / "sddm/ayo/preview.png"))

print("Avertissements QML :", *qml_warnings, sep="\n  ") if qml_warnings else print("QML : aucun avertissement")
if errors:
    print("ERREURS :", *errors, sep="\n  ")
    sys.exit(1)
print("Tout est bon. Aperçus dans", PREV)
