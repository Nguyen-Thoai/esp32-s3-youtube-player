# Buid For ESP32 S3 1.9" Parallel 8 Bit
# By Nguyen Thoai
import base64
import hashlib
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
SERIAL = [False]


def dbg(*a):
    if SERIAL[0]:
        print(*a)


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
SEND_MAX = 16 * 1024
MAX_TFRAME = 60000
VQ_MAX = 96
SEEK_DEBOUNCE = 0.45
QUICK_TOPICS = ["nhạc trẻ", "lofi chill", "tin tức hôm nay", "bóng đá", "game", "nấu ăn",
                "phim hoạt hình", "thú cưng", "du lịch Việt Nam", "khoa học"]
DATA_FILE = Path(__file__).with_name("ESP32S3_data.json")
COOKIES_FILE = Path(__file__).with_name("cookies.txt")
COOKIES_BROWSER = ""
PRESETS = [("Thấp", 480, 8, 7), ("Trung bình", 480, 16, 5), ("Cao", 480, 24, 3)]
KEYMAP = {"n": "d", "p": "u", "N": "r", "P": "l"}
MAX_FAILS = 3
RESUME_MIN_DUR = 300
PREFETCH_BEFORE = 30
PLAYLIST_MAX = 100
SAVED_MAX = 30
RELATED_MAX = 25
NORM = [True]
SUGGEST_URL = "https://suggestqueries.google.com/complete/search"
SUGGEST_N = 3
SKIP_GAP = 0.7
ACCEL_GAP = 0.09
ACCEL_MIN_ITEMS = 20
NORM_FILTER = "dynaudnorm=f=250:g=15:p=0.9:m=8:r=0.2"
SLEEP_CHOICES = [0, 15, 30, 60, 90, 120]
AUTO_OFF_CHOICES = [0, 10, 30, 60]
LOW_BATT = (5, 15)
DIM_CHOICES = [0, 1, 5, 10]
DIM_LEVEL = 12
REPEAT_LABELS = {"off": "Tắt", "one": "Một bài", "all": "Tất cả"}
SB_API = "https://sponsor.ajay.app/api/skipSegments"
SB_CATS = ["sponsor", "selfpromo", "interaction"]
SB_MUSIC_CATS = SB_CATS + ["music_offtopic"]
PIN_FIXED = "1510"
AUTH_KEY = "342e6dc687efbf0522bd52a294510294c9f1035cdda5a699c0f92118acaa0354"
ANIM_STEP = 0.034
ANIM_TIME = 0.34
ANIM_JPEG = True
ANIM_Q = 85
MUSIC_SPLIT = 98
PIN_TRIES = 5
PIN_LOCK = 300
PIN_TRIES_ALL = 30
VIZ_BARS = 32

BG, PANEL, SEL, LINE = (10, 12, 19), (21, 25, 38), (34, 42, 68), (40, 48, 72)
ACC, WHITE, DIM, GOLD = (255, 69, 58), (246, 248, 252), (138, 147, 170), (255, 196, 0)
KEY = (255, 0, 255)
FORYOU_SEEDS = 4
FORYOU_TTL = 600
CITIES = [
    ("An Giang", 10.012, 105.081), ("Bắc Ninh", 21.281, 106.197), ("Cà Mau", 9.177, 105.152),
    ("Cần Thơ", 10.045, 105.747), ("Cao Bằng", 22.666, 106.258), ("Đà Nẵng", 16.054, 108.202),
    ("Đắk Lắk", 12.667, 108.038), ("Điện Biên", 21.386, 103.017), ("Đồng Nai", 10.957, 106.843),
    ("Đồng Tháp", 10.360, 106.360), ("Gia Lai", 13.783, 109.219), ("Hà Nội", 21.028, 105.854),
    ("Hà Tĩnh", 18.343, 105.906), ("Hải Phòng", 20.845, 106.688), ("TP. Hồ Chí Minh", 10.823, 106.630),
    ("Huế", 16.464, 107.591), ("Hưng Yên", 20.646, 106.051), ("Khánh Hòa", 12.239, 109.197),
    ("Lai Châu", 22.396, 103.458), ("Lâm Đồng", 11.940, 108.458), ("Lạng Sơn", 21.854, 106.761),
    ("Lào Cai", 21.705, 104.875), ("Nghệ An", 18.679, 105.681), ("Ninh Bình", 20.254, 105.975),
    ("Phú Thọ", 21.323, 105.402), ("Quảng Ngãi", 15.121, 108.804), ("Quảng Ninh", 20.951, 107.080),
    ("Quảng Trị", 17.468, 106.622), ("Sơn La", 21.328, 103.914), ("Tây Ninh", 10.536, 106.413),
    ("Thái Nguyên", 21.594, 105.848), ("Thanh Hóa", 19.807, 105.776), ("Tuyên Quang", 21.823, 105.214),
    ("Vĩnh Long", 10.254, 105.972),
]
CITY_DEFAULT = "TP. Hồ Chí Minh"
FORECAST_DAYS = 6
CLOCK_PAGES = 8
PAGE_CLOCK, PAGE_WEATHER, PAGE_CALENDAR, PAGE_PC, PG_NEWS, PG_MONEY, PG_PHOTO, PG_VIDEO = range(CLOCK_PAGES)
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
        print("[radio] RADIO_data.json bị lỗi, dùng danh sách mặc định:", e)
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
    return max(min(10, cap), min(cap, int(round(f))))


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


VERTICAL = {}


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

        size = (vf.get("width") or info.get("width"), vf.get("height") or info.get("height"))
        if all(size):
            cache_put(VERTICAL, vid, size[0] < size[1], 200)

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
    def __init__(self, w=None, h=None, bg=BG):
        w, h = w or W, h or H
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
ART = 84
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


