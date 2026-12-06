"""Kaldırma işlemi (root-antivirus.exe --uninstall) + kurulum/kaldırma için ortak Windows yardımcıları."""
import os
import subprocess
import sys
from pathlib import Path

UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\root"
APP_EXE = "root-antivirus.exe"
SHORTCUT_NAME = "root.lnk"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _known_folder(csidl, fallback):
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(0, csidl, 0, 0, buf)
        if buf.value:
            return buf.value
    except Exception:
        pass
    return fallback


def desktop_dir():
    return _known_folder(0x10, os.path.join(str(Path.home()), "Desktop"))        # CSIDL_DESKTOPDIRECTORY


def start_menu_dir():
    fallback = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs")
    return _known_folder(0x02, fallback)                                          # CSIDL_PROGRAMS (kullanıcı)


def run():
    """Kurulu root-antivirus.exe'den çağrılır: kısayolları ve kayıt defteri girdisini siler, klasörü kaldırır."""
    exe = os.path.abspath(sys.executable)
    install_dir = os.path.dirname(exe)
    # Güvenlik: yalnızca kurulu .exe'den çalışır (geliştirme klasörünü asla silmez)
    if not getattr(sys, "frozen", False) or os.path.basename(exe).lower() != APP_EXE:
        return

    import tkinter as tk
    from tkinter import messagebox
    import lang
    from lang import t

    lang.load_language()
    tk_root = tk.Tk()
    tk_root.withdraw()
    if not messagebox.askyesno(t("setup_uninstall_title"), t("setup_uninstall_confirm")):
        return

    for folder in (desktop_dir(), start_menu_dir()):
        try:
            os.remove(os.path.join(folder, SHORTCUT_NAME))
        except OSError:
            pass
    try:
        import winreg
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY)
    except Exception:
        pass

    messagebox.showinfo(t("setup_uninstall_title"), t("setup_uninstall_done"))

    # Çalışan exe kendini silemez: biz kapandıktan sonra klasörü ayrı bir cmd siler
    subprocess.Popen(
        ["cmd", "/c", f'ping 127.0.0.1 -n 4 > nul & rmdir /s /q "{install_dir}"'],
        creationflags=NO_WINDOW,
    )
