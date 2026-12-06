import os
import json
import shutil
import ctypes
import threading
import queue
import time
import platform
from pathlib import Path
import customtkinter as ctk
from tkinter import messagebox, filedialog
from PIL import Image

from signatures import (
    get_quick_scan_paths,
    get_normal_scan_paths,
    get_deep_scan_paths,
    collect_firmware_and_system_checks,
)
from scanner import scan_worker
from background import BackgroundManager
from lang import t, sev_label, get_language, set_language
from root_rpc import start_presence

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

APP_NAME = "root"
VERSION = "2.0"


class AVApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} Security v{VERSION}")
        self.geometry("1220x820")
        self.minsize(1060, 720)
        self.overrideredirect(True)
        self.configure(fg_color="#090b10")

        self.after(10, self._enable_taskbar_and_alttab)

        try:
            self.iconphoto(True, ctk.PhotoImage(file="root_logo.png"))
        except Exception:
            pass

        self.bg_label = ctk.CTkLabel(self, text="")
        self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        self.bg_manager = BackgroundManager(self, self.bg_label, width=1220, height=820)

        self.result_queue = queue.Queue()
        self.stop_flag = threading.Event()
        self.all_hits = []
        self.filtered_hits = []
        self.scan_running = False
        self.selected_hit = None
        self.current_filter = "all"      # iç değerler: all / Yüksek / Orta / Düşük
        self.current_page = 0
        self.items_per_page = 25
        self.current_page_key = "home"
        self.last_scan = None
        self._mini_win = None
        self._brand_moved = False

        self.quarantine_dir = Path.home() / ".root_quarantine"
        self.quarantine_dir.mkdir(exist_ok=True)
        self.meta_file = self.quarantine_dir / "index.json"

        self.pages = {}
        self.nav_buttons = {}

        self._build_layout()
        self.show_page("home")
        self._poll_queue()
        start_presence()      # Discord Rich Presence (root_rpc.py'de Client ID boşsa hiçbir şey yapmaz)

    def _enable_taskbar_and_alttab(self):
        try:
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            if not hwnd:
                hwnd = self.winfo_id()

            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            WS_EX_TOOLWINDOW = 0x00000080

            style = ctypes.windll.user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
            style = (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
            ctypes.windll.user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, style)

            SWP_NOMOVE = 0x0002
            SWP_NOSIZE = 0x0001
            SWP_NOZORDER = 0x0004
            SWP_FRAMECHANGED = 0x0020
            ctypes.windll.user32.SetWindowPos(
                hwnd, 0, 0, 0, 0, 0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED
            )
        except Exception:
            pass

    def minimize_window(self):
        self.withdraw()
        self.after(150, self._show_from_taskbar)

    def _show_from_taskbar(self):
        try:
            if self._mini_win and self._mini_win.winfo_exists():
                self._mini_win.destroy()
        except Exception:
            pass

        self._mini_win = ctk.CTkToplevel(self)
        self._mini_win.title(f"{APP_NAME} Security")
        self._mini_win.geometry("1x1+0+0")
        self._mini_win.iconify()
        self._mini_win.bind("", self._restore_from_mini)

    def _restore_from_mini(self, event=None):
        try:
            if self._mini_win and self._mini_win.winfo_exists():
                self._mini_win.destroy()
        except Exception:
            pass
        self._mini_win = None
        self.deiconify()
        self.after(10, self._enable_taskbar_and_alttab)

    # ---------------- ANA YERLEŞİM ----------------
    def _build_layout(self):
        self._root_container = ctk.CTkFrame(self, fg_color="transparent")
        root_container = self._root_container
        root_container.pack(fill="both", expand=True, padx=14, pady=14)

        sidebar = ctk.CTkFrame(
            root_container, width=240, corner_radius=26,
            fg_color="#11151f", border_width=1, border_color="#1e2536"
        )
        sidebar.pack(side="left", fill="y", padx=(0, 14))
        sidebar.pack_propagate(False)
        sidebar.bind("<Button-1>", self._start_move)
        sidebar.bind("<B1-Motion>", self._do_move)

        brand_box = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand_box.pack(fill="x", padx=20, pady=(24, 18))

        try:
            logo_img = ctk.CTkImage(Image.open("root_logo.png"), size=(48, 48))
            logo_lbl = ctk.CTkLabel(brand_box, image=logo_img, text="")
            logo_lbl.pack(side="left", padx=(0, 12))
        except Exception:
            pass

        title_col = ctk.CTkFrame(brand_box, fg_color="transparent")
        title_col.pack(side="left")
        ctk.CTkLabel(
            title_col, text=APP_NAME, font=("Segoe UI", 24, "bold"), text_color="#f1f5f9"
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_col, text=f"SECURITY SUITE v{VERSION}", font=("Consolas", 10, "bold"), text_color="#38bdf8"
        ).pack(anchor="w")

        # Logo + "root" yazısı alanı: tıklanınca Ana Menü açılır (görünmez buton)
        self._brand_moved = False
        self._make_brand_clickable(brand_box)

        ctk.CTkFrame(sidebar, height=1, fg_color="#1e2536").pack(fill="x", padx=18, pady=(0, 16))

        menu_items = [
            ("home", f"🏠   {t('nav_home')}"),
            ("scan", f"🛡️   {t('nav_scan')}"),
            ("firmware", f"🧬   {t('nav_firmware')}"),
            ("quarantine", f"🔒   {t('nav_quarantine')}"),
        ]
        for key, text in menu_items:
            btn = ctk.CTkButton(
                sidebar, text=text, anchor="w", height=44, corner_radius=14,
                font=("Segoe UI", 14, "bold"),
                fg_color="transparent", hover_color="#1b2234",
                text_color="#94a3b8",
                command=lambda k=key: self.show_page(k)
            )
            btn.pack(fill="x", padx=16, pady=4)
            self.nav_buttons[key] = btn

        sys_card = ctk.CTkFrame(
            sidebar, corner_radius=18, fg_color="#161c2a", border_width=1, border_color="#232c42"
        )
        sys_card.pack(side="bottom", fill="x", padx=16, pady=18)
        ctk.CTkLabel(
            sys_card, text=t("protection_active"), font=("Segoe UI", 11, "bold"), text_color="#22c55e"
        ).pack(anchor="w", padx=14, pady=(12, 2))
        ctk.CTkLabel(
            sys_card,
            text=f"{platform.system()} {platform.release()}\n{t('engine_line')}",
            font=("Consolas", 11), text_color="#94a3b8", justify="left"
        ).pack(anchor="w", padx=14, pady=(0, 12))

        right_area = ctk.CTkFrame(root_container, fg_color="transparent")
        right_area.pack(side="right", fill="both", expand=True)

        topbar = ctk.CTkFrame(
            right_area, height=62, corner_radius=22,
            fg_color="#11151f", border_width=1, border_color="#1e2536"
        )
        topbar.pack(fill="x", pady=(0, 14))
        topbar.pack_propagate(False)
        topbar.bind("<Button-1>", self._start_move)
        topbar.bind("<B1-Motion>", self._do_move)

        self.page_title_lbl = ctk.CTkLabel(
            topbar, text=t("nav_home"), font=("Segoe UI", 19, "bold"), text_color="#f8fafc"
        )
        self.page_title_lbl.pack(side="left", padx=22)
        self.page_title_lbl.bind("<Button-1>", self._start_move)

        close_btn = ctk.CTkButton(
            topbar, text="✕", width=38, height=38, corner_radius=12,
            fg_color="#1e2536", hover_color="#dc2626", text_color="#f8fafc",
            font=("Segoe UI", 15, "bold"), command=self.destroy
        )
        close_btn.pack(side="right", padx=14)

        min_btn = ctk.CTkButton(
            topbar, text="—", width=38, height=38, corner_radius=12,
            fg_color="#1e2536", hover_color="#334155", text_color="#cbd5e1",
            font=("Segoe UI", 14, "bold"), command=self.minimize_window
        )
        min_btn.pack(side="right", padx=(0, 6))

        # Dil değiştirme: TR | EN
        self.lang_seg = ctk.CTkSegmentedButton(
            topbar, values=["TR", "EN"], command=self._on_language_change,
            font=("Segoe UI", 12, "bold"), height=32, corner_radius=10,
            fg_color="#1e2536", unselected_color="#1e2536", unselected_hover_color="#334155",
            selected_color="#2563eb", selected_hover_color="#1d4ed8",
        )
        self.lang_seg.set(get_language().upper())
        self.lang_seg.pack(side="right", padx=(0, 10))

        self.global_status = ctk.CTkLabel(
            topbar, text=t("system_ready"), font=("Segoe UI", 13, "bold"), text_color="#22c55e"
        )
        self.global_status.pack(side="right", padx=16)

        self.content_holder = ctk.CTkFrame(right_area, fg_color="transparent")
        self.content_holder.pack(fill="both", expand=True)

        self._build_home_page()
        self._build_scan_page()
        self._build_firmware_page()
        self._build_quarantine_page()

    # ---------------- DİL DEĞİŞTİRME ----------------
    def _on_language_change(self, choice):
        code = choice.lower()
        if code == get_language():
            return
        if self.scan_running:
            self.lang_seg.set(get_language().upper())
            messagebox.showinfo(t("warn_title"), t("lang_busy"))
            return
        set_language(code)
        # Butonun tıklama animasyonu bitsin, sonra arayüzü yeni dille yeniden kur
        self.after(200, self._rebuild_ui)

    def _rebuild_ui(self):
        page_key = self.current_page_key
        self._root_container.destroy()
        self.pages = {}
        self.nav_buttons = {}
        self.selected_hit = None
        self._build_layout()

        self.stat_threats.configure(text=str(len(self.all_hits)))
        if self.last_scan:
            self._show_scan_summary(self.last_scan)
        self.filter_var.set(self._filter_label(self.current_filter))
        if self.last_scan is not None or self.all_hits:
            self._apply_filter(self.filter_var.get())
        self.show_page(page_key)

    # ---------------- ANA MENÜ SAYFASI ----------------
    def _build_home_page(self):
        page = ctk.CTkFrame(self.content_holder, fg_color="transparent")
        self.pages["home"] = page

        hero = ctk.CTkFrame(
            page, corner_radius=26, fg_color="#11151f", border_width=1, border_color="#1e2536"
        )
        hero.pack(fill="x", pady=(0, 14))

        hero_inner = ctk.CTkFrame(hero, fg_color="transparent")
        hero_inner.pack(fill="x", padx=28, pady=26)

        self.hero_badge = ctk.CTkLabel(
            hero_inner, text=t("home_badge_safe"), font=("Consolas", 12, "bold"), text_color="#22c55e"
        )
        self.hero_badge.pack(anchor="w")

        self.hero_heading = ctk.CTkLabel(
            hero_inner, text=t("home_heading_default"),
            font=("Segoe UI", 26, "bold"), text_color="#f8fafc"
        )
        self.hero_heading.pack(anchor="w", pady=(6, 4))

        self.hero_sub = ctk.CTkLabel(
            hero_inner,
            text=t("hero_sub"),
            font=("Segoe UI", 14), text_color="#94a3b8"
        )
        self.hero_sub.pack(anchor="w", pady=(0, 18))

        btn_row = ctk.CTkFrame(hero_inner, fg_color="transparent")
        btn_row.pack(anchor="w")

        ctk.CTkButton(
            btn_row, text=t("btn_quick_scan"), height=44, width=190, corner_radius=14,
            font=("Segoe UI", 14, "bold"), fg_color="#2563eb", hover_color="#1d4ed8",
            command=lambda: self._launch_from_home("quick")
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row, text=t("btn_deep_fw"), height=44, width=210, corner_radius=14,
            font=("Segoe UI", 14, "bold"), fg_color="#0f766e", hover_color="#115e59",
            command=lambda: self._launch_from_home("deep")
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row, text=t("btn_inspect_folder"), height=44, width=190, corner_radius=14,
            font=("Segoe UI", 14, "bold"), fg_color="#1e2536", hover_color="#334155",
            command=self._scan_folder_from_home
        ).pack(side="left")

        cards = ctk.CTkFrame(page, fg_color="transparent")
        cards.pack(fill="x", pady=(0, 14))
        cards.grid_columnconfigure((0, 1, 2), weight=1)

        self.stat_threats = self._make_stat_card(cards, 0, t("stat_last_finding"), "0", "#f87171")
        self.stat_quarantine = self._make_stat_card(cards, 1, t("stat_quarantine"), "0", "#fbbf24")
        self.stat_engine = self._make_stat_card(cards, 2, t("stat_engine"), t("engine_value"), "#38bdf8")

        info_box = ctk.CTkFrame(
            page, corner_radius=24, fg_color="#11151f", border_width=1, border_color="#1e2536"
        )
        info_box.pack(fill="both", expand=True)

        ctk.CTkLabel(
            info_box, text=t("summary_title"),
            font=("Segoe UI", 16, "bold"), text_color="#e2e8f0"
        ).pack(anchor="w", padx=24, pady=(20, 8))

        self.home_summary_lbl = ctk.CTkLabel(
            info_box,
            text=t("summary_default"),
            font=("Segoe UI", 13), text_color="#94a3b8", justify="left"
        )
        self.home_summary_lbl.pack(anchor="w", padx=24, pady=(0, 20))

    def _make_stat_card(self, parent, col, title, value, color):
        card = ctk.CTkFrame(
            parent, corner_radius=22, fg_color="#11151f", border_width=1, border_color="#1e2536"
        )
        card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 7, 0 if col == 2 else 7))
        ctk.CTkLabel(card, text=title, font=("Segoe UI", 13, "bold"), text_color="#94a3b8").pack(
            anchor="w", padx=20, pady=(18, 4)
        )
        val_lbl = ctk.CTkLabel(card, text=value, font=("Segoe UI", 24, "bold"), text_color=color)
        val_lbl.pack(anchor="w", padx=20, pady=(0, 18))
        return val_lbl

    # ---------------- TARAMA MERKEZİ ----------------
    def _build_scan_page(self):
        page = ctk.CTkFrame(self.content_holder, fg_color="transparent")
        self.pages["scan"] = page

        ctrl = ctk.CTkFrame(
            page, corner_radius=22, fg_color="#11151f", border_width=1, border_color="#1e2536"
        )
        ctrl.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(ctrl, text=t("lbl_mode"), font=("Segoe UI", 14, "bold"), text_color="#cbd5e1").pack(
            side="left", padx=(20, 10), pady=14
        )
        if not hasattr(self, "mode_var"):
            self.mode_var = ctk.StringVar(value="normal")
        for val, label in [("quick", t("mode_quick")), ("normal", t("mode_normal")), ("deep", t("mode_deep"))]:
            ctk.CTkRadioButton(
                ctrl, text=label, variable=self.mode_var, value=val,
                font=("Segoe UI", 13), fg_color="#38bdf8"
            ).pack(side="left", padx=8)

        self.scan_btn = ctk.CTkButton(
            ctrl, text=t("btn_scan"), width=110, height=38, corner_radius=12,
            font=("Segoe UI", 13, "bold"), fg_color="#22c55e", hover_color="#16a34a",
            command=self.start_scan
        )
        self.scan_btn.pack(side="left", padx=(18, 6), pady=12)

        self.stop_btn = ctk.CTkButton(
            ctrl, text=t("btn_stop"), width=105, height=38, corner_radius=12,
            font=("Segoe UI", 13, "bold"), fg_color="#ef4444", hover_color="#dc2626",
            state="disabled", command=self.stop_scan
        )
        self.stop_btn.pack(side="left", padx=6, pady=12)

        ctk.CTkButton(
            ctrl, text=t("btn_pick_folder"), width=135, height=38, corner_radius=12,
            font=("Segoe UI", 13, "bold"), fg_color="#2563eb", hover_color="#1d4ed8",
            command=self.scan_folder
        ).pack(side="left", padx=6, pady=12)

        prog_row = ctk.CTkFrame(page, fg_color="transparent")
        prog_row.pack(fill="x", pady=(0, 10))
        self.progress = ctk.CTkProgressBar(
            prog_row, height=14, corner_radius=8, progress_color="#38bdf8", fg_color="#1e2536"
        )
        self.progress.pack(side="left", fill="x", expand=True)
        self.progress.set(0)
        self.prog_label = ctk.CTkLabel(
            prog_row, text="0 / 0", width=120, font=("Consolas", 12), text_color="#94a3b8"
        )
        self.prog_label.pack(side="left", padx=(12, 0))

        body = ctk.CTkFrame(page, fg_color="transparent")
        body.pack(fill="both", expand=True, pady=(0, 10))

        left = ctk.CTkFrame(
            body, corner_radius=22, fg_color="#11151f", border_width=1, border_color="#1e2536"
        )
        left.pack(side="left", fill="both", expand=True)

        top_f = ctk.CTkFrame(left, fg_color="transparent")
        top_f.pack(fill="x", padx=18, pady=(14, 6))
        ctk.CTkLabel(top_f, text=t("findings_title"), font=("Segoe UI", 15, "bold"), text_color="#f87171").pack(side="left")

        # (iç değer, görünen metin) — iç değerler dilden bağımsız kalır
        self._filter_items = [
            ("all", t("filter_all")),
            ("Yüksek", f"⛔ {sev_label('Yüksek')}"),
            ("Orta", f"⚠️ {sev_label('Orta')}"),
            ("Düşük", f"ℹ️ {sev_label('Düşük')}"),
        ]
        self.filter_var = ctk.StringVar(value=self._filter_label("all"))
        ctk.CTkSegmentedButton(
            top_f, values=[lbl for _, lbl in self._filter_items],
            variable=self.filter_var, command=self._apply_filter,
            font=("Segoe UI", 12, "bold"), corner_radius=12
        ).pack(side="right")

        page_bar = ctk.CTkFrame(left, fg_color="transparent")
        page_bar.pack(fill="x", padx=16, pady=(0, 4))

        self.prev_btn = ctk.CTkButton(
            page_bar, text=t("btn_prev"), width=90, height=26, corner_radius=10,
            fg_color="#1e293b", hover_color="#334155", state="disabled",
            font=("Segoe UI", 11, "bold"), command=self.prev_page
        )
        self.prev_btn.pack(side="left")

        self.page_lbl = ctk.CTkLabel(
            page_bar, text=t("page_fmt", a=1, b=1), font=("Consolas", 12, "bold"), text_color="#94a3b8"
        )
        self.page_lbl.pack(side="left", expand=True)

        self.next_btn = ctk.CTkButton(
            page_bar, text=t("btn_next"), width=90, height=26, corner_radius=10,
            fg_color="#1e293b", hover_color="#334155", state="disabled",
            font=("Segoe UI", 11, "bold"), command=self.next_page
        )
        self.next_btn.pack(side="right")

        self.results_scroll = ctk.CTkScrollableFrame(left, corner_radius=16, fg_color="#0b0e16")
        self.results_scroll.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        self.empty_label = ctk.CTkLabel(
            self.results_scroll, text=t("no_findings_yet"),
            font=("Segoe UI", 14), text_color="#64748b"
        )
        self.empty_label.pack(pady=60)

        right = ctk.CTkFrame(
            body, width=350, corner_radius=22, fg_color="#11151f", border_width=1, border_color="#1e2536"
        )
        right.pack(side="right", fill="y", padx=(12, 0))
        right.pack_propagate(False)

        ctk.CTkLabel(right, text=t("detail_title"), font=("Segoe UI", 15, "bold"), text_color="#38bdf8").pack(
            anchor="w", padx=18, pady=(14, 6)
        )
        self.detail_text = ctk.CTkTextbox(
            right, font=("Consolas", 12), wrap="word", corner_radius=16,
            fg_color="#0b0e16", text_color="#e2e8f0"
        )
        self.detail_text.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self._set_detail_empty()

        bottom = ctk.CTkFrame(
            page, height=56, corner_radius=20, fg_color="#11151f", border_width=1, border_color="#1e2536"
        )
        bottom.pack(fill="x")
        bottom.pack_propagate(False)

        ctk.CTkLabel(bottom, text=t("lbl_selected"), font=("Segoe UI", 13), text_color="#94a3b8").pack(side="left", padx=(18, 6))
        self.sel_label = ctk.CTkLabel(bottom, text="—", font=("Segoe UI", 13, "bold"), text_color="#cbd5e1")
        self.sel_label.pack(side="left")

        self.delete_btn = ctk.CTkButton(
            bottom, text=t("btn_delete"), width=115, height=34, corner_radius=12,
            fg_color="#ef4444", hover_color="#dc2626", state="disabled",
            font=("Segoe UI", 12, "bold"), command=self.delete_selected
        )
        self.delete_btn.pack(side="right", padx=(6, 14))

        self.quarantine_btn = ctk.CTkButton(
            bottom, text=t("btn_quarantine"), width=150, height=34, corner_radius=12,
            fg_color="#f59e0b", hover_color="#d97706", state="disabled",
            font=("Segoe UI", 12, "bold"), command=self.quarantine_selected
        )
        self.quarantine_btn.pack(side="right", padx=6)

    # ---------------- FIRMWARE & SİSTEM SAYFASI ----------------
    def _build_firmware_page(self):
        page = ctk.CTkFrame(self.content_holder, fg_color="transparent")
        self.pages["firmware"] = page

        top_card = ctk.CTkFrame(
            page, corner_radius=22, fg_color="#11151f", border_width=1, border_color="#1e2536"
        )
        top_card.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            top_card, text=t("fw_title"),
            font=("Segoe UI", 17, "bold"), text_color="#f8fafc"
        ).pack(side="left", padx=22, pady=18)

        ctk.CTkButton(
            top_card, text=t("btn_check_now"), height=38, width=150, corner_radius=12,
            font=("Segoe UI", 13, "bold"), fg_color="#0f766e", hover_color="#115e59",
            command=self._refresh_firmware_view
        ).pack(side="right", padx=22, pady=14)

        self.fw_box = ctk.CTkTextbox(
            page, corner_radius=22, font=("Consolas", 13),
            fg_color="#11151f", border_width=1, border_color="#1e2536", text_color="#e2e8f0"
        )
        self.fw_box.pack(fill="both", expand=True)
        self._refresh_firmware_view()

    def _refresh_firmware_view(self):
        """Denetimi arka planda çalıştırır (powershell/driverquery birkaç sn sürebilir), arayüz donmaz."""
        self._set_fw_text(f"{t('fw_report_header')}\n\n{t('fw_checking')}\n")
        threading.Thread(
            target=lambda: self.result_queue.put(("fw", collect_firmware_and_system_checks())),
            daemon=True,
        ).start()

    def _set_fw_text(self, text):
        self.fw_box.configure(state="normal")
        self.fw_box.delete("1.0", "end")
        self.fw_box.insert("end", text)
        self.fw_box.configure(state="disabled")

    def _show_firmware_items(self, items):
        text = f"{t('fw_report_header')}\n\n"
        if not items:
            text += f"{t('fw_none')}\n"
        else:
            for tip, detay, sev in items:
                text += f"[{sev_label(sev).upper()}] {tip}\n  -> {detay}\n\n"
        self._set_fw_text(text)

    # ---------------- KARANTİNA SAYFASI ----------------
    def _build_quarantine_page(self):
        page = ctk.CTkFrame(self.content_holder, fg_color="transparent")
        self.pages["quarantine"] = page

        head = ctk.CTkFrame(
            page, corner_radius=22, fg_color="#11151f", border_width=1, border_color="#1e2536"
        )
        head.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            head, text=t("q_page_title"),
            font=("Segoe UI", 17, "bold"), text_color="#fbbf24"
        ).pack(side="left", padx=22, pady=18)

        ctk.CTkButton(
            head, text=t("btn_refresh"), height=36, width=110, corner_radius=12,
            fg_color="#1e293b", hover_color="#334155", command=self._refresh_quarantine_list
        ).pack(side="right", padx=22)

        self.q_scroll = ctk.CTkScrollableFrame(
            page, corner_radius=22, fg_color="#11151f", border_width=1, border_color="#1e2536"
        )
        self.q_scroll.pack(fill="both", expand=True)
        self._refresh_quarantine_list()

    def _load_q_index(self):
        if self.meta_file.exists():
            try:
                return json.loads(self.meta_file.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_q_index(self, data):
        self.meta_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def _refresh_quarantine_list(self):
        for w in self.q_scroll.winfo_children():
            w.destroy()
        idx = self._load_q_index()
        files = [f for f in self.quarantine_dir.glob("*.quarantine")]
        self.stat_quarantine.configure(text=str(len(files)))

        if not files:
            ctk.CTkLabel(
                self.q_scroll, text=t("q_empty"),
                font=("Segoe UI", 14), text_color="#64748b"
            ).pack(pady=60)
            return

        for f in files:
            orig = idx.get(f.name)   # kayıt yoksa None
            row = ctk.CTkFrame(self.q_scroll, corner_radius=16, fg_color="#161c2a")
            row.pack(fill="x", padx=12, pady=6)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", fill="both", expand=True, padx=16, pady=10)
            ctk.CTkLabel(info, text=f.name, font=("Segoe UI", 13, "bold"), text_color="#f8fafc").pack(anchor="w")
            ctk.CTkLabel(
                info, text=t("q_original", path=orig or t("q_unknown")),
                font=("Consolas", 11), text_color="#94a3b8"
            ).pack(anchor="w")

            ctk.CTkButton(
                row, text=t("btn_del_small"), width=90, height=32, corner_radius=10,
                fg_color="#ef4444", hover_color="#dc2626",
                command=lambda p=f: self._delete_quarantine_item(p)
            ).pack(side="right", padx=(6, 14))

            ctk.CTkButton(
                row, text=t("btn_restore"), width=110, height=32, corner_radius=10,
                fg_color="#2563eb", hover_color="#1d4ed8",
                command=lambda p=f, o=orig: self._restore_quarantine_item(p, o)
            ).pack(side="right", padx=6)

    def _restore_quarantine_item(self, q_path: Path, orig_path):
        if not orig_path:
            messagebox.showerror(t("err_title"), t("q_no_record"))
            return
        try:
            os.makedirs(os.path.dirname(orig_path), exist_ok=True)
            shutil.move(str(q_path), orig_path)
            idx = self._load_q_index()
            idx.pop(q_path.name, None)
            self._save_q_index(idx)
            self._refresh_quarantine_list()
            messagebox.showinfo(t("q_restored_title"), t("q_restored", path=orig_path))
        except Exception as e:
            messagebox.showerror(t("err_title"), t("q_restore_fail", err=e))

    def _delete_quarantine_item(self, q_path: Path):
        try:
            q_path.unlink(missing_ok=True)
            idx = self._load_q_index()
            idx.pop(q_path.name, None)
            self._save_q_index(idx)
            self._refresh_quarantine_list()
        except Exception as e:
            messagebox.showerror(t("err_title"), t("delete_fail", err=e))

    # ---------------- NAVİGASYON & SÜRÜKLEME ----------------
    def show_page(self, key: str):
        titles = {
            "home": t("nav_home"),
            "scan": t("nav_scan"),
            "firmware": t("nav_firmware"),
            "quarantine": t("nav_quarantine"),
        }
        self.current_page_key = key
        self.page_title_lbl.configure(text=titles.get(key, "root"))
        for k, frame in self.pages.items():
            if k == key:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()
        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.configure(fg_color="#1e293b", text_color="#38bdf8")
            else:
                btn.configure(fg_color="transparent", text_color="#94a3b8")

        if key == "quarantine":
            self._refresh_quarantine_list()

    def _start_move(self, event):
        self.x = event.x
        self.y = event.y

    def _do_move(self, event):
        x = self.winfo_x() + (event.x - self.x)
        y = self.winfo_y() + (event.y - self.y)
        self.geometry(f"+{x}+{y}")

    # ---------------- LOGO / ROOT ALANI (GÖRÜNMEZ BUTON) ----------------
    def _make_brand_clickable(self, widget):
        """Widget'a ve içindeki tüm alt widget'lara tıklama + sürükleme bağlar."""
        widget.bind("<Button-1>", self._brand_press, add="+")
        widget.bind("<B1-Motion>", self._brand_motion, add="+")
        widget.bind("<ButtonRelease-1>", self._brand_release, add="+")
        for target in (widget, getattr(widget, "_canvas", None), getattr(widget, "_label", None)):
            if target is not None:
                try:
                    target.configure(cursor="hand2")
                except Exception:
                    pass
        for child in widget.winfo_children():
            self._make_brand_clickable(child)

    def _brand_press(self, event):
        self._brand_moved = False
        self._start_move(event)

    def _brand_motion(self, event):
        # Küçük titremeler sürükleme sayılmasın, tık olarak algılansın
        if not self._brand_moved and abs(event.x - self.x) < 4 and abs(event.y - self.y) < 4:
            return
        self._brand_moved = True
        self._do_move(event)

    def _brand_release(self, event):
        # Sürüklenmediyse = tık -> Ana Menü
        if not self._brand_moved:
            self.show_page("home")

    # ---------------- TARAMA MANTIĞI ----------------
    def _launch_from_home(self, mode):
        self.mode_var.set(mode)
        self.show_page("scan")
        self.start_scan()

    def _scan_folder_from_home(self):
        self.show_page("scan")
        self.scan_folder()

    def _set_detail_empty(self):
        self.detail_text.configure(state="normal")
        self.detail_text.delete("1.0", "end")
        self.detail_text.insert("1.0", t("detail_empty"))
        self.detail_text.configure(state="disabled")

    def _fmt_size(self, n):
        for unit in ["B", "KB", "MB", "GB"]:
            if n < 1024:
                return f"{n:.1f} {unit}"
            n /= 1024
        return f"{n:.1f} TB"

    def _filter_label(self, key):
        for k, lbl in self._filter_items:
            if k == key:
                return lbl
        return self._filter_items[0][1]

    def _apply_filter(self, choice):
        key = next((k for k, lbl in self._filter_items if lbl == choice), "all")
        self.current_filter = key
        self.current_page = 0
        if key == "all":
            self.filtered_hits = list(self.all_hits)
        else:
            self.filtered_hits = [h for h in self.all_hits if h["seviye"] == key]
        self._render_hits()

    def _update_page_controls(self):
        total_pages = max(1, (len(self.filtered_hits) + self.items_per_page - 1) // self.items_per_page)
        self.current_page = min(self.current_page, total_pages - 1)
        self.page_lbl.configure(text=t("page_fmt", a=self.current_page + 1, b=total_pages))
        self.prev_btn.configure(state="normal" if self.current_page > 0 else "disabled")
        self.next_btn.configure(state="normal" if self.current_page < total_pages - 1 else "disabled")

    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self._render_hits()

    def next_page(self):
        if (self.current_page + 1) * self.items_per_page < len(self.filtered_hits):
            self.current_page += 1
            self._render_hits()

    def _render_hits(self):
        for w in self.results_scroll.winfo_children():
            w.destroy()

        self._update_page_controls()

        if not self.filtered_hits:
            msg = t("no_threats") if not self.all_hits else t("no_in_filter")
            self.empty_label = ctk.CTkLabel(
                self.results_scroll, text=msg, font=("Segoe UI", 14), text_color="#22c55e"
            )
            self.empty_label.pack(pady=60)
            return

        start = self.current_page * self.items_per_page
        end = start + self.items_per_page
        for h in self.filtered_hits[start:end]:
            self._add_hit_widget(h)

    def start_scan(self):
        if self.scan_running:
            return
        mode = self.mode_var.get()
        paths = (
            get_quick_scan_paths() if mode == "quick"
            else get_normal_scan_paths() if mode == "normal"
            else get_deep_scan_paths()
        )
        if not paths:
            messagebox.showwarning(t("warn_title"), t("no_paths"))
            return
        self._begin_worker(paths, mode)

    def scan_folder(self):
        if self.scan_running:
            return
        folder = filedialog.askdirectory(title=t("pick_folder_title"))
        if folder:
            self._begin_worker([folder], "deep")

    def _begin_worker(self, paths, mode):
        self.all_hits = []
        self.filtered_hits = []
        self.selected_hit = None
        self.current_page = 0
        self.current_filter = "all"
        self.filter_var.set(self._filter_label("all"))
        self.sel_label.configure(text="—")
        self.quarantine_btn.configure(state="disabled")
        self.delete_btn.configure(state="disabled")
        self._set_detail_empty()

        for w in self.results_scroll.winfo_children():
            w.destroy()
        self.empty_label = ctk.CTkLabel(
            self.results_scroll, text=t("scanning_wait"), font=("Segoe UI", 14), text_color="#94a3b8"
        )
        self.empty_label.pack(pady=60)

        self.progress.set(0)
        self.prog_label.configure(text="0 / 0")
        self.page_lbl.configure(text=t("page_fmt", a=1, b=1))
        self.prev_btn.configure(state="disabled")
        self.next_btn.configure(state="disabled")
        self.scan_running = True
        self.scan_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.global_status.configure(
            text=t("scanning_mode", mode=t(f"mode_name_{mode}")), text_color="#fbbf24"
        )

        self.stop_flag.clear()
        threading.Thread(
            target=scan_worker, args=(paths, mode, self.result_queue, self.stop_flag), daemon=True
        ).start()

    def stop_scan(self):
        self.stop_flag.set()
        self.global_status.configure(text=t("stopping"), text_color="#f87171")

    def _poll_queue(self):
        try:
            while True:
                kind, payload = self.result_queue.get_nowait()
                if kind == "status":
                    self.global_status.configure(text=payload)
                elif kind == "total":
                    self.prog_label.configure(text=f"0 / {payload}")
                elif kind == "progress":
                    done, total = payload
                    self.progress.set(done / total if total else 0)
                    self.prog_label.configure(text=f"{done} / {total}")
                elif kind == "hit":
                    self.all_hits.append(payload)
                    self.stat_threats.configure(text=str(len(self.all_hits)))
                    if self.current_filter == "all" or payload["seviye"] == self.current_filter:
                        self.filtered_hits.append(payload)
                        if self.current_page == 0 and len(self.filtered_hits) <= self.items_per_page:
                            if self.empty_label.winfo_exists():
                                self.empty_label.destroy()
                            self._add_hit_widget(payload)
                        self._update_page_controls()
                elif kind == "done":
                    self._on_done(payload)
                elif kind == "fw":
                    try:
                        self._show_firmware_items(payload)
                    except Exception:
                        pass
        except queue.Empty:
            pass
        self.after(100, self._poll_queue)

    def _on_done(self, data):
        self.scan_running = False
        self.last_scan = data
        self.scan_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.progress.set(1)
        self._apply_filter(self.filter_var.get())
        self.stat_threats.configure(text=str(len(data["hits"])))
        self._show_scan_summary(data)

    def _show_scan_summary(self, data):
        """Tarama bittikten sonra durum çubuğunu ve Ana Menü özetini günceller."""
        hit_count = len(data["hits"])

        if hit_count:
            self.global_status.configure(
                text=t("done_found", hits=hit_count, scanned=data["scanned"]), text_color="#fbbf24"
            )
            self.hero_badge.configure(text=t("home_badge_warn"), text_color="#fbbf24")
            self.hero_heading.configure(text=t("home_heading_found", n=hit_count))
        else:
            self.global_status.configure(
                text=t("done_clean", scanned=data["scanned"]), text_color="#22c55e"
            )
            self.hero_badge.configure(text=t("home_badge_safe"), text_color="#22c55e")
            self.hero_heading.configure(text=t("home_heading_clean"))

        self.home_summary_lbl.configure(
            text=t(
                "summary_result",
                mode=t(f"mode_name_{data['mode']}"),
                scanned=data["scanned"],
                elapsed=f"{data['elapsed']:.1f}",
                hits=hit_count,
                q=len(list(self.quarantine_dir.glob("*.quarantine"))),
            )
        )

    def _add_hit_widget(self, hit):
        color_map = {"Yüksek": "#ef4444", "Orta": "#f59e0b", "Düşük": "#38bdf8"}
        color = color_map.get(hit["seviye"], "#94a3b8")

        row = ctk.CTkFrame(
            self.results_scroll, height=54, corner_radius=12,
            fg_color="#161c2a", border_width=1, border_color=color
        )
        row.pack(fill="x", pady=3, padx=4)
        row.pack_propagate(False)

        ozet = ", ".join(sorted({b["tip"] for b in hit["bulgular"]}))
        short_path = hit["yol"] if len(hit["yol"]) <= 68 else "..." + hit["yol"][-65:]

        ctk.CTkLabel(
            row,
            text=f"● {sev_label(hit['seviye'])}  |  {hit['ad']}  [{ozet}]",
            font=("Segoe UI", 12, "bold"),
            text_color=color,
            anchor="w"
        ).pack(side="top", anchor="w", padx=12, pady=(5, 0))

        ctk.CTkLabel(
            row,
            text=short_path,
            font=("Consolas", 10),
            text_color="#94a3b8",
            anchor="w"
        ).pack(side="top", anchor="w", padx=12)

        ctk.CTkButton(
            row, text=t("btn_inspect"), width=70, height=28, corner_radius=8,
            fg_color="#1e293b", hover_color="#334155",
            font=("Segoe UI", 11, "bold"),
            command=lambda h=hit: self._show_hit(h)
        ).place(relx=1.0, rely=0.5, x=-10, anchor="e")

    def _show_hit(self, hit):
        self.selected_hit = hit
        self.sel_label.configure(text=hit["ad"])
        can_act = os.path.exists(hit["yol"])
        self.quarantine_btn.configure(state="normal" if can_act else "disabled")
        self.delete_btn.configure(state="normal" if can_act else "disabled")

        self.detail_text.configure(state="normal")
        self.detail_text.delete("1.0", "end")
        lines = [
            f"{t('d_file')}{hit['ad']}",
            f"{t('d_path')}{hit['yol']}",
            f"{t('d_size')}{self._fmt_size(hit['boyut'])}",
            f"{t('d_level')}{sev_label(hit['seviye'])}",
            f"SHA256: {hit['hash'] or t('d_none')}",
            "",
            t("d_findings"),
        ]
        for i, b in enumerate(hit["bulgular"], 1):
            lines.append(f"{i}. [{sev_label(b['seviye'])}] {b['tip']}: {b['detay']}")
        self.detail_text.insert("1.0", "\n".join(lines))
        self.detail_text.configure(state="disabled")

    def quarantine_selected(self):
        if not self.selected_hit:
            return
        src = self.selected_hit["yol"]
        if not os.path.exists(src):
            messagebox.showerror(t("err_title"), t("q_not_found"))
            return
        q_name = f"{int(time.time())}_{os.path.basename(src)}.quarantine"
        dst = self.quarantine_dir / q_name
        try:
            shutil.move(src, str(dst))
            idx = self._load_q_index()
            idx[q_name] = src
            self._save_q_index(idx)
            self.stat_quarantine.configure(text=str(len(idx)))
            self.quarantine_btn.configure(state="disabled")
            self.delete_btn.configure(state="disabled")
            messagebox.showinfo(t("q_title"), t("q_done", name=q_name))
        except Exception as e:
            messagebox.showerror(t("err_title"), t("q_fail", err=e))

    def delete_selected(self):
        if not self.selected_hit:
            return
        src = self.selected_hit["yol"]
        if not messagebox.askyesno(t("confirm_title"), t("confirm_delete", path=src)):
            return
        try:
            os.remove(src)
            self.quarantine_btn.configure(state="disabled")
            self.delete_btn.configure(state="disabled")
            messagebox.showinfo(t("deleted_title"), t("deleted_msg"))
        except Exception as e:
            messagebox.showerror(t("err_title"), t("delete_fail", err=e))


if __name__ == "__main__":
    app = AVApp()
    app.mainloop()
