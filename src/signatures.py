import os
import re
import platform
import subprocess

from lang import t

# Konsol penceresi (powershell/driverquery) .exe içinde yanıp sönmesin
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

KNOWN_BAD_HASHES = {
    "275a021bbfb6489e54d471899f7db9d1663fc695ec2fe2a2c4538aabf651fd0f":
        ("EICAR-Test-File", "cat_test", "Düşük"),
    "44d88612fea8a8f36de82e1278abb02f":
        ("Worm.Generic", "cat_worm", "Yüksek"),
}

SUSPICIOUS_EXT = {
    ".exe": ("ext_executable", "Orta"),
    ".scr": ("ext_screensaver", "Orta"),
    ".bat": ("ext_batch", "Düşük"),
    ".cmd": ("ext_command", "Düşük"),
    ".vbs": ("ext_vbscript", "Orta"),
    ".ps1": ("ext_powershell", "Orta"),
    ".hta": ("ext_hta", "Yüksek"),
    ".pif": ("ext_pif", "Yüksek"),
}

RISKY_PATHS = [
    os.environ.get("TEMP", ""),
    os.environ.get("TMP", ""),
    os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", "Startup"),
]

BAD_NAME_PATTERNS = [
    (re.compile(r"^(autorun|svch0st|scvhost)\.(inf|exe|bat)$", re.I), "pat_autorun", "Yüksek"),
    (re.compile(r".*(keylog|crypt|miner|ransom|stealer).*", re.I), "pat_susp_name", "Orta"),
    (re.compile(r".*\.(exe|scr|bat)\.(jpg|png|pdf|txt|docx?|zip|rar)$", re.I), "pat_double_ext", "Yüksek"),
]

SUSPICIOUS_SCORE_THRESHOLD = 35


def get_quick_scan_paths():
    paths = [
        os.path.expanduser("~/Desktop"),
        os.path.expanduser("~/Downloads"),
        os.path.expanduser("~/Documents"),
        os.environ.get("TEMP", ""),
        os.environ.get("TMP", ""),
        os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", "Startup"),
    ]
    return [p for p in paths if p and os.path.exists(p)]


def get_normal_scan_paths():
    home = os.path.expanduser("~")
    paths = [home]
    for p in ["C:\\"] if os.name == "nt" else ["/tmp", "/etc"]:
        if os.path.exists(p):
            paths.append(p)
    return paths


def get_deep_scan_paths():
    if os.name == "nt":
        drives = []
        for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
            p = f"{letter}:\\"
            if os.path.exists(p):
                drives.append(p)
        return drives or ["C:\\"]
    return ["/"]


def collect_firmware_and_system_checks():
    """BIOS/UEFI, sürücü ve firmware düzeyinde erişilebilen kontrolleri toplar."""
    checks = []
    if platform.system() != "Windows":
        checks.append((t("fw_sysinfo"), f"{platform.system()} {platform.release()}", "Düşük"))
        return checks

    uefi_paths = [
        r"C:\Windows\Panther",
        r"C:\Windows\System32\drivers",
    ]
    for up in uefi_paths:
        if os.path.exists(up):
            checks.append((t("fw_path"), up, "Düşük"))

    try:
        cmd = [
            "powershell", "-NoProfile", "-Command",
            "Get-CimInstance Win32_BIOS | Select-Object Manufacturer,SMBIOSBIOSVersion,ReleaseDate | ConvertTo-Csv -NoTypeInformation"
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=6, creationflags=_NO_WINDOW)
        out = (res.stdout or "").strip()
        if out:
            lines = out.splitlines()
            summary = lines[-1] if len(lines) > 1 else out
            checks.append((t("fw_bios"), summary, "Düşük"))
    except Exception:
        pass

    try:
        res = subprocess.run(["driverquery", "/v", "/fo", "csv"], capture_output=True, text=True, timeout=8, creationflags=_NO_WINDOW)
        if res.returncode == 0 and res.stdout:
            for line in res.stdout.splitlines()[1:]:
                low = line.lower()
                if any(k in low for k in ["unsigned", "imzasız", "unknown", "vulnerable"]):
                    checks.append((t("fw_driver"), line[:200], "Orta"))
    except Exception:
        pass

    return checks