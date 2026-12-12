# Buid For ESP32 S3 1.9" Parallel 8 Bit 
# By Nguyen Thoai
import importlib.util
import io
import json
import math
import os
import random
import secrets
import re
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.request
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from itertools import zip_longest
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

def pip_cmd(pkgs):
    return f'"{sys.executable}" -m pip install -U {pkgs}'


def stop_with(text):
    print(text)
    if sys.stdin and sys.stdin.isatty():
        input("Nhấn Enter để thoát...")
    sys.exit(1)


def require_libs():
    need = [("yt_dlp", '"yt-dlp[default]"'), ("PIL", "pillow"), ("numpy", "numpy")]
    lost = [pkg for mod, pkg in need if importlib.util.find_spec(mod) is None]
    if lost:
        stop_with("THIẾU THƯ VIỆN BẮT BUỘC, server không chạy được.\n"
                  f"Cài bằng lệnh sau rồi chạy lại:\n  {pip_cmd(' '.join(lost))}")


require_libs()

import numpy as np
import yt_dlp
from PIL import Image, ImageDraw, ImageFont, ImageOps

try:
    import qrcode
except ImportError:
    qrcode = None

try:
    import psutil
except ImportError:
    psutil = None

clock = time.perf_counter
POPEN_KW = {"creationflags": 0x4000} if sys.platform == "win32" else {}
THUMB_VER = [0]
BATT = [None]

PORT = 8080
BEACON_PORT = 8081
UDP_PORT = 8082
FRAG = 1200
W, H = 320, 170
HUD_Y, HUD_H = 128, 42
MAX_FRAME = 112000
LAYER_MAX = 24000
HEARTBEAT = 1
OSD_SECONDS = 2.5
SEARCH_N = 12
STREAM_TTL = 3000
AUDIO_RATE = 16000
MUSIC_RATE = 44100
ABPS = AUDIO_RATE * 2
ACHUNK = 4000
AUDIO_BUF_MS = 5000
VIDEO_LEAD_MS = 4000
UDP_KBPS = 10000
AUDIO_DIRECT_TIMEOUT = 8.0
AUDIO_PIPE_TIMEOUT = 40.0
SEND_MAX = 96 * 1024
MAX_TFRAME = 60000
SEEK_DEBOUNCE = 0.45
QUICK_TOPICS = ["nhạc trẻ", "lofi chill", "tin tức hôm nay", "bóng đá", "game", "nấu ăn",
                "phim hoạt hình", "thú cưng", "du lịch Việt Nam", "khoa học"]
DATA_FILE = Path(__file__).with_name("ESP32S3_data.json")
COOKIES_FILE = Path(__file__).with_name("cookies.txt")
COOKIES_BROWSER = ""
PRESETS = [("Thấp", 480, 24, 7), ("Trung bình", 480, 24, 5), ("Cao", 480, 24, 3)]
KEYMAP = {"n": "d", "p": "u", "N": "r", "P": "l"}
MAX_FAILS = 3
RESUME_MIN_DUR = 300
PREFETCH_BEFORE = 30
PLAYLIST_MAX = 100
RELATED_MAX = 25
NORM = [True]
SUGGEST_URL = "https://suggestqueries.google.com/complete/search"
SUGGEST_N = 3
SKIP_GAP = 0.7
ACCEL_GAP = 0.09
ACCEL_MIN_ITEMS = 20
BATT_CURVE = [(3300, 0), (3600, 10), (3700, 25), (3800, 50), (3900, 65), (4000, 80), (4100, 92), (4180, 100)]
BATT_USB_MV = 4300
BATT_MIN_MV = 2500
NORM_FILTER = "dynaudnorm=f=250:g=15:p=0.9:m=8:r=0.2"
SLEEP_CHOICES = [0, 15, 30, 60]
DIM_CHOICES = [0, 1, 5, 10]
DIM_LEVEL = 12
REPEAT_LABELS = {"off": "Tắt", "one": "Một bài", "all": "Tất cả"}
SB_API = "https://sponsor.ajay.app/api/skipSegments"
SB_CATS = ["sponsor", "selfpromo", "interaction"]
SB_MUSIC_CATS = SB_CATS + ["music_offtopic"]
PIN_FIXED = "1510"
ANIM_FRAMES = 5
ANIM_STEP = 0.034
ANIM_TIME = 0.18
ANIM_JPEG = True
ANIM_Q = 85
PIN_TRIES = 5
PIN_LOCK = 300
VIZ_BARS = 8

BG, PANEL, SEL, LINE = (10, 12, 19), (21, 25, 38), (34, 42, 68), (40, 48, 72)
ACC, WHITE, DIM, GOLD = (255, 69, 58), (246, 248, 252), (138, 147, 170), (255, 196, 0)
KEY = (255, 0, 255)
VIZ_KEEP = 900
VIZ_DECAY = 0.72
FORYOU_SEEDS = 4
FORYOU_TTL = 600
CITIES = [
    ("Tuyên Quang", 21.823, 105.214), ("Lào Cai", 21.705, 104.875), ("Thái Nguyên", 21.594, 105.848),
    ("Phú Thọ", 21.323, 105.402), ("Bắc Ninh", 21.281, 106.197), ("Hưng Yên", 20.646, 106.051),
    ("Hải Phòng", 20.845, 106.688), ("Ninh Bình", 20.254, 105.975), ("Quảng Trị", 17.468, 106.622),
    ("Đà Nẵng", 16.054, 108.202), ("Quảng Ngãi", 15.121, 108.804), ("Gia Lai", 13.783, 109.219),
    ("Khánh Hòa", 12.239, 109.197), ("Lâm Đồng", 11.940, 108.458), ("Đắk Lắk", 12.667, 108.038),
    ("TP. Hồ Chí Minh", 10.823, 106.630), ("Đồng Nai", 10.957, 106.843), ("Tây Ninh", 10.536, 106.413),
    ("Cần Thơ", 10.045, 105.747), ("Vĩnh Long", 10.254, 105.972), ("Đồng Tháp", 10.360, 106.360),
    ("Cà Mau", 9.177, 105.152), ("An Giang", 10.012, 105.081), ("Hà Nội", 21.028, 105.854),
    ("Huế", 16.464, 107.591), ("Lai Châu", 22.396, 103.458), ("Điện Biên", 21.386, 103.017),
    ("Sơn La", 21.328, 103.914), ("Lạng Sơn", 21.854, 106.761), ("Quảng Ninh", 20.951, 107.080),
    ("Thanh Hóa", 19.807, 105.776), ("Nghệ An", 18.679, 105.681), ("Hà Tĩnh", 18.343, 105.906),
    ("Cao Bằng", 22.666, 106.258)]
FORECAST_DAYS = 6
CLOCK_PAGES = 7
PAGE_CLOCK, PAGE_WEATHER, PAGE_CALENDAR, PAGE_PC, PG_NEWS, PG_MONEY, PG_PHOTO = range(CLOCK_PAGES)
RADIO_FILE = Path(__file__).with_name("RADIO_data.json")
RADIO_TIMEOUT = 20.0
RADIO_RETRIES = 3
RADIO_DEFAULT = [
    ("VOV Thời sự", "https://audio-lss.vov.vn/live/vov1.m3u8"),
    ("VOV Văn hóa", "https://audio-lss.vov.vn/live/vov2.m3u8"),
    ("VOV Âm nhạc", "https://audio-lss.vov.vn/live/vov3.m3u8"),
    ("VOV Sonata", "https://audio-lss.vov.vn/live/sonata.m3u8"),
    ("VOV Đối ngoại Việt Nam", "https://str.vov.gov.vn/vovlive/vov1vov5Vietnamese.sdp_aac/playlist.m3u8"),
    ("VOV Giao thông TP.HCM", "https://str.vov.gov.vn/vovlive/vovGTHCM.sdp_aac/playlist.m3u8"),
    ("VOV Giao thông Hà Nội", "https://str.vov.gov.vn/vovlive/vovGTHN.sdp_aac/playlist.m3u8"),
    ("VOV Giao thông Mekong", "https://str.vov.gov.vn/vovlive/vovgtMeKong.sdp_aac/playlist.m3u8")]
WEATHER_TTL = 900
CLOCK_LEVEL = 45
CLOCK_IDLE = 300
WEEKDAYS = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
WMO_TABLE = [(0, "Trời quang"), (1, "Ít mây"), (2, "Có mây"), (3, "Nhiều mây"), (48, "Sương mù"),
             (57, "Mưa phùn"), (65, "Mưa"), (67, "Mưa lạnh"), (77, "Tuyết"), (82, "Mưa rào"),
             (86, "Tuyết rơi"), (99, "Giông bão")]
CHANNELS = {}


def install_hint(name):
    if sys.platform == "win32":
        return {"ffmpeg": "winget install Gyan.FFmpeg", "deno": "winget install DenoLand.Deno"}[name]
    if sys.platform == "darwin":
        return f"brew install {name}"
    return "sudo apt install ffmpeg" if name == "ffmpeg" else "xem https://docs.deno.com/runtime/"


def missing_support():
    out = []
    if not shutil.which("deno"):
        out.append(("deno", "một số video có thể không phát được", install_hint("deno")))
    if importlib.util.find_spec("yt_dlp_ejs") is None:
        out.append(("yt-dlp-ejs", "một số video có thể không phát được", pip_cmd('"yt-dlp[default]"')))
    if psutil is None:
        out.append(("psutil", "không xem được máy tính", pip_cmd("psutil")))
    if qrcode is None:
        out.append(("qrcode", "không hiện mã QR", pip_cmd("qrcode")))
    if not COOKIES_FILE.exists() and not COOKIES_BROWSER:
        out.append(("cookies.txt", "YouTube có thể đòi đăng nhập", f"đặt file vào {COOKIES_FILE.parent}"))
    return out


MISSING = []


LUNAR_TZ = 7.0
CAN = ["Giáp", "Ất", "Bính", "Đinh", "Mậu", "Kỷ", "Canh", "Tân", "Nhâm", "Quý"]
CHI = ["Tý", "Sửu", "Dần", "Mão", "Thìn", "Tỵ", "Ngọ", "Mùi", "Thân", "Dậu", "Tuất", "Hợi"]
SOLAR_DAYS = {(1, 1): "Tết Dương lịch", (14, 2): "Valentine", (8, 3): "Quốc tế Phụ nữ",
              (30, 4): "Giải phóng miền Nam", (1, 5): "Quốc tế Lao động", (1, 6): "Quốc tế Thiếu nhi",
              (2, 9): "Quốc khánh", (20, 10): "Phụ nữ Việt Nam", (20, 11): "Nhà giáo Việt Nam",
              (24, 12): "Giáng sinh"}
LUNAR_DAYS = {(1, 1): "Mùng 1 Tết", (2, 1): "Mùng 2 Tết", (3, 1): "Mùng 3 Tết", (15, 1): "Rằm tháng Giêng",
              (10, 3): "Giỗ Tổ Hùng Vương", (15, 4): "Phật Đản", (5, 5): "Tết Đoan Ngọ", (15, 7): "Lễ Vu Lan",
              (15, 8): "Tết Trung Thu", (23, 12): "Ông Công Ông Táo"}


def jd_from_date(d, m, y):
    a = (14 - m) // 12
    yy, mm = y + 4800 - a, m + 12 * a - 3
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045


def _new_moon_day(k):
    t = k / 1236.85
    t2, t3, dr = t * t, t * t * t, math.pi / 180
    jd1 = 2415020.75933 + 29.53058868 * k + 0.0001178 * t2 - 0.000000155 * t3
    jd1 += 0.00033 * math.sin((166.56 + 132.87 * t - 0.009173 * t2) * dr)
    m = 359.2242 + 29.10535608 * k - 0.0000333 * t2 - 0.00000347 * t3
    mp = 306.0253 + 385.81691806 * k + 0.0107306 * t2 + 0.00001236 * t3
    f = 21.2964 + 390.67050646 * k - 0.0016528 * t2 - 0.00000239 * t3
    s = lambda x: math.sin(x * dr)
    c = (0.1734 - 0.000393 * t) * s(m) + 0.0021 * s(2 * m) - 0.4068 * s(mp) + 0.0161 * s(2 * mp)
    c += -0.0004 * s(3 * mp) + 0.0104 * s(2 * f) - 0.0051 * s(m + mp) - 0.0074 * s(m - mp)
    c += 0.0004 * s(2 * f + m) - 0.0004 * s(2 * f - m) - 0.0006 * s(2 * f + mp)
    c += 0.0010 * s(2 * f - mp) + 0.0005 * s(2 * mp + m)
    if t < -11:
        dt = 0.001 + 0.000839 * t + 0.0002261 * t2 - 0.00000845 * t3 - 0.000000081 * t * t3
    else:
        dt = -0.000278 + 0.000265 * t + 0.000262 * t2
    return int(jd1 + c - dt + 0.5 + LUNAR_TZ / 24)


def _sun_sector(jdn):
    t = (jdn - 2451545.5 - LUNAR_TZ / 24) / 36525
    t2, dr = t * t, math.pi / 180
    m = 357.52910 + 35999.05030 * t - 0.0001559 * t2 - 0.00000048 * t * t2
    l0 = 280.46645 + 36000.76983 * t + 0.0003032 * t2
    dl = (1.914600 - 0.004817 * t - 0.000014 * t2) * math.sin(dr * m)
    dl += (0.019993 - 0.000101 * t) * math.sin(dr * 2 * m) + 0.000290 * math.sin(dr * 3 * m)
    return int(((l0 + dl) % 360) / 30)


def _month11(y):
    k = int((jd_from_date(31, 12, y) - 2415021) / 29.530588853)
    nm = _new_moon_day(k)
    return _new_moon_day(k - 1) if _sun_sector(nm) >= 9 else nm


def _leap_offset(a11):
    k = int((a11 - 2415021.076998695) / 29.530588853 + 0.5)
    i, arc = 1, _sun_sector(_new_moon_day(k + 1))
    while True:
        last, i = arc, i + 1
        arc = _sun_sector(_new_moon_day(k + i))
        if arc == last or i >= 14:
            return i - 1


@lru_cache(maxsize=2048)
def solar2lunar(d, m, y):
    day = jd_from_date(d, m, y)
    k = int((day - 2415021.076998695) / 29.530588853)
    start = _new_moon_day(k + 1)
    if start > day:
        start = _new_moon_day(k)
    a11 = b11 = _month11(y)
    if a11 >= start:
        ly, a11 = y, _month11(y - 1)
    else:
        ly, b11 = y + 1, _month11(y + 1)
    diff = int((start - a11) / 29)
    leap, lm = False, diff + 11
    if b11 - a11 > 365:
        off = _leap_offset(a11)
        if diff >= off:
            lm = diff + 10
            leap = diff == off
    if lm > 12:
        lm -= 12
    if lm >= 11 and diff < 4:
        ly -= 1
    return day - start + 1, lm, ly, leap


def holiday_of(d, m, y):
    ld, lm, _, leap = solar2lunar(d, m, y)
    if not leap:
        if (ld, lm) in LUNAR_DAYS:
            return LUNAR_DAYS[(ld, lm)]
        if lm == 12 and ld >= 29:
            nxt = date(y, m, d) + timedelta(days=1)
            if solar2lunar(nxt.day, nxt.month, nxt.year)[:2] == (1, 1):
                return "Giao thừa"
    return SOLAR_DAYS.get((d, m), "")


def year_name(ly):
    return f"{CAN[(ly + 6) % 10]} {CHI[(ly + 8) % 12]}"


def is_radio(it):
    return bool(it) and str(it.get("id", "")).startswith("radio:")


def radio_items():
    if not RADIO_FILE.exists():
        try:
            RADIO_FILE.write_text(json.dumps([{"name": n, "url": u} for n, u in RADIO_DEFAULT],
                                             ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError as e:
            print("[radio]", e)
    try:
        data = json.loads(RADIO_FILE.read_text(encoding="utf-8-sig"))
        stations = [(str(x["name"]), str(x["url"])) for x in data
                    if str(x["url"]).startswith(("http://", "https://"))]
    except (OSError, ValueError, KeyError, TypeError) as e:
        print("[radio] radio.json bị lỗi, dùng danh sách mặc định:", e)
        stations = RADIO_DEFAULT
    return [{"id": f"radio:{i}", "title": n, "channel": "Radio trực tiếp", "dur": 0, "url": u}
            for i, (n, u) in enumerate(stations)]


def start_radio(url, rate):
    hls = ["-http_persistent", "0"] if ".m3u8" in url else []
    cmd = ["ffmpeg", "-loglevel", "error", "-nostdin", "-user_agent", "Mozilla/5.0",
           "-rw_timeout", "10000000", *hls, "-i", url] + audio_out_args(rate, True)
    return None, subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0, **POPEN_KW)


def yt_auth_opts():
    if COOKIES_FILE.exists():
        return {"cookiefile": str(COOKIES_FILE)}
    if COOKIES_BROWSER:
        return {"cookiesfrombrowser": (COOKIES_BROWSER,)}
    return {}


def yt_auth_args():
    if COOKIES_FILE.exists():
        return ["--cookies", str(COOKIES_FILE)]
    if COOKIES_BROWSER:
        return ["--cookies-from-browser", COOKIES_BROWSER]
    return []


def yt_format(h):
    return f"bv*[height<={h}][vcodec^=avc1]/bv*[height<={h}]/b[height<={h}]/bv*/b"


def yt_format_av(h):
    a = "ba[ext=m4a]"
    return (f"bv*[height<={h}][vcodec^=avc1]+{a}/bv*[height<={h}][vcodec^=avc1]+wa/"
            f"bv*[height<={h}]+{a}/bv*[height<={h}]+wa/b[height<={h}]/bv*+wa/b")


def pick_fps(src, cap):
    try:
        f = float(src)
    except (TypeError, ValueError):
        return cap
    if f <= 0:
        return cap
    while f > cap * 1.6:
        f /= 2
    return max(10, min(cap, int(round(f))))


def fmt_time(s):
    s = int(max(0, s or 0))
    h, r = divmod(s, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def clean(text, n=160):
    s = re.sub(r"\x1b\[[0-9;]*m", "", str(text))
    return re.sub(r"\s+", " ", s).strip()[:n]


def slim(it):
    return {"id": it["id"], "title": it.get("title", ""), "channel": it.get("channel", ""),
            "dur": int(it.get("dur") or 0)}


def extract_id(text):
    m = re.search(r"(?:youtu\.be/|[?&]v=|/shorts/|/embed/|/live/)([\w-]{11})", text)
    return m.group(1) if m else None


def yt_search(q, n=SEARCH_N):
    opts = {"quiet": True, "no_warnings": True, "extract_flat": True,
            "skip_download": True, **yt_auth_opts()}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"ytsearch{n}:{q}", download=False)
    out = []
    for e in (info or {}).get("entries") or []:
        if not e or len(e.get("id") or "") != 11:
            continue
        out.append({"id": e["id"], "title": e.get("title") or e["id"],
                    "channel": e.get("channel") or e.get("uploader") or "",
                    "dur": int(e.get("duration") or 0)})
    return out


def yt_meta(vid):
    opts = {"quiet": True, "no_warnings": True, "skip_download": True,
            "noplaylist": True, **yt_auth_opts()}
    with yt_dlp.YoutubeDL(opts) as ydl:
        return ydl.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False)


def extract_list_id(text):
    if "youtu" not in text:
        return None
    m = re.search(r"[?&]list=([\w-]+)", text)
    return m.group(1) if m else None


def yt_playlist(list_id, vid=None, limit=PLAYLIST_MAX):
    url = (f"https://www.youtube.com/watch?v={vid}&list={list_id}" if vid else
           f"https://www.youtube.com/playlist?list={list_id}")
    opts = {"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True,
            "playlistend": limit, **yt_auth_opts()}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False) or {}
    out = []
    for e in info.get("entries") or []:
        if not e or len(e.get("id") or "") != 11:
            continue
        if e.get("title") in ("[Private video]", "[Deleted video]"):
            continue
        out.append({"id": e["id"], "title": e.get("title") or e["id"],
                    "channel": e.get("channel") or e.get("uploader") or "",
                    "dur": int(e.get("duration") or 0)})
    return info.get("title") or "Playlist", out


MIX = {}


def fold(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("đ", "d"))
    return "".join(c for c in s if not unicodedata.combining(c))


def yt_suggest(q):
    query = urlencode({"client": "firefox", "ds": "yt", "hl": "vi", "ie": "utf-8", "oe": "utf-8", "q": q})
    req = urllib.request.Request(f"{SUGGEST_URL}?{query}", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=4) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    return [str(x) for x in data[1]][:SUGGEST_N]


def cache_put(d, key, val, cap):
    if key not in d and len(d) >= cap:
        d.pop(next(iter(d)), None)
    d[key] = val


def related_videos(vid):
    got = MIX.get(vid)
    if got is None:
        got = [x for x in yt_playlist("RD" + vid, vid, RELATED_MAX)[1] if x["id"] != vid]
        cache_put(MIX, vid, got, 20)
    return got


STREAMS = {}
STREAM_LOCK = threading.Lock()
KEY_LOCKS = {}


def _key_lock(key):
    with STREAM_LOCK:
        if len(KEY_LOCKS) > 200:
            for k in [k for k, l in KEY_LOCKS.items() if not l.locked()]:
                del KEY_LOCKS[k]
        return KEY_LOCKS.setdefault(key, threading.Lock())


def _cached(key):
    with STREAM_LOCK:
        hit = STREAMS.get(key)
    if hit and clock() - hit[0] < STREAM_TTL:
        return hit[1:]
    return None


def resolve_stream(vid, h):
    key = (vid, h)
    got = _cached(key)
    if got:
        return got
    lk = _key_lock(key)
    with lk:
        got = _cached(key)
        if got:
            return got
        opts = {"quiet": True, "no_warnings": True, "skip_download": True,
                "noplaylist": True, "format": yt_format_av(h), **yt_auth_opts()}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False)
        fmts = info.get("requested_formats") or [info]
        vf = next((x for x in fmts if x.get("url") and x.get("vcodec") not in (None, "none")), fmts[0])
        af = next((x for x in fmts if x.get("url") and x.get("acodec") not in (None, "none")), None)

        def hdr_of(f):
            headers = f.get("http_headers") or info.get("http_headers") or {}
            return "".join(f"{name}: {val}\r\n" for name, val in headers.items())

        res = (vf["url"], hdr_of(vf), af["url"] if af else None, hdr_of(af) if af else "",
               vf.get("fps") or info.get("fps"))
        with STREAM_LOCK:
            cache_put(STREAMS, key, (clock(),) + res, 60)
        return res


def resolve_audio(vid):
    key = (vid, "a")
    got = _cached(key)
    if got:
        return got
    lk = _key_lock(key)
    with lk:
        got = _cached(key)
        if got:
            return got
        opts = {"quiet": True, "no_warnings": True, "skip_download": True,
                "noplaylist": True, "format": "ba[ext=m4a]/ba/b", **yt_auth_opts()}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False)
        f = (info.get("requested_formats") or [info])[0]
        headers = f.get("http_headers") or info.get("http_headers") or {}
        res = (f["url"], "".join(f"{n}: {v}\r\n" for n, v in headers.items()))
        with STREAM_LOCK:
            cache_put(STREAMS, key, (clock(),) + res, 60)
        return res


@lru_cache(maxsize=None)
def font(size, bold=False):
    names = (["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "Helvetica.ttc"] if bold else
             ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "Helvetica.ttc"])
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


_MEASURE = ImageDraw.Draw(Image.new("RGB", (1, 1)))


CJK_CHARS = r"⺀-ㄯ㆐-鿿豈-﫿︰-﹏＀-￯\U00020000-\U0003ffff"
HANGUL_CHARS = r"ᄀ-ᇿ㄰-㆏가-힯"
RUN_RE = re.compile(f"([{CJK_CHARS}]+)|([{HANGUL_CHARS}]+)|([^{CJK_CHARS}{HANGUL_CHARS}]+)")
WORD_RE = re.compile(f"[{CJK_CHARS}]|[^\\s{CJK_CHARS}]+|\\s+")


@lru_cache(maxsize=None)
def alt_font(size, bold, korean):
    if korean:
        names = ["malgunbd.ttf" if bold else "malgun.ttf", "NotoSansCJK-Regular.ttc", "AppleSDGothicNeo.ttc"]
    else:
        names = ["msyhbd.ttc" if bold else "msyh.ttc", "msyh.ttf", "simsun.ttc", "msgothic.ttc",
                 "NotoSansCJK-Bold.ttc" if bold else "NotoSansCJK-Regular.ttc", "wqy-zenhei.ttc", "wqy-microhei.ttc", "PingFang.ttc"]
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return None


@lru_cache(maxsize=8192)
def text_runs(text, f):
    if not isinstance(f, ImageFont.FreeTypeFont):
        return ((text, f),)
    bold = "Bold" in (f.getname()[1] or "")
    out = []
    for m in RUN_RE.finditer(text):
        alt = None if m.group(3) else alt_font(f.size, bold, m.group(2) is not None)
        out.append((m.group(), alt or f))
    return tuple(out)


