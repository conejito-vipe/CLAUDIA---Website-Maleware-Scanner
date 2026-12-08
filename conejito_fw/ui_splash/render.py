"""Startbild im Stil des Microsoft-365-Startfensters, gezeichnet mit Pillow (ohne Qt und ohne tkinter).

Aussehen wie conejito_fw/ui_qt/splash.py: Karte mit abgerundeten Ecken und weichem Schatten, Chip mit dem Programmnamen, Minimieren/Schließen,
Logo in der Mitte, schlanker Ladebalken, Statuszeile mit Prozentzahl. Das Bild hat einen Alphakanal (Schatten halbtransparent) und wird unter
Windows als Layered Window gezeigt (conejito_fw/ui_splash/win.py).

Farben: Das Framework legt die Programmfarben nicht fest. Sie kommen aus der custom.css des Programms (theme_from_css: --splash-bg,
--splash-ink, --splash-muted, --splash-groove, --splash-accent oder --accent, --splash-accent-ink oder --accent-ink, --close-hover) oder aus
app.toml [theme]. Fehlt ein Eintrag, wirft render() ThemeError, damit kein Programm still mit fremden Farben startet.

Schnell: Schatten, Karte, Chip, Logo und Schaltflächen werden je (Farben, Name, Logo, Maßstab, Hover) nur einmal gezeichnet; pro Bild kommen
nur Ladebalken und Statuszeile dazu."""
from __future__ import annotations

import os
import re
import sys
from typing import Any, Dict, Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

KEYS = ("splash_bg", "splash_ink", "splash_muted", "splash_groove", "accent", "accent_ink", "close_hover")
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")

CARD_W, CARD_H = 765, 480               # wie ui_qt/splash.py
SHADOW = 28
RADIUS = 8
LOGO_BOX = (480, 330)
CAPTION = (46, 32)                      # Minimieren / Schließen


class ThemeError(ValueError):
    pass


def theme_from_css(text: str) -> Dict[str, str]:
    """Startbild-Farben aus einer custom.css (erster Wert je Variable)."""
    found: Dict[str, str] = {}
    for k, v in re.findall(r"--([a-z0-9-]+)\s*:\s*(#[0-9A-Fa-f]{6})\b", re.sub(r"/\*.*?\*/", "", text, flags=re.S)):
        found.setdefault(k, v)
    out = {}
    for key in KEYS:
        css = key.replace("_", "-")
        alt = "splash-" + css if key in ("accent", "accent_ink") else ""
        val = found.get(alt) or found.get(css)
        if val:
            out[key] = val
    return out


