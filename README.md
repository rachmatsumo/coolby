# Coolby (DeskBuddy) — Desktop Companion & Overlay Widgets

**Coolby** adalah aplikasi desktop companion ringan untuk **Ubuntu / Linux** yang menggabungkan robot melayang interaktif (*eye-only floating pod*), kumpulan **widget overlay independen bergaya dark-glass**, **Quick App Launcher (`Ctrl + Shift + Q`)**, dan **Coolby Chat (integrasi Claude AI)** — semuanya berjalan rapi di **System Tray** tanpa memenuhi Ubuntu Dock.

---

## Preview

![Coolby Desktop Companion](screenshots/image.png)

### Karakter & Ekspresi Coolby
![Preview Coolby](screenshots/coolby_preview.png)

### 6 Aktivitas Otomatis
![Aktivitas Otomatis Coolby](screenshots/coolby_activities.png)

### Widget Overlay, Quick Launcher & Coolby Chat
![Widget Overlay & Coolby Chat](screenshots/coolby_widgets.png)

---

## Fitur Utama

### 1. Robot Companion Coolby (Floating Pod, Eye-Only)
- **Desain Vektor Cairo 3D-Shaded:** Cangkang keramik putih, visor obsidian dengan status bar LED mint, inti dada cincin neon mint, aksen amber, dan cincin hover neon melayang di bawah badan (tanpa mulut & tanpa kaki — seluruh emosi terbaca dari mata).
- **Hover Kacamata *Cool*:** Arahkan kursor ke Coolby untuk melihat animasi kacamata hitam modern turun mulus lengkap dengan kilau lensa.
- **Reaktif terhadap Cuaca Real-Time:** Saat cuaca hujan, batang antena Coolby otomatis mekar menjadi **payung transparan** dengan rintik hujan miring & riak air di lantai.
- **6 Aktivitas Otomatis:** Secara berkala berganti sendiri antara *Bekerja (Laptop)*, *Menganalisis Grafik*, *Istirahat Kopi*, *Membaca Buku*, *Bermain Game*, dan *Main Mini Drone* (menyesuaikan status Pomodoro & cuaca) agar desktop tidak monoton.
- **3 Pilihan Ukuran:** `Small` (72%), `Normal` (100%), dan `Large` (130%).
- **Smart Layering:** Secara default berada di layer desktop saat Anda sibuk bekerja, dan otomatis muncul (*peek*) di atas jendela saat Anda idle (≥ 30 detik), ada notifikasi, atau saat dipanggil via `Ctrl + Shift + Q`.

### 2. Widget Overlay Desktop Independen
Setiap widget berdiri sendiri (tanpa titlebar/tombol jendela kaku), bebas digeser, **posisi terakhir & status tampilnya diingat otomatis**, dan dapat dicentang satu per satu lewat **Tray Icon** atau klik kanan pada Coolby/widget:
- **System Monitor:** 3 indikator arc *live* untuk CPU, RAM, dan Disk (`psutil`).
- **Pomodoro Focus:** Timer fokus 25 menit + progress bar vektor + notifikasi Coolby saat selesai.
- **Cuaca Real-Time:** Deteksi lokasi otomatis (IP) atau ganti kota manual (Open-Meteo Geocoding), menampilkan suhu, kondisi, dan rentang `H / L` harian.
- **Pemutar Musik (MPRIS):** Menampilkan judul lagu, artis, equalizer mikro animasi, serta kontrol Prev / Play-Pause / Next.
- **Kalender & To-Do Collapsible:** Tampil ringkas sebagai kalender saja secara default; klik tombol **Tugas** atau klik 2× tanggal untuk *expand/collapse* daftar to-do.
- **Jurnal Dark-Glass:** Catatan harian berbasis file `.txt` per halaman dengan tab kategori.
- **Sticky Notes:** Memo tempel pastel semi-transparan independen.
- **Mode Transparan Penuh (*Pure Overlay*):** Opsi menghilangkan kotak latar belakang widget sepenuhnya.

### 3. Quick App Launcher (`Ctrl + Shift + Q`)
- Tekan **`Ctrl + Shift + Q`** dari aplikasi mana saja untuk memanggil Coolby ke atas jendela aktif sambil membuka peluncur cepat bergaya dark glass.
- Mendukung pintasan keyboard **`C`** (Coolby Chat), **`1`–`6`** (Antigravity, VSCode, Chrome, Folder, Calculator, WPS), dan **`Esc`** untuk menutup.

