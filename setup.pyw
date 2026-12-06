"""root Security Suite - setup (tek dosya: gerekli paketleri indirir, derler, kurar).

Çift tıkla:  setup.pyw        (Python 3.10+ yüklü olmalı)

  1) Gerekli uygulamalar indiriliyor  (pip: customtkinter, Pillow, pypresence, pyinstaller)
  2) Kurulum sihirbazı: dil (English / Türkçe) -> konum + seçenekler
  3) root derlenir (PyInstaller, birkaç dakika sürer), kopyalanır, kısayollar + kaldırıcı kaydı yapılır

Yönetici yetkisi istemez. Varsayılan konum: %LOCALAPPDATA%\\Programs\\root
Kaldırmak için: Windows Ayarlar > Uygulamalar > "root antivirus"   (veya  root-antivirus.exe --uninstall)
Derleme geçici klasörde yapılır ve sonunda silinir; proje klasörü temiz kalır.
"""
import math
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
ASSETS = os.path.join(HERE, "assets")
sys.path.insert(0, SRC)

from lang import t                                                     # noqa: E402  (yalnızca standart kütüphane)
from uninstall import desktop_dir, start_menu_dir, UNINSTALL_KEY, APP_EXE, SHORTCUT_NAME, NO_WINDOW  # noqa: E402

APP_NAME = "root"
VERSION = "2.0"
BG = "#090b10"


def python_cmd():
    """Alt süreçler için konsollu python.exe (pythonw.exe ile çalışıyorsak yanındaki python.exe)."""
    exe = sys.executable
    if os.path.basename(exe).lower() == "pythonw.exe":
        cand = os.path.join(os.path.dirname(exe), "python.exe")
        if os.path.exists(cand):
            return cand
    return exe


def default_install_dir():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "Programs", APP_NAME)


# ====================================================================== 1) GEREKLİ UYGULAMALARI İNDİR
def run_bootstrap():
    """Düz tkinter penceresi (customtkinter henüz yüklü olmayabilir). Bitince sihirbazı yeni süreçte açar."""
    import tkinter as tk
    from tkinter import ttk, messagebox

    root = tk.Tk()
    root.title("root Setup")
    root.configure(bg=BG)
    root.resizable(False, False)
    w, h = 460, 330
    root.geometry(f"{w}x{h}+{(root.winfo_screenwidth() - w) // 2}+{max(0, (root.winfo_screenheight() - h) // 2 - 30)}")

    try:
        logo = tk.PhotoImage(file=os.path.join(ASSETS, "root_logo.png")).subsample(3, 3)
        lbl = tk.Label(root, image=logo, bg=BG)
        lbl.image = logo
        lbl.pack(pady=(26, 8))
    except Exception:
        pass
    tk.Label(root, text="root", font=("Segoe UI", 22, "bold"), fg="#f1f5f9", bg=BG).pack()
    tk.Label(root, text="Gerekli uygulamalar indiriliyor...\nDownloading required components...",
             font=("Segoe UI", 12), fg="#cbd5e1", bg=BG, justify="center").pack(pady=(10, 12))

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("root.Horizontal.TProgressbar", troughcolor="#1e2536", background="#38bdf8",
                    bordercolor=BG, lightcolor="#38bdf8", darkcolor="#38bdf8")
    bar = ttk.Progressbar(root, mode="indeterminate", length=340, style="root.Horizontal.TProgressbar")
    bar.pack()
    bar.start(12)
    detail = tk.Label(root, text="", font=("Consolas", 9), fg="#64748b", bg=BG, wraplength=420)
    detail.pack(pady=(12, 0))

    q = queue.Queue()

    def work():
        cmd = [python_cmd(), "-m", "pip", "install", "--disable-pip-version-check",
               "-r", os.path.join(SRC, "requirements.txt")]
        tail = []
        try:
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                 encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
            for line in p.stdout:
                line = line.strip()
                if line:
                    tail = (tail + [line])[-25:]
                    q.put(("line", line))
            rc = p.wait()
        except Exception as e:  # noqa: BLE001
            q.put(("error", str(e)))
            return
        q.put(("done" if rc == 0 else "error", "\n".join(tail)))

    def poll():
        try:
            while True:
                kind, payload = q.get_nowait()
                if kind == "line":
                    detail.configure(text=payload[:110])
                elif kind == "done":
                    root.destroy()
                    # Yeni süreç: paketler temiz bir Python oturumunda yüklenir
                    subprocess.Popen([sys.executable, os.path.abspath(__file__), "--wizard"])
                    return
                else:
                    bar.stop()
                    messagebox.showerror(
                        "root Setup",
                        "Gerekli uygulamalar indirilemedi. İnternet bağlantını kontrol edip tekrar dene.\n"
                        "Could not download required components. Check your internet connection and try again.\n\n" + payload)
                    root.destroy()
                    return
        except queue.Empty:
            pass
        root.after(100, poll)

    threading.Thread(target=work, daemon=True).start()
    root.after(100, poll)
    root.mainloop()


