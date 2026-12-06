"""Discord Rich Presence (isteğe bağlı).

root açıkken Discord profilinde "root antivirus" kartı + root_logo görünür.

  1) https://discord.com/developers/applications -> New Application -> adı: root antivirus
  2) Rich Presence -> Art Assets -> assets\\root_logo_discord.png dosyasını "root_logo" anahtarıyla yükle
  3) General Information'daki APPLICATION ID'yi şuralardan birine yaz:
       - aşağıdaki DISCORD_CLIENT_ID (değiştirirsen setup.pyw'yi tekrar çalıştır), YA DA
       - %APPDATA%\\root\\settings.json içine  "discord_client_id": "123456789012345678"  (derleme gerekmez)

Bağlanamazsa nedeni %APPDATA%\\root\\rpc.log dosyasına yazılır.
"""
import threading
import time

from lang import t, get_setting, SETTINGS_DIR

DISCORD_CLIENT_ID = ""          # <- Application ID (örn. "123456789012345678")
LARGE_IMAGE = "root_logo"       # Art Assets'e yüklediğin görselin anahtarı
TITLE = "root antivirus"

_log_started = False


def _client_id():
    return (DISCORD_CLIENT_ID or str(get_setting("discord_client_id", "") or "")).strip()


def _log(msg):
    global _log_started
    try:
        SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
        with open(SETTINGS_DIR / "rpc.log", "a" if _log_started else "w", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S  ") + msg + "\n")
        _log_started = True
    except Exception:
        pass


def start_presence():
    if not _client_id():
        return
    threading.Thread(target=_run, daemon=True).start()


def _run():
    try:
        from pypresence import Presence
    except Exception as e:
        _log(f"pypresence yuklenemedi: {e!r}")
        return

    client_id = _client_id()
    started = int(time.time())
    last_err = None
    while True:
        rpc = None
        try:
            rpc = Presence(client_id)
            rpc.connect()
            _log("Discord'a baglandi")
            last_err = None
            while True:
                rpc.update(
                    details=TITLE,
                    state=t("rpc_state"),        # dil değişince bir sonraki turda güncellenir
                    large_image=LARGE_IMAGE,
                    large_text=TITLE,
                    start=started,
                )
                time.sleep(15)                   # Discord sınırı: en fazla 15 sn'de bir güncelleme
        except Exception as e:
            msg = f"{type(e).__name__}: {e}"
            if msg != last_err:                  # aynı hatayı tekrar tekrar yazma
                _log(msg)
                last_err = msg
            try:
                if rpc:
                    rpc.close()
            except Exception:
                pass
            time.sleep(30)                       # Discord kapalı / bağlantı koptu -> tekrar dene
