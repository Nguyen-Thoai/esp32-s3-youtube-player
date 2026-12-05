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
| <img width="1627" height="929" alt="PCB 3D render - front" src="https://github.com/user-attachments/assets/cf018ec7-f3f7-4ff2-8ce1-af0ce0d6f895" /> | <img width="1627" height="929" alt="PCB 3D render - back" src="https://github.com/user-attachments/assets/648cd7cc-51d7-4447-b1b2-0861efc3335c" /> |

**PCB Real View**
| Assembled | Pinout |
|:-:|:-:|
| <img width="2560" height="1441" alt="PCB real - assembled" src="https://github.com/user-attachments/assets/2bbfa510-dbc7-4612-8af0-c33b9bfb2ff4" /> | <img width="2560" height="1514" alt="PCB 2D - pinout" src="https://github.com/user-attachments/assets/77fb7926-3bd4-41be-abdf-df7c89b96093" /> |

**Specs:**
- ESP32-S3 + 1.9" 8-bit parallel display
- Buck converter (replaces linear regulator), ~90% efficiency vs ~60% for LDO
- Footprints for rotary encoder, MAX98357A, speaker header
- USB-C 5V input, 2-layer, 1A charger

> ⚠️ **PCB design files (schematic, gerber, BOM) are not open-source.**
> Reason: buck converter layout is very sensitive to EMI and depends on
> specific components — publishing it risks others copying a bad layout
> and ending up with hard-to-debug failures. If you want to use this board, you can:
> - Buy an off-the-shelf board (T-Display-S3) and wire it per section 2, or
> - Contact me if you want to order a board.

## 🔧 How It Works (Overview)

- The server uses `yt-dlp` to fetch stream URLs, and `ffmpeg` to transcode to MJPEG 320×170.
- Each JPEG frame is split into 1200-byte UDP packets and sent to the board.
- The board reassembles them, decodes JPEG in software (JPEGDEC), and pushes to the 8-bit parallel LCD.
- Audio PCM 16 kHz travels over a separate TCP channel and is buffered into a 1.5 MB ring buffer.
- **A/V sync**: the board tracks the actual DMA audio position to compute the video PTS — no shared clock, so no drift.
- UI (menus, HUD) is pre-rendered on the server as 16-bit RLE and sent over the same TCP channel.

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

**Network:** the PC and the board must be on the **same 2.4 GHz WiFi** (ESP32 cannot see 5 GHz WiFi).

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
pip install -U "yt-dlp[default]" pillow numpy
```

---

## 4. Running the Server

1. Create a folder, e.g. `C:\TDisplay`, and put **`server.py`** in it.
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

Keep this window open while watching. Closing it stops the server.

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
[ OK ] Ready
```

| Result | Meaning |
|---|---|
| All 5 lines green, ends with `Ready` | All good, proceed to the main screen |
| `[FAIL] Server` and ends with `Not Ready - Continue` | Server not reached. The board still runs and retries. Check the server is on |
| `[FAIL] Audio` | Audio module not found. You can still watch video but with no sound. Check the wiring |
| `[FAIL] Memory` | Wrong PSRAM config in step 5.2 |

When the connection succeeds, the server window shows:

```
[udp] T-Display: 192.168.18.9 ...
[stream] T-Display kết nối: 192.168.18.9
```

---

## 8. Usage

### 8.1. Rotary encoder and buttons

Terms used below: **click** = press and release. **long-press** = hold ~0.5 s. **very long press** = hold ~2 s. **hold + rotate** = press and hold the encoder while rotating.

| Action | In menus | While watching / listening |
|---|---|---|
| Rotate | Up / down | Seek back / seek forward |
| Click encoder | Select. Items marked `< >` increase their value | Open the "Now playing" menu (auto-pauses) |
| Long-press encoder | Open the video submenu (Play now, Add to queue, Favorite) | Pause / resume |
| Hold + rotate right | Home screen: move down one row. `< >` items: increase. Video: open submenu | Seek forward |
| Hold + rotate left | Home screen: move up one row. `< >` items: decrease. Other items: go back | Seek backward |
| **BACK** button (GPIO 14) | Go back | **Volume +10%** |
| **HOME** button (BOOT) or very long press of encoder | Return to home screen | **Volume −10%** |