### 4. Coolby Chat (Integrasi Claude AI)
- Mendukung **2 metode koneksi** (dapat dipilih di ikon Pengaturan):
  - **Anthropic API Key:** Streaming balasan real-time (`Claude Sonnet 4`, `Haiku 4.5`, `Opus 4`).
  - **Claude Code CLI (`claude`):** Memakai sesi akun Claude Pro/Max lokal.
- **Lampiran Multimodal:** Klik ikon klip kertas atau *drag & drop* gambar (`PNG/JPG/WebP`), `PDF`, dan file kode/teks.
- **Riwayat Percakapan Tersimpan:** Semua sesi tersimpan otomatis di `~/.local/share/deskbuddy/claude_history.json` dan bisa dibuka/dihapus kapan saja.
- **Persona Coolby & Balon Teks:** Claude memposisikan diri sebagai Coolby dan menampilkan ringkasan balasan langsung di balon teks robot Coolby.
- **Keamanan Data:** Direktori sistem (`/etc`, `/root`, `/usr`, `/var`, dll.) dan folder kredensial sensitif (`~/.ssh`, `~/.gnupg`, `~/.aws`, profil browser, `keyrings`, `config.json`) diblokir ketat; Claude CLI berjalan di direktori sandbox terisolasi (`~/.local/share/deskbuddy/sandbox`, izin `0700`) dengan akses *Read-only* terbatas pada file lampiran aman.

### 5. System Tray Native (Tanpa Ikon Dock)
- Menggunakan ikon vektor kustom [deskbuddy.svg](deskbuddy.svg) pada system tray panel atas Ubuntu (`org.kde.StatusNotifierItem`).
- Seluruh jendela overlay memakai *window type hint* `DESKTOP`/`DOCK` sehingga tidak memunculkan ikon di Ubuntu Dock maupun GNOME Overview.

---

## Cara Build Paket `.deb` (Ubuntu / Debian)

### Prasyarat
Pastikan tool `dpkg-deb` (bawaan Ubuntu/Debian) dan dependensi runtime tersedia:
```bash
sudo apt update
sudo apt install python3 python3-gi python3-gi-cairo gir1.2-gtk-3.0 librsvg2-common python3-psutil
```

### Langkah Build
Jalankan dari folder root proyek:
```bash
sh build_deb.sh
```
Hasil paket akan tersimpan di:
```text
build/deskbuddy_<versi>_all.deb
```
*(Contoh: `build/deskbuddy_2.7.1_all.deb`)*

### Install, Jalankan, & Uninstall
```bash
# Install paket .deb
sudo apt install ./build/deskbuddy_2.7.1_all.deb

# Jalankan di latar belakang (otomatis juga terdaftar di autostart saat login)
deskbuddy --background &

# Atur shortcut global Ctrl+Shift+Q di Ubuntu GNOME (opsional)
gsettings set org.gnome.settings-daemon.plugins.media-keys custom-keybindings \
  "['/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/coolby-summon/']"
gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/coolby-summon/ name "Panggil Coolby"
gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/coolby-summon/ command "/usr/bin/deskbuddy --summon"
gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/coolby-summon/ binding "<Primary><Shift>q"

# Uninstall
sudo apt remove deskbuddy
```

---

## Dukungan Windows (`.exe`) & macOS (`.app` / `.dmg`)

Saat ini Coolby dibangun khusus untuk **Linux / Ubuntu** karena menggunakan:
- **GTK3 (`PyGObject`) & Cairo** dengan *window hint* X11/XWayland (`DESKTOP`/`DOCK`).
- **Linux DBus** untuk System Tray (`StatusNotifierItem`), kontrol musik (`MPRIS`), dan deteksi idle (`GNOME Mutter IdleMonitor`).

**Apakah bisa dibuat untuk Windows (`.exe`) dan macOS (`.app`/`.dmg`)?**  
**Bisa**, namun tidak dapat langsung di-*compile* dari kode GTK3+DBus Linux ini tanpa porting layer OS/UI. Dua jalur porting terbaik:
1. **Migrasi ke PySide6 / PyQt6** *(direkomendasikan agar tetap berbasis Python)*:
   - Mengganti GTK3/Cairo → `QPainter` + `QWidget` frameless transparent, `QSystemTrayIcon`, dan mengganti modul OS-spesifik (`media.py` → Windows SMTC / macOS MediaRemote, idle monitor → Win32 `GetLastInputInfo` / macOS `CoreGraphics`, hotkey → `pynput` / native API).
   - Paket dibundle menggunakan **PyInstaller** atau **Nuitka** di masing-masing OS (atau via GitHub Actions `windows-latest` & `macos-latest`).
2. **Migrasi ke Tauri / Electron**:
   - Cocok jika ingin efek *backdrop-blur* kaca native di Windows 11 & macOS dengan satu basis kode lintas platform.
