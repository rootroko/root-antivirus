
***English***

root is a personal-project antivirus written in Python (CustomTkinter). It inspects files statically (it never executes them) and scores them with heuristics.

Features
Three scan modes – Quick (Desktop, Downloads, Documents, Temp, Startup), Normal (user profile + C:\), Deep (all drives).
Heuristic EXE analysis – PE header check, entropy, UPX packer detection and suspicious API strings (CreateRemoteThread, VirtualAllocEx, WriteProcessMemory, NtUnmapViewOfSection, URLDownloadToFile, WinExec), combined into a 0–100 score.
Name & script checks – fake system names (svch0st.exe, autorun.inf), double extensions, and suspicious script keywords (Invoke-Expression, DownloadString, FromBase64String).
Hash check – small built-in hash list (includes the EICAR test file).
Firmware & driver inspection – BIOS/UEFI info and unsigned kernel drivers.
Quarantine – move, restore or permanently delete findings.
English / Türkçe – chosen during setup, switchable any time from the top bar (TR | EN).
Optional Discord Rich Presence and a splash screen.
Install

Requires Windows 10/11 and Python 3.10+.

Download or clone this repository.
Double-click setup.pyw.
The setup first downloads the required packages, then asks for your language and install location. It builds the app locally (takes a few minutes) and creates the shortcuts.

No administrator rights needed. Default location: %LOCALAPPDATA%\Programs\root.

Uninstall: Windows Settings → Apps → root antivirus.

Run from source
bash
pip install -r src/requirements.txt
python src/main.pyw
Discord Rich Presence (optional)
Create an application named root antivirus at the Discord Developer Portal.
Upload assets/root_logo_discord.png under Rich Presence → Art Assets with the key root_logo.
Add your Application ID to %APPDATA%\root\settings.json:
json
{ "language": "en", "discord_client_id": "123456789012345678" }

If it cannot connect, the reason is written to %APPDATA%\root\rpc.log.

Project structure
setup.pyw     one-file setup: downloads requirements, builds, installs
src/          application code (UI, scanner, signatures, language, Discord RPC)
assets/       images
Limitations

root is a hobby project and not a replacement for a full antivirus such as Microsoft Defender. Its detection relies on heuristics and a very small hash list, so it can produce false positives and miss threats. Review findings before deleting anything. Use at your own risk.

***Türkçe***

root, Python (CustomTkinter) ile yazılmış kişisel bir antivirüs projesidir. Dosyaları statik olarak inceler (çalıştırmaz) ve sezgisel yöntemlerle puanlar.

Özellikler
Üç tarama modu – Hızlı (Masaüstü, İndirilenler, Belgeler, Temp, Başlangıç), Normal (kullanıcı klasörü + C:\), Derin (tüm sürücüler).
Sezgisel EXE analizi – PE başlığı kontrolü, entropi, UPX paketleyici tespiti ve şüpheli API metinleri (CreateRemoteThread, VirtualAllocEx, WriteProcessMemory, NtUnmapViewOfSection, URLDownloadToFile, WinExec). Hepsi 0–100 arası bir puana dönüşür.
İsim ve betik kontrolleri – sahte sistem adları (svch0st.exe, autorun.inf), çift uzantılar ve şüpheli betik anahtar kelimeleri (Invoke-Expression, DownloadString, FromBase64String).
Hash kontrolü – küçük, yerleşik hash listesi (EICAR test dosyası dahil).
Firmware ve sürücü denetimi – BIOS/UEFI bilgisi ve imzasız çekirdek sürücüleri.
Karantina – bulguları taşı, geri yükle veya kalıcı olarak sil.
English / Türkçe – kurulumda seçilir, istediğin zaman üst çubuktaki TR | EN anahtarıyla değişir.
İsteğe bağlı Discord Rich Presence ve açılış ekranı.
Kurulum

Windows 10/11 ve Python 3.10+ gerekir.

Bu depoyu indir veya klonla.
setup.pyw dosyasına çift tıkla.
Kurulum önce gerekli paketleri indirir, sonra dilini ve kurulum konumunu sorar. Uygulamayı kendi bilgisayarında derler (birkaç dakika sürer) ve kısayolları oluşturur.

Yönetici izni gerekmez. Varsayılan konum: %LOCALAPPDATA%\Programs\root.

Kaldırma: Windows Ayarlar → Uygulamalar → root antivirus.

Kaynak koddan çalıştırma
bash
pip install -r src/requirements.txt
python src/main.pyw
Discord Rich Presence (isteğe bağlı)
Discord Developer Portal'da root antivirus adında bir uygulama oluştur.
Rich Presence → Art Assets bölümüne assets/root_logo_discord.png dosyasını root_logo anahtarıyla yükle.
Application ID'ni %APPDATA%\root\settings.json dosyasına ekle:
json
{ "language": "tr", "discord_client_id": "123456789012345678" }

Bağlanamazsa nedeni %APPDATA%\root\rpc.log dosyasına yazılır.

Proje yapısı
setup.pyw     tek dosyalı kurulum: gereksinimleri indirir, derler, kurar
src/          uygulama kodu (arayüz, tarayıcı, imzalar, dil, Discord RPC)
assets/       resimler
Sınırlamalar

root bir hobi projesidir ve Microsoft Defender gibi tam bir antivirüsün yerine geçmez. Tespiti sezgisel yöntemlere ve çok küçük bir hash listesine dayanır, bu yüzden yanlış alarm verebilir ve tehditleri kaçırabilir. Bir şeyi silmeden önce bulguları kontrol et. Kullanım riski sana aittir.

<img width="1224" height="824" alt="Ekran görüntüsü 2026-12-06 100825" src="https://github.com/user-attachments/assets/dd09727b-ffb1-4566-a758-1d27a17fbfc4" />
