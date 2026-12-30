# Zzzapp

Zzzapp is a lightweight Windows utility for scheduling power actions with a simple countdown or clock-time timer. It can also provide optional phone controls over your local network.

## Features

- Countdown and clock-time scheduling.
- Windows actions: shut down, sleep, hibernate, restart, lock, and sign out.
- Optional gradual volume reduction before the scheduled action.
- Optional screen-off timer plus a compact red/green monitor toggle in the desktop toolbar. Zzzapp tries standard wakeable DDC/CI DPMS modes (0x02 / 0x03 / 0x04), including a safe fallback when a monitor advertises only the non-standard hard-off value; it never sends 0x05. The phone page reports whether the DDC/CI command was accepted.
- Compact one-tap 15 / 30 / 45 / 60 minute presets on the main timer page, with +5 / +15 / +30 minute extensions while it is running.
- Multiple independent alarm / reminder countdowns, each with its own title and state. The HH / MM / SS rotary drums show the selected reminder’s live remaining time. Use the “New reminder” row to configure another timer while others continue running; pause/resume, snooze for 5 minutes, reset, or delete reminders.
- Phone control through a QR code: set both the main shutdown timer and alarms with rotary HH / MM / SS drums that provide a short audible tick (after the first touch unlocks mobile audio), create and select multiple reminders, send DDC/CI screen standby and wake commands with a visible result message, use the phone as a touchpad, and type into the active Windows window with the phone keyboard. The touchpad supports pointer movement, tap-to-click, double-tap-to-open, hold-and-drag, left/right click, and a slim integrated scroll strip. The keyboard supports Unicode text, Turkish characters, navigation keys, Enter, Tab, Backspace, Delete, and modifier shortcuts.
- System-tray controls and optional launch with Windows.
- Responsive phone interface with Timer, Alarm, Touchpad, and Keyboard views; viewport and safe-area adaptation; PWA manifest, 192/512 icons, and a service worker shell.
- Interface languages: Turkish, English, Dutch, and French.
- Optional update check through the public `latest.json` manifest.

## v1.4.0 release

The published v1.4.0 release adds multiple independent reminders, phone-based alarm controls, matching rotary timer/alarm drums with audible ticks, quick presets on the main desktop page, and a responsive phone interface.

**PWA transport note:** the built-in phone server currently uses HTTP on the local network. Service workers and Android's full PWA install flow require a secure HTTPS origin (except localhost). On iPhone, Safari can add the page to the Home Screen, but the service worker still requires HTTPS. Phone control is intended only for a trusted private network.

**Screen-off note:** DDC/CI power control depends on the monitor and connection. Zzzapp tries standard DPMS modes 0x02 (Standby), 0x03 (Suspend), and 0x04 (Off), preferring advertised modes. It never sends 0x05, the non-standard hard power-button equivalent. A monitor or adapter may still reject DPMS commands; the app reports command acceptance, which does not guarantee every display physically turns off.

## v1.4.1 maintenance update

The screen-off hotfix broadens the safe DPMS probing strategy for monitors with incomplete capability strings and adds a result message to the phone interface. The fix is under testing and is not published yet.

## Download

