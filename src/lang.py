"""root - basit TR / EN dil desteği.

Seçilen dil %APPDATA%\\root\\settings.json içinde saklanır.
Kurulum sihirbazı (setup.exe) bu dosyaya yazar, uygulama başlarken okur.
"""
import json
import os
from pathlib import Path

SUPPORTED = ("en", "tr")
SETTINGS_DIR = Path(os.environ.get("APPDATA") or Path.home()) / "root"
SETTINGS_FILE = SETTINGS_DIR / "settings.json"

_current = "en"

STRINGS = {
    # ------------------------------------------------------------------ ENGLISH
    "en": {
        # navigation / general
        "nav_home": "Home",
        "nav_scan": "Scan Center",
        "nav_firmware": "Firmware & System",
        "nav_quarantine": "Quarantine",
        "protection_active": "● PROTECTION ACTIVE",
        "engine_line": "Heuristic + PE Engine",
        "system_ready": "System Ready",
        "rpc_state": "Protection active",
        "warn_title": "Warning",
        "err_title": "Error",
        "lang_busy": "Stop the running scan before changing the language.",
        # severity
        "sev_high": "High",
        "sev_medium": "Medium",
        "sev_low": "Low",
        # home
        "home_badge_safe": "🛡️  SYSTEM SAFE",
        "home_badge_warn": "⚠️  ATTENTION REQUIRED",
        "home_heading_default": "Welcome, your system is protected",
        "home_heading_found": "{n} Suspicious Item(s) Detected",
        "home_heading_clean": "Last Scan Came Back Clean",
        "hero_sub": "Static/heuristic EXE analysis, entropy checks and UEFI/driver inspection are ready.",
        "btn_quick_scan": "⚡ Start Quick Scan",
        "btn_deep_fw": "🔬 Deep + Firmware Scan",
        "btn_inspect_folder": "📁 Scan File / Folder",
        "stat_last_finding": "🚨 Last Findings",
        "stat_quarantine": "🔒 Quarantine",
        "stat_engine": "⚙️ Scan Engine",
        "engine_value": "PE + Heuristic",
        "summary_title": "📊 Last Scan Summary & Capabilities",
        "summary_default": (
            "• Smart EXE filter: scores suspicious files by PE header, entropy and API calls without running them.\n"
            "• Quietly skips low-risk files and only reports the ones that are really suspicious.\n"
            "• Firmware & driver inspection: checks BIOS/UEFI info and unsigned kernel drivers."
        ),
        "summary_result": (
            "• Last scan mode: {mode}  |  Files scanned: {scanned}  |  Time: {elapsed} s\n"
            "• Findings: {hits}  |  Quarantined items: {q}\n"
            "• Tip: click a finding's Inspect button to see the PE/API analysis report in the right panel."
        ),
        # scan page
        "lbl_mode": "Mode:",
        "mode_quick": "⚡ Quick",
        "mode_normal": "🔍 Normal",
        "mode_deep": "🔬 Deep",
        "mode_name_quick": "QUICK",
        "mode_name_normal": "NORMAL",
        "mode_name_deep": "DEEP",
        "mode_name_firmware": "FIRMWARE",
        "btn_scan": "▶ Scan",
        "btn_stop": "⏹ Stop",
        "btn_pick_folder": "📁 Choose Folder",
        "findings_title": "🚨 Findings",
        "filter_all": "All",
        "btn_prev": "◀ Previous",
        "btn_next": "Next ▶",
        "page_fmt": "Page {a} / {b}",
        "no_findings_yet": "No findings yet.\nStart a scan to check your system.",
        "detail_title": "📋 Analysis Details",
        "detail_empty": "Select a finding on the left to inspect it.",
        "lbl_selected": "Selected:",
        "btn_delete": "🗑 Delete",
        "btn_quarantine": "🔒 Quarantine",
        "btn_inspect": "Inspect",
        "scanning_wait": "Scanning...",
        "scanning_mode": "Scanning ({mode})...",
        "stopping": "Stopping...",
        "done_found": "⚠ {hits} finding(s) • {scanned} files",
        "done_clean": "✔ Clean • {scanned} files",
        "no_threats": "No threats found.",
        "no_in_filter": "No findings in this filter.",
        "no_paths": "No paths to scan.",
        "pick_folder_title": "Choose folder to scan",
        "d_file": "FILE:   ",
        "d_path": "PATH:   ",
        "d_size": "SIZE:   ",
        "d_level": "LEVEL:  ",
        "d_none": "None",
        "d_findings": "── ANALYSIS FINDINGS ──",
        # quarantine / delete actions
        "q_not_found": "File not found.",
        "q_title": "Quarantine",
        "q_done": "File moved to quarantine:\n{name}",
        "q_fail": "Could not quarantine:\n{err}",
        "confirm_title": "Confirm",
        "confirm_delete": "Permanently delete this file?\n\n{path}",
        "deleted_title": "Deleted",
        "deleted_msg": "File permanently deleted.",
        "delete_fail": "Could not delete:\n{err}",
        # firmware page
        "fw_title": "🧬 UEFI / BIOS & Kernel Driver Inspection",
        "btn_check_now": "🔄 Check Now",
        "fw_report_header": "=== FIRMWARE & DRIVER REPORT ===",
        "fw_none": "No records found or access is restricted.",
        "fw_checking": "Checking, this may take a few seconds...",
        # quarantine page
        "q_page_title": "🔒 Quarantined Files",
        "btn_refresh": "🔄 Refresh",
        "q_empty": "Quarantine is empty.",
        "q_unknown": "Unknown source path",
        "q_original": "Original: {path}",
        "btn_del_small": "🗑 Delete",
        "btn_restore": "↩ Restore",
        "q_no_record": "Original location record not found.",
        "q_restored_title": "Restored",
        "q_restored": "File restored:\n{path}",
        "q_restore_fail": "Could not restore:\n{err}",
        # scanner / signatures
        "sc_risky_dir": "In risky directory (Temp/Startup)",
        "sc_tiny_exe": "Very small EXE",
        "sc_bad_mz": "Invalid/missing MZ header",
        "sc_entropy": "High entropy ({ent})",
        "sc_upx": "UPX packer",
        "sc_api_remote_download": "Remote file download",
        "sc_suspicious_structure": "Suspicious structure",
        "sc_score": "Score {score}/100 — {notes}",
        "sc_remote_dl": "Remote Download",
        "tip_name": "Name",
        "tip_hash": "Hash",
        "tip_exe": "EXE Analysis",
        "tip_ext": "Extension",
        "tip_heuristic": "Heuristic",
        "pat_autorun": "Autorun/Fake System",
        "pat_susp_name": "Suspicious Name",
        "pat_double_ext": "Double Extension",
        "ext_executable": "Executable",
        "ext_screensaver": "Screensaver",
        "ext_batch": "Batch Job",
        "ext_command": "Command",
        "ext_vbscript": "VBScript",
        "ext_powershell": "PowerShell",
        "ext_hta": "HTML Application",
        "ext_pif": "Program Information File",
        "cat_test": "Test",
        "cat_worm": "Worm",
        "fw_sysinfo": "System Info",
        "fw_path": "Firmware/System Path",
        "fw_bios": "BIOS/UEFI Info",
        "fw_driver": "Suspicious Driver",
        "st_firmware": "Inspecting firmware and driver layer...",
        "st_fast": "High-speed scan running...",
        "st_speed": "Scanning ({speed} files/s)",
        # setup wizard
        "setup_title": "root Setup",
        "setup_welcome": "Welcome to root Security Suite",
        "setup_desc": "This wizard will install root on your computer.",
        "setup_path": "Install location",
        "setup_browse": "Browse",
        "setup_pick_dir": "Choose install folder",
        "setup_desktop": "Create a desktop shortcut",
        "setup_startmenu": "Create a Start Menu shortcut",
        "setup_launch": "Launch root when finished",
        "setup_install": "Install",
        "setup_installing": "Installing...",
        "setup_step_files": "Copying files...",
        "setup_step_shortcuts": "Creating shortcuts...",
        "setup_step_register": "Registering uninstaller...",
        "setup_done_title": "Installation complete",
        "setup_done_desc": "root has been installed successfully.",
        "setup_finish": "Finish",
        "setup_failed": "Installation failed. If root is currently running, close it and try again.\n\n{err}",
        "setup_step_build": "Building root (this can take a few minutes)...",
        "setup_uninstall_title": "Uninstall root",
        "setup_uninstall_confirm": "Remove root from this computer?",
        "setup_uninstall_done": "root has been removed.\nYour quarantine folder was left untouched.",
    },
    # ------------------------------------------------------------------ TÜRKÇE
    "tr": {
        "nav_home": "Ana Menü",
        "nav_scan": "Tarama Merkezi",
        "nav_firmware": "Firmware & Sistem",
        "nav_quarantine": "Karantina",
        "protection_active": "● KORUMA AKTİF",
        "engine_line": "Sezgisel + PE Motoru",
        "system_ready": "Sistem Hazır",
        "rpc_state": "Koruma aktif",
        "warn_title": "Uyarı",
        "err_title": "Hata",
        "lang_busy": "Dili değiştirmeden önce çalışan taramayı durdur.",
        "sev_high": "Yüksek",
        "sev_medium": "Orta",
        "sev_low": "Düşük",
        "home_badge_safe": "🛡️  SİSTEM GÜVENDE",
        "home_badge_warn": "⚠️  DİKKAT GEREKTİRİYOR",
        "home_heading_default": "Hoş geldin, Sistem Koruma Altında",
        "home_heading_found": "{n} Şüpheli Öğe Tespit Edildi",
        "home_heading_clean": "Son Tarama Temiz Çıktı",
        "hero_sub": "EXE statik/sezgisel analiz, entropi denetimi ve UEFI/sürücü kontrolü hazır.",
        "btn_quick_scan": "⚡ Hızlı Tarama Başlat",
        "btn_deep_fw": "🔬 Derin + Firmware Tara",
        "btn_inspect_folder": "📁 Dosya / Klasör İncele",
        "stat_last_finding": "🚨 Son Bulgu",
        "stat_quarantine": "🔒 Karantina",
        "stat_engine": "⚙️ Tarama Motoru",
        "engine_value": "PE + Sezgisel",
        "summary_title": "📊 Son Tarama Özeti & Yetenekler",
        "summary_default": (
            "• Akıllı EXE Filtresi: Şüpheli dosyaları çalıştırmadan PE başlığı, entropi ve API çağrılarına göre puanlar.\n"
            "• Düşük riskli dosyaları sessizce geçer, yalnızca gerçekten şüpheli olanları raporlar.\n"
            "• Firmware & Sürücü Denetimi: BIOS/UEFI bilgilerini ve imzasız çekirdek sürücülerini kontrol eder."
        ),
        "summary_result": (
            "• Son Tarama Modu: {mode}  |  Taranan Dosya: {scanned}  |  Süre: {elapsed} sn\n"
            "• Tespit Edilen Bulgu: {hits}  |  Karantina Öğesi: {q}\n"
            "• İpucu: Şüpheli bulgulara tıklayarak PE/API analiz raporunu sağ panelden inceleyebilirsin."
        ),
        "lbl_mode": "Mod:",
        "mode_quick": "⚡ Hızlı",
        "mode_normal": "🔍 Normal",
        "mode_deep": "🔬 Derin",
        "mode_name_quick": "HIZLI",
        "mode_name_normal": "NORMAL",
        "mode_name_deep": "DERİN",
        "mode_name_firmware": "FIRMWARE",
        "btn_scan": "▶ Tara",
        "btn_stop": "⏹ Durdur",
        "btn_pick_folder": "📁 Klasör Seç",
        "findings_title": "🚨 Bulgular",
        "filter_all": "Tümü",
        "btn_prev": "◀ Önceki",
        "btn_next": "Sonraki ▶",
        "page_fmt": "Sayfa {a} / {b}",
        "no_findings_yet": "Henüz bulgu yok.\nTarama başlatarak sistemi kontrol et.",
        "detail_title": "📋 Analiz Detayı",
        "detail_empty": "İncelemek için soldan bir bulgu seç.",
        "lbl_selected": "Seçili:",
        "btn_delete": "🗑 Kalıcı Sil",
        "btn_quarantine": "🔒 Karantinaya Al",
        "btn_inspect": "İncele",
        "scanning_wait": "Taranıyor...",
        "scanning_mode": "Taranıyor ({mode})...",
        "stopping": "Durduruluyor...",
        "done_found": "⚠ {hits} bulgu • {scanned} dosya",
        "done_clean": "✔ Temiz • {scanned} dosya",
        "no_threats": "Tehdit bulunamadı.",
        "no_in_filter": "Bu filtrede bulgu yok.",
        "no_paths": "Taranacak yol bulunamadı.",
        "pick_folder_title": "Taranacak klasörü seç",
        "d_file": "DOSYA:  ",
        "d_path": "YOL:    ",
        "d_size": "BOYUT:  ",
        "d_level": "SEVİYE: ",
        "d_none": "Yok",
        "d_findings": "── ANALİZ BULGULARI ──",
        "q_not_found": "Dosya bulunamadı.",
        "q_title": "Karantina",
        "q_done": "Dosya karantinaya alındı:\n{name}",
        "q_fail": "Karantinaya alınamadı:\n{err}",
        "confirm_title": "Onay",
        "confirm_delete": "Dosya kalıcı olarak silinsin mi?\n\n{path}",
        "deleted_title": "Silindi",
        "deleted_msg": "Dosya kalıcı olarak silindi.",
        "delete_fail": "Silinemedi:\n{err}",
        "fw_title": "🧬 UEFI / BIOS & Çekirdek Sürücü Denetimi",
        "btn_check_now": "🔄 Şimdi Denetle",
        "fw_report_header": "=== FIRMWARE & SÜRÜCÜ RAPORU ===",
        "fw_none": "Kayıt bulunamadı veya erişim kısıtlı.",
        "fw_checking": "Denetleniyor, birkaç saniye sürebilir...",
        "q_page_title": "🔒 Karantinadaki Dosyalar",
        "btn_refresh": "🔄 Yenile",
        "q_empty": "Karantina kutusu boş.",
        "q_unknown": "Bilinmeyen kaynak yolu",
        "q_original": "Orijinal: {path}",
        "btn_del_small": "🗑 Sil",
        "btn_restore": "↩ Geri Yükle",
        "q_no_record": "Orijinal konum kaydı bulunamadı.",
        "q_restored_title": "Geri Yüklendi",
        "q_restored": "Dosya geri yüklendi:\n{path}",
        "q_restore_fail": "Geri yüklenemedi:\n{err}",
        "sc_risky_dir": "Riskli dizinde (Temp/Startup)",
        "sc_tiny_exe": "Çok küçük boyutlu EXE",
        "sc_bad_mz": "Geçersiz/eksik MZ başlığı",
        "sc_entropy": "Yüksek entropi ({ent})",
        "sc_upx": "UPX paketleyici",
        "sc_api_remote_download": "Uzak dosya indirme",
        "sc_suspicious_structure": "Şüpheli yapı",
        "sc_score": "Skor {score}/100 — {notes}",
        "sc_remote_dl": "Uzaktan İndirme",
        "tip_name": "İsim",
        "tip_hash": "Hash",
        "tip_exe": "EXE Analiz",
        "tip_ext": "Uzantı",
        "tip_heuristic": "Sezgisel",
        "pat_autorun": "Autorun/Sahte Sistem",
        "pat_susp_name": "Şüpheli İsim",
        "pat_double_ext": "Çift Uzantı",
        "ext_executable": "Çalıştırılabilir",
        "ext_screensaver": "Ekran Koruyucu",
        "ext_batch": "Toplu İş",
        "ext_command": "Komut",
        "ext_vbscript": "VBScript",
        "ext_powershell": "PowerShell",
        "ext_hta": "HTML Uygulaması",
        "ext_pif": "Program Bilgi Dosyası",
        "cat_test": "Test",
        "cat_worm": "Solucan",
        "fw_sysinfo": "Sistem Bilgisi",
        "fw_path": "Firmware/Sistem Yolu",
        "fw_bios": "BIOS/UEFI Bilgisi",
        "fw_driver": "Şüpheli Sürücü",
        "st_firmware": "Firmware ve sürücü katmanı denetleniyor...",
        "st_fast": "Yüksek hızlı tarama çalışıyor...",
        "st_speed": "Taranıyor ({speed} dosya/sn)",
        "setup_title": "root Kurulum",
        "setup_welcome": "root Security Suite'e hoş geldin",
        "setup_desc": "Bu sihirbaz root'u bilgisayarına kuracak.",
        "setup_path": "Kurulum konumu",
        "setup_browse": "Gözat",
        "setup_pick_dir": "Kurulum klasörünü seç",
        "setup_desktop": "Masaüstü kısayolu oluştur",
        "setup_startmenu": "Başlat Menüsü kısayolu oluştur",
        "setup_launch": "Bitince root'u başlat",
        "setup_install": "Kur",
        "setup_installing": "Kuruluyor...",
        "setup_step_files": "Dosyalar kopyalanıyor...",
        "setup_step_shortcuts": "Kısayollar oluşturuluyor...",
        "setup_step_register": "Kaldırıcı kaydediliyor...",
        "setup_done_title": "Kurulum tamamlandı",
        "setup_done_desc": "root başarıyla kuruldu.",
        "setup_finish": "Bitir",
        "setup_failed": "Kurulum başarısız. root şu an açıksa kapatıp tekrar dene.\n\n{err}",
        "setup_step_build": "root derleniyor (birkaç dakika sürebilir)...",
        "setup_uninstall_title": "root Kaldır",
        "setup_uninstall_confirm": "root bu bilgisayardan kaldırılsın mı?",
        "setup_uninstall_done": "root kaldırıldı.\nKarantina klasörün olduğu gibi bırakıldı.",
    },
}