# ====================================================================== 2) DERLE + KUR
def create_shortcut(lnk_path, target, workdir):
    def q(s):
        return "'" + s.replace("'", "''") + "'"
    script = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut(" + q(lnk_path) + ");"
        "$s.TargetPath=" + q(target) + ";"
        "$s.WorkingDirectory=" + q(workdir) + ";"
        "$s.IconLocation=" + q(target) + ";"
        "$s.Save()"
    )
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                   check=True, capture_output=True, creationflags=NO_WINDOW, timeout=30)


def register_uninstaller(install_dir, exe_path):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as k:
        winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, f"{APP_NAME} antivirus")
        winreg.SetValueEx(k, "DisplayVersion", 0, winreg.REG_SZ, VERSION)
        winreg.SetValueEx(k, "Publisher", 0, winreg.REG_SZ, APP_NAME)
        winreg.SetValueEx(k, "InstallLocation", 0, winreg.REG_SZ, install_dir)
        winreg.SetValueEx(k, "DisplayIcon", 0, winreg.REG_SZ, exe_path)
        winreg.SetValueEx(k, "UninstallString", 0, winreg.REG_SZ, f'"{exe_path}" --uninstall')
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)


def pyinstaller_cmd(tmp, ico, splash=None):
    sep = os.pathsep
    cmd = [
        python_cmd(), "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
        "--name", APP_EXE[:-4], "--icon", ico,
        "--collect-all", "customtkinter", "--hidden-import", "pypresence",
        "--distpath", os.path.join(tmp, "dist"), "--workpath", os.path.join(tmp, "work"), "--specpath", tmp,
        "--add-data", os.path.join(ASSETS, "pfp.png") + sep + ".",
        "--add-data", os.path.join(ASSETS, "root_logo.png") + sep + ".",
    ]
    bg = os.path.join(ASSETS, "bg.png")
    if os.path.exists(bg):
        cmd += ["--add-data", bg + sep + "."]
    if splash:
        cmd += ["--splash", splash]
    cmd.append(os.path.join(SRC, "main.pyw"))
    return cmd


def _run_pyinstaller(cmd, report):
    tail, n = [], 0
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    for line in p.stdout:
        line = line.strip()
        if not line:
            continue
        n += 1
        tail = (tail + [line])[-25:]
        # toplam satır sayısı belli değil: ilerleme çubuğu 0.05 -> 0.80 arasında yavaşlayarak dolar
        report(0.05 + 0.75 * (1 - math.exp(-n / 400)), t("setup_step_build"), line[:90])
    return p.wait(), tail


def build_app(tmp, report):
    from PIL import Image
    report(0.02, t("setup_step_build"), "")
    logo = os.path.join(ASSETS, "root_logo.png")
    ico = os.path.join(tmp, "root.ico")
    Image.open(logo).convert("RGBA").save(ico, sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])

    # açılış ekranı (başarısız olursa onsuz devam)
    splash = os.path.join(tmp, "splash.png")
    try:
        subprocess.run([python_cmd(), os.path.join(SRC, "make_splash.py"), logo, splash],
                       capture_output=True, creationflags=NO_WINDOW, timeout=60)
    except Exception:
        pass

    attempts = [splash, None] if os.path.exists(splash) else [None]
    tail = []
    for sp in attempts:
        rc, tail = _run_pyinstaller(pyinstaller_cmd(tmp, ico, sp), report)
        exe = os.path.join(tmp, "dist", APP_EXE)
        if rc == 0 and os.path.exists(exe):
            return exe
    raise RuntimeError("PyInstaller:\n" + "\n".join(tail[-12:]))


