"""root_logo.png'den PyInstaller açılış ekranı (splash.png) üretir. setup.pyw otomatik çalıştırır.

Kullanım:  python make_splash.py <root_logo.png> <cikis_splash.png>
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

LOGO = sys.argv[1] if len(sys.argv) > 1 else "root_logo.png"
OUT = sys.argv[2] if len(sys.argv) > 2 else "splash.png"

W, H = 480, 300
BG, BORDER, ACCENT = (9, 11, 16), (30, 37, 54), (56, 189, 248)
VERSION = "2.0"


def font(names, size):
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except Exception:
            continue
    try:
        return ImageFont.load_default(size)
    except Exception:
        return ImageFont.load_default()


BOLD = ["segoeuib.ttf", "seguisb.ttf", "DejaVuSans-Bold.ttf"]
REG = ["segoeui.ttf", "DejaVuSans.ttf"]
MONO = ["consolab.ttf", "consola.ttf", "DejaVuSansMono-Bold.ttf"]

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)
d.rectangle((0, 0, W - 1, H - 1), outline=BORDER, width=2)


def centered(text, y, f, fill):
    d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)


logo = Image.open(LOGO).convert("RGBA").resize((104, 104), Image.Resampling.LANCZOS)
img.paste(logo, ((W - 104) // 2, 34), logo)
centered("root", 148, font(BOLD, 32), (241, 245, 249))
centered(f"SECURITY SUITE v{VERSION}", 196, font(MONO, 12), ACCENT)
d.rectangle((90, 236, W - 90, 239), fill=BORDER)
d.rectangle((90, 236, 90 + 110, 239), fill=ACCENT)
centered("Loading...   \u2022   Y\u00fckleniyor...", 254, font(REG, 15), (148, 163, 184))

os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
img.save(OUT)
print("splash olusturuldu:", OUT)
