"""Volto già scontornato su sfondo NERO (es. emanuela_addeo.jpg):
rende trasparente il nero collegato ai bordi e salva un PNG 320x400
con la stessa impaginazione dei volti in img/faces (mento a ~78% dell'altezza).

uso: python tools/cut_face_black.py <cartella progetto>
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops

root = Path(sys.argv[1])
out_dir = root / "img" / "faces"

# nome: (file sorgente, x centro viso, y del mento nell'originale)
SOURCES = {
    "emanuela_addeo": ("emanuela_addeo.jpg", 400, 1495),
}
W, H = 320, 400
CHIN_Y = 312      # dove cade il mento nell'output
THRESH = 34       # sotto questa luminosità (canale max) è "sfondo nero"

for name, (fname, face_x, chin) in SOURCES.items():
    src = Image.open(root / "img" / fname).convert("RGB")
    # maschera dei pixel scuri, poi flood-fill dai bordi: solo il nero esterno diventa sfondo
    r, g, b = src.split()
    mx = ImageChops.lighter(ImageChops.lighter(r, g), b)
    dark = mx.point(lambda v: 255 if v < THRESH else 0)
    bg = dark.copy()
    w, h = bg.size
    seeds = [(x, 0) for x in range(0, w, 8)] + [(x, h - 1) for x in range(0, w, 8)] + \
            [(0, y) for y in range(0, h, 8)] + [(w - 1, y) for y in range(0, h, 8)]
    for s in seeds:
        if bg.getpixel(s) == 255:
            ImageDraw.floodfill(bg, s, 128)
    alpha = bg.point(lambda v: 0 if v == 128 else 255)
    # bordo morbido: erosione leggera + sfumatura
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(2))
    img = src.copy()
    img.putalpha(alpha)

    # scala in modo che l'intero cappello stia nel riquadro e il mento cada a CHIN_Y
    scale = CHIN_Y / chin
    sw_, sh_ = round(w * scale), round(h * scale)
    small = img.resize((sw_, sh_), Image.LANCZOS)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # il viso (non il cappello) va al centro orizzontale
    canvas.paste(small, (round(W / 2 - face_x * scale), 0), small)

    # sfuma la parte bassa come gli altri volti
    fade = Image.new("L", (W, H), 255)
    px = fade.load()
    start = int(H * 0.82)
    for y in range(start, H):
        v = int(255 * (1 - (y - start) / (H - start)))
        for x in range(W):
            px[x, y] = v
    canvas.putalpha(ImageChops.multiply(canvas.getchannel("A"), fade))
    canvas.save(out_dir / f"{name}.png", optimize=True)
    print("ok", name, (sw_, sh_))