def check_theme(theme: Dict[str, Any]) -> Dict[str, Tuple[int, int, int]]:
    """Alle Startbild-Farben müssen vom Projekt kommen (#rrggbb)."""
    out = {}
    missing = [k for k in KEYS if not HEX_RE.match(str(theme.get(k) or ""))]
    if missing:
        raise ThemeError("Farben fehlen im Projekt (app.toml [theme]): %s" % ", ".join(missing))
    for k in KEYS:
        h = theme[k]
        out[k] = (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))
    return out


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    names = (["seguisb.ttf", "segoeuib.ttf"] if bold else ["segoeui.ttf"]) + (["DejaVuSans-Bold.ttf"] if bold else ["DejaVuSans.ttf"])
    dirs = [os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")] if sys.platform == "win32" else []
    dirs += ["/usr/share/fonts/truetype/dejavu", "/Library/Fonts", "/System/Library/Fonts"]
    for n in names:
        for d in dirs:
            p = os.path.join(d, n)
            if os.path.isfile(p):
                return ImageFont.truetype(p, size)
    try:
        return ImageFont.truetype(names[0], size)
    except OSError:
        return ImageFont.load_default()


def _elide(draw: ImageDraw.ImageDraw, text: str, font: Any, width: int) -> str:
    if draw.textlength(text, font=font) <= width:
        return text
    while text and draw.textlength(text + "…", font=font) > width:
        text = text[:-1]
    return text + "…"


_logo_cache: Dict[Tuple[str, int, int], Optional[Image.Image]] = {}


def _logo(path: str, box: Tuple[int, int]) -> Optional[Image.Image]:
    key = (path, box[0], box[1])
    if key not in _logo_cache:
        try:
            im = Image.open(path).convert("RGBA")
            im.thumbnail(box, Image.LANCZOS)
            _logo_cache[key] = im
        except (OSError, ValueError):
            _logo_cache[key] = None
    return _logo_cache[key]


def geometry(scale: float = 1.0) -> Dict[str, Tuple[int, int, int, int]]:
    """Lage der Schaltflächen im Bild (für Klicks im Fenster): {'min': (x0, y0, x1, y1), 'close': ...}."""
    s, sh = scale, int(SHADOW * scale)
    cw, ch = int(CAPTION[0] * s), int(CAPTION[1] * s)
    right, top = sh + int(CARD_W * s), sh
    return {"close": (right - cw, top, right, top + ch), "min": (right - 2 * cw, top, right - cw, top + ch)}


def size(scale: float = 1.0) -> Tuple[int, int]:
    return int((CARD_W + 2 * SHADOW) * scale), int((CARD_H + 2 * SHADOW) * scale)


def render(theme: Dict[str, Any], name: str, logo_path: str, pct: Optional[float], status: str, scale: float = 1.0,
           hover: str = "", phase: float = 0.0) -> Image.Image:
    """Ein Bild des Startfensters (RGBA, mit Schatten). pct None = Dauer unbekannt (laufender Abschnitt, phase 0..1)."""
    c = check_theme(theme)
    s = scale
    W, H = size(s)
    key = (tuple(sorted(c.items())), name, logo_path, round(s, 3), hover)
    base = _static_cache.get(key)
    if base is None:
        base = _static(c, name, logo_path, s, hover)
        if len(_static_cache) > 8:
            _static_cache.clear()
        _static_cache[key] = base
    img = base.copy()
    d = ImageDraw.Draw(img)
    sh = int(SHADOW * s)
    cx0, cx1, cy1 = sh, sh + int(CARD_W * s), sh + int(CARD_H * s)
    f_txt = _font(int(12 * s * 1.1))
    bar_y = cy1 - int(12 * s) - int(18 * s) - int(8 * s) - int(6 * s)
    bx0, bx1, bh = cx0 + int(16 * s), cx1 - int(16 * s), max(2, int(6 * s))
    d.rounded_rectangle((bx0, bar_y, bx1, bar_y + bh), bh // 2, fill=c["splash_groove"] + (255,))
    if pct is None:
        seg = (bx1 - bx0) * 0.25
        a = bx0 + (bx1 - bx0 + seg) * (phase % 1.0) - seg
        sx0, sx1 = max(bx0, a), min(bx1, a + seg)
    else:
        sx0, sx1 = bx0, bx0 + (bx1 - bx0) * max(0.0, min(100.0, pct)) / 100.0
    if sx1 - sx0 >= bh:
        d.rounded_rectangle((sx0, bar_y, sx1, bar_y + bh), bh // 2, fill=c["accent"] + (255,))
    ty = bar_y + bh + int(8 * s)
    ptxt = "" if pct is None else "%d %%" % int(pct)
    pw = d.textlength(ptxt, font=f_txt)
    d.text((bx0, ty), _elide(d, status, f_txt, int(bx1 - bx0 - pw - 16 * s)), font=f_txt, fill=c["splash_muted"] + (255,))
    if ptxt:
        d.text((bx1 - pw, ty), ptxt, font=f_txt, fill=c["splash_muted"] + (255,))
    return img


_static_cache: Dict[Any, Image.Image] = {}


def _static(c: Dict[str, Tuple[int, int, int]], name: str, logo_path: str, s: float, hover: str) -> Image.Image:
    """Alles, was sich zwischen zwei Bildern nicht ändert (Schatten, Karte, Chip, Schaltflächen, Logo)."""
    W, H = size(s)
    sh, r = int(SHADOW * s), max(2, int(RADIUS * s))
    cx0, cy0, cx1, cy1 = sh, sh, sh + int(CARD_W * s), sh + int(CARD_H * s)

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow = Image.new("L", (W, H), 0)                                    # weicher Schatten wie QGraphicsDropShadowEffect (Versatz 6, Alpha 95)
    ImageDraw.Draw(shadow).rounded_rectangle((cx0, cy0 + int(6 * s), cx1, cy1 + int(6 * s)), r, fill=95)
    shadow = shadow.filter(ImageFilter.GaussianBlur(SHADOW * s * 0.45))
    img.paste((0, 0, 0, 255), (0, 0), shadow)

    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((cx0, cy0, cx1, cy1), r, fill=c["splash_bg"] + (255,))

    f_chip, f_cap = _font(int(12 * s * 1.1), True), _font(int(13 * s * 1.1))
    tw = d.textlength(name, font=f_chip)                                  # Chip mit dem Namen
    px, py = int(10 * s), int(3 * s)
    asc, desc = f_chip.getmetrics()
    x0, y0 = cx0 + int(14 * s), cy0 + int(8 * s) + int((CAPTION[1] * s - (asc + desc + 2 * py)) / 2)
    d.rounded_rectangle((x0, y0, x0 + tw + 2 * px, y0 + asc + desc + 2 * py), int(4 * s), fill=c["accent"] + (255,))
    d.text((x0 + px, y0 + py), name, font=f_chip, fill=c["accent_ink"] + (255,))

    g = geometry(s)                                                       # Minimieren / Schließen
    for key, glyph in (("min", "–"), ("close", "✕")):
        bx0, by0, bx1, by1 = g[key]
        ink = c["splash_ink"]
        if hover == key:
            if key == "close":
                d.rounded_rectangle((bx0, by0, bx1, by1 + r), r, fill=c["close_hover"] + (255,), corners=(False, True, False, False))
                ink = (255, 255, 255)
            else:
                d.rectangle((bx0, by0, bx1, by1), fill=c["splash_ink"] + (20,))
        gw = d.textlength(glyph, font=f_cap)
        a2, d2 = f_cap.getmetrics()
        d.text((bx0 + (bx1 - bx0 - gw) / 2, by0 + (by1 - by0 - a2 - d2) / 2), glyph, font=f_cap, fill=ink + (255,))

    bar_y = cy1 - int(12 * s) - int(18 * s) - int(8 * s) - int(6 * s)     # Ladebalken (6 px hoch), darunter Statuszeile
    top_area = cy0 + int(8 * s) + int(CAPTION[1] * s)
    lg = _logo(logo_path, (int(LOGO_BOX[0] * s), int(LOGO_BOX[1] * s)))
    if lg is not None:
        lx = (cx0 + cx1 - lg.width) // 2
        ly = top_area + (bar_y - top_area - lg.height) // 2
        card.alpha_composite(lg, (lx, ly))

    img.alpha_composite(card)
    return img