_SEVERITY_KEYS = {"Yüksek": "sev_high", "Orta": "sev_medium", "Düşük": "sev_low"}


def _detect_system_language():
    try:
        import ctypes
        lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        return "tr" if (lang_id & 0xFF) == 0x1F else "en"
    except Exception:
        pass
    env = (os.environ.get("LC_ALL") or os.environ.get("LANG") or "").lower()
    return "tr" if env.startswith("tr") else "en"


def _read_settings():
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _write_settings(data):
    try:
        SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
        SETTINGS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception:
        pass


def get_setting(key, default=None):
    return _read_settings().get(key, default)


def load_language():
    """Kayıtlı dili yükler; yoksa sistem diline bakar."""
    global _current
    code = _read_settings().get("language")
    _current = code if code in SUPPORTED else _detect_system_language()
    return _current


def get_language():
    return _current


def set_language(code, persist=True):
    global _current
    if code not in SUPPORTED:
        return
    _current = code
    if persist:
        data = _read_settings()
        data["language"] = code
        _write_settings(data)


def t(key, **kw):
    """Anahtarı aktif dile çevirir. Eksikse İngilizceye, o da yoksa anahtarın kendisine düşer."""
    s = STRINGS.get(_current, {}).get(key) or STRINGS["en"].get(key, key)
    if kw:
        try:
            return s.format(**kw)
        except Exception:
            return s
    return s


def sev_label(sev):
    """İç seviye değerini (Yüksek/Orta/Düşük) aktif dilde gösterir."""
    key = _SEVERITY_KEYS.get(sev)
    return t(key) if key else sev


def fmt_int(n):
    s = f"{n:,}"
    return s.replace(",", ".") if _current == "tr" else s


load_language()
