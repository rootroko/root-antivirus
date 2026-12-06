import os
import sys

try:
    import pyi_splash          # yalnızca PyInstaller --splash ile derlenen .exe'de vardır
except ImportError:
    pyi_splash = None

# Klasör yapısı:  src\ (kod)   assets\ (resimler)
# .exe içinde her şey sys._MEIPASS altında düz klasörde açılır.
if getattr(sys, "frozen", False):
    SRC_DIR = ASSETS_DIR = sys._MEIPASS
else:
    SRC_DIR = os.path.dirname(os.path.abspath(__file__))
    ASSETS_DIR = os.path.join(os.path.dirname(SRC_DIR), "assets")
    if not os.path.isdir(ASSETS_DIR):          # eski düz klasör yapısı için geri dönüş
        ASSETS_DIR = SRC_DIR
    if SRC_DIR not in sys.path:
        sys.path.insert(0, SRC_DIR)

# ui.py ve background.py "root_logo.png", "bg.png" gibi dosyaları göreli yoldan açar
os.chdir(ASSETS_DIR)

# Kaldırıcı: "root-antivirus.exe --uninstall" (Windows Ayarlar > Uygulamalar buradan çağırır)
if "--uninstall" in sys.argv:
    if pyi_splash:
        try:
            pyi_splash.close()
        except Exception:
            pass
    import uninstall
    uninstall.run()
    sys.exit(0)

from PIL import Image, ImageDraw

import lang
lang.load_language()


def create_logo():
    """pfp.png -> yuvarlak root_logo.png (yalnızca eksikse veya pfp daha yeniyse)."""
    if not os.path.exists("pfp.png"):
        return
    try:
        if os.path.exists("root_logo.png") and os.path.getmtime("root_logo.png") >= os.path.getmtime("pfp.png"):
            return
        img = Image.open("pfp.png").convert("RGBA")
        width, height = img.size
        min_dim = min(width, height)
        left = (width - min_dim) / 2
        top = (height - min_dim) / 2
        right = (width + min_dim) / 2
        bottom = (height + min_dim) / 2
        img = img.crop((left, top, right, bottom))
        img = img.resize((256, 256), Image.Resampling.LANCZOS)
        mask = Image.new("L", (256, 256), 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((0, 0, 256, 256), fill=255)
        result = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        result.paste(img, (0, 0), mask=mask)
        result.save("root_logo.png")
    except Exception:
        pass


create_logo()

from ui import AVApp

if __name__ == "__main__":
    app = AVApp()
    if pyi_splash:
        def _close_splash():
            try:
                pyi_splash.close()
            except Exception:
                pass
        app.after(400, _close_splash)     # pencere çizildikten hemen sonra açılış ekranını kapat
    app.mainloop()