def do_install(opts, report):
    """Derler, kopyalar, kısayolları ve kaldırıcı kaydını oluşturur. Hata olursa exception fırlatır."""
    install_dir = opts["dir"]
    tmp = tempfile.mkdtemp(prefix="root_build_")
    try:
        built = build_app(tmp, report)

        report(0.85, t("setup_step_files"), "")
        os.makedirs(install_dir, exist_ok=True)
        for old in ("root.exe", "uninstall.exe"):               # eski sürümlerden kalanlar
            try:
                os.remove(os.path.join(install_dir, old))
            except OSError:
                pass
        exe_dst = os.path.join(install_dir, APP_EXE)
        shutil.copy2(built, exe_dst)

        report(0.92, t("setup_step_shortcuts"), "")
        if opts["desktop"]:
            create_shortcut(os.path.join(desktop_dir(), SHORTCUT_NAME), exe_dst, install_dir)
        if opts["startmenu"]:
            create_shortcut(os.path.join(start_menu_dir(), SHORTCUT_NAME), exe_dst, install_dir)

        report(0.97, t("setup_step_register"), "")
        register_uninstaller(install_dir, exe_dst)

        report(1.0, t("setup_done_title"), "")
        return exe_dst
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ====================================================================== SİHİRBAZ ARAYÜZÜ
def run_wizard():
    import tkinter as tk
    from tkinter import filedialog, messagebox
    import customtkinter as ctk
    from PIL import Image
    import lang

    class SetupApp(ctk.CTk):
        W, H = 560, 500

        def __init__(self):
            super().__init__()
            ctk.set_appearance_mode("dark")
            ctk.set_default_color_theme("blue")
            self.configure(fg_color=BG)
            self.title("root Setup")
            self.resizable(False, False)
            x = (self.winfo_screenwidth() - self.W) // 2
            y = (self.winfo_screenheight() - self.H) // 2
            self.geometry(f"{self.W}x{self.H}+{x}+{max(0, y - 30)}")
            try:
                self.iconphoto(True, tk.PhotoImage(file=os.path.join(ASSETS, "root_logo.png")))
            except Exception:
                pass

            self.q = queue.Queue()
            self.install_dir = tk.StringVar(value=default_install_dir())
            self.opt_desktop = tk.BooleanVar(value=True)
            self.opt_startmenu = tk.BooleanVar(value=True)
            self.opt_launch = tk.BooleanVar(value=True)
            self.installed_exe = None

            self.holder = ctk.CTkFrame(self, fg_color="transparent")
            self.holder.pack(fill="both", expand=True, padx=28, pady=24)
            self.show_language_page()

        def _new_page(self, subtitle):
            for w in self.holder.winfo_children():
                w.destroy()
            row = ctk.CTkFrame(self.holder, fg_color="transparent")
            row.pack(fill="x", pady=(0, 18))
            try:
                img = ctk.CTkImage(Image.open(os.path.join(ASSETS, "root_logo.png")), size=(52, 52))
                ctk.CTkLabel(row, image=img, text="").pack(side="left", padx=(0, 14))
            except Exception:
                pass
            col = ctk.CTkFrame(row, fg_color="transparent")
            col.pack(side="left")
            ctk.CTkLabel(col, text=APP_NAME, font=("Segoe UI", 26, "bold"), text_color="#f1f5f9").pack(anchor="w")
            ctk.CTkLabel(col, text=subtitle, font=("Consolas", 10, "bold"), text_color="#38bdf8").pack(anchor="w")
            page = ctk.CTkFrame(self.holder, fg_color="transparent")
            page.pack(fill="both", expand=True)
            return page

        # -- dil seçimi
        def show_language_page(self):
            page = self._new_page("SETUP  /  KURULUM")
            ctk.CTkLabel(page, text="Select your language\nDilini seç", font=("Segoe UI", 18, "bold"),
                         text_color="#f8fafc", justify="left").pack(anchor="w", pady=(10, 18))
            current = lang.get_language()
            for code, label in (("en", "English"), ("tr", "Türkçe")):
                ctk.CTkButton(
                    page, text=label, height=56, corner_radius=14, font=("Segoe UI", 16, "bold"),
                    fg_color="#2563eb" if code == current else "#1e2536",
                    hover_color="#1d4ed8" if code == current else "#334155",
                    command=lambda c=code: self._choose_language(c),
                ).pack(fill="x", pady=7)

        def _choose_language(self, code):
            lang.set_language(code)          # settings.json'a yazılır, uygulama bu dille açılır
            self.title(t("setup_title"))
            self.show_options_page()

        # -- konum + seçenekler
        def show_options_page(self):
            page = self._new_page("SECURITY SUITE v" + VERSION)
            ctk.CTkLabel(page, text=t("setup_welcome"), font=("Segoe UI", 18, "bold"), text_color="#f8fafc").pack(anchor="w")
            ctk.CTkLabel(page, text=t("setup_desc"), font=("Segoe UI", 13), text_color="#94a3b8").pack(anchor="w", pady=(2, 16))

            ctk.CTkLabel(page, text=t("setup_path"), font=("Segoe UI", 12, "bold"), text_color="#cbd5e1").pack(anchor="w")
            path_row = ctk.CTkFrame(page, fg_color="transparent")
            path_row.pack(fill="x", pady=(4, 14))
            ctk.CTkEntry(path_row, textvariable=self.install_dir, height=36, corner_radius=10,
                         fg_color="#11151f", border_color="#1e2536", font=("Consolas", 12)
                         ).pack(side="left", fill="x", expand=True)
            ctk.CTkButton(path_row, text=t("setup_browse"), width=90, height=36, corner_radius=10,
                          fg_color="#1e293b", hover_color="#334155", command=self._browse).pack(side="left", padx=(8, 0))

            for var, key in ((self.opt_desktop, "setup_desktop"), (self.opt_startmenu, "setup_startmenu"),
                             (self.opt_launch, "setup_launch")):
                ctk.CTkCheckBox(page, text=t(key), variable=var, font=("Segoe UI", 13)).pack(anchor="w", pady=5)

            ctk.CTkButton(page, text=t("setup_install"), height=46, corner_radius=14, font=("Segoe UI", 15, "bold"),
                          fg_color="#22c55e", hover_color="#16a34a", command=self._start_install).pack(side="bottom", fill="x")

        def _browse(self):
            folder = filedialog.askdirectory(title=t("setup_pick_dir"), initialdir=self.install_dir.get() or None)
            if folder:
                folder = os.path.normpath(folder)
                self.install_dir.set(folder if os.path.basename(folder).lower() == APP_NAME else os.path.join(folder, APP_NAME))

        # -- kurulum
        def _start_install(self):
            target = self.install_dir.get().strip()
            if not target:
                return
            opts = {"dir": os.path.normpath(target), "desktop": self.opt_desktop.get(), "startmenu": self.opt_startmenu.get()}

            page = self._new_page(t("setup_installing").upper())
            self.status_lbl = ctk.CTkLabel(page, text=t("setup_installing"), font=("Segoe UI", 14), text_color="#cbd5e1")
            self.status_lbl.pack(anchor="w", pady=(30, 10))
            self.bar = ctk.CTkProgressBar(page, height=14, corner_radius=8, progress_color="#38bdf8", fg_color="#1e2536")
            self.bar.pack(fill="x")
            self.bar.set(0)
            self.detail_lbl = ctk.CTkLabel(page, text="", font=("Consolas", 10), text_color="#64748b", anchor="w")
            self.detail_lbl.pack(fill="x", pady=(10, 0))

            def worker():
                try:
                    exe = do_install(opts, lambda frac, text, det="": self.q.put(("progress", frac, text, det)))
                    self.q.put(("done", exe, "", ""))
                except Exception as e:  # noqa: BLE001
                    self.q.put(("error", str(e), "", ""))

            threading.Thread(target=worker, daemon=True).start()
            self.after(80, self._poll)

        def _poll(self):
            try:
                while True:
                    kind, a, b, c = self.q.get_nowait()
                    if kind == "progress":
                        self.bar.set(a)
                        self.status_lbl.configure(text=b)
                        self.detail_lbl.configure(text=c)
                    elif kind == "done":
                        self.installed_exe = a
                        self.show_done_page()
                        return
                    elif kind == "error":
                        messagebox.showerror(t("setup_title"), t("setup_failed", err=a))
                        self.show_options_page()
                        return
            except queue.Empty:
                pass
            self.after(80, self._poll)

        # -- bitti
        def show_done_page(self):
            page = self._new_page(t("setup_done_title").upper())
            ctk.CTkLabel(page, text="✔", font=("Segoe UI", 54, "bold"), text_color="#22c55e").pack(pady=(24, 4))
            ctk.CTkLabel(page, text=t("setup_done_title"), font=("Segoe UI", 20, "bold"), text_color="#f8fafc").pack()
            ctk.CTkLabel(page, text=t("setup_done_desc"), font=("Segoe UI", 13), text_color="#94a3b8").pack(pady=(4, 0))
            ctk.CTkButton(page, text=t("setup_finish"), height=46, corner_radius=14, font=("Segoe UI", 15, "bold"),
                          fg_color="#2563eb", hover_color="#1d4ed8", command=self._finish).pack(side="bottom", fill="x")

        def _finish(self):
            if self.opt_launch.get() and self.installed_exe:
                try:
                    os.startfile(self.installed_exe)    # Windows
                except Exception:
                    pass
            self.destroy()

    SetupApp().mainloop()


# ====================================================================== GİRİŞ
def main():
    if "--wizard" in sys.argv:
        run_wizard()
    else:
        run_bootstrap()


if __name__ == "__main__":
    try:
        main()
    except Exception:  # pythonw'da konsol yok: hatayı pencerede göster
        try:
            import tkinter as tk
            from tkinter import messagebox
            r = tk.Tk()
            r.withdraw()
            messagebox.showerror("root Setup", traceback.format_exc()[-1500:])
        except Exception:
            pass