While a video is loading, click the encoder or BACK to cancel.

### 8.2. Searching with the on-screen keyboard

Go to **Search** on the home screen:

- **Rotate**: move between keys. **Click**: type that key.
- **Hold + rotate**: jump quickly between keyboard rows.
- The bottom row has 4 buttons: **Space**, **Delete**, **Search**, **Cancel**. Or **long-press the encoder** to search immediately.
- The keyboard has no accents — type without diacritics (e.g. `nhac tre`). YouTube still finds it fine.

Typing with the encoder is slow. If you need to search a lot, use your phone (see 8.3), or pick from **Topics** which has preset suggestions.

### 8.3. Phone control (recommended)

1. Connect your phone to the **same WiFi** as the PC.
2. Open a browser and go to the address printed in the server window (like `http://192.168.15.10:8080`). The address is also shown on the board under **Web control**.
3. Type a keyword or **paste a YouTube link**, click **Search**, then click **Play**.

The page has everything: search, play, add to queue, save favorites, view history, pause, seek, next/previous, volume and brightness control.

### 8.4. Home screen items

| Item | Purpose |
|---|---|
| Search | Type keywords |
| Topics | Quick search by suggested topic |
| Favorites | Videos you've saved |
| Queue | Up next |
| History | Recent watches |
| Results | Last search results |
| Settings | See below |
| Web control | Show the web control address |

### 8.5. Settings

| Item | Value |
|---|---|
| Brightness | 10% to 100% |
| Volume | 10% to 100% |
| Play mode | **Video** (picture + sound) or **Music** (sound only, with album art, higher audio quality) |
| Video quality | Low / Medium / High. High looks better but stutters on weak WiFi |
| Seek step | 10 / 15 / 30 / 60 seconds |
| Auto-play next | On / Off |
| Clear history | Clears the History list |
| Info | Shows current address and config |

Changing mode or quality takes effect on the next video. Favorites, history, and settings are stored in `tdisplay_data.json` next to `server.py`.

---

## 9. Troubleshooting

| Symptom | Common cause | Fix |
|---|---|---|
| Screen shows **"Khong thay server"** | Server not started, or different network | Start `server.py`. Make sure PC and board are on the same WiFi. Guest WiFi usually blocks device-to-device discovery — use the main WiFi |
| Still "server not found" after starting | Firewall blocking | Open Windows Defender Firewall and allow Python on private networks. Or run the commands below as Administrator |
| Server on but board connects to the wrong PC | Manually entered IP and PC IP changed | Reconfigure WiFi (section 6), **clear** the IP server field |
| **"Không phát được"** error or YouTube asks to sign in | YouTube blocks anonymous access | Do section 10 (cookies) |
| Worked before, now suddenly all fail | YouTube changed its blocking, yt-dlp outdated | Run `pip install -U "yt-dlp[default]"` then restart the server |
| Picture but no sound | I2S wiring wrong, or volume is 0 | Check wiring in section 2. Press BACK a few times to raise volume. Check the Audio line at boot |
| Stuttering picture, choppy audio | Weak WiFi or overloaded | Place the board near the router, use Ethernet on the PC, set **Video quality** to Low |
| Black screen after flashing | Wrong PSRAM config | Re-select **OPI PSRAM** (section 5.2) |
| Rotation direction reversed | A/B wires swapped | Swap CLK and DT wires |
| One encoder click skips two items | Different encoder type | Report it so the `ENC_STEPS` constant can be adjusted |
| Server window says `Thiếu thư viện` | Libraries missing | Re-run the command in section 3.3 |
| Server window says `Không tìm thấy ffmpeg` | Not installed, or cmd not reopened | Do section 3.2, then open a new cmd |

Firewall open command (run cmd as Administrator):

```
netsh advfirewall firewall add rule name="TDisplay TCP" dir=in action=allow protocol=TCP localport=8080
netsh advfirewall firewall add rule name="TDisplay UDP" dir=in action=allow protocol=UDP localport=8081-8082
```

---

## 10. If YouTube Asks You to Sign In (cookies)

Some videos or some networks trigger YouTube's "confirm you're not a robot". Here's how to handle it:

1. On your PC browser, sign in to YouTube.
2. Install the **"Get cookies.txt LOCALLY"** extension (Chrome or Edge).
3. Open youtube.com, click the extension, and click **Export** to download a `cookies.txt` file.
4. Place `cookies.txt` **next to `server.py`**, then restart the server.

Never share `cookies.txt` — it contains your login session.

---

## 11. Technical Info

| Port | Protocol | Purpose |
|---|---|---|
| 8080 | TCP | Web control page and board control channel |
| 8081 | UDP | Server "beacon" for automatic discovery |
| 8082 | UDP | Video transmission |

```
Server folder
├── server.py
├── cookies.txt          (optional)
├── run.bat              (optional)
└── tdisplay_data.json   (auto-generated: favorites, history, settings)
```

<div align="center">

**Made by Thoai for the ESP32 community**

</div>

---

<br>
<br>

<a id="vietnamese"></a>

# ESP32-S3 1.9" Parallel 8-Bit — Nguyen Thoai

🌐 [English](#english) · **Tiếng Việt**

> [!CAUTION]
> ⚠️ Tuyên bố miễn trừ trách nhiệm
> Dự án này được chia sẻ **chỉ cho mục đích học tập và sử dụng cá nhân**.
> Việc sử dụng `yt-dlp` để tải nội dung từ YouTube có thể vi phạm
> [Điều khoản Dịch vụ của YouTube](https://www.youtube.com/t/terms).
> - Tác giả **không** khuyến khích việc tải xuống hoặc phân phối lại nội dung có bản quyền.
> - Tác giả **không** chịu trách nhiệm về cách người dùng sử dụng dự án này.
> - Người dùng **tự chịu trách nhiệm** tuân thủ pháp luật địa phương và điều khoản của nền tảng.
> - **Không** sử dụng dự án này cho mục đích thương mại hoặc phát lại công khai.

[![Demo video](https://img.youtube.com/vi/OHEWeOGYXVg/maxresdefault.jpg)](https://www.youtube.com/watch?v=OHEWeOGYXVg)

**PCB Trên phần mềm**
| Mặt trước | Mặt sau |
|:-:|:-:|
| <img width="1627" height="929" alt="PCB 3D render - front" src="https://github.com/user-attachments/assets/cf018ec7-f3f7-4ff2-8ce1-af0ce0d6f895" /> | <img width="1627" height="929" alt="PCB 3D render - back" src="https://github.com/user-attachments/assets/648cd7cc-51d7-4447-b1b2-0861efc3335c" /> |

**PCB Thực tế**
| Board hoàn chỉnh | Sơ đồ chân |
|:-:|:-:|
| <img width="2560" height="1441" alt="PCB real - assembled" src="https://github.com/user-attachments/assets/2bbfa510-dbc7-4612-8af0-c33b9bfb2ff4" /> | <img width="2560" height="1514" alt="PCB 2D - pinout" src="https://github.com/user-attachments/assets/77fb7926-3bd4-41be-abdf-df7c89b96093" /> |

**Thông số:**
- ESP32-S3 + màn hình 1.9" 8-bit song song
- Buck converter (thay linear), hiệu suất ~90% so với ~60% của LDO
- Chỗ sẵn cho rotary encoder, MAX98357A, đầu cắm loa
- USB-C 5V in, 2 layer, 1A Charger

> ⚠️ **File thiết kế PCB (schematic, gerber, BOM) không được công khai.**
> Lý do: layout buck converter rất nhạy cảm với EMI và phụ thuộc linh kiện cụ thể —
> công khai mà người khác copy sai sẽ gây lỗi khó debug. Nếu bạn muốn dùng
> board này, có thể:
> - Mua board có sẵn (T-Display-S3) và nối dây theo mục 2, hoặc
> - Liên hệ mình nếu muốn đặt board

## 🔧 Cách hoạt động (tóm tắt)

- Server dùng `yt-dlp` lấy URL stream, `ffmpeg` transcode sang MJPEG 320×170.
- Mỗi frame JPEG được chia thành các gói UDP 1200 byte, gửi tới board.
- Board ghép lại, decode JPEG bằng phần cứng mềm (JPEGDEC), đẩy ra LCD song song 8-bit.
- Audio PCM 16 kHz đi kênh TCP riêng, đệm vào ring buffer 1.5 MB.
- **Đồng bộ A/V**: board bám vị trí thực của DMA audio để tính PTS video — không dùng clock chung, tránh drift.
- UI (menu, HUD) được render sẵn trên server dưới dạng RLE 16-bit, gửi qua cùng kênh TCP.

## 1. Cần chuẩn bị

**Phần cứng**

| Món | Ghi chú |
|---|---|
| Board ESP32-S3 màn hình 1.9" 8-bit song song (Có thể dùng LilyGO T-Display-S3) | Phải có PSRAM (bản 8 MB) |
| Núm xoay có nút nhấn (rotary encoder) | Loại 5 chân, ví dụ KY-040 |
| Mạch khuếch đại âm thanh I2S + loa | Ví dụ MAX98357A |
| Cáp USB-C có truyền dữ liệu | Cáp chỉ sạc sẽ không nạp được code |

**Phần mềm (trên máy tính Windows 10/11)**

- Python 3.10 trở lên
- ffmpeg
- deno
- Arduino IDE

**Mạng:** máy tính và board phải **cùng một WiFi 2.4 GHz** (ESP32 không bắt được WiFi 5 GHz).

---

## 2. Nối dây

Nếu bạn dùng đúng board T-Display-S3 thì màn hình và hai nút có sẵn, không cần nối. Chỉ cần nối **núm xoay** và **mạch âm thanh**:

| Núm xoay | Chân board |
|---|---|
| CLK (A) | GPIO 11 |
| DT (B) | GPIO 12 |
| SW (nút nhấn) | GPIO 10 |
| + / VCC | 3V3 |
| GND | GND |

| Mạch âm thanh I2S | Chân board |
|---|---|
| BCLK | GPIO 2 |
| LRC (WS) | GPIO 1 |
| DIN | GPIO 3 |
| VIN | 5V |
| GND | GND |

Hai nút có sẵn trên board: **BOOT (GPIO 0)** dùng làm nút HOME, **GPIO 14** dùng làm nút BACK.

Nếu xoay núm bị ngược chiều (xoay phải mà con trỏ đi lên), đổi chỗ dây CLK và DT cho nhau.

---

## 3. Cài phần mềm trên máy tính

### 3.1. Python

1. Vào https://www.python.org/downloads/ tải bản mới nhất và cài.
2. **Bắt buộc** tích ô **"Add python.exe to PATH"** ở màn hình đầu tiên của bộ cài.
3. Kiểm tra: bấm phím Windows, gõ `cmd`, Enter, rồi gõ `python --version`. Hiện số phiên bản là được.

### 3.2. ffmpeg và deno

Mở `cmd` và chạy lần lượt:

```
winget install Gyan.FFmpeg
winget install DenoLand.Deno
```

**Đóng cửa sổ cmd rồi mở lại** để máy nhận lệnh mới. Kiểm tra bằng `ffmpeg -version` và `deno --version`.

### 3.3. Thư viện Python

```
pip install -U "yt-dlp[default]" pillow numpy
```

---

## 4. Chạy server

1. Tạo một thư mục, ví dụ `C:\TDisplay`, và để file **`server.py`** vào đó.
2. Mở thư mục, bấm vào thanh địa chỉ phía trên, gõ `cmd`, Enter.
3. Gõ:

```
python server.py
```

Khi thấy dòng như sau là server đã chạy:

```
Server: http://192.168.15.10:8080
```

Lần đầu Windows hiện hộp thoại **Firewall**: tích **Mạng riêng (Private)** rồi bấm **Allow access**. Nếu lỡ bấm Cancel, xem mục 9.

**Chạy cho nhanh lần sau:** tạo file `run.bat` cùng thư mục với nội dung dưới, từ giờ bấm đúp là chạy.

```
@echo off
chcp 65001 >nul
cd /d %~dp0
python server.py
pause
```

Giữ cửa sổ này mở trong lúc xem. Tắt cửa sổ là server tắt.

---

## 5. Nạp code cho board (Arduino IDE)

### 5.1. Cài thư viện

1. Cài Arduino IDE 2.x từ https://www.arduino.cc/en/software
2. Vào **File → Preferences**, ở ô *Additional boards manager URLs* dán:
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
3. Vào **Tools → Board → Boards Manager**, tìm **esp32** (của Espressif Systems), cài bản **3.x**. Code dùng bộ điều khiển âm thanh I2S mới nên **bản 2.x sẽ báo lỗi**.
4. Vào **Sketch → Include Library → Manage Libraries**, tìm và cài:
   - **LovyanGFX**
   - **JPEGDEC** (của Larry Bank)
   - **WiFiManager** (của tzapu)

### 5.2. Chọn cấu hình board

Vào menu **Tools** và chọn như sau (theo khuyến nghị của LilyGO cho T-Display-S3, nếu board của bạn khác thì chỉnh lại cho khớp):

| Mục | Chọn |
|---|---|
| Board | ESP32S3 Dev Module |
| USB CDC On Boot | **Enabled** (để xem được thông báo ở Serial Monitor) |
| Flash Size | 16MB |
| Partition Scheme | 16M Flash (3MB APP/9.9MB FATFS) |
| **PSRAM** | **OPI PSRAM** (bắt buộc, sai chỗ này là hết RAM) |
| Flash Mode | QIO 80MHz |
| CPU Frequency | 240MHz |

### 5.3. Nạp

1. Mở file `.ino`, cắm cáp USB-C vào board.
2. Chọn đúng cổng ở **Tools → Port**.
3. Bấm nút mũi tên **Upload**.

Nếu không thấy cổng hoặc nạp lỗi: **giữ nút BOOT**, cắm lại cáp USB, nhả nút, rồi nạp lại.

Dòng cảnh báo *"Multiple libraries were found for WiFi.h"* không phải lỗi, bỏ qua.

---

## 6. Kết nối WiFi lần đầu

Lần đầu board chưa biết WiFi nhà bạn nên sẽ tự phát ra một WiFi riêng để cài đặt.

1. Màn hình hiện: **`Ket noi WiFi: ESP32_S3`**.
2. Trên điện thoại, vào cài đặt WiFi và nối vào mạng **`ESP32_S3`** (không có mật khẩu).
3. Trang cài đặt tự bật lên. Nếu không, mở trình duyệt và vào `192.168.4.1`.
4. Bấm **Configure WiFi**, chọn WiFi nhà bạn (nhớ chọn mạng 2.4 GHz), nhập mật khẩu.
5. Ô **IP server**: **để trống** là tốt nhất, board sẽ tự tìm máy tính. Chỉ điền (ví dụ `192.168.1.10`) khi tự tìm không được.
6. Bấm **Save**. Board tự khởi động lại và nối vào WiFi.

**Muốn cài lại WiFi sau này:** giữ nhấn núm xoay, **cắm điện (hoặc bấm reset) khi đang giữ**, tiếp tục giữ khoảng 1,5 giây cho đến khi màn hình hiện *"Giu nut de cai dat WiFi..."* rồi chuyển sang trang cài đặt.

Nếu mất WiFi quá 60 giây khi đang chạy, board cũng tự mở lại trang cài đặt này.

---

## 7. Lần khởi động đầu tiên

Mỗi lần bật, màn hình chạy một bảng kiểm tra từng bước:

```
[ OK ] Screen 320x170
[ OK ] Memory 8MB
[ OK ] Audio 16kHz
[ OK ] WiFi 192.168.18.9
[ OK ] Server 192.168.15.10
[ OK ] Ready
```

| Kết quả | Ý nghĩa |
|---|---|
| Cả 5 dòng xanh, cuối cùng là `Ready` | Mọi thứ ổn, vào màn hình chính |
| `[FAIL] Server` và cuối là `Not Ready - Continue` | Chưa nối được server. Board vẫn chạy và tự thử lại. Kiểm tra server đã bật chưa |
| `[FAIL] Audio` | Chưa thấy mạch âm thanh. Vẫn xem được hình nhưng không có tiếng. Kiểm tra dây |
| `[FAIL] Memory` | Sai cấu hình PSRAM ở bước 5.2 |

Khi nối thành công, cửa sổ server sẽ hiện:

```
[udp] T-Display: 192.168.18.9 ...
[stream] T-Display kết nối: 192.168.18.9
```

---

## 8. Cách dùng

### 8.1. Điều khiển bằng núm xoay và nút

Các từ dùng ở dưới: **bấm** = nhấn rồi nhả ngay. **giữ** = giữ khoảng nửa giây. **giữ lâu** = giữ gần 2 giây. **giữ + xoay** = nhấn giữ núm và xoay cùng lúc.

| Thao tác | Trong menu | Khi đang xem video / nghe nhạc |
|---|---|---|
| Xoay | Lên / xuống | Tua lùi / tua tới |
| Bấm núm | Chọn. Mục có dấu `< >` thì tăng giá trị | Mở menu "Đang phát" (tự tạm dừng) |
| Giữ núm | Mở menu phụ của video (Phát ngay, Thêm hàng đợi, Yêu thích) | Tạm dừng / tiếp tục |
| Giữ + xoay phải | Màn hình chính: xuống một hàng. Mục `< >`: tăng. Video: mở menu phụ | Tua tới |
| Giữ + xoay trái | Màn hình chính: lên một hàng. Mục `< >`: giảm. Mục khác: quay lại | Tua lùi |
| Nút **BACK** (GPIO 14) | Quay lại | **Tăng âm lượng** 10% |
| Nút **HOME** (BOOT) hoặc giữ lâu núm | Về màn hình chính | **Giảm âm lượng** 10% |

Khi đang tải video, bấm núm hoặc nút BACK để hủy.

### 8.2. Tìm video bằng bàn phím trên màn hình

Vào **Tìm kiếm** ở màn hình chính:

- **Xoay**: chạy qua từng phím. **Bấm**: gõ phím đó.
- **Giữ + xoay**: nhảy nhanh giữa các hàng phím.
- Hàng cuối có 4 nút: **Cách**, **Xóa**, **Tìm**, **Hủy**. Hoặc **giữ núm** để tìm luôn.
- Bàn phím không có dấu tiếng Việt, hãy gõ không dấu (ví dụ `nhac tre`). YouTube vẫn tìm ra bình thường.

Gõ bằng núm xoay khá chậm. Nếu cần tìm nhiều thì dùng điện thoại (mục 8.3), hoặc chọn mục **Chủ đề** có sẵn các chủ đề gợi ý.

### 8.3. Điều khiển bằng điện thoại (khuyên dùng)

1. Điện thoại nối **cùng WiFi** với máy tính.
2. Mở trình duyệt, vào địa chỉ server in ra trong cửa sổ (dạng `http://192.168.15.10:8080`). Địa chỉ này cũng hiện trên board ở mục **Điều khiển web**.
3. Gõ từ khóa hoặc **dán link YouTube** rồi bấm **Tìm**, sau đó bấm **Phát**.

Trang này có đủ: tìm kiếm, phát, thêm hàng đợi, lưu yêu thích, xem lại lịch sử, tạm dừng, tua, chuyển bài, chỉnh âm lượng và độ sáng.

### 8.4. Các mục ở màn hình chính

| Mục | Dùng để |
|---|---|
| Tìm kiếm | Gõ từ khóa |
| Chủ đề | Tìm nhanh theo chủ đề gợi ý |
| Yêu thích | Video bạn đã lưu |
| Hàng đợi | Danh sách sẽ phát tiếp |
| Đã xem | Lịch sử xem gần đây |
| Kết quả | Kết quả tìm kiếm gần nhất |
| Cài đặt | Xem bên dưới |
| Điều khiển web | Hiện địa chỉ trang web điều khiển |

### 8.5. Cài đặt

| Mục | Giá trị |
|---|---|
| Độ sáng | 10% đến 100% |
| Âm lượng | 10% đến 100% |
| Chế độ phát | **Video** (hình + tiếng) hoặc **Nhạc** (chỉ tiếng, có ảnh bìa, chất lượng âm thanh cao hơn) |
| Chất lượng video | Thấp / Trung bình / Cao. Cao thì nét hơn nhưng dễ giật nếu WiFi yếu |
| Bước tua | 10 / 15 / 30 / 60 giây |
| Tự phát video kế | Bật / Tắt |
| Xóa lịch sử xem | Xóa danh sách "Đã xem" |
| Thông tin | Xem địa chỉ và cấu hình hiện tại |

Đổi chế độ hay chất lượng sẽ có hiệu lực từ video kế tiếp. Yêu thích, lịch sử và cài đặt được lưu trong file `tdisplay_data.json` cạnh `server.py`.

---

## 9. Gặp lỗi thì làm gì

| Hiện tượng | Nguyên nhân hay gặp | Cách xử lý |
|---|---|---|
| Màn hình báo **"Khong thay server"** | Server chưa bật, hoặc khác mạng | Bật `server.py`. Chắc chắn máy tính và board cùng một WiFi. WiFi khách (guest) thường chặn thiết bị nhìn thấy nhau, hãy dùng WiFi chính |
| Vẫn báo không thấy server dù đã bật | Firewall chặn | Mở Windows Defender Firewall, cho phép Python ở mạng riêng. Hoặc chạy lệnh dưới bằng cmd quyền Admin |
| Bật server nhưng board nối sai máy | Đã nhập IP tay và IP máy tính đổi | Cài lại WiFi (mục 6), **xóa trống** ô IP server |
| Lỗi **"Không phát được"** hoặc YouTube đòi đăng nhập | YouTube chặn truy cập ẩn danh | Làm mục 10 (cookies) |
| Trước đó xem được, nay đột nhiên lỗi hết | YouTube đổi cách chặn, yt-dlp cũ | Chạy `pip install -U "yt-dlp[default]"` rồi bật lại server |
| Có hình không có tiếng | Dây I2S sai, hoặc âm lượng 0 | Kiểm tra dây ở mục 2. Bấm nút BACK vài lần tăng âm lượng. Xem dòng Audio khi khởi động |
| Hình giật, tiếng ngắt | WiFi yếu hoặc quá tải | Đặt board gần router, cắm dây mạng cho máy tính, hạ **Chất lượng video** xuống Thấp |
| Màn hình đen sau khi nạp | Sai cấu hình PSRAM | Chọn lại **OPI PSRAM** (mục 5.2) |
| Xoay núm bị ngược | Dây A/B đảo | Đổi chỗ dây CLK và DT |
| Xoay một nấc nhảy hai mục | Núm khác loại | Báo lại để chỉnh hằng số `ENC_STEPS` trong code |
| Cửa sổ server báo `Thiếu thư viện` | Chưa cài đủ | Chạy lại lệnh ở mục 3.3 |
| Cửa sổ server báo `Không tìm thấy ffmpeg` | Chưa cài hoặc chưa mở lại cmd | Làm mục 3.2 rồi mở cmd mới |

Lệnh mở cổng firewall (chạy cmd bằng quyền Administrator):

```
netsh advfirewall firewall add rule name="TDisplay TCP" dir=in action=allow protocol=TCP localport=8080
netsh advfirewall firewall add rule name="TDisplay UDP" dir=in action=allow protocol=UDP localport=8081-8082
```

---

## 10. Nếu YouTube đòi đăng nhập (cookies)

Một số video hoặc một số mạng bị YouTube hỏi "xác nhận bạn không phải robot". Cách xử lý:

1. Trên trình duyệt máy tính, đăng nhập YouTube.
2. Cài tiện ích **"Get cookies.txt LOCALLY"** (trên Chrome hoặc Edge).
3. Mở youtube.com, bấm tiện ích và bấm **Export** để tải về file `cookies.txt`.
4. Đặt `cookies.txt` **cạnh `server.py`**, rồi bật lại server.

Không chia sẻ file `cookies.txt` cho ai, vì nó chứa phiên đăng nhập của bạn.

---

## 11. Thông tin kỹ thuật

| Cổng | Giao thức | Công việc |
|---|---|---|
| 8080 | TCP | Trang web điều khiển và kênh điều khiển board |
| 8081 | UDP | Server "rao" địa chỉ để board tự tìm |
| 8082 | UDP | Truyền hình ảnh |

```
Thư mục server
├── server.py
├── cookies.txt          (tùy chọn)
├── run.bat              (tùy chọn)
└── tdisplay_data.json   (tự tạo: yêu thích, lịch sử, cài đặt)
```

<div align="center">

**Thiết kế bởi Thoại cho cộng đồng ESP32**

</div>
