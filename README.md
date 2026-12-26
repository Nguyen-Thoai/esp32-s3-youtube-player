<a id="english"></a>

# ESP32-S3 1.9" Parallel 8-Bit — Nguyen Thoai

🌐 **English** · [Tiếng Việt](#vietnamese)

A small YouTube player, internet radio and desk clock. A Python server on your PC does the heavy work; the ESP32-S3 shows the picture, plays the sound and reads the controls.

> [!CAUTION]
> ⚠️ Disclaimer
> This project is shared **for educational and personal use only**.
> Using `yt-dlp` to download content from YouTube may violate
> [YouTube's Terms of Service](https://www.youtube.com/t/terms).
> - The author does **not** encourage downloading or redistributing copyrighted content.
> - The author is **not** responsible for how users use this project.
> - Users are **solely responsible** for complying with local laws and platform terms.
> - **Do not** use this project for commercial purposes or public rebroadcasting.

[![Demo video](https://img.youtube.com/vi/OHEWeOGYXVg/maxresdefault.jpg)](https://www.youtube.com/watch?v=OHEWeOGYXVg)

**PCB 3D View**
| Front | Back |
|:-:|:-:|
| <img width="1627" height="929" alt="PCB 3D render - front" src="https://github.com/user-attachments/assets/9f7d58ee-9035-4450-a8f0-c26d1b97fe06" /> | <img width="1627" height="929" alt="PCB 3D render - back" src="https://github.com/user-attachments/assets/f43e4550-b291-4977-80e4-4609adb6c307" /> |

**PCB Real View**
| Assembled | Pinout |
|:-:|:-:|
| <img width="2560" height="1441" alt="PCB real - assembled" src="https://github.com/user-attachments/assets/4f1a227b-e194-4576-9554-cc8bed683d94" /> | <img width="2560" height="1514" alt="pin_out" src="https://github.com/user-attachments/assets/f96e1881-64d0-4ee9-929e-012110c25a6d" /> |

**Specs:**
- ESP32-S3 + 1.9" 8-bit parallel display (ST7789, 320×170)
- Buck converter (replaces linear regulator), ~90% efficiency vs ~60% for LDO
- Footprints for rotary encoder, MAX98357A, speaker header
- USB-C 5V input, 2-layer, 1A charger
- Battery voltage reading on GPIO 4

> ⚠️ **PCB design files (schematic, gerber, BOM) are not open-source.**
> Reason: buck converter layout is very sensitive to EMI and depends on
> specific components — publishing it risks others copying a bad layout
> and ending up with hard-to-debug failures. If you want to use this board, you can:
> - Buy an off-the-shelf board (T-Display-S3) and wire it per section 2, or
> - Contact me if you want to order a board.

## ✨ Features

**Playback**
- Watch YouTube in landscape (320×170) or portrait (170×320): search, or paste a video or playlist link (up to 100 items).
- **Music mode**: audio only at 44.1 kHz, album art and a 32-bar spectrum visualizer computed on the board. Music can keep playing while you browse.
- **Live radio** (VOV stations by default, editable in `RADIO_data.json`). Dropped streams reconnect automatically.
- Queue (kept after restart), favorites, history, saved playlists (up to 30), "For you" recommendations, channel pages.
- Resume where you stopped (videos of 5 minutes or longer).
- Repeat, shuffle, sleep timer, loudness normalization, autoplay of related videos. The next item is prepared shortly before the current one ends.
- Automatic skipping of sponsor, self-promo and interaction-reminder segments (SponsorBlock); music mode also skips non-music sections.

**Device**
- Idle **clock screen** with 8 pages: clock with lunar calendar, 6-day weather, month calendar, PC stats, news reader, gold and FX rates, photo frame, your own video clips.
- **Screen rotation** (0°, 90°, 180°, 270°) with dedicated portrait layouts (section 8.7).
- Status bar with WiFi signal and battery (a bolt icon when on USB power), plus the time on most screens.
- Web control page for phone or PC, protected by a PIN, with QR code login.
- Optional **remote use over the internet** through a Cloudflare Tunnel (section 11).
- Menus scroll smoothly on the board itself.
- Auto dimming, screen off, power off, auto power-off on battery, low-battery warnings (15% and 5%).
- Optional debug log (serial monitor and server console).

## 🔧 How It Works

- The server uses `yt-dlp` to get stream URLs and `ffmpeg` to convert them to MJPEG at the current screen size, 320×170 or 170×320 (source up to 480p; 8, 16 or 24 fps depending on the quality setting, 16 may run at 15). If the direct link fails, it falls back to piping through `yt-dlp`.
- **On the local network**, video travels over UDP: each JPEG frame is split into 1200-byte packets. The board reassembles them and decodes them in software (JPEGDEC). Audio (PCM, 16 kHz for video, 44.1 kHz for music and radio), UI and control messages travel over TCP.
- **Through a Cloudflare Tunnel** (`wss://` address), everything travels over WebSocket on TCP. When the board has enough free RAM it opens separate channels for video and audio.
- The board has a 1.5 MB audio buffer and a 4 MB video buffer.
- **A/V sync**: the board tracks the audio position actually leaving the I2S DMA and shows the frame whose timestamp matches it.
- **UI** is rendered on the server. Screens are sent as lossless 16-bit RLE (JPEG if too large). For menus, the server sends the whole list once and the board scrolls it by itself; if a list is too large, the server draws it instead. The HUD and pop-up notes are layers the board composites over the video. In music mode the board draws the time counter and progress bar itself.
- **Security key**: the board proves itself to the server with `AUTH_KEY`, a value that must be identical in `server.py` and in `src/main.cpp` (section 4).
- The board sends key presses, playback position, battery voltage and WiFi signal strength back to the server.

## 1. Prerequisites

**Hardware**

| Item | Notes |
|---|---|
| ESP32-S3 board with a 1.9" 8-bit parallel display (LilyGO T-Display-S3 works) | PSRAM required (8 MB version) |
| Rotary encoder with push button | e.g. KY-040 |
| I2S amplifier + speaker | e.g. MAX98357A |
| USB-C cable with data lines | Charge-only cables cannot flash code |

**Software:** Python 3.10 or newer, ffmpeg, deno, VS Code with the PlatformIO extension. Windows 10/11 is the tested platform; macOS and Linux should also work.

**Network:** the PC and the board must be on the **same local network**, and the board needs **2.4 GHz** WiFi. The PC needs internet access. (Not on the same network? See section 11.)

## 2. Wiring

On a T-Display-S3 the display and two onboard buttons are already wired. You only add the encoder and the audio module.

| Rotary encoder | Board pin |
|---|---|
| CLK (A) | GPIO 11 |
| DT (B) | GPIO 12 |
| SW (button) | GPIO 10 |
| + / VCC | 3V3 |
| GND | GND |

| I2S audio module | Board pin |
|---|---|
| BCLK | GPIO 2 |
| LRC (WS) | GPIO 1 |
| DIN | GPIO 3 |
| VIN | 5V |
| GND | GND |

Onboard buttons: **BOOT (GPIO 0)** is HOME, **GPIO 14** is BACK.

<details>
<summary>Display pins (only needed for other boards)</summary>

| Signal | GPIO |
|---|---|
| D0 – D7 | 39, 40, 41, 42, 45, 46, 47, 48 |
| WR / RD / DC | 8 / 9 / 7 |
| CS / RST | 6 / 5 |
| Backlight | 38 |
| Display power enable | 15 |
| Battery sense (1:2 divider) | 4 |

</details>

## 3. Installing Software on the PC

1. Install Python from https://www.python.org/downloads/ and tick **"Add python.exe to PATH"**. Check with `python --version`.
2. Install ffmpeg and deno, then **reopen** the command window:

```
winget install Gyan.FFmpeg
winget install DenoLand.Deno
```

macOS: `brew install ffmpeg deno`. Linux: `sudo apt install ffmpeg`, and see https://docs.deno.com/runtime/ for deno.

3. Install the Python libraries:

```
pip install -U "yt-dlp[default]" pillow numpy psutil qrcode
```

`yt-dlp`, `pillow` and `numpy` are required. `psutil` (PC stats) and `qrcode` (QR login) are optional.

## 4. Running the Server

**Security key:** `AUTH_KEY = "..."` near the top of `server.py` and of `src/main.cpp` must be **identical**. The key in this repository is public, so **replace it with your own** in both files. Use up to 64 characters. To generate one:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

Put `server.py` in a folder (e.g. `C:\Main`), open a command window there and run:

```
python server.py
```

The server is ready when it prints a line like:

```
Server: http://192.168.15.10:8080
```

When Windows Firewall asks, tick **Private networks** and click **Allow access**.

For one-click start, create `run.bat` next to `server.py`:

```
@echo off
chcp 65001 >nul
cd /d %~dp0
python server.py
pause
```

Keep the window open while using the device.

## 5. Flashing the Board

1. Install [VS Code](https://code.visualstudio.com/), then the **PlatformIO IDE** extension.
2. Clone or download this repository and open its folder (the one containing `platformio.ini`).
3. Set your own `AUTH_KEY` in `src/main.cpp` (section 4).
4. Connect the board and click **Upload** (→) in the PlatformIO toolbar, or run `pio run -t upload`.

The board settings and libraries (LovyanGFX, JPEGDEC, WiFiManager) are defined in `platformio.ini` and downloaded automatically. The first build takes noticeably longer than later ones. If upload fails, hold **BOOT**, reconnect USB, release, and upload again.

## 6. First-Time WiFi Setup

1. The screen shows `Ket noi WiFi: ESP32_S3`.
2. On your phone, connect to the **`ESP32_S3`** network (no password).
3. The setup page opens by itself, or go to `192.168.4.1`.
4. Choose **Configure WiFi**, pick your 2.4 GHz network and enter the password.
5. Leave **IP server** empty for auto-discovery. Fill it in only if discovery fails or you use a tunnel. Accepted values: an IP or host name such as `192.168.1.5` (no port other than `:8080`), or a Cloudflare address starting with `wss://` or `https://` (section 11). A manual entry turns discovery off; clearing the field turns it back on.
6. Click **Save**. The board connects.

**To set up again:** hold the encoder while powering on or resetting, and keep holding about 1.5 seconds. The setup page also opens after WiFi has been lost for more than 60 seconds (`PORTAL_AFTER_MS` in `src/main.cpp`).

## 7. First Boot

Each power-on runs a self-test:

```
[ OK ] Screen 320x170
[ OK ] Memory 8MB
[ OK ] Audio 16kHz
[ OK ] WiFi 192.168.15.25
[ OK ] Server 192.168.15.10
[ OK ] Ready - Nguyen Thoai
```

| Result | Meaning |
|---|---|
| `[FAIL] Server`, then `Not Ready - Continue` | Server not reached. The board keeps retrying |
| `[FAIL] Audio` | I2S or audio buffer could not start. Video still plays, without sound |
| `[FAIL] Memory` | Usually a wrong PSRAM setting. **The board stops here** |

`Audio OK` does not prove the amplifier is wired correctly: the board cannot detect it. With a `wss://` address the Server line just shows `Cloudflare`; the real connection is made afterwards.

If `deno`, `yt-dlp-ejs`, `psutil`, `qrcode` or `cookies.txt` is missing, a **"Thiếu file hỗ trợ"** (missing support files) screen appears. Press any button to continue. `cookies.txt` is only needed if YouTube asks you to sign in (section 10).

## 8. Usage

### 8.1. Controls

**Click** = press and release. **Long press** = hold 0.5 s. **Very long press** = hold 1.8 s. **Hold + rotate** = rotate while pressing.

**Menus**

| Action | Result |
|---|---|
| Rotate | Move (fast turning scrolls faster in long lists) |
| Click | Select. On a `< >` row: start or finish editing the value |
| Long press | Video row: open its options. Other rows: select |
| Hold + rotate right | Home: down a row. `< >` row: increase. Video row: options. Other: select |
| Hold + rotate left | Home: up a row. `< >` row: decrease. Other: back |
| BACK | Go back |
| HOME / very long press | Home screen |

Video options: play now, add to queue (or move / remove / clear if already queued), favorite, view channel.

**Playing video, music or radio**

| Action | Result |
|---|---|
| Rotate | Seek (radio: volume) |
| Hold + rotate | Previous / next item or station |
| Click | "Đang phát" (Now playing) menu; playback pauses |
| Long press | Pause / resume |
| BACK / HOME | Volume up / down by 10 |
| Very long press | Video: stop and go home. Music and radio: go home, **keep playing** |

While loading, click or BACK cancels. When the screen is **off** (standby), the first press only wakes it.

**Now playing menu:** continue, current list, save playlist, browse while playing (music), volume, switch Video ↔ Music, previous, restart, repeat, shuffle, sleep timer, next, favorite, channel videos, stop, home. Radio has a shorter menu (continue, other station while playing, volume, next / previous station, sleep timer, stop, home).

### 8.2. On-screen keyboard (Tìm kiếm)

| Action | Result |
|---|---|
| Rotate | Move across keys, suggestions and buttons |
| Hold + rotate | Move a whole row |
| Click | Type the key or pick a suggestion |
| Long press | Search now |
| BACK | Delete one character (closes the keyboard when empty) |
| HOME | Space |

Three suggestions appear above the keys: recent searches, then live YouTube suggestions. The keyboard has no Vietnamese accents; type without them (e.g. `nhac tre`). Leaving the keyboard keeps what you typed for next time. **Chủ đề** offers 10 preset topics.

### 8.3. Phone / PC control (recommended)

1. Connect to the same WiFi as the PC.
2. On the board open **Web**, then scan the QR code, or open the address and enter the 4-digit PIN.
3. Type a keyword or paste a video / playlist link.

The page has tabs **Kết quả** (results), **Hàng đợi** (queue, with move up / down, remove and clear), **Playlist** (save the current list, play, delete), **Radio**, **Yêu thích** (favorites), **Đã xem** (history, with clear) and **Ảnh** (photos). Below there is a Now Playing bar with a draggable progress bar (tap to seek), pause, ±30 s, previous / next, stop, favorite, volume, brightness, Video / Music mode, sleep timer, battery level and **Đổi PIN** (change PIN). It warns you when the device is off or offline, and when support files are missing. On a PC, `Alt+↑` / `Alt+↓` change volume by 5.

**Security:** the page uses plain HTTP and is meant for your home network. Do **not** forward port 8080 to the internet; use a Cloudflare Tunnel instead if you need remote access (section 11). Five wrong PINs lock that device for 5 minutes. Changing the PIN signs out all browsers. PIN login is unavailable while the screen is off. Do not set **Mã PIN web** to Off unless you trust everyone on your network: with PIN off, the page needs no login.

### 8.4. Home screen

| Item | Purpose |
|---|---|
| Đang phát / Xem tiếp | Return to background music, or resume what the idle timer stopped |
| Danh sách | Current playlist |
| Tìm kiếm | Search |
| Chủ đề | Suggested topics |
| Dành cho bạn | Recommendations from your history and favorites |
| Radio | Live stations |
| Yêu thích | Favorites |
| Hàng đợi | Up next (kept after restart) |
| Đã lưu | Saved playlists |
| Đã xem | Watch history |
| Kết quả | Last search results |
| Tìm gần đây | Recent searches |
| Web | QR code, address and PIN |
| Đồng hồ | Clock screen |
| Tắt nguồn | Cancel / screen off (light sleep) / power off (deep sleep). Press the encoder to wake |
| Cài đặt | Settings |

### 8.5. Clock screen

It opens after 5 minutes without activity (paused playback is stopped and can be resumed with **Xem tiếp**). Rotate to change page. Click or BACK leaves; HOME goes home. The first page dims the screen to save power and the panel.

| Page | Content |
|---|---|
| 1 | Time, solar and lunar date, holidays, current weather (dimmed) |
| 2 | 6-day forecast |
| 3 | Month calendar with lunar days (hold + rotate: change month) |
| 4 | PC stats: CPU, RAM, disk, network speed and a CPU graph (needs `psutil`) |
| 5 | News (hold + rotate: next set; changes every 10 s) |
| 6 | SJC gold (bars and rings, with price change arrow) and Vietcombank rates (USD, EUR, JPY, CNY) |
| 7 | Photo frame (hold + rotate: next photo) |
| 8 | Video clips you uploaded, played in a loop with sound (hold + rotate: previous / next clip) |

**Reading news (page 5):** click to enter selection, rotate to choose, click to read, rotate to scroll, click to go back. Hold + rotate left or BACK goes back one level.

The default city is **TP. Hồ Chí Minh**. Change it in **Cài đặt → Địa điểm thời tiết**.

**Photos:** on the web **Ảnh** tab, choose a picture, drag and zoom it in the preview, then **Lưu vào khung ảnh**. **Vừa khung** fits the whole picture, **Lấp đầy** fills the screen. A tall picture is saved as 170×320 and a wide one as 320×170, so each looks best with the screen turned the same way. Up to 100 photos, stored in `Picture_data/`; delete them from the same tab.

**Video clips:** added and deleted on the same tab, with the same framing preview, then **Lưu video**. Up to 20 clips of at most 500 MB per upload. The server converts them with `ffmpeg` and stores them in `Videos_data/`. They play at 15 fps.

**Radio stations** are stored in `RADIO_data.json`:

```
[
 {"name": "My station", "url": "https://example.com/stream.m3u8"}
]
```

A dropped stream is retried up to 3 times.

### 8.6. Settings

| Group | Item | Values (default in bold) |
|---|---|---|
| Playback | Chế độ phát (mode) | **Video**, Music |
| | Chất lượng video (quality) | Low (8 fps), **Medium** (16 fps), High (24 fps) |
| | Bước tua (seek step) | **10**, 15, 30, 60 s |
| | Tự phát video kế (autoplay next) | **On**, Off |
| | Phát bài liên quan (play related) | **On**, Off |
| | Lặp lại (repeat) | **Off**, One, All |
| | Ngẫu nhiên (shuffle) | On, **Off** |
| | Bỏ qua quảng cáo (skip ads) | **On**, Off |
| Sound | Âm lượng (volume) | 0–100%, steps of 10 |
| | Cân bằng âm lượng (normalize) | **On**, Off |
| | Hẹn giờ tắt (sleep timer) | **Off**, 15, 30, 60, 90, 120 min (then screen off) |
| Screen | Độ sáng (brightness) | 10–100% |
| | Xoay màn hình (rotation) | **0°**, 90°, 180°, 270° |
| | Tự giảm sáng (auto dim) | Off, **1**, 5, 10 min (not while watching video) |
| | Hiệu ứng (menu animation) | **On**, Off |
| | Hiệu ứng nhạc (visualizer) | **On**, Off |
| | Đổi ảnh (photo interval) | Off, 5 s, **10 s**, 30 s, 1 min, 5 min |
| System | Kết nối (connection) | Shows **LAN** or **Internet** (Cloudflare Tunnel); read-only |
| | Địa điểm thời tiết (city) | 34 provinces / cities |
| | Mã PIN web (web PIN) | **Random**, Fixed (`1510` or the one you set), Off |
| | Tự tắt khi dùng pin (battery auto-off) | Off, 10, **30**, 60 min |
| | Nhật ký (debug log) | On, **Off** |
| | Xóa lịch sử xem | Clear history |
| | Thông tin | Address and configuration |

Battery auto-off works on the clock screen only, and not on the PC stats, photo or video pages or while reading news. Mode and quality set here apply from the next video; switching from the Now playing menu or the web is immediate.

**Debug log:** when on, the board prints status to the serial monitor (115200 baud) and the server prints playback details to its console. Leave it off in normal use.

### 8.7. Portrait mode

Choose **Cài đặt → Xoay màn hình**. 0° and 180° are landscape; 90° and 270° are portrait. The choice is kept after a restart.

In portrait:

- The home screen uses 2 columns instead of 4.
- A landscape video plays in a strip near the top, with title, progress bar and the next two items below.
- A vertical video (such as Shorts) fills the screen; the bar appears on pause or after an action.

## 9. Troubleshooting

| Symptom | Fix |
|---|---|
| **"Khong thay server"** | Start `server.py`; use the same network (guest WiFi often blocks devices); check the firewall |
| "Khong thay server (IP nhap tay)" | The manual IP is wrong or changed. Run WiFi setup and clear **IP server** |
| Server is running but the board never connects | `AUTH_KEY` differs between `server.py` and `src/main.cpp`. Make them identical and flash again |
| **"Mat ket noi server"** | Restart `server.py`; the board reconnects |
| **"Khong noi duoc Cloudflare"** | Check the `wss://` address (tunnel URL changed? `cloudflared` still running?). See section 11 |
| "Chua lay duoc gio (NTP bi chan?)" | The board needs internet time to verify the TLS certificate. Allow NTP (UDP 123) on your network |
| "Thieu goi chung chi TLS" | The firmware was built without the certificate bundle. Build with the `platform` set in `platformio.ini` |
| **"Không phát được"** or YouTube asks to sign in | Update: `pip install -U "yt-dlp[default]"`; then see section 10 |
| **"Không nghe được đài này"** | Fix the URL in `RADIO_data.json` |
| Picture but no sound | Check I2S wiring; raise volume with BACK |
| Stuttering video or audio | Move closer to the router, set quality to Low |
| Black screen or `[FAIL] Memory` | Keep the PSRAM lines in `platformio.ini` and check the board has OPI PSRAM |
| Encoder direction reversed | Swap CLK and DT |
| One click moves two steps | Change `#define ENC_STEPS 2` to `4` and flash again |
| Picture is upside down or sideways | **Cài đặt → Xoay màn hình** |
| Changed router or WiFi password | Hold the encoder while powering on (section 6), or wait 60 seconds |
| Weather, news or rates empty | Check the PC's internet |
| No QR code / no PC stats | `pip install qrcode psutil`, restart the server |
| Need more detail on a problem | Turn on **Cài đặt → Nhật ký** and read the serial monitor and server window |

Open the firewall (command window as Administrator):

```
netsh advfirewall firewall add rule name="ESP32S3 TCP" dir=in action=allow protocol=TCP localport=8080
netsh advfirewall firewall add rule name="ESP32S3 UDP" dir=in action=allow protocol=UDP localport=8081-8082
```

## 10. YouTube Sign-In (cookies)

1. Sign in to YouTube in your PC browser.
2. Export `cookies.txt` with an extension such as **"Get cookies.txt LOCALLY"**.
3. Put it next to `server.py` and restart.

Or set `COOKIES_BROWSER = "chrome"` (`"edge"`, `"firefox"`) near the top of `server.py`.

**Never share `cookies.txt`**: it contains your login session. Do not commit it to Git.

## 11. Remote Use with Cloudflare Tunnel (optional)

Use this when the board is **not** on the same network as the PC (for example, the board at the office and the PC at home). A Cloudflare Tunnel gives the server an `https://` address without opening any port on your router.

1. On the PC, install `cloudflared` (`winget install Cloudflare.cloudflared`) and start a tunnel to the server:

```
cloudflared tunnel --url http://localhost:8080
```

2. It prints an address like `https://abc-def.trycloudflare.com`. Keep this window open together with `server.py`.
3. In the board's WiFi setup (section 6), enter it in **IP server**. You can paste the `https://` address as it is, or write it as `wss://abc-def.trycloudflare.com`.
4. Save. The board now connects through the tunnel. The same `https://` address opens the web control page from anywhere.

Things to know:
- The board checks Cloudflare's TLS certificate, so it must get the correct time from the internet (NTP) at connection time.
- Everything travels over TCP, so it is more sensitive to a weak connection than the local UDP mode. Set quality to **Low** if it stutters.
- A free quick tunnel gets a **new address every time** `cloudflared` restarts, so you must update **IP server** on the board. A named tunnel on your own domain keeps a fixed address.
- **Security:** the web page becomes reachable from the internet. Keep the PIN **on** and use **Random** or your own PIN (4 digits is weak on its own). Remember the disclaimer: do not rebroadcast content publicly.

## 12. Technical Info

| Port | Protocol | Purpose |
|---|---|---|
| 8080 | TCP | Web page, board channel (`/stream`: UI, audio, control) and WebSocket channels for tunnels (`/ws`, `/wsv`, `/wsa`) |
| 8081 | UDP | Server beacon for auto-discovery |
| 8082 | UDP | Video (local network mode) |

External services: YouTube (and its thumbnail and search-suggestion servers), SponsorBlock, Open-Meteo, Tuổi Trẻ (Thanh Niên and Dân trí as fallbacks), vang.today, Vietcombank.

```
Project folder
├── platformio.ini
├── default_16MB.csv
├── src/main.cpp
├── server.py
├── cookies.txt          (optional)
├── run.bat              (optional)
├── ESP32S3_data.json    (auto: favorites, history, queue, playlists, settings, PIN)
├── RADIO_data.json      (auto: radio stations)
├── Picture_data/        (auto: photos)
└── Videos_data/         (auto: video clips)
```

<div align="center">

**Made by Thoai for the ESP32 community**

</div>

---

<br>

<a id="vietnamese"></a>

# ESP32-S3 1.9" Song Song 8-Bit — Nguyên Thoại

🌐 [English](#english) · **Tiếng Việt**

Máy xem YouTube, nghe radio và đồng hồ để bàn cỡ nhỏ. Server Python trên PC lo phần xử lý nặng; ESP32-S3 hiển thị hình, phát tiếng và nhận nút bấm.

> [!CAUTION]
> ⚠️ Tuyên bố miễn trừ trách nhiệm
> Dự án này được chia sẻ **chỉ cho mục đích học tập và sử dụng cá nhân**.
> Sử dụng `yt-dlp` để tải nội dung từ YouTube có thể vi phạm
> [Điều khoản Dịch vụ của YouTube](https://www.youtube.com/t/terms).
> - Tác giả **không** khuyến khích việc tải xuống hoặc phân phối lại nội dung có bản quyền.
> - Tác giả **không chịu trách nhiệm** về cách người dùng sử dụng dự án này.
> - Người dùng **hoàn toàn chịu trách nhiệm** về việc tuân thủ luật pháp địa phương và điều khoản nền tảng.
> - **Không** sử dụng dự án này cho mục đích thương mại hoặc phát sóng lại công khai.

[![Video demo](https://img.youtube.com/vi/OHEWeOGYXVg/maxresdefault.jpg)](https://www.youtube.com/watch?v=OHEWeOGYXVg)

**Xem PCB 3D**
| Mặt trước | Mặt sau |
|:-:|:-:|
| <img width="1627" height="929" alt="PCB 3D render - front" src="https://github.com/user-attachments/assets/9f7d58ee-9035-4450-a8f0-c26d1b97fe06" /> | <img width="1627" height="929" alt="PCB 3D render - back" src="https://github.com/user-attachments/assets/f43e4550-b291-4977-80e4-4609adb6c307" /> |

**Xem PCB thực tế**
| Đã lắp ráp | Sơ đồ chân |
|:-:|:-:|
| <img width="2560" height="1441" alt="PCB real - assembled" src="https://github.com/user-attachments/assets/4f1a227b-e194-4576-9554-cc8bed683d94" /> | <img width="2560" height="1514" alt="pin_out" src="https://github.com/user-attachments/assets/f96e1881-64d0-4ee9-929e-012110c25a6d" /> |

**Thông số kỹ thuật:**
- ESP32-S3 + màn hình 1.9" song song 8-bit (ST7789, 320×170)
- Mạch buck converter (thay linear regulator), hiệu suất ~90% so với ~60% của LDO
- Footprint cho rotary encoder, MAX98357A, header loa
- Đầu vào USB-C 5V, mạch 2 lớp, sạc 1A
- Đọc điện áp pin trên GPIO 4

> ⚠️ **File thiết kế PCB (schematic, gerber, BOM) không phải mã nguồn mở.**
> Lý do: layout buck converter rất nhạy cảm với EMI và phụ thuộc vào
> linh kiện cụ thể — công bố nó có nguy cơ khiến người khác copy một layout kém
> và gặp phải lỗi khó debug. Nếu bạn muốn dùng board này, bạn có thể:
> - Mua board có sẵn (T-Display-S3) và đấu dây theo mục 2, hoặc
> - Liên hệ tác giả nếu bạn muốn đặt board.

## ✨ Tính năng

**Phát nội dung**
- Xem YouTube ở màn ngang (320×170) hoặc màn dọc (170×320): tìm kiếm, hoặc dán link video / playlist (tối đa 100 bài).
- **Chế độ nhạc**: chỉ phát tiếng 44.1 kHz, có ảnh bìa và hiệu ứng phổ 32 cột do board tự tính. Nhạc có thể phát nền trong khi duyệt menu.
- **Radio trực tiếp** (mặc định là các đài VOV, sửa được trong `RADIO_data.json`). Luồng bị ngắt sẽ tự nối lại.
- Hàng đợi (giữ lại sau khi khởi động lại), yêu thích, lịch sử, lưu playlist (tối đa 30), "Dành cho bạn", xem video của kênh.
- Xem tiếp từ chỗ đã dừng (video từ 5 phút trở lên).
- Lặp lại, ngẫu nhiên, hẹn giờ tắt, cân bằng âm lượng, tự phát bài liên quan. Bài kế được chuẩn bị sẵn ngay trước khi bài hiện tại kết thúc.
- Tự bỏ qua đoạn tài trợ, tự quảng cáo, kêu gọi like/đăng ký (SponsorBlock); chế độ nhạc bỏ cả đoạn không phải nhạc.

**Thiết bị**
- **Màn hình đồng hồ** 8 trang: giờ và lịch âm, thời tiết 6 ngày, lịch tháng, thông số PC, đọc tin tức, giá vàng và tỷ giá, khung ảnh, video của riêng bạn.
- **Xoay màn hình** (0°, 90°, 180°, 270°), có bố cục riêng cho màn dọc (mục 8.7).
- Thanh trạng thái hiện sóng WiFi và pin (có biểu tượng tia sét khi cắm USB), kèm giờ ở hầu hết màn hình.
- Trang điều khiển web cho điện thoại / PC, bảo vệ bằng mã PIN, đăng nhập nhanh bằng mã QR.
- Tùy chọn **dùng từ xa qua internet** bằng Cloudflare Tunnel (mục 11).
- Menu cuộn mượt ngay trên board.
- Tự giảm sáng, tắt màn hình, tắt nguồn, tự tắt khi dùng pin, cảnh báo pin yếu (15% và 5%).
- Tùy chọn bật nhật ký gỡ lỗi (serial monitor và cửa sổ server).

## 🔧 Cách hoạt động

- Server dùng `yt-dlp` lấy link stream và `ffmpeg` chuyển sang MJPEG đúng cỡ màn hình đang dùng, 320×170 hoặc 170×320 (nguồn tối đa 480p; 8, 16 hoặc 24 fps tùy mức chất lượng, mức 16 có thể chạy 15). Nếu link trực tiếp lỗi, server chuyển sang đọc qua pipe của `yt-dlp`.
- **Trong mạng nội bộ**, hình truyền qua UDP: mỗi khung JPEG được chia thành gói 1200 byte. Board ghép lại và giải mã bằng phần mềm (JPEGDEC). Tiếng (PCM 16 kHz cho video, 44.1 kHz cho nhạc và radio), giao diện và lệnh điều khiển truyền qua TCP.
- **Qua Cloudflare Tunnel** (địa chỉ `wss://`), mọi thứ đi qua WebSocket trên TCP. Khi còn đủ RAM, board mở thêm kênh riêng cho hình và tiếng.
- Board có bộ đệm tiếng 1.5 MB và bộ đệm hình 4 MB.
- **Đồng bộ hình tiếng**: board theo dõi vị trí âm thanh thực sự đang ra loa (qua I2S DMA) và hiện khung hình có mốc thời gian khớp.
- **Giao diện** được vẽ trên server. Màn hình gửi dạng RLE 16-bit không mất dữ liệu (dùng JPEG nếu quá lớn). Với các menu, server chỉ gửi cả danh sách một lần rồi board tự cuộn; danh sách quá lớn thì server vẽ thay. Thanh HUD và thông báo là các lớp board chồng lên video. Ở chế độ nhạc, board tự vẽ đồng hồ thời gian và thanh tiến trình.
- **Khóa bảo mật**: board xác thực với server bằng `AUTH_KEY`, giá trị này phải giống hệt nhau trong `server.py` và `src/main.cpp` (mục 4).
- Board gửi ngược về server: phím bấm, vị trí phát, điện áp pin và cường độ WiFi.

## 1. Yêu cầu

**Phần cứng**

| Linh kiện | Ghi chú |
|---|---|
| Board ESP32-S3 màn hình 1.9" song song 8-bit (LilyGO T-Display-S3 dùng được) | Bắt buộc có PSRAM (bản 8 MB) |
| Rotary encoder có nút nhấn | Ví dụ KY-040 |
| Module khuếch đại I2S + loa | Ví dụ MAX98357A |
| Cáp USB-C truyền dữ liệu | Cáp chỉ sạc sẽ không nạp được code |

**Phần mềm:** Python 3.10 trở lên, ffmpeg, deno, VS Code cài tiện ích PlatformIO. Đã kiểm thử trên Windows 10/11; macOS và Linux cũng nên chạy được.

**Mạng:** PC và board phải cùng **mạng nội bộ**, board cần WiFi **2.4 GHz**. PC cần có internet. (Không cùng mạng? Xem mục 11.)

## 2. Đấu dây

Với T-Display-S3, màn hình và hai nút trên board đã đấu sẵn. Bạn chỉ cần đấu thêm encoder và module âm thanh.

| Rotary encoder | Chân board |
|---|---|
| CLK (A) | GPIO 11 |
| DT (B) | GPIO 12 |
| SW (nút nhấn) | GPIO 10 |
| + / VCC | 3V3 |
| GND | GND |

| Module âm thanh I2S | Chân board |
|---|---|
| BCLK | GPIO 2 |
| LRC (WS) | GPIO 1 |
| DIN | GPIO 3 |
| VIN | 5V |
| GND | GND |

Nút có sẵn: **BOOT (GPIO 0)** là HOME, **GPIO 14** là BACK.

<details>
<summary>Chân màn hình (chỉ cần khi dùng board khác)</summary>

| Tín hiệu | GPIO |
|---|---|
| D0 – D7 | 39, 40, 41, 42, 45, 46, 47, 48 |
| WR / RD / DC | 8 / 9 / 7 |
| CS / RST | 6 / 5 |
| Đèn nền | 38 |
| Cấp nguồn màn hình | 15 |
| Đo pin (cầu chia 1:2) | 4 |

</details>

## 3. Cài phần mềm trên PC

1. Cài Python từ https://www.python.org/downloads/ và nhớ tick **"Add python.exe to PATH"**. Kiểm tra bằng `python --version`.
2. Cài ffmpeg và deno, sau đó **mở lại** cửa sổ lệnh:

```
winget install Gyan.FFmpeg
winget install DenoLand.Deno
```

macOS: `brew install ffmpeg deno`. Linux: `sudo apt install ffmpeg`, còn deno xem tại https://docs.deno.com/runtime/.

3. Cài thư viện Python:

```
pip install -U "yt-dlp[default]" pillow numpy psutil qrcode
```

`yt-dlp`, `pillow`, `numpy` là bắt buộc. `psutil` (thông số PC) và `qrcode` (mã QR) là tùy chọn.

## 4. Chạy server

**Khóa bảo mật:** dòng `AUTH_KEY = "..."` ở đầu `server.py` và đầu `src/main.cpp` phải **giống hệt nhau**. Khóa trong repo này là công khai, nên **hãy thay bằng khóa của riêng bạn** ở cả hai file. Dùng tối đa 64 ký tự. Cách tạo khóa:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

Đặt `server.py` vào một thư mục (ví dụ `C:\Main`), mở cửa sổ lệnh tại đó và chạy:

```
python server.py
```

Server đã sẵn sàng khi hiện dòng tương tự:

```
Server: http://192.168.15.10:8080
```

Khi Windows Firewall hỏi, tick **Private networks** rồi bấm **Allow access**.

Để khởi chạy bằng một cú nhấp, tạo `run.bat` cạnh `server.py`:

```
@echo off
chcp 65001 >nul
cd /d %~dp0
python server.py
pause
```

Giữ cửa sổ này mở trong khi dùng thiết bị.

## 5. Nạp code cho board

1. Cài [VS Code](https://code.visualstudio.com/), rồi cài tiện ích **PlatformIO IDE**.
2. Clone hoặc tải repo này về và mở thư mục chứa `platformio.ini`.
3. Đặt `AUTH_KEY` của bạn trong `src/main.cpp` (mục 4).
4. Cắm board, bấm **Upload** (→) trên thanh PlatformIO, hoặc chạy `pio run -t upload`.

Cấu hình board và thư viện (LovyanGFX, JPEGDEC, WiFiManager) đã khai báo trong `platformio.ini` và được tải tự động. Lần build đầu lâu hơn hẳn các lần sau. Nếu nạp lỗi, giữ **BOOT**, cắm lại USB, thả ra rồi nạp lại.

## 6. Cài WiFi lần đầu

1. Màn hình hiện `Ket noi WiFi: ESP32_S3`.
2. Trên điện thoại, kết nối mạng **`ESP32_S3`** (không mật khẩu).
3. Trang cấu hình tự mở, hoặc truy cập `192.168.4.1`.
4. Chọn **Configure WiFi**, chọn mạng 2.4 GHz và nhập mật khẩu.
5. Để trống **IP server** để board tự tìm PC. Chỉ điền khi tự tìm không được hoặc khi dùng tunnel. Giá trị hợp lệ: IP hoặc tên miền như `192.168.1.5` (không kèm cổng nào khác `:8080`), hoặc địa chỉ Cloudflare bắt đầu bằng `wss://` hay `https://` (mục 11). Đã nhập tay thì board không tự tìm nữa; xóa trống ô này thì board tự tìm lại.
6. Bấm **Save**. Board sẽ kết nối.

**Cài lại:** giữ núm khi bật nguồn hoặc reset, giữ khoảng 1.5 giây. Trang cấu hình cũng tự mở khi mất WiFi quá 60 giây (`PORTAL_AFTER_MS` trong `src/main.cpp`).

## 7. Khởi động

Mỗi lần bật, board tự kiểm tra:

```
[ OK ] Screen 320x170
[ OK ] Memory 8MB
[ OK ] Audio 16kHz
[ OK ] WiFi 192.168.15.25
[ OK ] Server 192.168.15.10
[ OK ] Ready - Nguyen Thoai
```

| Kết quả | Ý nghĩa |
|---|---|
| `[FAIL] Server` rồi `Not Ready - Continue` | Chưa thấy server. Board tiếp tục thử lại |
| `[FAIL] Audio` | Không khởi tạo được I2S hoặc bộ đệm tiếng. Vẫn xem được hình, không có tiếng |
| `[FAIL] Memory` | Thường do chọn sai PSRAM. **Board dừng tại đây** |

`Audio OK` không có nghĩa là loa đã đấu đúng: board không thể phát hiện module khuếch đại. Khi dùng địa chỉ `wss://`, dòng Server chỉ hiện `Cloudflare`; kết nối thật được thực hiện sau đó.

Nếu thiếu `deno`, `yt-dlp-ejs`, `psutil`, `qrcode` hoặc `cookies.txt`, màn hình **"Thiếu file hỗ trợ"** sẽ hiện. Bấm nút bất kỳ để tiếp tục. `cookies.txt` chỉ cần khi YouTube đòi đăng nhập (mục 10).

## 8. Sử dụng

### 8.1. Điều khiển

**Bấm** = nhấn rồi thả. **Nhấn giữ** = giữ 0.5 giây. **Giữ rất lâu** = giữ 1.8 giây. **Giữ + xoay** = vừa nhấn vừa xoay.

**Trong menu**

| Thao tác | Kết quả |
|---|---|
| Xoay | Di chuyển (danh sách dài: xoay nhanh cuộn nhanh) |
| Bấm | Chọn. Ở hàng `< >`: bắt đầu hoặc kết thúc chỉnh giá trị |
| Nhấn giữ | Hàng video: mở tùy chọn. Hàng khác: chọn |
| Giữ + xoay phải | Màn chính: xuống một hàng. Hàng `< >`: tăng. Hàng video: tùy chọn. Khác: chọn |
| Giữ + xoay trái | Màn chính: lên một hàng. Hàng `< >`: giảm. Khác: quay lại |
| BACK | Quay lại |
| HOME / giữ rất lâu | Về màn hình chính |

Tùy chọn của video: phát ngay, thêm vào hàng đợi (hoặc đổi thứ tự / xóa / xóa cả hàng đợi nếu đã có), yêu thích, xem kênh.

**Đang phát video, nhạc hoặc radio**

| Thao tác | Kết quả |
|---|---|
| Xoay | Tua (radio: âm lượng) |
| Giữ + xoay | Bài / đài trước hoặc sau |
| Bấm | Mở menu "Đang phát", tạm dừng phát |
| Nhấn giữ | Tạm dừng / tiếp tục |
| BACK / HOME | Tăng / giảm âm lượng 10 |
| Giữ rất lâu | Video: dừng và về màn chính. Nhạc và radio: về màn chính, **vẫn phát** |

Khi đang tải, bấm núm hoặc BACK để hủy. Khi màn hình đã **tắt** (chế độ chờ), lần bấm đầu chỉ đánh thức.

**Menu Đang phát:** tiếp tục, danh sách phát, lưu playlist, duyệt bài khác (nhạc), âm lượng, chuyển Video ↔ Nhạc, bài trước, phát lại từ đầu, lặp lại, ngẫu nhiên, hẹn giờ tắt, bài kế, yêu thích, video của kênh, dừng, về màn chính. Radio có menu ngắn hơn (tiếp tục, đài khác vẫn phát, âm lượng, đài kế / trước, hẹn giờ tắt, dừng, về màn chính).

### 8.2. Bàn phím trên màn hình (Tìm kiếm)

| Thao tác | Kết quả |
|---|---|
| Xoay | Di chuyển qua phím, gợi ý và các nút |
| Giữ + xoay | Nhảy cả hàng |
| Bấm | Gõ phím hoặc chọn gợi ý |
| Nhấn giữ | Tìm ngay |
| BACK | Xóa một ký tự (ô trống thì đóng bàn phím) |
| HOME | Dấu cách |

Phía trên có 3 gợi ý: từ khóa gần đây, sau đó là gợi ý trực tiếp từ YouTube. Bàn phím không có dấu, hãy gõ không dấu (ví dụ `nhac tre`). Thoát bàn phím giữa chừng thì chữ đã gõ được giữ lại cho lần sau. Mục **Chủ đề** có sẵn 10 chủ đề.

### 8.3. Điều khiển bằng điện thoại / PC (khuyên dùng)

1. Kết nối cùng WiFi với PC.
2. Trên board mở **Web**, quét mã QR, hoặc mở địa chỉ và nhập PIN 4 số.
3. Gõ từ khóa hoặc dán link video / playlist.

Trang có các tab **Kết quả, Hàng đợi** (đổi thứ tự, xóa, xóa cả hàng đợi), **Playlist** (lưu danh sách đang phát, phát, xóa), **Radio, Yêu thích, Đã xem** (có nút xóa lịch sử) và **Ảnh**. Phía dưới là thanh đang phát với thanh tiến trình kéo được (bấm để tua), tạm dừng, ±30 giây, trước / sau, dừng, lưu yêu thích, âm lượng, độ sáng, chế độ Video / Nhạc, hẹn giờ tắt, mức pin và **Đổi PIN**. Trang sẽ báo khi thiết bị tắt hoặc mất kết nối, và khi còn thiếu file hỗ trợ. Trên PC, `Alt+↑` / `Alt+↓` chỉnh âm lượng 5 đơn vị.

**Bảo mật:** trang dùng HTTP thường, dành cho mạng nhà. **Không** mở (port forward) cổng 8080 ra internet; nếu cần dùng từ xa hãy dùng Cloudflare Tunnel (mục 11). Sai PIN 5 lần sẽ khóa 5 phút. Đổi PIN sẽ đăng xuất mọi trình duyệt. Không đăng nhập PIN được khi màn hình đang tắt. Đừng đặt **Mã PIN web** là Tắt trừ khi bạn tin mọi người trong mạng: khi tắt PIN, trang không cần đăng nhập.

### 8.4. Màn hình chính

| Mục | Công dụng |
|---|---|
| Đang phát / Xem tiếp | Quay lại nhạc phát nền, hoặc xem tiếp bài bị dừng do để lâu |
| Danh sách | Danh sách đang phát |
| Tìm kiếm | Tìm video |
| Chủ đề | Chủ đề gợi ý |
| Dành cho bạn | Gợi ý theo lịch sử và yêu thích |
| Radio | Đài trực tiếp |
| Yêu thích | Video đã lưu yêu thích |
| Hàng đợi | Phát tiếp theo (giữ lại sau khi khởi động lại) |
| Đã lưu | Playlist đã lưu |
| Đã xem | Lịch sử xem |
| Kết quả | Kết quả tìm lần cuối |
| Tìm gần đây | Từ khóa đã tìm |
| Web | Mã QR, địa chỉ, PIN |
| Đồng hồ | Mở màn hình đồng hồ |
| Tắt nguồn | Hủy / tắt màn hình (ngủ nhẹ) / tắt nguồn (ngủ sâu). Bấm núm để bật lại |
| Cài đặt | Cài đặt |

### 8.5. Màn hình đồng hồ

Tự mở sau 5 phút không thao tác (bài đang tạm dừng sẽ bị dừng, xem lại bằng **Xem tiếp**). Xoay để đổi trang. Bấm hoặc BACK để thoát; HOME về màn chính. Trang đầu tiên giảm sáng màn hình để tiết kiệm điện và bảo vệ panel.

| Trang | Nội dung |
|---|---|
| 1 | Giờ, ngày dương và âm, ngày lễ, thời tiết hiện tại (giảm sáng) |
| 2 | Dự báo 6 ngày |
| 3 | Lịch tháng kèm ngày âm (giữ + xoay: đổi tháng) |
| 4 | Thông số PC: CPU, RAM, ổ đĩa, tốc độ mạng và đồ thị CPU (cần `psutil`) |
| 5 | Tin tức (giữ + xoay: nhóm tin khác; tự đổi mỗi 10 giây) |
| 6 | Giá vàng SJC (miếng và nhẫn, có mũi tên tăng giảm) và tỷ giá Vietcombank (USD, EUR, JPY, CNY) |
| 7 | Khung ảnh (giữ + xoay: ảnh khác) |
| 8 | Video bạn tải lên, phát lặp có tiếng (giữ + xoay: video trước / sau) |

**Đọc tin (trang 5):** bấm để vào chế độ chọn, xoay chọn tin, bấm để đọc, xoay để cuộn, bấm để quay lại. Giữ + xoay trái hoặc BACK để lùi một cấp.

Thành phố mặc định là **TP. Hồ Chí Minh**, đổi tại **Cài đặt → Địa điểm thời tiết**.

**Khung ảnh:** trên web mở tab **Ảnh**, chọn ảnh, kéo và phóng to trong khung xem trước, rồi **Lưu vào khung ảnh**. **Vừa khung** hiện trọn bức ảnh, **Lấp đầy** phủ kín màn hình. Ảnh đứng được lưu cỡ 170×320, ảnh ngang cỡ 320×170, nên đẹp nhất khi màn hình xoay cùng chiều. Tối đa 100 ảnh, lưu trong `Picture_data/`, xóa ảnh ngay tại tab này.

**Video:** thêm và xóa cũng ở tab này, canh khung tương tự rồi bấm **Lưu video**. Tối đa 20 video, mỗi lần tải lên không quá 500 MB. Server chuyển đổi bằng `ffmpeg` và lưu trong `Videos_data/`. Video phát ở 15 fps.

**Đài radio** lưu trong `RADIO_data.json`:

```
[
 {"name": "Đài của tôi", "url": "https://example.com/stream.m3u8"}
]
```

Luồng bị ngắt sẽ được nối lại tối đa 3 lần.

### 8.6. Cài đặt

| Nhóm | Mục | Giá trị (mặc định in đậm) |
|---|---|---|
| Phát | Chế độ phát | **Video**, Nhạc |
| | Chất lượng video | Thấp (8 fps), **Trung bình** (16 fps), Cao (24 fps) |
| | Bước tua | **10**, 15, 30, 60 giây |
| | Tự phát video kế | **Bật**, Tắt |
| | Phát bài liên quan | **Bật**, Tắt |
| | Lặp lại | **Tắt**, Một bài, Tất cả |
| | Ngẫu nhiên | Bật, **Tắt** |
| | Bỏ qua quảng cáo | **Bật**, Tắt |
| Âm thanh | Âm lượng | 0–100%, bước 10 |
| | Cân bằng âm lượng | **Bật**, Tắt |
| | Hẹn giờ tắt | **Tắt**, 15, 30, 60, 90, 120 phút (hết giờ thì tắt màn hình) |
| Màn hình | Độ sáng | 10–100% |
| | Xoay màn hình | **0°**, 90°, 180°, 270° |
| | Tự giảm sáng | Tắt, **1**, 5, 10 phút (không giảm khi đang xem video) |
| | Hiệu ứng | **Bật**, Tắt |
| | Hiệu ứng nhạc | **Bật**, Tắt |
| | Đổi ảnh | Tắt, 5s, **10s**, 30s, 1 phút, 5 phút |
| Hệ thống | Kết nối | Hiện **LAN** hoặc **Internet** (Cloudflare Tunnel); chỉ xem |
| | Địa điểm thời tiết | 34 tỉnh / thành |
| | Mã PIN web | **Ngẫu nhiên**, Cố định (`1510` hoặc PIN bạn đặt), Tắt |
| | Tự tắt khi dùng pin | Tắt, 10, **30**, 60 phút |
| | Nhật ký | Bật, **Tắt** |
| | Xóa lịch sử xem | Xóa lịch sử |
| | Thông tin | Địa chỉ và cấu hình |

Tự tắt khi dùng pin chỉ hoạt động ở màn hình đồng hồ, trừ trang thông số PC, khung ảnh, video và khi đang đọc tin. Chế độ và chất lượng chỉnh tại đây áp dụng từ video sau; chuyển từ menu Đang phát hoặc web thì áp dụng ngay.

**Nhật ký:** khi bật, board in trạng thái ra serial monitor (115200 baud) và server in chi tiết phát ra cửa sổ lệnh. Dùng bình thường thì nên tắt.

### 8.7. Màn hình dọc

Vào **Cài đặt → Xoay màn hình**. 0° và 180° là màn ngang; 90° và 270° là màn dọc. Lựa chọn được giữ sau khi khởi động lại.

Ở màn dọc:

- Màn hình chính xếp 2 cột thay vì 4.
- Video ngang phát ở dải gần phía trên, bên dưới là tên bài, thanh tiến trình và hai bài tiếp theo.
- Video dọc (như Shorts) phủ kín màn hình; thanh thông tin hiện khi tạm dừng hoặc sau khi thao tác.

## 9. Khắc phục sự cố

| Triệu chứng | Cách xử lý |
|---|---|
| **"Khong thay server"** | Chạy `server.py`; dùng cùng mạng (WiFi khách thường chặn thiết bị); kiểm tra firewall |
| "Khong thay server (IP nhap tay)" | IP nhập tay sai hoặc đã đổi. Vào cài WiFi và xóa **IP server** |
| Server đang chạy nhưng board không bao giờ kết nối | `AUTH_KEY` trong `server.py` và `src/main.cpp` khác nhau. Sửa cho giống rồi nạp lại |
| **"Mat ket noi server"** | Chạy lại `server.py`; board tự kết nối |
| **"Khong noi duoc Cloudflare"** | Kiểm tra địa chỉ `wss://` (link tunnel đã đổi? `cloudflared` còn chạy không?). Xem mục 11 |
| "Chua lay duoc gio (NTP bi chan?)" | Board cần lấy giờ internet để kiểm tra chứng chỉ TLS. Cho phép NTP (UDP 123) trên mạng |
| "Thieu goi chung chi TLS" | Firmware biên dịch thiếu gói chứng chỉ. Biên dịch bằng đúng `platform` trong `platformio.ini` |
| **"Không phát được"** hoặc YouTube đòi đăng nhập | Cập nhật: `pip install -U "yt-dlp[default]"`; sau đó xem mục 10 |
| **"Không nghe được đài này"** | Sửa link trong `RADIO_data.json` |
| Có hình, không có tiếng | Kiểm tra dây I2S; bấm BACK để tăng âm lượng |
| Hình hoặc tiếng bị giật | Đưa board gần router, chọn chất lượng Thấp |
| Màn hình đen hoặc `[FAIL] Memory` | Giữ nguyên các dòng PSRAM trong `platformio.ini` và kiểm tra board có OPI PSRAM |
| Xoay bị ngược chiều | Đổi dây CLK và DT |
| Một nấc xoay nhảy hai mục | Đổi `#define ENC_STEPS 2` thành `4` rồi nạp lại |
| Hình bị ngược hoặc nằm ngang | **Cài đặt → Xoay màn hình** |
| Đổi router hoặc mật khẩu WiFi | Giữ núm khi bật nguồn (mục 6), hoặc chờ 60 giây |
| Thời tiết, tin, tỷ giá trống | Kiểm tra internet của PC |
| Không có mã QR / thông số PC | `pip install qrcode psutil`, chạy lại server |
| Cần biết chi tiết lỗi | Bật **Cài đặt → Nhật ký** rồi xem serial monitor và cửa sổ server |

Mở firewall (cửa sổ lệnh quyền Administrator):

```
netsh advfirewall firewall add rule name="ESP32S3 TCP" dir=in action=allow protocol=TCP localport=8080
netsh advfirewall firewall add rule name="ESP32S3 UDP" dir=in action=allow protocol=UDP localport=8081-8082
```

## 10. YouTube đòi đăng nhập (cookies)

1. Đăng nhập YouTube trên trình duyệt PC.
2. Xuất `cookies.txt` bằng tiện ích như **"Get cookies.txt LOCALLY"**.
3. Đặt file cạnh `server.py` rồi chạy lại.

Hoặc đặt `COOKIES_BROWSER = "chrome"` (`"edge"`, `"firefox"`) ở phần đầu `server.py`.

**Không chia sẻ `cookies.txt`** vì file chứa phiên đăng nhập của bạn. Không đưa file này lên Git.

## 11. Dùng từ xa bằng Cloudflare Tunnel (tùy chọn)

Dùng khi board **không** cùng mạng với PC (ví dụ board ở cơ quan, PC ở nhà). Cloudflare Tunnel cấp cho server một địa chỉ `https://` mà không cần mở cổng trên router.

1. Trên PC, cài `cloudflared` (`winget install Cloudflare.cloudflared`) rồi mở tunnel tới server:

```
cloudflared tunnel --url http://localhost:8080
```

2. Lệnh sẽ in ra địa chỉ dạng `https://abc-def.trycloudflare.com`. Giữ cửa sổ này mở cùng với `server.py`.
3. Trong trang cài WiFi của board (mục 6), nhập vào **IP server**. Bạn có thể dán nguyên địa chỉ `https://`, hoặc viết dạng `wss://abc-def.trycloudflare.com`.
4. Bấm Save. Board sẽ kết nối qua tunnel. Cũng địa chỉ `https://` đó mở được trang điều khiển web từ bất cứ đâu.

Cần biết:
- Board kiểm tra chứng chỉ TLS của Cloudflare, nên khi kết nối phải lấy được giờ chính xác từ internet (NTP).
- Mọi dữ liệu đều đi qua TCP, nên nhạy với mạng yếu hơn chế độ UDP nội bộ. Nếu bị giật, hãy chọn chất lượng **Thấp**.
- Tunnel nhanh miễn phí sẽ có **địa chỉ mới mỗi lần** `cloudflared` chạy lại, bạn phải cập nhật lại **IP server** trên board. Tunnel đặt tên trên tên miền riêng thì giữ địa chỉ cố định.
- **Bảo mật:** trang web lúc này truy cập được từ internet. Hãy để PIN **bật**, dùng PIN **Ngẫu nhiên** hoặc PIN riêng (4 số tự nó khá yếu). Nhớ tuyên bố miễn trừ: không phát sóng lại nội dung công khai.

## 12. Thông tin kỹ thuật

| Cổng | Giao thức | Mục đích |
|---|---|---|
| 8080 | TCP | Trang web, kênh board (`/stream`: giao diện, tiếng, điều khiển) và các kênh WebSocket cho tunnel (`/ws`, `/wsv`, `/wsa`) |
| 8081 | UDP | Beacon để board tự tìm server |
| 8082 | UDP | Hình (chế độ mạng nội bộ) |

Dịch vụ bên ngoài: YouTube (kèm máy chủ ảnh thu nhỏ và gợi ý tìm kiếm), SponsorBlock, Open-Meteo, Tuổi Trẻ (dự phòng Thanh Niên, Dân trí), vang.today, Vietcombank.

```
Thư mục dự án
├── platformio.ini
├── default_16MB.csv
├── src/main.cpp
├── server.py
├── cookies.txt          (tùy chọn)
├── run.bat              (tùy chọn)
├── ESP32S3_data.json    (tự tạo: yêu thích, lịch sử, hàng đợi, playlist, cài đặt, PIN)
├── RADIO_data.json      (tự tạo: danh sách đài)
├── Picture_data/        (tự tạo: ảnh)
└── Videos_data/         (tự tạo: video)
```

<div align="center">

**Được làm bởi Thoại cho cộng đồng ESP32**

</div>