def draw_text(d, xy, text, f, fill, **kw):
    parts = text_runs(text, f)
    if all(pf is f for _, pf in parts):
        d.text(xy, text, font=f, fill=fill, **kw)
        return
    x, base = xy[0], xy[1] + f.getmetrics()[0]
    for part, pf in parts:
        d.text((x, base), part, font=pf, fill=fill, anchor="ls", **kw)
        x += _MEASURE.textlength(part, font=pf)


@lru_cache(maxsize=8192)
def tw(text, f):
    return sum(_MEASURE.textlength(part, font=pf) for part, pf in text_runs(text, f))


@lru_cache(maxsize=4096)
def fit(text, f, maxw):
    text = " ".join(str(text).split())
    if tw(text, f) <= maxw:
        return text
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if tw(text[:mid].rstrip() + "…", f) <= maxw:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo].rstrip() + "…"


def wrap(text, f, maxw, max_lines):
    words, lines = WORD_RE.findall(" ".join(text.split())), []
    while words and len(lines) < max_lines:
        cur = words.pop(0)
        while words and tw((cur + words[0]).rstrip(), f) <= maxw:
            cur += words.pop(0)
        lines.append(cur.rstrip())
        if words and words[0].isspace():
            words.pop(0)
    if words and lines:
        rest = "".join(words)
        gap = " " if lines[-1][-1:].isascii() and rest[:1].isascii() else ""
        lines[-1] += gap + rest
    return [fit(l, f, maxw) for l in lines]


def to565(img):
    a = np.asarray(img.convert("RGB"), dtype=np.uint16)
    return ((a[..., 0] >> 3) << 11) | ((a[..., 1] >> 2) << 5) | (a[..., 2] >> 3)


def rle16(px):
    n = px.size
    if n == 0:
        return b""
    starts = np.concatenate(([0], np.flatnonzero(px[1:] != px[:-1]) + 1)).astype(np.int64)
    lens = np.diff(np.concatenate((starts, [n])))
    rep = lens >= 3
    head = rep.copy()
    head[1:] |= rep[:-1]
    head[0] = True
    bi = np.flatnonzero(head)
    bpx = starts[bi]
    blen = np.diff(np.concatenate((bpx, [n])))
    brep = rep[bi]
    ntok = (blen + 127) // 128
    tb = np.repeat(np.arange(len(bi)), ntok)
    first = np.cumsum(ntok) - ntok
    tk = np.arange(tb.size) - np.repeat(first, ntok)
    tpx = bpx[tb] + tk * 128
    tcnt = np.minimum(128, blen[tb] - tk * 128)
    trep = brep[tb]
    size = np.where(trep, 3, 1 + 2 * tcnt)
    toff = np.cumsum(size) - size
    out = np.empty(int(size.sum()), np.uint8)
    out[toff] = np.where(trep, tcnt - 1, 127 + tcnt).astype(np.uint8)
    r = np.flatnonzero(trep)
    if r.size:
        v = px[tpx[r]]
        out[toff[r] + 1] = (v & 0xFF).astype(np.uint8)
        out[toff[r] + 2] = (v >> 8).astype(np.uint8)
    lit = np.flatnonzero(~trep)
    if lit.size:
        c = tcnt[lit]
        within = np.arange(int(c.sum())) - np.repeat(np.cumsum(c) - c, c)
        v = px[np.repeat(tpx[lit], c) + within]
        dst = np.repeat(toff[lit] + 1, c) + 2 * within
        out[dst] = (v & 0xFF).astype(np.uint8)
        out[dst + 1] = (v >> 8).astype(np.uint8)
    return out.tobytes()


def pack_ui(img, fast=False):
    if fast:
        b = io.BytesIO()
        img.save(b, "JPEG", quality=88, subsampling=0)
        if b.tell() <= MAX_FRAME:
            return b"V", b.getvalue()
    data = rle16(np.ascontiguousarray(to565(img)).ravel())
    if len(data) <= MAX_FRAME:
        return b"U", data
    for q in (92, 85, 75):
        b = io.BytesIO()
        img.save(b, "JPEG", quality=q, subsampling=0)
        if b.tell() <= MAX_FRAME:
            return b"V", b.getvalue()
    return b"V", b.getvalue()


def pack_anim(img):
    b = io.BytesIO()
    img.save(b, "JPEG", quality=ANIM_Q, subsampling=2)
    return b"V", b.getvalue()


def layer_payload(lid, x, y, img):
    data = rle16(np.ascontiguousarray(to565(img)).ravel())
    if len(data) > LAYER_MAX:
        return None
    return struct.pack(">BHHHH", lid, x, y, img.width, img.height) + data


class Canvas:
    def __init__(self, w=W, h=H, bg=BG):
        self.w, self.h = w, h
        self.big = Image.new("RGB", (w * 2, h * 2), bg)
        self.bd = ImageDraw.Draw(self.big, "RGBA")
        self.q = []

    def rr(self, box, r, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = box
        self.bd.rounded_rectangle((x0 * 2, y0 * 2, x1 * 2 + 1, y1 * 2 + 1), r * 2,
                                  fill=fill, outline=outline, width=int(width * 2))

    def ell(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = box
        self.bd.ellipse((x0 * 2, y0 * 2, x1 * 2 + 1, y1 * 2 + 1),
                        fill=fill, outline=outline, width=int(width * 2))

    def line(self, pts, fill, width=1):
        self.bd.line([(x * 2, y * 2) for x, y in pts], fill=fill, width=int(width * 2), joint="curve")

    def poly(self, pts, fill):
        self.bd.polygon([(x * 2, y * 2) for x, y in pts], fill=fill)

    def text(self, xy, s, f, fill):
        self.q.append(lambda d, i: draw_text(d, xy, s, f, fill))

    def paste(self, im, xy, mask=None):
        self.q.append(lambda d, i: i.paste(im, xy, mask))

    def rect(self, box, fill):
        self.q.append(lambda d, i: d.rectangle(box, fill=fill))

    def done(self):
        img = self.big.resize((self.w, self.h), Image.BOX)
        d = ImageDraw.Draw(img, "RGBA")
        for fn in self.q:
            fn(d, img)
        return img


def star(cv, cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(a), cy - rr * math.sin(a)))
    cv.poly(pts, fill)


def icon(cv, name, cx, cy, col):
    if name == "search":
        cv.ell((cx - 6, cy - 6, cx + 2, cy + 2), outline=col, width=2)
        cv.line([(cx + 1, cy + 1), (cx + 6, cy + 6)], col, 2)
    elif name == "star":
        star(cv, cx, cy, 7, col)
    elif name == "clock":
        cv.ell((cx - 6, cy - 6, cx + 6, cy + 6), outline=col, width=2)
        cv.line([(cx, cy - 4), (cx, cy), (cx + 3, cy + 1)], col, 1.5)
    elif name == "list":
        for k in (-4, 0, 4):
            cv.line([(cx - 6, cy + k), (cx + 6, cy + k)], col, 2)
    elif name == "gear":
        cv.ell((cx - 3, cy - 3, cx + 3, cy + 3), outline=col, width=2)
        for a in range(8):
            ang = a * math.pi / 4
            cv.line([(cx + 5 * math.cos(ang), cy + 5 * math.sin(ang)),
                     (cx + 7.5 * math.cos(ang), cy + 7.5 * math.sin(ang))], col, 2)
    elif name == "tag":
        cv.line([(cx - 2, cy - 6), (cx - 4, cy + 6)], col, 2)
        cv.line([(cx + 3, cy - 6), (cx + 1, cy + 6)], col, 2)
        cv.line([(cx - 6, cy - 2), (cx + 6, cy - 2)], col, 2)
        cv.line([(cx - 6, cy + 3), (cx + 6, cy + 3)], col, 2)
    elif name == "help":
        cv.ell((cx - 6, cy - 6, cx + 6, cy + 6), outline=col, width=2)
        cv.line([(cx - 2, cy - 2), (cx - 2, cy - 3.5), (cx + 2, cy - 3.5), (cx + 2, cy - 1), (cx, cy + 1), (cx, cy + 2)], col, 1.5)
        cv.ell((cx - 0.8, cy + 3.5, cx + 0.8, cy + 5), fill=col)
    elif name == "web":
        cv.ell((cx - 6, cy - 6, cx + 6, cy + 6), outline=col, width=2)
        cv.ell((cx - 2.5, cy - 6, cx + 2.5, cy + 6), outline=col, width=1)
        cv.line([(cx - 6, cy), (cx + 6, cy)], col, 1)
    elif name == "play":
        cv.poly([(cx - 4, cy - 6), (cx - 4, cy + 6), (cx + 6, cy)], col)
    elif name == "radio":
        cv.line([(cx - 4, cy - 3), (cx + 5, cy - 8)], col, 1.5)
        cv.rr((cx - 7, cy - 3, cx + 7, cy + 7), 2, outline=col, width=2)
        cv.ell((cx - 4, cy, cx + 1, cy + 5), outline=col, width=1)
    elif name == "note":
        cv.ell((cx - 7, cy + 2, cx - 1, cy + 7), fill=col)
        cv.ell((cx + 2, cy, cx + 8, cy + 5), fill=col)
        cv.line([(cx - 1.5, cy + 4.5), (cx - 1.5, cy - 6), (cx + 7.5, cy - 8), (cx + 7.5, cy + 2.5)], col, 1.6)
    elif name == "power":
        cv.bd.arc(((cx - 6) * 2, (cy - 6) * 2, (cx + 6) * 2, (cy + 6) * 2), -50, 230, fill=col, width=4)
        cv.line([(cx, cy - 8), (cx, cy)], col, 2)


def _round_mask(w, h, r):
    m = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * 4 - 1, h * 4 - 1), r * 4, fill=255)
    return m.resize((w, h), Image.LANCZOS)


TMASK = _round_mask(56, 32, 5)
LMASK = _round_mask(128, 72, 8)
ART = 100
AMASK = _round_mask(ART, ART, 10)
THUMBS = {}
THUMB_FAIL = {}
MART = {}


def get_thumb(vid):
    if vid.startswith("radio:"):
        return None
    t = THUMBS.get(vid)
    if t is None:
        if clock() - THUMB_FAIL.get(vid, -100.0) < 60:
            return None
        THUMBS[vid] = False
        threading.Thread(target=_fetch_thumb, args=(vid,), daemon=True).start()
        return None
    return t or None


def _fetch_thumb(vid):
    res = False
    try:
        req = urllib.request.Request(f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
                                     headers={"User-Agent": "Mozilla/5.0"})
        img = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=8).read())).convert("RGB")
        res = (img, img.resize((56, 32), Image.LANCZOS))
    except Exception:
        pass
    if len(THUMBS) > 150:
        for k in list(THUMBS)[:50]:
            THUMBS.pop(k, None)
    if res:
        THUMBS[vid] = res
        THUMB_VER[0] += 1
        app.refresh_thumbs()
    else:
        THUMBS.pop(vid, None)
        if len(THUMB_FAIL) > 300:
            THUMB_FAIL.clear()
        THUMB_FAIL[vid] = clock()


def battery_level(mv):
    if mv < BATT_MIN_MV:
        return None
    if mv >= BATT_USB_MV:
        return "usb"
    if mv <= BATT_CURVE[0][0]:
        return 0
    for (a, pa), (b, pb) in zip(BATT_CURVE, BATT_CURVE[1:]):
        if mv <= b:
            return round(pa + (pb - pa) * (mv - a) / (b - a))
    return 100


def draw_battery(cv, right, y):
    lv = BATT[0]
    if lv is None:
        return
    f = font(10, True)
    label = "USB" if lv == "usb" else f"{lv}%"
    x = right - 22
    col = WHITE if lv == "usb" or lv > 20 else ACC
    cv.rr((x, y, x + 18, y + 10), 2, outline=DIM)
    cv.rr((x + 19, y + 3, x + 21, y + 7), 0, fill=DIM)
    fill = 14 if lv == "usb" else max(1, round(14 * lv / 100))
    cv.rr((x + 2, y + 2, x + 2 + fill, y + 8), 1, fill=GOLD if lv == "usb" else col)
    cv.text((x - 5 - tw(label, f), y - 2), label, f, col)


def header(cv, title, right="", logo=False, chev=False):
    cv.rr((0, 0, W, 26), 0, fill=PANEL)
    cv.rr((0, 26, W, 26), 0, fill=LINE)
    x = 10
    if logo:
        cv.rr((8, 5, 30, 20), 5, fill=ACC)
        cv.poly([(16, 8.5), (16, 16.5), (23, 12.5)], WHITE)
        x = 38
    elif chev:
        cv.line([(14, 7), (9, 12.5), (14, 18)], DIM, 2)
        x = 22
    fh, fc = font(14, True), font(12)
    rw = tw(right, fc) if right else 0
    cv.text((x, 3), fit(title, fh, W - x - 18 - rw), fh, WHITE)
    if right:
        cv.text((W - 8 - rw, 5), right, fc, DIM)


def toast_pill(cv, toast):
    f = font(13, True)
    toast = fit(toast, f, W - 60)
    w = tw(toast, f) + 24
    x0, x1 = (W - w) / 2, (W + w) / 2
    cv.rr((x0, H - 32, x1, H - 8), 12, fill=(0, 0, 0, 230), outline=ACC)
    cv.text((x0 + 12, H - 29), toast, f, WHITE)