def draw_battery(cv, right, y):
    lv = BATT[0]
    if lv is None:
        return 0
    x = right - 25
    usb = lv == "usb"
    color = (52, 199, 89) if usb else ACC if lv <= 20 else WHITE
    off = (105, 113, 134)
    fw = 21 if usb else max(3, round(21 * lv / 100))
    cv.rr((x, y, x + 21, y + 10), 3, fill=off)
    cv.rr((x, y, x + fw, y + 10), min(3, fw // 2), fill=color)
    cv.rr((x + 23, y + 3, x + 24, y + 7), 1, fill=color if fw >= 21 else off)
    if usb:
        cv.poly([(x + 12, y + 1), (x + 7, y + 6), (x + 10.5, y + 6),
                 (x + 9, y + 10), (x + 15, y + 4.5), (x + 11, y + 4.5)], BG)
    else:
        f = font(9, True)
        cv.q.append(lambda d, i: d.text((x + 11, y + 5.5), str(lv), font=f, fill=BG, anchor="mm"))
    return 25


NET = [0]
RSSI = [0, 0.0]
WIFI_HYST = 3


def device_online():
    return time.time() - RSSI[1] < 8


def draw_status(cv, at_clock=True):
    bw = draw_battery(cv, W - 8, 7)
    right = W - 8 - (bw + 6 if bw else 0)
    cx, cy = right - 8, 18
    off = (105, 113, 134)

    def box(r):
        return ((cx - r) * 2, (cy - r) * 2, (cx + r) * 2, (cy + r) * 2)

    cv.bd.pieslice(box(4), 225, 315, fill=WHITE if NET[0] >= 1 else off)
    for level, r in ((2, 7.5), (3, 11)):
        cv.bd.arc(box(r), 225, 315, fill=WHITE if NET[0] >= level else off, width=5)
    if not at_clock:
        return cx - 8
    f = font(12, True)
    now = time.strftime("%H:%M")
    x = cx - 8 - 6 - tw(now, f)
    cv.text((x, 5), now, f, WHITE)
    return x


def draw_speaker(cv, ix, my, volume):
    cv.poly([(ix, my - 2), (ix + 3, my - 2), (ix + 7, my - 5),
             (ix + 7, my + 5), (ix + 3, my + 2), (ix, my + 2)], WHITE)
    if volume > 0:
        cv.bd.arc(((ix + 6) * 2, (my - 4) * 2, (ix + 14) * 2, (my + 4) * 2),
                  -50, 50, fill=WHITE, width=3)
    else:
        cv.line([(ix + 9, my - 3), (ix + 13, my + 3)], WHITE, 1.5)
        cv.line([(ix + 13, my - 3), (ix + 9, my + 3)], WHITE, 1.5)


def level_with_clock(f, sample):
    box, ref = f.getbbox(sample), font(12, True).getbbox("00:00")
    return round(5 + (ref[1] + ref[3] - box[1] - box[3]) / 2)


def header(cv, title, right="", logo=False, chev=False, status=True):
    cv.rr((0, 0, W, 26), 0, fill=PANEL)
    cv.rr((0, 26, W, 26), 0, fill=LINE)
    sl = draw_status(cv) if status else W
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
    if right and sl - 16 - rw - x - min(tw(title, fh), 90) < 0:
        right, rw = "", 0
    cv.text((x, 3), fit(title, fh, sl - x - 12 - (rw + 8 if rw else 0)), fh, WHITE)
    if right:
        cv.text((sl - 8 - rw, 5), right, fc, DIM)


def toast_pill(cv, toast):
    f = font(13, True)
    toast = fit(toast, f, W - (60 if W > H else 24))
    w, h = int(tw(toast, f)) + 24, 25
    pill = Canvas(w, h, (0, 0, 0))
    pill.rr((0, 0, w - 1, h - 1), 12, fill=(0, 0, 0), outline=ACC)
    x0 = (W - w) // 2
    cv.paste(pill.done(), (x0, H - 32), _round_mask(w, h, 12))
    cv.text((x0 + 12, H - 29), toast, f, WHITE)


def scrollbar(cv, y0, track, first, vis, n):
    if n <= vis:
        return
    th = max(10, track * vis // n)
    ty = y0 + (track - th) * first // max(1, n - vis)
    cv.rr((W - 5, y0, W - 3, y0 + track), 1, fill=(255, 255, 255, 25))
    cv.rr((W - 5, ty, W - 3, ty + th), 1, fill=(255, 255, 255, 140))


@lru_cache(maxsize=64)
def header_strip(title, right, chev, stamp):
    top = Canvas()
    header(top, title, right, chev=chev)
    return top.done().crop((0, 0, W, 29))


def pin_header(img, title, right, chev):
    stamp = (time.strftime("%H:%M"), NET[0], BATT[0])
    img.paste(header_strip(title, right, chev, stamp), (0, 0))
    return img


EMPTY_INFO = {
    "Yêu thích": ("star", "Chưa có yêu thích", "Đang phát: bấm núm, chọn Thêm vào yêu thích."),
    "Hàng đợi": ("list", "Hàng đợi trống", "Giữ núm trên video, chọn Thêm vào hàng đợi."),
    "Đã xem gần đây": ("clock", "Chưa xem gì", "Video bạn xem sẽ hiện ở đây."),
    "Tìm gần đây": ("search", "Chưa tìm gì", "Từ khóa bạn tìm sẽ hiện ở đây."),
    "Playlist đã lưu": ("list", "Chưa lưu playlist", "Mở danh sách phát rồi chọn Lưu playlist."),
    "Radio": ("radio", "Chưa có đài nào", "Thêm đài vào file RADIO_data.json."),
}


def draw_empty(cv, m):
    glyph, head, sub = EMPTY_INFO.get(m.title) or (
        ("search", "Chưa có kết quả", "Hãy thử tìm kiếm gì đó.")
        if m.title.startswith(("Tìm:", "Kết quả")) else ("list", getattr(m, "empty", "Trống"), ""))
    cx, cy = W / 2, 70
    cv.ell((cx - 30, cy - 30, cx + 30, cy + 30), fill=PANEL, outline=LINE, width=2)
    if glyph == "star":
        pts = [(cx + (20 if i % 2 == 0 else 8.4) * math.cos(math.pi / 2 + i * math.pi / 5),
                cy + 2 - (20 if i % 2 == 0 else 8.4) * math.sin(math.pi / 2 + i * math.pi / 5))
               for i in range(10)]
        cv.line(pts + pts[:1], GOLD, 2.2)
    elif glyph == "search":
        cv.ell((cx - 11, cy - 11, cx + 3, cy + 3), outline=DIM, width=2.5)
        cv.line([(cx + 2, cy + 2), (cx + 11, cy + 11)], DIM, 2.5)
    elif glyph == "clock":
        cv.ell((cx - 13, cy - 13, cx + 13, cy + 13), outline=DIM, width=2.5)
        cv.line([(cx, cy - 8), (cx, cy), (cx + 6, cy + 3)], DIM, 2.5)
    elif glyph == "radio":
        cv.rr((cx - 14, cy - 6, cx + 14, cy + 12), 3, outline=DIM, width=2.5)
        cv.ell((cx - 9, cy, cx - 1, cy + 8), outline=DIM, width=2)
        cv.line([(cx - 8, cy - 6), (cx + 9, cy - 14)], DIM, 2)
    else:
        cv.line([(cx - 14, cy - 10), (cx + 14, cy - 10)], DIM, 2.5)
        cv.line([(cx - 14, cy), (cx + 14, cy)], DIM, 2.5)
        cv.line([(cx - 14, cy + 10), (cx + 4, cy + 10)], DIM, 2.5)
    f = font(15, True)
    cv.text(((W - tw(head, f)) / 2, 108), head, f, WHITE)
    if sub:
        fs = font(11)
        s = fit(sub, fs, W - 30)
        cv.text(((W - tw(s, fs)) / 2, 131), s, fs, DIM)


LIST_ROW, LIST_HEAD = 27, 18


def draw_row(cv, e, y, sel, editing=False):
    fl, fs, fh = font(14), font(12), font(10, True)
    if e.head:
        cv.text((14, y + 3), e.label, fh, DIM)
        cv.rr((14 + tw(e.label, fh) + 8, y + 10, W - 14, y + 10), 0, fill=LINE)
        return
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
            cv.rr((px, y + 3, W - 14, y + 21), 9, fill=ACC if sel and editing else (255, 69, 58, 110) if sel else (255, 255, 255, 18),
                  outline=GOLD if sel and editing else None)
            cv.line([(px + 8, y + 8), (px + 5, y + 12), (px + 8, y + 16)], WHITE if sel else DIM, 1.5)
            cv.line([(W - 22, y + 8), (W - 19, y + 12), (W - 22, y + 16)], WHITE if sel else DIM, 1.5)
            cv.text((px + 13, y + 3), sub, fs, WHITE)
            sw += 30
        else:
            cv.text((W - 16 - sw, y + 4), sub, fs, DIM)
    cv.text((x, y + 2), fit(e.label, fl, W - 16 - x - sw - 8), fl, WHITE)


def render_list(m, toast="", pos=None):
    cv = Canvas()
    n = len(m.entries)
    right = "Xoay để đổi · OK xong" if m.editing else f"{m.idx + 1}/{n}" if n else ""
    header(cv, m.title, right, chev=m.chev)
    y0, rh, view = 31, LIST_ROW, 5 * LIST_ROW
    hs = [LIST_HEAD if e.head else rh for e in m.entries]
    offs = [0]
    for h in hs:
        offs.append(offs[-1] + h)
    total = offs[-1]

    def offset(t):
        i = max(0, min(n - 1, int(t)))
        return offs[i] + (t - i) * hs[i]

    at = m.idx if pos is None else pos
    scroll = max(0.0, min(offset(at) - 2 * rh, total - view)) if n else 0.0
    if n:
        hy = round(y0 + offset(at) - scroll)
        cv.rr((4, hy, W - 9, hy + rh - 3), 8, fill=SEL)
        cv.rr((4, hy + 5, 6, hy + rh - 8), 1, fill=ACC)
    for i, e in enumerate(m.entries):
        y = round(y0 + offs[i] - scroll)
        if y > y0 + view or y + hs[i] < y0:
            continue
        draw_row(cv, e, y, i == m.idx, m.editing)
    if not n:
        draw_empty(cv, m)
    if total > view:
        th = max(10, int(view * view / total))
        ty = y0 + int((view - th) * scroll / max(1, total - view))
        cv.rr((W - 5, y0, W - 3, y0 + view), 1, fill=(255, 255, 255, 25))
        cv.rr((W - 5, ty, W - 3, ty + th), 1, fill=(255, 255, 255, 140))
    if toast:
        toast_pill(cv, toast)
    img = cv.done()
    return pin_header(img, m.title, right, m.chev)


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
            cv.rect((tx + 53 - w - 4, ty + 20, tx + 53, ty + 29), (0, 0, 0, 0))
            cv.text((tx + 53 - w - 2, ty + 19), t, fb, WHITE)
        if e.playing:
            cv.rect((tx + 2, ty + 2, tx + 15, ty + 15), ACC)
            cv.q.append(lambda d, i, px=tx, py=ty: d.polygon(
                [(px + 6, py + 5), (px + 6, py + 12), (px + 12, py + 8.5)], fill=WHITE))
        x = 76
        right = W - 14 - (14 if e.fav else 0)
        cv.text((x, y + 2), fit(e.label, f1, right - x), f1, WHITE)
        cv.text((x, y + 18), fit(e.sub, f2, W - 14 - x), f2, ACC if e.playing else DIM)
        if e.fav:
            star(cv, W - 20, y + 10, 5.5, GOLD)
    if not n:
        draw_empty(cv, m)
    scrollbar(cv, y0, vis * rh, round(first), vis, n)
    if toast:
        toast_pill(cv, toast)
    img = cv.done()
    if pos is not None:
        pin_header(img, m.title, f"{m.idx + 1}/{n}", m.chev)
    return img


VROW = 34


def draw_vrow(cv, e, y):
    f1, f2 = font(13), font(11)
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
        cv.rect((tx + 53 - w - 4, ty + 20, tx + 53, ty + 29), (0, 0, 0, 0))
        cv.text((tx + 53 - w - 2, ty + 19), t, fb, WHITE)
    if e.playing:
        cv.rect((tx + 2, ty + 2, tx + 15, ty + 15), ACC)
        cv.q.append(lambda d, i, px=tx, py=ty: d.polygon(
            [(px + 6, py + 5), (px + 6, py + 12), (px + 12, py + 8.5)], fill=WHITE))
    x = 76
    right = W - 14 - (14 if e.fav else 0)
    cv.text((x, y + 2), fit(e.label, f1, right - x), f1, WHITE)
    cv.text((x, y + 18), fit(e.sub, f2, W - 14 - x), f2, ACC if e.playing else DIM)
    if e.fav:
        star(cv, W - 20, y + 10, 5.5, GOLD)


def vrow_extra(m, e):
    if m.kind != "video":
        return ()
    return (e.playing, (e.item or {}).get("dur") or 0, bool(THUMBS.get(e.vid)))


def grid_cell(i, n):
    return i % grid_cols(), 1


def draw_cell(cv, e, x, y, sel):
    tw_ = 75
    fl, fb = font(11, True), font(9, True)
    cx, cy = x + tw_ / 2, y + 21
    rad = 13
    cv.ell((cx - rad, cy - rad, cx + rad, cy + rad), fill=(255, 69, 58, 80) if sel else (255, 255, 255, 14))
    icon(cv, e.icon or "play", cx, cy, WHITE if sel else DIM)
    for k, line in enumerate(wrap(e.label, fl, tw_ - 8, 2)):
        cv.text((x + (tw_ - tw(line, fl)) / 2, y + 38 + k * 13), line, fl, WHITE if sel else (205, 211, 226))
    if e.sub:
        bw = tw(e.sub, fb) + 8
        cv.rr((x + tw_ - bw - 4, y + 4, x + tw_ - 4, y + 16), 6, fill=ACC if sel else LINE)
        cv.text((x + tw_ - bw, y + 4), e.sub, fb, WHITE)


def render_grid(m, toast="", pos=None):
    cv = Canvas()
    header(cv, m.title, "", logo=True)
    n = len(m.entries)
    cols, tw_, th_, gap, y0 = 4, 75, 66, 4, 31
    rows = (n + cols - 1) // cols
    sel_row = m.idx // cols
    top = max(0, min(sel_row - 1, rows - 2)) if rows > 2 else 0
    vis = range(top * cols, min(n, (top + 2) * cols))

    def box(col, row):
        return 4 + col * (tw_ + gap), y0 + (row - top) * (th_ + gap)

    for i in vis:
        x, y = box(i % cols, i // cols)
        cv.rr((x, y, x + tw_ - 1, y + th_ - 1), 11, fill=PANEL)
    if n:
        col, row = (m.idx % cols, sel_row) if pos is None else pos[:2]
        x, y = box(col, row)
        cv.rr((x, y, x + tw_ - 1, y + th_ - 1), 11, fill=SEL, outline=ACC, width=2)
    for i in vis:
        x, y = box(i % cols, i // cols)
        draw_cell(cv, m.entries[i], x, y, i == m.idx)
    if rows > 2:
        track = 2 * th_ + gap
        th = max(12, track * 2 // rows)
        ty = y0 + (track - th) * top // max(1, rows - 2)
        cv.rr((W - 3, y0, W - 2, y0 + track), 0, fill=(255, 255, 255, 25))
        cv.rr((W - 3, ty, W - 2, ty + th), 0, fill=(255, 255, 255, 140))
    if toast:
        toast_pill(cv, toast)
    return cv.done()


def power_glyph(cv, cx, cy, r, col, w):
    cv.bd.arc(((cx - r) * 2, (cy - r) * 2, (cx + r) * 2, (cy + r) * 2), -50, 230,
              fill=col, width=int(w * 2))
    cv.line([(cx, cy - r - 2), (cx, cy)], col, w)


def render_power(m, toast=""):
    cv = Canvas()
    draw_status(cv)
    ft, fl, fh, f2 = font(17, True), font(12, True), font(11), font(12)
    sub = getattr(m, "sub", "")
    dy = 10 if sub else 0
    cv.text(((W - tw(m.title, ft)) / 2, 8), m.title, ft, WHITE)
    if sub:
        s = fit(sub, f2, W - 40)
        cv.text(((W - tw(s, f2)) / 2, 30), s, f2, DIM)
    n = len(m.entries)
    gap = 95 if n >= 3 else 110
    cy = 76 + dy
    for i, e in enumerate(m.entries):
        cx = W / 2 + (i - (n - 1) / 2) * gap
        sel = i == m.idx
        r = 29 if sel else 27
        box = (cx - r, cy - r, cx + r, cy + r)
        if sel and e.icon in ("power", "trash"):
            cv.ell(box, fill=ACC)
        elif sel:
            cv.ell(box, fill=SEL, outline=ACC, width=2.5)
        else:
            cv.ell(box, fill=PANEL, outline=LINE, width=1)
        col = WHITE if sel else DIM
        if e.icon == "close":
            cv.line([(cx - 8, cy - 8), (cx + 8, cy + 8)], col, 2.5)
            cv.line([(cx + 8, cy - 8), (cx - 8, cy + 8)], col, 2.5)
        elif e.icon == "screen":
            cv.rr((cx - 10, cy - 10, cx + 10, cy + 4), 3, outline=col, width=2)
            cv.line([(cx, cy + 4), (cx, cy + 9)], col, 2)
            cv.line([(cx - 5, cy + 9), (cx + 5, cy + 9)], col, 2)
        elif e.icon == "trash":
            cv.line([(cx - 9, cy - 7), (cx + 9, cy - 7)], col, 2)
            cv.line([(cx - 3, cy - 7), (cx - 3, cy - 10), (cx + 3, cy - 10), (cx + 3, cy - 7)], col, 2)
            cv.line([(cx - 7, cy - 4), (cx - 5, cy + 11), (cx + 5, cy + 11), (cx + 7, cy - 4)], col, 2)
        else:
            power_glyph(cv, cx, cy + 1, 10, col, 2.5)
        cv.text((cx - tw(e.label, fl) / 2, 114 + dy), e.label, fl, WHITE if sel else DIM)
    hint = "Xoay để chọn · Bấm núm để xác nhận"
    cv.text(((W - tw(hint, fh)) / 2, H - 20), hint, fh, DIM)
    if toast:
        toast_pill(cv, toast)
    return cv.done()


def render_power_off(phase=0.0, arc=True):
    cv = Canvas()
    cx, cy = W / 2, 62
    box = (cx - 32, cy - 32, cx + 32, cy + 32)
    cv.ell(box, fill=PANEL)
    cv.ell(box, outline=LINE, width=3)
    a = -90 + phase * 360
    if arc:
        cv.bd.arc((box[0] * 2, box[1] * 2, box[2] * 2, box[3] * 2), a, a + 240, fill=ACC, width=6)
    power_glyph(cv, cx, cy + 1, 13, WHITE, 3)
    f1, f2 = font(17, True), font(12)
    t1, t2 = "Đang tắt thiết bị…", "Bấm núm để bật lại"
    cv.text(((W - tw(t1, f1)) / 2, 105), t1, f1, WHITE)
    cv.text(((W - tw(t2, f2)) / 2, 131), t2, f2, DIM)
    return cv.done()


NAT_MAX_H = 800
NAT_MAX_ITEMS = 64
NAT_MAX_BYTES = 230000


def rle_img(img):
    return rle16(np.ascontiguousarray(to565(img)).ravel())


def native_layout(m):
    grid = m.kind == "grid"
    items = []
    if grid:
        n = len(m.entries)
        rows = (n + 3) // 4
        content_h, view_h = rows * 70, 136
        for i in range(n):
            row = i // 4
            top = max(0, min(row - 1, rows - 2)) if rows > 2 else 0
            items.append((4 + (i % 4) * 79, row * 70, 75, 66, top * 70))
        track = 136
        thumb = max(12, track * 2 // rows) if rows > 2 else 0
        bar_x, bar_w, max_scroll = W - 3, 2, max(0, rows - 2) * 70
    elif m.kind == "video":
        n = len(m.entries)
        content_h, view_h, view = n * VROW, 4 * VROW, 4 * VROW
        for i in range(n):
            scroll = max(0, min(i * VROW - 2 * VROW, content_h - view))
            items.append((4, i * VROW, W - 12, VROW - 1, scroll))
        track = view
        thumb = max(10, track * 4 // n) if n > 4 else 0
        bar_x, bar_w, max_scroll = W - 5, 3, max(0, content_h - view)
    else:
        hs = [LIST_HEAD if e.head else LIST_ROW for e in m.entries]
        offs = [0]
        for h in hs:
            offs.append(offs[-1] + h)
        content_h, view_h, view = offs[-1], H - 31, 5 * LIST_ROW
        for i, e in enumerate(m.entries):
            if not e.head:
                scroll = max(0, min(offs[i] - 2 * LIST_ROW, content_h - view))
                items.append((4, offs[i], W - 12, LIST_ROW - 2, scroll))
        track = view
        thumb = max(10, int(view * view / content_h)) if content_h > view else 0
        bar_x, bar_w, max_scroll = W - 5, 3, max(0, content_h - view)
    return content_h, view_h, items, (bar_x, bar_w, track, thumb, max_scroll)


def native_index(m):
    return sum(1 for e in m.entries[:m.idx] if not e.head)


def native_content(m, anim):
    content_h, view_h, items, bar = native_layout(m)
    if not items or len(items) > NAT_MAX_ITEMS or content_h > NAT_MAX_H:
        return None
    grid = m.kind == "grid"
    video = m.kind == "video"
    imgs = []
    for sel in (False, True):
        if video and sel:
            imgs.append(imgs[0])
            continue
        cv = Canvas(W, content_h)
        if grid:
            for i, e in enumerate(m.entries):
                x, y = items[i][0], items[i][1]
                cv.rr((x, y, x + 74, y + 65), 11, fill=PANEL)
                draw_cell(cv, e, x, y, sel)
        elif video:
            for i, e in enumerate(m.entries):
                draw_vrow(cv, e, i * VROW)
        else:
            y = 0
            for i, e in enumerate(m.entries):
                draw_row(cv, e, y, sel, sel and m.editing and i == m.idx)
                y += LIST_HEAD if e.head else LIST_ROW
        imgs.append(np.ascontiguousarray(to565(cv.done())).ravel())
    imgs = [rle16(imgs[0]), rle16(imgs[0] ^ imgs[1])]
    accel = 0 if grid or len(items) <= ACCEL_MIN_ITEMS else 1
    head = struct.pack(">BBHHHHHHHH", 1 if grid else 0, accel, int(ANIM_TIME * 1000) if anim else 0,
                       len(items), content_h, view_h, *bar[:4]) + struct.pack(">H", bar[4])
    head += b"".join(struct.pack(">HHHHH", *it) for it in items)
    data = head + struct.pack(">I", len(imgs[0])) + imgs[0] + imgs[1]
    return data if len(data) <= NAT_MAX_BYTES else None


def native_state(m, ack):
    cv = Canvas(W, 31)
    if m.kind == "grid":
        header(cv, m.title, "", logo=True)
    else:
        n = len(m.entries)
        right = "Xoay để đổi · OK xong" if m.editing else f"{m.idx + 1}/{n}" if n else ""
        header(cv, m.title, right, chev=m.chev)
    idx = native_index(m) | (0x8000 if m.editing and m.kind != "grid" else 0)
    return struct.pack(">HH", ack, idx) + rle_img(cv.done())


def native_row_patch(m, i):
    video = m.kind == "video"
    hs = [VROW if video else (LIST_HEAD if e.head else LIST_ROW) for e in m.entries]
    y, h = sum(hs[:i]), hs[i]
    imgs = []
    for sel in (False, True):
        cv = Canvas(W, h)
        if video:
            draw_vrow(cv, m.entries[i], 0)
        else:
            draw_row(cv, m.entries[i], 0, sel, sel and m.editing and i == m.idx)
        imgs.append(np.ascontiguousarray(to565(cv.done())).ravel())
    a, b = rle16(imgs[0]), rle16(imgs[0] ^ imgs[1])
    return struct.pack(">HHI", y, h, len(a)) + a + b


def digit_atlas():
    gw, gh, f = 8, 16, font(12)
    img = Image.new("RGB", (gw * 11, gh), BG)
    d = ImageDraw.Draw(img)
    adv = []
    for i, ch in enumerate("0123456789:"):
        draw_text(d, (i * gw, 0), ch, f, WHITE)
        adv.append(max(1, min(gw, round(tw(ch, f)))))
    return struct.pack(">BB11B", gw, gh, *adv) + rle_img(img)


def render_menu(m, toast="", pos=None):
    if m.kind == "power":
        return render_power(m, toast)
    if m.kind == "grid":
        return render_grid(m, toast, pos)
    if m.kind == "video":
        return render_videos(m, toast, pos)
    return render_list(m, toast, pos)


def render_keyboard(kb):
    cv = Canvas()
    header(cv, kb.title, "", chev=True)
    cv.rr((6, 28, W - 6, 46), 6, fill=PANEL, outline=LINE)
    f, txt = font(13), kb.text
    while txt and tw(txt, f) > W - 36:
        txt = txt[1:]
    cv.text((14, 27), txt, f, WHITE)
    cx = 15 + tw(txt, f)
    cv.line([(cx, 31), (cx, 43)], ACC, 2)
    fk, keys = font(10), "Back: xóa · Home: cách · giữ núm: tìm"
    if cx + 8 < W - 12 - tw(keys, fk):
        cv.text((W - 12 - tw(keys, fk), 31), keys, fk, DIM)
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

KB_TOP_H, KB_SUG_Y, KB_SUG_H, KB_KEYS_Y = 48, 48, 21, 69
KB_KEYS_H = H - KB_KEYS_Y


def kb_top_img(kb):
    cv = Canvas(W, KB_TOP_H)
    header(cv, kb.title, "", chev=True)
    cv.rr((6, 28, W - 6, 46), 6, fill=PANEL, outline=LINE)
    f, txt = font(13), kb.text
    while txt and tw(txt, f) > W - 36:
        txt = txt[1:]
    cv.text((14, 27), txt, f, WHITE)
    cx = 15 + tw(txt, f)
    cv.line([(cx, 31), (cx, 43)], ACC, 2)
    fk, keys = font(10), "Back: xóa · Home: cách · giữ núm: tìm"
    if cx + 8 < W - 12 - tw(keys, fk):
        cv.text((W - 12 - tw(keys, fk), 31), keys, fk, DIM)
    return cv.done()


def kb_keys_img(kb, sel_all):
    cv = Canvas(W, KB_KEYS_H)
    nrows, kw, kh = len(kb.ROWS), W / 10, 20
    fk = font(13, True)
    for r, row in enumerate(kb.ROWS):
        for c, ch in enumerate(row):
            x, y = c * kw, r * kh
            cv.rr((x + 2, y + 1, x + kw - 2, y + kh - 2), 5, fill=ACC if sel_all else SEL)
            cv.text((x + (kw - tw(ch, fk)) / 2, y + 1), ch, fk, WHITE)
    fw, y, ff = W / 4, nrows * kh + 1, font(12, True)
    for c, (label, _) in enumerate(kb.FUNC):
        x = c * fw
        cv.rr((x + 2, y, x + fw - 2, y + 18), 5, fill=ACC if sel_all else PANEL)
        cv.text((x + (fw - tw(label, ff)) / 2, y + 1), label, ff, WHITE)
    return cv.done()


def kb_sug_img(kb, sel_all):
    cv = Canvas(W, KB_SUG_H)
    fs, sw = font(11), (W - 8) / SUGGEST_N
    for c, s in enumerate(kb.sug):
        x = 4 + c * sw
        cv.rr((x + 1, 1, x + sw - 2, 18), 8, fill=ACC if sel_all else PANEL, outline=LINE)
        label = fit(s, fs, sw - 12)
        cv.text((x + (sw - tw(label, fs)) / 2, 2), label, fs, WHITE if sel_all else (205, 211, 226))
    return cv.done()


def _px(img):
    return np.ascontiguousarray(to565(img)).ravel()


def kb_content(kb):
    a, b = _px(kb_keys_img(kb, False)), _px(kb_keys_img(kb, True))
    ra, rb = rle16(a), rle16(a ^ b)
    return struct.pack(">BBBI", len(kb.ROWS), len(kb.ROWS[0]), len(kb.FUNC), len(ra)) + ra + rb


def kb_sug_msg(kb):
    a, b = _px(kb_sug_img(kb, False)), _px(kb_sug_img(kb, True))
    ra, rb = rle16(a), rle16(a ^ b)
    return struct.pack(">BI", len(kb.sug), len(ra)) + ra + rb


def kb_state(kb, ack):
    top = rle_img(kb_top_img(kb))
    return struct.pack(">HBBI", ack, kb.r, kb.c, len(top)) + top


def render_web(url, pin):
    cv = Canvas()
    draw_status(cv)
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
    cv.text((x, 24), fit("Quét để mở" if qrcode else "Điều khiển web", f1, maxw), f1, WHITE)
    y = 52
    for part in (url.replace("https://", "").replace("http://", ""), f"Mã PIN: {pin}" if pin else ""):
        if part:
            cv.text((x, y), fit(part, f2, maxw), f2, (220, 225, 238))
            y += 20
    if not qrcode:
        cv.text((x, y + 6), fit("Cài qrcode để hiện mã QR", f3, maxw), f3, GOLD)
    cv.text((x, H - 24), fit("Bấm núm để quay lại", f3, maxw), f3, DIM)
    return cv.done()


MSG_KINDS = {
    "error": (ACC, (255, 69, 58, 46)),
    "warn": (GOLD, (255, 196, 0, 40)),
    "info": ((80, 160, 255), (80, 160, 255, 46)),
    "empty": (DIM, (255, 255, 255, 15)),
    "loading": (ACC, (255, 255, 255, 15)),
}


def msg_kind(title):
    t = title.lower()
    if t.endswith("…"):
        return "loading"
    if any(k in t for k in ("lỗi", "không phát được")):
        return "error"
    if any(k in t for k in ("không có", "hết danh sách", "chưa có")):
        return "empty"
    if "thiếu" in t:
        return "warn"
    return "info"


def msg_icon(cv, kind, cx, cy, r):
    col, bg = MSG_KINDS[kind]
    k = r / 24
    cv.ell((cx - r, cy - r, cx + r, cy + r), fill=bg)
    if kind == "loading":
        cv.ell((cx - r, cy - r, cx + r, cy + r), outline=LINE, width=3)
        cv.bd.arc(((cx - r) * 2, (cy - r) * 2, (cx + r) * 2, (cy + r) * 2), -90, 150, fill=ACC, width=6)
        return
    cv.ell((cx - r, cy - r, cx + r, cy + r), outline=LINE if kind == "empty" else col, width=2)
    if kind in ("error", "warn"):
        cv.line([(cx, cy - 11 * k), (cx, cy + 3 * k)], col, 3)
        cv.ell((cx - 2, cy + 7 * k, cx + 2, cy + 11 * k), fill=col)
    elif kind == "info":
        cv.ell((cx - 2, cy - 12 * k, cx + 2, cy - 8 * k), fill=col)
        cv.line([(cx, cy - 4 * k), (cx, cy + 9 * k)], col, 3)
    else:
        cv.ell((cx - 10 * k, cy - 10 * k, cx + 4 * k, cy + 4 * k), outline=col, width=2.5)
        cv.line([(cx + 3 * k, cy + 3 * k), (cx + 10 * k, cy + 10 * k)], col, 2.5)


def render_message(title, text, hint="Bấm nút bất kỳ để quay lại", kind=None):
    kind = kind or msg_kind(title)
    cv = Canvas()
    draw_status(cv)
    f1, f2, f3, fb = font(17, True), font(12), font(11), font(15, True)
    paras = [p.strip() for p in str(text).split("\n") if p.strip()]
    rows = [p.split(": ", 1) for p in paras if ": " in p]
    if kind == "info" and paras and len(rows) == len(paras) and len(rows) <= 3:
        msg_icon(cv, kind, W / 2, 26, 14)
        t = fit(title, fb, W - 20)
        cv.text(((W - tw(t, fb)) / 2, 46), t, fb, WHITE)
        cv.rr((14, 68, W - 14, 68 + 16 + 20 * len(rows)), 10, fill=PANEL)
        for i, (k, v) in enumerate(rows):
            y = 76 + i * 20
            cv.text((26, y), k, f2, DIM)
            v = fit(v, f2, W - 52 - tw(k, f2) - 12)
            cv.text((W - 26 - tw(v, f2), y), v, f2, (220, 225, 238))
    elif kind == "warn":
        msg_icon(cv, kind, W / 2, 26, 14)
        t = fit(title, fb, W - 20)
        cv.text(((W - tw(t, fb)) / 2, 46), t, fb, WHITE)
        lines = []
        for p in paras:
            lines += wrap(p, f2, W - 52, 2)
        lines = lines[:4]
        cv.rr((14, 68, W - 14, 68 + 14 + 15 * len(lines)), 10, fill=PANEL)
        for i, l in enumerate(lines):
            cv.text((26, 75 + i * 15), l, f2, (220, 225, 238))
    else:
        msg_icon(cv, kind, W / 2, 44, 24)
        t = fit(title, f1, W - 20)
        cv.text(((W - tw(t, f1)) / 2, 79), t, f1, WHITE)
        if kind == "empty" and title.lower().startswith("không có kết quả") and paras:
            q = fit("“" + paras[0] + "”", f2, W - 80)
            w = tw(q, f2) + 24
            cv.rr(((W - w) / 2, 105, (W + w) / 2, 127), 11, fill=PANEL, outline=LINE)
            cv.text(((W - tw(q, f2)) / 2, 108), q, f2, (220, 225, 238))
            if hint == "Bấm nút bất kỳ để quay lại":
                hint = "Thử từ khóa khác"
        else:
            lines = []
            for p in paras:
                lines += wrap(p, f2, W - 44, 2)
            for i, l in enumerate(lines[:3]):
                cv.text(((W - tw(l, f2)) / 2, 104 + i * 14), l, f2, (205, 211, 226))
    if hint:
        cv.text(((W - tw(hint, f3)) / 2, H - 20), hint, f3, DIM)
    return cv.done()


SK_A, SK_B = (30, 37, 60), (46, 56, 88)
SK_LA, SK_LB = (23, 28, 46), (34, 41, 66)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


SK_ROWS = ((190, 110), (160, 90), (200, 120))


def render_searching(title, phase=0.0, rects=True):
    cv = Canvas()
    cv.rr((0, 0, W, 26), 0, fill=PANEL)
    cv.rr((0, 26, W, 26), 0, fill=LINE)
    sl = draw_status(cv)
    icon(cv, "search", 16, 12, ACC)
    f = font(13, True)
    cv.text((30, 4), fit(title, f, sl - 40), f, WHITE)
    for i, (w1, w2) in enumerate(SK_ROWS if rects else ()):
        y = 36 + i * 38
        t = 0.5 + 0.5 * math.sin(phase * 2 * math.pi - i * 0.9)
        c, l = mix(SK_A, SK_B, t), mix(SK_LA, SK_LB, t)
        cv.rr((12, y, 67, y + 31), 5, fill=c)
        cv.rr((78, y + 3, 78 + w1, y + 11), 4, fill=c)
        cv.rr((78, y + 19, 78 + w2, y + 25), 3, fill=l)
    f3 = font(11)
    hint = "Bấm núm để hủy"
    cv.text(((W - tw(hint, f3)) / 2, H - 20), hint, f3, DIM)
    return cv.done()


def _shape(kind, r, x, y, w, h, ca, cb, off=0):
    return struct.pack(">BBhhhhBBBBBBh", kind, r, x, y, w, h, *ca, *cb, off)


def pack_anim_frame(img, shapes, period_ms):
    return b"s", struct.pack(">BH", len(shapes), period_ms) + b"".join(shapes) + rle_img(img)


def pack_skeleton(title):
    shapes = []
    for i, (w1, w2) in enumerate(SK_ROWS):
        y, off = 36 + i * 38, int(-i * 900)
        shapes.append(_shape(0, 5, 12, y, 56, 32, SK_A, SK_B, off))
        shapes.append(_shape(0, 4, 78, y + 3, w1 + 1, 9, SK_A, SK_B, off))
        shapes.append(_shape(0, 3, 78, y + 19, w2 + 1, 7, SK_LA, SK_LB, off))
    return pack_anim_frame(render_searching(title, 0.0, rects=False), shapes, 1200)


def pack_power_off():
    spin = _shape(1, 32, W // 2, 62, 3, 240, ACC, ACC)
    return pack_anim_frame(render_power_off(0.0, arc=False), [spin], 1000)


def toast_overlay(text):
    f = font(13, True)
    text = fit(text, f, W - (60 if W > H else 24))
    w, h = int(tw(text, f)) + 24, 25
    pill = Canvas(w, h, (0, 0, 0))
    pill.rr((0, 0, w - 1, h - 1), 12, fill=(0, 0, 0), outline=ACC)
    pill.text((12, 3), text, f, WHITE)
    mask = _round_mask(w, h, 12)
    img = Image.new("RGB", (w, h), BG)
    img.paste(pill.done(), (0, 0), mask)
    arr = np.asarray(img).copy()
    arr[np.asarray(mask) == 0] = KEY
    x0 = (W - w) // 2
    return b"\x01" + struct.pack(">HHHH", x0, H - 32, w, h) + rle_img(Image.fromarray(arr))


def render_loading(item, music=False):
    cv = Canvas()
    draw_status(cv)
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
    used = draw_battery(cv, W - 8, 5)
    right = W - 8 - (used + 8 if used else 0)
    cv.text((10, 3), fit(item.get("title", ""), ft, right - 10), ft, WHITE)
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


def render_music_top(item, paused, volume, note, buffering):
    cv = Canvas(W, MUSIC_SPLIT)
    ax, ay = 12, 12
    art = music_art(item["id"])
    if art:
        cv.paste(art, (ax, ay), AMASK)
    else:
        c = ART / 2
        cv.rr((ax, ay, ax + ART - 1, ay + ART - 1), 10, fill=PANEL)
        cv.ell((ax + c - 20, ay + c - 20, ax + c + 20, ay + c + 20), fill=(255, 255, 255, 14))
        icon(cv, "note", ax + c, ay + c, DIM)
    sl = draw_status(cv)
    x = ax + ART + 12
    maxw = W - x - 12
    f0, f1, f2 = font(10, True), font(15, True), font(12)
    if note:
        fn = font(11, True)
        cv.text((x, level_with_clock(fn, "ANG")), fit(note, fn, sl - x - 8), fn, GOLD)
    else:
        status = "ĐANG ĐỆM…" if buffering else ("TẠM DỪNG" if paused else "ĐANG PHÁT")
        cv.text((x, level_with_clock(f0, "ANG")), status, f0, GOLD if (paused or buffering) else ACC)
    y = ay + 14
    for l in wrap(item.get("title", ""), f1, maxw, 2):
        cv.text((x, y), l, f1, WHITE)
        y += 19
    ch = item.get("channel", "")
    if ch:
        cv.text((x, y + 2), fit(ch, f2, maxw), f2, DIM)
    vy = ay + ART - 6
    label = f"{volume}%"
    draw_speaker(cv, x, vy, volume)
    cv.text((W - 12 - tw(label, f2), vy - 8), label, f2, WHITE)
    b0, b1 = x + 22, W - 20 - tw("100%", f2)
    cv.rr((b0, vy - 2, b1, vy + 2), 2, fill=(70, 78, 104))
    if volume > 0:
        cv.rr((b0, vy - 2, b0 + max(4, (b1 - b0) * volume / 100), vy + 2), 2, fill=WHITE)
    return cv.done()


def render_music_bottom(item, pos, paused, preview, native=False):
    oy = MUSIC_SPLIT
    cv = Canvas(W, H - oy)
    f2 = font(12)
    n = VIZ_BARS
    base, x0, span = 130 - oy, 12, W - 24
    pitch = span / n
    bw_ = pitch * 0.58
    for i in range(n):
        bx = x0 + i * pitch + (pitch - bw_) / 2
        cv.rr((bx, base - 2, bx + bw_, base), 1, fill=LINE)
    dur = item.get("dur") or 0
    by, bx0, bx1 = 138 - oy, 12, W - 12
    live = is_radio(item)
    cv.rr((bx0, by - 2, bx1, by + 2), 2, fill=ACC if live else (70, 78, 104))
    if dur and not native:
        px = max(bx0 + 3, bx0 + (bx1 - bx0) * min(1.0, pos / dur))
        cv.rr((bx0, by - 2, px, by + 2), 2, fill=ACC)
        cv.ell((px - 5, by - 5, px + 5, by + 5), fill=WHITE)
    tot = "TRỰC TIẾP" if live else fmt_time(dur) if dur else "--:--"
    if not native:
        cv.text((bx0, by + 7), fmt_time(pos), f2, GOLD if preview else WHITE)
    cv.text((bx1 - tw(tot, f2), by + 7), tot, f2, (205, 211, 226))
    cx, cy = W / 2, by + 15
    if paused:
        cv.poly([(cx - 5, cy - 7), (cx - 5, cy + 7), (cx + 8, cy)], WHITE)
    else:
        cv.rr((cx - 6, cy - 7, cx - 2, cy + 7), 1, fill=WHITE)
        cv.rr((cx + 2, cy - 7, cx + 6, cy + 7), 1, fill=WHITE)
    return cv.done()


MUSIC_TOP = {}


def render_music(item, pos, paused, preview, volume, note="", buffering=False, native=False):
    key = (item["id"], item.get("title"), item.get("channel"), paused, volume, note,
           buffering, THUMB_VER[0], BATT[0], NET[0], time.strftime("%H:%M"))
    top = MUSIC_TOP.get(key)
    if top is None:
        top = render_music_top(item, paused, volume, note, buffering)
        if len(MUSIC_TOP) > 8:
            MUSIC_TOP.clear()
        MUSIC_TOP[key] = top
    img = Image.new("RGB", (W, H), BG)
    img.paste(top, (0, 0))
    img.paste(render_music_bottom(item, pos, paused, preview, native), (0, MUSIC_SPLIT))
    return img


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
    ft, fd, fs, fb, fm = font(56, True), font(14), font(12), font(18, True), font(12, True)
    draw_status(cv, at_clock=False)
    centered(cv, 3, f"{t.tm_hour:02d}:{t.tm_min:02d}", ft, WHITE)
    centered(cv, 66, f"{WEEKDAYS[t.tm_wday]}, {t.tm_mday:02d}/{t.tm_mon:02d}/{t.tm_year}", fd, (205, 211, 226))
    ld, lm, ly, leap = solar2lunar(t.tm_mday, t.tm_mon, t.tm_year)
    lunar = f"Âm lịch {ld}/{lm}{' nhuận' if leap else ''} {year_name(ly)}"
    special = holiday_of(t.tm_mday, t.tm_mon, t.tm_year) or ("Mùng 1" if ld == 1 else "Rằm" if ld == 15 else "")
    text = fit(f"{lunar} · {special}" if special else lunar, fs, W - 60)
    pw = tw(text, fs) + 24
    cv.rr(((W - pw) / 2, 88, (W + pw) / 2, 106), 9, fill=(255, 196, 0, 36))
    cv.text(((W - pw) / 2 + 12, 89), text, fs, GOLD)
    cv.rr((14, 116, W - 14, 157), 10, fill=PANEL)
    if w:
        weather_icon(cv, w["code"], 38, 134)
        tt = f"{round(w['t'])}°C"
        cv.text((62, 116), tt, fb, WHITE)
        cv.text((62, 137), wmo_text(w["code"]), fs, DIM)
        name = fit(CITIES[city][0], fm, 150)
        rng = f"{round(w['lo'])}° – {round(w['hi'])}°"
        cv.text((W - 24 - tw(name, fm), 118), name, fm, (205, 211, 226))
        cv.text((W - 24 - tw(rng, fs), 137), rng, fs, DIM)
    else:
        centered(cv, 128, f"{CITIES[city][0]} · đang lấy thời tiết…", fs, DIM)
    page_dots(cv, PAGE_CLOCK)
    return cv.done()


def render_forecast(w, city):
    cv = Canvas()
    header(cv, f"Thời tiết {CITIES[city][0]}", f"{FORECAST_DAYS} ngày")
    days = (w or {}).get("days") or []
    if not days:
        centered(cv, 82, "Đang lấy dự báo…", font(14), DIM)
    else:
        f34, fb, fs = font(34, True), font(12, True), font(12)
        blue = (90, 160, 255)
        cv.rr((8, 32, 120, 157), 12, fill=SEL)
        weather_icon(cv, w["code"], 64, 54)
        tt = f"{round(w['t'])}°"
        cv.text((64 - tw(tt, f34) / 2, 74), tt, f34, WHITE)
        cond = wmo_text(w["code"])
        cv.text((64 - tw(cond, fs) / 2, 117), cond, fs, (205, 211, 226))
        if days[0].get("rain") is not None:
            rt = f"Mưa {round(days[0]['rain'])}%"
            cv.text((64 - tw(rt, fs) / 2, 134), rt, fs, blue)
        for i, d in enumerate(days[1:FORECAST_DAYS]):
            y = 34 + i * 25
            yy, mm, dd = map(int, d["date"].split("-"))
            name = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"][date(yy, mm, dd).weekday()]
            cv.text((130, y), name, fb, WHITE)
            col = GOLD if d["code"] <= 1 else (200, 208, 225) if d["code"] < 51 else blue
            cv.ell((158, y + 4, 168, y + 14), fill=col)
            if d.get("rain") is not None:
                cv.rr((178, y + 7, 232, y + 11), 2, fill=LINE)
                cv.rr((178, y + 7, 178 + max(3, 54 * d["rain"] / 100), y + 11), 2, fill=blue)
            lo, hi = f"{round(d['lo'])}°", f"{round(d['hi'])}°"
            cv.text((W - 8 - tw(lo, fs), y), lo, fs, DIM)
            cv.text((W - 8 - tw(lo, fs) - 6 - tw(hi, fs), y), hi, fs, WHITE)
    page_dots(cv, PAGE_WEATHER)
    return cv.done()


def render_calendar(t, offset):
    cv = Canvas()
    year, month = divmod(t.tm_year * 12 + t.tm_mon - 1 + offset, 12)
    month += 1
    first = date(year, month, 1)
    count = (date(year + month // 12, month % 12 + 1, 1) - first).days
    ft, fh, fd, fl = font(13, True), font(10, True), font(12, True), font(8)
    draw_status(cv)
    title = f"Tháng {month}/{year}"
    cv.text((10, 4), title, ft, WHITE)
    ax = 10 + tw(title, ft) + 16
    cv.poly([(ax, 12), (ax + 6, 8), (ax + 6, 16)], DIM)
    cv.poly([(ax + 26, 12), (ax + 20, 8), (ax + 20, 16)], DIM)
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
            cv.rr((x + 2, y, x + cw - 2, y + 18), 6, fill=ACC)
            note = hol
        num = WHITE if today else (255, 107, 97) if hol or col == 6 else WHITE
        cv.text((x + 8, y + 1), str(day), fd, num)
        lunar = f"{ld}/{lm}" if ld == 1 else str(ld)
        lc = (255, 232, 228) if today else GOLD if ld in (1, 15) else DIM
        cv.text((x + cw - 5 - tw(lunar, fl), y + 6), lunar, fl, lc)
    if offset:
        note = "Giữ núm và xoay để đổi tháng"
    else:
        ld, lm, ly, _ = solar2lunar(t.tm_mday, t.tm_mon, t.tm_year)
        note = note or f"Hôm nay âm lịch {ld}/{lm} {year_name(ly)}"
    note = fit(note, fh, W - 60)
    pw = tw(note, fh) + 20
    cv.rr(((W - pw) / 2, 146, (W + pw) / 2, 159), 6, fill=(255, 196, 0, 36))
    cv.text(((W - pw) / 2 + 10, 146), note, fh, GOLD)
    page_dots(cv, PAGE_CALENDAR)
    return cv.done()


def fmt_rate(v):
    return f"{v / 1048576:.1f} MB/s" if v >= 1048576 else f"{v / 1024:.0f} KB/s"


def render_pc(st, hist):
    cv = Canvas()
    header(cv, "Máy tính", socket.gethostname()[:18])
    fs, fp = font(11), font(15, True)
    if psutil is None:
        centered(cv, 70, "Chưa cài psutil", font(15, True), GOLD)
        centered(cv, 95, "Xem cách cài trên máy tính hoặc web", fs, DIM)
    elif not st:
        centered(cv, 82, "Đang đo…", font(14), DIM)
    else:
        rings = [("CPU", st["cpu"], ""), ("RAM", st["ram"], f"{st['used']:.1f}/{st['total']:.0f} GB"),
                 ("Ổ đĩa", st["disk"], "")]
        for i, (name, pct, sub) in enumerate(rings):
            cx, cy, r = 56 + i * 104, 59, 24
            col = ACC if pct >= 85 else GOLD
            cv.ell((cx - r, cy - r, cx + r, cy + r), outline=LINE, width=5)
            end = -90 + 3.6 * min(100.0, max(1.0, pct))
            cv.bd.arc(((cx - r) * 2, (cy - r) * 2, (cx + r) * 2, (cy + r) * 2), -90, end, fill=col, width=10)
            label = f"{pct:.0f}%"
            cv.text((cx - tw(label, fp) / 2, cy - 10), label, fp, WHITE)
            cv.text((cx - tw(name, fs) / 2, 87), name, fs, (205, 211, 226))
            if sub:
                cv.text((cx - tw(sub, fs) / 2, 99), sub, fs, DIM)
        green = (52, 199, 89)
        cv.rr((10, 114, W - 10, 158), 9, fill=PANEL)
        cv.poly([(20, 122), (28, 122), (24, 128)], green)
        cv.text((34, 117), fmt_rate(st["down"]), fs, green)
        up = fmt_rate(st["up"])
        ux = W - 20 - tw(up, fs)
        cv.poly([(ux - 14, 128), (ux - 6, 128), (ux - 10, 122)], GOLD)
        cv.text((ux, 117), up, fs, GOLD)
        if len(hist) > 1:
            step = (W - 40) / 59
            pts = [(W - 20 - (len(hist) - 1 - i) * step, 154 - 14 * v / 100) for i, v in enumerate(hist)]
            cv.line(pts, ACC, 1.5)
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
                  "viz": True, "playlists": [], "serial": False, "telex": True}
        self._timer = None
        self._lock = threading.Lock()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self.d.update(data)
        except (OSError, ValueError):
            pass

    _io = threading.Lock()

    def _write(self):
        with self._io:
            with self._lock:
                self._timer = None
            tmp = self.path.with_name(self.path.name + ".tmp")
            try:
                text = json.dumps(self.d, ensure_ascii=False, indent=1)
                with open(tmp, "w", encoding="utf-8") as f:
                    f.write(text)
                    f.flush()
                    os.fsync(f.fileno())
                tmp.replace(self.path)
            except (OSError, RuntimeError) as e:
                dbg("[store]", clean(e))
                if isinstance(e, RuntimeError):
                    self.save()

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
    vw, vh = (W, 96) if W < H else (W, H)
    fill = "max" if W < H else "min"
    k = f"if(lt(iw,ih),{fill}({W}/iw,{H}/ih),max({vw}/iw,{vh}/ih))"
    vf = (f"fps={fps}{start},scale=w='ceil(iw*{k}/2)*2':h='ceil(ih*{k}/2)*2':"
          f"flags=bicubic+accurate_rnd+full_chroma_int,"
          f"crop='min(iw,{W})':'min(ih,if(lt(iw,ih),{H},{vh}))',"
          f"pad={W}:{H}:(ow-iw)/2:'if(lt(iw,ih),(oh-ih)/2,{28 if W < H else 0})':black,setsar=1")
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
                d, a = self.s.recvfrom(256)
                if d[:1] == b"?" and secrets.compare_digest(d[1:], AUTH_KEY.encode()):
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
                    dbg(f"[audio] nguồn '{name}' lỗi: {clean(e)}")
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
                dbg(f"[audio] nguồn '{name}' {'bị đứt giữa chừng' if sent else 'không ra tiếng'}, "
                      f"thử nguồn khác. {clean(why)}")
            self.failed = sent == 0
            self.ready.set()
            if not self._wait_gate():
                return
            if sent == 0:
                dbg("[audio] không lấy được tiếng, phát hình không tiếng")
                app.disp.ctrl(b"X", struct.pack(">H", self.sess))
            else:
                app.disp.audio_end(self.sess)
        except Exception as e:
            dbg("[audio]", clean(e))
        finally:
            self.ready.set()
            self.done.set()

    def _pump(self, ff, base, timeout):
        app = self.app
        box, carry = [0], b""
        seen = [False]

        def watchdog():
            if not seen[0]:
                dbg(f"[audio] {timeout:.0f}s chưa có dữ liệu tiếng")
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
            dbg(f"[{tag}]", line)
            lines.append(line)


def kill_all(procs):
    for p in procs:
        try:
            p.kill()
        except OSError:
            pass


class Entry:
    def __init__(self, label, sub="", act=None, item=None, fav=False, adj=None, icon=None, head=False):
        self.label, self.sub, self.act, self.item, self.fav = label, sub, act, item, fav
        self.adj, self.icon, self.head = adj, icon, head
        self.playing = False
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
        if self.entries and self.entries[self.idx].head:
            self.move(1)

    def move(self, d, wrap=True):
        if not self.entries:
            return
        n = len(self.entries)
        step = 1 if d > 0 else -1
        for _ in range(abs(d)):
            i = self.idx
            for _ in range(n):
                i = (i + step) % n if wrap else max(0, min(n - 1, i + step))
                if not self.entries[i].head:
                    break
            if not self.entries[i].head:
                self.idx = i


class PlaylistMenu(Menu):
    def __init__(self, app, title):
        self.app, self.mark = app, -1
        super().__init__(title, app._playlist_entries, "video")

    def refresh(self):
        super().refresh()
        now = next((i for i, e in enumerate(self.entries) if e.playing), -1)
        if now >= 0 and now != self.mark:
            if self.mark < 0 or self.idx == self.mark:
                self.idx = now
            self.mark = now


TELEX_TONES = {"s": "\u0301", "f": "\u0300", "r": "\u0309", "x": "\u0303", "j": "\u0323"}
TELEX_HAT = {"a": "â", "e": "ê", "o": "ô"}
TELEX_W = {"a": "ă", "o": "ơ", "u": "ư"}
SYLLABLE_RE = re.compile("(ngh|ng|nh|ch|gh|gi|kh|ph|qu|th|tr|[bcdđghklmnpqrstvx])?"
                         "([aăâeêioôơuưy]+)(ch|ng|nh|[cmnpt])?")
CODA_VOWELS = set("a ă â e ê i o ô ơ u ư y iê yê uâ uô ươ oa oă oe uê uy uyê oo".split())


def _syllable(base):
    m = SYLLABLE_RE.fullmatch(base)
    return m if m and (not m.group(3) or m.group(2) in CODA_VOWELS) else None


def _split_tone(word):
    tone, out = "", []
    for c in word:
        d = unicodedata.normalize("NFD", c)
        tone = next((m for m in d if m in TELEX_TONES.values()), tone)
        out.append(unicodedata.normalize("NFC", "".join(m for m in d if m not in TELEX_TONES.values())))
    return "".join(out), tone


def _put_tone(base, tone):
    m = _syllable(base)
    if not tone or not m:
        return base
    vow, marked = m.group(2), [i for i, c in enumerate(m.group(2)) if c in "ăâêôơư"]
    if marked:
        i = marked[-1]
    elif m.group(3):
        i = len(vow) - 1
    else:
        i = 1 if len(vow) == 3 else 0
    i += m.start(2)
    return base[:i] + unicodedata.normalize("NFC", base[i] + tone) + base[i + 1:]


def telex(text, key):
    word = re.search(r"[^\W\d_]*$", text).group()
    head = text[:len(text) - len(word)]
    base, tone = _split_tone(word)
    if not word or word != word.lower():
        return text + key

    def done(b, t=tone):
        return head + _put_tone(b, t)

    if key in TELEX_TONES or key == "z":
        new = TELEX_TONES.get(key, "")
        if tone and tone == new:
            return head + base + key
        if (new or tone) and _syllable(base):
            return done(base, new)
        return text + key
    if key == "d":
        if word == "d":
            return head + "đ"
        if word == "đ":
            return head + "dd"
    if key in TELEX_HAT:
        if base[-1] == key and _syllable(base[:-1] + TELEX_HAT[key]):
            return done(base[:-1] + TELEX_HAT[key])
        if base[-1] == TELEX_HAT[key]:
            return done(base[:-1] + key) + key
    if key == "w":
        half = "ưo" if "ưo" in base else "uơ" if "uơ" in base else ""
        if half and _syllable(base.replace(half, "ươ")):
            return done(base.replace(half, "ươ"))
        if any(c in base for c in "ăơư"):
            return done(base.translate(str.maketrans("ăơư", "aou"))) + key
        if "uo" in base:
            new = base.replace("uo", "ươ")
        elif "ua" in base and "qua" not in base:
            new = base.replace("ua", "ưa")
        else:
            i = next((base.rfind(v) for v in "aou" if v in base), -1)
            if base.startswith("qu") and base[i:i + 1] == "u":
                i = -1
            new = base if i < 0 else base[:i] + TELEX_W[base[i]] + base[i + 1:]
        if new != base and _syllable(new):
            return done(new)
        return text + key
    return done(base + key) if tone and _syllable(base + key) else text + key


class Keyboard:
    ROWS = [list("1234567890"), list("qwertyuiop"), list("asdfghjkl-"), list("zxcvbnm.,'")]
    SUG = len(ROWS) + 1

    def __init__(self, title="Tìm kiếm", ok="Tìm"):
        self.text, self.r, self.c = "", 1, 0
        self.telex = True
        self.title = title
        self.sug = []
        self.FUNC = [("Cách", "SPACE"), ("Xóa", "DEL"), (ok, "OK"), ("Hủy", "ESC")]
        self.ROWS = P_KB_ROWS if W < H else Keyboard.ROWS
        self.SUG = len(self.ROWS) + 1

    def width(self, r):
        if r == self.SUG:
            return len(self.sug)
        return len(self.FUNC) if r == len(self.ROWS) else len(self.ROWS[0])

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
            ch = self.ROWS[self.r][self.c]
            if self.telex and len(self.text) < 60:
                self.text = telex(self.text, ch)
            else:
                self.add(ch)
        return None


def frame_msg(tag, payload=b""):
    return struct.pack(">cI", tag, len(payload)) + payload


class Display:
    def __init__(self):
        self.cond = threading.Condition()
        self.q = deque()
        self.ui = None
        self.bright, self.bver = 200, 1
        self.rot, self.fver = 0, 1
        self.volume, self.vver = 70, 1
        self.layers = {0: [0, None], 1: [0, None]}
        self.client = 0
        self.dim = False
        self.night = False
        self.off = False
        self.native = False
        self.anim = False
        self.tcp_video = False
        self.vcond = threading.Condition()
        self.vq = deque()
        self.vlink = 0
        self.vlink_id = 0
        self.acond = threading.Condition()
        self.aq = deque()
        self.alink = 0
        self.alink_id = 0

    def push(self, kind, data):
        with self.cond:
            self.ui = (kind, data)
            last_c = -1
            for i, (t, _) in enumerate(self.q):
                if t == "C":
                    last_c = i
            q = [x for i, x in enumerate(self.q) if not (x[0] == "U" and i > last_c)]
            q.insert(last_c + 1, ("U", frame_msg(kind, data)))
            self.q = deque(q)
            self.cond.notify_all()

    def ctrl(self, tag, payload=b""):
        with self.cond:
            self.q.append(("C", frame_msg(tag, payload)))
            self.cond.notify_all()

    def ctrl_latest(self, tag, payload):
        with self.cond:
            self.q = deque(x for x in self.q if not (x[0] == "C" and x[1][:1] == tag))
            self.q.append(("C", frame_msg(tag, payload)))
            self.cond.notify_all()

    def audio_end(self, sess):
        msg = frame_msg(b"Y", struct.pack(">H", sess))
        if self.alink:
            with self.acond:
                self.aq.append(msg)
                self.acond.notify_all()
            return
        if self.vlink:
            with self.vcond:
                self.vq.append(msg)
                self.vcond.notify_all()
            return
        self.ctrl(b"Y", struct.pack(">H", sess))

    def audio(self, sess, off, data):
        msg = frame_msg(b"A", struct.pack(">HI", sess, off) + data)
        if self.alink:
            with self.acond:
                self.aq.append(msg)
                self.acond.notify_all()
            return
        if self.vlink:
            with self.vcond:
                self.vq.append(msg)
                self.vcond.notify_all()
            return
        with self.cond:
            self.q.append(("A", msg))
            self.cond.notify_all()

    def reset(self, sess, active, audio, rate=0, video=False):
        with self.cond:
            if self.tcp_video:
                self.q = deque(x for x in self.q if x[0] not in ("T", "A"))
            with self.vcond:
                self.vq.clear()
            with self.acond:
                self.aq.clear()
            flags = (1 if audio else 0) | (2 if active else 0) | (4 if video else 0)
            self.q.append(("C", frame_msg(b"R", struct.pack(">HBI", sess, flags, rate))))
            self.cond.notify_all()

    def video(self, sess, pts, jpg):
        msg = frame_msg(b"T", struct.pack(">HI", sess, pts) + jpg)
        if self.vlink:
            with self.vcond:
                self.vq.append(msg)
                while sum(1 for m in self.vq if m[:1] == b"T") > VQ_MAX:
                    for i, m in enumerate(self.vq):
                        if m[:1] == b"T":
                            del self.vq[i]
                            break
                self.vcond.notify_all()
            return
        with self.cond:
            self.q.append(("T", msg))
            while sum(1 for x in self.q if x[0] == "T") > VQ_MAX:
                for i, x in enumerate(self.q):
                    if x[0] == "T":
                        del self.q[i]
                        break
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

    def set_rot(self, rot):
        with self.cond:
            self.rot = rot
            self.fver += 1
            self.ui = None
            stale = (b"N", b"J", b"O", b"K", b"j")
            self.q = deque(x for x in self.q
                           if x[0] not in ("U", "T") and not (x[0] == "C" and x[1][:1] in stale))
            for layer in self.layers.values():
                layer[0] += 1
                layer[1] = None
            self.cond.notify_all()

    def set_volume(self, v):
        with self.cond:
            self.volume = max(0, min(100, int(v)))
            self.vver += 1
            self.cond.notify_all()


class App:
    def __init__(self):
        self.lock = threading.RLock()
        self.disp = Display()
        self.store = Store(DATA_FILE)
        self.disp.bright = int(self.store.d.get("bright", 205))
        self.disp.rot = int(self.store.d.get("rot", 2 if self.store.d.get("flip") else 0)) % 4
        set_geometry(self.disp.rot)
        self.disp.volume = max(0, min(100, int(self.store.d.get("volume", 50))))
        self.results, self.results_q = [], ""
        self.queue, self.ctx, self.ctx_i = [], [], 0
        self.ctx_title = ""
        self.cur = None
        self.loading_item = None
        self.music = False
        self.mnote_text, self.mnote_until = "", 0.0
        self.gen = self.token = 0
        self.procs = []
        self.paused = False
        self.pos = 0.0
        self.osd_until = 0.0
        self.shown = False
        self.hud_key = None
        self.note_id = 0
        self.toast_text, self.toast_until = "", 0.0
        self.msess = 0
        self.dev_ms = 0
        self.dev_at = clock()
        self.ms_start = 0.0
        self.acked = 0
        self.kb = None
        self.draft = ""
        self.suspended = None
        self.batt_warned = 101
        self.msg_fn = None
        self.view = "menu"
        self.pm = None
        self.bg = False
        self.skip_at = 0.0
        self.kbd_sent_at = -100.0
        self.turn_at, self.turn_key, self.turn_streak = 0.0, "", 0
        self.sug_timer = None
        self.page, self.month_off = PAGE_CLOCK, 0
        self.pc_stats, self.pc_hist, self.pc_net = None, deque(maxlen=60), None
        self.sug_cache = {}
        self.web_url = ""
        self.lan_url = ""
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
        self.weather, self.weather_at, self.weather_busy = None, -1e9, False
        self.clock_sig = None
        self.foryou = None
        NORM[0] = bool(self.store.d.get("norm", True))
        SERIAL[0] = bool(self.store.d.get("serial", False))
        self.queue = [slim(x) for x in self.store.d.get("queue") or [] if x.get("id")]
        self.played, self.trail, self.next_pick = set(), [], None
        self.sleep_min, self.sleep_at = 0, 0.0
        self.active_at = clock()
        self.idle_at = clock()
        self.standby = False
        self.powered_off = False
        self.segments, self.seg_done, self.seg_vid = [], set(), None
        self.pin_fails = {}
        self.pin_all = (0, 0.0)
        self.anim_gen, self.anim_menu, self.anim_at = 0, None, None
        self.anim_from, self.anim_t0 = None, 0.0
        self.anim_ev = threading.Event()
        self.native_sig, self.native_rows = None, None
        self.ov_cache = (None, None)
        self.kbd_sig, self.kbd_sug = None, None
        self.key_count = 0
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
        sig = (m.title, getattr(m, "sub", ""), m.idx, m.editing, m.kind, toast, THUMB_VER[0], BATT[0], NET[0], time.strftime("%H:%M"),
               tuple((e.label, e.sub, e.fav, e.icon, e.playing) for e in m.entries))
        hit = self.rcache.get(sig)
        if hit:
            return hit
        res = pack_ui(render_menu(m, toast))
        if len(self.rcache) > 40:
            self.rcache.pop(next(iter(self.rcache)))
        self.rcache[sig] = res
        return res

    def _native_ok(self, m):
        if not self.disp.native or m.kind == "power" or not m.entries:
            return False
        if self._toast_now() and not self.disp.anim:
            return False
        if self.view == "menu":
            return m is self.stack[-1]
        return self.view == "pmenu" and m is self.pm

    def _overlay_payload(self):
        text = self._toast_now()
        if text != self.ov_cache[0]:
            self.ov_cache = (text, toast_overlay(text) if text else b"\x00")
        return self.ov_cache[1]

    def _publish_searching(self, title):
        if self.disp.anim:
            self.disp.push(*pack_skeleton(title))
        else:
            self._publish(render_searching(title))

    def _publish_native(self, m):
        anim = bool(self.store.d.get("anim", True))
        shape = (m.title, m.kind, anim, tuple((e.head, bool(e.adj), e.label if e.head else None) for e in m.entries))
        edit_i = m.idx if m.editing else -1
        rows = [(e.label, e.sub, e.fav, e.icon, bool(e.adj), i == edit_i) + vrow_extra(m, e)
                for i, e in enumerate(m.entries)]
        patches = None
        if shape == self.native_sig and self.native_rows is not None and m.kind != "grid":
            patches = [i for i, (a, b) in enumerate(zip(rows, self.native_rows)) if a != b and not m.entries[i].head]
            if len(patches) > 6:
                patches = None
        if patches is None and (shape != self.native_sig or self.native_rows != rows):
            content = native_content(m, anim)
            if content is None:
                return False
            self.disp.ctrl_latest(b"N", content)
        elif patches:
            for i in patches:
                self.disp.ctrl(b"J", native_row_patch(m, i))
        self.native_sig, self.native_rows = shape, rows
        if self.disp.anim:
            self.disp.ctrl_latest(b"O", self._overlay_payload())
        self.disp.push(b"n", native_state(m, self.key_count))
        return True

    def _publish_menu(self, m):
        if self._native_ok(m) and self._publish_native(m):
            return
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
            self._publish_kbd()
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

    def refresh_status(self):
        with self.lock:
            if self.anim_at is not None:
                return
            v = self.view
            if v in ("menu", "pmenu", "kbd"):
                self._render_current()
            elif v == "clock" and self.page not in (PAGE_CLOCK, PG_PHOTO):
                self.clock_sig = None
                self._clock_refresh()
            elif v == "msg" and self.msg_fn:
                self._publish(self.msg_fn())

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
            if self.view in ("menu", "pmenu") and self.anim_at is None:
                self._render_current()
            elif self.view == "loading" and self.loading_item:
                self._publish(render_loading(self.loading_item, self.music))

    def show_message(self, title, text, hint="Bấm nút bất kỳ để quay lại"):
        with self.lock:
            self.view = "msg"
            self.msg_fn = lambda: render_message(title, text, hint=hint)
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
        self.dev_at = clock()
        return self.msess

    def on_batt(self, pct):
        with self.lock:
            lv = "usb" if pct == 101 else pct if 0 <= pct <= 100 else None
            self._batt_warn(lv)
            old = BATT[0]
            if isinstance(lv, int) and isinstance(old, int) and abs(lv - old) < 3 and lv not in (0, 100):
                return
            if lv == BATT[0]:
                return
            BATT[0] = lv
            if self.view == "clock" or (self.view == "menu" and self.anim_at is None):
                self._render_current()

    def _batt_warn(self, lv):
        if not isinstance(lv, int) or lv > LOW_BATT[-1] + 10:
            self.batt_warned = 101
            return
        level = next((x for x in LOW_BATT if lv <= x < self.batt_warned), None)
        if level is None:
            return
        text = f"Pin yếu {lv}%, hãy cắm sạc"
        if self.view == "player" and not self.bg:
            self._note(f"Pin yếu {lv}%" if self.music else text, 4)
        elif self.view in ("menu", "pmenu"):
            self.toast(text, 4)
        elif self.view == "clock":
            self.show_message("Pin yếu", text)
        else:
            return
        self.batt_warned = level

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

    def _audible(self):
        return self.cur is not None and (self.bg or self.view in ("player", "pmenu"))

    def dev_ms_for(self, sess):
        return self.dev_ms if self.msess == sess else 0

    def _dev_ms_now(self):
        ms = self.dev_ms
        if self.paused or ms <= 0:
            return ms
        return ms + min(250, int((clock() - self.dev_at) * 1000))

    def on_pos(self, sess, ms):
        if sess != self.msess or ms < 0:
            return
        self.acked = sess
        self.dev_ms = ms
        self.dev_at = clock()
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
            dbg("[prefetch]", clean(e))

    def _tick_loop(self):
        while True:
            time.sleep(1.0)
            try:
                self._tick()
            except Exception as e:
                dbg("[tick]", clean(e))

    def _tick(self):
        with self.lock:
            now = clock()
            if self.sleep_at and now >= self.sleep_at:
                self.sleep_min, self.sleep_at = 0, 0.0
                self._remember(force=True)
                self.suspended = None
                self.idle_at = now
                self.standby_on()
                return
            watching = (self.bg or self.view in ("player", "loading")) and not self.paused
            if watching:
                self.idle_at = now
                if not self.music and not self.bg:
                    self.active_at = now
            elif self.view != "clock" and now - self.idle_at >= CLOCK_IDLE:
                held = None
                if self.cur:
                    self._remember(force=True)
                    held = (self.cur, self.pos)
                    self.stop()
                if self.kb:
                    self.draft = self.kb.text
                self.kb = None
                if held:
                    self.suspended = held
                    self.stack = self.stack[:1]
                    self.stack[0].idx = 0
                self.open_clock()
            off_mins = self.store.d.get("autooff", 30)
            if (off_mins and not watching and self.view == "clock" and not self.powered_off and not self.standby
                    and self.page not in (PAGE_PC, PG_PHOTO, PG_VIDEO) and not self.news_mode
                    and isinstance(BATT[0], int) and device_online()
                    and now - self.idle_at >= off_mins * 60):
                self.powered_off = True
                self.store.flush()
                self.disp.ctrl(b"Q", b"\x01")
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

    def on_connect(self):
        with self.lock:
            self.wake()
            if self.powered_off:
                self.powered_off = False
                self.kb = None
                self.stack = self.stack[:1]
                self.view = "menu"
                self._show_menu()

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

    def _serial_adj(self, d):
        on = not self.store.d.get("serial", False)
        self.store.d["serial"] = on
        self.store.save()
        SERIAL[0] = on
        self.disp.ctrl_latest(b"D", bytes([1 if on else 0]))

    def _pin_adj(self, d):
        s = self.store.d
        modes = ["random", "fixed", "off"]
        fixed = s.get("pin_fixed", PIN_FIXED)
        now = "off" if not s.get("pin_on", True) else "fixed" if s["pin"] == fixed else "random"
        new = modes[(modes.index(now) + d) % len(modes)]
        s["pin_on"] = new != "off"
        if new == "fixed":
            s["pin"] = fixed
        elif new == "random":
            pin = fixed
            while pin == fixed:
                pin = f"{secrets.randbelow(10000):04d}"
            s["pin"] = pin
        s["token"] = secrets.token_hex(16)
        self.store.save()

    def set_pin(self, pin):
        if not re.fullmatch(r"[0-9]{4}", pin):
            return {"error": "PIN phải gồm đúng 4 chữ số"}
        with self.lock:
            s = self.store.d
            s["pin"] = s["pin_fixed"] = pin
            s["pin_on"] = True
            s["token"] = secrets.token_hex(16)
            self.store.save()
            self._render_current()
        return {"ok": True}

    def check_pin(self, ip, pin):
        with self.lock:
            now = clock()
            if self.standby:
                self.sync_queue()
                return "standby"
            count, since = self.pin_fails.get(ip, (0, now))
            if now - since > PIN_LOCK:
                count, since = 0, now
            total, t0 = self.pin_all
            if now - t0 > PIN_LOCK:
                total, t0 = 0, now
            if count >= PIN_TRIES or total >= PIN_TRIES_ALL:
                return "locked"
            if secrets.compare_digest(pin.encode(), str(self.store.d["pin"]).encode()):
                self.pin_fails.pop(ip, None)
                return "ok"
            self.pin_fails[ip] = (count + 1, since)
            self.pin_all = (total + 1, t0)
            return "wrong"

    def _load_segments(self, vid):
        self.segments = []
        if not self.store.d.get("sponsor", True):
            return

        def work():
            try:
                found = fetch_segments(vid, SB_MUSIC_CATS if self.music else SB_CATS)
            except Exception as e:
                dbg("[sponsor]", clean(e))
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
            if view == "menu":
                self.native_sig = self.native_rows = None
                self._show_menu()
            elif view == "kbd":
                self.kbd_sig = self.kbd_sug = None
                self._render_current()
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
        if self.music or W < H:
            with self.lock:
                self.note_id += 1
                nid = self.note_id
                self.mnote_text = text
                self.mnote_until = clock() + (sec or 3600)
            self._hud_update()
            if sec and not self.music:
                t = threading.Timer(sec, self._note_expire, (nid,))
                t.daemon = True
                t.start()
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
        if self.music or W < H:
            self._hud_update()
            return
        self.disp.set_layer(1, None)

    def _hud_update(self):
        with self.lock:
            if self.view != "player" or not self.cur or not self.shown:
                return
            now = clock()
            tall = W < H and not self.music
            vert = tall and bool(self.cur and VERTICAL.get(self.cur["id"]))
            show = self.paused or now < self.osd_until or (W < H and not vert)
            note = self.mnote_text if tall and now < self.mnote_until else ""
            preview = self.seek_target is not None
            cur, paused, music = self.cur, self.paused, self.music
            pos = self.seek_target if preview else self.pos
            if music:
                note = self.mnote_text if now < self.mnote_until else ""
                buffering = self.dev_ms == 0 and not paused
                volume = self.disp.volume
                dur = cur.get("dur") or 0
                if not preview and not paused and not buffering:
                    pos = self.ms_start + self._dev_ms_now() / 1000.0
                    if dur:
                        pos = min(pos, dur)
                viz = self.store.d.get("viz", True)
                native = self.disp.native and bool(dur) and not preview and not is_radio(cur)
                ppx = int(296 * min(1.0, pos / dur)) if dur else 0
                tick = ("n", self.msess, self.ms_start) if native else (int(pos), ppx)
                key = ("m", cur["id"], tick, paused, preview, dur, cur.get("title"),
                cur.get("channel"), THUMB_VER[0], volume, note, buffering, viz, BATT[0],
                NET[0], time.strftime("%H:%M"))
                sess, start_ms = self.msess, int(self.ms_start * 1000)
            else:
                key = (show, cur["id"], int(pos) if show else 0, paused,
                       cur.get("dur") or 0, cur.get("title"), preview, BATT[0] if show else None)
                if tall:
                    key += (vert, note, NET[0], time.strftime("%H:%M"), THUMB_VER[0], len(self.queue), self.ctx_i)
            if key == self.hud_key:
                return
            self.hud_key = key
        if music:
            img = render_music(cur, pos, paused, preview, volume, note, buffering, native)
            if native:
                head = struct.pack(">HIIB", sess, start_ms, int(dur * 1000), 1 if viz else 0)
                kind, data = b"p", head + rle_img(img)
            if native and len(data) <= MAX_FRAME:
                pass
            elif native:
                kind, data = pack_ui(render_music(cur, pos, paused, preview, volume, note, buffering), True)
            elif viz:
                kind, data = b"u", rle16(np.ascontiguousarray(to565(img)).ravel())
            else:
                kind, data = pack_ui(img, True)
            with self.lock:
                if self.hud_key == key and self.view == "player":
                    self.disp.push(kind, data)
            return
        if vert:
            self.disp.set_layer(0, p_vert_bar(cur, pos, paused, preview) if show else None)
            self.disp.set_layer(1, layer_payload(1, 0, 0, p_video_top(note, 22)) if paused or note else None)
            return
        if tall:
            self.disp.set_layer(0, p_video_layer(cur, pos, paused, preview))
            self.disp.set_layer(1, layer_payload(1, 0, 0, p_video_top(note)))
            return
        pl = None
        if show:
            pl = layer_payload(0, 0, HUD_Y, render_hud(cur, pos, paused, preview))
        self.disp.set_layer(0, pl)

    def _hud_loop(self):
        while True:
            began = clock()
            try:
                self._hud_update()
            except Exception as e:
                dbg("[hud]", clean(e))
            time.sleep(max(0.005, 0.2 - (clock() - began)))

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
            if self.view == "kbd" and self.kb:
                self.draft = self.kb.text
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

    def resume_suspended(self):
        with self.lock:
            if not self.suspended:
                return
            item, pos = self.suspended
            self.stack = self.stack[:1]
            self.play(item, start=max(pos, 0.01))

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
            asleep = self.standby
            self.wake()
            if asleep and self.view != "clock":
                return
            v = self.view
            if k == "G":
                if clock() - self.kbd_sent_at > 2.0:
                    if self.music and self.cur and not self.bg and v in ("player", "pmenu"):
                        self.browse_home()
                    else:
                        self.go_home()
                return
            if v == "menu":
                self._menu_key(self.stack[-1], k, self.back)
            elif v == "pmenu":
                self._menu_key(self.pm, k, self._pm_back)
            elif v == "kbd":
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
                elif k in ("u", "d", "l", "r") or self._clock_wants(k):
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
        return (c, i // grid_cols(), s)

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
        img = render_grid(m, toast, at) if grid else render_menu(m, toast, at)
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
                    dbg("[anim]", clean(e))
                    with self.lock:
                        self.anim_gen += 1
                        self.anim_at = None
                        self._render_current()
                    break
                if not more:
                    break
                time.sleep(max(0.004, ANIM_STEP - (clock() - began)))

    def _power_key(self, m, k, back):
        n = len(m.entries)
        if k in ("l", "u"):
            m.idx = (m.idx - 1) % n
        elif k in ("r", "d"):
            m.idx = (m.idx + 1) % n
        elif k == "U":
                m.idx = 0
        elif k == "D":
            m.idx = n - 1
        elif k in ("k", "K"):
            e = m.entries[m.idx]
            if e.act:
                e.act()
        elif k == "B":
            back()
        elif k == "L":
            self.go_home()
            return
        self.anim_gen += 1
        self.anim_at = None
        self._render_current()

    def _menu_key(self, m, k, back):
        if k == "H":
            self.go_home()
            return
        if m.kind == "power":
            return self._power_key(m, k, back)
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
        page = (6 if m.kind == "video" else 7) if W < H else (4 if m.kind == "video" else 5)
        if k in ("u", "d"):
            n_sel = sum(1 for x in m.entries if not x.head)
            step = self._turn_step(k) if not grid and n_sel > ACCEL_MIN_ITEMS else 1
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
                m.idx = (m.idx + grid_cols()) % n
            elif e and e.adj:
                e.adj(1)
            elif e and e.item and self.view != "pmenu":
                self.item_menu(e.item)
            elif e and e.act:
                e.act()
        elif k == "l":
            if grid:
                m.idx = (m.idx - grid_cols()) % n
            elif e and e.adj:
                e.adj(-1)
            else:
                back()
        elif k == "K":
            if e and e.item and self.view != "pmenu":
                self.item_menu(e.item)
            elif e and e.act and not e.adj:
                e.act()
        elif k == "L":
            self.go_home()
        if m.entries and m.entries[m.idx].head:
            m.move(-1 if k in ("u", "U") else 1)
        if (self.store.d.get("anim", True) and m.entries and self._showing(m) and m.idx != before
                and not self._native_ok(m)):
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
            ok = self.view == "menu" and not self.bg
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
            self.kb.text = self.draft
            self.kb.telex = self.store.d.get("telex", True)
            self.kb.set_suggestions(self._local_suggest(self.draft))
            self.view = "kbd"
            self._publish_kbd()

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
                dbg("[suggest]", clean(e))
                return
            with self.lock:
                if found:
                    cache_put(self.sug_cache, text, found, 60)
                if found and self.kb is kb and self.view == "kbd" and kb.text == text:
                    kb.set_suggestions(found)
                    self._publish_kbd()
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
            if act == "OK" and self._kbd_submit():
                return
            if act == "ESC":
                self.draft = ""
                return self._kbd_close()
        elif k == "K":
            if self._kbd_submit():
                return
        elif k == "B":
            if not kb.text:
                self.draft = ""
                return self._kbd_close()
            kb.text = kb.text[:-1]
        elif k == "H":
            kb.add(" ")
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
        self._publish_kbd()

    def _kbd_close(self):
        self.kb, self.view = None, "menu"
        self._show_menu()

    def _kbd_submit(self):
        q = self.kb.text.strip()
        if not q:
            return False
        self.kb = None
        self.draft = ""
        self.kbd_sent_at = clock()
        self.search_async(q)
        return True

    def _publish_kbd(self):
        kb = self.kb
        if not kb:
            return
        if not self.disp.native:
            self._publish(render_keyboard(kb))
            return
        sig = (kb.title, tuple(kb.FUNC), len(kb.ROWS))
        if sig != self.kbd_sig:
            self.disp.ctrl_latest(b"K", kb_content(kb))
            self.kbd_sig, self.kbd_sug = sig, None
        sug = tuple(kb.sug)
        if sug != self.kbd_sug:
            self.disp.ctrl_latest(b"j", kb_sug_msg(kb))
            self.kbd_sug = sug
        self.disp.push(b"k", kb_state(kb, self.key_count))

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

    def queue_add(self, it):
        with self.lock:
            if any(x["id"] == it["id"] for x in self.queue):
                return "Bài này đã có trong hàng đợi"
            self.queue.append(slim(it))
            return "Đã thêm vào hàng đợi"

    def queue_clear(self):
        with self.lock:
            self.queue.clear()

    def _playlist_entries(self):
        items = list(self.ctx)
        cur = self.cur["id"] if self.cur else None
        out = []
        for i, it in enumerate(items):
            on = it["id"] == cur
            sub = it.get("channel", "")
            if on:
                sub = f"Đang phát · {sub}" if sub else "Đang phát"
            e = Entry(it["title"], sub, (lambda i=i: self._playlist_pick(items, i)),
                      it, self.store.is_fav(it["id"]))
            e.playing = on
            out.append(e)
        return out

    def _playlist_pick(self, items, i):
        with self.lock:
            if self.cur and items[i]["id"] == self.cur["id"]:
                if self.view == "pmenu":
                    self.close_pmenu()
                    return
                if self.bg:
                    self.resume_player()
                    return
            self.play(items[i], ctx=items, idx=i)

    def _has_playlist(self):
        return len(self.ctx) > 1 and not is_radio(self.ctx[0])

    def _new_playlist_menu(self):
        m = PlaylistMenu(self, clean(self.ctx_title, 40) or "Danh sách phát")
        m.empty = "Chưa có danh sách nào"
        return m

    def open_playlist(self):
        with self.lock:
            self.open(self._new_playlist_menu())

    def _pm_playlist(self):
        with self.lock:
            self.pm = self._new_playlist_menu()
            self._render_current()

    def _pm_back(self):
        with self.lock:
            if isinstance(self.pm, PlaylistMenu):
                self.pm = Menu("Đang phát", self._pm_entries, chev=False)
            else:
                self.close_pmenu()

    def _start_list(self, items, title, at=0):
        with self.lock:
            self.play(items[at], ctx=items, idx=at)
            self.ctx_title = title
            if self.music and len(items) > 1:
                self.browse()
                self.stack = self.stack[:1]
                self.open_playlist()

    def _saved_of(self, items):
        ids = [x["id"] for x in items]
        return next((p for p in self.store.d["playlists"] if [x["id"] for x in p["items"]] == ids), None)

    def _find_saved(self, pid):
        return next((p for p in self.store.d["playlists"] if p["id"] == pid), None)

    def save_playlist(self):
        with self.lock:
            if not self._has_playlist():
                return "Chưa có danh sách để lưu"
            if self._saved_of(self.ctx):
                return "Danh sách này đã lưu rồi"
            saved = self.store.d["playlists"]
            if len(saved) >= SAVED_MAX:
                return f"Đã đủ {SAVED_MAX} playlist, hãy xóa bớt"
            title = self.ctx_title or self.ctx[0].get("title", "Danh sách")
            self.store.d["playlists"] = [{"id": secrets.token_hex(4), "title": clean(title, 60),
                                          "items": [slim(x) for x in self.ctx[:PLAYLIST_MAX]]}] + saved
            self.store.save()
            return "Đã lưu playlist"

    def delete_playlist(self, pid):
        with self.lock:
            self.store.d["playlists"] = [p for p in self.store.d["playlists"] if p["id"] != pid]
            self.store.save()

    def _save_act(self):
        msg = self.save_playlist()
        self.toast(msg)

    def open_saved(self):
        def build():
            out = []
            if self._has_playlist() and not self._saved_of(self.ctx):
                out.append(Entry("Lưu danh sách đang phát", str(len(self.ctx)), self._save_act, icon="star"))
            out += [Entry(p["title"], str(len(p["items"])), (lambda pid=p["id"]: self._open_one_saved(pid)),
                          icon="list") for p in self.store.d["playlists"]]
            return out
        m = Menu("Playlist đã lưu", build)
        m.empty = "Chưa lưu playlist nào"
        self.open(m)

    def _open_one_saved(self, pid):
        p = self._find_saved(pid)
        if not p:
            return

        def play_all():
            self.back()
            self._start_list(list(p["items"]), p["title"])

        def view():
            def build():
                items = list(p["items"])
                return [Entry(it["title"], it.get("channel", ""),
                              (lambda i=i: self._start_list(items, p["title"], i)),
                              it, self.store.is_fav(it["id"])) for i, it in enumerate(items)]
            self.open(Menu(clean(p["title"], 40), build, "video"))

        def remove():
            self.delete_playlist(pid)
            self.back()
            self.toast("Đã xóa playlist")

        self.open(Menu(clean(p["title"], 40), lambda: [
            Entry("Phát từ đầu", "", play_all, icon="play"),
            Entry("Xem các bài", str(len(p["items"])), view, icon="list"),
            Entry("Xóa playlist này", "",
                  lambda: self.confirm("Xóa playlist?", clean(p["title"], 30), "Xóa", remove),
                  icon="power"),
        ]))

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
            self.toast(self.queue_add(it))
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
        playing = bool(self.bg and self.cur)
        has_list = self._has_playlist()
        return [
            Entry("Xem tiếp", "", self.resume_suspended, icon="play") if self.suspended and not self.cur else
            Entry("Đang phát", "", self.resume_player if playing else (lambda: self.toast("Chưa phát gì")),
                  icon="note"),
            Entry("Danh sách", str(len(self.ctx)) if has_list else "", self.open_playlist, icon="list"),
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
            Entry("Đã lưu", str(len(s["playlists"])), self.open_saved, icon="list"),
            Entry("Đã xem", str(len(s["history"])),
                  lambda: self.open(Menu("Đã xem gần đây", lambda: self.video_entries(s["history"]), "video")),
                  icon="clock"),
            Entry("Kết quả", str(len(self.results)), self.open_results, icon="play"),
            Entry("Tìm gần đây", str(len(s["searches"])), self.open_recent, icon="search"),
            Entry("Web", "", self.show_web, icon="web"),
            Entry("Đồng hồ", "", self.open_clock, icon="clock"),
            Entry("Tắt nguồn", "", self.confirm_power, icon="power"),
            Entry("Cài đặt", "", lambda: self.open(Menu("Cài đặt", self._settings_entries)), icon="gear"),
        ]

    def show_web(self):
        with self.lock:
            self.view = "msg"
            pin = self.store.d["pin"] if self.store.d.get("pin_on", True) else ""
            self.msg_fn = lambda: render_web(self.web_url, pin)
            self._publish(render_web(self.web_url, pin))

    def open_radio(self):
        def build():
            stations = radio_items()
            return [Entry(x["title"], "", (lambda i=i: self.play(stations[i], ctx=stations, idx=i)), icon="radio")
                    for i, x in enumerate(stations)]
        m = Menu("Radio", build)
        m.empty = "RADIO_data.json chưa có đài nào"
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

    def confirm(self, title, sub, yes_label, yes_act, icon="trash"):
        def yes():
            self.back()
            yes_act()
        m = Menu(title, lambda: [
            Entry("Không", "", self.back, icon="close"),
            Entry(yes_label, "", yes, icon=icon),
        ], "power")
        m.sub = sub
        self.open(m)

    def confirm_power(self):
        self.open(Menu("Tắt thiết bị?", lambda: [
            Entry("Hủy", "", self.back, icon="close"),
            Entry("Tắt màn hình", "", self.standby_on, icon="screen"),
            Entry("Tắt nguồn", "", self.power_off, icon="power"),
        ], "power"))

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
            self.powered_off = True
            self.view = "msg"
            self.msg_fn = None
            if self.disp.anim:
                self.disp.push(*pack_power_off())
            else:
                self._publish(render_power_off())
        threading.Thread(target=self._power_off_now, daemon=True).start()

    def _power_off_now(self):
        t0 = clock()
        while clock() - t0 < 1.0:
            time.sleep(0.1)
            with self.lock:
                if not (self.powered_off and self.view == "msg"):
                    self.powered_off = False
                    return
                if not self.disp.anim:
                    self._publish(render_power_off(((clock() - t0) / 1.0) % 1.0))
        with self.lock:
            if self.powered_off and self.view == "msg":
                self.disp.ctrl(b"Q", b"\x01")
            else:
                self.powered_off = False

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

        def turn(d):
            self.set_rotation(self.disp.rot + d)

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

        H = lambda t: Entry(t, head=True)
        me = self._mode_entries()
        return [
            H("Phát"),
            Entry("Chế độ phát", "< Nhạc >" if s.get("mode") == "music" else "< Video >",
                  adj=cycle("mode", ["video", "music"]), icon="play"),
            Entry("Chất lượng video", f"< {self.preset()[0]} >", adj=cycle("preset", [0, 1, 2]), icon="gear"),
            Entry("Bước tua", f"< {s.get('seek', 30)}s >", adj=cycle("seek", [10, 15, 30, 60]), icon="gear"),
            Entry("Tự phát video kế", "< Bật >" if s.get("autonext", True) else "< Tắt >",
                  adj=cycle("autonext", [True, False]), icon="gear"),
            Entry("Phát bài liên quan", "< Bật >" if s.get("related", True) else "< Tắt >",
                  adj=cycle("related", [True, False]), icon="gear"),
            me[0], me[1],
            Entry("Bỏ qua quảng cáo", "< Bật >" if s.get("sponsor", True) else "< Tắt >",
                  adj=cycle("sponsor", [True, False]), icon="gear"),
            H("Âm thanh"),
            Entry("Âm lượng", f"< {self.disp.volume}% >", adj=self._vol_adj, icon="gear"),
            Entry("Cân bằng âm lượng", "< Bật >" if s.get("norm", True) else "< Tắt >",
                  adj=self._norm_adj, icon="gear"),
            me[2],
            H("Màn hình"),
            Entry("Độ sáng", f"< {round(self.disp.bright * 100 / 255)}% >", adj=bright, icon="gear"),
            Entry("Xoay màn hình", f"< {self.disp.rot * 90}° >", adj=turn, icon="gear"),
            Entry("Tự giảm sáng", f"< {str(s.get('dim', 1)) + 'p' if s.get('dim', 1) else 'Tắt'} >",
                  adj=cycle("dim", DIM_CHOICES), icon="gear"),
            Entry("Hiệu ứng", "< Bật >" if s.get("anim", True) else "< Tắt >",
                  adj=cycle("anim", [True, False]), icon="gear"),
            Entry("Hiệu ứng nhạc", "< Bật >" if s.get("viz", True) else "< Tắt >",
                  adj=cycle("viz", [True, False]), icon="gear"),
            Entry("Đổi ảnh", f"< {photo_sec_label(s)} >",
                  adj=lambda d: photo_sec_adj(self, d), icon="gear"),
            H("Hệ thống"),
            Entry("Kết nối", "Internet" if self.disp.tcp_video else "LAN", icon="web"),
            Entry("Gõ tiếng Việt", "< Telex >" if s.get("telex", True) else "< Tắt >",
                  adj=cycle("telex", [True, False]), icon="gear"),
            Entry("Địa điểm thời tiết", f"< {CITIES[self.city()][0]} >", adj=city, icon="web"),
            Entry("Mã PIN web", f"< {s['pin']} >" if s.get("pin_on", True) else "< Tắt >",
                  adj=self._pin_adj, icon="web"),
            Entry("Tự tắt khi dùng pin", f"< {str(s.get('autooff', 30)) + 'p' if s.get('autooff', 30) else 'Tắt'} >",
                  adj=cycle("autooff", AUTO_OFF_CHOICES), icon="power"),
            Entry("Nhật ký", "< Bật >" if s.get("serial", False) else "< Tắt >",
                  adj=self._serial_adj, icon="gear"),
            Entry("Xóa lịch sử xem", "", self._confirm_clear, icon="clock"),
            Entry("Thông tin", "", self._about, icon="help"),
        ]

    def set_rotation(self, rot):
        with self.lock:
            rot %= 4
            self.store.d["rot"] = rot
            self.store.save()
            set_geometry(rot)
            self.disp.set_rot(rot)
            self.native_sig = self.native_rows = None
            self.kbd_sig = self.kbd_sug = None
            self.ov_cache = (None, None)
            self.hud_key = None
            self.rcache.clear()
            self.anim_gen += 1
            self.anim_at = None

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
        self.confirm("Xóa lịch sử xem?", "Không thể hoàn tác.", "Xóa", self._clear("history"))

    def _clear(self, key):
        def f():
            self.store.d[key] = []
            self.store.save()
            self.toast("Đã xóa")
        return f

    def _about(self):
        p = self.preset()
        mode = "Nhạc (44.1 kHz)" if self.store.d.get("mode") == "music" else "Video"
        net = "Internet" if self.disp.tcp_video else "LAN"
        self.show_message("Thông tin", f"Web: {self.web_url.replace('https://', '').replace('http://', '')}\n"
                                       f"Chế độ: {mode} · {net}\nChất lượng: {p[0]} · {p[1]}p")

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
        if self._has_playlist():
            E.insert(1, Entry("Danh sách phát", f"{self.ctx_i + 1}/{len(self.ctx)}",
                              self._pm_playlist, icon="list"))
            done = self._saved_of(self.ctx)
            E.insert(2, Entry("Đã lưu playlist" if done else "Lưu playlist", "", self._save_act, icon="star"))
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
            title = f"{head.rstrip('…')}: {text}…"
            self._publish_searching(title)
        threading.Thread(target=self._skeleton_loop, args=(tok, title), daemon=True).start()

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
                dbg("[foryou]", clean(e))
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
        names = [c[0] for c in CITIES]
        return names.index(name if name in names else CITY_DEFAULT)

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
        sig = (self.page, self.month_off, t.tm_min, t.tm_hour, t.tm_mday, id(w), BATT[0], NET[0],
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
            dbg("[weather]", clean(e))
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
            if res:
                self._prefetch(res[0]["id"])

    def _skeleton_loop(self, tok, title):
        if self.disp.anim:
            return
        t0 = clock()
        while True:
            time.sleep(0.15)
            with self.lock:
                if tok != self.token or self.view != "loading":
                    return
            img = render_searching(title, ((clock() - t0) / 1.2) % 1.0)
            with self.lock:
                if tok != self.token or self.view != "loading":
                    return
                self._publish(img)

    def search_async(self, q):
        with self.lock:
            self.token += 1
            tok = self.token
            self.view, self.loading_item = "loading", None
            title = f"Đang tìm: {q}…"
            self._publish_searching(title)
        threading.Thread(target=self._skeleton_loop, args=(tok, title), daemon=True).start()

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
            self.suspended = None
            tok = self.token
            gen = self._cancel()
            if quiet:
                self.token = tok
            if ctx is not None:
                if list(ctx) != self.ctx:
                    self.played, self.trail = set(), []
                    self.ctx_title = ""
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
            if self.cur:
                self.suspended = None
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
            if not auto and self.cur and not self.store.d.get("related", True):
                if self.view == "player" and not self.bg:
                    self._note("Đã là bài cuối", 1.5)
                else:
                    self.toast("Đã là bài cuối")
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
                dbg("[mix]", clean(e))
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
                dbg("[mix]", clean(e))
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
            if self.suspended and not self.cur:
                self.resume_suspended()
                return
            if self.view == "pmenu":
                self.close_pmenu()
                return
            if self.view != "player" and not self.bg:
                return
            self.paused = not self.paused
            self.disp.ctrl(b"Z", bytes([1 if self.paused else 0]))
            self.osd_until = clock() + OSD_SECONDS
        self._hud_update()

    def open_pmenu(self):
        with self.lock:
            self._seek_discard()
            self.view = "pmenu"
            self.paused = True
            self.disp.ctrl(b"Z", b"\x01")
            self.pm = Menu("Đang phát", self._pm_entries, chev=False)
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
                self._fail("Không nghe được đài này. Link có thể đã đổi, sửa trong RADIO_data.json.")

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
        tmax = MAX_TFRAME
        aurl = ahdr = None
        try:
            if direct:
                url, hdr, aurl, ahdr, sfps = resolve_stream(vid, src_h)
                fps = pick_fps(sfps, fps)
                if gen != self.gen:
                    return 0, ""
                dbg("[play]", vid, "direct", f"từ {start:.0f}s" if start else "",
                      f"({src_h}p, {fps}fps, q{q})")
                yt, ff = start_direct(url, hdr, start, fps, q)
            else:
                dbg("[play]", vid, "pipe", f"từ {start:.0f}s" if start else "",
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
                    dbg(f"[send] pc_qf={len(qf)} out_q={len(self.disp.q)} "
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
                if len(jpg) > tmax:
                    try:
                        im = Image.open(io.BytesIO(jpg))
                        im.load()
                        for qq in (60, 45, 30):
                            b = io.BytesIO()
                            im.save(b, "JPEG", quality=qq)
                            if b.tell() <= tmax:
                                jpg = b.getvalue()
                                break
                    except Exception:
                        pass
                if len(jpg) <= tmax:
                    if self.disp.tcp_video or not UDP.addr:
                        self.disp.video(ms, pts, jpg)
                    else:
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
                dbg("[music]", err0)
            sources = audio_sources(vid, start, MUSIC_RATE, (vid, "a"), lambda: resolve_audio(vid), first)
        dbg("[play]", vid, "nhạc", f"từ {start:.0f}s" if start else "", f"({MUSIC_RATE} Hz)")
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
            dbg("[meta]", clean(e))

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
        if name not in ("state", "list", "radio", "plists"):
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
                    msg = self.queue_add(it)
                    self._render_current()
                    return {"ok": True, "msg": msg}
                else:
                    self.store.toggle_fav(it)
                self._render_current()
            return {"ok": True}
        if name == "setpin":
            return self.set_pin(q.get("v", ""))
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
        if name == "plists":
            return {"items": [{"id": p["id"], "title": p["title"], "count": len(p["items"])}
                              for p in self.store.d["playlists"]]}
        if name == "plsave":
            msg = self.save_playlist()
            with self.lock:
                self._render_current()
            return {"msg": msg}
        if name == "plplay":
            p = self._find_saved(q.get("id", ""))
            if not p:
                return {"error": "Không tìm thấy playlist"}
            self._start_list(list(p["items"]), p["title"])
            return {"ok": True}
        if name == "pldel":
            self.delete_playlist(q.get("id", ""))
            with self.lock:
                self._render_current()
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
                dbg("[playlist]", clean(e))
                title, items = "", []
            if items:
                at = next((i for i, x in enumerate(items) if x["id"] == vid), 0)
                with self.lock:
                    self.results, self.results_q = items, title
                    self._start_list(items, title, at)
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
            if res and self.view in ("menu", "msg", "loading", "clock"):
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
            with self.lock:
                self.suspended = None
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
            playing = bool(c) and (self.bg or self.view in ("player", "pmenu", "loading"))
            pos, paused = self.pos, self.paused
            if not c and self.suspended:
                c, pos = self.suspended
                playing = paused = True
            return {"playing": playing, "device": device_online(),
                    "view": self.view, "id": c["id"] if c else "",
                    "title": c["title"] if c else "", "channel": c.get("channel", "") if c else "",
                    "pos": pos, "dur": (c.get("dur") or 0) if c else 0,
                    "paused": paused, "fav": bool(c) and self.store.is_fav(c["id"]),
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
body{margin:0;background:var(--bg);color:var(--txt);font:15px/1.4 system-ui,"Segoe UI",Roboto,sans-serif;padding-bottom:150px}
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
.ph img{width:100%;aspect-ratio:320/170;object-fit:contain;border-radius:8px;background:var(--panel);display:block}
.ph button{position:absolute;right:4px;top:4px;padding:2px 8px;font-size:12px}
@media (prefers-reduced-motion:no-preference){button{transition:border-color .15s}}
#lock{position:fixed;inset:0;z-index:20;background:var(--bg);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px}
#lock[hidden]{display:none}
#off{margin:8px 0;padding:8px 12px;border:1px solid var(--hi);border-radius:10px;color:var(--hi);font-size:13px}
#now.off .in>:not(.head),#now.off .head>div{opacity:.45;pointer-events:none}
#now{max-height:75vh;max-height:75dvh;overflow-y:auto}
.head{display:flex;align-items:center;gap:10px}
.head>div{flex:1;min-width:0}
#more{flex:none;padding:6px 10px;font-size:13px}
#nc{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#now.mini .ex{display:none}
#now.mini .bar{margin:4px 0}
#now.mini .ctl{flex-wrap:nowrap;gap:4px}
#now.mini .ctl button{flex:1;padding:7px 2px;font-size:13px;white-space:nowrap}
#now.mini #pp{flex:1.6}
#flash{position:fixed;left:50%;top:12px;transform:translateX(-50%);z-index:15;background:var(--hi);color:var(--hi-ink);padding:8px 14px;border-radius:10px;font-size:14px;white-space:nowrap}
#lock input{padding:12px;width:180px;text-align:center;font-size:24px;border-radius:10px;border:1px solid var(--line);background:var(--panel);color:var(--txt)}
</style></head><body>
<form id="lock" hidden><b>Nhập mã PIN trên màn hình thiết bị</b>
<input id="pin" type="password" inputmode="numeric" maxlength="4" autocomplete="off" aria-label="Mã PIN">
<button class="hi" type="submit">Mở</button><span class="dim" id="pm">Thiết bị: Điều khiển web</span></form>
<div id="flash" hidden></div>
<header>
 <div id="off" hidden></div>
 <div class="search"><input type="text" id="q" placeholder="Tìm video, dán link video hoặc playlist" enterkeyhint="search" autocomplete="off">
 <button class="hi" id="go">Tìm</button></div>
 <div class="tabs">
  <button class="tab on" data-t="results">Kết quả</button><button class="tab" data-t="queue">Hàng đợi</button>
  <button class="tab" data-t="plists">Playlist</button><button class="tab" data-t="radio">Radio</button><button class="tab" data-t="fav">Yêu thích</button><button class="tab" data-t="history">Đã xem</button><button class="tab" data-t="photos">Ảnh</button>
 </div>
</header>
<div id="warn" hidden></div>
<main id="list"><p class="dim">Gõ từ khóa để tìm video. Kết quả cũng hiện trên thiết bị khi nó không ở màn hình đang phát.</p></main>
<div id="now" class="mini"><div class="in">
 <div class="head"><div><div id="nt">Chưa phát gì</div><div class="dim ex" id="nc"></div></div>
  <button type="button" id="more" aria-expanded="false">Mở rộng</button></div>
 <div class="bar"><span class="dim" id="tp">0:00</span><input type="range" id="prog" min="0" max="1" value="0" step="1"><span class="dim" id="td">0:00</span></div>
 <div class="ctl">
  <button data-c="prev" title="Video trước">Trước</button>
  <button data-c="seek&d=-30">-30s</button>
  <button class="hi" id="pp" data-c="pause">Tạm dừng</button>
  <button data-c="seek&d=30">+30s</button>
  <button data-c="next">Kế tiếp</button>
  <button class="ex" data-c="stop">Dừng</button>
  <button class="ex" id="fv" data-c="fav">Lưu</button>
 </div>
 <div class="sl ex"><span class="lb">Âm lượng</span>
  <input type="range" id="vol" min="0" max="100" step="1" value="50" aria-label="Âm lượng">
  <span class="val" id="vl">50%</span></div>
 <div class="sl ex"><span class="lb">Độ sáng</span>
  <input type="range" id="br" min="0" max="255" step="1" value="205" aria-label="Độ sáng">
  <span class="val" id="bl">80%</span></div>
 <div class="opts ex">
  <label>Chế độ<select id="md"><option value="video">Video</option><option value="music">Nhạc</option></select></label>
  <label>Hẹn giờ tắt<select id="sp"><option value="0">Tắt</option><option value="15">15 phút</option><option value="30">30 phút</option><option value="60">60 phút</option><option value="90">90 phút</option><option value="120">120 phút</option></select></label>
  <button id="pinbtn" type="button">Đổi PIN</button>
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
 $('#list').innerHTML=(r.items||[]).map((n,i)=>`<div class="card" style="align-items:center;justify-content:space-between"><b>${esc(n)}</b><button class="hi" onclick="radio(${i})">Nghe</button></div>`).join('')||'<p class="dim">RADIO_data.json chưa có đài nào.</p>'}
async function radio(i){await api('radioplay?i='+i);poll()}
async function loadPlists(){const r=await api('plists');if(tab!=='plists')return;const a=r.items||[];
 $('#list').innerHTML='<button class="hi" onclick="plSave()">Lưu danh sách đang phát</button>'+(a.map(p=>`<div class="card" style="align-items:center;justify-content:space-between"><div class="meta"><b>${esc(p.title)}</b><span class="dim">${p.count} bài</span></div><div class="acts"><button class="hi" onclick="plPlay('${esc(p.id)}')">Phát</button><button onclick="plDel('${esc(p.id)}')">Xóa</button></div></div>`).join('')||'<p class="dim">Chưa lưu playlist nào.</p>')}
async function plSave(){const r=await api('plsave');if(r.msg)alert(r.msg);loadPlists()}
async function plPlay(id){await api('plplay?id='+id);poll()}
async function plDel(id){if(!confirm('Xóa playlist này?'))return;await api('pldel?id='+id);loadPlists()}
async function load(){if(tab==='plists')return loadPlists();if(tab==='radio')return loadRadio();if(tab==='photos')return loadPhotos();const r=await api('list?name='+tab);const a=r.items||[];
 const clr=!a.length?'':tab==='queue'?`<button onclick="qop('qclear')">Xóa cả hàng đợi</button>`
 :tab==='history'?`<button onclick="clearHist()">Xóa lịch sử xem</button>`:'';
 $('#list').innerHTML=a.length?clr+a.map(card).join(''):'<p class="dim">Chưa có video nào ở đây.</p>'}
async function qop(op,i,id,d){await api(op+'?i='+i+'&id='+id+'&d='+d);load();poll()}
let flashTimer;
function flash(t){const f=$('#flash');f.textContent=t;f.hidden=false;clearTimeout(flashTimer);flashTimer=setTimeout(()=>f.hidden=true,2000)}
async function act(a,id){const r=await api(a+'?id='+id+'&list='+tab);if(r.msg||r.error)flash(r.msg||r.error);if(a!=='play')load();poll()}
$('#pinbtn').onclick=async()=>{const v=prompt('Nhập PIN mới (4 chữ số). Mọi điện thoại đang đăng nhập sẽ phải nhập lại.');
 if(v===null)return;const r=await api('setpin?v='+encodeURIComponent(v.trim()));flash(r.error||'Đã đổi PIN');poll()};
async function clearHist(){if(!confirm('Xóa toàn bộ lịch sử xem?'))return;await api('clearhist');load()}
async function loadPhotos(){const r=await api('photos');if(tab!=='photos')return;const a=r.items||[];
 $('#list').innerHTML='<div class="card" style="flex-direction:column"><b>Thêm ảnh</b><span class="dim">Chọn ảnh, kéo để căn vị trí, kéo thanh để phóng to hoặc thu nhỏ. Khung xem trước đúng tỉ lệ màn hình thiết bị.</span><input type="file" id="pf" accept="image/*"></div><div class="card" style="flex-direction:column"><b>Thêm video</b><span class="dim">Chọn video, căn khung như ảnh. Tối đa 500MB.</span><input type="file" id="vf" accept="video/*"></div><div id="crop"></div><div id="vl2"></div>'
 +(a.length?'<div class="pg">'+a.map(n=>`<div class="ph"><img loading="lazy" alt="" src="/api/photo?n=${encodeURIComponent(n)}"><button onclick="photoDel('${esc(n)}')">Xóa</button></div>`).join('')+'</div>':'<p class="dim">Chưa có ảnh nào trong khung.</p>');
 $('#pf').onchange=e=>{const f=e.target.files[0];if(f)startCrop(f)};
 $('#vf').onchange=e=>{const f=e.target.files[0];if(f)startCrop(f,true)};loadVideos()}
async function loadVideos(){const r=await api('videos');if(tab!=='photos')return;
 $('#vl2').innerHTML=(r.items||[]).map(n=>`<div class="card"><span>Video ${esc(n)}</span><button onclick="videoDel('${esc(n)}')">Xóa</button></div>`).join('')}
async function videoDel(n){if(!confirm('Xóa video này?'))return;await api('videodel?n='+encodeURIComponent(n));loadPhotos()}
async function photoDel(n){if(!confirm('Xóa ảnh này?'))return;await api('photodel?n='+encodeURIComponent(n));loadPhotos()}
function startCrop(f,vid){const url=URL.createObjectURL(f),img=vid?document.createElement('video'):new Image();
 img.onerror=()=>{URL.revokeObjectURL(url);$('#crop').innerHTML='<p>Trình duyệt không đọc được file này.</p>'};
 const ready=()=>{
  const iw=vid?img.videoWidth:img.naturalWidth,ih=vid?img.videoHeight:img.naturalHeight,V=ih>iw,CW=V?340:640,CH=V?640:340;
  const lo=Math.min(CW/iw,CH/ih),cover=Math.max(CW/iw,CH/ih),hi=cover*4;
  let s=cover,x=CW/2,y=CH/2,d=null;
  $('#crop').innerHTML=`<div class="card" style="flex-direction:column;gap:8px"><b>Xem trước (đúng như trên thiết bị)</b>
  <canvas id="cc" width="${CW}" height="${CH}" style="width:min(100%,${V?255:480}px,${55*CW/CH}vh);aspect-ratio:${CW}/${CH};border:1px solid var(--line);border-radius:8px;touch-action:none;cursor:grab;background:#000"></canvas>
  <div class="sl" style="width:100%;max-width:480px"><span class="lb">Phóng</span><input type="range" id="cz" min="0" max="100" step="1" aria-label="Phóng to"><span class="val" id="czv"></span></div>
  <div class="acts"><button class="hi" id="cs">${vid?'Lưu video':'Lưu vào khung ảnh'}</button><button id="cfit">Vừa khung</button><button id="cfill">Lấp đầy</button><button id="cx">Hủy</button></div>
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
   const send=async b=>{try{const u=vid?'/api/videoup?'+new URLSearchParams({v:V?1:0,w:Math.round(iw*s/2),h:Math.round(ih*s/2),x:Math.round((x-iw*s/2)/2),y:Math.round((y-ih*s/2)/2)}):'/api/photoup';
    const r=await fetch(u,{method:'POST',body:b,headers:{'Content-Type':vid?'application/octet-stream':'image/jpeg'}});
    if(r.status===401){document.querySelector('#lock').hidden=false;$('#cs').disabled=false;return}
    const j=await r.json();if(j.error){$('#cm').textContent=j.error;$('#cs').disabled=false;return}
    URL.revokeObjectURL(url);loadPhotos()}catch(e){$('#cm').textContent='Lỗi: '+e;$('#cs').disabled=false}};
   if(vid){$('#cm').textContent='Đang tải lên và xử lý, đừng đóng trang…';send(f)}else cc.toBlob(send,'image/jpeg',0.92)};
  draw()};
 if(vid){img.muted=true;img.playsInline=true;img.preload='auto';img.onloadedmetadata=()=>{img.currentTime=Math.min(1,img.duration/2)};img.onseeked=ready}else img.onload=ready;
 img.src=url}
const md=$('#md'),sp=$('#sp');
md.onchange=async e=>{e.target.blur();await api('mode?v='+e.target.value);poll()};
sp.onchange=async e=>{e.target.blur();await api('sleep?v='+e.target.value);poll()};
async function go(){const q=$('#q').value.trim();if(!q)return;tab='results';mark();
 $('#list').innerHTML='<p class="dim">Đang xử lý…</p>';
 const r=await api('go?q='+encodeURIComponent(q));
 if(r.error){$('#list').innerHTML='<p>'+esc(r.error)+'</p>';return}load();poll()}
let wide=false;try{wide=localStorage.getItem('nowWide')==='1'}catch(e){}
function setNow(o){$('#now').classList.toggle('mini',!o);
 $('#more').textContent=o?'Thu gọn':'Mở rộng';$('#more').setAttribute('aria-expanded',o)}
$('#more').onclick=()=>{const o=$('#now').classList.contains('mini');setNow(o);
 if(tab!=='photos'){wide=o;try{localStorage.setItem('nowWide',o?'1':'0')}catch(e){}}};
new ResizeObserver(()=>{document.body.style.paddingBottom=$('#now').offsetHeight+12+'px'}).observe($('#now'));
setNow(wide);
function mark(){document.querySelectorAll('.tab').forEach(b=>b.classList.toggle('on',b.dataset.t===tab));
 setNow(tab!=='photos'&&wide)}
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
function link(msg){const o=$('#off');o.hidden=!msg;o.textContent=msg;$('#now').classList.toggle('off',!!msg)}
async function poll(){const s=await api('state');
 if(s.error){if(s.error!=='pin')link('Mất kết nối tới server trên máy tính');return}
 link(s.device?'':'Thiết bị đang tắt hoặc mất kết nối');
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
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def ws_frame(data, op=2):
    n = len(data)
    if n < 126:
        head = struct.pack(">BB", 0x80 | op, n)
    elif n < 65536:
        head = struct.pack(">BBH", 0x80 | op, 126, n)
    else:
        head = struct.pack(">BBQ", 0x80 | op, 127, n)
    return head + data


def ws_unmask(data, mask, pos=0):
    if not mask:
        return data
    return bytes(b ^ mask[(pos + i) & 3] for i, b in enumerate(data))


class WsReader:
    def __init__(self, sock, on_ping):
        self.s, self.on_ping = sock, on_ping
        self.remain, self.mask, self.mpos = 0, b"", 0

    def _exact(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.s.recv(n - len(buf))
            if not chunk:
                return None
            buf += chunk
        return buf

    def recv(self, n):
        while True:
            if self.remain == 0:
                h = self._exact(2)
                if h is None:
                    return b""
                op, ln, masked = h[0] & 0x0F, h[1] & 0x7F, bool(h[1] & 0x80)
                if ln in (126, 127):
                    e = self._exact(2 if ln == 126 else 8)
                    if e is None:
                        return b""
                    ln = struct.unpack(">H" if len(e) == 2 else ">Q", e)[0]
                mask = b""
                if masked:
                    mask = self._exact(4)
                    if mask is None:
                        return b""
                if op == 8 or ln > (1 << 20):
                    return b""
                if op in (9, 10):
                    payload = self._exact(ln) if ln else b""
                    if payload is None:
                        return b""
                    if op == 9:
                        self.on_ping(ws_unmask(payload, mask))
                    continue
                self.remain, self.mask, self.mpos = ln, mask, 0
                continue
            chunk = self.s.recv(min(n, self.remain))
            if not chunk:
                return b""
            chunk = ws_unmask(chunk, self.mask, self.mpos)
            self.mpos += len(chunk)
            self.remain -= len(chunk)
            return chunk


def stream_allowed(key):
    return secrets.compare_digest(key.encode("utf-8", "replace"), AUTH_KEY.encode())


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, fmt, *args):
        line = args[0] if args else ""
        if isinstance(line, str) and ("/stream" in line or "/api/" in line or "/login" in line or line.startswith("GET / ")):
            return
        dbg("[http]", fmt % args)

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
        elif u.path == "/ws":
            if (not stream_allowed(self.headers.get("X-Key", ""))
                    or "websocket" not in self.headers.get("Upgrade", "").lower()):
                self._send(403, "forbidden", "text/plain")
                return
            self.stream(ws=True)
        elif u.path == "/wsv":
            if (not stream_allowed(self.headers.get("X-Key", ""))
                    or "websocket" not in self.headers.get("Upgrade", "").lower()):
                self._send(403, "forbidden", "text/plain")
                return
            self.side_stream("v")
        elif u.path == "/wsa":
            if (not stream_allowed(self.headers.get("X-Key", ""))
                    or "websocket" not in self.headers.get("Upgrade", "").lower()):
                self._send(403, "forbidden", "text/plain")
                return
            self.side_stream("a")
        elif u.path == "/stream":
            if self.headers.get("Host") != "ESP32S3" or not stream_allowed(self.headers.get("X-Key", "")):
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
                dbg("[api]", u.path, clean(e))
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
        u = urlparse(self.path)
        if u.path == "/api/videoup":
            src = VIDEO_DIR / f"_up-{secrets.token_hex(4)}"
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if not 0 < n <= VIDEO_BODY_MAX:
                    raise ValueError("Video rỗng hoặc lớn hơn 500MB")
                VIDEO_DIR.mkdir(exist_ok=True)
                with open(src, "wb") as f:
                    while n:
                        b = self.rfile.read(min(n, 1 << 20))
                        if not b:
                            raise ValueError("Tải lên bị ngắt giữa chừng")
                        f.write(b)
                        n -= len(b)
                data = {"ok": True, "name": video_save(src, {k: v[0] for k, v in parse_qs(u.query).items()})}
                with app.lock:
                    app.clock_sig = None
            except Exception as e:
                dbg("[video]", clean(e))
                data = {"error": clean(e, 200)}
            finally:
                src.unlink(missing_ok=True)
            self._send(200, json.dumps(data, ensure_ascii=False), "application/json; charset=utf-8")
            return
        if u.path != "/api/photoup":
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
            dbg("[anh]", clean(e))
            data = {"error": clean(e, 200)}
        self._send(200, json.dumps(data, ensure_ascii=False), "application/json; charset=utf-8")

    def authorized(self):
        if not app.store.d.get("pin_on", True):
            return True
        want = f"tdt={app.store.d['token']}"
        return any(secrets.compare_digest(c.strip().encode(), want.encode())
                   for c in self.headers.get("Cookie", "").split(";"))

    def login(self, pin):
        ip = self.client_address[0]
        if ip in ("127.0.0.1", "::1") and self.headers.get("CF-Connecting-IP"):
            ip = self.headers.get("CF-Connecting-IP")
        result = app.check_pin(ip, pin)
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

    def side_stream(self, name):
        conn = self.connection
        wlock = threading.Lock()
        try:
            acc = base64.b64encode(hashlib.sha1(
                (self.headers.get("Sec-WebSocket-Key", "") + WS_GUID).encode()).digest()).decode()
            self.wfile.write((f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n"
                              f"Connection: Upgrade\r\nSec-WebSocket-Accept: {acc}\r\n\r\n").encode())
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            conn.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 64 * 1024)
        except OSError:
            return
        disp = app.disp
        cond, q = getattr(disp, name + "cond"), getattr(disp, name + "q")
        label = "video+tiếng" if name == "v" else "tiếng"
        closed = threading.Event()

        def pong(payload):
            with wlock:
                self.wfile.write(ws_frame(payload, 10))

        rx = WsReader(conn, pong)

        def reader():
            try:
                while rx.recv(256):
                    pass
            except OSError:
                pass
            finally:
                closed.set()
                with cond:
                    cond.notify_all()
        threading.Thread(target=reader, daemon=True).start()
        with cond:
            nid = getattr(disp, name + "link_id") + 1
            setattr(disp, name + "link_id", nid)
            setattr(disp, name + "link", nid)
            q.clear()
        dbg(f"[{label}] kênh riêng đã kết nối")
        try:
            while not closed.is_set():
                with cond:
                    if not q:
                        cond.wait(HEARTBEAT)
                    if getattr(disp, name + "link") != nid:
                        break
                    parts, size = [], 0
                    while q and size < 96 * 1024:
                        m = q.popleft()
                        parts.append(m)
                        size += len(m)
                if not parts:
                    parts.append(frame_msg(b"H"))
                with wlock:
                    self.wfile.write(ws_frame(b"".join(parts)))
        except OSError:
            pass
        closed.set()
        with cond:
            if getattr(disp, name + "link") == nid:
                setattr(disp, name + "link", 0)
                q.clear()
        dbg(f"[{label}] kênh riêng ngắt kết nối")

    def stream(self, ws=False):
        conn = self.connection
        wlock = threading.Lock()
        try:
            if ws:
                acc = base64.b64encode(hashlib.sha1(
                    (self.headers.get("Sec-WebSocket-Key", "") + WS_GUID).encode()).digest()).decode()
                self.wfile.write((f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n"
                                  f"Connection: Upgrade\r\nSec-WebSocket-Accept: {acc}\r\n\r\n").encode())
            else:
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            conn.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, (48 if ws else 32) * 1024)
            conn.settimeout(15)
        except OSError:
            return

        def send(data):
            with wlock:
                self.wfile.write(ws_frame(data) if ws else data)

        def pong(payload):
            with wlock:
                self.wfile.write(ws_frame(payload, 10))

        rx = WsReader(conn, pong) if ws else conn
        STREAM_KNOWN[0] = self.client_address[0]
        with app.lock:
            app.disp.tcp_video = ws
            host = (self.headers.get("Host") or "").strip().lower()
            is_name = bool(host) and not host.startswith(("localhost", "127.", "[")) \
                and not re.fullmatch(r"[\d.]+(:\d+)?", host)
            app.web_url = f"https://{host}" if ws and is_name else app.lan_url
            app.disp.native = self.headers.get("X-Native") == "1"
            app.disp.anim = app.disp.native and self.headers.get("X-Anim") == "1"
            app.ov_cache = (None, None)
            app.native_sig, app.native_rows, app.key_count, app.hud_key = None, None, 0, None
            app.kbd_sig = app.kbd_sug = None
        app.on_connect()
        print("[stream] ESP32-S3 kết nối:", self.client_address[0])
        closed = threading.Event()

        def reader():
            buf = b""
            bat_log = 0
            try:
                while True:
                    data = rx.recv(256)
                    if not data:
                        break
                    buf += data
                    while buf:
                        if buf[:1] in (b"#", b"~"):
                            nl = buf.find(b"\n")
                            if nl < 0:
                                if len(buf) > 64:
                                    buf = b""
                                break
                            tag, line, buf = buf[:1], buf[1:nl], buf[nl + 1:]
                            try:
                                if tag == b"~":
                                    rssi, pct, mv = line.split(b",")
                                    RSSI[:] = int(rssi), time.time()
                                    app.on_batt(int(pct))
                                    if time.time() - bat_log >= 10:
                                        bat_log = time.time()
                                        dbg(f"[bat] {int(mv)} mV {int(pct)}%")
                                else:
                                    sess, ms = line.split(b",")
                                    app.on_pos(int(sess), int(ms))
                            except Exception as e:
                                dbg("[pos]", clean(e))
                        else:
                            ch = KEYMAP.get(chr(buf[0]), chr(buf[0]))
                            buf = buf[1:]
                            if ch in "udlrkUDLRKBHG":
                                app.key_count = (app.key_count + 1) & 0xFFFF
                                try:
                                    app.key(ch)
                                except Exception as e:
                                    dbg("[key]", clean(e))
            except OSError:
                pass
            finally:
                closed.set()
        threading.Thread(target=reader, daemon=True).start()

        disp = app.disp
        last_bver, last_vver, last_fver = 0, 0, 0
        last_lv = {0: -1, 1: -1}
        with disp.cond:
            disp.client += 1
            me = disp.client
            disp.q = deque()
            disp.q.append(("C", frame_msg(b"D", bytes([1 if SERIAL[0] else 0]))))
            if disp.native:
                disp.q.append(("C", frame_msg(b"F", digit_atlas())))
            if disp.ui and disp.ui[0] not in (b"n", b"p", b"k"):
                disp.q.append(("U", frame_msg(*disp.ui)))
            disp.cond.notify_all()
        threading.Thread(target=app.resync, daemon=True).start()
        try:
            while not closed.is_set():
                with disp.cond:
                    if (not disp.q and disp.bver == last_bver and disp.vver == last_vver and disp.fver == last_fver and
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
                    fver, rot = disp.fver, disp.rot
                    lay = {i: (disp.layers[i][0], disp.layers[i][1]) for i in (0, 1)}
                    parts, size = [], 0
                    while disp.q and size < SEND_MAX:
                        m = disp.q.popleft()[1]
                        parts.append(m)
                        size += len(m)
                out = []
                if fver != last_fver:
                    last_fver = fver
                    out.append(frame_msg(b"o", bytes([rot])))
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
                send(b"".join(out))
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
import html as htmllib
from email.utils import parsedate_to_datetime

NEWS_URLS = [("Tuổi Trẻ", "https://tuoitre.vn/rss/tin-moi-nhat.rss"),
             ("Thanh Niên", "https://thanhnien.vn/rss/home.rss"),
             ("Dân trí", "https://dantri.com.vn/rss/home.rss")]
NEWS_VIS = 7
GOLD_LAST, GOLD_PREV = {}, {}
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


def x_pub(s):
    try:
        return parsedate_to_datetime(s).astimezone().strftime("%H:%M %d/%m")
    except Exception:
        return ""


def x_news():
    last = None
    for name, url in NEWS_URLS:
        try:
            root = ET.fromstring(x_get(url))
            items = []
            for x in root.iter("item"):
                title = " ".join((x.findtext("title") or "").split())
                if not title:
                    continue
                desc = htmllib.unescape(re.sub(r"<[^>]+>", " ", x.findtext("description") or ""))
                items.append({"title": title, "desc": " ".join(desc.split()), "src": name,
                              "time": x_pub(x.findtext("pubDate"))})
            if items:
                return items[:30]
        except Exception as e:
            dbg(f"[tin] {name}: {clean(e)}")
            last = e
    raise last or ValueError("không có tin")


def x_gold():
    d = json.loads(x_get(GOLD_URL))
    table = d["prices"] if "prices" in d else {x["type_code"]: x for x in d["data"]}
    rows = [(name, float(table[code]["buy"]), float(table[code]["sell"]))
            for code, name in (("SJL1L10", "SJC miếng"), ("SJ9999", "Nhẫn SJC")) if code in table]
    for name, _, sell in rows:
        old = GOLD_LAST.get(name)
        if old is not None and old != sell:
            GOLD_PREV[name] = old
        GOLD_LAST[name] = sell
    return rows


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
                dbg(f"[{key}]", clean(e))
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
        size = (170, 320) if im.height > im.width else (320, 170)
        im = ImageOps.pad(im, size, Image.LANCZOS, color=(0, 0, 0))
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


@lru_cache(maxsize=64)
def news_lines(title, desc, src, when):
    out = [(l, "t") for l in wrap(title, font(13, True), W - 24, 4)]
    meta = " · ".join(x for x in (src, when) if x)
    if meta:
        out.append((meta, "m"))
    out += [(l, "d") for l in wrap(desc or "Bài này không có phần tóm tắt.", font(12), W - 24, 40)]
    return tuple(out)


def news_of(it):
    return news_lines(it["title"], it["desc"], it["src"], it["time"])


def x_draw_news(items, start, sel=None):
    cv = Canvas()
    n = len(items or [])
    header(cv, "Tin mới", f"{sel + 1}/{n}" if sel is not None else (items[0]["src"] if n else ""))
    if not n:
        centered(cv, 80, "Đang lấy tin…", font(14), DIM)
        return x_finish(cv, PG_NEWS)
    f, fn = font(13), font(11, True)
    for i, it in enumerate(items[start:start + 3]):
        idx = start + i
        y = 31 + i * 42
        on = idx == sel or (sel is None and i == 0)
        cv.rr((6, y, W - 9, y + 38), 9, fill=SEL if idx == sel else PANEL,
              outline=ACC if idx == sel else None, width=1.5)
        cv.ell((14, y + 10, 32, y + 28), fill=ACC if on else LINE)
        num = str(idx + 1)
        cv.text((23 - tw(num, fn) / 2, y + 11), num, fn, WHITE)
        lines = wrap(it["title"], f, W - 62, 2)
        ty = y + (1 if len(lines) > 1 else 9)
        for k, line in enumerate(lines):
            cv.text((40, ty + k * 17), line, f, WHITE)
    if sel is None:
        page_dots(cv, PG_NEWS)
    else:
        fh = font(10)
        hint = "Xoay: chọn  ·  Bấm: đọc  ·  Trái: thoát"
        cv.text(((W - tw(hint, fh)) / 2, 156), hint, fh, DIM)
    return cv.done()


def x_draw_news_read(items, sel, scroll):
    n = len(items)
    it = items[sel % n]
    cv = Canvas()
    header(cv, it["src"] or "Tin mới", f"{sel % n + 1}/{n}", chev=True)
    lines = news_of(it)
    scroll = min(scroll, max(0, len(lines) - NEWS_VIS))
    ft, fm, fd = font(13, True), font(11), font(12)
    for i, (text, kind) in enumerate(lines[scroll:scroll + NEWS_VIS]):
        y = 32 + i * 17
        if kind == "t":
            cv.text((12, y), text, ft, WHITE)
        elif kind == "m":
            cv.text((12, y + 1), text, fm, GOLD)
        else:
            cv.text((12, y), text, fd, (205, 211, 226))
    scrollbar(cv, 32, NEWS_VIS * 17, scroll, NEWS_VIS, len(lines))
    fh = font(10)
    hint = "Xoay: cuộn  ·  Bấm: quay lại"
    cv.text(((W - tw(hint, fh)) / 2, 154), hint, fh, DIM)
    return cv.done()


def x_draw_money():
    cv = Canvas()
    header(cv, "Vàng và tỷ giá", "Giá bán ra")
    g, x = x_cached("vang", x_gold, 600), x_cached("tygia", x_fx, 900)
    fl, fb, fc = font(11), font(24, True), font(12, True)
    green = (52, 199, 89)
    for i in range(2):
        bx = 8 + i * 156
        cv.rr((bx, 32, bx + 147, 88), 10, fill=PANEL)
        cv.rr((bx, 38, bx + 2, 82), 1, fill=GOLD)
        if g and i < len(g):
            name, buy, sell = g[i]
            cv.text((bx + 12, 35), fit(f"{name} · triệu/lượng", fl, 126), fl, DIM)
            cv.text((bx + 12, 44), f"{sell / 1e6:.1f}", fb, GOLD)
            cv.text((bx + 12, 71), f"Mua {buy / 1e6:.1f}", fl, DIM)
            d = sell - GOLD_PREV.get(name, sell)
            if d:
                s = f"{abs(d) / 1e6:.2f}"
                col = green if d > 0 else ACC
                rx = bx + 139 - tw(s, fl)
                cv.text((rx, 54), s, fl, col)
                if d > 0:
                    cv.poly([(rx - 12, 65), (rx - 4, 65), (rx - 8, 58)], col)
                else:
                    cv.poly([(rx - 12, 58), (rx - 4, 58), (rx - 8, 65)], col)
        elif not g:
            cv.text((bx + 12, 54), "Đang lấy…", fl, DIM)
    rows = x or []
    for i in range(4):
        bx, by = 8 + (i % 2) * 156, 95 + (i // 2) * 34
        cv.rr((bx, by, bx + 147, by + 30), 8, fill=PANEL)
        if i < len(rows):
            code, _, sell = rows[i]
            s = str(sell).replace(".00", "")
            cv.text((bx + 10, by + 6), code, fc, WHITE)
            cv.text((bx + 137 - tw(s, font(12)), by + 6), s, font(12), (205, 211, 226))
    if not rows:
        centered(cv, 118, "Đang lấy tỷ giá…", font(12), DIM)
    return x_finish(cv, PG_MONEY)


def photo_chip(im, x, y, text, f):
    w = int(tw(text, f)) + 18
    mask = _round_mask(w, 22, 11)
    im.paste(Image.new("RGB", (w, 22), (0, 0, 0)), (x, y), mask)
    draw_text(ImageDraw.Draw(im), (x + 9, y + 3), text, f, WHITE)


def draw_no_media(title, hint, page):
    cv = Canvas()
    y = 130 if W < H else 62
    center(cv, y, title, font(15, True), WHITE)
    for k, line in enumerate(wrap(hint, font(11), W - 16, 3)):
        center(cv, y + 27 + k * 15, line, font(11), DIM)
    (p_page_dots if W < H else page_dots)(cv, page)
    return cv.done()


def x_draw_photo(path, i=0, n=0):
    if path:
        try:
            with Image.open(path) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                im = ImageOps.pad(im, (W, H), color=(0, 0, 0))
            photo_chip(im, 8, H - 30, time.strftime("%H:%M"), font(12, True))
            if n > 1:
                f2 = font(11, True)
                label = f"{i + 1}/{n}"
                photo_chip(im, W - 8 - int(tw(label, f2)) - 18, 8, label, f2)
            return im
        except Exception as e:
            dbg("[anh]", path.name, e)
    return draw_no_media("Chưa có ảnh", "Thêm ở tab Ảnh trên web", PG_PHOTO)


_old_refresh, _old_key, _old_tick, _old_api = App._clock_refresh, App._clock_key, App._tick, App.api
_old_open_clock = App.open_clock
App.news_mode, App.news_sel, App.news_scroll = 0, 0, 0


def _x_clock_wants(self, k):
    return self.page == PG_NEWS and (k == "k" or (self.news_mode and k in ("K", "B")))


def _x_open_clock(self):
    self.news_mode = 0
    _old_open_clock(self)


def _x_refresh(self):
    if self.page < PG_NEWS:
        return _old_refresh(self)
    off = getattr(self, "x_off", 0)
    if self.page == PG_NEWS:
        items = x_cached("tin", x_news, 600)
        n = len(items or [])
        if not n:
            self.news_mode = 0
        sel = self.news_sel % n if n else 0
        if self.news_mode == 2:
            sig = (self.page, 2, sel, self.news_scroll, id(items))
            make = lambda: x_draw_news_read(items, sel, self.news_scroll)
        elif self.news_mode == 1:
            sig = (self.page, 1, sel, id(items))
            make = lambda: x_draw_news(items, sel // 3 * 3, sel)
        else:
            pages = max(1, (n + 2) // 3)
            start = ((off + int(time.time() // 10)) % pages) * 3
            sig = (self.page, 0, start, id(items))
            make = lambda: x_draw_news(items, start)
    elif self.page == PG_MONEY:
        sig = (self.page, id(x_cached("vang", x_gold, 600)), id(x_cached("tygia", x_fx, 900)))
        make = x_draw_money
    else:
        files = photo_files()
        sec = self.store.d.get("photo_sec", 10)
        slot = int(time.time() // sec) if sec else 0
        i = (off + slot) % len(files) if files else 0
        path = files[i] if files else None
        sig = (self.page, path, time.strftime("%H:%M"))
        make = lambda: x_draw_photo(path, i, len(files))
    if sig != self.clock_sig:
        self.clock_sig = sig
        self._publish(make(), self.page == PG_PHOTO)


def _x_key(self, k):
    if self.page == PG_NEWS and (k == "k" or self.news_mode):
        items = x_cached("tin", x_news, 600) or []
        n = len(items)
        if self.news_mode == 0:
            if n:
                pages = (n + 2) // 3
                self.news_sel = ((getattr(self, "x_off", 0) + int(time.time() // 10)) % pages) * 3
                self.news_mode = 1
        elif n:
            if self.news_mode == 1:
                if k == "u":
                    self.news_sel = (self.news_sel - 1) % n
                elif k == "d":
                    self.news_sel = (self.news_sel + 1) % n
                elif k in ("k", "r"):
                    self.news_mode, self.news_scroll = 2, 0
                elif k in ("l", "B", "K"):
                    self.news_mode = 0
            else:
                top = max(0, len(news_of(items[self.news_sel % n])) - NEWS_VIS)
                if k == "u":
                    self.news_scroll = max(0, self.news_scroll - 1)
                elif k == "d":
                    self.news_scroll = min(top, self.news_scroll + 1)
                elif k in ("k", "l", "B", "K"):
                    self.news_mode = 1
        self.idle_at = clock()
        self.clock_sig = None
        self._clock_refresh()
        return
    if k in ("u", "d"):
        self.x_off = 0
    elif self.page in (PG_NEWS, PG_PHOTO):
        self.x_off = getattr(self, "x_off", 0) + (1 if k == "r" else -1)
    _old_key(self, k)


def _x_tick(self):
    with self.lock:
        if self.view == "clock" and (self.page == PG_PHOTO or self.news_mode):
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
App._clock_wants, App.open_clock = _x_clock_wants, _x_open_clock


VIDEO_DIR = Path(__file__).with_name("Videos_data")
VIDEO_MAX, VIDEO_BODY_MAX, VFPS = 20, 500 * 1024 * 1024, 15


def video_files():
    VIDEO_DIR.mkdir(exist_ok=True)
    return sorted(p for p in VIDEO_DIR.glob("*.mp4") if not p.name.startswith("_"))


def video_save(src, q):
    if len(video_files()) >= VIDEO_MAX:
        raise ValueError(f"Đã đủ {VIDEO_MAX} video, hãy xóa bớt")
    ow, oh = (170, 320) if q.get("v") == "1" else (320, 170)
    w, h = (max(2, min(4000, int(float(q[n])))) for n in ("w", "h"))
    x, y = (int(float(q[n])) for n in ("x", "y"))
    name = time.strftime("%Y%m%d-%H%M%S") + f"-{secrets.token_hex(2)}.mp4"
    tmp = VIDEO_DIR / ("_" + name)
    fc = (f"color=black:s={ow}x{oh}:r={VFPS}[bg];[0:v]scale={w}:{h},setsar=1[v];"
          f"[bg][v]overlay={x}:{y}:shortest=1,format=yuv420p[o]")
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-nostdin", "-y", "-i", str(src), "-filter_complex", fc,
                        "-map", "[o]", "-map", "0:a:0?", "-c:v", "libx264", "-crf", "20", "-c:a", "aac", str(tmp)],
                       capture_output=True, **POPEN_KW)
    if r.returncode or not tmp.exists():
        tmp.unlink(missing_ok=True)
        dbg("[video]", r.stderr.decode(errors="replace")[-400:])
        raise ValueError("Không xử lý được video này")
    tmp.rename(VIDEO_DIR / name)
    return name


def _v_wanted(self):
    return self.view == "clock" and self.page == PG_VIDEO and not self.powered_off and not self.standby


def _v_play(self, gen, path, size):
    w, h = size
    off = self.v_off
    alive = lambda: gen == self.gen and _v_wanted(self) and self.v_off == off and (W, H) == size

    def audio_open(at):
        cmd = ["ffmpeg", "-loglevel", "error", "-nostdin", "-i", str(path)] + audio_out_args(AUDIO_RATE, True)
        return None, subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0, **POPEN_KW)

    vf = (f"fps={VFPS},scale={w}:{h}:force_original_aspect_ratio=decrease,"
          f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black")
    ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-nostdin", "-i", str(path), "-an", "-vf", vf,
                           "-c:v", "mjpeg", "-q:v", "6", "-pix_fmt", "yuvj420p", "-f", "image2pipe", "-"],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0, **POPEN_KW)
    gate = threading.Event()
    pump = AudioPump(self, gen, None, [("file", audio_open, 10.0)], gate=gate)
    pump.launch()
    n, ms, t0 = 0, None, 0.0
    try:
        for jpg in jpeg_frames(ff.stdout):
            if not alive():
                return
            if n == 0:
                while alive() and not pump.ready.wait(0.1):
                    pass
                with self.lock:
                    if not alive():
                        return
                    ms = pump.sess = self._new_msess()
                    self.ms_start = 0
                    self.disp.reset(ms, active=True, audio=True, rate=AUDIO_RATE, video=True)
                    self.disp.ctrl(b"W")
                gate.set()
                t = clock()
                while alive() and self.acked != ms and clock() - t < 3.0:
                    time.sleep(0.01)
                t0 = clock()
            pts = int(n * 1000 / VFPS)
            while alive() and (pts > self.dev_ms_for(ms) + VIDEO_LEAD_MS or pts > (clock() - t0) * 1000 + VIDEO_LEAD_MS):
                time.sleep(0.01)
            if len(jpg) <= MAX_TFRAME:
                if self.disp.tcp_video or not UDP.addr:
                    self.disp.video(ms, pts, jpg)
                else:
                    UDP.video(ms, pts, jpg)
            n += 1
        if n and alive():
            self.disp.ctrl(b"E", struct.pack(">H", ms))
            t = clock()
            while alive() and self.dev_ms_for(ms) < (n - 1) * 1000 / VFPS and clock() - t < 3.0:
                time.sleep(0.05)
    finally:
        kill_all([ff])
        pump.stop()


def _v_run(self, gen):
    i = 0
    try:
        while gen == self.gen and _v_wanted(self):
            files = video_files()
            if not files:
                break
            off = self.v_off
            _v_play(self, gen, files[(i + off) % len(files)], (W, H))
            if self.v_off == off:
                i += 1
            time.sleep(0.2)
    except Exception as e:
        dbg("[video]", clean(e))
    finally:
        with self.lock:
            self.v_busy = False
            if gen == self.gen:
                self._cancel()
                self.clock_sig = None
                if self.view == "clock":
                    self._clock_refresh()
                elif self.view == "menu":
                    self._show_menu()


App.v_off, App.v_busy = 0, False
_v_old_refresh, _v_old_key, _v_old_api, _v_old_tick = App._clock_refresh, App._clock_key, App.api, App._tick


def _v_refresh(self):
    if self.page != PG_VIDEO:
        return _v_old_refresh(self)
    if video_files():
        if not self.v_busy and _v_wanted(self):
            if self.cur:
                self._remember(force=True)
                self.cur, self.bg = None, False
            self.v_busy = True
            threading.Thread(target=_v_run, args=(self, self._cancel()), daemon=True).start()
        return
    sig = (PG_VIDEO, W, H)
    if sig != self.clock_sig:
        self.clock_sig = sig
        self._publish(draw_no_media("Chưa có video", "Thêm ở tab Ảnh trên web", PG_VIDEO))


def _v_key(self, k):
    if self.page == PG_VIDEO and k in ("l", "r"):
        self.v_off += 1 if k == "r" else -1
        self.idle_at = clock()
        return
    _v_old_key(self, k)


def _v_tick(self):
    with self.lock:
        if _v_wanted(self) and self.v_busy:
            self.active_at = clock()
    _v_old_tick(self)


def _v_api(self, name, q):
    if name == "videos":
        return {"items": [p.name for p in video_files()]}
    if name == "videodel":
        p = next((x for x in video_files() if x.name == q.get("n", "")), None)
        if not p:
            return {"error": "Không tìm thấy video"}
        with self.lock:
            self.v_off += 1
            self.clock_sig = None
        for _ in range(20):
            try:
                p.unlink()
                return {"ok": True}
            except PermissionError:
                time.sleep(0.1)
        return {"error": "Video đang được dùng, thử lại sau"}
    return _v_old_api(self, name, q)


App._clock_refresh, App._clock_key, App.api, App._tick = _v_refresh, _v_key, _v_api, _v_tick


SOFT = (205, 211, 226)
P_HEAD = 49
P_ROW, P_GROUP = 38, 18
P_VROW = 45
P_GW, P_GH, P_GPITCH = 74, 63, 67
P_LAND_NEWS_VIS, P_NEWS_VIS = NEWS_VIS, 14


def portrait():
    return W < H


def grid_cols():
    return 2 if portrait() else 4


def set_geometry(rot):
    global W, H, NAT_MAX_H, KB_TOP_H, KB_SUG_Y, KB_SUG_H, KB_KEYS_Y, KB_KEYS_H, HUD_Y, HUD_H, NEWS_VIS
    p = bool(rot & 1)
    W, H = (170, 320) if p else (320, 170)
    NAT_MAX_H = 1280 if p else 800
    KB_TOP_H, KB_SUG_Y, KB_SUG_H, KB_KEYS_Y = (78, 78, 72, 150) if p else (48, 48, 21, 69)
    KB_KEYS_H = H - KB_KEYS_Y
    HUD_Y, HUD_H = (124, 196) if p else (128, 42)
    NEWS_VIS = P_NEWS_VIS if p else P_LAND_NEWS_VIS
    _land_header_strip.cache_clear()
    news_lines.cache_clear()
    MUSIC_TOP.clear()


def center(cv, y, text, f, fill, maxw=None):
    text = fit(text, f, maxw or W - 8)
    cv.text(((W - tw(text, f)) / 2, y), text, f, fill)


def p_status(cv, y=5, at_clock=True):
    bw = draw_battery(cv, W - 8, y)
    cx, cy = W - 8 - (bw + 6 if bw else 0) - 8, y + 11
    off = (105, 113, 134)

    def box(r):
        return ((cx - r) * 2, (cy - r) * 2, (cx + r) * 2, (cy + r) * 2)

    cv.bd.pieslice(box(4), 225, 315, fill=WHITE if NET[0] >= 1 else off)
    for level, r in ((2, 7.5), (3, 11)):
        cv.bd.arc(box(r), 225, 315, fill=WHITE if NET[0] >= level else off, width=5)
    if at_clock:
        cv.text((8, y - 2), time.strftime("%H:%M"), font(11, True), WHITE)
    return cx - 11


def p_draw_status(cv, at_clock=True):
    return p_status(cv, 5, at_clock)


def p_header(cv, title, right="", logo=False, chev=False, status=True):
    cv.rr((0, 0, W, 45), 0, fill=PANEL)
    cv.rr((0, 45, W, 45), 0, fill=LINE)
    if status:
        p_status(cv)
    x = 8
    if logo:
        cv.rr((8, 23, 30, 38), 5, fill=ACC)
        cv.poly([(16, 26.5), (16, 34.5), (23, 30.5)], WHITE)
        x = 36
    elif chev:
        cv.line([(13, 26), (8, 31), (13, 36)], DIM, 2)
        x = 20
    fh, fr = font(14, True), font(11)
    if right and tw(right, fr) > W - x - 60:
        right = ""
    rw = tw(right, fr) if right else 0
    cv.text((x, 22), fit(title, fh, W - x - rw - 14), fh, WHITE)
    if right:
        cv.text((W - 8 - rw, 24), right, fr, DIM)


@lru_cache(maxsize=64)
def p_header_cached(title, right, chev, stamp):
    top = Canvas()
    p_header(top, title, right, chev=chev)
    return top.done().crop((0, 0, W, P_HEAD))


def p_header_strip(title, right, chev, stamp):
    return p_header_cached(title, right, chev, stamp)


def p_draw_empty(cv, m):
    glyph, head, sub = EMPTY_INFO.get(m.title) or (
        ("search", "Chưa có kết quả", "Hãy thử tìm kiếm gì đó.")
        if m.title.startswith(("Tìm:", "Kết quả")) else ("list", getattr(m, "empty", "Trống"), ""))
    cx, cy = W / 2, 112
    cv.ell((cx - 30, cy - 30, cx + 30, cy + 30), fill=PANEL, outline=LINE, width=2)
    if glyph == "star":
        star(cv, cx, cy, 18, GOLD)
    else:
        icon(cv, glyph, cx, cy, DIM)
    y = 156
    for line in wrap(head, font(14, True), W - 14, 3):
        center(cv, y, line, font(14, True), WHITE)
        y += 19
    y += 6
    for line in wrap(sub, font(11), W - 18, 5) if sub else []:
        center(cv, y, line, font(11), DIM)
        y += 15


def p_draw_row(cv, e, y, sel, editing=False):
    fl, fv = font(13), font(11, True)
    if e.head:
        fh = font(10, True)
        cv.text((12, y + 3), fit(e.label, fh, W - 40), fh, DIM)
        cv.rr((12 + tw(e.label, fh) + 8, y + 10, W - 12, y + 10), 0, fill=LINE)
        return
    x = 14
    if e.fav:
        star(cv, 17, y + 11, 5.5, GOLD)
        x = 27
    sub = e.sub.strip("<> ") if e.adj else e.sub
    if not sub:
        cv.text((x, y + 10), fit(e.label, fl, W - 14 - x), fl, WHITE)
        return
    cv.text((x, y - 1), fit(e.label, fl, W - 14 - x), fl, WHITE)
    sub = fit(sub, fv, W - 60)
    if e.adj and sel:
        w = tw(sub, fv) + 28
        cv.rr((x - 3, y + 19, x - 3 + w, y + 34), 7, fill=ACC if editing else (255, 69, 58, 110),
              outline=GOLD if editing else None)
        cv.line([(x + 4, y + 23), (x + 1, y + 27), (x + 4, y + 31)], WHITE, 1.5)
        cv.line([(x - 8 + w, y + 23), (x - 5 + w, y + 27), (x - 8 + w, y + 31)], WHITE, 1.5)
        cv.text((x + 11, y + 19), sub, fv, WHITE)
    else:
        cv.text((x, y + 19), sub, fv, ACC if sel else DIM)


def p_draw_vrow(cv, e, y):
    f1, f2, fb = font(11, True), font(10), font(8, True)
    th = get_thumb(e.vid)
    if th:
        cv.paste(th[1], (9, y + 5), TMASK)
    else:
        cv.rr((9, y + 5, 64, y + 36), 5, fill=PANEL)
    dur = (e.item or {}).get("dur") or 0
    if dur:
        t = fmt_time(dur)
        w = tw(t, fb)
        cv.rect((62 - w - 2, y + 26, 63, y + 35), (0, 0, 0))
        cv.text((62 - w, y + 25), t, fb, WHITE)
    if e.playing:
        cv.rect((11, y + 7, 23, y + 19), ACC)
        cv.q.append(lambda d, i, py=y: d.polygon([(15, py + 9), (15, py + 17), (21, py + 13)], fill=WHITE))
    right = W - 10 - (10 if e.fav else 0)
    for k, line in enumerate(wrap(e.label, f1, right - 70, 2)):
        cv.text((70, y + 2 + k * 13), line, f1, WHITE)
    cv.text((70, y + 29), fit(e.sub, f2, W - 10 - 70), f2, ACC if e.playing else DIM)
    if e.fav:
        star(cv, W - 12, y + 9, 4.5, GOLD)


def p_offsets(entries):
    offs = [0]
    for e in entries:
        offs.append(offs[-1] + (P_GROUP if e.head else P_ROW))
    return offs


def p_render_list(m, toast="", pos=None):
    cv = Canvas()
    n = len(m.entries)
    right = "OK: xong" if m.editing else f"{m.idx + 1}/{n}" if n else ""
    p_header(cv, m.title, right, chev=m.chev)
    y0, view = P_HEAD, 7 * P_ROW
    offs = p_offsets(m.entries)
    total = offs[-1]
    at = m.idx if pos is None else pos
    scroll = 0.0
    if n:
        i = max(0, min(n - 1, int(at)))
        top = offs[i] + (at - i) * (offs[i + 1] - offs[i])
        scroll = max(0.0, min(top - 2 * P_ROW, total - view))
        hy = round(y0 + top - scroll)
        cv.rr((4, hy, W - 7, hy + P_ROW - 2), 8, fill=SEL)
        cv.rr((4, hy + 7, 6, hy + P_ROW - 9), 1, fill=ACC)
    for i, e in enumerate(m.entries):
        y = round(y0 + offs[i] - scroll)
        if y > y0 + view or offs[i + 1] - scroll < 0 or y < y0 - P_ROW:
            continue
        p_draw_row(cv, e, y, i == m.idx, m.editing)
    if not n:
        draw_empty(cv, m)
    if total > view:
        th = max(10, int(view * view / total))
        ty = y0 + int((view - th) * scroll / max(1, total - view))
        cv.rr((W - 4, y0, W - 2, y0 + view), 1, fill=(255, 255, 255, 25))
        cv.rr((W - 4, ty, W - 2, ty + th), 1, fill=(255, 255, 255, 140))
    if toast:
        toast_pill(cv, toast)
    img = cv.done()
    img.paste(p_header_strip(m.title, right, m.chev, (time.strftime("%H:%M"), NET[0], BATT[0])), (0, 0))
    return img


def p_render_videos(m, toast="", pos=None):
    cv = Canvas()
    n = len(m.entries)
    right = f"{m.idx + 1}/{n}" if n else ""
    p_header(cv, m.title, right, chev=m.chev)
    vis, y0 = 6, P_HEAD
    at = m.idx if pos is None else pos
    first = max(0, min(at - 2, n - vis))
    if n:
        hy = round(y0 + (at - first) * P_VROW)
        cv.rr((3, hy, W - 7, hy + P_VROW - 1), 8, fill=SEL)
        cv.rr((3, hy + 8, 5, hy + P_VROW - 10), 1, fill=ACC)
    for i in range(int(first), min(n, int(first) + vis + 1)):
        p_draw_vrow(cv, m.entries[i], round(y0 + (i - first) * P_VROW))
    if not n:
        draw_empty(cv, m)
    scrollbar(cv, y0, vis * P_VROW, round(first), vis, n)
    if toast:
        toast_pill(cv, toast)
    img = cv.done()
    img.paste(p_header_strip(m.title, right, m.chev, (time.strftime("%H:%M"), NET[0], BATT[0])), (0, 0))
    return img


def p_render_grid(m, toast="", pos=None):
    cv = Canvas()
    n = len(m.entries)
    rows = (n + 1) // 2
    sel_row = m.idx // 2
    top = max(0, min(sel_row - 1, rows - 4)) if rows > 4 else 0
    vis = range(top * 2, min(n, (top + 4) * 2))

    def box(col, row):
        return 8 + col * 79, P_HEAD + (row - top) * P_GPITCH

    for i in vis:
        x, y = box(i % 2, i // 2)
        cv.rr((x, y, x + P_GW, y + P_GH), 11, fill=PANEL)
    if n:
        col, row = (m.idx % 2, sel_row) if pos is None else pos[:2]
        x, y = box(col, row)
        cv.rr((x, y, x + P_GW, y + P_GH), 11, fill=SEL, outline=ACC, width=2)
    for i in vis:
        x, y = box(i % 2, i // 2)
        draw_cell(cv, m.entries[i], x, y - 1, i == m.idx)
    if rows > 4:
        track = 4 * P_GPITCH
        th = max(12, track * 4 // rows)
        ty = P_HEAD + (track - th) * top // max(1, rows - 4)
        cv.rr((W - 3, P_HEAD, W - 2, P_HEAD + track), 0, fill=(255, 255, 255, 25))
        cv.rr((W - 3, ty, W - 2, ty + th), 0, fill=(255, 255, 255, 140))
    p_header(cv, m.title, "", logo=True)
    if toast:
        toast_pill(cv, toast)
    return cv.done()


def p_native_layout(m):
    n = len(m.entries)
    items = []
    if m.kind == "grid":
        rows = (n + 1) // 2
        content_h, view_h = rows * P_GPITCH, 4 * P_GPITCH
        for i in range(n):
            top = max(0, min(i // 2 - 1, rows - 4)) if rows > 4 else 0
            items.append((8 + (i % 2) * 79, (i // 2) * P_GPITCH, 75, P_GH + 1, top * P_GPITCH))
        track = view_h
        thumb = max(12, track * 4 // rows) if rows > 4 else 0
        bar_x, bar_w, max_scroll = W - 3, 2, max(0, rows - 4) * P_GPITCH
    elif m.kind == "video":
        content_h, view_h = n * P_VROW, 6 * P_VROW
        for i in range(n):
            scroll = max(0, min(i * P_VROW - 2 * P_VROW, content_h - view_h))
            items.append((3, i * P_VROW, W - 10, P_VROW - 1, scroll))
        track = view_h
        thumb = max(10, track * 6 // n) if n > 6 else 0
        bar_x, bar_w, max_scroll = W - 4, 2, max(0, content_h - view_h)
    else:
        offs = p_offsets(m.entries)
        content_h, view_h = offs[-1], 7 * P_ROW
        for i, e in enumerate(m.entries):
            if not e.head:
                scroll = max(0, min(offs[i] - 2 * P_ROW, content_h - view_h))
                items.append((4, offs[i], W - 11, P_ROW - 2, scroll))
        track = view_h
        thumb = max(10, int(view_h * view_h / content_h)) if content_h > view_h else 0
        bar_x, bar_w, max_scroll = W - 4, 2, max(0, content_h - view_h)
    return content_h, view_h, items, (bar_x, bar_w, track, thumb, max_scroll)


def p_native_content(m, anim):
    content_h, view_h, items, bar = p_native_layout(m)
    if not items or len(items) > NAT_MAX_ITEMS or content_h > NAT_MAX_H:
        return None
    grid, video = m.kind == "grid", m.kind == "video"
    imgs = []
    for sel in (False, True):
        if video and sel:
            imgs.append(imgs[0])
            continue
        cv = Canvas(W, content_h)
        if grid:
            for i, e in enumerate(m.entries):
                x, y = items[i][0], items[i][1]
                cv.rr((x, y, x + P_GW, y + P_GH), 11, fill=PANEL)
                draw_cell(cv, e, x, y - 1, sel)
        elif video:
            for i, e in enumerate(m.entries):
                p_draw_vrow(cv, e, i * P_VROW)
        else:
            offs = p_offsets(m.entries)
            for i, e in enumerate(m.entries):
                p_draw_row(cv, e, offs[i], sel, sel and m.editing and i == m.idx)
        imgs.append(np.ascontiguousarray(to565(cv.done())).ravel())
    imgs = [rle16(imgs[0]), rle16(imgs[0] ^ imgs[1])]
    accel = 0 if grid or len(items) <= ACCEL_MIN_ITEMS else 1
    head = struct.pack(">BBHHHHHHHH", 1 if grid else 0, accel, int(ANIM_TIME * 1000) if anim else 0,
                       len(items), content_h, view_h, *bar[:4]) + struct.pack(">H", bar[4])
    head += b"".join(struct.pack(">HHHHH", *it) for it in items)
    data = head + struct.pack(">I", len(imgs[0])) + imgs[0] + imgs[1]
    return data if len(data) <= NAT_MAX_BYTES else None


def p_native_state(m, ack):
    cv = Canvas(W, P_HEAD)
    if m.kind == "grid":
        p_header(cv, m.title, "", logo=True)
    else:
        n = len(m.entries)
        right = "OK: xong" if m.editing else f"{m.idx + 1}/{n}" if n else ""
        p_header(cv, m.title, right, chev=m.chev)
    idx = native_index(m) | (0x8000 if m.editing and m.kind != "grid" else 0)
    return struct.pack(">HH", ack, idx) + rle_img(cv.done())


def p_native_row_patch(m, i):
    video = m.kind == "video"
    hs = [P_VROW if video else (P_GROUP if e.head else P_ROW) for e in m.entries]
    y, h = sum(hs[:i]), hs[i]
    imgs = []
    for sel in (False, True):
        cv = Canvas(W, h)
        if video:
            p_draw_vrow(cv, m.entries[i], 0)
        else:
            p_draw_row(cv, m.entries[i], 0, sel, sel and m.editing and i == m.idx)
        imgs.append(np.ascontiguousarray(to565(cv.done())).ravel())
    a, b = rle16(imgs[0]), rle16(imgs[0] ^ imgs[1])
    return struct.pack(">HHI", y, h, len(a)) + a + b


P_KB_ROWS = [list("abcdefgh"), list("ijklmnop"), list("qrstuvwx"), list("yz-.,'12"), list("34567890")]


def p_kb_top_img(kb):
    cv = Canvas(W, KB_TOP_H)
    p_header(cv, kb.title, "", chev=True)
    cv.rr((6, 52, W - 6, 74), 6, fill=PANEL, outline=LINE)
    f, txt = font(13), kb.text
    while txt and tw(txt, f) > W - 28:
        txt = txt[1:]
    cv.text((13, 53), txt, f, WHITE)
    cx = 15 + tw(txt, f)
    cv.line([(cx, 56), (cx, 70)], ACC, 2)
    return cv.done()


def p_kb_key(cv, r, c, ch, y0, on):
    x, y, fk = 1 + c * 21, y0 + 4 + r * 24, font(13, True)
    cv.rr((x + 1, y, x + 19, y + 21), 5, fill=ACC if on else SEL)
    cv.text((x + (20 - tw(ch, fk)) / 2, y + 2), ch, fk, WHITE)


def p_kb_func(cv, c, label, y0, on):
    x, y, ff = 4 + (c % 2) * 82, y0 + 128 + (c // 2) * 21, font(12, True)
    cv.rr((x, y, x + 79, y + 18), 5, fill=ACC if on else PANEL)
    cv.text((x + (79 - tw(label, ff)) / 2, y + 2), label, ff, WHITE)


def p_kb_sug(cv, c, text, y0, on):
    f, y = font(11), y0 + 2 + c * 23
    cv.rr((6, y, W - 6, y + 20), 9, fill=ACC if on else PANEL, outline=LINE)
    center(cv, y + 3, text, f, WHITE if on else SOFT, W - 24)


def p_kb_keys_img(kb, sel_all):
    cv = Canvas(W, KB_KEYS_H)
    for r, row in enumerate(kb.ROWS):
        for c, ch in enumerate(row):
            p_kb_key(cv, r, c, ch, 0, sel_all)
    for c, (label, _) in enumerate(kb.FUNC):
        p_kb_func(cv, c, label, 0, sel_all)
    return cv.done()


def p_kb_sug_img(kb, sel_all):
    cv = Canvas(W, KB_SUG_H)
    for c, s in enumerate(kb.sug):
        p_kb_sug(cv, c, s, 0, sel_all)
    return cv.done()


def p_render_keyboard(kb):
    img = Image.new("RGB", (W, H), BG)
    img.paste(p_kb_top_img(kb), (0, 0))
    cv = Canvas(W, H - KB_SUG_Y)
    for c, s in enumerate(kb.sug):
        p_kb_sug(cv, c, s, 0, kb.r == kb.SUG and kb.c == c)
    y0 = KB_KEYS_Y - KB_SUG_Y
    for r, row in enumerate(kb.ROWS):
        for c, ch in enumerate(row):
            p_kb_key(cv, r, c, ch, y0, kb.r == r and kb.c == c)
    for c, (label, _) in enumerate(kb.FUNC):
        p_kb_func(cv, c, label, y0, kb.r == len(kb.ROWS) and kb.c == c)
    img.paste(cv.done(), (0, KB_SUG_Y))
    return img


def p_render_power(m, toast=""):
    cv = Canvas()
    p_status(cv)
    ft, fl = font(14, True), font(12, True)
    y = 34
    for line in wrap(m.title, ft, W - 16, 2):
        center(cv, y, line, ft, WHITE)
        y += 18
    for line in wrap(getattr(m, "sub", ""), font(11), W - 16, 3):
        center(cv, y + 2, line, font(11), DIM)
        y += 14
    for i, e in enumerate(m.entries):
        sel = i == m.idx
        by = 128 + i * 54
        cv.rr((8, by, W - 8, by + 48), 14, fill=SEL if sel else PANEL, outline=ACC if sel else None, width=2)
        cx, cy = 34, by + 24
        red = sel and e.icon in ("power", "trash")
        cv.ell((cx - 17, cy - 17, cx + 17, cy + 17), fill=ACC if red else LINE)
        col = WHITE if sel else DIM
        if e.icon == "close":
            cv.line([(cx - 6, cy - 6), (cx + 6, cy + 6)], col, 2.5)
            cv.line([(cx + 6, cy - 6), (cx - 6, cy + 6)], col, 2.5)
        elif e.icon == "screen":
            cv.rr((cx - 9, cy - 9, cx + 9, cy + 4), 3, outline=col, width=2)
            cv.line([(cx, cy + 4), (cx, cy + 8)], col, 2)
            cv.line([(cx - 5, cy + 8), (cx + 5, cy + 8)], col, 2)
        elif e.icon == "trash":
            cv.line([(cx - 8, cy - 6), (cx + 8, cy - 6)], col, 2)
            cv.line([(cx - 3, cy - 6), (cx - 3, cy - 9), (cx + 3, cy - 9), (cx + 3, cy - 6)], col, 2)
            cv.line([(cx - 6, cy - 3), (cx - 4, cy + 9), (cx + 4, cy + 9), (cx + 6, cy - 3)], col, 2)
        else:
            power_glyph(cv, cx, cy + 1, 9, col, 2.5)
        cv.text((60, by + 15), fit(e.label, fl, W - 72), fl, col)
    center(cv, H - 18, "Xoay: chọn · Bấm: OK", font(10), DIM)
    if toast:
        toast_pill(cv, toast)
    return cv.done()


def p_render_power_off(phase=0.0, arc=True):
    cv = Canvas()
    cx, cy = W / 2, 120
    box = (cx - 32, cy - 32, cx + 32, cy + 32)
    cv.ell(box, fill=PANEL)
    cv.ell(box, outline=LINE, width=3)
    a = -90 + phase * 360
    if arc:
        cv.bd.arc(tuple(v * 2 for v in box), a, a + 240, fill=ACC, width=6)
    power_glyph(cv, cx, cy + 1, 13, WHITE, 3)
    center(cv, 176, "Đang tắt thiết bị…", font(15, True), WHITE)
    center(cv, 200, "Bấm núm để bật lại", font(12), DIM)
    return cv.done()


def p_pack_power_off():
    spin = _shape(1, 32, W // 2, 120, 3, 240, ACC, ACC)
    return pack_anim_frame(p_render_power_off(0.0, arc=False), [spin], 1000)


def p_render_web(url, pin):
    cv = Canvas()
    p_status(cv)
    f1, f2, f3 = font(14, True), font(11), font(10)
    center(cv, 28, "Quét để mở" if qrcode else "Điều khiển web", f1, WHITE)
    y = 56
    if qrcode:
        qr = qrcode.QRCode(border=2, box_size=1, error_correction=qrcode.constants.ERROR_CORRECT_M)
        qr.add_data(f"{url}/#p={pin}" if pin else url)
        qr.make(fit=True)
        mat = qr.get_matrix()
        n = len(mat)
        small = Image.new("L", (n, n), 255)
        small.putdata([0 if v else 255 for row in mat for v in row])
        side = n * max(1, 154 // n)
        cv.paste(small.resize((side, side), Image.NEAREST).convert("RGB"), ((W - side) // 2, y))
        y += side + 10
    else:
        center(cv, y + 20, "Cài qrcode để hiện mã QR", f3, GOLD)
        y += 60
    host = url.replace("https://", "").replace("http://", "")
    for line in wrap(host, f2, W - 12, 2) if " " in host else [fit(host, f2, W - 12)]:
        center(cv, y, line, f2, (220, 225, 238))
        y += 16
    if pin:
        center(cv, y + 2, f"Mã PIN: {pin}", font(13, True), WHITE)
    center(cv, H - 18, "Bấm núm để quay lại", f3, DIM)
    return cv.done()


def p_render_message(title, text, hint="Bấm nút bất kỳ để quay lại", kind=None):
    kind = kind or msg_kind(title)
    cv = Canvas()
    p_status(cv)
    msg_icon(cv, kind, W / 2, 58, 24)
    f1, f2, f3 = font(14, True), font(11), font(10)
    y = 94
    for line in wrap(title, f1, W - 14, 3):
        center(cv, y, line, f1, WHITE)
        y += 18
    y += 8
    lines = []
    for p in str(text).split("\n"):
        if p.strip():
            lines += wrap(p.strip(), f2, W - 16, 4)
    for line in lines[:max(0, (H - 34 - y) // 14)]:
        center(cv, y, line, f2, SOFT)
        y += 14
    if hint:
        for i, line in enumerate(wrap(hint, f3, W - 10, 2)):
            center(cv, H - 30 + i * 13, line, f3, DIM)
    return cv.done()


def p_render_searching(title, phase=0.0, rects=True):
    cv = Canvas()
    cv.rr((0, 0, W, 45), 0, fill=PANEL)
    cv.rr((0, 45, W, 45), 0, fill=LINE)
    p_status(cv)
    icon(cv, "search", 15, 31, ACC)
    f = font(12, True)
    cv.text((28, 23), fit(title, f, W - 34), f, WHITE)
    if rects:
        for i in range(5):
            y = 54 + i * 45
            t = 0.5 + 0.5 * math.sin(phase * 2 * math.pi - i * 0.9)
            c, l = mix(SK_A, SK_B, t), mix(SK_LA, SK_LB, t)
            cv.rr((9, y, 64, y + 31), 5, fill=c)
            cv.rr((70, y + 3, 158, y + 11), 4, fill=c)
            cv.rr((70, y + 19, 126, y + 25), 3, fill=l)
    center(cv, H - 18, "Bấm núm để hủy", font(10), DIM)
    return cv.done()


def p_pack_skeleton(title):
    shapes = []
    for i in range(5):
        y, off = 54 + i * 45, int(-i * 900)
        shapes.append(_shape(0, 5, 9, y, 56, 32, SK_A, SK_B, off))
        shapes.append(_shape(0, 4, 70, y + 3, 89, 9, SK_A, SK_B, off))
        shapes.append(_shape(0, 3, 70, y + 19, 57, 7, SK_LA, SK_LB, off))
    return pack_anim_frame(p_render_searching(title, 0.0, rects=False), shapes, 1200)


def p_render_loading(item, music=False):
    cv = Canvas()
    p_status(cv)
    tx, ty, tw_, th_ = 8, 46, 154, 87
    th = get_thumb(item["id"])
    if th:
        cv.paste(th[0].resize((tw_, th_), Image.LANCZOS), (tx, ty), _round_mask(tw_, th_, 8))
    else:
        cv.rr((tx, ty, tx + tw_ - 1, ty + th_ - 1), 8, fill=PANEL)
        icon(cv, "play", tx + tw_ / 2, ty + th_ / 2, DIM)
    head = "Đang mở đài…" if is_radio(item) else "Đang tải nhạc…" if music else "Đang tải video…"
    center(cv, 148, head, font(14, True), WHITE)
    y = 176
    for line in wrap(item.get("title", ""), font(12), W - 16, 4):
        center(cv, y, line, font(12), (225, 229, 240))
        y += 17
    ch = item.get("channel", "")
    if ch:
        center(cv, y + 4, ch, font(11), DIM)
    center(cv, H - 18, "Bấm núm để hủy", font(10), DIM)
    return cv.done()


def p_video_top(note="", h=28):
    cv = Canvas(W, h, (0, 0, 0))
    d = (28 - h) // 2
    if note:
        f = font(11, True)
        text = fit(note, f, W - 24)
        w = tw(text, f) + 18
        cv.rr(((W - w) / 2, 3 - min(d, 2), (W + w) / 2, 24 - d - min(d, 2)), 9, fill=BG, outline=ACC)
        cv.text(((W - tw(text, f)) / 2, 6 - d), text, f, WHITE)
    else:
        p_status(cv, (h - 10) // 2 if h < 28 else 7)
    return cv.done()


def p_next_items():
    out = list(app.queue[:2])
    if len(out) < 2 and app.ctx:
        i = app._peek_next()
        if i is not None:
            more = [app.ctx[i]]
            if not app.store.d.get("shuffle") and i + 1 < len(app.ctx):
                more.append(app.ctx[i + 1])
            out += more
    return out[:2]


def p_render_hud(item, pos, paused, preview=False, thumbs=True):
    cv = Canvas(W, HUD_H, BG)
    f1, f2 = font(13, True), font(11)
    y = 6
    for line in wrap(item.get("title", ""), f1, W - 16, 2):
        cv.text((8, y), line, f1, WHITE)
        y += 17
    cv.text((8, 42), fit(item.get("channel", ""), f2, W - 16), f2, DIM)
    dur = item.get("dur") or 0
    cv.rr((8, 61, W - 8, 64), 2, fill=(70, 78, 104))
    if dur:
        x = max(11, 8 + (W - 16) * min(1.0, pos / dur))
        cv.rr((8, 61, x, 64), 2, fill=ACC)
        cv.ell((x - 4, 58, x + 4, 66), fill=WHITE)
    tot = fmt_time(dur) if dur else "--:--"
    cv.text((8, 69), fmt_time(pos), f2, GOLD if preview else WHITE)
    cv.text((W - 8 - tw(tot, f2), 69), tot, f2, SOFT)
    if paused:
        cv.rr((W / 2 - 6, 70, W / 2 - 2, 82), 1, fill=GOLD)
        cv.rr((W / 2 + 2, 70, W / 2 + 6, 82), 1, fill=GOLD)
    nxt = p_next_items()
    if nxt:
        cv.text((8, 90), "TIẾP THEO", font(10, True), DIM)
    for i, it in enumerate(nxt):
        yy = 108 + i * 42
        th = get_thumb(it["id"]) if thumbs else None
        if th:
            cv.paste(th[1], (8, yy + 2), TMASK)
        elif thumbs:
            cv.rr((8, yy + 2, 63, yy + 33), 5, fill=PANEL)
        x = 70 if thumbs else 8
        for k, line in enumerate(wrap(it.get("title", ""), f2, W - 8 - x, 2)):
            cv.text((x, yy + 3 + k * 14), line, f2, SOFT)
    return cv.done()


def p_video_layer(item, pos, paused, preview):
    return (layer_payload(0, 0, HUD_Y, p_render_hud(item, pos, paused, preview))
            or layer_payload(0, 0, HUD_Y, p_render_hud(item, pos, paused, preview, thumbs=False)))


def p_vert_bar(item, pos, paused, preview):
    h = 52
    cv = Canvas(W, h, BG)
    f1, f2 = font(11, True), font(11)
    cv.text((8, 3), fit(item.get("title", ""), f1, W - 16), f1, WHITE)
    dur = item.get("dur") or 0
    cv.rr((8, 23, W - 8, 27), 2, fill=(70, 78, 104))
    if dur:
        x = 8 + (W - 16) * min(1.0, pos / dur)
        cv.rr((8, 23, max(11, x), 27), 2, fill=ACC)
        cv.ell((x - 4, 21, x + 4, 29), fill=WHITE)
    cv.text((8, 33), fmt_time(pos), f2, GOLD if preview else WHITE)
    tot = fmt_time(dur) if dur else "--:--"
    cv.text((W - 8 - tw(tot, f2), 33), tot, f2, SOFT)
    if paused:
        cv.poly([(W / 2 - 4, 33), (W / 2 - 4, 46), (W / 2 + 6, 39.5)], WHITE)
    return layer_payload(0, 0, H - h, cv.done())


P_ART = {}


def p_render_music(item, pos, paused, preview, volume, note="", buffering=False, native=False):
    cv = Canvas()
    p_status(cv, at_clock=False)
    if note:
        fn = font(10, True)
        cv.text((8, 6), fit(note, fn, 104), fn, GOLD)
    else:
        status = "ĐANG ĐỆM…" if buffering else ("TẠM DỪNG" if paused else "ĐANG PHÁT")
        cv.text((8, 6), status, font(10, True), GOLD if (paused or buffering) else ACC)
    size = 130
    th = get_thumb(item["id"])
    if th:
        art = P_ART.get(item["id"])
        if art is None:
            w, h = th[0].size
            e = min(w, h)
            art = th[0].crop(((w - e) // 2, (h - e) // 2, (w + e) // 2, (h + e) // 2)).resize((size, size),
                                                                                            Image.LANCZOS)
            if len(P_ART) > 20:
                P_ART.clear()
            P_ART[item["id"]] = art
        cv.paste(art, (20, 28), _round_mask(size, size, 12))
    else:
        cv.rr((20, 28, 149, 157), 12, fill=PANEL)
        cv.ell((55, 63, 115, 123), fill=(255, 255, 255, 14))
        icon(cv, "note", 85, 93, DIM)
    y = 164
    for line in wrap(item.get("title", ""), font(14, True), W - 16, 2):
        center(cv, y, line, font(14, True), WHITE)
        y += 18
    center(cv, y + 1, item.get("channel", ""), font(11), DIM)
    for i in range(VIZ_BARS):
        bx = 5 + i * 5
        cv.rr((bx, 247, bx + 3, 248), 0, fill=LINE)
    f = font(11)
    dur = item.get("dur") or 0
    live = is_radio(item)
    by, bx0, bx1 = 258, 10, W - 10
    cv.rr((bx0, by - 2, bx1, by + 2), 2, fill=ACC if live else (70, 78, 104))
    if dur and not native:
        px = max(bx0 + 3, bx0 + (bx1 - bx0) * min(1.0, pos / dur))
        cv.rr((bx0, by - 2, px, by + 2), 2, fill=ACC)
        cv.ell((px - 5, by - 5, px + 5, by + 5), fill=WHITE)
    tot = "TRỰC TIẾP" if live else fmt_time(dur) if dur else "--:--"
    if not native:
        cv.text((bx0, by + 7), fmt_time(pos), f, GOLD if preview else WHITE)
    cv.text((bx1 - tw(tot, f), by + 7), tot, f, SOFT)
    cx, cy = W / 2, by + 15
    if paused:
        cv.poly([(cx - 5, cy - 8), (cx - 5, cy + 8), (cx + 8, cy)], WHITE)
    else:
        cv.rr((cx - 6, cy - 8, cx - 2, cy + 8), 1, fill=WHITE)
        cv.rr((cx + 2, cy - 8, cx + 6, cy + 8), 1, fill=WHITE)
    draw_speaker(cv, 12, 303, volume)
    label = f"{volume}%"
    cv.text((W - 10 - tw(label, f), 295), label, f, WHITE)
    cv.rr((34, 301, 124, 305), 2, fill=(70, 78, 104))
    if volume > 0:
        cv.rr((34, 301, 34 + max(4, 90 * volume / 100), 305), 2, fill=WHITE)
    return cv.done()


def p_page_dots(cv, page):
    for i in range(CLOCK_PAGES):
        x = W / 2 + (i - (CLOCK_PAGES - 1) / 2) * 12
        cv.ell((x - 2.5, 309, x + 2.5, 314), fill=ACC if i == page else LINE)


def p_render_clock(t, w, city):
    cv = Canvas()
    p_status(cv, at_clock=False)
    center(cv, 36, f"{t.tm_hour:02d}:{t.tm_min:02d}", font(52, True), WHITE, W)
    center(cv, 106, WEEKDAYS[t.tm_wday], font(16, True), SOFT)
    center(cv, 128, f"{t.tm_mday:02d}/{t.tm_mon:02d}/{t.tm_year}", font(13), SOFT)
    ld, lm, ly, leap = solar2lunar(t.tm_mday, t.tm_mon, t.tm_year)
    special = holiday_of(t.tm_mday, t.tm_mon, t.tm_year) or ("Mùng 1" if ld == 1 else "Rằm" if ld == 15 else "")
    cv.rr((12, 154, W - 12, 196), 10, fill=(255, 196, 0, 36))
    center(cv, 159, f"Âm lịch {ld}/{lm}{' nhuận' if leap else ''}", font(12), GOLD, W - 30)
    center(cv, 176, special or f"Năm {year_name(ly)}", font(12), GOLD, W - 30)
    cv.rr((8, 206, W - 8, 296), 12, fill=PANEL)
    if w:
        ft, temp = font(22, True), f"{round(w['t'])}°C"
        x0 = (W - 42 - tw(temp, ft)) / 2
        weather_icon(cv, w["code"], x0 + 14, 234)
        cv.text((x0 + 42, 222), temp, ft, WHITE)
        center(cv, 254, f"{wmo_text(w['code'])} · {round(w['lo'])}° – {round(w['hi'])}°", font(11), DIM, W - 24)
        center(cv, 273, CITIES[city][0], font(11, True), SOFT, W - 24)
    else:
        center(cv, 232, CITIES[city][0], font(12, True), SOFT, W - 24)
        center(cv, 254, "Đang lấy thời tiết…", font(11), DIM)
    p_page_dots(cv, PAGE_CLOCK)
    return cv.done()


def p_render_forecast(w, city):
    cv = Canvas()
    p_header(cv, CITIES[city][0], f"{FORECAST_DAYS} ngày")
    days = (w or {}).get("days") or []
    if not days:
        center(cv, 150, "Đang lấy dự báo…", font(12), DIM)
    else:
        f30, fb, fs = font(30, True), font(12, True), font(11)
        blue = (90, 160, 255)
        cv.rr((8, 52, W - 8, 150), 12, fill=SEL)
        temp = f"{round(w['t'])}°"
        x0 = (W - 42 - tw(temp, f30)) / 2
        weather_icon(cv, w["code"], x0 + 14, 78)
        cv.text((x0 + 42, 58), temp, f30, WHITE)
        center(cv, 104, wmo_text(w["code"]), fs, SOFT)
        if days[0].get("rain") is not None:
            center(cv, 124, f"Mưa {round(days[0]['rain'])}%", fs, blue)
        for i, d in enumerate(days[1:FORECAST_DAYS]):
            y = 160 + i * 28
            yy, mm, dd = map(int, d["date"].split("-"))
            name = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"][date(yy, mm, dd).weekday()]
            cv.text((10, y), name, fb, WHITE)
            col = GOLD if d["code"] <= 1 else (200, 208, 225) if d["code"] < 51 else blue
            cv.ell((36, y + 4, 46, y + 14), fill=col)
            if d.get("rain") is not None:
                cv.rr((54, y + 7, 96, y + 11), 2, fill=LINE)
                cv.rr((54, y + 7, 54 + max(3, 42 * d["rain"] / 100), y + 11), 2, fill=blue)
            lo, hi = f"{round(d['lo'])}°", f"{round(d['hi'])}°"
            cv.text((W - 8 - tw(lo, fs), y), lo, fs, DIM)
            cv.text((W - 14 - tw(lo, fs) - tw(hi, fs), y), hi, fs, WHITE)
    p_page_dots(cv, PAGE_WEATHER)
    return cv.done()


def p_render_calendar(t, offset):
    cv = Canvas()
    year, month = divmod(t.tm_year * 12 + t.tm_mon - 1 + offset, 12)
    month += 1
    first = date(year, month, 1)
    count = (date(year + month // 12, month % 12 + 1, 1) - first).days
    fh, fd, fl = font(10, True), font(12, True), font(8)
    p_status(cv)
    center(cv, 28, f"Tháng {month}/{year}", font(14, True), WHITE)
    cv.poly([(14, 37), (20, 33), (20, 41)], DIM)
    cv.poly([(W - 14, 37), (W - 20, 33), (W - 20, 41)], DIM)
    cw = (W - 2) / 7
    for i, name in enumerate(["T2", "T3", "T4", "T5", "T6", "T7", "CN"]):
        cv.text((1 + cw * i + (cw - tw(name, fh)) / 2, 52), name, fh, ACC if i == 6 else DIM)
    note = ""
    for day in range(1, count + 1):
        row, col = divmod(first.weekday() + day - 1, 7)
        x, y = 1 + cw * col, 68 + row * 35
        ld, lm, _, _ = solar2lunar(day, month, year)
        hol = holiday_of(day, month, year)
        today = offset == 0 and day == t.tm_mday
        if today:
            cv.rr((x + 1, y, x + cw - 1, y + 32), 7, fill=ACC)
            note = hol
        num = WHITE if today else (255, 107, 97) if hol or col == 6 else WHITE
        cv.text((x + (cw - tw(str(day), fd)) / 2, y + 2), str(day), fd, num)
        lunar = f"{ld}/{lm}" if ld == 1 else str(ld)
        lc = (255, 232, 228) if today else GOLD if ld in (1, 15) else DIM
        cv.text((x + (cw - tw(lunar, fl)) / 2, y + 19), lunar, fl, lc)
    if offset:
        note = "Giữ núm + xoay: đổi tháng"
    else:
        ld, lm, ly, _ = solar2lunar(t.tm_mday, t.tm_mon, t.tm_year)
        note = note or f"Âm lịch {ld}/{lm} {year_name(ly)}"
    cv.rr((6, 283, W - 6, 301), 8, fill=(255, 196, 0, 36))
    center(cv, 285, note, fh, GOLD, W - 20)
    p_page_dots(cv, PAGE_CALENDAR)
    return cv.done()


def p_render_pc(st, hist):
    cv = Canvas()
    p_header(cv, "Máy tính")
    fs, fp = font(11), font(15, True)
    if psutil is None:
        center(cv, 130, "Chưa cài psutil", font(14, True), GOLD)
        center(cv, 154, "Xem cách cài trên web", fs, DIM)
    elif not st:
        center(cv, 150, "Đang đo…", font(12), DIM)
    else:
        def ring(name, pct, cx, cy, r):
            col = ACC if pct >= 85 else GOLD
            cv.ell((cx - r, cy - r, cx + r, cy + r), outline=LINE, width=5)
            end = -90 + 3.6 * min(100.0, max(1.0, pct))
            cv.bd.arc(((cx - r) * 2, (cy - r) * 2, (cx + r) * 2, (cy + r) * 2), -90, end, fill=col, width=10)
            label = f"{pct:.0f}%"
            cv.text((cx - tw(label, fp) / 2, cy - 10), label, fp, WHITE)
            cv.text((cx - tw(name, fs) / 2, cy + r + 2), name, fs, SOFT)

        ring("CPU", st["cpu"], W / 2, 86, 30)
        ring("RAM", st["ram"], 45, 160, 24)
        ring("Ổ đĩa", st["disk"], 125, 160, 24)
        center(cv, 201, f"{st['used']:.1f}/{st['total']:.0f} GB", fs, DIM)
        green = (52, 199, 89)
        cv.rr((8, 218, W - 8, 302), 9, fill=PANEL)
        cv.poly([(18, 228), (26, 228), (22, 234)], green)
        cv.text((32, 223), fmt_rate(st["down"]), fs, green)
        cv.poly([(18, 250), (26, 250), (22, 244)], GOLD)
        cv.text((32, 240), fmt_rate(st["up"]), fs, GOLD)
        if len(hist) > 1:
            step = (W - 32) / 59
            pts = [(W - 16 - (len(hist) - 1 - i) * step, 297 - 34 * v / 100) for i, v in enumerate(hist)]
            cv.line(pts, ACC, 1.5)
    p_page_dots(cv, PAGE_PC)
    return cv.done()


def p_x_draw_news(items, start, sel=None):
    cv = Canvas()
    n = len(items or [])
    p_header(cv, "Tin mới", f"{sel + 1}/{n}" if sel is not None else "")
    if not n:
        center(cv, 150, "Đang lấy tin…", font(12), DIM)
    f, fn = font(11), font(10, True)
    for i, it in enumerate((items or [])[start:start + 3]):
        idx = start + i
        y = 50 + i * 82
        on = idx == sel or (sel is None and i == 0)
        cv.rr((4, y, W - 4, y + 78), 9, fill=SEL if idx == sel else PANEL,
              outline=ACC if idx == sel else None, width=1.5)
        cv.ell((9, y + 5, 25, y + 21), fill=ACC if on else LINE)
        num = str(idx + 1)
        cv.text((17 - tw(num, fn) / 2, y + 7), num, fn, WHITE)
        cv.text((31, y + 7), fit(it["src"], fn, W - 40), fn, DIM)
        for k, line in enumerate(wrap(it["title"], f, W - 20, 4)):
            cv.text((10, y + 23 + k * 13), line, f, WHITE)
    if sel is None:
        p_page_dots(cv, PG_NEWS)
    else:
        center(cv, 303, "Bấm: đọc · Giữ: thoát", font(10), DIM)
    return cv.done()


def p_x_draw_news_read(items, sel, scroll):
    n = len(items)
    it = items[sel % n]
    cv = Canvas()
    p_header(cv, it["src"] or "Tin mới", f"{sel % n + 1}/{n}", chev=True)
    lines = news_of(it)
    scroll = min(scroll, max(0, len(lines) - NEWS_VIS))
    ft, fm, fd = font(13, True), font(11), font(12)
    for i, (text, kind) in enumerate(lines[scroll:scroll + NEWS_VIS]):
        y = 50 + i * 17
        if kind == "t":
            cv.text((10, y), text, ft, WHITE)
        elif kind == "m":
            cv.text((10, y + 1), fit(text, fm, W - 18), fm, GOLD)
        else:
            cv.text((10, y), text, fd, SOFT)
    scrollbar(cv, 50, NEWS_VIS * 17, scroll, NEWS_VIS, len(lines))
    center(cv, 301, "Xoay: cuộn · Bấm: quay lại", font(10), DIM)
    return cv.done()


def p_x_draw_money():
    cv = Canvas()
    p_header(cv, "Vàng, tỷ giá")
    g, x = x_cached("vang", x_gold, 600), x_cached("tygia", x_fx, 900)
    fl, fb, fc = font(11), font(22, True), font(12, True)
    green = (52, 199, 89)
    for i in range(2):
        by = 52 + i * 66
        cv.rr((6, by, W - 6, by + 60), 10, fill=PANEL)
        cv.rr((6, by + 8, 8, by + 52), 1, fill=GOLD)
        if g and i < len(g):
            name, buy, sell = g[i]
            cv.text((16, by + 5), fit(f"{name} · triệu/lượng", fl, W - 30), fl, DIM)
            cv.text((16, by + 15), f"{sell / 1e6:.1f}", fb, GOLD)
            cv.text((16, by + 41), f"Mua {buy / 1e6:.1f}", fl, DIM)
            d = sell - GOLD_PREV.get(name, sell)
            if d:
                s = f"{abs(d) / 1e6:.2f}"
                col = green if d > 0 else ACC
                rx = W - 14 - tw(s, fl)
                cv.text((rx, by + 24), s, fl, col)
                a, b = (by + 35, by + 28) if d > 0 else (by + 28, by + 35)
                cv.poly([(rx - 12, a), (rx - 4, a), (rx - 8, b)], col)
        elif not g:
            cv.text((16, by + 22), "Đang lấy…", fl, DIM)
    rows = x or []
    for i in range(4):
        by = 188 + i * 29
        cv.rr((6, by, W - 6, by + 25), 8, fill=PANEL)
        if i < len(rows):
            code, _, sell = rows[i]
            s = str(sell).replace(".00", "")
            cv.text((16, by + 4), code, fc, WHITE)
            cv.text((W - 16 - tw(s, font(12)), by + 4), s, font(12), SOFT)
    if not rows:
        center(cv, 232, "Đang lấy tỷ giá…", font(11), DIM)
    p_page_dots(cv, PG_MONEY)
    return cv.done()


def p_x_draw_photo(path, i=0, n=0):
    if path:
        try:
            with Image.open(path) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                im = ImageOps.pad(im, (W, H), color=(0, 0, 0))
            photo_chip(im, 8, H - 30, time.strftime("%H:%M"), font(12, True))
            if n > 1:
                f2 = font(11, True)
                label = f"{i + 1}/{n}"
                photo_chip(im, W - 8 - int(tw(label, f2)) - 18, 8, label, f2)
            return im
        except Exception as e:
            dbg("[anh]", path.name, e)
    return draw_no_media("Chưa có ảnh", "Thêm ở tab Ảnh trên web", PG_PHOTO)


_land_header_strip = header_strip


def _dual(name):
    land, port = globals()[name], globals()["p_" + name]

    def pick(*a, **k):
        return (port if W < H else land)(*a, **k)
    globals()[name] = pick


for _name in ("draw_empty", "draw_status", "header", "header_strip", "draw_row", "draw_vrow", "page_dots",
              "render_list", "render_videos", "render_grid", "render_power", "render_power_off",
              "pack_power_off", "native_layout", "native_content", "native_state", "native_row_patch",
              "kb_top_img", "kb_keys_img", "kb_sug_img", "render_keyboard", "render_web",
              "render_message", "render_searching", "pack_skeleton", "render_loading", "render_hud",
              "render_music", "render_clock", "render_forecast", "render_calendar", "render_pc",
              "x_draw_news", "x_draw_news_read", "x_draw_money", "x_draw_photo"):
    _dual(_name)


def wifi_bars(rssi, prev):
    def level(v):
        return 4 if v >= -55 else 3 if v >= -67 else 2 if v >= -75 else 1
    if not prev:
        return level(rssi)
    return min(max(prev, level(rssi - WIFI_HYST)), level(rssi + WIFI_HYST))


def net_watch():
    shown = None
    while True:
        time.sleep(2)
        try:
            rssi, at = RSSI
            bars = 0
            if time.time() - at < 8:
                bars = wifi_bars(rssi, NET[0])
            NET[0] = bars
            state = (bars, time.strftime("%H:%M"), BATT[0])
            app = globals().get("app")
            if app and state != shown:
                shown = state
                app.refresh_status()
        except Exception as e:
            dbg("[wifi]", clean(e))


threading.Thread(target=net_watch, daemon=True).start()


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
            stream_.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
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
    app.web_url = app.lan_url = f"http://{ip}:{PORT}"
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