Download the current **Zzzapp-Setup.exe** installer from the [UNYS Software Hub](https://unys-software-hub.pages.dev/).

## Phone-control security

Phone control is intended for a trusted private local network. The app starts a small HTTP server on the PC and uses a randomly generated URL token included in the QR code. The installer adds a Windows Firewall rule limited to the local subnet. The local HTTP connection is not encrypted. A connected phone can move/click the mouse and send keyboard input to the active Windows window. Do not use phone control on public or untrusted Wi-Fi networks, and do not share the QR code with people you do not trust.

## Run without installing

1. Extract the project files into one folder.
2. Double-click `Zzzapp.bat`.
3. On first run, the batch file installs the required Python packages and starts the app.

Requirements: Windows and Python 3.10 or newer.

## Build the Windows installer

Requirements: Windows, Python 3.10 or newer, and Inno Setup 6.

Run `build_windows.bat`. The script builds the app with PyInstaller and creates `Output\Zzzapp-Setup.exe` with Inno Setup.

Code signing is optional. Configure `SIGN_PFX` and `SIGN_PASS` and make sure `signtool.exe` is available on `PATH` to sign the executable and installer. Unsigned builds may trigger a Windows SmartScreen warning.

## Update manifest

The app reads:

`https://raw.githubusercontent.com/uneysasik/zzzapp/main/latest.json`

When publishing an update, upload the installer through the UNYS Software Hub admin panel, then update the manifest's version and URL fields. The manifest URL points to the Hub's tracked download endpoint. Do not change the manifest version until the matching installer is live in the Hub.

## Links

- UNYS Software Hub: https://unys-software-hub.pages.dev/
- Support: https://buymeacoffee.com/uneys_asik

---

## Türkçe

Zzzapp, Windows bilgisayarınızı geri sayım veya belirli bir saate göre kapatmak, uykuya almak ya da başka bir güç işlemi uygulamak için tasarlanmış hafif bir yardımcı programdır. İsteğe bağlı olarak aynı yerel ağdaki bir telefondan da kontrol edilebilir.

### Özellikler

- Geri sayım ve saat bazlı zamanlama.
- Bilgisayarı kapatma, uyku, hazırda bekletme, yeniden başlatma, kilitleme ve oturumu kapatma.
- Zamanlanan işlemden önce isteğe bağlı kademeli ses kısma.
- İsteğe bağlı ekran kapatma zamanlayıcısı ve üst araç çubuğunda kırmızı ekranı kapat / yeşil ekranı aç simgesi. Simge yalnızca uyumlu monitör güvenli DDC/CI kapatma komutunu kabul ettiğinde yeşile döner.
- Ana sayfada küçük hızlı süre düğmeleri ve çalışan zamanlayıcıya +5 / +15 / +30 dakika ekleme.
- Birden fazla bağımsız alarm / hatırlatıcı oluşturma; her birini listeden seçip büyük geri sayım ekranında izleme. Birden fazla sayaç aynı anda çalışabilir. Duraklatma, devam ettirme, 5 dakika erteleme, sıfırlama ve silme desteği.
- QR koduyla telefondan kontrol: hem bilgisayar kapatma zamanlayıcısını hem de alarmları kısa sesli tık geri bildirimi veren döndürülebilir HH / MM / SS tamburlarıyla ayarlama (ses ilk dokunuştan sonra etkinleşir), birden fazla hatırlatıcı oluşturup seçme, uyumlu monitörleri DDC/CI ile uyandırma/kapatma, touchpad ve telefon klavyesi.
- Touchpad üzerinde işaretçi hareketi, dokunarak sol tık, çift dokunarak uygulama açma, basılı tutup sürükleyerek seçim/taşıma, sol/sağ tık ve sağ kenara entegre ince kaydırma şeridi.
- Telefon klavyesiyle Unicode metin ve Türkçe karakter girişi; Enter, Tab, Backspace, Delete, yön/navigasyon tuşları ve Ctrl/Alt/Shift/Win kısayolları.
- Sistem tepsisi kontrolleri ve isteğe bağlı Windows başlangıcı.
- Türkçe, İngilizce, Hollandaca ve Fransızca arayüz.

### İndirme

Güncel **Zzzapp-Setup.exe** kurulum dosyasını [UNYS Software Hub](https://unys-software-hub.pages.dev/) üzerinden indirebilirsiniz.

### Telefon kontrolü güvenliği

Telefon kontrolü güvenilir bir özel yerel ağ için tasarlanmıştır. Uygulama bilgisayarda küçük bir HTTP sunucusu başlatır ve QR kodunun içinde rastgele oluşturulan bir URL anahtarı kullanır. Kurulum, yalnızca yerel alt ağdan erişime izin veren bir Windows Güvenlik Duvarı kuralı ekler. Yerel HTTP bağlantısı şifrelenmez. Bağlanan telefon fareyi hareket ettirebilir/tıklayabilir ve etkin Windows penceresine klavye girdisi gönderebilir. Bu nedenle telefon kontrolünü halka açık veya güvenilmeyen Wi-Fi ağlarında kullanmayın ve QR kodunu başkalarıyla paylaşmayın.

### Kurulumsuz çalıştırma

Dosyaları aynı klasöre çıkarın ve `Zzzapp.bat` dosyasına çift tıklayın. İlk çalıştırmada gerekli Python paketleri yüklenir. Windows ve Python 3.10 veya üzeri gerekir.

### Windows kurulum paketi oluşturma

Windows, Python 3.10+ ve Inno Setup 6 gereklidir. `build_windows.bat` dosyasını çalıştırın. Kurulum dosyası `Output\Zzzapp-Setup.exe` konumuna oluşturulur.

## Sürüm

Güncel genel indirme sürümü: 1.3 — UNYS Software Hub üzerinden yayımlanmıştır.

### 1.4.0 yayımlanmış sürüm

Yayımlanan 1.4.0 sürümü; birden fazla bağımsız hatırlatıcıyı, telefondan alarm kontrolünü, sesli tıklama geri bildirimli ortak döner zamanlayıcı/alarm tamburlarını, ana masaüstü sayfasındaki hızlı süre düğmelerini ve farklı telefon ekranlarına uyumlu arayüzü içerir.

**PWA bağlantı notu:** yerleşik telefon sunucusu şu anda yerel ağda HTTP kullanır. Service Worker ve Android'in tam PWA kurulum akışı için güvenli HTTPS adresi gerekir (localhost istisnası hariç). iPhone'da Safari ile sayfa Ana Ekrana eklenebilir; ancak Service Worker yine HTTPS gerektirir. Telefon kontrolü yalnızca güvenilir özel ağda kullanılmalıdır.

**Ekran kapatma notu:** DDC/CI güç kontrolü monitöre ve bağlantı türüne bağlıdır. Zzzapp, standart DPMS 0x02 (Standby), 0x03 (Suspend) ve 0x04 (Off) modlarını dener; monitörün bildirdiği güvenli modlara öncelik verir. Donanım güç düğmesine eşdeğer standart dışı 0x05 komutu hiçbir zaman gönderilmez. Monitör veya adaptör DPMS komutlarını reddedebilir; uygulamanın bildirdiği kabul, ekranın fiziksel olarak kapandığını her cihazda garanti etmez.

### 1.4.1 bakım güncellemesi

Ekran kapatma düzeltmesi, eksik yetenek dizeleri bildiren monitörlerde güvenli DPMS modlarını denemeyi genişletir ve telefon arayüzüne işlem sonucunu gösteren mesaj ekler. Düzeltme test aşamasındadır; henüz yayımlanmamıştır.
