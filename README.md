<a id="english"></a>

# ESP32-S3 1.9" Parallel 8-Bit — Nguyen Thoai

🌐 **English** · [Tiếng Việt](#vietnamese)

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
- ESP32-S3 + 1.9" 8-bit parallel display
- Buck converter (replaces linear regulator), ~90% efficiency vs ~60% for LDO
- Footprints for rotary encoder, MAX98357A, speaker header
- USB-C 5V input, 2-layer, 1A charger
- Battery voltage reading on GPIO 4 (shows battery % or "USB" on screen)

> ⚠️ **PCB design files (schematic, gerber, BOM) are not open-source.**
> Reason: buck converter layout is very sensitive to EMI and depends on
> specific components — publishing it risks others copying a bad layout
> and ending up with hard-to-debug failures. If you want to use this board, you can:
> - Buy an off-the-shelf board (T-Display-S3) and wire it per section 2, or
> - Contact me if you want to order a board.

## ✨ Features

- Watch YouTube at 320×170 (search, or paste a video / playlist link), or **music mode**: audio only with album art and an 8-bar spectrum visualizer.
- **Live radio** (VOV stations by default, editable in `RADIO_data.json`).
- Favorites, queue, history, "For you" recommendations, channel pages, resume where you stopped (videos over 5 minutes).
- Repeat, shuffle, sleep timer, loudness normalization, automatic skipping of sponsor/promo segments (SponsorBlock).
- Idle **clock screen** with 7 pages: clock + lunar calendar, 6-day weather, month calendar, PC stats, news, gold & FX rates, photo frame.
- Web control page from phone or PC, protected by a PIN (QR code on the board for one-scan login).
- Auto dimming, standby / power off, battery indicator.

## 🔧 How It Works (Overview)

- The server uses `yt-dlp` to fetch stream URLs, and `ffmpeg` to transcode to MJPEG 320×170.
- Each JPEG frame is split into 1200-byte UDP packets and sent to the board.
- The board reassembles them, decodes JPEG in software (JPEGDEC), and pushes to the 8-bit parallel LCD.
- Audio PCM (16 kHz for video, 44.1 kHz for music and radio) travels over the TCP channel together with UI and control messages, and is buffered into a 1.5 MB ring buffer.
- **A/V sync**: the board tracks the actual DMA audio position to compute the video PTS — no shared clock, so no drift.
- UI (menus, HUD, clock pages) is pre-rendered on the server and sent over the same TCP channel: static screens as lossless 16-bit RLE, the music screen (and menu transition frames, if `ANIM_JPEG` is on) as small JPEGs.

## 1. Prerequisites

**Hardware**

| Item | Notes |
|---|---|
| ESP32-S3 board with a 1.9" 8-bit parallel display (LilyGO T-Display-S3 works) | Must have PSRAM (8 MB version) |
| Rotary encoder with push button | 5-pin type, e.g. KY-040 |
| I2S audio amplifier + speaker | e.g. MAX98357A |
| USB-C cable with data lines | Charge-only cables won't flash code |

**Software (on a Windows 10/11 PC)**

- Python 3.10 or newer
- ffmpeg
- deno
- Arduino IDE

macOS and Linux should also work (`brew install ffmpeg deno` / `sudo apt install ffmpeg`), but Windows is the tested platform.

**Network:** the PC and the board must be on the **same 2.4 GHz WiFi** (ESP32 cannot see 5 GHz WiFi). The PC also needs internet access (YouTube, weather, news, rates, SponsorBlock).

---

## 2. Wiring

If you use the T-Display-S3, the display and two onboard buttons are already wired — no work needed. You only need to wire the **rotary encoder** and **audio module**:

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

Onboard buttons: **BOOT (GPIO 0)** is used as HOME, **GPIO 14** as BACK.

If rotation is reversed (turning right moves the cursor up), swap the CLK and DT wires.

---

## 3. Installing Software on the PC

### 3.1. Python

1. Go to https://www.python.org/downloads/ and install the latest version.
2. **You must** tick **"Add python.exe to PATH"** on the first installer screen.
3. Verify: press the Windows key, type `cmd`, press Enter, then run `python --version`. A version number means you're good.

### 3.2. ffmpeg and deno

Open `cmd` and run:

```
winget install Gyan.FFmpeg
winget install DenoLand.Deno
```

**Close and reopen the cmd window** so the system picks up the new commands. Verify with `ffmpeg -version` and `deno --version`.

### 3.3. Python libraries

```
pip install -U "yt-dlp[default]" pillow numpy psutil qrcode
```

`yt-dlp[default]`, `pillow` and `numpy` are required. `psutil` (PC stats page) and `qrcode` (QR code on the "Web control" screen) are optional: without them the server still runs, but the board and the web page show a "missing support files" warning with the exact command to fix it.

---

## 4. Running the Server

1. Create a folder, e.g. `C:\Main`, and put **`server.py`** in it.
2. Open the folder, click the address bar, type `cmd`, press Enter.
3. Run:

```
python server.py
```

When you see a line like this, the server is running:

```
Server: http://192.168.15.10:8080
```

On first run Windows will show a **Firewall** dialog: tick **Private networks** and click **Allow access**. If you accidentally clicked Cancel, see section 9.

**Quick launch next time:** create a `run.bat` in the same folder with the content below, then double-click it.

```
@echo off
chcp 65001 >nul
cd /d %~dp0
python server.py
pause
```

Keep this window open while watching. Closing it (or pressing `Ctrl+C`) stops the server.

---

## 5. Flashing the Board (Arduino IDE)

### 5.1. Install libraries

1. Install Arduino IDE 2.x from https://www.arduino.cc/en/software
2. Go to **File → Preferences** and paste this into *Additional boards manager URLs*:
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
3. Go to **Tools → Board → Boards Manager**, search for **esp32** (by Espressif Systems), and install version **3.x**. The code uses the new I2S audio API — **2.x will fail**.
4. Go to **Sketch → Include Library → Manage Libraries**, search for and install:
   - **LovyanGFX**
   - **JPEGDEC** (by Larry Bank)
   - **WiFiManager** (by tzapu)

### 5.2. Board configuration

In the **Tools** menu, select the following (per LilyGO's recommendation for the T-Display-S3 — adjust if your board is different):

| Setting | Value |
|---|---|
| Board | ESP32S3 Dev Module |
| USB CDC On Boot | **Enabled** (so you can see messages in Serial Monitor) |
| Flash Size | 16MB |
| Partition Scheme | 16M Flash (3MB APP/9.9MB FATFS) |
| **PSRAM** | **OPI PSRAM** (required — wrong value here will run you out of RAM) |
| Flash Mode | QIO 80MHz |
| CPU Frequency | 240MHz |

### 5.3. Upload

1. Open the `.ino` file, plug the USB-C cable into the board.
2. Select the correct port under **Tools → Port**.
3. Click the arrow **Upload** button.

If the port doesn't appear or upload fails: **hold BOOT**, plug the USB cable back in, release BOOT, then upload again.

The *"Multiple libraries were found for WiFi.h"* warning is not an error — ignore it.

---

## 6. First-Time WiFi Setup

On first boot the board doesn't know your WiFi, so it opens its own WiFi network for configuration.

1. The screen shows: **`Ket noi WiFi: ESP32_S3`**.
2. On your phone, open WiFi settings and connect to **`ESP32_S3`** (no password).
3. The configuration page opens automatically. If it doesn't, open a browser and go to `192.168.4.1`.
4. Click **Configure WiFi**, pick your home WiFi (choose the **2.4 GHz** network), and enter the password.
5. **IP server** field: **leave it empty** — the board will find your PC automatically. Only fill it in (e.g. `192.168.1.10`) when auto-discovery fails.
6. Click **Save**. The board reboots and connects to your WiFi.

**To reconfigure WiFi later:** hold the encoder, **power on (or press reset) while holding**, and keep holding for about 1.5 seconds until the screen shows *"Giu nut de cai dat WiFi..."* then switches to the config page.

If WiFi is lost for more than 60 seconds while running, the board will also re-open this config page.

---

## 7. First Boot

Every time you power on, the screen shows a step-by-step self-test:

```
[ OK ] Screen 320x170
[ OK ] Memory 8MB
[ OK ] Audio 16kHz
[ OK ] WiFi 192.168.18.9
[ OK ] Server 192.168.15.10
[ OK ] Ready - Nguyen Thoai
```

| Result | Meaning |
|---|---|
| All 5 checks green, ends with `Ready` | All good, proceed to the main screen |
| `[FAIL] Server` and ends with `Not Ready - Continue` | Server not reached. The board still runs and retries. Check the server is on |
| `[FAIL] Audio` | Audio module not found. You can still watch video but with no sound. Check the wiring |
| `[FAIL] Memory` | Wrong PSRAM config in step 5.2. **The board stops here** until the config is fixed |

When the connection succeeds, the server window shows:

```
[udp] ESP32-S3: 192.168.18.9 ...
[stream] ESP32-S3 kết nối: 192.168.18.9
```

If `deno`, `yt-dlp-ejs`, `psutil`, `qrcode` or `cookies.txt` is missing, the board shows a **"Thiếu file hỗ trợ"** (missing support files) screen first. Press any button to continue; the exact fix commands are printed in the server window and on the web page.

---

## 8. Usage

### 8.1. Rotary encoder and buttons

Terms used below: **click** = press and release. **long-press** = hold ~0.5 s. **very long press** = hold ~2 s. **hold + rotate** = press and hold the encoder while rotating.

**In menus**

| Action | Result |
|---|---|
| Rotate | Move up / down (in long lists, turning fast scrolls faster) |
| Click | Select. On a row with `< >`, enter edit mode: rotate to change the value, click again to finish |
| Long-press | On a video row: open its submenu. On other rows: select |
| Hold + rotate right | Home screen: down one row. `< >` rows: increase. Video rows: open submenu. Other rows: select |
| Hold + rotate left | Home screen: up one row. `< >` rows: decrease. Otherwise: go back |
| **BACK** button (GPIO 14) | Go back |
| **HOME** button (BOOT) | Go to the home screen |
| Very long press | Go to the home screen (stops playback unless music is playing in the background) |

**While watching video / listening to music**

| Action | Result |
|---|---|
| Rotate | Seek back / forward (radio: volume) |
| Hold + rotate | Previous / next item (radio: previous / next station) |
| Click | Open the "Đang phát" (Now playing) menu — playback pauses while it is open |
| Long-press | Pause / resume |
| **BACK** button | Volume +10% |
| **HOME** button | Volume −10% |
| Very long press | Stop and go home. Note that the first 0.5 s of the hold already toggles pause |

While something is loading, click the encoder or press BACK to cancel. If the screen is dimmed or off, the first press only wakes it up.

**Now playing menu:** continue, browse other songs while music keeps playing (music mode), volume, switch Video ↔ Music, previous video, restart from the beginning, repeat, shuffle, sleep timer, next video, favorite, channel videos, stop, home.

In music mode, "Về màn hình chính" keeps the music playing and adds a **"Đang phát"** item to the home screen to jump back.

### 8.2. Searching with the on-screen keyboard

Go to **Tìm kiếm** (Search) on the home screen:

- **Rotate**: move between keys, suggestions and the bottom buttons. **Click**: type the key.
- **Hold + rotate**: jump a whole row up / down.
- The strip above the keys shows **3 suggestions** (your recent searches, then live YouTube suggestions while you type). Click one to search it.
- The bottom row has 4 buttons: **Cách** (space), **Xóa** (delete), **Tìm** (search), **Hủy** (cancel). You can also **long-press the encoder** to search immediately, or press **BACK** to cancel.
- The keyboard has no accents — type without diacritics (e.g. `nhac tre`). YouTube still finds it fine.

Typing with the encoder is slow. For lots of searching use your phone (see 8.3), or pick from **Chủ đề** (Topics), which has 10 preset topics, or **Tìm gần đây** (recent searches).

### 8.3. Phone / PC control (recommended)

1. Connect your phone to the **same WiFi** as the PC.
2. On the board, open **Điều khiển web** (Web control). It shows a **QR code**, the address and a **4-digit PIN**. Scanning the QR code logs you in directly. You can also type the address from the server window (like `http://192.168.15.10:8080`) and enter the PIN.
3. Type a keyword or **paste a YouTube link** (video or playlist), click **Tìm**, then click **Phát**.

Wrong PIN 5 times locks that device for 5 minutes. The login lasts one year per browser. The PIN cannot be checked while the board is in screen-off standby: press the encoder to wake it first.

The page has tabs: **Kết quả** (results), **Hàng đợi** (queue, with reorder / remove), **Radio**, **Yêu thích** (favorites), **Đã xem** (history), **Ảnh** (photos). It also has pause, ±30 s seek, previous/next, stop, save, volume and brightness sliders, Video/Music mode and sleep timer. On a PC, `Alt+↑` / `Alt+↓` change the volume by 5%.

### 8.4. Home screen items

| Item | Purpose |
|---|---|
| Đang phát | Back to the music that is playing in the background (only shown then) |
| Tìm kiếm | Type keywords |
| Chủ đề | Quick search by suggested topic |
| Dành cho bạn | Recommendations based on your history and favorites (watch or save a few videos first) |
| Radio | Live radio stations |
| Yêu thích | Videos you've saved |
| Hàng đợi | Up next (kept after restart) |
| Đã xem | Recent history |
| Kết quả | Last search results |
| Tìm gần đây | Recent searches |
| Điều khiển web | QR code, address and PIN |
| Đồng hồ | Open the clock screen now |
| Tắt nguồn | Cancel / screen off (light sleep) / power off (deep sleep). Press the encoder to wake |
| Cài đặt | See 8.6 |

### 8.5. Clock screen, radio and photo frame

**Clock.** After 5 minutes with nothing playing and no button pressed, the board shows the clock screen (playback that is paused counts as idle and is stopped). Rotate to change page, click or press BACK to leave, HOME for the home screen.

| Page | Content |
|---|---|
| 1 | Time, date, lunar date and holidays, current weather |
| 2 | 6-day forecast |
| 3 | Month calendar with lunar dates (hold + rotate to change month) |
| 4 | PC stats: CPU, RAM, disk, network, CPU graph (needs `psutil`) |
| 5 | News headlines (hold + rotate for the next set; auto-rotates every 10 s) |
| 6 | Gold prices and Vietcombank exchange rates |
| 7 | Photo frame (hold + rotate for the next photo) |

Choose your city in **Cài đặt → Địa điểm thời tiết** (the default is the first one in the list, Tuyên Quang). The PC and photo pages keep the screen at full brightness.

**Radio.** Open **Radio**. The default VOV stations are written to `RADIO_data.json` next to `server.py` the first time. Edit it to add your own:

```
[
 {"name": "VOV Giao thông", "url": "https://example.com/stream.m3u8"}
]
```

Radio plays in music mode, shows "TRỰC TIẾP" (live), and reconnects automatically up to 3 times if the stream drops. If a station stops working, its link has probably changed.

**Photo frame.** On the web page open the **Ảnh** tab, choose a picture, drag it to position it, use the slider to zoom (or the "Vừa khung" / "Lấp đầy" buttons), check the preview (same ratio as the screen), then **Lưu vào khung ảnh**. Up to 100 photos are kept in the `Picture_data` folder. Change the interval in **Cài đặt → Đổi ảnh**.

### 8.6. Settings

| Item | Value |
|---|---|
| Địa điểm thời tiết | 34 provinces / cities |
| Độ sáng | 10% to 100% |
| Âm lượng | Mute, then 10% to 100% |
| Chế độ phát | **Video** (picture + sound) or **Nhạc** (sound only, album art, 44.1 kHz) |
| Chất lượng video | Low / Medium / High JPEG quality. High looks sharper but stutters on weak WiFi |
| Bước tua | 10 / 15 / 30 / 60 seconds |
| Tự phát video kế | On / Off |
| Phát bài liên quan | On / Off. When the list ends, keep playing related videos |
| Lặp lại | Off / One / All |
| Ngẫu nhiên | Shuffle on / off |
| Hẹn giờ tắt | Off / 15 / 30 / 60 minutes |
| Hiệu ứng nhạc | Spectrum bars on the music screen |
| Cân bằng âm lượng | Evens out loud and quiet videos |
| Tự giảm sáng | Off / 1 / 5 / 10 minutes (not while watching video) |
| Bỏ qua quảng cáo | Skip sponsor / self-promo / "like and subscribe" segments |
| Hiệu ứng | Menu transition animation |
| Đổi ảnh | Photo frame interval: off / 5 s / 10 s / 30 s / 1 min / 5 min |
| Mã PIN web | Random / fixed `1510` / off |
| Xóa lịch sử xem | Clears the history list |
| Thông tin | Shows current address and config |

Changing mode or quality takes effect on the next video. Favorites, history, queue, resume positions and settings are stored in `ESP32S3_data.json` next to `server.py`.

---

## 9. Troubleshooting

| Symptom | Common cause | Fix |
|---|---|---|
| Screen shows **"Khong thay server"** | Server not started, or different network | Start `server.py`. Make sure PC and board are on the same WiFi. Guest WiFi usually blocks device-to-device discovery — use the main WiFi |
| Still "server not found" after starting | Firewall blocking | Open Windows Defender Firewall and allow Python on private networks. Or run the commands below as Administrator |
| Server on but board connects to the wrong PC | Manually entered IP and PC IP changed | Reconfigure WiFi (section 6), **clear** the IP server field |
| **"Mat ket noi server"** | Server window was closed | Start `server.py` again; the board reconnects by itself |
| **"Không phát được"** error or YouTube asks to sign in | YouTube blocks anonymous access | Do section 10 (cookies) |
| Worked before, now suddenly all fail | YouTube changed its blocking, yt-dlp outdated | Run `pip install -U "yt-dlp[default]"` then restart the server |
| **"Không nghe được đài này"** | Station link changed | Fix the URL in `RADIO_data.json` |
| Picture but no sound | I2S wiring wrong, or volume is 0 | Check wiring in section 2. Press BACK a few times to raise volume. Check the Audio line at boot |
| Stuttering picture, choppy audio | Weak WiFi or overloaded | Place the board near the router, use Ethernet on the PC, set **Chất lượng video** to Low |
| Black screen after flashing | Wrong PSRAM config | Re-select **OPI PSRAM** (section 5.2) |
| Stuck on `[FAIL] Memory` | Same as above | Fix the PSRAM setting and flash again |
| Rotation direction reversed | A/B wires swapped | Swap CLK and DT wires |
| One encoder click skips two items | Different encoder type | Report it so the `ENC_STEPS` constant can be adjusted |
| Web page asks for a PIN | PIN protection is on | Open **Điều khiển web** on the board: the PIN is shown there. Or scan the QR code. Or set **Mã PIN web** to off |
| Web page says the device is in standby | Screen is off | Press the encoder, then log in again |
| Weather, news, gold or rates stay empty | No internet on the PC, or the source is down | Check the PC's internet; the board retries on its own |
| PC stats page says `Chưa cài psutil` | Library missing | `pip install psutil` and restart the server |
| No QR code on "Điều khiển web" | Library missing | `pip install qrcode` and restart the server |
| Server window says `THIẾU THƯ VIỆN BẮT BUỘC` | Required libraries missing | Re-run the command in section 3.3 |
| Server window says `THIẾU ffmpeg` | Not installed, or cmd not reopened | Do section 3.2, then open a new cmd |

Firewall open command (run cmd as Administrator):

```
netsh advfirewall firewall add rule name="ESP32S3 TCP" dir=in action=allow protocol=TCP localport=8080
netsh advfirewall firewall add rule name="ESP32S3 UDP" dir=in action=allow protocol=UDP localport=8081-8082
```

---

## 10. If YouTube Asks You to Sign In (cookies)

Some videos or some networks trigger YouTube's "confirm you're not a robot". Here's how to handle it:

1. On your PC browser, sign in to YouTube.
2. Install the **"Get cookies.txt LOCALLY"** extension (Chrome or Edge).
3. Open youtube.com, click the extension, and click **Export** to download a `cookies.txt` file.
4. Place `cookies.txt` **next to `server.py`**, then restart the server.

Alternatively, set `COOKIES_BROWSER = "chrome"` (or `"edge"`, `"firefox"`) near the top of `server.py` to read cookies straight from that browser.

Never share `cookies.txt` — it contains your login session.

---

## 11. Technical Info

| Port | Protocol | Purpose |
|---|---|---|
| 8080 | TCP | Web control page and board channel (UI, audio, control) |
| 8081 | UDP | Server "beacon" for automatic discovery |
| 8082 | UDP | Video transmission |

External services used by the server: YouTube (`yt-dlp`, thumbnails, suggestions), SponsorBlock, Open-Meteo (weather), Tuổi Trẻ / Thanh Niên / Dân trí RSS (news), vang.today (gold), Vietcombank (FX).

```
Server folder
├── server.py
├── cookies.txt          (optional)
├── run.bat              (optional)
├── ESP32S3_data.json    (auto-generated: favorites, history, queue, settings)
├── RADIO_data.json      (auto-generated: radio station list)
└── Picture_data/        (auto-generated: photo frame pictures)
```

<div align="center">

**Made by Thoai for the ESP32 community**

</div>

---

<br>
<br>

<a id="vietnamese"></a>

# ESP32-S3 1.9" Song Song 8-Bit — Nguyễn Thoại

🌐 [English](#english) · **Tiếng Việt**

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
- ESP32-S3 + màn hình 1.9" song song 8-bit
- Mạch buck converter (thay thế linear regulator), hiệu suất ~90% so với ~60% của LDO
- Footprint cho rotary encoder, MAX98357A, header loa
- Đầu vào USB-C 5V, 2 lớp, sạc 1A
- Đọc điện áp pin trên GPIO 4 (hiển thị % pin hoặc "USB" trên màn hình)

> ⚠️ **File thiết kế PCB (schematic, gerber, BOM) không phải mã nguồn mở.**
> Lý do: layout buck converter rất nhạy cảm với EMI và phụ thuộc vào
> linh kiện cụ thể — công bố nó có nguy cơ khiến người khác copy một layout kém
> và gặp phải lỗi khó debug. Nếu bạn muốn dùng board này, bạn có thể:
> - Mua board có sẵn (T-Display-S3) và đấu dây theo mục 2, hoặc
> - Liên hệ tác giả nếu bạn muốn đặt board.

## ✨ Tính năng

- Xem YouTube ở 320×170 (tìm kiếm, hoặc dán link video / playlist), hoặc **chế độ nhạc**: chỉ âm thanh với ảnh bìa album và visualizer 8 thanh phổ.
- **Radio trực tiếp** (mặc định là các đài VOV, có thể chỉnh sửa trong `RADIO_data.json`).
- Yêu thích, hàng đợi, lịch sử, gợi ý "Dành cho bạn", trang kênh, tiếp tục phát từ chỗ đã dừng (video dài hơn 5 phút).
- Lặp lại, xáo trộn, hẹn giờ tắt, cân bằng âm lượng, tự động bỏ qua các đoạn tài trợ/quảng cáo (SponsorBlock).
- **Màn hình đồng hồ** khi không hoạt động với 7 trang: đồng hồ + lịch âm, thời tiết 6 ngày, lịch tháng, thông số PC, tin tức, giá vàng & tỷ giá, khung ảnh.
- Trang điều khiển web từ điện thoại hoặc PC, bảo vệ bằng mã PIN (mã QR trên board để đăng nhập một lần quét).
- Tự động giảm độ sáng, chế độ chờ / tắt nguồn, chỉ báo pin.

## 🔧 Cách hoạt động (Tổng quan)

- Server sử dụng `yt-dlp` để lấy URL luồng stream, và `ffmpeg` để chuyển mã sang MJPEG 320×170.
- Mỗi khung hình JPEG được chia thành các gói UDP 1200 byte và gửi đến board.
- Board lắp ghép lại, giải mã JPEG bằng phần mềm (JPEGDEC), và đẩy lên màn hình LCD song song 8-bit.
- Âm thanh PCM (16 kHz cho video, 44.1 kHz cho nhạc và radio) truyền qua kênh TCP cùng với các thông điệp UI và điều khiển, và được đệm vào bộ đệm vòng 1.5 MB.
- **Đồng bộ A/V**: board theo dõi vị trí DMA âm thanh thực tế để tính PTS video — không có đồng hồ chung, nên không bị trôi.
- UI (menu, HUD, các trang đồng hồ) được render sẵn trên server và gửi qua cùng kênh TCP: màn hình tĩnh dưới dạng RLE 16-bit lossless, màn hình nhạc (và các khung chuyển tiếp menu, nếu bật `ANIM_JPEG`) dưới dạng JPEG nhỏ.

## 1. Yêu cầu

**Phần cứng**

| Linh kiện | Ghi chú |
|---|---|
| Board ESP32-S3 với màn hình 1.9" song song 8-bit (LilyGO T-Display-S3 dùng được) | Phải có PSRAM (phiên bản 8 MB) |
| Rotary encoder có nút nhấn | Loại 5 chân, ví dụ KY-040 |
| Module khuếch đại âm thanh I2S + loa | Ví dụ MAX98357A |
| Cáp USB-C có dây dữ liệu | Cáp chỉ sạc sẽ không nạp được code |

**Phần mềm (trên PC Windows 10/11)**

- Python 3.10 trở lên
- ffmpeg
- deno
- Arduino IDE

macOS và Linux cũng nên hoạt động (`brew install ffmpeg deno` / `sudo apt install ffmpeg`), nhưng Windows là nền tảng đã được kiểm thử.

**Mạng:** PC và board phải cùng một **WiFi 2.4 GHz** (ESP32 không thấy được WiFi 5 GHz). PC cũng cần có internet (YouTube, thời tiết, tin tức, tỷ giá, SponsorBlock).

---

## 2. Đấu dây

Nếu bạn dùng T-Display-S3, màn hình và hai nút onboard đã được đấu sẵn — không cần làm gì. Bạn chỉ cần đấu **rotary encoder** và **module âm thanh**:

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

Nút onboard: **BOOT (GPIO 0)** dùng làm HOME, **GPIO 14** làm BACK.

Nếu chiều xoay bị ngược (xoay phải làm con trỏ đi lên), hãy đổi dây CLK và DT.

---

## 3. Cài đặt phần mềm trên PC

### 3.1. Python

1. Truy cập https://www.python.org/downloads/ và cài phiên bản mới nhất.
2. **Bạn phải** tick **"Add python.exe to PATH"** ở màn hình đầu tiên của trình cài đặt.
3. Kiểm tra: nhấn phím Windows, gõ `cmd`, nhấn Enter, sau đó chạy `python --version`. Có số phiên bản là tốt.

### 3.2. ffmpeg và deno

Mở `cmd` và chạy:

```
winget install Gyan.FFmpeg
winget install DenoLand.Deno
```

**Đóng và mở lại cửa sổ cmd** để hệ thống nhận các lệnh mới. Kiểm tra bằng `ffmpeg -version` và `deno --version`.

### 3.3. Thư viện Python

```
pip install -U "yt-dlp[default]" pillow numpy psutil qrcode
```

`yt-dlp[default]`, `pillow` và `numpy` là bắt buộc. `psutil` (trang thông số PC) và `qrcode` (mã QR trên màn hình "Điều khiển web") là tùy chọn: nếu không có, server vẫn chạy, nhưng board và trang web sẽ hiển thị cảnh báo "thiếu file hỗ trợ" kèm lệnh chính xác để khắc phục.

---

## 4. Chạy Server

1. Tạo một thư mục, ví dụ `C:\Main`, và đặt **`server.py`** vào đó.
2. Mở thư mục, nhấn vào thanh địa chỉ, gõ `cmd`, nhấn Enter.
3. Chạy:

```
python server.py
```

Khi bạn thấy một dòng như thế này, server đang chạy:

```
Server: http://192.168.15.10:8080
```

Lần đầu chạy Windows sẽ hiện hộp thoại **Firewall**: tick **Private networks** và nhấn **Allow access**. Nếu bạn lỡ nhấn Cancel, xem mục 9.

**Khởi chạy nhanh lần sau:** tạo file `run.bat` trong cùng thư mục với nội dung bên dưới, sau đó nhấp đúp vào nó.

```
@echo off
chcp 65001 >nul
cd /d %~dp0
python server.py
pause
```

Giữ cửa sổ này mở trong khi xem. Đóng nó (hoặc nhấn `Ctrl+C`) sẽ dừng server.

---

## 5. Nạp code cho Board (Arduino IDE)

### 5.1. Cài đặt thư viện

1. Cài Arduino IDE 2.x từ https://www.arduino.cc/en/software
2. Vào **File → Preferences** và dán vào *Additional boards manager URLs*:
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
3. Vào **Tools → Board → Boards Manager**, tìm **esp32** (của Espressif Systems), và cài phiên bản **3.x**. Code sử dụng API âm thanh I2S mới — **2.x sẽ lỗi**.
4. Vào **Sketch → Include Library → Manage Libraries**, tìm và cài:
   - **LovyanGFX**
   - **JPEGDEC** (của Larry Bank)
   - **WiFiManager** (của tzapu)

### 5.2. Cấu hình board

Trong menu **Tools**, chọn các mục sau (theo khuyến nghị của LilyGO cho T-Display-S3 — điều chỉnh nếu board của bạn khác):

| Cài đặt | Giá trị |
|---|---|
| Board | ESP32S3 Dev Module |
| USB CDC On Boot | **Enabled** (để bạn thấy thông báo trong Serial Monitor) |
| Flash Size | 16MB |
| Partition Scheme | 16M Flash (3MB APP/9.9MB FATFS) |
| **PSRAM** | **OPI PSRAM** (bắt buộc — giá trị sai ở đây sẽ làm bạn hết RAM) |
| Flash Mode | QIO 80MHz |
| CPU Frequency | 240MHz |

### 5.3. Nạp code

1. Mở file `.ino`, cắm cáp USB-C vào board.
2. Chọn đúng cổng trong **Tools → Port**.
3. Nhấn nút **Upload** (mũi tên).

Nếu cổng không xuất hiện hoặc nạp thất bại: **giữ BOOT**, cắm lại cáp USB, thả BOOT, sau đó nạp lại.

Cảnh báo *"Multiple libraries were found for WiFi.h"* không phải lỗi — bỏ qua.

---

## 6. Thiết lập WiFi lần đầu

Lần khởi động đầu tiên board chưa biết WiFi của bạn, nên nó mở một mạng WiFi riêng để cấu hình.

1. Màn hình hiển thị: **`Ket noi WiFi: ESP32_S3`**.
2. Trên điện thoại, mở cài đặt WiFi và kết nối với **`ESP32_S3`** (không mật khẩu).
3. Trang cấu hình sẽ tự mở. Nếu không, mở trình duyệt và truy cập `192.168.4.1`.
4. Nhấn **Configure WiFi**, chọn WiFi nhà bạn (chọn mạng **2.4 GHz**), và nhập mật khẩu.
5. Trường **IP server**: **để trống** — board sẽ tự tìm PC của bạn. Chỉ điền vào (ví dụ `192.168.1.10`) khi tự động tìm không được.
6. Nhấn **Save**. Board khởi động lại và kết nối với WiFi của bạn.

**Để cấu hình lại WiFi sau này:** giữ encoder, **bật nguồn (hoặc nhấn reset) trong khi giữ**, và tiếp tục giữ khoảng 1.5 giây cho đến khi màn hình hiển thị *"Giu nut de cai dat WiFi..."* rồi chuyển sang trang cấu hình.

Nếu mất WiFi hơn 60 giây trong khi đang chạy, board cũng sẽ mở lại trang cấu hình này.

---

## 7. Khởi động lần đầu

Mỗi lần bật nguồn, màn hình hiển thị tự kiểm tra từng bước:

```
[ OK ] Screen 320x170
[ OK ] Memory 8MB
[ OK ] Audio 16kHz
[ OK ] WiFi 192.168.18.9
[ OK ] Server 192.168.15.10
[ OK ] Ready - Nguyen Thoai
```

| Kết quả | Ý nghĩa |
|---|---|
| Cả 5 kiểm tra xanh, kết thúc bằng `Ready` | Tất cả tốt, tiếp tục đến màn hình chính |
| `[FAIL] Server` và kết thúc bằng `Not Ready - Continue` | Không kết nối được server. Board vẫn chạy và thử lại. Kiểm tra server đã bật chưa |
| `[FAIL] Audio` | Không tìm thấy module âm thanh. Bạn vẫn xem video được nhưng không có tiếng. Kiểm tra dây nối |
| `[FAIL] Memory` | Cấu hình PSRAM sai ở mục 5.2. **Board dừng ở đây** cho đến khi sửa cấu hình |

Khi kết nối thành công, cửa sổ server hiển thị:

```
[udp] ESP32-S3: 192.168.18.9 ...
[stream] ESP32-S3 kết nối: 192.168.18.9
```

Nếu thiếu `deno`, `yt-dlp-ejs`, `psutil`, `qrcode` hoặc `cookies.txt`, board sẽ hiển thị màn hình **"Thiếu file hỗ trợ"** trước. Nhấn bất kỳ nút nào để tiếp tục; các lệnh khắc phục chính xác được in trong cửa sổ server và trên trang web.

---

## 8. Sử dụng

### 8.1. Rotary encoder và các nút

Các thuật ngữ dùng bên dưới: **nhấn** = nhấn và thả. **nhấn giữ** = giữ ~0.5 giây. **nhấn rất lâu** = giữ ~2 giây. **giữ + xoay** = nhấn và giữ encoder trong khi xoay.

**Trong menu**

| Thao tác | Kết quả |
|---|---|
| Xoay | Di chuyển lên / xuống (trong danh sách dài, xoay nhanh sẽ cuộn nhanh hơn) |
| Nhấn | Chọn. Trên hàng có `< >`, vào chế độ chỉnh sửa: xoay để thay đổi giá trị, nhấn lại để hoàn tất |
| Nhấn giữ | Trên hàng video: mở menu con. Trên các hàng khác: chọn |
| Giữ + xoay phải | Màn hình chính: xuống một hàng. Hàng `< >`: tăng. Hàng video: mở menu con. Các hàng khác: chọn |
| Giữ + xoay trái | Màn hình chính: lên một hàng. Hàng `< >`: giảm. Còn lại: quay lại |
| Nút **BACK** (GPIO 14) | Quay lại |
| Nút **HOME** (BOOT) | Về màn hình chính |
| Nhấn rất lâu | Về màn hình chính (dừng phát trừ khi nhạc đang phát nền) |

**Trong khi xem video / nghe nhạc**

| Thao tác | Kết quả |
|---|---|
| Xoay | Tua lại / tua tới (radio: âm lượng) |
| Giữ + xoay | Mục trước / mục tiếp theo (radio: đài trước / đài sau) |
| Nhấn | Mở menu "Đang phát" — phát tạm dừng trong khi menu mở |
| Nhấn giữ | Tạm dừng / tiếp tục |
| Nút **BACK** | Âm lượng +10% |
| Nút **HOME** | Âm lượng −10% |
| Nhấn rất lâu | Dừng và về nhà. Lưu ý 0.5 giây đầu của thao tác giữ đã bật/tắt tạm dừng |

Trong khi đang tải, nhấn encoder hoặc nhấn BACK để hủy. Nếu màn hình đã mờ hoặc tắt, lần nhấn đầu tiên chỉ đánh thức nó.

**Menu Đang phát:** tiếp tục, duyệt bài khác trong khi nhạc vẫn phát (chế độ nhạc), âm lượng, chuyển Video ↔ Nhạc, video trước, phát lại từ đầu, lặp lại, xáo trộn, hẹn giờ tắt, video tiếp theo, yêu thích, video của kênh, dừng, về nhà.

Trong chế độ nhạc, "Về màn hình chính" giữ nhạc tiếp tục phát và thêm mục **"Đang phát"** vào màn hình chính để quay lại.

### 8.2. Tìm kiếm với bàn phím trên màn hình

Vào **Tìm kiếm** trên màn hình chính:

- **Xoay**: di chuyển giữa các phím, gợi ý và các nút dưới cùng. **Nhấn**: gõ phím.
- **Giữ + xoay**: nhảy cả một hàng lên / xuống.
- Dải phía trên các phím hiển thị **3 gợi ý** (tìm kiếm gần đây của bạn, sau đó là gợi ý trực tiếp từ YouTube khi bạn gõ). Nhấn một gợi ý để tìm kiếm.
- Hàng dưới cùng có 4 nút: **Cách** (dấu cách), **Xóa** (xóa), **Tìm** (tìm kiếm), **Hủy** (hủy). Bạn cũng có thể **nhấn giữ encoder** để tìm kiếm ngay, hoặc nhấn **BACK** để hủy.
- Bàn phím không có dấu — gõ không dấu (ví dụ `nhac tre`). YouTube vẫn tìm được.

Gõ bằng encoder rất chậm. Để tìm kiếm nhiều, hãy dùng điện thoại (xem 8.3), hoặc chọn từ **Chủ đề**, có 10 chủ đề đặt sẵn, hoặc **Tìm gần đây** (tìm kiếm gần đây).

### 8.3. Điều khiển bằng điện thoại / PC (khuyến nghị)

1. Kết nối điện thoại với **cùng WiFi** như PC.
2. Trên board, mở **Điều khiển web**. Nó hiển thị **mã QR**, địa chỉ và **mã PIN 4 chữ số**. Quét mã QR để đăng nhập trực tiếp. Bạn cũng có thể gõ địa chỉ từ cửa sổ server (như `http://192.168.15.10:8080`) và nhập PIN.
3. Gõ từ khóa hoặc **dán link YouTube** (video hoặc playlist), nhấn **Tìm**, sau đó nhấn **Phát**.

Nhập sai PIN 5 lần sẽ khóa thiết bị đó trong 5 phút. Đăng nhập có hiệu lực một năm mỗi trình duyệt. Không thể kiểm tra PIN khi board ở chế độ chờ tắt màn hình: nhấn encoder để đánh thức trước.

Trang có các tab: **Kết quả**, **Hàng đợi** (có sắp xếp lại / xóa), **Radio**, **Yêu thích**, **Đã xem**, **Ảnh**. Nó cũng có tạm dừng, tua ±30 giây, trước/sau, dừng, lưu, thanh trượt âm lượng và độ sáng, chế độ Video/Nhạc và hẹn giờ tắt. Trên PC, `Alt+↑` / `Alt+↓` thay đổi âm lượng 5%.

### 8.4. Các mục trên màn hình chính

| Mục | Mục đích |
|---|---|
| Đang phát | Quay lại nhạc đang phát nền (chỉ hiển thị khi đó) |
| Tìm kiếm | Gõ từ khóa |
| Chủ đề | Tìm kiếm nhanh theo chủ đề gợi ý |
| Dành cho bạn | Gợi ý dựa trên lịch sử và yêu thích của bạn (xem hoặc lưu vài video trước) |
| Radio | Các đài radio trực tiếp |
| Yêu thích | Video bạn đã lưu |
| Hàng đợi | Tiếp theo (giữ lại sau khi khởi động lại) |
| Đã xem | Lịch sử gần đây |
| Kết quả | Kết quả tìm kiếm lần cuối |
| Tìm gần đây | Tìm kiếm gần đây |
| Điều khiển web | Mã QR, địa chỉ và PIN |
| Đồng hồ | Mở màn hình đồng hồ ngay |
| Tắt nguồn | Hủy / tắt màn hình (ngủ nhẹ) / tắt nguồn (ngủ sâu). Nhấn encoder để đánh thức |
| Cài đặt | Xem 8.6 |

### 8.5. Màn hình đồng hồ, radio và khung ảnh

**Đồng hồ.** Sau 5 phút không phát gì và không nhấn nút, board hiển thị màn hình đồng hồ (phát đang tạm dừng được tính là không hoạt động và bị dừng). Xoay để đổi trang, nhấn hoặc nhấn BACK để rời, HOME về màn hình chính.

| Trang | Nội dung |
|---|---|
| 1 | Giờ, ngày, ngày âm lịch và ngày lễ, thời tiết hiện tại |
| 2 | Dự báo 6 ngày |
| 3 | Lịch tháng với ngày âm lịch (giữ + xoay để đổi tháng) |
| 4 | Thông số PC: CPU, RAM, ổ đĩa, mạng, đồ thị CPU (cần `psutil`) |
| 5 | Tiêu đề tin tức (giữ + xoay để xem bộ tiếp theo; tự xoay mỗi 10 giây) |
| 6 | Giá vàng và tỷ giá Vietcombank |
| 7 | Khung ảnh (giữ + xoay để xem ảnh tiếp theo) |

Chọn thành phố của bạn trong **Cài đặt → Địa điểm thời tiết** (mặc định là mục đầu tiên trong danh sách, Tuyên Quang). Trang PC và ảnh giữ màn hình ở độ sáng tối đa.

**Radio.** Mở **Radio**. Các đài VOV mặc định được ghi vào `RADIO_data.json` cạnh `server.py` lần đầu. Chỉnh sửa để thêm đài của bạn:

```
[
 {"name": "VOV Giao thông", "url": "https://example.com/stream.m3u8"}
]
```

Radio phát ở chế độ nhạc, hiển thị "TRỰC TIẾP", và tự động kết nối lại tối đa 3 lần nếu luồng bị ngắt. Nếu một đài ngừng hoạt động, link của nó có thể đã thay đổi.

**Khung ảnh.** Trên trang web mở tab **Ảnh**, chọn một ảnh, kéo để đặt vị trí, dùng thanh trượt để phóng to (hoặc nút "Vừa khung" / "Lấp đầy"), kiểm tra bản xem trước (cùng tỷ lệ với màn hình), sau đó **Lưu vào khung ảnh**. Tối đa 100 ảnh được giữ trong thư mục `Picture_data`. Thay đổi khoảng thời gian trong **Cài đặt → Đổi ảnh**.

### 8.6. Cài đặt

| Mục | Giá trị |
|---|---|
| Địa điểm thời tiết | 34 tỉnh / thành phố |
| Độ sáng | 10% đến 100% |
| Âm lượng | Tắt tiếng, sau đó 10% đến 100% |
| Chế độ phát | **Video** (hình + tiếng) hoặc **Nhạc** (chỉ tiếng, ảnh bìa album, 44.1 kHz) |
| Chất lượng video | Chất lượng JPEG Thấp / Trung bình / Cao. Cao trông sắc nét hơn nhưng bị giật trên WiFi yếu |
| Bước tua | 10 / 15 / 30 / 60 giây |
| Tự phát video kế | Bật / Tắt |
| Phát bài liên quan | Bật / Tắt. Khi danh sách kết thúc, tiếp tục phát video liên quan |
| Lặp lại | Tắt / Một / Tất cả |
| Ngẫu nhiên | Xáo trộn bật / tắt |
| Hẹn giờ tắt | Tắt / 15 / 30 / 60 phút |
| Hiệu ứng nhạc | Thanh phổ trên màn hình nhạc |
| Cân bằng âm lượng | Làm đều video to và nhỏ |
| Tự giảm sáng | Tắt / 1 / 5 / 10 phút (không giảm khi đang xem video) |
| Bỏ qua quảng cáo | Bỏ qua các đoạn tài trợ / tự quảng cáo / "like và subscribe" |
| Hiệu ứng | Hoạt ảnh chuyển tiếp menu |
| Đổi ảnh | Khoảng thời gian khung ảnh: tắt / 5 giây / 10 giây / 30 giây / 1 phút / 5 phút |
| Mã PIN web | Ngẫu nhiên / cố định `1510` / tắt |
| Xóa lịch sử xem | Xóa danh sách lịch sử |
| Thông tin | Hiển thị địa chỉ và cấu hình hiện tại |

Thay đổi chế độ hoặc chất lượng có hiệu lực ở video tiếp theo. Yêu thích, lịch sử, hàng đợi, vị trí tiếp tục và cài đặt được lưu trong `ESP32S3_data.json` cạnh `server.py`.

---

## 9. Khắc phục sự cố

| Triệu chứng | Nguyên nhân thường gặp | Cách khắc phục |
|---|---|---|
| Màn hình hiển thị **"Khong thay server"** | Server chưa chạy, hoặc khác mạng | Chạy `server.py`. Đảm bảo PC và board cùng WiFi. WiFi khách thường chặn tìm kiếm thiết bị-tới-thiết bị — dùng WiFi chính |
| Vẫn "không thấy server" sau khi khởi động | Firewall chặn | Mở Windows Defender Firewall và cho phép Python trên mạng riêng. Hoặc chạy các lệnh bên dưới với quyền Administrator |
| Server bật nhưng board kết nối nhầm PC | IP nhập thủ công và IP PC đã thay đổi | Cấu hình lại WiFi (mục 6), **xóa** trường IP server |
| **"Mat ket noi server"** | Cửa sổ server đã bị đóng | Chạy lại `server.py`; board tự kết nối lại |
| Lỗi **"Không phát được"** hoặc YouTube yêu cầu đăng nhập | YouTube chặn truy cập ẩn danh | Làm mục 10 (cookies) |
| Trước đây hoạt động, giờ đột nhiên tất cả lỗi | YouTube đã thay đổi cách chặn, yt-dlp lỗi thời | Chạy `pip install -U "yt-dlp[default]"` rồi khởi động lại server |
| **"Không nghe được đài này"** | Link đài đã thay đổi | Sửa URL trong `RADIO_data.json` |
| Có hình nhưng không có tiếng | Đấu dây I2S sai, hoặc âm lượng bằng 0 | Kiểm tra dây nối ở mục 2. Nhấn BACK vài lần để tăng âm lượng. Kiểm tra dòng Audio lúc khởi động |
| Hình bị giật, tiếng bị ngắt | WiFi yếu hoặc quá tải | Đặt board gần router, dùng Ethernet trên PC, đặt **Chất lượng video** thành Thấp |
| Màn hình đen sau khi nạp code | Cấu hình PSRAM sai | Chọn lại **OPI PSRAM** (mục 5.2) |
| Kẹt ở `[FAIL] Memory` | Như trên | Sửa cài đặt PSRAM và nạp lại |
| Chiều xoay bị ngược | Dây A/B bị đổi | Đổi dây CLK và DT |
| Một lần nhấn encoder bỏ qua hai mục | Loại encoder khác | Báo lại để điều chỉnh hằng số `ENC_STEPS` |
| Trang web yêu cầu PIN | Bảo vệ PIN đang bật | Mở **Điều khiển web** trên board: PIN hiển thị ở đó. Hoặc quét mã QR. Hoặc đặt **Mã PIN web** thành tắt |
| Trang web báo thiết bị đang ở chế độ chờ | Màn hình đang tắt | Nhấn encoder, sau đó đăng nhập lại |
| Thời tiết, tin tức, vàng hoặc tỷ giá trống | PC không có internet, hoặc nguồn bị lỗi | Kiểm tra internet của PC; board tự thử lại |
| Trang thông số PC báo `Chưa cài psutil` | Thiếu thư viện | `pip install psutil` và khởi động lại server |
| Không có mã QR trên "Điều khiển web" | Thiếu thư viện | `pip install qrcode` và khởi động lại server |
| Cửa sổ server báo `THIẾU THƯ VIỆN BẮT BUỘC` | Thiếu thư viện bắt buộc | Chạy lại lệnh ở mục 3.3 |
| Cửa sổ server báo `THIẾU ffmpeg` | Chưa cài, hoặc chưa mở lại cmd | Làm mục 3.2, sau đó mở cmd mới |

Lệnh mở firewall (chạy cmd với quyền Administrator):

```
netsh advfirewall firewall add rule name="ESP32S3 TCP" dir=in action=allow protocol=TCP localport=8080
netsh advfirewall firewall add rule name="ESP32S3 UDP" dir=in action=allow protocol=UDP localport=8081-8082
```

---

## 10. Nếu YouTube yêu cầu đăng nhập (cookies)

Một số video hoặc một số mạng kích hoạt "xác nhận bạn không phải robot" của YouTube. Đây là cách xử lý:

1. Trên trình duyệt PC, đăng nhập YouTube.
2. Cài extension **"Get cookies.txt LOCALLY"** (Chrome hoặc Edge).
3. Mở youtube.com, nhấn vào extension, và nhấn **Export** để tải file `cookies.txt`.
4. Đặt `cookies.txt` **cạnh `server.py`**, sau đó khởi động lại server.

Ngoài ra, đặt `COOKIES_BROWSER = "chrome"` (hoặc `"edge"`, `"firefox"`) ở đầu `server.py` để đọc cookies trực tiếp từ trình duyệt đó.

Không bao giờ chia sẻ `cookies.txt` — nó chứa phiên đăng nhập của bạn.

---

## 11. Thông tin kỹ thuật

| Cổng | Giao thức | Mục đích |
|---|---|---|
| 8080 | TCP | Trang điều khiển web và kênh board (UI, âm thanh, điều khiển) |
| 8081 | UDP | "Beacon" của server để tự động tìm kiếm |
| 8082 | UDP | Truyền video |

Các dịch vụ bên ngoài được server sử dụng: YouTube (`yt-dlp`, thumbnail, gợi ý), SponsorBlock, Open-Meteo (thời tiết), RSS Tuổi Trẻ / Thanh Niên / Dân trí (tin tức), vang.today (vàng), Vietcombank (tỷ giá).

```
Thư mục server
├── server.py
├── cookies.txt          (tùy chọn)
├── run.bat              (tùy chọn)
├── ESP32S3_data.json    (tự tạo: yêu thích, lịch sử, hàng đợi, cài đặt)
├── RADIO_data.json      (tự tạo: danh sách đài radio)
└── Picture_data/        (tự tạo: ảnh khung ảnh)
```

<div align="center">

**Được làm bởi Thoại cho cộng đồng ESP32**

</div>