def scrollbar(cv, y0, track, first, vis, n):
    if n <= vis:
        return
    th = max(10, track * vis // n)
    ty = y0 + (track - th) * first // max(1, n - vis)
    cv.rr((W - 5, y0, W - 3, y0 + track), 1, fill=(255, 255, 255, 25))
    cv.rr((W - 5, ty, W - 3, ty + th), 1, fill=(255, 255, 255, 140))


@lru_cache(maxsize=64)
def header_strip(title, right, chev):
    top = Canvas()
    header(top, title, right, chev=chev)
    return top.done().crop((0, 0, W, 29))


def pin_header(img, title, right, chev):
    img.paste(header_strip(title, right, chev), (0, 0))
    return img


def render_list(m, toast="", pos=None):
    cv = Canvas()
    n = len(m.entries)
    right = "Xoay để đổi · OK xong" if m.editing else f"{m.idx + 1}/{n}" if n else ""
    header(cv, m.title, right, chev=m.chev)
    vis, rh, y0 = 5, 27, 31
    at = m.idx if pos is None else pos
    first = max(0, min(at - vis // 2, n - vis))
    base = int(first)
    fl, fs = font(14), font(12)
    if n:
        hy = round(y0 + (at - first) * rh)
        cv.rr((4, hy, W - 9, hy + rh - 3), 8, fill=SEL)
        cv.rr((4, hy + 5, 6, hy + rh - 8), 1, fill=ACC)
    for i in range(base, min(n, base + vis + (first > base))):
        e, y = m.entries[i], round(y0 + (i - first) * rh)
        sel = i == m.idx
        x = 14
        if e.icon:
            cv.ell((13, y + 2, 33, y + 22), fill=(255, 69, 58, 70) if sel else (255, 255, 255, 14))
            icon(cv, e.icon, 23, y + 12, WHITE if sel else DIM)
            x = 40
        elif e.fav:
            star(cv, 20, y + 12, 6, GOLD)
            x = 32
        sub = e.sub.strip("<> ") if e.adj else e.sub
        sw = 0
        if sub:
            sw = tw(sub, fs)
            if e.adj:
                px = W - 16 - sw - 22
                cv.rr((px, y + 3, W - 14, y + 21), 9, fill=ACC if sel and m.editing else (255, 69, 58, 110) if sel else (255, 255, 255, 18),
                      outline=GOLD if sel and m.editing else None)
                cv.line([(px + 8, y + 8), (px + 5, y + 12), (px + 8, y + 16)], WHITE if sel else DIM, 1.5)
                cv.line([(W - 22, y + 8), (W - 19, y + 12), (W - 22, y + 16)], WHITE if sel else DIM, 1.5)
                cv.text((px + 13, y + 4), sub, fs, WHITE)
                sw += 30
            else:
                cv.text((W - 16 - sw, y + 5), sub, fs, DIM)
        cv.text((x, y + 3), fit(e.label, fl, W - 16 - x - sw - 8), fl, WHITE)
    if not n:
        msg = getattr(m, "empty", "Trống")
        cv.text(((W - tw(msg, font(14))) / 2, 90), msg, font(14), DIM)
    scrollbar(cv, y0, vis * rh, round(first), vis, n)
    if toast:
        toast_pill(cv, toast)
    img = cv.done()
    if pos is not None:
        pin_header(img, m.title, f"{m.idx + 1}/{n}", m.chev)
    return img


def render_videos(m, toast="", pos=None):
    cv = Canvas()
    n = len(m.entries)
    header(cv, m.title, f"{m.idx + 1}/{n}" if n else "", chev=m.chev)
    vis, rh, y0 = 4, 34, 30
    at = m.idx if pos is None else pos
    first = max(0, min(at - vis // 2, n - vis))
    base = int(first)
    f1, f2 = font(13), font(11)
    if n:
        hy = round(y0 + (at - first) * rh)
        cv.rr((4, hy, W - 9, hy + rh - 2), 8, fill=SEL)
        cv.rr((4, hy + 6, 6, hy + rh - 8), 1, fill=ACC)
    for i in range(base, min(n, base + vis + (first > base))):
        e, y = m.entries[i], round(y0 + (i - first) * rh)
        th = get_thumb(e.vid)
        tx, ty = 12, y + 1
        if th:
            cv.paste(th[1], (tx, ty), TMASK)
        else:
            cv.rr((tx, ty, tx + 55, ty + 31), 5, fill=PANEL)
        dur = (e.item or {}).get("dur") or 0
        if dur:
            fb, t = font(9, True), fmt_time(dur)
            w = tw(t, fb)
            cv.rect((tx + 53 - w - 4, ty + 20, tx + 53, ty + 29), (0, 0, 0, 210))
            cv.text((tx + 53 - w - 2, ty + 19), t, fb, WHITE)
        x = 76
        right = W - 14 - (14 if e.fav else 0)
        cv.text((x, y + 2), fit(e.label, f1, right - x), f1, WHITE)
        cv.text((x, y + 18), fit(e.sub, f2, W - 14 - x), f2, DIM)
        if e.fav:
            star(cv, W - 20, y + 10, 5.5, GOLD)
    if not n:
        msg = getattr(m, "empty", "Trống")
        cv.text(((W - tw(msg, font(14))) / 2, 90), msg, font(14), DIM)
    scrollbar(cv, y0, vis * rh, round(first), vis, n)
    if toast:
        toast_pill(cv, toast)
    img = cv.done()
    if pos is not None:
        pin_header(img, m.title, f"{m.idx + 1}/{n}", m.chev)
    return img


def grid_cell(i, n, cols=4):
    r, c = divmod(i, cols)
    k = n - r * cols
    if r == (n - 1) // cols and k < cols and cols % k == 0:
        s = cols // k
        return c * s, s
    return c, 1


def render_grid(m, toast="", pos=None, pop=0.0):
    cv = Canvas()
    header(cv, m.title, "", logo=True)
    draw_battery(cv, W - 8, 8)
    n = len(m.entries)
    cols, tw_, th_, gap, y0 = 4, 75, 66, 4, 31
    rows = (n + cols - 1) // cols
    sel_row = m.idx // cols
    top = max(0, min(sel_row - 1, rows - 2)) if rows > 2 else 0
    fl, fb = font(11, True), font(9, True)
    vis = [i for r in range(2) for i in range((top + r) * cols, min(n, (top + r + 1) * cols))]
    for i in vis:
        c, s = grid_cell(i, n, cols)
        x, y = 4 + c * (tw_ + gap), y0 + (i // cols - top) * (th_ + gap)
        cv.rr((x, y, x + s * tw_ + (s - 1) * gap - 1, y + th_ - 1), 11, fill=PANEL)
    if n:
        if pos is None:
            col, span = grid_cell(m.idx, n, cols)
            row = sel_row
        else:
            col, row, span = pos
        hx, hy = 4 + col * (tw_ + gap), y0 + (row - top) * (th_ + gap)
        cv.rr((hx, hy, hx + span * tw_ + (span - 1) * gap - 1, hy + th_ - 1), 11,
              fill=SEL, outline=ACC, width=2)
    for i in vis:
        e = m.entries[i]
        c, s = grid_cell(i, n, cols)
        w = s * tw_ + (s - 1) * gap
        x, y = 4 + c * (tw_ + gap), y0 + (i // cols - top) * (th_ + gap)
        sel = i == m.idx
        cx, cy = x + w / 2, y + 21
        rad = 13
        if sel:
            rad, cy = 13 + 4 * pop, cy - 2 * pop
        cv.ell((cx - rad, cy - rad, cx + rad, cy + rad), fill=(255, 69, 58, 80) if sel else (255, 255, 255, 14))
        icon(cv, e.icon or "play", cx, cy, WHITE if sel else DIM)
        for k, line in enumerate(wrap(e.label, fl, w - 8, 2)):
            cv.text((x + (w - tw(line, fl)) / 2, y + 38 + k * 13), line, fl, WHITE if sel else (205, 211, 226))
        if e.sub:
            bw = tw(e.sub, fb) + 8
            cv.rr((x + w - bw - 4, y + 4, x + w - 4, y + 16), 6, fill=ACC if sel else LINE)
            cv.text((x + w - bw, y + 4), e.sub, fb, WHITE)
    if rows > 2:
        track = 2 * th_ + gap
        th = max(12, track * 2 // rows)
        ty = y0 + (track - th) * top // max(1, rows - 2)
        cv.rr((W - 3, y0, W - 2, y0 + track), 0, fill=(255, 255, 255, 25))
        cv.rr((W - 3, ty, W - 2, ty + th), 0, fill=(255, 255, 255, 140))
    if toast:
        toast_pill(cv, toast)
    return cv.done()


def render_menu(m, toast="", pos=None):
    if m.kind == "grid":
        return render_grid(m, toast, pos)
    if m.kind == "video":
        return render_videos(m, toast, pos)
    return render_list(m, toast, pos)


def render_keyboard(kb):
    cv = Canvas()
    header(cv, kb.title, "OK gõ · giữ OK tìm", chev=True)
    cv.rr((6, 28, W - 6, 46), 6, fill=PANEL, outline=LINE)
    f, txt = font(13), kb.text
    while txt and tw(txt, f) > W - 36:
        txt = txt[1:]
    cv.text((14, 29), txt, f, WHITE)
    cx = 15 + tw(txt, f)
    cv.line([(cx, 31), (cx, 43)], ACC, 2)
    fs, sw = font(11), (W - 8) / SUGGEST_N
    for c, s in enumerate(kb.sug):
        x, on = 4 + c * sw, kb.r == kb.SUG and kb.c == c
        cv.rr((x + 1, 49, x + sw - 2, 66), 8, fill=ACC if on else PANEL, outline=LINE)
        label = fit(s, fs, sw - 12)
        cv.text((x + (sw - tw(label, fs)) / 2, 50), label, fs, WHITE if on else (205, 211, 226))
    nrows, kw, kh, y0 = len(kb.ROWS), W / 10, 20, 69
    fk = font(13, True)
    for r, row in enumerate(kb.ROWS):
        for c, ch in enumerate(row):
            x, y = c * kw, y0 + r * kh
            on = kb.r == r and kb.c == c
            cv.rr((x + 2, y + 1, x + kw - 2, y + kh - 2), 5, fill=ACC if on else SEL)
            cv.text((x + (kw - tw(ch, fk)) / 2, y + 1), ch, fk, WHITE)
    fw, y = W / 4, y0 + nrows * kh + 1
    ff = font(12, True)
    for c, (label, _) in enumerate(kb.FUNC):
        x, on = c * fw, kb.r == nrows and kb.c == c
        cv.rr((x + 2, y, x + fw - 2, y + 18), 5, fill=ACC if on else PANEL)
        cv.text((x + (fw - tw(label, ff)) / 2, y + 1), label, ff, WHITE)
    return cv.done()


def render_web(url, pin):
    cv = Canvas()
    cv.rr((0, 0, W, 3), 0, fill=ACC)
    f1, f2, f3 = font(15, True), font(12), font(11)
    x = 12
    if qrcode:
        qr = qrcode.QRCode(border=2, box_size=1, error_correction=qrcode.constants.ERROR_CORRECT_M)
        qr.add_data(f"{url}/#p={pin}" if pin else url)
        qr.make(fit=True)
        m = qr.get_matrix()
        n = len(m)
        scale = max(1, 146 // n)
        small = Image.new("L", (n, n), 255)
        small.putdata([0 if v else 255 for row in m for v in row])
        side = n * scale
        cv.paste(small.resize((side, side), Image.NEAREST).convert("RGB"), (10, (H - side) // 2))
        x = 10 + side + 12
    maxw = W - x - 8
    cv.text((x, 16), fit("Quét để mở" if qrcode else "Điều khiển web", f1, maxw), f1, WHITE)
    y = 46
    for part in (url.replace("http://", ""), f"Mã PIN: {pin}" if pin else ""):
        if part:
            cv.text((x, y), fit(part, f2, maxw), f2, (220, 225, 238))
            y += 20
    if not qrcode:
        cv.text((x, y + 6), fit("Cài qrcode để hiện mã QR", f3, maxw), f3, GOLD)
    cv.text((x, H - 24), fit("Bấm núm để quay lại", f3, maxw), f3, DIM)
    return cv.done()


def render_message(title, text, hint="Bấm nút bất kỳ để quay lại"):
    cv = Canvas()
    cv.rr((0, 0, W, 3), 0, fill=ACC)
    cv.rr((10, 36, W - 10, H - 28), 12, fill=PANEL)
    f1, f2, f3 = font(17, True), font(12), font(11)
    cv.text(((W - tw(fit(title, f1, W - 20), f1)) / 2, 8), fit(title, f1, W - 20), f1, WHITE)
    lines = []
    for para in str(text).split("\n"):
        lines += wrap(para, f2, W - 44, 3)
    for i, l in enumerate(lines[:6]):
        cv.text((22, 44 + i * 16), l, f2, (220, 225, 238))
    cv.text(((W - tw(hint, f3)) / 2, H - 20), hint, f3, DIM)
    return cv.done()


def render_loading(item, music=False):
    cv = Canvas()
    cv.rr((0, 0, W, 3), 0, fill=ACC)
    tx, ty, tw_, th_ = 14, 46, 128, 72

    th = get_thumb(item["id"])
    if th:
        cv.paste(th[0].resize((tw_, th_), Image.LANCZOS), (tx, ty), LMASK)
    else:
        cv.rr((tx, ty, tx + tw_ - 1, ty + th_ - 1), 8, fill=PANEL)
        icon(cv, "play", tx + tw_ / 2, ty + th_ / 2, DIM)

    f1, f2, f3 = font(16, True), font(13), font(11)
    x = tx + tw_ + 14
    maxw = W - x - 10
    lines = wrap(item.get("title", ""), f2, maxw, 3)
    ch = item.get("channel", "")

    body_h = len(lines) * 18
    blk = 19 + 4 + body_h + ((4 + 14) if ch else 0)
    y = ty + (th_ - blk) // 2

    head = "Đang mở đài…" if is_radio(item) else "Đang tải nhạc…" if music else "Đang tải video…"
    cv.text((x, y - 3), head, f1, WHITE)
    y += 19 + 4
    for l in lines:
        cv.text((x, y - 2), l, f2, (225, 229, 240))
        y += 18
    if ch:
        cv.text((x, y + 3), fit(ch, f3, maxw), f3, DIM)

    hint = "Bấm núm để hủy"
    cv.text(((W - tw(hint, f3)) / 2, H - 20), hint, f3, DIM)
    return cv.done()


def render_hud(item, pos, paused, preview=False):
    cv = Canvas(W, HUD_H, (12, 14, 24))
    cv.rr((0, 0, W, 0), 0, fill=LINE)
    ft, fs = font(12, True), font(12)
    cv.text((10, 3), fit(item.get("title", ""), ft, W - 20), ft, WHITE)
    y = 29
    if paused:
        cv.poly([(10, y - 6.5), (10, y + 6.5), (21, y)], WHITE)
    else:
        cv.rr((10, y - 6, 13, y + 6), 1, fill=WHITE)
        cv.rr((17, y - 6, 20, y + 6), 1, fill=WHITE)
    dur = item.get("dur") or 0
    cur = fmt_time(pos)
    tot = fmt_time(dur) if dur else "--:--"
    wmax = tw("00:00:00", fs)
    cv.text((28, y - 8), cur, fs, GOLD if preview else WHITE)
    bx0, bx1 = 28 + wmax + 8, W - 10 - wmax - 8
    cv.text((W - 10 - tw(tot, fs), y - 8), tot, fs, (205, 211, 226))
    cv.rr((bx0, y - 2, bx1, y + 2), 2, fill=(70, 78, 104))
    if dur:
        x = max(bx0 + 3, bx0 + (bx1 - bx0) * min(1.0, pos / dur))
        cv.rr((bx0, y - 2, x, y + 2), 2, fill=ACC)
        cv.ell((x - 4, y - 4, x + 4, y + 4), fill=WHITE)
    return cv.done()


def music_art(vid):
    th = get_thumb(vid)
    if not th:
        return None
    a = MART.get(vid)
    if a is None:
        img = th[0]
        w, h = img.size
        e = min(w, h)
        a = img.crop(((w - e) // 2, (h - e) // 2, (w + e) // 2, (h + e) // 2)).resize((ART, ART), Image.LANCZOS)
        if len(MART) > 30:
            MART.clear()
        MART[vid] = a
    return a


def render_music(item, pos, paused, preview, volume, note="", buffering=False, bars=None):
    cv = Canvas()
    cv.rr((0, 0, W, 3), 0, fill=ACC)
    ax, ay = 12, 14
    art = music_art(item["id"])
    if art:
        cv.paste(art, (ax, ay), AMASK)
    else:
        c = ART / 2
        cv.rr((ax, ay, ax + ART - 1, ay + ART - 1), 10, fill=PANEL)
        cv.ell((ax + c - 22, ay + c - 22, ax + c + 22, ay + c + 22), fill=(255, 255, 255, 14))
        icon(cv, "note", ax + c, ay + c, DIM)
    x = ax + ART + 14
    maxw = W - x - 10
    f0, f1, f2, f3 = font(10, True), font(15, True), font(12), font(11)
    if note:
        cv.text((x, ay - 3), fit(note, font(11, True), maxw), font(11, True), GOLD)
    else:
        status = "ĐANG ĐỆM…" if buffering else ("TẠM DỪNG" if paused else "ĐANG PHÁT")
        cv.text((x, ay - 2), status, f0, GOLD if (paused or buffering) else ACC)
        draw_battery(cv, W - 10, ay - 1)
    y = ay + 13
    for l in wrap(item.get("title", ""), f1, maxw, 2):
        cv.text((x, y), l, f1, WHITE)
        y += 19
    ch = item.get("channel", "")
    if ch:
        cv.text((x, y + 2), fit(ch, f2, maxw), f2, DIM)
    vy = ay + ART - 12
    cv.poly([(x, vy + 3), (x + 3, vy + 3), (x + 7, vy), (x + 7, vy + 10), (x + 3, vy + 7), (x, vy + 7)], DIM)
    cv.text((x + 12, vy - 2), "Tắt tiếng" if volume <= 0 else f"{volume}%", f3, DIM)
    for i in range(VIZ_BARS):
        hgt = 3 + int(bars[i] * 13) if bars else 3
        bx = W - 12 - (VIZ_BARS - i) * 6
        cv.rr((bx, vy + 10 - hgt, bx + 3, vy + 10), 1, fill=ACC if bars else LINE)
    dur = item.get("dur") or 0
    by, bx0, bx1 = 136, 12, W - 12
    live = is_radio(item)
    cv.rr((bx0, by - 2, bx1, by + 2), 2, fill=ACC if live else (70, 78, 104))
    if dur:
        px = max(bx0 + 3, bx0 + (bx1 - bx0) * min(1.0, pos / dur))
        cv.rr((bx0, by - 2, px, by + 2), 2, fill=ACC)
        cv.ell((px - 5, by - 5, px + 5, by + 5), fill=WHITE)
    tot = "TRỰC TIẾP" if live else fmt_time(dur) if dur else "--:--"
    cv.text((bx0, by + 7), fmt_time(pos), f2, GOLD if preview else WHITE)
    cv.text((bx1 - tw(tot, f2), by + 7), tot, f2, (205, 211, 226))
    cx, cy = W / 2, by + 20
    if paused:
        cv.poly([(cx - 5, cy - 7), (cx - 5, cy + 7), (cx + 8, cy)], WHITE)
    else:
        cv.rr((cx - 6, cy - 7, cx - 2, cy + 7), 1, fill=WHITE)
        cv.rr((cx + 2, cy - 7, cx + 6, cy + 7), 1, fill=WHITE)
    return cv.done()


def render_toast(text):
    f = font(13, True)
    text = fit(text, f, W - 50)
    w, h = int(tw(text, f)) + 24, 26
    img = Image.new("RGB", (w, h), KEY)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 8, fill=(10, 12, 19), outline=ACC)
    draw_text(d, (12, 4), text, f, WHITE)
    return img


def render_volume(v):
    f = font(12, True)
    label = "Tắt tiếng" if v <= 0 else f"Âm lượng {v}%"
    lw = int(tw("Âm lượng 100%", f))
    w, h = lw + 20 + 64, 26
    img = Image.new("RGB", (w, h), KEY)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 8, fill=(10, 12, 19), outline=ACC)
    d.text((10, 4), label, font=f, fill=WHITE)
    bx0, bx1 = lw + 16, w - 10
    d.rounded_rectangle((bx0, 11, bx1, 15), 2, fill=(70, 78, 104))
    if v > 0:
        d.rounded_rectangle((bx0, 11, bx0 + max(4, (bx1 - bx0) * v // 100), 15), 2, fill=ACC)
    return img


def parse_segments(data):
    out = []
    for x in data:
        if x.get("actionType", "skip") != "skip":
            continue
        a, b = x.get("segment") or (0, 0)
        if b - a >= 3:
            out.append((float(a), float(b)))
    merged = []
    for a, b in sorted(out):
        if merged and a <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def fetch_segments(vid, cats):
    query = urlencode([("videoID", vid)] + [("category", c) for c in cats])
    req = urllib.request.Request(f"{SB_API}?{query}", headers={"User-Agent": "ESP32S3-youtube"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            return parse_segments(json.loads(r.read()))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return []
        raise


@lru_cache(maxsize=64)
def viz_plan(n, rate):
    freqs = np.fft.rfftfreq(n, 1.0 / rate)
    edges = np.geomspace(60.0, min(8000.0, rate / 2.0 - 1.0), VIZ_BARS + 1)
    pos = np.searchsorted(freqs, edges).tolist()
    spans = [(a, max(b, a + 1)) for a, b in zip(pos[:-1], pos[1:])]
    return np.hanning(n).astype(np.float32), spans

def spectrum(pcm, rate):
    n = min(len(pcm) // 2, 2048)
    if n < 256:
        return None
    a = np.frombuffer(pcm, dtype="<i2", count=n, offset=len(pcm) - 2 * n).astype(np.float32) / 32768.0
    win, spans = viz_plan(n, rate)
    mag = np.abs(np.fft.rfft(a * win)) / (n / 4.0)
    out = []
    for i, (lo, hi) in enumerate(spans):
        v = float(mag[lo:hi].max(initial=0.0))
        db = 20.0 * math.log10(v + 1e-6) + i * 1.5
        out.append(min(1.0, max(0.0, (db + 60.0) / 45.0)))
    return out
def channel_of(vid):
    got = CHANNELS.get(vid)
    if got:
        return got
    info = yt_meta(vid)
    cid = info.get("channel_id")
    url = info.get("channel_url") or (f"https://www.youtube.com/channel/{cid}" if cid else info.get("uploader_url"))
    got = (url, info.get("channel") or info.get("uploader") or "")
    cache_put(CHANNELS, vid, got, 100)
    return got

def yt_channel(url, limit=PLAYLIST_MAX):
    opts = {"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True,
            "playlistend": limit, **yt_auth_opts()}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url.rstrip("/") + "/videos", download=False) or {}
    name = info.get("channel") or info.get("uploader") or info.get("title") or ""
    out = []
    for e in info.get("entries") or []:
        if not e or len(e.get("id") or "") != 11:
            continue
        out.append({"id": e["id"], "title": e.get("title") or e["id"],
                    "channel": e.get("channel") or e.get("uploader") or name,
                    "dur": int(e.get("duration") or 0)})
    return out

def fetch_weather(city):
    _, lat, lon = CITIES[city]
    q = urlencode({"latitude": lat, "longitude": lon,
                   "current": "temperature_2m,weather_code",
                   "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                   "timezone": "auto", "forecast_days": FORECAST_DAYS})
    req = urllib.request.Request(f"https://api.open-meteo.com/v1/forecast?{q}",
                                 headers={"User-Agent": "ESP32S3-youtube"})
    with urllib.request.urlopen(req, timeout=8) as r:
        d = json.loads(r.read())
    cur, day = d["current"], d["daily"]
    days = [{"date": d, "code": int(c), "hi": hi, "lo": lo, "rain": r}
            for d, c, hi, lo, r in zip(day["time"], day["weather_code"], day["temperature_2m_max"],
                                       day["temperature_2m_min"], day["precipitation_probability_max"])]
    return {"t": cur["temperature_2m"], "code": int(cur["weather_code"]),
            "lo": days[0]["lo"], "hi": days[0]["hi"], "days": days}

def wmo_text(code):
    for top, text in WMO_TABLE:
        if code <= top:
            return text
    return ""

def weather_icon(cv, code, cx, cy):
    if code <= 1:
        cv.ell((cx - 7, cy - 7, cx + 7, cy + 7), fill=GOLD)
        for a in range(8):
            ang = a * math.pi / 4
            cv.line([(cx + 10 * math.cos(ang), cy + 10 * math.sin(ang)),
                     (cx + 13.5 * math.cos(ang), cy + 13.5 * math.sin(ang))], GOLD, 2)
        return
    c = (200, 208, 225)
    cv.ell((cx - 14, cy - 4, cx - 2, cy + 8), fill=c)
    cv.ell((cx - 7, cy - 11, cx + 7, cy + 3), fill=c)
    cv.ell((cx + 2, cy - 5, cx + 14, cy + 8), fill=c)
    cv.rr((cx - 8, cy, cx + 8, cy + 8), 3, fill=c)
    if code >= 51:
        for k in (-6, 0, 6):
            cv.line([(cx + k, cy + 11), (cx + k - 2, cy + 16)], (90, 160, 255), 2)

def page_dots(cv, page):
    for i in range(CLOCK_PAGES):
        x = W / 2 + (i - (CLOCK_PAGES - 1) / 2) * 11
        cv.ell((x - 2.5, 162, x + 2.5, 167), fill=WHITE if i == page else LINE)


def centered(cv, y, text, f, fill):
    cv.text(((W - tw(text, f)) / 2, y), text, f, fill)


def render_clock(t, w, city):
    cv = Canvas()
    cv.rr((0, 0, W, 3), 0, fill=ACC)
    ft, fd, fb, fm, fs = font(56, True), font(14), font(24, True), font(14), font(12)
    draw_battery(cv, W - 8, 9)
    centered(cv, 3, f"{t.tm_hour:02d}:{t.tm_min:02d}", ft, WHITE)
    centered(cv, 66, f"{WEEKDAYS[t.tm_wday]}, {t.tm_mday:02d}/{t.tm_mon:02d}/{t.tm_year}", fd, (205, 211, 226))
    ld, lm, ly, leap = solar2lunar(t.tm_mday, t.tm_mon, t.tm_year)
    lunar = f"Âm lịch {ld}/{lm}{' nhuận' if leap else ''} {year_name(ly)}"
    special = holiday_of(t.tm_mday, t.tm_mon, t.tm_year) or ("Mùng 1" if ld == 1 else "Rằm" if ld == 15 else "")
    centered(cv, 85, fit(f"{lunar} · {special}" if special else lunar, fs, W - 16), fs, GOLD)
    cv.rr((20, 105, W - 20, 105), 0, fill=LINE)
    if w:
        weather_icon(cv, w["code"], 38, 128)
        tt = f"{round(w['t'])}°C"
        cv.text((72, 108), tt, fb, WHITE)
        cv.text((72 + tw(tt, fb) + 10, 115), wmo_text(w["code"]), fm, DIM)
        cv.text((72, 140), f"{CITIES[city][0]}  ·  {round(w['lo'])}° – {round(w['hi'])}°", fs, DIM)
    else:
        centered(cv, 124, f"{CITIES[city][0]} · đang lấy thời tiết…", fm, DIM)
    page_dots(cv, PAGE_CLOCK)
    return cv.done()


def render_forecast(w, city):
    cv = Canvas()
    header(cv, f"Thời tiết {CITIES[city][0]}")
    fm, fb, fs = font(12, True), font(14, True), font(11)
    days = (w or {}).get("days") or []
    if not days:
        centered(cv, 82, "Đang lấy dự báo…", font(14), DIM)
    cw = W / FORECAST_DAYS
    for i, d in enumerate(days[:FORECAST_DAYS]):
        y, m, day = map(int, d["date"].split("-"))
        cx = cw * i + cw / 2
        name = "Nay" if i == 0 else ["T2", "T3", "T4", "T5", "T6", "T7", "CN"][date(y, m, day).weekday()]
        if i == 0:
            cv.rr((cw * i + 2, 30, cw * (i + 1) - 2, 156), 8, fill=PANEL)

        def mid(yy, s, f, fill):
            cv.text((cx - tw(s, f) / 2, yy), s, f, fill)
        mid(33, name, fm, WHITE)
        mid(48, f"{day}/{m}", fs, DIM)
        weather_icon(cv, d["code"], cx, 82)
        mid(104, f"{round(d['hi'])}°", fb, WHITE)
        mid(122, f"{round(d['lo'])}°", fm, DIM)
        if d.get("rain") is not None:
            mid(139, f"{round(d['rain'])}%", fs, (90, 160, 255))
    page_dots(cv, PAGE_WEATHER)
    return cv.done()


def render_calendar(t, offset):
    cv = Canvas()
    year, month = divmod(t.tm_year * 12 + t.tm_mon - 1 + offset, 12)
    month += 1
    first = date(year, month, 1)
    count = (date(year + month // 12, month % 12 + 1, 1) - first).days
    ft, fh, fd, fl = font(13, True), font(10, True), font(12, True), font(8)
    centered(cv, 1, f"Tháng {month}/{year}", ft, WHITE)
    cw = W / 7
    for i, name in enumerate(["T2", "T3", "T4", "T5", "T6", "T7", "CN"]):
        cv.text((cw * i + (cw - tw(name, fh)) / 2, 19), name, fh, ACC if i == 6 else DIM)
    note = ""
    for day in range(1, count + 1):
        row, col = divmod(first.weekday() + day - 1, 7)
        x, y = cw * col, 31 + row * 19
        ld, lm, _, _ = solar2lunar(day, month, year)
        hol = holiday_of(day, month, year)
        today = offset == 0 and day == t.tm_mday
        if today:
            cv.rr((x + 2, y, x + cw - 2, y + 18), 5, fill=SEL, outline=ACC)
            note = hol
        cv.text((x + 8, y + 1), str(day), fd, ACC if hol else WHITE)
        lunar = f"{ld}/{lm}" if ld == 1 else str(ld)
        cv.text((x + cw - 5 - tw(lunar, fl), y + 6), lunar, fl, GOLD if ld in (1, 15) else DIM)
    if offset:
        note = "Nhấn + xoay để đổi tháng"
    else:
        ld, lm, ly, _ = solar2lunar(t.tm_mday, t.tm_mon, t.tm_year)
        note = note or f"Hôm nay âm lịch {ld}/{lm} {year_name(ly)}"
    centered(cv, 146, fit(note, fh, W - 16), fh, GOLD)
    page_dots(cv, PAGE_CALENDAR)
    return cv.done()


def fmt_rate(v):
    return f"{v / 1048576:.1f} MB/s" if v >= 1048576 else f"{v / 1024:.0f} KB/s"


def render_pc(st, hist):
    cv = Canvas()
    header(cv, "Máy tính", socket.gethostname()[:18])
    fm, fs = font(12, True), font(11)
    if psutil is None:
        centered(cv, 70, "Chưa cài psutil", font(15, True), GOLD)
        centered(cv, 95, "Xem cách cài trên máy tính hoặc web", fs, DIM)
    elif not st:
        centered(cv, 82, "Đang đo…", font(14), DIM)
    else:
        rows = [("CPU", st["cpu"], f"{st['cpu']:.0f}%"), ("RAM", st["ram"], f"{st['used']:.1f}/{st['total']:.1f} GB"),
                ("Ổ đĩa", st["disk"], f"{st['disk']:.0f}%")]
        for i, (name, pct, label) in enumerate(rows):
            y = 32 + i * 19
            cv.text((10, y), name, fm, WHITE)
            cv.rr((58, y + 4, 222, y + 11), 3, fill=PANEL)
            cv.rr((58, y + 4, 58 + max(4, 164 * min(100, pct) / 100), y + 11), 3, fill=ACC if pct >= 85 else GOLD)
            cv.text((W - 10 - tw(label, fs), y + 1), label, fs, (220, 225, 238))
        cv.text((10, 91), f"Tải về {fmt_rate(st['down'])}   Gửi đi {fmt_rate(st['up'])}", fs, DIM)
        cv.rr((10, 108, W - 10, 156), 6, fill=PANEL)
        pts = [(W - 14 - (len(hist) - 1 - i) * 5, 152 - 40 * v / 100) for i, v in enumerate(hist)]
        if len(pts) > 1:
            cv.line(pts, ACC, 1.5)
        cv.text((15, 110), "CPU 1 phút", font(9), DIM)
    page_dots(cv, PAGE_PC)
    return cv.done()


class Store:
    def __init__(self, path):
        self.path = path
        self.d = {"fav": [], "history": [], "searches": [], "bright": 205,
                  "preset": 1, "seek": 10, "autonext": True, "volume": 80,
                  "mode": "video", "resume": {}, "related": True,
                  "norm": True, "repeat": "off", "shuffle": False, "queue": [], "dim": 1,
                  "pin_on": True, "pin": "", "token": "", "sponsor": True, "anim": True,
                  "viz": True}
        self._timer = None
        self._lock = threading.Lock()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self.d.update(data)
        except (OSError, ValueError):
            pass

    def _write(self):
        with self._lock:
            self._timer = None
            tmp = self.path.with_name(self.path.name + ".tmp")
            try:
                with open(tmp, "w", encoding="utf-8") as f:
                    f.write(json.dumps(self.d, ensure_ascii=False, indent=1))
                    f.flush()
                    os.fsync(f.fileno())
                tmp.replace(self.path)
            except (OSError, RuntimeError) as e:
                print("[store]", clean(e))

    def flush(self):
        with self._lock:
            timer = self._timer
        if timer:
            timer.cancel()
        self._write()

    def save(self):
        with self._lock:
            if self._timer:
                return
            self._timer = threading.Timer(1.0, self._write)
            self._timer.daemon = True
            self._timer.start()

    def _push(self, key, val, cap, same):
        lst = [x for x in self.d[key] if not same(x, val)]
        lst.insert(0, val)
        self.d[key] = lst[:cap]
        self.save()

    def add_history(self, it):
        self._push("history", slim(it), 40, lambda a, b: a["id"] == b["id"])

    def add_search(self, q):
        self._push("searches", q, 15, lambda a, b: a.lower() == b.lower())

    def is_fav(self, vid):
        return any(x["id"] == vid for x in self.d["fav"])

    def toggle_fav(self, it):
        if self.is_fav(it["id"]):
            self.d["fav"] = [x for x in self.d["fav"] if x["id"] != it["id"]]
            on = False
        else:
            self.d["fav"].insert(0, slim(it))
            on = True
        self.save()
        return on


def out_args(fps, q, zero=True):
    start = ":start_time=0" if zero else ""
    vf = (f"fps={fps}{start},scale={W}:{H}:flags=bicubic+accurate_rnd+full_chroma_int:"
          f"force_original_aspect_ratio=increase,crop={W}:{H}")
    return ["-an", "-sn", "-vf", vf, "-c:v", "mjpeg", "-q:v", str(q),
            "-pix_fmt", "yuvj420p", "-flush_packets", "1", "-f", "image2pipe", "-"]


def start_direct(url, hdr, start, fps, q):
    cmd = ["ffmpeg", "-loglevel", "error", "-nostdin", "-fflags", "+discardcorrupt",
           "-probesize", "1000000", "-analyzeduration", "1000000",
           "-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_delay_max", "3",
           "-rw_timeout", "8000000"]
    if hdr:
        cmd += ["-headers", hdr]
    if start > 0:
        cmd += ["-ss", f"{start:.2f}"]
    cmd += ["-i", url] + out_args(fps, q, True)
    ff = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0, **POPEN_KW)
    return None, ff


def start_pipe(vid, start, fps, src_h, q):
    yt = subprocess.Popen(
        [sys.executable, "-m", "yt_dlp", "-q", "--no-warnings", "--no-color",
         "--no-playlist", "--no-part", *yt_auth_args(),
         "-f", yt_format(src_h), "-o", "-",
         f"https://www.youtube.com/watch?v={vid}"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0, **POPEN_KW)
    cmd = ["ffmpeg", "-loglevel", "error", "-nostdin", "-fflags", "+discardcorrupt",
           "-probesize", "1000000", "-analyzeduration", "1000000", "-i", "pipe:0"]
    if start > 0:
        cmd += ["-ss", f"{start:.2f}"]
    cmd += out_args(fps, q, False)
    ff = subprocess.Popen(cmd, stdin=yt.stdout, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, bufsize=0, **POPEN_KW)
    yt.stdout.close()
    return yt, ff


def audio_out_args(rate=AUDIO_RATE, zero=False):
    chain = ["aresample=async=1:first_pts=0"] if zero else []
    if NORM[0]:
        chain.append(NORM_FILTER)
    af = ["-af", ",".join(chain)] if chain else []
    return ["-vn", "-sn", "-ac", "1", "-ar", str(rate), *af,
            "-acodec", "pcm_s16le", "-f", "s16le", "-"]


def start_audio_direct(url, hdr, start, rate=AUDIO_RATE):
    cmd = ["ffmpeg", "-loglevel", "error", "-nostdin",
           "-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_delay_max", "3",
           "-rw_timeout", "8000000"]
    if hdr:
        cmd += ["-headers", hdr]
    if start > 0:
        cmd += ["-ss", f"{start:.2f}"]
    cmd += ["-i", url] + audio_out_args(rate, True)
    ff = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0, **POPEN_KW)
    return None, ff


def start_audio_pipe(vid, start, rate=AUDIO_RATE, fmt="ba[ext=m4a]/wa/ba/b"):
    yt = subprocess.Popen(
        [sys.executable, "-m", "yt_dlp", "-q", "--no-warnings", "--no-color",
         "--no-playlist", "--no-part", *yt_auth_args(),
         "-f", fmt, "-o", "-",
         f"https://www.youtube.com/watch?v={vid}"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0, **POPEN_KW)
    cmd = ["ffmpeg", "-loglevel", "error", "-nostdin", "-i", "pipe:0"]
    if start > 0:
        cmd += ["-ss", f"{start:.2f}"]
    cmd += audio_out_args(rate)
    ff = subprocess.Popen(cmd, stdin=yt.stdout, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, bufsize=0, **POPEN_KW)
    yt.stdout.close()
    return yt, ff


def forget_stream(key):
    with STREAM_LOCK:
        STREAMS.pop(key, None)


def audio_sources(vid, start, rate, key, resolve, first=None):
    def direct(at):
        return start_audio_direct(first[0], first[1], at, rate)

    def fresh(at):
        forget_stream(key)
        url, hdr = resolve()
        return start_audio_direct(url, hdr, at, rate)

    def pipe(at):
        return start_audio_pipe(vid, at, rate)

    def pipe_av(at):
        return start_audio_pipe(vid, at, rate, "18/b[acodec!=none]")

    wait = AUDIO_PIPE_TIMEOUT + start * 0.02
    out = [("direct", direct, AUDIO_DIRECT_TIMEOUT)] if first else []
    out += [("direct-link-mới", fresh, AUDIO_DIRECT_TIMEOUT),
            ("pipe", pipe, wait), ("pipe-mp4", pipe_av, wait)]
    return out


class UdpOut:
    def __init__(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 256 * 1024)
        self.s.bind(("0.0.0.0", UDP_PORT))
        self.addr = None
        self.fid = 0
        self.lock = threading.Lock()
        self.slock = threading.Lock()
        self.rate = UDP_KBPS * 1000 / 8
        self.t_next = 0.0
        threading.Thread(target=self._hello, daemon=True).start()

    def _pace(self, n):
        now = clock()
        if self.t_next < now:
            self.t_next = now
        self.t_next += n / self.rate
        d = self.t_next - now
        if d > 0.0015:
            time.sleep(d)

    def _hello(self):
        while True:
            try:
                d, a = self.s.recvfrom(64)
                if d[:1] == b"?":
                    if self.addr != a:
                        print("[udp] ESP32-S3:", a[0], a[1])
                    self.addr = a
            except OSError:
                time.sleep(0.1)

    def _send(self, pkt, a):
        with self.slock:
            try:
                self.s.sendto(pkt, a)
            except OSError:
                return False
        return True

    def video(self, sess, pts, jpg):
        a = self.addr
        if not a:
            return
        with self.lock:
            self.fid = (self.fid + 1) & 0xFFFF
            fid = self.fid
        n = (len(jpg) + FRAG - 1) // FRAG
        for i in range(n):
            pkt = struct.pack(">cHHIBB", b"T", sess, fid, pts, i, n) + jpg[i * FRAG:(i + 1) * FRAG]
            self._pace(len(pkt) + 28)
            if not self._send(pkt, a):
                return


UDP = UdpOut()


class AudioPump:
    def __init__(self, app, gen, sess, sources, bps=ABPS, gate=None, start=0.0, dur=0):
        self.app, self.gen, self.sess, self.sources = app, gen, sess, sources
        self.bps = bps
        self.gate = gate
        self.start, self.dur = start, dur
        self.total = 0
        self.failed = False
        self.ready = threading.Event()
        self.done = threading.Event()
        self.live = True
        self.plock = threading.Lock()
        self.procs = []

    def launch(self):
        threading.Thread(target=self._run, daemon=True).start()

    def stop(self):
        self.live = False
        with self.plock:
            ps, self.procs = self.procs, []
        kill_all(ps)

    def _alive(self):
        return self.live and self.gen == self.app.gen

    def _wait_gate(self):
        while self._alive() and self.gate is not None and not self.gate.wait(0.05):
            pass
        return self._alive()

    def _complete(self, sent):
        if not sent:
            return False
        if not self.dur:
            return True
        return sent / self.bps >= self.dur - self.start - 8

    def _run(self):
        app = self.app
        try:
            if self.gate is None:
                t_ack = clock()
                while self._alive() and app.acked != self.sess and clock() - t_ack < 3.0:
                    time.sleep(0.01)
            sent = 0
            for name, opener, timeout in self.sources:
                if not self._alive():
                    return
                try:
                    yt, ff = opener(self.start + sent / self.bps)
                except Exception as e:
                    print(f"[audio] nguồn '{name}' lỗi: {clean(e)}")
                    continue
                procs = [p for p in (yt, ff) if p]
                with self.plock:
                    if not self.live:
                        kill_all(procs)
                        return
                    self.procs = procs
                yt_err, ff_err, readers = [], [], []
                for proc, tag, lines in ((yt, "yt-dlp-a", yt_err), (ff, "ffmpeg-a", ff_err)):
                    if proc:
                        t = threading.Thread(target=drain, args=(proc, f"{tag}/{name}", lines), daemon=True)
                        t.start()
                        readers.append(t)
                sent += self._pump(ff, sent, timeout)
                kill_all(procs)
                self.total = sent
                if self._complete(sent) or not self._alive():
                    break
                for t in readers:
                    t.join(0.5)
                why = next((l for l in reversed(yt_err) if "ERROR" in l), None) or (ff_err[-1] if ff_err else "")
                print(f"[audio] nguồn '{name}' {'bị đứt giữa chừng' if sent else 'không ra tiếng'}, "
                      f"thử nguồn khác. {clean(why)}")
            self.failed = sent == 0
            self.ready.set()
            if not self._wait_gate():
                return
            if sent == 0:
                print("[audio] không lấy được tiếng, phát hình không tiếng")
                app.disp.ctrl(b"X", struct.pack(">H", self.sess))
            else:
                app.disp.ctrl(b"Y", struct.pack(">H", self.sess))
        except Exception as e:
            print("[audio]", clean(e))
        finally:
            self.ready.set()
            self.done.set()

    def _pump(self, ff, base, timeout):
        app = self.app
        box, carry = [0], b""
        seen = [False]

        def watchdog():
            if not seen[0]:
                print(f"[audio] {timeout:.0f}s chưa có dữ liệu tiếng")
                kill_all([ff])

        wd = threading.Timer(timeout, watchdog)
        wd.daemon = True
        wd.start()
        try:
            while self._alive():
                chunk = ff.stdout.read(ACHUNK)
                if not chunk:
                    break
                seen[0] = True
                self.ready.set()
                if not self._wait_gate():
                    break
                data = carry + chunk
                cut = len(data) & ~1
                data, carry = data[:cut], data[cut:]
                if not data:
                    continue
                off = base + box[0]
                pts = off * 1000 // self.bps
                while self._alive() and pts > app.dev_ms_for(self.sess) + AUDIO_BUF_MS:
                    time.sleep(0.02)
                if not self._alive():
                    break
                app.disp.audio(self.sess, off, data)
                app.viz_feed(self.sess, off, data)
                box[0] += len(data)
                self.total = base + box[0]
        except (OSError, ValueError):
            pass
        finally:
            wd.cancel()
        return box[0]


def jpeg_frames(f):
    buf = bytearray()
    while True:
        chunk = f.read(1 << 16)
        if not chunk:
            return
        buf += chunk
        while True:
            s = buf.find(b"\xff\xd8")
            if s < 0:
                del buf[:-1]
                break
            e = buf.find(b"\xff\xd9", s + 2)
            if e < 0:
                if s:
                    del buf[:s]
                break
            yield bytes(buf[s:e + 2])
            del buf[:e + 2]


def drain(proc, tag, lines):
    for raw in proc.stderr:
        line = raw.decode("utf-8", "replace").strip()
        if line:
            print(f"[{tag}]", line)
            lines.append(line)


def kill_all(procs):
    for p in procs:
        try:
            p.kill()
        except OSError:
            pass


class Entry:
    def __init__(self, label, sub="", act=None, item=None, fav=False, adj=None, icon=None):
        self.label, self.sub, self.act, self.item, self.fav = label, sub, act, item, fav
        self.adj, self.icon = adj, icon
        self.vid = item["id"] if item else None


class Menu:
    def __init__(self, title, build, kind="text", chev=True):
        self.title, self.build, self.kind, self.chev = title, build, kind, chev
        self.entries, self.idx = [], 0
        self.editing = False
        self.refresh()

    def refresh(self):
        self.entries = self.build()
        self.idx = min(self.idx, max(0, len(self.entries) - 1))

    def move(self, d, wrap=True):
        if not self.entries:
            return
        n = len(self.entries)
        self.idx = (self.idx + d) % n if wrap else max(0, min(n - 1, self.idx + d))


class Keyboard:
    ROWS = [list("1234567890"), list("qwertyuiop"), list("asdfghjkl-"), list("zxcvbnm.,'")]
    SUG = len(ROWS) + 1

    def __init__(self, title="Tìm kiếm", cb=None, ok="Tìm"):
        self.text, self.r, self.c = "", 1, 0
        self.title, self.cb = title, cb
        self.sug = []
        self.FUNC = [("Cách", "SPACE"), ("Xóa", "DEL"), (ok, "OK"), ("Hủy", "ESC")]

    def width(self, r):
        if r == self.SUG:
            return len(self.sug)
        return len(self.FUNC) if r == len(self.ROWS) else 10

    def move(self, dr, dc):
        if dr:
            old, total = self.r, self.SUG + 1
            col = (self.c + 0.5) / max(1, self.width(old))
            self.r = (self.r + dr) % total
            if self.r == self.SUG and not self.sug:
                self.r = (self.r + dr) % total
            self.c = min(self.width(self.r) - 1, int(col * self.width(self.r)))
        if dc:
            self.c = (self.c + dc) % max(1, self.width(self.r))

    def step(self, d):
        cells = [(r, c) for r in range(self.SUG + 1) for c in range(self.width(r))]
        i = cells.index((self.r, self.c)) if (self.r, self.c) in cells else 0
        self.r, self.c = cells[(i + d) % len(cells)]

    def set_suggestions(self, items):
        self.sug = list(items)[:SUGGEST_N]
        if self.r == self.SUG:
            if not self.sug:
                self.r, self.c = 1, 0
            else:
                self.c = min(self.c, len(self.sug) - 1)

    def add(self, ch):
        if len(self.text) < 60:
            self.text += ch

    def press(self):
        if self.r == self.SUG:
            if self.c < len(self.sug):
                self.text = self.sug[self.c]
                return "OK"
        elif self.r == len(self.ROWS):
            code = self.FUNC[self.c][1]
            if code == "SPACE":
                self.add(" ")
            elif code == "DEL":
                self.text = self.text[:-1]
            else:
                return code
        else:
            self.add(self.ROWS[self.r][self.c])
        return None


def frame_msg(tag, payload=b""):
    return struct.pack(">cI", tag, len(payload)) + payload


class Display:
    def __init__(self):
        self.cond = threading.Condition()
        self.q = deque()
        self.ui = None
        self.bright, self.bver = 200, 1
        self.volume, self.vver = 70, 1
        self.layers = {0: [0, None], 1: [0, None]}
        self.client = 0
        self.dim = False
        self.night = False
        self.off = False

    def push(self, kind, data):
        with self.cond:
            self.ui = (kind, data)
            last_c = -1
            for i, (t, _) in enumerate(self.q):
                if t == "C":
                    last_c = i
            self.q = deque(x for i, x in enumerate(self.q) if not (x[0] == "U" and i > last_c))
            self.q.append(("U", frame_msg(kind, data)))
            self.cond.notify_all()

    def ctrl(self, tag, payload=b""):
        with self.cond:
            self.q.append(("C", frame_msg(tag, payload)))
            self.cond.notify_all()

    def audio(self, sess, off, data):
        msg = frame_msg(b"A", struct.pack(">HI", sess, off) + data)
        with self.cond:
            self.q.append(("A", msg))
            self.cond.notify_all()

    def reset(self, sess, active, audio, rate=0, video=False):
        with self.cond:
            flags = (1 if audio else 0) | (2 if active else 0) | (4 if video else 0)
            self.q.append(("C", frame_msg(b"R", struct.pack(">HBI", sess, flags, rate))))
            self.cond.notify_all()

    def set_layer(self, lid, payload):
        with self.cond:
            cur = self.layers[lid]
            if payload is None and cur[1] is None:
                return
            cur[0] += 1
            cur[1] = payload
            self.cond.notify_all()

    def set_off(self, on):
        with self.cond:
            if on != self.off:
                self.off = on
                self.bver += 1
                self.cond.notify_all()

    def set_dim(self, on):
        with self.cond:
            if on != self.dim:
                self.dim = on
                self.bver += 1
                self.cond.notify_all()

    def set_night(self, on):
        with self.cond:
            if on != self.night:
                self.night = on
                self.bver += 1
                self.cond.notify_all()

    def set_bright(self, v):
        with self.cond:
            self.bright = max(5, min(255, int(v)))
            self.bver += 1
            self.cond.notify_all()

    def set_volume(self, v):
        with self.cond:
            self.volume = max(0, min(100, int(v)))
            self.vver += 1
            self.cond.notify_all()


class App:
    def __init__(self):
        self.lock = threading.RLock()
        self.cond = threading.Condition(self.lock)
        self.disp = Display()
        self.store = Store(DATA_FILE)
        self.disp.bright = int(self.store.d.get("bright", 205))
        self.disp.volume = max(0, min(100, int(self.store.d.get("volume", 50))))
        self.results, self.results_q = [], ""
        self.queue, self.ctx, self.ctx_i = [], [], 0
        self.cur = None
        self.loading_item = None
        self.music = False
        self.mnote_text, self.mnote_until = "", 0.0
        self.gen = self.token = 0
        self.procs = []
        self.paused = False
        self.pos = 0.0
        self.osd_until = 0.0
        self.osd_ver = 0
        self.shown = False
        self.hud_key = None
        self.note_id = 0
        self.toast_text, self.toast_until = "", 0.0
        self.msess = 0
        self.dev_ms = 0
        self.ms_start = 0.0
        self.acked = 0
        self.kb = None
        self.view = "menu"
        self.pm = None
        self.bg = False
        self.skip_at = 0.0
        self.kbd_sent_at = -100.0
        self.turn_at, self.turn_key, self.turn_streak = 0.0, "", 0
        self.sug_timer = None
        self.batt_mv = 0
        self.page, self.month_off = PAGE_CLOCK, 0
        self.pc_stats, self.pc_hist, self.pc_net = None, deque(maxlen=60), None
        self.sug_cache = {}
        self.web_url = ""
        self.thumb_pending = False
        self.rcache = {}
        self.pf_timer = None
        self.seek_target = None
        self.seek_timer = None
        self.fail_streak = 0
        self.resume_note = ""
        self.resume_saved = 0.0
        self.prefetched = None
        self.last_item = None
        self.viz_buf, self.viz_lock = deque(), threading.Lock()
        self.viz_state = [0.0] * VIZ_BARS
        self.weather, self.weather_at, self.weather_busy = None, -1e9, False
        self.clock_sig = None
        self.foryou = None
        NORM[0] = bool(self.store.d.get("norm", True))
        self.queue = [slim(x) for x in self.store.d.get("queue") or [] if x.get("id")]
        self.played, self.trail, self.next_pick = set(), [], None
        self.sleep_min, self.sleep_at = 0, 0.0
        self.active_at = clock()
        self.idle_at = clock()
        self.standby = False
        self.segments, self.seg_done, self.seg_vid = [], set(), None
        self.pin_fails = {}
        self.anim_gen, self.anim_menu, self.anim_at = 0, None, None
        self.anim_from, self.anim_t0 = None, 0.0
        self.anim_ev = threading.Event()
        threading.Thread(target=self._anim_loop, daemon=True).start()
        if not self.store.d.get("pin") or not self.store.d.get("token"):
            self.store.d["pin"] = f"{secrets.randbelow(10000):04d}"
            self.store.d["token"] = secrets.token_hex(16)
            self.store.save()
        self.stack = [Menu("YouTube", self._home_entries, "grid", chev=False)]
        self._show_menu()
        threading.Thread(target=self._hud_loop, daemon=True).start()
        threading.Thread(target=self._tick_loop, daemon=True).start()

    def preset(self):
        try:
            return PRESETS[max(0, min(len(PRESETS) - 1, int(self.store.d.get("preset", 1))))]
        except (TypeError, ValueError):
            return PRESETS[1]

    def _publish(self, img, fast=False):
        kind, data = pack_ui(img, fast)
        self.disp.push(kind, data)

    def _toast_now(self):
        return self.toast_text if clock() < self.toast_until else ""

    def _menu_pack(self, m, toast):
        sig = (m.title, m.idx, m.editing, m.kind, toast, THUMB_VER[0], BATT[0],
               tuple((e.label, e.sub, e.fav, e.icon) for e in m.entries))
        hit = self.rcache.get(sig)
        if hit:
            return hit
        res = pack_ui(render_menu(m, toast))
        if len(self.rcache) > 40:
            self.rcache.pop(next(iter(self.rcache)))
        self.rcache[sig] = res
        return res

    def _publish_menu(self, m):
        kind, data = self._menu_pack(m, self._toast_now())
        self.disp.push(kind, data)

    def _show_menu(self):
        m = self.stack[-1]
        m.refresh()
        self.disp.set_night(False)
        self._publish_menu(m)

    def _render_current(self):
        if self.view == "menu":
            self._show_menu()
        elif self.view == "pmenu" and self.pm:
            self.pm.refresh()
            self._publish_menu(self.pm)
        elif self.view == "kbd" and self.kb:
            self._publish(render_keyboard(self.kb))
        elif self.view == "clock":
            self.clock_sig = None
            self._clock_refresh()

    def toast(self, text, sec=1.6):
        with self.lock:
            self.toast_text, self.toast_until = text, clock() + sec
            self._render_current()
        t = threading.Timer(sec + 0.05, self._toast_end)
        t.daemon = True
        t.start()

    def _toast_end(self):
        with self.lock:
            if clock() >= self.toast_until:
                self._render_current()

    def refresh_thumbs(self):
        with self.lock:
            if self.thumb_pending:
                return
            self.thumb_pending = True
        t = threading.Timer(0.25, self._thumbs_now)
        t.daemon = True
        t.start()

    def _thumbs_now(self):
        with self.lock:
            self.thumb_pending = False
            if self.view == "menu" and self.anim_at is None:
                self._show_menu()
            elif self.view == "loading" and self.loading_item:
                self._publish(render_loading(self.loading_item, self.music))

    def show_message(self, title, text, hint="Bấm nút bất kỳ để quay lại"):
        with self.lock:
            self.view = "msg"
            self._publish(render_message(title, text, hint=hint))

    def show_missing(self):
        if not MISSING:
            return
        lines = "\n".join(f"• {name}: {why}" if len(MISSING) < 3 else f"• {name}" for name, why, _ in MISSING)
        self.show_message("Thiếu file hỗ trợ", f"{lines}\nXem cách cài trên máy tính hoặc web.",
                          hint="Bấm nút bất kỳ để tiếp tục")

    def _repush(self):
        self.disp.ctrl(b"W")

    def _new_msess(self):
        self.msess = (self.msess % 65535) + 1
        self.dev_ms = 0
        with self.viz_lock:
            self.viz_buf.clear()
        self.viz_state = [0.0] * VIZ_BARS
        return self.msess

    def on_batt(self, mv):
        with self.lock:
            prev = self.batt_mv
            if prev and abs(mv - prev) < 250:
                mv = round(prev * 0.7 + mv * 0.3)
            self.batt_mv = mv
            lv, old = battery_level(mv), BATT[0]
            if isinstance(lv, int) and isinstance(old, int) and abs(lv - old) < 2:
                return
            if lv == old:
                return
            BATT[0] = lv
            if self.view == "clock" or (self.view == "menu" and self.anim_at is None):
                self._render_current()

    def set_mode(self, mode):
        with self.lock:
            if mode not in ("video", "music"):
                return
            if self.cur and self.music != (mode == "music"):
                self.switch_mode()
            else:
                self.store.d["mode"] = mode
                self.store.save()
                self._render_current()

    def set_sleep(self, minutes):
        with self.lock:
            if minutes not in SLEEP_CHOICES:
                return
            self.sleep_min = minutes
            self.sleep_at = clock() + minutes * 60 if minutes else 0.0
            self._render_current()

    def clear_history(self):
        with self.lock:
            self.store.d["history"] = []
            self.store.save()
            self._render_current()

    def viz_feed(self, sess, off, data):
        if not self.music or sess != self.msess or not self.store.d.get("viz", True):
            return
        with self.viz_lock:
            self.viz_buf.append((off, data))

    def viz_bars(self):
        bps = MUSIC_RATE * 2
        target = (self.dev_ms * bps // 1000) & ~1
        with self.viz_lock:
            floor = target - VIZ_KEEP * bps // 1000
            while self.viz_buf and self.viz_buf[0][0] + len(self.viz_buf[0][1]) < floor:
                self.viz_buf.popleft()
            pcm = bytearray()
            for off, data in self.viz_buf:
                if off >= target:
                    break
                pcm += data[:target - off]
        pcm = bytes(pcm[-4096:])
        pcm = pcm[:len(pcm) & ~1]
        return spectrum(pcm, MUSIC_RATE) if pcm else None

    def _audible(self):
        return self.cur is not None and (self.bg or self.view in ("player", "pmenu"))

    def dev_ms_for(self, sess):
        return self.dev_ms if self.msess == sess else 0

    def on_pos(self, sess, ms):
        if sess != self.msess or ms < 0:
            return
        self.acked = sess
        self.dev_ms = ms
        with self.lock:
            if self._audible():
                self.pos = self.ms_start + ms / 1000.0
                if ms > 2000:
                    self.fail_streak = 0
                if clock() - self.resume_saved > 10:
                    self.resume_saved = clock()
                    self._remember()
                self._maybe_prefetch_next()
                self._maybe_skip_segment()

    def _remember(self, force=False):
        with self.lock:
            c = self.cur
            if not c or is_radio(c) or not self.shown or not self._audible():
                return
            dur, pos = c.get("dur") or 0, self.pos
            if (not force and dur < RESUME_MIN_DUR) or pos <= (10 if force else 30):
                return
            saved = dict(self.store.d.get("resume") or {})
            saved.pop(c["id"], None)
            if pos < dur - 30:
                saved[c["id"]] = int(pos)
            while len(saved) > 100:
                saved.pop(next(iter(saved)))
            self.store.d["resume"] = saved
            self.store.save()

    def restart_video(self):
        with self.lock:
            if not self.cur:
                return
            saved = dict(self.store.d.get("resume") or {})
            saved.pop(self.cur["id"], None)
            self.store.d["resume"] = saved
            self.store.save()
            self.seek(to=0)

    def _after_start(self):
        self._note_clear()
        text, self.resume_note = self.resume_note, ""
        if text:
            self._note(text, 3)

    def _maybe_prefetch_next(self):
        c = self.cur
        dur = (c.get("dur") or 0) if c else 0
        if not dur or dur - self.pos > PREFETCH_BEFORE:
            return
        if self.store.d.get("repeat") == "one":
            return
        i = self._peek_next()
        nxt = self.queue[0] if self.queue else self.ctx[i] if i is not None else None
        key = (c["id"], nxt["id"] if nxt else None)
        if key == self.prefetched or not self.store.d.get("autonext", True):
            return
        self.prefetched = key
        threading.Thread(target=self._prefetch_next, args=(c, nxt), daemon=True).start()

    def _prefetch_next(self, cur, nxt):
        try:
            if nxt is None:
                if not self.store.d.get("related", True):
                    return
                found = self._fresh_related(cur)
                if not found:
                    return
                nxt = found[0]
            get_thumb(nxt["id"])
            if self.store.d.get("mode") == "music":
                resolve_audio(nxt["id"])
            else:
                resolve_stream(nxt["id"], self.preset()[1])
        except Exception as e:
            print("[prefetch]", clean(e))

    def _tick_loop(self):
        while True:
            time.sleep(1.0)
            try:
                self._tick()
            except Exception as e:
                print("[tick]", clean(e))

    def _tick(self):
        with self.lock:
            now = clock()
            if self.sleep_at and now >= self.sleep_at:
                self.sleep_min, self.sleep_at = 0, 0.0
                self.stop()
                self.show_message("Hẹn giờ tắt", "Đã dừng phát.")
                self.active_at = now - 3600
                self.idle_at = now
            watching = (self.bg or self.view in ("player", "loading")) and not self.paused
            if watching:
                self.idle_at = now
                if not self.music and not self.bg:
                    self.active_at = now
            elif self.view != "clock" and now - self.idle_at >= CLOCK_IDLE:
                if self.cur:
                    self._remember(force=True)
                    self.stop()
                self.kb = None
                self.open_clock()
            if self.view == "clock" and self.page == PAGE_PC:
                self.active_at = now
                self._sample_pc()
            mins = self.store.d.get("dim", 1)
            self.disp.set_dim(bool(mins) and now - self.active_at >= mins * 60)
            self.disp.set_night(self.view == "clock" and self.page == PAGE_CLOCK)
            if self.view == "clock":
                self._clock_refresh()
            self.sync_queue()

    def sync_queue(self):
        with self.lock:
            snap = [slim(x) for x in self.queue]
            if snap != self.store.d.get("queue"):
                self.store.d["queue"] = snap
                self.store.save()

    def wake(self):
        self.active_at = clock()
        self.idle_at = clock()
        was = self.disp.dim or self.standby
        self.standby = False
        self.disp.set_off(False)
        self.disp.set_dim(False)
        return was

    def sleep_label(self):
        if not self.sleep_at:
            return "Tắt"
        left = max(1, math.ceil((self.sleep_at - clock()) / 60))
        return f"{self.sleep_min}p" if left == self.sleep_min else f"còn {left}p"

    def _sleep_adj(self, d):
        i = SLEEP_CHOICES.index(self.sleep_min) if self.sleep_min in SLEEP_CHOICES else 0
        self.sleep_min = SLEEP_CHOICES[(i + d) % len(SLEEP_CHOICES)]
        self.sleep_at = clock() + self.sleep_min * 60 if self.sleep_min else 0.0

    def _cycle(self, key, vals, d):
        cur = self.store.d.get(key)
        i = vals.index(cur) if cur in vals else 0
        self.store.d[key] = vals[(i + d) % len(vals)]
        self.store.save()
        self.next_pick = None

    def _mode_entries(self):
        s = self.store.d
        return [
            Entry("Lặp lại", f"< {REPEAT_LABELS.get(s.get('repeat'), 'Tắt')} >",
                  adj=lambda d: self._cycle("repeat", ["off", "one", "all"], d), icon="list"),
            Entry("Ngẫu nhiên", "< Bật >" if s.get("shuffle") else "< Tắt >",
                  adj=lambda d: self._cycle("shuffle", [False, True], d), icon="list"),
            Entry("Hẹn giờ tắt", f"< {self.sleep_label()} >", adj=self._sleep_adj, icon="clock"),
        ]

    def _norm_adj(self, d):
        self._cycle("norm", [True, False], d)
        NORM[0] = bool(self.store.d["norm"])

    def _pin_adj(self, d):
        s = self.store.d
        modes = ["random", "fixed", "off"]
        now = "off" if not s.get("pin_on", True) else "fixed" if s["pin"] == PIN_FIXED else "random"
        new = modes[(modes.index(now) + d) % len(modes)]
        if s["pin"] != PIN_FIXED:
            s["pin_random"] = s["pin"]
        s["pin_on"] = new != "off"
        if new == "fixed":
            s["pin"] = PIN_FIXED
        elif new == "random":
            s["pin"] = s.get("pin_random") or f"{secrets.randbelow(10000):04d}"
        self.store.save()

    def web_info(self):
        pin = f"\nMã PIN: {self.store.d['pin']}" if self.store.d.get("pin_on", True) else ""
        return f"Mở trình duyệt trên điện thoại hoặc laptop:\n{self.web_url}{pin}"

    def check_pin(self, ip, pin):
        with self.lock:
            now = clock()
            if self.standby:
                self.sync_queue()
                return "standby"
            count, since = self.pin_fails.get(ip, (0, now))
            if now - since > PIN_LOCK:
                count, since = 0, now
            if count >= PIN_TRIES:
                return "locked"
            if secrets.compare_digest(pin.encode(), str(self.store.d["pin"]).encode()):
                self.pin_fails.pop(ip, None)
                return "ok"
            self.pin_fails[ip] = (count + 1, since)
            return "wrong"

    def _load_segments(self, vid):
        self.segments = []
        if not self.store.d.get("sponsor", True):
            return

        def work():
            try:
                found = fetch_segments(vid, SB_MUSIC_CATS if self.music else SB_CATS)
            except Exception as e:
                print("[sponsor]", clean(e))
                return
            if self.seg_vid == vid:
                self.segments = found
        threading.Thread(target=work, daemon=True).start()

    def _maybe_skip_segment(self):
        c = self.cur
        if (not c or c["id"] != self.seg_vid or not (self.bg or self.view == "player") or self.paused
                or self.seek_target is not None or not self.store.d.get("sponsor", True)):
            return
        for a, b in self.segments:
            if a <= self.pos < b - 1 and a not in self.seg_done:
                self.seg_done.add(a)
                threading.Thread(target=self._skip_segment, args=(self.gen, b), daemon=True).start()
                return

    def _skip_segment(self, gen, end):
        with self.lock:
            if gen != self.gen or not self.cur or not (self.bg or self.view == "player"):
                return
            dur = self.cur.get("dur") or 0
            if dur and end >= dur - 5:
                self.next_video(auto=True)
                return
            self.seek(to=end)
        self._note(f"Bỏ qua quảng cáo → {fmt_time(end)}", 3)

    def _peek_next(self):
        n = len(self.ctx)
        if not n:
            return None
        loop = self.store.d.get("repeat") == "all"
        if self.store.d.get("shuffle"):
            left = [i for i, x in enumerate(self.ctx) if x["id"] not in self.played]
            if not left:
                if not loop:
                    return None
                left = [i for i in range(n) if i != self.ctx_i] or [0]
            if self.next_pick not in left:
                self.next_pick = random.choice(left)
            return self.next_pick
        i = self.ctx_i + 1
        if i < n:
            return i
        return 0 if loop else None

    def resync(self):
        time.sleep(0.3)
        with self.lock:
            cur, view, pos = self.cur, self.view, self.pos
        if not cur:
            return
        if is_radio(cur):
            with self.lock:
                if cur is self.cur and (self.bg or self.view in ("player", "pmenu", "loading")):
                    self.play(cur, quiet=self.bg)
            return
        if self.bg or view in ("player", "pmenu"):
            self.seek(to=pos)
        elif view == "loading":
            self.play(cur, start=pos)

    def _note(self, text, sec=0.0, img=None):
        if self.music:
            with self.lock:
                self.note_id += 1
                self.mnote_text = text
                self.mnote_until = clock() + (sec or 3600)
            self._hud_update()
            return
        if img is None:
            img = render_toast(text)
        pl = layer_payload(1, (W - img.width) // 2, 8, img)
        with self.lock:
            self.note_id += 1
            nid = self.note_id
        self.disp.set_layer(1, pl)
        if sec:
            t = threading.Timer(sec, self._note_expire, (nid,))
            t.daemon = True
            t.start()

    def _note_expire(self, nid):
        with self.lock:
            if nid != self.note_id:
                return
        self._note_clear()

    def _note_clear(self):
        with self.lock:
            self.note_id += 1
            self.mnote_until = 0.0
        if self.music:
            self._hud_update()
            return
        self.disp.set_layer(1, None)

    def _hud_update(self):
        with self.lock:
            if self.view != "player" or not self.cur or not self.shown:
                return
            now = clock()
            show = self.paused or now < self.osd_until
            preview = self.seek_target is not None
            cur, paused = self.cur, self.paused
            pos = self.seek_target if preview else self.pos
            if self.music:
                note = self.mnote_text if now < self.mnote_until else ""
                buffering = self.dev_ms == 0 and not paused
                bars, bkey = None, None
                if self.store.d.get("viz", True):
                    raw = None if (paused or buffering) else self.viz_bars()
                    raw = raw or [0.0] * VIZ_BARS
                    self.viz_state = [max(r, o * VIZ_DECAY) for r, o in zip(raw, self.viz_state)]
                    bars = [min(1.0, v) for v in self.viz_state]
                    bkey = tuple(int(b * 13) for b in bars)
                key = ("m", cur["id"], int(pos), paused, preview, cur.get("dur") or 0, cur.get("title"),
                       cur.get("channel"), THUMB_VER[0], self.disp.volume, note, buffering, bkey, BATT[0])
                if key == self.hud_key:
                    return
                self.hud_key = key
                self._publish(render_music(cur, pos, paused, preview, self.disp.volume, note, buffering, bars), True)
                return
            key = (show, cur["id"], int(pos) if show else 0, paused,
                   cur.get("dur") or 0, cur.get("title"), preview)
            if key == self.hud_key:
                return
            self.hud_key = key
        pl = layer_payload(0, 0, HUD_Y, render_hud(cur, pos, paused, preview)) if show else None
        self.disp.set_layer(0, pl)

    def _hud_loop(self):
        while True:
            time.sleep(0.2)
            try:
                self._hud_update()
            except Exception as e:
                print("[hud]", clean(e))

    def open(self, menu):
        with self.lock:
            self.stack.append(menu)
            if len(self.stack) > 8:
                del self.stack[1]
            self.view = "menu"
            self._show_menu()

    def back(self):
        with self.lock:
            if len(self.stack) > 1:
                self.stack.pop()
            self._show_menu()

    def go_home(self):
        with self.lock:
            if self.bg:
                self.token += 1
            else:
                self.stop()
            self.kb = None
            self.view = "menu"
            self.stack = self.stack[:1]
            self._show_menu()

    def browse(self):
        with self.lock:
            if not self.cur or not self.music:
                return
            self.bg, self.view, self.pm, self.paused = True, "menu", None, False
            self.shown = True
            self.disp.ctrl(b"Z", b"\x00")
            self.cond.notify_all()
            self._show_menu()

    def browse_home(self):
        with self.lock:
            self.browse()
            self.go_home()

    def resume_player(self):
        with self.lock:
            if not self.cur:
                return
            self.bg, self.view, self.pm, self.kb = False, "player", None, None
            self.stack = self.stack[:1]
            self.osd_until = clock() + OSD_SECONDS
            self.hud_key = None
        self._hud_update()

    def _end_background(self):
        with self.lock:
            tok = self.token
            self._remember()
            self._cancel()
            self.token = tok
            self.bg, self.cur, self.shown = False, None, False
            self._render_current()

    def switch_mode(self):
        with self.lock:
            cur, pos = self.cur, self.pos
            if not cur or is_radio(cur):
                return
            self.store.d["mode"] = "video" if self.music else "music"
            self.store.save()
            self.play(cur, start=max(pos, 0.01))

    def key(self, k):
        with self.lock:
            if self.wake() and self.view != "clock":
                return
            v = self.view
            if k == "G":
                if clock() - self.kbd_sent_at > 2.0:
                    self.go_home()
                return
            if v == "menu":
                self._menu_key(self.stack[-1], k, self.back)
            elif v == "pmenu":
                self._menu_key(self.pm, k, self.close_pmenu)
            elif v == "kbd":
                if k == "H":
                    self.go_home()
                elif k == "B":
                    self._kbd_close()
                else:
                    self._kbd_key(k)
            elif v == "msg":
                if k == "H":
                    self.go_home()
                else:
                    self.view = "menu"
                    self._show_menu()
            elif v == "clock":
                if k == "H":
                    self.go_home()
                elif k in ("u", "d", "l", "r"):
                    self._clock_key(k)
                else:
                    self.view = "menu"
                    self._show_menu()
            elif v == "loading":
                if k in ("k", "B"):
                    if self.bg:
                        self.token += 1
                        self.view = "menu"
                        self._show_menu()
                    else:
                        self.stop()
                elif k == "H":
                    self.go_home()
            elif v == "player":
                self._player_key(k)

    def _showing(self, m):
        return ((self.view == "menu" and self.stack[-1] is m) or
                (self.view == "pmenu" and self.pm is m))

    def _spot(self, m, i):
        if m.kind != "grid":
            return i
        c, s = grid_cell(i, len(m.entries))
        return (c, i // 4, s)

    def _animate(self, m, old):
        cur = self.anim_at if self.anim_menu is m and self.anim_at is not None else self._spot(m, old)
        if m.kind != "grid":
            cur = min(max(cur, m.idx - 2.5), m.idx + 2.5)
        self.anim_gen += 1
        self.anim_menu, self.anim_from, self.anim_at = m, cur, cur
        self.anim_t0 = clock() - ANIM_STEP
        self.anim_ev.set()

    def _anim_step(self):
        with self.lock:
            m = self.anim_menu
            if self.anim_at is None or not self._showing(m) or not m.entries:
                self.anim_at = None
                return False
            t = min(1.0, (clock() - self.anim_t0) / ANIM_TIME)
            if t >= 1.0:
                self.anim_at = None
                self._render_current()
                return False
            ease = 1 - (1 - t) ** 3
            end = self._spot(m, m.idx)
            grid = m.kind == "grid"
            if grid:
                at = tuple(a + (b - a) * ease for a, b in zip(self.anim_from, end))
            else:
                at = self.anim_from + (end - self.anim_from) * ease
            toast, gen = self._toast_now(), self.anim_gen
        img = render_grid(m, toast, at, math.sin(math.pi * t)) if grid else render_menu(m, toast, at)
        kind, data = pack_anim(img) if ANIM_JPEG else pack_ui(img)
        with self.lock:
            if gen != self.anim_gen or self.anim_at is None or not self._showing(m):
                return self.anim_at is not None
            self.anim_at = at
            self.disp.push(kind, data)
        return True

    def _anim_loop(self):
        while True:
            self.anim_ev.wait()
            self.anim_ev.clear()
            while True:
                began = clock()
                try:
                    more = self._anim_step()
                except Exception as e:
                    print("[anim]", clean(e))
                    with self.lock:
                        self.anim_gen += 1
                        self.anim_at = None
                        self._render_current()
                    break
                if not more:
                    break
                time.sleep(max(0.004, ANIM_STEP - (clock() - began)))

    def _menu_key(self, m, k, back):
        if k == "H":
            self.go_home()
            return
        e = m.entries[m.idx] if m.entries else None
        if m.editing:
            if e and e.adj and k != "L":
                if k in ("u", "l", "U"):
                    e.adj(-1)
                elif k in ("d", "r", "D"):
                    e.adj(1)
                elif k in ("k", "K", "B"):
                    m.editing = False
                self._render_current()
                return
            m.editing = False
        if k == "k" and e and e.adj:
            m.editing = True
            self._render_current()
            return
        if k == "B":
            back()
            self._render_current()
            return
        before = m.idx
        e = m.entries[m.idx] if m.entries else None
        n = len(m.entries)
        grid = m.kind == "grid" and n > 0
        page = 4 if m.kind == "video" else 5
        if k in ("u", "d"):
            step = self._turn_step(k) if not grid and n > ACCEL_MIN_ITEMS else 1
            d = -step if k == "u" else step
            m.move(d, wrap=step == 1)
        elif k == "U":
            m.idx = 0 if grid else max(0, min(n - 1, m.idx - page))
        elif k == "D":
            m.idx = n - 1 if grid else max(0, min(n - 1, m.idx + page))
        elif k == "k":
            if e and e.adj:
                e.adj(1)
            elif e and e.act:
                e.act()
        elif k == "r":
            if grid:
                m.idx = (m.idx + 4) % n
            elif e and e.adj:
                e.adj(1)
            elif e and e.item:
                self.item_menu(e.item)
            elif e and e.act:
                e.act()
        elif k == "l":
            if grid:
                m.idx = (m.idx - 4) % n
            elif e and e.adj:
                e.adj(-1)
            else:
                back()
        elif k == "K":
            if e and e.item:
                self.item_menu(e.item)
            elif e and e.act and not e.adj:
                e.act()
        elif k == "L":
            self.go_home()
        if self.store.d.get("anim", True) and m.entries and self._showing(m) and m.idx != before:
            self._animate(m, before)
        else:
            self.anim_gen += 1
            self.anim_at = None
            self._render_current()
        if m.kind == "video" and self.view == "menu" and m.entries:
            vid = m.entries[m.idx].vid
            if vid:
                self._prefetch(vid)

    def _turn_step(self, k):
        now = clock()
        fast = k == self.turn_key and now - self.turn_at < ACCEL_GAP
        self.turn_streak = self.turn_streak + 1 if fast else 0
        self.turn_at, self.turn_key = now, k
        return 1 if self.turn_streak < 3 else 3 if self.turn_streak < 8 else 5

    def _prefetch(self, vid):
        if self.pf_timer:
            self.pf_timer.cancel()
        t = threading.Timer(1.2, self._prefetch_run, (vid,))
        t.daemon = True
        self.pf_timer = t
        t.start()

    def _prefetch_run(self, vid):
        with self.lock:
            ok = self.view == "menu"
        if ok:
            try:
                if self.store.d.get("mode") == "music":
                    resolve_audio(vid)
                else:
                    resolve_stream(vid, self.preset()[1])
            except Exception:
                pass

    def _player_key(self, k):
        if k == "k":
            self.open_pmenu()
        elif k == "K":
            self.toggle_pause()
        elif k == "u":
            self._seek_step(-1)
        elif k == "d":
            self._seek_step(1)
        elif k in ("l", "r"):
            self._skip_track(-1 if k == "l" else 1)
        elif k == "B":
            self._vol_step(1)
        elif k == "H":
            self._vol_step(-1)
        elif k == "U":
            self.prev_video()
        elif k == "D":
            self.next_video()
        elif k == "L":
            self.stop()

    def _skip_track(self, direction):
        now = clock()
        if now - self.skip_at < SKIP_GAP:
            self.skip_at = now
            return
        self.skip_at = now
        if direction > 0:
            self.next_video()
        elif self.ctx and (self.ctx_i > 0 or self.trail or is_radio(self.cur)):
            self.prev_video()
        else:
            self._note("Không có bài trước", 1.5)

    def _seek_step(self, direction):
        if is_radio(self.cur):
            self._vol_step(direction)
            return
        step = int(self.store.d.get("seek", 30))
        with self.lock:
            if not self.cur or self.view != "player":
                return
            dur = self.cur.get("dur") or 0
            base = self.seek_target if self.seek_target is not None else self.pos
            tgt = max(0.0, base + direction * step)
            if dur:
                tgt = min(tgt, max(0.0, dur - 3))
            self.seek_target = tgt
            self.osd_until = clock() + OSD_SECONDS
            self.osd_ver += 1
            if self.seek_timer:
                self.seek_timer.cancel()
            t = threading.Timer(SEEK_DEBOUNCE, self._seek_commit)
            t.daemon = True
            self.seek_timer = t
            t.start()
        self._hud_update()

    def _seek_commit(self):
        with self.lock:
            t = self.seek_target
            if t is None:
                return
            if self.view != "player":
                self._seek_discard()
                return
            self.seek(to=t)

    def _seek_discard(self):
        if self.seek_timer:
            self.seek_timer.cancel()
        self.seek_timer = None
        self.seek_target = None

    def _vol_step(self, direction):
        v = self.disp.volume
        v = (v // 10 + 1) * 10 if direction > 0 else ((v + 9) // 10 - 1) * 10
        self._set_volume(max(0, min(100, v)))
        v = self.disp.volume
        self._note("Tắt tiếng" if v <= 0 else f"Âm lượng {v}%", 1.2, render_volume(v))

    def open_keyboard(self):
        with self.lock:
            self.kb = Keyboard()
            self.kb.set_suggestions(self._local_suggest(""))
            self.view = "kbd"
            self._publish(render_keyboard(self.kb))

    def _local_suggest(self, text):
        d = self.store.d
        if not text.strip():
            return d["searches"][:SUGGEST_N]
        want, out, seen = fold(text), [], set()
        for s in d["searches"] + QUICK_TOPICS + [x.get("channel", "") for x in d["history"]]:
            key = fold(s)
            if s and key != want and key not in seen and (key.startswith(want) or f" {want}" in key):
                seen.add(key)
                out.append(s)
        return out[:SUGGEST_N]

    def _suggest(self):
        kb, text = self.kb, self.kb.text
        kb.set_suggestions(self.sug_cache.get(text) or self._local_suggest(text))
        if self.sug_timer:
            self.sug_timer.cancel()
        if not text.strip() or text in self.sug_cache:
            return

        def work():
            try:
                found = yt_suggest(text)
            except Exception as e:
                print("[suggest]", clean(e))
                return
            with self.lock:
                if found:
                    cache_put(self.sug_cache, text, found, 60)
                if found and self.kb is kb and self.view == "kbd" and kb.text == text:
                    kb.set_suggestions(found)
                    self._publish(render_keyboard(kb))
        self.sug_timer = threading.Timer(0.35, work)
        self.sug_timer.daemon = True
        self.sug_timer.start()

    def _kbd_key(self, k):
        kb = self.kb
        before = kb.text
        if k in ("u", "d"):
            kb.step(-1 if k == "u" else 1)
        elif k in ("l", "r"):
            kb.move(-1 if k == "l" else 1, 0)
        elif k == "k":
            act = kb.press()
            if act == "OK":
                return self._kbd_submit()
            if act == "ESC":
                return self._kbd_close()
        elif k == "K":
            return self._kbd_submit()
        elif k == "L":
            kb.move(1, 0)
            if kb.text:
                kb.text = kb.text[:-1]
            else:
                return self._kbd_close()
        elif k == "R":
            kb.move(-1, 0)
            kb.add(" ")
        if kb.text != before:
            self._suggest()
        self._publish(render_keyboard(kb))

    def _kbd_close(self):
        self.kb, self.view = None, "menu"
        self._show_menu()

    def _kbd_submit(self):
        q = self.kb.text.strip()
        if not q:
            return
        self.kb = None
        self.kbd_sent_at = clock()
        self.search_async(q)

    def video_entries(self, items, mode="list"):
        out = []
        for i, it in enumerate(items):
            if mode == "queue":
                act = (lambda i=i: self.play_from_queue(i))
            else:
                act = (lambda i=i: self.play(items[i], ctx=items, idx=i))
            out.append(Entry(it["title"], it.get("channel", ""), act, it, self.store.is_fav(it["id"])))
        return out

    def _queue_pos(self, it):
        return next((i for i, x in enumerate(self.queue) if x is it), -1)

    def queue_move(self, i, d):
        with self.lock:
            j = i + d
            if not (0 <= i < len(self.queue) and 0 <= j < len(self.queue)):
                return False
            self.queue[i], self.queue[j] = self.queue[j], self.queue[i]
            return True

    def queue_remove(self, i):
        with self.lock:
            if 0 <= i < len(self.queue):
                del self.queue[i]
                return True
            return False

    def queue_clear(self):
        with self.lock:
            self.queue.clear()

    def item_menu(self, it):
        in_queue = self._queue_pos(it) >= 0

        def build():
            fav = self.store.is_fav(it["id"])
            E = [Entry("Phát ngay", "", lambda: self._item_act(it, "play"), icon="play")]
            if in_queue:
                at = f"{self._queue_pos(it) + 1}/{len(self.queue)}"
                E += [Entry("Đưa lên", at, lambda: self._item_act(it, "up"), icon="list"),
                      Entry("Đưa xuống", at, lambda: self._item_act(it, "down"), icon="list"),
                      Entry("Xóa khỏi hàng đợi", "", lambda: self._item_act(it, "remove"), icon="list"),
                      Entry("Xóa cả hàng đợi", "", lambda: self._item_act(it, "clear"), icon="list")]
            else:
                E.append(Entry("Thêm vào hàng đợi", "", lambda: self._item_act(it, "queue"), icon="list"))
            E.append(Entry("Bỏ yêu thích" if fav else "Thêm vào yêu thích", "",
                           lambda: self._item_act(it, "fav"), icon="star"))
            E.append(Entry("Xem kênh", "", lambda: self._item_act(it, "channel"), icon="web"))
            return E
        self.open(Menu(clean(it["title"], 40), build))

    def _item_act(self, it, what):
        if what in ("up", "down"):
            self.queue_move(self._queue_pos(it), -1 if what == "up" else 1)
            return
        self.back()
        i = self._queue_pos(it)
        if what == "play":
            if i >= 0:
                self.queue_remove(i)
            self.play(it, ctx=[it], idx=0)
        elif what == "queue":
            with self.lock:
                self.queue.append(slim(it))
            self.toast("Đã thêm vào hàng đợi")
        elif what == "remove":
            self.queue_remove(i)
            self.toast("Đã xóa khỏi hàng đợi")
        elif what == "clear":
            self.queue_clear()
            self.toast("Đã xóa hàng đợi")
        elif what == "channel":
            self.open_channel(it)
        else:
            on = self.store.toggle_fav(it)
            self.toast("Đã thêm yêu thích" if on else "Đã bỏ yêu thích")

    def _home_entries(self):
        s = self.store.d
        now = [Entry("Đang phát", "", self.resume_player, icon="note")] if self.bg and self.cur else []
        return now + [
            Entry("Tìm kiếm", "", self.open_keyboard, icon="search"),
            Entry("Chủ đề", "", lambda: self.open(Menu("Chủ đề gợi ý", self._topic_entries)), icon="tag"),
            Entry("Dành cho bạn", "", self.open_foryou, icon="star"),
            Entry("Radio", "", self.open_radio, icon="radio"),
            Entry("Yêu thích", str(len(s["fav"])),
                  lambda: self.open(Menu("Yêu thích", lambda: self.video_entries(s["fav"]), "video")),
                  icon="star"),
            Entry("Hàng đợi", str(len(self.queue)),
                  lambda: self.open(Menu("Hàng đợi", lambda: self.video_entries(self.queue, "queue"), "video")),
                  icon="list"),
            Entry("Đã xem", str(len(s["history"])),
                  lambda: self.open(Menu("Đã xem gần đây", lambda: self.video_entries(s["history"]), "video")),
                  icon="clock"),
            Entry("Kết quả", str(len(self.results)), self.open_results, icon="play"),
            Entry("Tìm gần đây", str(len(s["searches"])), self.open_recent, icon="search"),
            Entry("Điều khiển web", "", self.show_web, icon="web"),
            Entry("Đồng hồ", "", self.open_clock, icon="clock"),
            Entry("Tắt nguồn", "", self.confirm_power, icon="power"),
            Entry("Cài đặt", "", lambda: self.open(Menu("Cài đặt", self._settings_entries)), icon="gear"),
        ]

    def show_web(self):
        with self.lock:
            self.view = "msg"
            pin = self.store.d["pin"] if self.store.d.get("pin_on", True) else ""
            self._publish(render_web(self.web_url, pin))

    def open_radio(self):
        def build():
            stations = radio_items()
            return [Entry(x["title"], "", (lambda i=i: self.play(stations[i], ctx=stations, idx=i)), icon="radio")
                    for i, x in enumerate(stations)]
        m = Menu("Radio", build)
        m.empty = "radio.json chưa có đài nào"
        self.open(m)

    def _topic_entries(self):
        return [Entry(t, "", (lambda t=t: self.search_async(t)), icon="tag") for t in QUICK_TOPICS]

    def open_recent(self):
        def build():
            return [Entry(q, "", (lambda q=q: self.search_async(q)), icon="search")
                    for q in self.store.d["searches"]]
        m = Menu("Tìm gần đây", build)
        m.empty = "Chưa có tìm kiếm nào"
        self.open(m)

    def confirm_power(self):
        self.open(Menu("Tắt nguồn?", lambda: [
            Entry("Không", "", self.back, icon="list"),
            Entry("Tắt màn hình", "", self.standby_on, icon="clock"),
            Entry("Tắt nguồn", "", self.power_off, icon="power"),
        ]))

    def standby_on(self):
        with self.lock:
            self.stop()
            self.stack = self.stack[:1]
            self._show_menu()
            self.store.flush()
            self.standby = True
            self.disp.ctrl(b"Q", b"\x00")

    def power_off(self):
        with self.lock:
            self.stop()
            self.store.flush()
            self.view = "msg"
            self._publish(render_message("Tắt nguồn", "Đang tắt thiết bị…", hint=""))
            self.disp.ctrl(b"Q", b"\x01")

    def _settings_entries(self):
        s = self.store.d

        def bright(d):
            p = round(self.disp.bright * 100 / 255)
            if d > 0:
                p = (p // 10 + 1) * 10
                if p > 100:
                    p = 10
            else:
                p = ((p + 9) // 10 - 1) * 10
                if p < 10:
                    p = 100
            self.disp.set_bright(round(p * 255 / 100))
            s["bright"] = self.disp.bright
            self.store.save()

        def cycle(key, vals):
            def f(d):
                i = vals.index(s[key]) if s.get(key) in vals else 0
                s[key] = vals[(i + d) % len(vals)]
                self.store.save()
            return f

        def city(d):
            s["city_name"] = CITIES[(self.city() + d) % len(CITIES)][0]
            self.weather, self.weather_at = None, -1e9
            self.store.save()

        return [
            Entry("Địa điểm thời tiết", f"< {CITIES[self.city()][0]} >", adj=city, icon="web"),
            Entry("Độ sáng", f"< {round(self.disp.bright * 100 / 255)}% >", adj=bright, icon="gear"),
            Entry("Âm lượng", f"< {self.disp.volume}% >", adj=self._vol_adj, icon="gear"),
            Entry("Chế độ phát", "< Nhạc >" if s.get("mode") == "music" else "< Video >",
                  adj=cycle("mode", ["video", "music"]), icon="play"),
            Entry("Chất lượng video", f"< {self.preset()[0]} >", adj=cycle("preset", [0, 1, 2]), icon="gear"),
            Entry("Bước tua", f"< {s.get('seek', 30)}s >", adj=cycle("seek", [10, 15, 30, 60]), icon="gear"),
            Entry("Tự phát video kế", "< Bật >" if s.get("autonext", True) else "< Tắt >",
                  adj=cycle("autonext", [True, False]), icon="gear"),
            Entry("Phát bài liên quan", "< Bật >" if s.get("related", True) else "< Tắt >",
                  adj=cycle("related", [True, False]), icon="gear"),
            *self._mode_entries(),
            Entry("Hiệu ứng nhạc", "< Bật >" if s.get("viz", True) else "< Tắt >",
                  adj=cycle("viz", [True, False]), icon="gear"),
            Entry("Cân bằng âm lượng", "< Bật >" if s.get("norm", True) else "< Tắt >",
                  adj=self._norm_adj, icon="gear"),
            Entry("Tự giảm sáng", f"< {str(s.get('dim', 1)) + 'p' if s.get('dim', 1) else 'Tắt'} >",
                  adj=cycle("dim", DIM_CHOICES), icon="gear"),
            Entry("Bỏ qua quảng cáo", "< Bật >" if s.get("sponsor", True) else "< Tắt >",
                  adj=cycle("sponsor", [True, False]), icon="gear"),
            Entry("Hiệu ứng", "< Bật >" if s.get("anim", True) else "< Tắt >",
                  adj=cycle("anim", [True, False]), icon="gear"),
            Entry("Đổi ảnh", f"< {photo_sec_label(s)} >",
                  adj=lambda d: photo_sec_adj(self, d), icon="gear"),
            Entry("Mã PIN web", f"< {s['pin']} >" if s.get("pin_on", True) else "< Tắt >",
                  adj=self._pin_adj, icon="web"),
            Entry("Xóa lịch sử xem", "", self._confirm_clear, icon="clock"),
            Entry("Thông tin", "", self._about, icon="help"),
        ]

    def _vol_adj(self, d):
        v = self.disp.volume
        if d > 0:
            v = (v // 10 + 1) * 10
            if v > 100:
                v = 0
        else:
            v = ((v + 9) // 10 - 1) * 10
            if v < 0:
                v = 100
        self.disp.set_volume(v)
        self.store.d["volume"] = self.disp.volume
        self.store.save()

    def _confirm_clear(self):
        def yes():
            self.back()
            self._clear("history")()
        self.open(Menu("Xóa lịch sử xem?", lambda: [
            Entry("Không", "", self.back, icon="list"),
            Entry("Xóa", "", yes, icon="clock"),
        ]))

    def _clear(self, key):
        def f():
            self.store.d[key] = []
            self.store.save()
            self.toast("Đã xóa")
        return f

    def _about(self):
        p = self.preset()
        mode = "Nhạc (44.1 kHz)" if self.store.d.get("mode") == "music" else "Video"
        self.show_message("Thông tin", f"Web: {self.web_url}\nChế độ: {mode}\n"
                                       f"Chất lượng video: {p[0]} ({p[1]}p, {p[2]} khung/s)\n"
                                       "Đổi cài đặt có hiệu lực từ bài kế tiếp.")

    def _pm_entries(self):
        if is_radio(self.cur):
            return [Entry("Tiếp tục", "", self.close_pmenu, icon="play"),
                    Entry("Đài khác", "vẫn phát", self.browse, icon="radio"),
                    Entry("Âm lượng", f"< {self.disp.volume}% >", adj=self._vol_adj, icon="gear"),
                    Entry("Đài kế tiếp", "", lambda: self.next_video(), icon="list"),
                    Entry("Đài trước", "", lambda: self.prev_video(), icon="list"),
                    Entry("Hẹn giờ tắt", f"< {self.sleep_label()} >", adj=self._sleep_adj, icon="clock"),
                    Entry("Dừng phát", "", self.stop, icon="power"),
                    Entry("Về màn hình chính", "", self.browse_home, icon="help")]
        fav = bool(self.cur) and self.store.is_fav(self.cur["id"])
        E = [Entry("Tiếp tục", "", self.close_pmenu, icon="play"),
             Entry("Âm lượng", f"< {self.disp.volume}% >", adj=self._vol_adj, icon="gear"),
             Entry("Chuyển sang Video" if self.music else "Chuyển sang Nhạc", "", self.switch_mode, icon="note")]
        if self.music:
            E.insert(1, Entry("Duyệt bài khác", "vẫn phát", self.browse, icon="search"))
        if self.ctx and (self.ctx_i > 0 or self.trail):
            E.append(Entry("Video trước", "", lambda: self.prev_video(), icon="list"))
        E.append(Entry("Phát lại từ đầu", "", self.restart_video, icon="clock"))
        E += self._mode_entries()
        E += [
            Entry("Video kế tiếp", "", lambda: self.next_video(), icon="list"),
            Entry("Bỏ yêu thích" if fav else "Thêm vào yêu thích", "", self._toggle_cur_fav, icon="star"),
            Entry("Video của kênh", "", self._pm_channel, icon="web"),
            Entry("Dừng phát" if self.music else "Về danh sách", "", self.stop, icon="power" if self.music else "search"),
            Entry("Về màn hình chính", "", self.browse_home if self.music else self.go_home, icon="help"),
        ]
        return E

    def _pm_channel(self):
        with self.lock:
            it = self.cur
            if not it:
                return
            self.stop()
            self.open_channel(it)

    def _async_menu(self, head, text, work):
        with self.lock:
            self.token += 1
            tok = self.token
            self.view, self.loading_item = "loading", None
            self._publish(render_message(head, text, hint="Bấm núm để hủy"))

        def run():
            try:
                res, err = work(), None
            except Exception as e:
                res, err = None, clean(e)
            with self.lock:
                if tok != self.token:
                    return
                if res is None:
                    self.show_message("Có lỗi", err)
                elif not res[1]:
                    self.show_message("Không có kết quả", text)
                else:
                    title, items = res
                    self.open(Menu(title, lambda: self.video_entries(items), "video"))
        threading.Thread(target=run, daemon=True).start()

    def open_channel(self, item):
        def work():
            url, name = channel_of(item["id"])
            if not url:
                raise ValueError("Không tìm thấy kênh của video này")
            return name or item.get("channel") or "Kênh", yt_channel(url)
        self._async_menu("Đang mở kênh…", item.get("channel") or item.get("title", ""), work)

    def _foryou_seeds(self):
        s = self.store.d
        hist = list(s["history"])[:FORYOU_SEEDS]
        favs = list(s["fav"])
        random.shuffle(favs)
        seeds, seen = [], set()
        for x in hist[:2] + favs[:2] + hist[2:] + favs[2:]:
            if x["id"] not in seen:
                seen.add(x["id"])
                seeds.append(x)
            if len(seeds) >= FORYOU_SEEDS:
                break
        return seeds

    def _foryou_build(self, seeds):
        def one(x):
            try:
                return related_videos(x["id"])
            except Exception as e:
                print("[foryou]", clean(e))
                return []
        with ThreadPoolExecutor(max_workers=len(seeds)) as ex:
            lists = list(ex.map(one, seeds))
        seen = {x["id"] for x in self.store.d["history"]} | {x["id"] for x in seeds}
        out, got = [], set()
        for fresh_only in (True, False):
            for row in zip_longest(*lists):
                for it in row:
                    if it and it["id"] not in got and (not fresh_only or it["id"] not in seen):
                        got.add(it["id"])
                        out.append(it)
            if out:
                break
        out = out[:PLAYLIST_MAX]
        self.foryou = (clock(), out)
        return "Dành cho bạn", out

    def open_foryou(self):
        hit = self.foryou
        if hit and hit[1] and clock() - hit[0] < FORYOU_TTL:
            self.open(Menu("Dành cho bạn", lambda: self.video_entries(hit[1]), "video"))
            return
        seeds = self._foryou_seeds()
        if not seeds:
            self.show_message("Dành cho bạn", "Hãy xem hoặc lưu vài video, mình sẽ gợi ý theo đó.")
            return
        self._async_menu("Đang tìm gợi ý…", "Dành cho bạn", lambda: self._foryou_build(seeds))

    def open_clock(self):
        with self.lock:
            self.view = "clock"
            self.stack[-1].editing = False
            self.page, self.month_off = PAGE_CLOCK, 0
            self.clock_sig = None
            self.disp.set_night(True)
            self._clock_refresh()

    def city(self):
        name = self.store.d.get("city_name")
        return next((i for i, c in enumerate(CITIES) if c[0] == name), 0)

    def _clock_key(self, k):
        if k in ("u", "d"):
            self.page = (self.page + (1 if k == "d" else -1)) % CLOCK_PAGES
            self.month_off = 0
        elif self.page == PAGE_CALENDAR:
            self.month_off += 1 if k == "r" else -1
        self.idle_at = clock()
        self.disp.set_night(self.page == PAGE_CLOCK)
        self.clock_sig = None
        self._clock_refresh()

    def _clock_refresh(self):
        t = time.localtime()
        w, city = self.weather, self.city()
        sig = (self.page, self.month_off, t.tm_min, t.tm_hour, t.tm_mday, id(w), BATT[0],
               int(clock()) if self.page == PAGE_PC else 0)
        if sig != self.clock_sig:
            self.clock_sig = sig
            if self.page == PAGE_WEATHER:
                img = render_forecast(w, city)
            elif self.page == PAGE_CALENDAR:
                img = render_calendar(t, self.month_off)
            elif self.page == PAGE_PC:
                img = render_pc(self.pc_stats, list(self.pc_hist))
            else:
                img = render_clock(t, w, city)
            self._publish(img)
        if clock() - self.weather_at > WEATHER_TTL and not self.weather_busy:
            self.weather_busy = True
            threading.Thread(target=self._weather_work, args=(city,), daemon=True).start()

    def _weather_work(self, city):
        try:
            w = fetch_weather(city)
        except Exception as e:
            print("[weather]", clean(e))
            w = None
        with self.lock:
            self.weather_busy = False
            if city != self.city():
                self.weather_at = -1e9
            elif w:
                self.weather, self.weather_at = w, clock()
            else:
                self.weather_at = clock() - WEATHER_TTL + 60
            if self.view == "clock":
                self.clock_sig = None
                self._clock_refresh()

    def _sample_pc(self):
        if psutil is None:
            return
        now, net = clock(), psutil.net_io_counters()
        mem = psutil.virtual_memory()
        cpu = psutil.cpu_percent(None)
        down = up = 0.0
        if self.pc_net and 0 < now - self.pc_net[0] < 3:
            dt = now - self.pc_net[0]
            down = (net.bytes_recv - self.pc_net[1]) / dt
            up = (net.bytes_sent - self.pc_net[2]) / dt
        else:
            self.pc_hist.clear()
        self.pc_net = (now, net.bytes_recv, net.bytes_sent)
        self.pc_stats = {"cpu": cpu, "ram": mem.percent, "used": (mem.total - mem.available) / 2 ** 30,
                         "total": mem.total / 2 ** 30, "disk": psutil.disk_usage(str(Path(__file__).anchor)).percent,
                         "down": down, "up": up}
        self.pc_hist.append(cpu)

    def _toggle_cur_fav(self):
        if self.cur and not is_radio(self.cur):
            on = self.store.toggle_fav(self.cur)
            self.toast("Đã thêm yêu thích" if on else "Đã bỏ yêu thích")

    def set_results(self, q, res):
        self.results, self.results_q = res, q
        self.store.add_search(q)

    def open_results(self):
        with self.lock:
            self.token += 1
            res, q = list(self.results), self.results_q
            m = Menu(f"Tìm: {q}" if q else "Kết quả", lambda: self.video_entries(res), "video")
            m.empty = "Chưa có video nào ở đây"
            self.open(m)

    def search_async(self, q):
        with self.lock:
            self.token += 1
            tok = self.token
            self.view, self.loading_item = "loading", None
            self._publish(render_message("Đang tìm kiếm…", q, hint="Bấm núm để hủy"))

        def work():
            try:
                res, err = yt_search(q), None
            except Exception as e:
                res, err = None, clean(e)
            with self.lock:
                if tok != self.token:
                    return
                if res is None:
                    self.show_message("Lỗi tìm kiếm", err)
                elif not res:
                    self.show_message("Không có kết quả", q)
                else:
                    self.set_results(q, res)
                    self.open_results()
        threading.Thread(target=work, daemon=True).start()

    def _cancel(self):
        self.gen += 1
        self._seek_discard()
        self.token += 1
        self.note_id += 1
        old, self.procs = self.procs, []
        self.paused = False
        self.disp.reset(self._new_msess(), active=False, audio=False)
        self.cond.notify_all()
        threading.Thread(target=kill_all, args=(old,), daemon=True).start()
        return self.gen

    def play(self, item, ctx=None, idx=0, start=0.0, quiet=False):
        with self.lock:
            self._remember()
            resume = self.store.d.get("resume") or {}
            saved = resume.get(item["id"], 0)
            if saved and 0 < (item.get("dur") or 0) < RESUME_MIN_DUR:
                resume.pop(item["id"], None)
                self.store.save()
            quiet = quiet and self.bg
            self.resume_note = ""
            if not start and saved:
                start = max(0, saved - 3)
                self.resume_note = f"Xem tiếp từ {fmt_time(start)}"
            self.last_item = item
            tok = self.token
            gen = self._cancel()
            if quiet:
                self.token = tok
            if ctx is not None:
                if list(ctx) != self.ctx:
                    self.played, self.trail = set(), []
                self.ctx, self.ctx_i = list(ctx), idx
            self.played.add(item["id"])
            self.next_pick = None
            self.cur, self.pos = item, start
            if not quiet:
                self.bg, self.loading_item, self.pm, self.kb = False, item, None, None
            self.music = quiet or is_radio(item) or self.store.d.get("mode") == "music"
            self.mnote_until = 0.0
            if item["id"] != self.seg_vid or not start:
                self.seg_vid, self.seg_done = item["id"], set()
            if is_radio(item):
                self.segments = []
            else:
                self._load_segments(item["id"])
            self.osd_until = 0.0
            self.shown = False
            self.hud_key = None
            if not is_radio(item):
                self.store.add_history(item)
            self.disp.set_layer(0, None)
            self.disp.set_layer(1, None)
            if quiet:
                self.toast(f"Đang phát: {item.get('title', '')}", 2.5)
            else:
                self.view = "loading"
                self._publish(render_loading(item, self.music))
        threading.Thread(target=self._run, args=(gen, item, start), daemon=True).start()

    def play_from_queue(self, i):
        with self.lock:
            if 0 <= i < len(self.queue):
                self.play(self.queue.pop(i))

    def stop(self):
        with self.lock:
            self._remember()
            self._cancel()
            self.cur, self.pm, self.view = None, None, "menu"
            self.shown = self.bg = False
            self.disp.set_layer(0, None)
            self.disp.set_layer(1, None)
            self._show_menu()

    def next_video(self, auto=False, failed=False):
        with self.lock:
            last = self.last_item
            if is_radio(last) and self.ctx:
                i = (self.ctx_i + 1) % len(self.ctx)
                self.play(self.ctx[i], ctx=self.ctx, idx=i, quiet=self.bg)
                return
            if auto and not failed and last and self.store.d.get("repeat") == "one":
                self.play(last, quiet=self.bg)
                return
            if self.queue:
                self.play(self.queue.pop(0), quiet=self.bg)
                return
            i = self._peek_next()
            if i is not None:
                if self.store.d.get("shuffle"):
                    self.trail = (self.trail + [self.ctx_i])[-100:]
                    if all(x["id"] in self.played for x in self.ctx):
                        self.played = set()
                self.play(self.ctx[i], ctx=self.ctx, idx=i, quiet=self.bg)
                return
            if self.bg:
                if last and self.store.d.get("related", True):
                    self._related_background(last)
                else:
                    self._end_background()
                return
            self.stop()
            if last and self.store.d.get("related", True):
                self._play_related(last)
            elif not auto:
                self.show_message("Hết danh sách", "Không còn video tiếp theo.")

    def _fresh_related(self, item):
        found = related_videos(item["id"])
        seen = {x["id"] for x in self.store.d["history"]}
        return [x for x in found if x["id"] not in seen] or found

    def _play_related(self, item):
        with self.lock:
            self.token += 1
            tok = self.token
            self.view, self.loading_item = "loading", None
            self._publish(render_message("Đang tìm bài liên quan…", item.get("title", ""),
                                         hint="Bấm núm để hủy"))

        def work():
            try:
                found = self._fresh_related(item)
            except Exception as e:
                print("[mix]", clean(e))
                found = []
            with self.lock:
                if tok != self.token:
                    return
                if found:
                    self.play(found[0], ctx=found, idx=0)
                else:
                    self.show_message("Hết danh sách", "Không tìm được bài liên quan.")
        threading.Thread(target=work, daemon=True).start()

    def _related_background(self, item):
        tok = self.token
        gen = self._cancel()
        self.token = tok

        def work():
            try:
                found = self._fresh_related(item)
            except Exception as e:
                print("[mix]", clean(e))
                found = []
            with self.lock:
                if gen != self.gen or not self.bg:
                    return
                if found:
                    self.play(found[0], ctx=found, idx=0, quiet=True)
                else:
                    self._end_background()
        threading.Thread(target=work, daemon=True).start()

    def prev_video(self):
        with self.lock:
            if is_radio(self.cur) and self.ctx:
                i = (self.ctx_i - 1) % len(self.ctx)
            elif self.store.d.get("shuffle") and self.trail:
                i = self.trail.pop()
            else:
                i = self.ctx_i - 1
            if self.ctx and 0 <= i < len(self.ctx):
                self.play(self.ctx[i], ctx=self.ctx, idx=i, quiet=self.bg)

    def toggle_pause(self):
        with self.lock:
            if self.view == "pmenu":
                self.close_pmenu()
                return
            if self.view != "player" and not self.bg:
                return
            self.paused = not self.paused
            self.disp.ctrl(b"Z", bytes([1 if self.paused else 0]))
            self.osd_until = clock() + OSD_SECONDS
            self.osd_ver += 1
            self.cond.notify_all()
        self._hud_update()

    def open_pmenu(self):
        with self.lock:
            self._seek_discard()
            self.view = "pmenu"
            self.paused = True
            self.disp.ctrl(b"Z", b"\x01")
            self.osd_ver += 1
            self.pm = Menu("Đang phát", self._pm_entries, chev=False)
            self.cond.notify_all()
            self._render_current()

    def close_pmenu(self):
        with self.lock:
            if self.view != "pmenu":
                return
            self.view, self.paused = "player", False
            self.disp.ctrl(b"Z", b"\x00")
            if not self.music:
                self._repush()
            self.osd_until = clock() + OSD_SECONDS
            self.hud_key = None
            self.osd_ver += 1
            self.cond.notify_all()
        self._hud_update()

    def seek(self, delta=None, to=None):
        with self.lock:
            if not self._audible() or is_radio(self.cur):
                return
            bg = self.bg
            was_menu = self.view == "pmenu"
            dur = self.cur.get("dur") or 0
            pos = max(0.0, to if to is not None else self.pos + delta)
            if dur:
                pos = min(pos, max(0.0, dur - 3))
            tok = self.token
            gen = self._cancel()
            if bg:
                self.token = tok
                self.pos = pos
            else:
                self.pos, self.view, self.pm = pos, "player", None
            self.osd_until = clock() + OSD_SECONDS
            self.hud_key = None
            cur = self.cur
        if was_menu and not self.music:
            self._repush()
        if not bg:
            self._note(f"Tua đến {fmt_time(pos)}…")
        self._hud_update()
        threading.Thread(target=self._run, args=(gen, cur, pos), daemon=True).start()

    def _run_radio(self, gen, item, start):
        pos, tries = start, 0
        while True:
            began = clock()
            n, _ = self._play_once(gen, item, pos)
            with self.lock:
                if gen != self.gen:
                    return
                pos = self.pos
            if n and clock() - began > 30:
                tries = 0
            tries += 1
            if tries > RADIO_RETRIES:
                break
            self._note("Mất kết nối, đang nối lại…", 3)
            time.sleep(2)
            if gen != self.gen:
                return
        with self.lock:
            if gen == self.gen:
                self._fail("Không nghe được đài này. Link có thể đã đổi, sửa trong radio.json.")

    def _run(self, gen, item, start):
        if is_radio(item):
            self._run_radio(gen, item, start)
            return
        pos, tries = start, 0
        while True:
            n, err = self._play_once(gen, item, pos)
            with self.lock:
                if gen != self.gen:
                    return
                end = self.pos
            if n == 0:
                with self.lock:
                    if gen == self.gen:
                        self._fail(err or "Không nhận được hình từ YouTube.")
                return
            dur = item.get("dur") or 0
            if dur and end < dur - 8 and tries < 2:
                tries += 1
                pos = end
                with self.lock:
                    if gen != self.gen:
                        return
                self._note("Mất kết nối, đang thử lại…")
                continue
            break
        with self.lock:
            if gen == self.gen:
                if self.store.d.get("autonext", True):
                    self.next_video(auto=True)
                elif self.bg:
                    self._end_background()
                else:
                    self.stop()

    def _fail(self, err):
        self._remember()
        bg, tok = self.bg, self.token
        self._cancel()
        self.cur = None
        self.shown = False
        self.mnote_until = 0.0
        self.disp.set_layer(0, None)
        self.disp.set_layer(1, None)
        self.fail_streak += 1
        has_next = bool(self.queue) or self._peek_next() is not None
        if bg:
            self.token = tok
            if has_next and self.store.d.get("autonext", True) and self.fail_streak < MAX_FAILS:
                t = threading.Timer(3.0, self._skip_failed_bg, (self.gen,))
                t.daemon = True
                t.start()
            else:
                self.bg, self.fail_streak = False, 0
            self.toast("Không phát được bài này", 2.5)
            return
        if not (has_next and self.store.d.get("autonext", True) and self.fail_streak < MAX_FAILS):
            self.fail_streak = 0
            self.show_message("Không phát được", err)
            return
        self.show_message("Không phát được", f"{err}\nĐang chuyển bài kế…", hint="Bấm nút bất kỳ để hủy")
        t = threading.Timer(3.0, self._skip_failed, (self.token,))
        t.daemon = True
        t.start()

    def _skip_failed_bg(self, gen):
        with self.lock:
            if gen == self.gen and self.bg:
                self.next_video(auto=True, failed=True)

    def _skip_failed(self, tok):
        with self.lock:
            if tok == self.token and self.view == "msg":
                self.next_video(auto=True, failed=True)

    def _play_once(self, gen, item, start):
        if self.music:
            return self._attempt_music(gen, item, start)
        key = (item["id"], self.preset()[1])
        n, err = self._attempt(gen, item, start, True)
        if not n and gen == self.gen and _cached(key):
            forget_stream(key)
            n, err = self._attempt(gen, item, start, True)
        if not n and gen == self.gen:
            forget_stream(key)
            n, err = self._attempt(gen, item, start, False)
        return n, err

    def _attempt(self, gen, item, start, direct):
        vid = item["id"]
        _, src_h, fps, q = self.preset()
        aurl = ahdr = None
        try:
            if direct:
                url, hdr, aurl, ahdr, sfps = resolve_stream(vid, src_h)
                fps = pick_fps(sfps, fps)
                if gen != self.gen:
                    return 0, ""
                print("[play]", vid, "direct", f"từ {start:.0f}s" if start else "",
                      f"({src_h}p, {fps}fps, q{q})")
                yt, ff = start_direct(url, hdr, start, fps, q)
            else:
                print("[play]", vid, "pipe", f"từ {start:.0f}s" if start else "",
                      f"({src_h}p, {fps}fps, q{q})")
                yt, ff = start_pipe(vid, start, fps, src_h, q)
        except Exception as e:
            return 0, clean(str(e).replace("ERROR:", ""))
        sources = audio_sources(vid, start, AUDIO_RATE, (vid, src_h),
                                lambda: resolve_stream(vid, src_h)[2:4],
                                (aurl, ahdr) if aurl else None)
        procs = [p for p in (yt, ff) if p]
        with self.lock:
            if gen != self.gen:
                kill_all(procs)
                return 0, ""
            self.procs = procs
        ms = None
        yt_err, ff_err = [], []
        if yt:
            threading.Thread(target=drain, args=(yt, "yt-dlp", yt_err), daemon=True).start()
        threading.Thread(target=drain, args=(ff, "ffmpeg", ff_err), daemon=True).start()
        gate = threading.Event()
        pump = AudioPump(self, gen, None, sources, gate=gate, start=start, dur=item.get("dur") or 0)
        pump.launch()

        period_ms = 1000.0 / fps
        cap = max(30, int(fps * 4))
        qf, cv, eof = deque(), threading.Condition(), [False]

        def reader():
            try:
                for jpg in jpeg_frames(ff.stdout):
                    with cv:
                        while len(qf) >= cap and gen == self.gen:
                            cv.wait(0.1)
                        if gen != self.gen:
                            return
                        qf.append(jpg)
                        cv.notify_all()
            except Exception:
                pass
            finally:
                with cv:
                    eof[0] = True
                    cv.notify_all()

        threading.Thread(target=reader, daemon=True).start()

        n, last_pts, tlog = 0, 0, clock()
        vt0 = clock()
        try:
            while True:
                if gen != self.gen:
                    return n, ""
                with cv:
                    while not qf and not eof[0] and gen == self.gen:
                        cv.wait(0.1)
                    if gen != self.gen:
                        return n, ""
                    if not qf:
                        break
                    jpg = qf.popleft()
                    cv.notify_all()
                pts = int(n * period_ms)
                if clock() - tlog >= 1.0:
                    tlog = clock()
                    print(f"[send] pc_qf={len(qf)} out_q={len(self.disp.q)} "
                          f"lead={pts - self.dev_ms_for(ms)}ms")
                while gen == self.gen and (pts > self.dev_ms_for(ms) + VIDEO_LEAD_MS or
                                           pts > (clock() - vt0) * 1000 + VIDEO_LEAD_MS):
                    time.sleep(0.01)
                if gen != self.gen:
                    return n, ""
                if n == 0:
                    while gen == self.gen and not pump.ready.wait(0.1):
                        pass
                    with self.lock:
                        if gen != self.gen:
                            return n, ""
                        ms = pump.sess = self._new_msess()
                        self.ms_start = start
                        self.disp.reset(ms, active=True, audio=True, rate=AUDIO_RATE, video=True)
                        if self.paused:
                            self.disp.ctrl(b"Z", b"\x01")
                        if self.view == "loading":
                            self.view = "player"
                        self.shown = True
                        self.osd_until = clock() + OSD_SECONDS
                        self.hud_key = None
                        if self.view == "player":
                            self.disp.ctrl(b"W")
                    gate.set()
                    self._after_start()
                    if pump.failed:
                        self._note("Không lấy được tiếng", 3)
                    self._hud_update()
                    t_ack = clock()
                    while gen == self.gen and self.acked != ms and clock() - t_ack < 3.0:
                        time.sleep(0.01)
                    if gen != self.gen:
                        return n, ""
                    vt0 = clock()
                if len(jpg) > MAX_TFRAME:
                    try:
                        im = Image.open(io.BytesIO(jpg))
                        im.load()
                        for qq in (60, 45, 30):
                            b = io.BytesIO()
                            im.save(b, "JPEG", quality=qq)
                            if b.tell() <= MAX_TFRAME:
                                jpg = b.getvalue()
                                break
                    except Exception:
                        pass
                if len(jpg) <= MAX_TFRAME:
                    UDP.video(ms, pts, jpg)
                n += 1
                last_pts = pts
            if n:
                time.sleep(0.3)
                self.disp.ctrl(b"E", struct.pack(">H", ms))
                last_ms, last_t = -1, clock()
                while gen == self.gen:
                    d = self.dev_ms_for(ms)
                    if d >= last_pts:
                        break
                    if d != last_ms or self.paused:
                        last_ms, last_t = d, clock()
                    elif clock() - last_t > 8.0:
                        break
                    time.sleep(0.05)
        finally:
            kill_all(procs)
            if pump:
                pump.stop()
        err = next((l for l in reversed(yt_err) if "ERROR" in l), None) or (ff_err[-1] if ff_err else "")
        return n, clean(err.replace("ERROR:", ""))

    def _attempt_music(self, gen, item, start):
        vid, err0 = item["id"], ""
        first = None
        if is_radio(item):
            url = item["url"]
            sources = [("radio", lambda at: start_radio(url, MUSIC_RATE), RADIO_TIMEOUT)]
        else:
            try:
                first = resolve_audio(vid)
            except Exception as e:
                err0 = clean(str(e).replace("ERROR:", ""))
                print("[music]", err0)
            sources = audio_sources(vid, start, MUSIC_RATE, (vid, "a"), lambda: resolve_audio(vid), first)
        print("[play]", vid, "nhạc", f"từ {start:.0f}s" if start else "", f"({MUSIC_RATE} Hz)")
        with self.lock:
            if gen != self.gen:
                return 0, ""
            ms = self._new_msess()
            self.ms_start = start
            self.disp.reset(ms, active=True, audio=True, rate=MUSIC_RATE)
            if self.paused:
                self.disp.ctrl(b"Z", b"\x01")
        bps = MUSIC_RATE * 2
        pump = AudioPump(self, gen, ms, sources, bps, start=start, dur=item.get("dur") or 0)
        pump.launch()
        try:
            t_ack = clock()
            while gen == self.gen and self.acked != ms and clock() - t_ack < 3.0:
                time.sleep(0.01)
            with self.lock:
                if gen != self.gen:
                    return 0, ""
                if self.view == "loading" and not self.bg:
                    self.view = "player"
                self.shown = True
                self.hud_key = None
            self._after_start()
            self._hud_update()
            while gen == self.gen and not pump.done.wait(0.1):
                pass
            total = pump.total
            if gen == self.gen and total:
                end_ms = total * 1000 // bps
                last_ms, last_t = -1, clock()
                while gen == self.gen:
                    d = self.dev_ms_for(ms)
                    if d >= end_ms - 300:
                        break
                    if d != last_ms or self.paused:
                        last_ms, last_t = d, clock()
                    elif clock() - last_t > 8.0:
                        break
                    time.sleep(0.05)
        finally:
            pump.stop()
        total = pump.total
        return total, "" if total else (err0 or "Không lấy được âm thanh từ YouTube.")

    def get_list(self, name):
        s = self.store.d
        return {"results": self.results, "queue": self.queue, "fav": s["fav"],
                "history": s["history"]}.get(name, [])

    def find(self, vid, name):
        for lst in (self.get_list(name), self.results, self.queue, self.store.d["fav"],
                    self.store.d["history"]):
            for it in lst:
                if it["id"] == vid:
                    return it, lst
        return None, []

    def _fill_meta(self, item):
        try:
            info = yt_meta(item["id"])
            item.update(title=info.get("title") or item["title"],
                        channel=info.get("channel") or info.get("uploader") or "",
                        dur=int(info.get("duration") or 0))
            self.store.add_history(item)
        except Exception as e:
            print("[meta]", clean(e))

    def _set_volume(self, v):
        self.disp.set_volume(v)
        self.store.d["volume"] = self.disp.volume
        self.store.save()
        with self.lock:
            if self.view == "pmenu":
                self._render_current()
            elif self.view == "menu" and self.stack[-1].title == "Cài đặt":
                self._render_current()
        return {"ok": True, "volume": self.disp.volume}

    def api(self, name, q):
        if name not in ("state", "list", "radio"):
            self.wake()
        if name == "go":
            return self._api_go(q.get("q", "").strip())
        if name == "list":
            lst = self.get_list(q.get("name", "results"))
            return {"items": [dict(x, fav=self.store.is_fav(x["id"])) for x in lst],
                    "q": self.results_q}
        if name in ("play", "queue", "fav"):
            with self.lock:
                it, lst = self.find(q.get("id", ""), q.get("list", "results"))
                if not it:
                    return {"error": "Không tìm thấy video"}
                if name == "play":
                    if lst is self.queue:
                        self.queue.remove(it)
                        self.play(it)
                    else:
                        self.play(it, ctx=lst, idx=lst.index(it))
                elif name == "queue":
                    self.queue.append(slim(it))
                else:
                    self.store.toggle_fav(it)
                self._render_current()
            return {"ok": True}
        if name in ("qmove", "qdel", "qclear"):
            with self.lock:
                if name == "qclear":
                    self.queue_clear()
                else:
                    i = int(q.get("i", -1))
                    if not (0 <= i < len(self.queue) and self.queue[i]["id"] == q.get("id")):
                        return {"error": "Hàng đợi đã thay đổi"}
                    if name == "qdel":
                        self.queue_remove(i)
                    else:
                        self.queue_move(i, 1 if q.get("d") == "1" else -1)
                self._render_current()
            return {"ok": True}
        if name == "radio":
            return {"items": [x["title"] for x in radio_items()]}
        if name == "radioplay":
            stations = radio_items()
            i = int(q.get("i", -1))
            if not 0 <= i < len(stations):
                return {"error": "Không tìm thấy đài"}
            self.play(stations[i], ctx=stations, idx=i)
            return {"ok": True}
        if name == "mode":
            self.set_mode(q.get("v", ""))
            return {"ok": True}
        if name == "sleep":
            self.set_sleep(int(q.get("v", 0)))
            return {"ok": True}
        if name == "clearhist":
            self.clear_history()
            return {"ok": True}
        if name == "ctl":
            return self._api_ctl(q)
        if name == "bright":
            self.disp.set_bright(q.get("v", 200))
            self.store.d["bright"] = self.disp.bright
            self.store.save()
            return {"ok": True}
        if name == "volume":
            if "d" in q:
                return self._set_volume(self.disp.volume + int(float(q["d"])))
            return self._set_volume(q.get("v", 70))
        if name == "state":
            return self._api_state()
        return {"error": "api không tồn tại"}

    def _api_go(self, q):
        if not q:
            return {"error": "Chưa nhập gì"}
        vid = extract_id(q)
        list_id = extract_list_id(q)
        if list_id:
            try:
                title, items = yt_playlist(list_id, vid)
            except Exception as e:
                print("[playlist]", clean(e))
                title, items = "", []
            if items:
                at = next((i for i, x in enumerate(items) if x["id"] == vid), 0)
                with self.lock:
                    self.results, self.results_q = items, title
                    self.play(items[at], ctx=items, idx=at)
                return {"type": "playlist", "count": len(items)}
            if not vid:
                return {"error": "Không đọc được playlist"}
        if vid:
            item = {"id": vid, "title": "Đang lấy thông tin…", "channel": "", "dur": 0}
            threading.Thread(target=self._fill_meta, args=(item,), daemon=True).start()
            self.play(item, ctx=[item], idx=0)
            return {"type": "play"}
        res = yt_search(q)
        with self.lock:
            self.set_results(q, res)
            if res and self.view in ("menu", "msg", "loading"):
                self.open_results()
        return {"type": "results", "count": len(res)}

    def _api_ctl(self, q):
        c = q.get("cmd")
        if c == "pause":
            self.toggle_pause()
        elif c == "seek":
            self.seek(delta=float(q.get("d", 0)))
        elif c == "seekto":
            self.seek(to=float(q.get("t", 0)))
        elif c == "next":
            self.next_video()
        elif c == "prev":
            self.prev_video()
        elif c == "stop":
            self.stop()
        elif c == "fav":
            with self.lock:
                if self.cur and not is_radio(self.cur):
                    self.store.toggle_fav(self.cur)
                    self._render_current()
        return {"ok": True}

    def _api_state(self):
        with self.lock:
            c = self.cur
            return {"playing": bool(c) and (self.bg or self.view in ("player", "pmenu", "loading")),
                    "view": self.view, "id": c["id"] if c else "",
                    "title": c["title"] if c else "", "channel": c.get("channel", "") if c else "",
                    "pos": self.pos, "dur": (c.get("dur") or 0) if c else 0,
                    "paused": self.paused, "fav": bool(c) and self.store.is_fav(c["id"]),
                    "queue": len(self.queue), "bright": self.disp.bright,
                    "volume": self.disp.volume, "mode": self.store.d.get("mode", "video"),
                    "sleep": self.sleep_min, "sleep_left": self.sleep_label() if self.sleep_at else "",
                    "battery": BATT[0],
                    "missing": [{"name": n, "why": w, "how": h} for n, w, h in MISSING]}


PAGE = r"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ESP32-S3 YouTube</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%23ff453a'/%3E%3Cpath d='M12 9v14l12-7z' fill='white'/%3E%3C/svg%3E">
<style>
:root{--bg:#0d1320;--panel:#161f31;--line:#26324b;--txt:#e8edf6;--dim:#8794ae;--hi:#ffb54a;--hi-ink:#1b1204}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font:15px/1.4 system-ui,"Segoe UI",Roboto,sans-serif;padding-bottom:265px}
header{position:sticky;top:0;z-index:5;background:var(--bg);padding:12px 14px 0;border-bottom:1px solid var(--line)}
.search{display:flex;gap:8px}
input[type=text]{flex:1;min-width:0;padding:12px 14px;border-radius:10px;border:1px solid var(--line);background:var(--panel);color:var(--txt);font-size:16px}
input[type=text]:focus-visible,button:focus-visible{outline:2px solid var(--hi);outline-offset:2px}
button{border:1px solid var(--line);border-radius:10px;padding:10px 14px;background:var(--panel);color:var(--txt);font:inherit;cursor:pointer}
button:hover{border-color:var(--dim)}
button.hi{background:var(--hi);border-color:var(--hi);color:var(--hi-ink);font-weight:600}
.tabs{display:flex;gap:4px;margin-top:10px;overflow-x:auto}
.tab{border:0;border-bottom:2px solid transparent;border-radius:0;background:none;color:var(--dim);padding:8px 12px}
.tab.on{color:var(--txt);border-color:var(--hi)}
main{padding:10px 14px;max-width:860px;margin:0 auto}
.card{display:flex;gap:12px;padding:10px 0;border-bottom:1px solid var(--line)}
.card img{width:150px;aspect-ratio:16/9;object-fit:cover;border-radius:8px;background:var(--panel);flex:none}
.meta{min-width:0;display:flex;flex-direction:column;gap:3px}
.meta b{font-weight:600;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.dim{color:var(--dim);font-size:13px}
.acts{display:flex;gap:6px;margin-top:6px;flex-wrap:wrap}
.acts button{padding:6px 10px;font-size:13px}
#now{position:fixed;left:0;right:0;bottom:0;background:var(--panel);border-top:1px solid var(--line);padding:10px 14px calc(10px + env(safe-area-inset-bottom))}
#now .in{max-width:860px;margin:0 auto}
#nt{font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bar{display:flex;align-items:center;gap:8px;margin:6px 0}
.bar input{flex:1;accent-color:var(--hi)}
.ctl{display:flex;gap:6px;align-items:center;flex-wrap:wrap}
.sl{display:grid;grid-template-columns:64px 1fr 44px;align-items:center;gap:8px;margin-top:8px;color:var(--dim);font-size:13px}
.sl .lb{width:64px;flex:none}
.sl input[type=range]{width:100%;min-width:0;accent-color:var(--hi)}
.sl button{padding:4px 0;width:40px;font-size:18px;line-height:1.2;flex:none}
.sl .val{text-align:right}
#warn{margin:10px auto;max-width:832px;padding:10px 14px;border:1px solid var(--hi);border-radius:10px;font-size:13px;overflow-wrap:anywhere}
#warn code{display:block;color:var(--dim);margin-bottom:6px}
.opts{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-top:8px;color:var(--dim);font-size:13px}
.opts select{margin-left:6px;padding:6px 8px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--txt);font:inherit}
@media (max-width:480px){.card img{width:118px}}
.pg{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:10px;margin-top:10px}
.ph{position:relative}
.ph img{width:100%;aspect-ratio:320/170;object-fit:cover;border-radius:8px;background:var(--panel);display:block}
.ph button{position:absolute;right:4px;top:4px;padding:2px 8px;font-size:12px}
@media (prefers-reduced-motion:no-preference){button{transition:border-color .15s}}
#lock{position:fixed;inset:0;z-index:20;background:var(--bg);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px}
#lock[hidden]{display:none}
#lock input{padding:12px;width:180px;text-align:center;font-size:24px;border-radius:10px;border:1px solid var(--line);background:var(--panel);color:var(--txt)}
</style></head><body>
<form id="lock" hidden><b>Nhập mã PIN trên màn hình thiết bị</b>
<input id="pin" type="password" inputmode="numeric" maxlength="4" autocomplete="off" aria-label="Mã PIN">
<button class="hi" type="submit">Mở</button><span class="dim" id="pm">Thiết bị: Điều khiển web</span></form>
<header>
 <div class="search"><input type="text" id="q" placeholder="Tìm video, dán link video hoặc playlist" enterkeyhint="search" autocomplete="off">
 <button class="hi" id="go">Tìm</button></div>
 <div class="tabs">
  <button class="tab on" data-t="results">Kết quả</button><button class="tab" data-t="queue">Hàng đợi</button>
  <button class="tab" data-t="radio">Radio</button><button class="tab" data-t="fav">Yêu thích</button><button class="tab" data-t="history">Đã xem</button><button class="tab" data-t="photos">Ảnh</button>
 </div>
</header>
<div id="warn" hidden></div>
<main id="list"><p class="dim">Gõ từ khóa để tìm video. Kết quả cũng hiện trên màn hình thiết bị.</p></main>
<div id="now"><div class="in">
 <div id="nt">Chưa phát gì</div><div class="dim" id="nc"></div>
 <div class="bar"><span class="dim" id="tp">0:00</span><input type="range" id="prog" min="0" max="1" value="0" step="1"><span class="dim" id="td">0:00</span></div>
 <div class="ctl">
  <button data-c="prev" title="Video trước">Trước</button>
  <button data-c="seek&d=-30">-30s</button>
  <button class="hi" id="pp" data-c="pause">Tạm dừng</button>
  <button data-c="seek&d=30">+30s</button>
  <button data-c="next">Kế tiếp</button>
  <button data-c="stop">Dừng</button>
  <button id="fv" data-c="fav">Lưu</button>
 </div>
 <div class="sl"><span class="lb">Âm lượng</span>
  <input type="range" id="vol" min="0" max="100" step="1" value="50" aria-label="Âm lượng">
  <span class="val" id="vl">50%</span></div>
 <div class="sl"><span class="lb">Độ sáng</span>
  <input type="range" id="br" min="0" max="255" step="1" value="205" aria-label="Độ sáng">
  <span class="val" id="bl">80%</span></div>
 <div class="opts">
  <label>Chế độ<select id="md"><option value="video">Video</option><option value="music">Nhạc</option></select></label>
  <label>Hẹn giờ tắt<select id="sp"><option value="0">Tắt</option><option value="15">15 phút</option><option value="30">30 phút</option><option value="60">60 phút</option></select></label>
  <span id="sl"></span><span id="bat"></span>
 </div>
</div></div>
<script>
const $=s=>document.querySelector(s);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=s=>{s=Math.max(0,Math.floor(s||0));const h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=s%60;
 return (h?h+':'+String(m).padStart(2,'0'):m)+':'+String(x).padStart(2,'0')};
let tab='results',drag=false;
async function api(p){try{const r=await fetch('/api/'+p,{cache:'no-store'});
 if(r.status===401)document.querySelector('#lock').hidden=false;return await r.json()}catch(e){return{error:String(e)}}}
document.querySelector('#lock').onsubmit=async e=>{e.preventDefault();const p=document.querySelector('#pin');
 const r=await (await fetch('/login?pin='+encodeURIComponent(p.value),{cache:'no-store'})).json();p.value='';
 if(r.result==='ok'){document.querySelector('#lock').hidden=true;load();poll()}
 else document.querySelector('#pm').textContent=r.result==='locked'?'Sai quá nhiều lần, đợi 5 phút':r.result==='standby'?'Thiết bị đang tắt màn hình, bấm núm để bật rồi thử lại':'Sai mã PIN'};
function card(it,i){const id=esc(it.id);
 const q=tab==='queue'?`<button onclick="qop('qmove',${i},'${id}',-1)" aria-label="Đưa lên">▲</button>
 <button onclick="qop('qmove',${i},'${id}',1)" aria-label="Đưa xuống">▼</button>
 <button onclick="qop('qdel',${i},'${id}')">Xóa</button>`
 :`<button onclick="act('queue','${id}')">Thêm vào hàng đợi</button>`;
 return `<div class="card"><img loading="lazy" alt="" src="https://i.ytimg.com/vi/${id}/mqdefault.jpg"><div class="meta"><b>${esc(it.title)}</b>
 <span class="dim">${esc(it.channel||'')}${it.dur?' · '+fmt(it.dur):''}</span>
 <div class="acts"><button class="hi" onclick="act('play','${id}')">Phát</button>${q}
 <button onclick="act('fav','${id}')" aria-label="Yêu thích">${it.fav?'Bỏ Lưu':'Lưu'}</button></div></div></div>`}
async function loadRadio(){const r=await api('radio');if(tab!=='radio')return;
 $('#list').innerHTML=(r.items||[]).map((n,i)=>`<div class="card" style="align-items:center;justify-content:space-between"><b>${esc(n)}</b><button class="hi" onclick="radio(${i})">Nghe</button></div>`).join('')||'<p class="dim">radio.json chưa có đài nào.</p>'}
async function radio(i){await api('radioplay?i='+i);poll()}
async function load(){if(tab==='radio')return loadRadio();if(tab==='photos')return loadPhotos();const r=await api('list?name='+tab);const a=r.items||[];
 const clr=!a.length?'':tab==='queue'?`<button onclick="qop('qclear')">Xóa cả hàng đợi</button>`
 :tab==='history'?`<button onclick="clearHist()">Xóa lịch sử xem</button>`:'';
 $('#list').innerHTML=a.length?clr+a.map(card).join(''):'<p class="dim">Chưa có video nào ở đây.</p>'}
async function qop(op,i,id,d){await api(op+'?i='+i+'&id='+id+'&d='+d);load();poll()}
async function act(a,id){await api(a+'?id='+id+'&list='+tab);if(a!=='play')load();poll()}
async function clearHist(){if(!confirm('Xóa toàn bộ lịch sử xem?'))return;await api('clearhist');load()}
async function loadPhotos(){const r=await api('photos');if(tab!=='photos')return;const a=r.items||[];
 $('#list').innerHTML='<div class="card" style="flex-direction:column"><b>Thêm ảnh cho khung ảnh</b><span class="dim">Chọn ảnh, kéo để căn vị trí, kéo thanh để phóng to hoặc thu nhỏ. Khung xem trước đúng tỉ lệ màn hình thiết bị.</span><input type="file" id="pf" accept="image/*"></div><div id="crop"></div>'
 +(a.length?'<div class="pg">'+a.map(n=>`<div class="ph"><img loading="lazy" alt="" src="/api/photo?n=${encodeURIComponent(n)}"><button onclick="photoDel('${esc(n)}')">Xóa</button></div>`).join('')+'</div>':'<p class="dim">Chưa có ảnh nào trong khung.</p>');
 $('#pf').onchange=e=>{const f=e.target.files[0];if(f)startCrop(f)}}
async function photoDel(n){if(!confirm('Xóa ảnh này?'))return;await api('photodel?n='+encodeURIComponent(n));loadPhotos()}
function startCrop(f){const url=URL.createObjectURL(f),img=new Image();
 img.onerror=()=>{URL.revokeObjectURL(url);$('#crop').innerHTML='<p>Không đọc được ảnh này.</p>'};
 img.onload=()=>{
  const CW=640,CH=340,iw=img.naturalWidth,ih=img.naturalHeight;
  const lo=Math.min(CW/iw,CH/ih),cover=Math.max(CW/iw,CH/ih),hi=cover*4;
  let s=cover,x=CW/2,y=CH/2,d=null;
  $('#crop').innerHTML=`<div class="card" style="flex-direction:column;gap:8px"><b>Xem trước (đúng như trên thiết bị)</b>
  <canvas id="cc" width="${CW}" height="${CH}" style="width:100%;max-width:480px;aspect-ratio:320/170;border:1px solid var(--line);border-radius:8px;touch-action:none;cursor:grab;background:#000"></canvas>
  <div class="sl" style="width:100%;max-width:480px"><span class="lb">Phóng</span><input type="range" id="cz" min="0" max="100" step="1" aria-label="Phóng to"><span class="val" id="czv"></span></div>
  <div class="acts"><button class="hi" id="cs">Lưu vào khung ảnh</button><button id="cfit">Vừa khung</button><button id="cfill">Lấp đầy</button><button id="cx">Hủy</button></div>
  <span class="dim" id="cm"></span></div>`;
  const cc=$('#cc'),g=cc.getContext('2d'),cz=$('#cz');
  const draw=()=>{g.fillStyle='#000';g.fillRect(0,0,CW,CH);g.imageSmoothingQuality='high';
   g.drawImage(img,x-iw*s/2,y-ih*s/2,iw*s,ih*s);
   cz.value=hi>lo?Math.round((s-lo)/(hi-lo)*100):0;$('#czv').textContent=Math.round(s/cover*100)+'%'};
  const setS=v=>{s=Math.min(hi,Math.max(lo,v));draw()};
  cz.oninput=()=>setS(lo+(hi-lo)*cz.value/100);
  $('#cfit').onclick=()=>{s=lo;x=CW/2;y=CH/2;draw()};
  $('#cfill').onclick=()=>{s=cover;x=CW/2;y=CH/2;draw()};
  cc.onpointerdown=e=>{d=[e.clientX,e.clientY];cc.setPointerCapture(e.pointerId)};
  cc.onpointermove=e=>{if(!d)return;const k=CW/cc.getBoundingClientRect().width;
   x+=(e.clientX-d[0])*k;y+=(e.clientY-d[1])*k;d=[e.clientX,e.clientY];draw()};
  cc.onpointerup=cc.onpointercancel=()=>{d=null};
  cc.onwheel=e=>{e.preventDefault();setS(s*(e.deltaY<0?1.08:0.92))};
  $('#cx').onclick=()=>{URL.revokeObjectURL(url);$('#crop').innerHTML='';$('#pf').value=''};
  $('#cs').onclick=()=>{$('#cs').disabled=true;$('#cm').textContent='Đang lưu…';
   cc.toBlob(async b=>{try{const r=await fetch('/api/photoup',{method:'POST',body:b,headers:{'Content-Type':'image/jpeg'}});
    if(r.status===401){document.querySelector('#lock').hidden=false;$('#cs').disabled=false;return}
    const j=await r.json();if(j.error){$('#cm').textContent=j.error;$('#cs').disabled=false;return}
    URL.revokeObjectURL(url);loadPhotos()}catch(e){$('#cm').textContent='Lỗi: '+e;$('#cs').disabled=false}},'image/jpeg',0.92)};
  draw()};
 img.src=url}
const md=$('#md'),sp=$('#sp');
md.onchange=async e=>{e.target.blur();await api('mode?v='+e.target.value);poll()};
sp.onchange=async e=>{e.target.blur();await api('sleep?v='+e.target.value);poll()};
async function go(){const q=$('#q').value.trim();if(!q)return;tab='results';mark();
 $('#list').innerHTML='<p class="dim">Đang xử lý…</p>';
 const r=await api('go?q='+encodeURIComponent(q));
 if(r.error){$('#list').innerHTML='<p>'+esc(r.error)+'</p>';return}load();poll()}
function mark(){document.querySelectorAll('.tab').forEach(b=>b.classList.toggle('on',b.dataset.t===tab))}
document.querySelectorAll('.tab').forEach(b=>b.onclick=()=>{tab=b.dataset.t;mark();load()});
$('#go').onclick=go;$('#q').onkeydown=e=>{if(e.key==='Enter')go()};
document.querySelectorAll('[data-c]').forEach(b=>b.onclick=async()=>{await api('ctl?cmd='+b.dataset.c);poll()});
$('#prog').onpointerdown=()=>drag=true;
$('#prog').onchange=async e=>{drag=false;await api('ctl?cmd=seekto&t='+e.target.value);poll()};
const vol=$('#vol'),br=$('#br');
const showVol=v=>{$('#vl').textContent=Math.round(v)+'%'};
const showBr=v=>{$('#bl').textContent=Math.round(v*100/255)+'%'};
vol.oninput=e=>showVol(e.target.value);
vol.onchange=e=>api('volume?v='+e.target.value);
br.oninput=e=>showBr(e.target.value);
br.onchange=e=>api('bright?v='+e.target.value);
async function bump(d){const r=await api('volume?d='+d);
 if(r.volume!==undefined){vol.value=r.volume;showVol(r.volume)}}
document.addEventListener('keydown',e=>{
 if(e.target.tagName==='INPUT'&&e.target.type==='text')return;
 if(e.key==='ArrowUp'&&e.altKey){e.preventDefault();bump(5)}
 else if(e.key==='ArrowDown'&&e.altKey){e.preventDefault();bump(-5)}});
async function poll(){const s=await api('state');if(s.error)return;
 $('#nt').textContent=s.playing?s.title:'Chưa phát gì';$('#nc').textContent=s.playing?s.channel:'';
 $('#pp').textContent=s.paused?'Tiếp tục':'Tạm dừng';$('#fv').textContent=s.fav?'Bỏ Lưu':'Lưu';
 if(!drag){$('#prog').max=s.dur||1;$('#prog').value=s.pos;$('#tp').textContent=fmt(s.pos);$('#td').textContent=s.dur?fmt(s.dur):'--:--'}
 if(document.activeElement!==br){br.value=s.bright;showBr(s.bright)}
 if(document.activeElement!==vol){vol.value=s.volume;showVol(s.volume)}
 if(document.activeElement!==md)md.value=s.mode;
 if(document.activeElement!==sp)sp.value=s.sleep;
 $('#sl').textContent=s.sleep_left?'('+s.sleep_left+')':'';
 const w=$('#warn'),mi=s.missing||[];w.hidden=!mi.length;
 if(mi.length)w.innerHTML='<b>Còn thiếu file hỗ trợ</b>'+mi.map(m=>`<div>${esc(m.name)}: ${esc(m.why)}</div><code>${esc(m.how)}</code>`).join('');
 $('#bat').textContent=s.battery===null?'':s.battery==='usb'?'Nguồn USB':'Pin '+s.battery+'%'}
async function boot(){const m=location.hash.match(/^#p=(\d{4})$/);
 if(m){history.replaceState(null,'',location.pathname);
  try{await fetch('/login?pin='+m[1],{cache:'no-store'})}catch(e){}}
 load();poll()}
setInterval(poll,1000);boot();
</script></body></html>"""


STREAM_KNOWN = [None]


def stream_allowed(ip):
    known = {UDP.addr[0]} if UDP.addr else set()
    if STREAM_KNOWN[0]:
        known.add(STREAM_KNOWN[0])
    return not known or ip in known


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, fmt, *args):
        line = args[0] if args else ""
        if isinstance(line, str) and ("/stream" in line or "/api/" in line or "/login" in line or line.startswith("GET / ")):
            return
        print("[http]", fmt % args)

    def _send(self, code, body, ctype="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except OSError:
            pass

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            self._send(200, PAGE)
        elif u.path == "/stream":
            if self.headers.get("Host") != "ESP32S3" or not stream_allowed(self.client_address[0]):
                self._send(403, "forbidden", "text/plain")
                return
            self.stream()
        elif u.path == "/login":
            self.login(parse_qs(u.query).get("pin", [""])[0])
        elif u.path == "/api/photo" and self.authorized():
            photo_send(self, parse_qs(u.query).get("n", [""])[0])
        elif u.path.startswith("/api/") and not self.authorized():
            self._send(401, json.dumps({"error": "pin"}), "application/json; charset=utf-8")
        elif u.path.startswith("/api/"):
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            try:
                data = app.api(u.path[5:], q)
            except Exception as e:
                print("[api]", u.path, clean(e))
                data = {"error": clean(e, 200)}
            self._send(200, json.dumps(data, ensure_ascii=False), "application/json; charset=utf-8")
        elif u.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            self._send(404, "not found", "text/plain")

    def do_POST(self):
        if not self.authorized():
            self._send(401, json.dumps({"error": "pin"}), "application/json; charset=utf-8")
            return
        if urlparse(self.path).path != "/api/photoup":
            self._send(404, "not found", "text/plain")
            return
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= PHOTO_BODY_MAX:
                raise ValueError("Ảnh rỗng hoặc quá lớn")
            data = {"ok": True, "name": photo_save(self.rfile.read(n))}
            with app.lock:
                app.clock_sig = None
        except Exception as e:
            print("[anh]", clean(e))
            data = {"error": clean(e, 200)}
        self._send(200, json.dumps(data, ensure_ascii=False), "application/json; charset=utf-8")

    def authorized(self):
        if not app.store.d.get("pin_on", True):
            return True
        want = f"tdt={app.store.d['token']}"
        return any(secrets.compare_digest(c.strip().encode(), want.encode())
                   for c in self.headers.get("Cookie", "").split(";"))

    def login(self, pin):
        result = app.check_pin(self.client_address[0], pin)
        data = json.dumps({"result": result}).encode()
        try:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            if result == "ok":
                self.send_header("Set-Cookie", f"tdt={app.store.d['token']}; Path=/; Max-Age=31536000; "
                                               "HttpOnly; SameSite=Strict")
            self.end_headers()
            self.wfile.write(data)
        except OSError:
            pass

    def stream(self):
        try:
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            conn = self.connection
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            conn.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 32 * 1024)
        except OSError:
            return
        STREAM_KNOWN[0] = self.client_address[0]
        app.wake()
        print("[stream] ESP32-S3 kết nối:", self.client_address[0])
        closed = threading.Event()

        def reader():
            buf = b""
            try:
                while True:
                    data = conn.recv(256)
                    if not data:
                        break
                    buf += data
                    while buf:
                        if buf[:1] in (b"#", b"!"):
                            nl = buf.find(b"\n")
                            if nl < 0:
                                if len(buf) > 64:
                                    buf = b""
                                break
                            tag, line, buf = buf[:1], buf[1:nl], buf[nl + 1:]
                            try:
                                if tag == b"!":
                                    app.on_batt(int(line))
                                else:
                                    sess, ms = line.split(b",")
                                    app.on_pos(int(sess), int(ms))
                            except Exception as e:
                                print("[pos]", clean(e))
                        else:
                            ch = KEYMAP.get(chr(buf[0]), chr(buf[0]))
                            buf = buf[1:]
                            if ch in "udlrkUDLRKBHG":
                                try:
                                    app.key(ch)
                                except Exception as e:
                                    print("[key]", clean(e))
            except OSError:
                pass
            finally:
                closed.set()
        threading.Thread(target=reader, daemon=True).start()

        disp = app.disp
        last_bver, last_vver = 0, 0
        last_lv = {0: -1, 1: -1}
        with disp.cond:
            disp.client += 1
            me = disp.client
            disp.q = deque()
            if disp.ui:
                disp.q.append(("U", frame_msg(*disp.ui)))
            disp.cond.notify_all()
        threading.Thread(target=app.resync, daemon=True).start()
        try:
            while not closed.is_set():
                with disp.cond:
                    if (not disp.q and disp.bver == last_bver and disp.vver == last_vver and
                            all(disp.layers[i][0] == last_lv[i] for i in (0, 1))):
                        disp.cond.wait(HEARTBEAT)
                    if me != disp.client:
                        break
                    bver = disp.bver
                    bright = min(disp.bright, CLOCK_LEVEL) if disp.night else disp.bright
                    if disp.dim:
                        bright = min(bright, DIM_LEVEL)
                    if disp.off:
                        bright = 0
                    vver, volume = disp.vver, disp.volume
                    lay = {i: (disp.layers[i][0], disp.layers[i][1]) for i in (0, 1)}
                    parts, size = [], 0
                    while disp.q and size < SEND_MAX:
                        m = disp.q.popleft()[1]
                        parts.append(m)
                        size += len(m)
                out = []
                if bver != last_bver:
                    last_bver = bver
                    out.append(frame_msg(b"S", bytes([bright])))
                if vver != last_vver:
                    last_vver = vver
                    out.append(frame_msg(b"G", bytes([volume])))
                for i in (0, 1):
                    ver, pl = lay[i]
                    if ver != last_lv[i]:
                        last_lv[i] = ver
                        if pl is None:
                            pl = struct.pack(">BHHHH", i, 0, 0, 0, 0)
                        out.append(frame_msg(b"L", pl))
                out += parts
                if not out:
                    out.append(frame_msg(b"H"))
                self.wfile.write(b"".join(out))
        except OSError:
            pass
        closed.set()
        print("[stream] ESP32-S3 ngắt kết nối")


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "127.0.0.1"
    finally:
        s.close()


def beacon():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    msg = f"TDSRV:{PORT}".encode()
    while True:
        ip = lan_ip()
        targets = ["255.255.255.255"]
        if ip != "127.0.0.1":
            targets.append(ip.rsplit(".", 1)[0] + ".255")
        for t in targets:
            try:
                s.sendto(msg, (t, BEACON_PORT))
            except OSError:
                pass
        time.sleep(2)


import xml.etree.ElementTree as ET

NEWS_URLS = [("Tuổi Trẻ", "https://tuoitre.vn/rss/tin-moi-nhat.rss"),
             ("Thanh Niên", "https://thanhnien.vn/rss/home.rss"),
             ("Dân trí", "https://dantri.com.vn/rss/home.rss")]
GOLD_URL = "https://www.vang.today/api/prices"
FX_URL = "https://portal.vietcombank.com.vn/Usercontrols/TVPortal.TyGia/pXML.aspx"
PHOTO_DIR = Path(__file__).with_name("Picture_data")
PHOTO_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
PHOTO_MAX = 100
PHOTO_BODY_MAX = 6 * 1024 * 1024
PHOTO_SECS = [0, 5, 10, 30, 60, 300]


def photo_sec_label(s):
    v = s.get("photo_sec", 10)
    return "Tắt" if not v else f"{v}s" if v < 60 else f"{v // 60}p"


def photo_sec_adj(app, d):
    s = app.store.d
    v = s.get("photo_sec", 10)
    i = PHOTO_SECS.index(v) if v in PHOTO_SECS else 2
    s["photo_sec"] = PHOTO_SECS[(i + d) % len(PHOTO_SECS)]
    app.store.save()
    app.clock_sig = None


X_CACHE, X_BUSY = {}, set()


def x_get(url, timeout=25):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        "Accept": "application/rss+xml,application/xml,text/xml,application/json,*/*",
        "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.5"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8-sig", "replace").strip()


def x_news():
    last = None
    for name, url in NEWS_URLS:
        try:
            root = ET.fromstring(x_get(url))
            items = [" ".join((x.findtext("title") or "").split()) for x in root.iter("item")]
            items = [t for t in items if t][:30]
            if items:
                return items
        except Exception as e:
            print(f"[tin] {name}: {clean(e)}")
            last = e
    raise last or ValueError("không có tin")


def x_gold():
    d = json.loads(x_get(GOLD_URL))
    table = d["prices"] if "prices" in d else {x["type_code"]: x for x in d["data"]}
    return [(name, float(table[code]["buy"]), float(table[code]["sell"]))
            for code, name in (("SJL1L10", "SJC miếng"), ("SJ9999", "Nhẫn SJC")) if code in table]


def x_fx():
    rows = {x.get("CurrencyCode"): x for x in ET.fromstring(x_get(FX_URL)).iter("Exrate")}
    return [(c, rows[c].get("Transfer"), rows[c].get("Sell"))
            for c in ("USD", "EUR", "JPY", "CNY") if c in rows]


def x_cached(key, work, ttl):
    expiry, data = X_CACHE.get(key, (0, None))
    if time.time() > expiry and key not in X_BUSY:
        X_BUSY.add(key)

        def run():
            try:
                X_CACHE[key] = (time.time() + ttl, work())
            except Exception as e:
                print(f"[{key}]", clean(e))
                X_CACHE[key] = (time.time() + 60, data)
            finally:
                X_BUSY.discard(key)
        threading.Thread(target=run, daemon=True).start()
    return data


def photo_files():
    PHOTO_DIR.mkdir(exist_ok=True)
    return sorted(p for p in PHOTO_DIR.iterdir() if p.is_file() and p.suffix.lower() in PHOTO_EXT)


def photo_save(data):
    if len(photo_files()) >= PHOTO_MAX:
        raise ValueError(f"Đã đủ {PHOTO_MAX} ảnh, hãy xóa bớt")
    with Image.open(io.BytesIO(data)) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im = ImageOps.pad(im, (W, H), Image.LANCZOS, color=(0, 0, 0))
    name = time.strftime("%Y%m%d-%H%M%S") + f"-{secrets.token_hex(2)}.jpg"
    im.save(PHOTO_DIR / name, "JPEG", quality=92)
    return name


def photo_send(h, name):
    p = next((x for x in photo_files() if x.name == name), None)
    if not p:
        h._send(404, "not found", "text/plain")
        return
    data = p.read_bytes()
    try:
        h.send_response(200)
        h.send_header("Content-Type", "image/jpeg")
        h.send_header("Content-Length", str(len(data)))
        h.send_header("Cache-Control", "max-age=3600")
        h.end_headers()
        h.wfile.write(data)
    except OSError:
        pass


def x_finish(cv, page):
    page_dots(cv, page)
    return cv.done()


def x_draw_news(off):
    cv = Canvas()
    header(cv, "Tin mới")
    items = x_cached("tin", x_news, 600)
    if not items:
        centered(cv, 80, "Đang lấy tin…", font(14), DIM)
    else:
        pages = (len(items) + 2) // 3
        start = (off % pages) * 3
        for i, title in enumerate(items[start:start + 3]):
            y = 30 + i * 43
            cv.rr((6, y + 3, 8, y + 33), 1, fill=ACC)
            for k, line in enumerate(wrap(title, font(13), W - 24, 2)):
                cv.text((14, y + k * 18), line, font(13), WHITE)
    return x_finish(cv, PG_NEWS)


def x_draw_money():
    cv = Canvas()
    header(cv, "Vàng và tỷ giá")
    f, fb = font(12), font(12, True)

    def row(y, name, a, b, fnt=f, col=WHITE):
        cv.text((10, y), name, fnt, col)
        cv.text((210 - tw(a, fnt), y), a, fnt, col)
        cv.text((W - 10 - tw(b, fnt), y), b, fnt, col)

    g, x = x_cached("vang", x_gold, 600), x_cached("tygia", x_fx, 900)
    row(30, "Vàng (triệu/lượng)", "Mua", "Bán", fb, GOLD)
    for i, (name, buy, sell) in enumerate(g or []):
        row(46 + i * 16, name, f"{buy / 1e6:.1f}", f"{sell / 1e6:.1f}")
    row(82, "Vietcombank (đồng)", "Mua CK", "Bán", fb, GOLD)
    for i, (code, buy, sell) in enumerate(x or []):
        row(98 + i * 15, code, buy, sell)
    if not g:
        row(46, "Đang lấy giá vàng…", "", "", col=DIM)
    if not x:
        row(98, "Đang lấy tỷ giá…", "", "", col=DIM)
    return x_finish(cv, PG_MONEY)


def x_draw_photo(path):
    if path:
        try:
            with Image.open(path) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                return ImageOps.pad(im, (W, H), color=(0, 0, 0))
        except Exception as e:
            print("[anh]", path.name, e)
    cv = Canvas()
    centered(cv, 65, "Chưa có ảnh xem được", font(15, True), WHITE)
    centered(cv, 90, "Vào web, tab Ảnh để thêm ảnh", font(12), DIM)
    return x_finish(cv, PG_PHOTO)


_old_refresh, _old_key, _old_tick, _old_api = App._clock_refresh, App._clock_key, App._tick, App.api


def _x_refresh(self):
    if self.page < PG_NEWS:
        return _old_refresh(self)
    off = getattr(self, "x_off", 0)
    if self.page == PG_NEWS:
        step = off + int(time.time() // 10)
        sig = (self.page, step, id(x_cached("tin", x_news, 600)))
        make = lambda: x_draw_news(step)
    elif self.page == PG_MONEY:
        sig = (self.page, id(x_cached("vang", x_gold, 600)), id(x_cached("tygia", x_fx, 900)))
        make = x_draw_money
    else:
        files = photo_files()
        sec = self.store.d.get("photo_sec", 10)
        slot = int(time.time() // sec) if sec else 0
        path = files[(off + slot) % len(files)] if files else None
        sig = (self.page, path)
        make = lambda: x_draw_photo(path)
    if sig != self.clock_sig:
        self.clock_sig = sig
        self._publish(make(), self.page == PG_PHOTO)


def _x_key(self, k):
    if k in ("u", "d"):
        self.x_off = 0
    elif self.page in (PG_NEWS, PG_PHOTO):
        self.x_off = getattr(self, "x_off", 0) + (1 if k == "r" else -1)
    _old_key(self, k)


def _x_tick(self):
    with self.lock:
        if self.view == "clock" and self.page == PG_PHOTO:
            self.active_at = clock()
    _old_tick(self)


def _x_api(self, name, q):
    if name == "photos":
        return {"items": [p.name for p in photo_files()]}
    if name == "photodel":
        p = next((x for x in photo_files() if x.name == q.get("n", "")), None)
        if not p:
            return {"error": "Không tìm thấy ảnh"}
        p.unlink()
        with self.lock:
            self.clock_sig = None
        return {"ok": True}
    return _old_api(self, name, q)


App._clock_refresh, App._clock_key, App._tick, App.api = _x_refresh, _x_key, _x_tick, _x_api


if __name__ == "__main__":
    sys.setswitchinterval(0.001)
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.winmm.timeBeginPeriod(1)
        except Exception:
            pass
    for stream_ in (sys.stdout, sys.stderr):
        if hasattr(stream_, "reconfigure"):
            stream_.reconfigure(encoding="utf-8", errors="replace")
    if not shutil.which("ffmpeg"):
        stop_with("THIẾU ffmpeg, server không chạy được.\n"
                  f"Cài: {install_hint('ffmpeg')}\nSau đó mở lại cửa sổ lệnh.")
    MISSING[:] = missing_support()
    if MISSING:
        print("CẢNH BÁO: còn thiếu file hỗ trợ (server vẫn chạy):")
        for name, why, how in MISSING:
            print(f"  - {name}: {why}\n      {how}")
        print("Cài xong hãy mở lại cửa sổ lệnh và chạy lại server.")
    ip = lan_ip()
    app = App()
    app.web_url = f"http://{ip}:{PORT}"
    app.show_missing()
    threading.Thread(target=beacon, daemon=True).start()
    print(f"Server: {app.web_url}")
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    srv.daemon_threads = True
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã tắt server.")
    finally:
        app._remember()
        app.sync_queue()
        app.store.flush()
