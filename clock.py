"""
පොඩි ඔරලෝසුව (Windows 11)
- Analog (රවුම) / Digital (පොඩි කොටුව) / දෙකම: ඔබට කැමති එක, විනිවිද පෙනෙන පසුබිමක් සහිතව
- Drag, resize (scroll හෝ කොන අදින්න), right-click menu
- Alarm කණ්ඩායම් A, B, C: සියල්ලටම එකම මෘදු සීනුව, AM සහ PM දෙකේදීම
- Forex Sessions (Sydney, Tokyo, London, New York) සහ ICT Killzones
  Open / Close වෙලාවට වෙනම ශබ්ද 2ක් + පොඩි notification ("New York Open")
"""
import json
import math
import os
import socket
import struct
import sys
import tempfile
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
import wave
from array import array
from datetime import datetime, timedelta, timezone
from tkinter import messagebox, ttk

try:
    import winsound
except ImportError:
    winsound = None

# ---------------------------------------------------------------- සැකසුම්
BASE = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BASE, "clock_settings.json")
TEMP_WAV = os.path.join(tempfile.gettempdir(), "sinhala_clock_alarm.wav")
RATE = 22050
NTP_SERVERS = ["time.windows.com", "pool.ntp.org", "time.google.com"]
SYNC_EVERY = 15 * 60
TOAST_SECONDS = 7

BG, FG, ACCENT, PANEL, RED = "#1e1e2e", "#cdd6f4", "#89b4fa", "#313244", "#f38ba8"
UI_FONT, NUM_FONT = "Nirmala UI", "Segoe UI"

GLASS_TOP1, GLASS_TOP2 = "#5a6592", "#3f4970"
GLASS_BOT1, GLASS_BOT2 = "#2b3252", "#1b2036"
GLASS_HILITE, GLASS_BORDER = "#a9b4e0", "#7b86b8"

TEXT_COLORS = {"සුදු": "#f4f6ff", "නිල්": "#8fd3ff", "රන්": "#ffd479", "කොළ": "#9cf5c0", "රෝස": "#ffa8cf"}
ALPHAS = (40, 55, 70, 85, 100)
KEY = "#010101"  # Windows "transparentcolor": මේ වර්ණය තියෙන තැන් සම්පූර්ණයෙන් විනිවිදයි
FACE, OUTLINE, RING, MINOR, SEC_COLOR = "#1c2133", "#0a0d18", "#7b86b8", "#6c7086", "#ff6b6b"
SIZE_PRESETS = (("පොඩි", 100), ("මධ්‍යම", 130), ("ලොකු", 190), ("ඉතා ලොකු", 260))
MIN_D, MAX_D, MIN_DW, MIN_DH = 70, 700, 60, 24
COPYRIGHT = "2026 Keerthi. All rights reserved"


# ---------------------------------------------------------------- ශබ්ද සෑදීම
def tone(freq, dur, amp=0.8, decay=True, harm=((1, 1.0),)):
    n = int(RATE * dur)
    norm = sum(a for _, a in harm)
    out = array("h")
    for i in range(n):
        t = i / RATE
        env = min(1.0, i / (RATE * 0.01), (n - i) / (RATE * 0.02))
        if decay:
            env *= math.exp(-3 * t / dur)
        s = sum(a * math.sin(2 * math.pi * freq * k * t) for k, a in harm) / norm
        out.append(int(32767 * amp * env * s))
    return out


def silence(dur):
    return array("h", [0]) * int(RATE * dur)


def _alarm():  # Alarm සියල්ලටම: මෘදු සීනුව
    return tone(660, 1.0) + tone(880, 1.3)


def _session():  # Session open/close: උණුසුම් 3-නෝට් එකක් (marimba වගේ)
    h = ((1, 1.0), (2, 0.4), (3, 0.15))
    return tone(523, 0.22, harm=h) + tone(659, 0.22, harm=h) + tone(784, 0.7, harm=h)


def _kill():  # Killzone open/close: තියුණු "ping-ping-PING" අවවාදයක්
    h = ((1, 1.0), (3, 0.35), (5, 0.15))
    return (tone(1245, 0.11, harm=h) + silence(0.06) + tone(1245, 0.11, harm=h) + silence(0.06)
            + tone(1661, 0.5, harm=h))


SOUND_BUILDERS = {"alarm": _alarm, "session": _session, "kill": _kill}
_cache = {}


def get_samples(key):
    if key not in _cache:
        _cache[key] = SOUND_BUILDERS[key]()
    return _cache[key]


def write_wav(path, samples):
    if sys.byteorder == "big":
        samples = array("h", samples)
        samples.byteswap()
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(samples.tobytes())


def stop_sound():
    if winsound:
        winsound.PlaySound(None, winsound.SND_PURGE)


def play_sequence(root, items):
    """items: [(ශබ්ද නම, volume 0-100)]. එකින් එක අනුපිළිවෙලින් වාදනය කරයි. තත්පර ගණන ආපසු දෙයි."""
    try:
        out = array("h")
        for key, vol in items:
            if vol <= 0:
                continue
            if out:
                out += silence(0.25)
            v = (vol / 100) ** 2
            out += array("h", (int(x * v) for x in get_samples(key)))
        if not out:
            return 0
        if winsound:
            stop_sound()
            write_wav(TEMP_WAV, out)
            winsound.PlaySound(TEMP_WAV, winsound.SND_FILENAME | winsound.SND_ASYNC)
        else:
            root.bell()
        return len(out) / RATE
    except Exception as e:
        print("ශබ්දය වාදනය කළ නොහැකි විය:", e)
        root.bell()
        return 0


# ---------------------------------------------------------------- Internet වෙලාව (NTP)
def ntp_offset():
    for server in NTP_SERVERS:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.settimeout(3)
                t0 = time.time()
                s.sendto(b"\x1b" + 47 * b"\0", (server, 123))
                data, _ = s.recvfrom(48)
                t1 = time.time()
            if len(data) < 48:
                continue
            secs, frac = struct.unpack("!II", data[40:48])
            return (secs - 2208988800 + frac / 2 ** 32) - (t0 + t1) / 2, server
        except Exception:
            continue
    return None, None


class TimeSync:
    def __init__(self):
        self.offset = 0.0
        self.status = "Internet වෙලාව සමග sync වෙමින්..."
        self.wake = threading.Event()

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while True:
            self.status = "Internet වෙලාව සමග sync වෙමින්..."
            off, srv = ntp_offset()
            if off is None:
                self.status = "⚠ Internet වෙලාව ගන්න බැරි වුණා (PC වෙලාව පාවිච්චි කරනවා)"
                wait = 60
            else:
                self.offset = off
                self.status = f"✔ Internet වෙලාවට sync වුණා (වෙනස {off:+.2f}s)"
                wait = SYNC_EVERY
            self.wake.wait(wait)
            self.wake.clear()

    def now(self):  # PC එකේ local වෙලාව (sync කළ)
        return datetime.fromtimestamp(time.time() + self.offset)

    def utc(self):  # UTC වෙලාව (naive)
        return datetime.fromtimestamp(time.time() + self.offset, timezone.utc).replace(tzinfo=None)


# ---------------------------------------------------------------- වෙළඳපොළ වෙලා කලාප (DST නීති ඇතුළත් කර ඇත)
def _sunday(year, month, n):
    """n>0: මාසයේ n වෙනි ඉරිදා; n=-1: අන්තිම ඉරිදා (00:00 වෙලාව)"""
    if n > 0:
        d = datetime(year, month, 1)
        return d + timedelta(days=(6 - d.weekday()) % 7 + 7 * (n - 1))
    nxt = datetime(year + (month == 12), month % 12 + 1, 1)
    last = nxt - timedelta(days=1)
    return last - timedelta(days=(last.weekday() + 1) % 7)


def tz_offset(tz, u):
    """u (naive UTC) වෙලාවේ tz හි UTC වෙනස (පැය)"""
    y = u.year
    if tz == "NY":  # මාර්තු 2 වෙනි ඉරිදා සිට නොවැම්බර් 1 වෙනි ඉරිදා දක්වා DST
        return -4 if _sunday(y, 3, 2) + timedelta(hours=7) <= u < _sunday(y, 11, 1) + timedelta(hours=6) else -5
    if tz == "London":  # මාර්තු අන්තිම ඉරිදා සිට ඔක්තෝබර් අන්තිම ඉරිදා දක්වා
        return 1 if _sunday(y, 3, -1) + timedelta(hours=1) <= u < _sunday(y, 10, -1) + timedelta(hours=1) else 0
    if tz == "Sydney":  # ඔක්තෝබර් 1 වෙනි ඉරිදා සිට අප්‍රේල් 1 වෙනි ඉරිදා දක්වා DST
        return 10 if _sunday(y, 4, 1) + timedelta(hours=3 - 11) <= u < _sunday(y, 10, 1) + timedelta(hours=2 - 10) else 11
    if tz == "Tokyo":
        return 9
    return 0


TZ_STD = {"NY": (-5, -4), "London": (0, 1), "Sydney": (10, 11), "Tokyo": (9,)}
TZ_LABEL = {"NY": "NY", "London": "London", "Sydney": "Sydney", "Tokyo": "Tokyo"}


def local_to_utc(local, tz):
    for off in TZ_STD.get(tz, (0,)):
        u = local - timedelta(hours=off)
        if tz_offset(tz, u) == off:
            return u
    return local - timedelta(hours=TZ_STD.get(tz, (0,))[0])


def utc_to_pc_local(u):
    return datetime.fromtimestamp(u.replace(tzinfo=timezone.utc).timestamp())


def parse_hm(s):
    h, m = str(s).strip().split(":")
    h, m = int(h), int(m)
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError
    return h, m


def entry_span(e, d):
    """e හි d දිනයේ ආරම්භ/අවසන් (UTC)"""
    sh, sm = parse_hm(e["start"])
    eh, em = parse_hm(e["end"])
    s = datetime(d.year, d.month, d.day, sh, sm)
    ed = d + timedelta(days=1) if (eh, em) <= (sh, sm) else d
    en = datetime(ed.year, ed.month, ed.day, eh, em)
    return local_to_utc(s, e["tz"]), local_to_utc(en, e["tz"])


def valid_start(e, d, s_utc):
    if e["kind"] == "session":
        return d.weekday() < 5  # ඒ වෙළඳපොළේ සඳුදා-සිකුරාදා
    ny = s_utc + timedelta(hours=tz_offset("NY", s_utc))  # Forex සතිය: ඉරිදා 5PM සිට සිකුරාදා 5PM (NY) දක්වා
    wd, mins = ny.weekday(), ny.hour * 60 + ny.minute
    return wd in (0, 1, 2, 3) or (wd == 6 and mins >= 17 * 60) or (wd == 4 and mins < 17 * 60)


def due_events(entries, now_utc):
    key = now_utc.replace(second=0, microsecond=0)
    out = []
    for e in entries:
        if not e["on"]:
            continue
        today = (now_utc + timedelta(hours=tz_offset(e["tz"], now_utc))).date()
        for dd in (-1, 0, 1):
            d = today + timedelta(days=dd)
            try:
                s, en = entry_span(e, d)
            except ValueError:
                break
            if not valid_start(e, d, s):
                continue
            if s == key:
                out.append((e, "open"))
            if en == key:
                out.append((e, "close"))
    return out


def next_event(entries, now_utc):
    best = None
    for e in entries:
        if not e["on"]:
            continue
        today = (now_utc + timedelta(hours=tz_offset(e["tz"], now_utc))).date()
        for dd in range(-1, 4):
            d = today + timedelta(days=dd)
            try:
                s, en = entry_span(e, d)
            except ValueError:
                break
            if not valid_start(e, d, s):
                continue
            for u, what in ((s, "Open"), (en, "Closed")):
                if u > now_utc and (best is None or u < best[0]):
                    best = (u, e["name"], what)
    return best


def default_entries():
    def mk(i, kind, name, tz, start, end):
        return {"id": i, "kind": kind, "name": name, "tz": tz, "start": start, "end": end, "on": True}

    return [
        mk("syd", "session", "Sydney", "Sydney", "09:00", "18:00"),
        mk("tyo", "session", "Tokyo", "Tokyo", "09:00", "18:00"),
        mk("lon", "session", "London", "London", "08:00", "17:00"),
        mk("ny", "session", "New York", "NY", "08:00", "17:00"),
        mk("kasia", "kill", "Asian Killzone", "NY", "20:00", "00:00"),
        mk("klon", "kill", "London Killzone", "NY", "02:00", "05:00"),
        mk("kny", "kill", "New York Killzone", "NY", "07:00", "10:00"),
        mk("klc", "kill", "London Close Killzone", "NY", "10:00", "12:00"),
    ]


# ---------------------------------------------------------------- Settings
def default_settings():
    def mk(hours, minute):
        return [{"h": h, "m": minute, "vol": 80, "on": True} for h in hours]

    return {
        "use24h": False, "seconds": True, "topmost": True, "alpha": 85, "color": "සුදු",
        "x": None, "y": None, "mode": "both", "bg": False, "d": 130, "dw": 150, "dh": 44,
        "notify": True, "session_vol": 80, "kill_vol": 80,
        "entries": default_entries(),
        "groups": {
            "A": {"title": "කණ්ඩායම A: 1:30 • 5:30 • 9:30", "alarms": mk([1, 5, 9], 30)},
            "B": {"title": "කණ්ඩායම B: 2:30 • 3:30 • 4:30 • 6:30 • 7:30 • 8:30 • 10:30 • 11:30 • 12:30",
                  "alarms": mk([2, 3, 4, 6, 7, 8, 10, 11, 12], 30)},
            "C": {"title": "කණ්ඩායම C: පැය ගණන් (1:00 සිට 12:00 දක්වා)", "alarms": mk(range(1, 13), 0)},
        },
    }


def load_settings():
    s = default_settings()
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        for k in ("use24h", "seconds", "topmost", "alpha", "color", "x", "y", "mode", "bg", "d", "dw", "dh",
                  "notify", "session_vol", "kill_vol"):
            if k in data:
                s[k] = data[k]
        saved = {e.get("id"): e for e in data.get("entries", []) if isinstance(e, dict)}
        for e in s["entries"]:
            o = saved.get(e["id"])
            if not o:
                continue
            try:
                parse_hm(o["start"])
                parse_hm(o["end"])
                e["start"], e["end"] = o["start"], o["end"]
            except Exception:
                pass
            e["on"] = bool(o.get("on", True))
        for k in s["groups"]:
            g = data.get("groups", {}).get(k)
            if g:
                s["groups"][k]["alarms"] = [
                    {"h": int(a["h"]), "m": int(a["m"]), "vol": int(a.get("vol", 80)),
                     "on": bool(a.get("on", True))} for a in g.get("alarms", [])]
    except Exception:
        pass
    if s["color"] not in TEXT_COLORS:
        s["color"] = "සුදු"
    if s["alpha"] not in ALPHAS:
        s["alpha"] = 85
    if s["mode"] not in ("analog", "digital", "both"):
        s["mode"] = "both"
    try:
        s["d"] = max(MIN_D, min(MAX_D, int(s["d"])))
        s["dw"], s["dh"] = max(MIN_DW, int(s["dw"])), max(MIN_DH, int(s["dh"]))
    except Exception:
        s["d"], s["dw"], s["dh"] = 130, 150, 44
    return s


def fmt_hm(h, m):
    return f"{h}:{m:02d}"


def fmt12(dt):
    return f"{dt.hour % 12 or 12}:{dt.minute:02d} {'AM' if dt.hour < 12 else 'PM'}"


def lerp_color(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_glass(c, w, h):
    """Canvas එකේ වීදුරු පෙනුමේ පසුබිමක් අඳිනවා"""
    c.delete("glass")
    half = max(1, h // 2)
    for y in range(0, h, 2):
        if y < half:
            col = lerp_color(GLASS_TOP1, GLASS_TOP2, y / half)
        else:
            col = lerp_color(GLASS_BOT1, GLASS_BOT2, (y - half) / max(1, h - half))
        c.create_rectangle(0, y, w, y + 2, fill=col, outline="", tags="glass")
    c.create_line(3, 1, w - 3, 1, fill=GLASS_HILITE, tags="glass")
    c.create_rectangle(0, 0, w - 1, h - 1, outline=GLASS_BORDER, tags="glass")
    c.tag_lower("glass")


def mkbutton(parent, text, cmd):
    return tk.Button(parent, text=text, command=cmd, bg=PANEL, fg=FG, activebackground="#45475a",
                     activeforeground=FG, relief="flat", padx=10, pady=5, font=(UI_FONT, 10))


def mklabel(parent, text, size=11, color=FG, bold=False, **kw):
    return tk.Label(parent, text=text, bg=BG, fg=color, font=(UI_FONT, size, "bold" if bold else "normal"), **kw)


# ---------------------------------------------------------------- පොඩි notification (Toast)
class Toast(tk.Toplevel):
    def __init__(self, app, name, status, kind):
        super().__init__(app.root)
        self.app = app
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.94)
        font = tkfont.Font(family=NUM_FONT, size=11, weight="bold")
        gap = font.measure(" ")
        self.w = 14 + font.measure(name) + gap + font.measure(status) + 16
        self.h = 34
        self.geometry(f"{self.w}x{self.h}")
        c = tk.Canvas(self, width=self.w, height=self.h, highlightthickness=0, bd=0, bg=GLASS_BOT2)
        c.pack()
        draw_glass(c, self.w, self.h)
        c.create_rectangle(1, 1, 5, self.h - 1, fill="#89b4fa" if kind == "session" else "#f9c74f", outline="")
        c.create_text(14, self.h / 2, text=name, anchor="w", fill="#f4f6ff", font=font)
        c.create_text(14 + font.measure(name) + gap, self.h / 2, text=status, anchor="w", font=font,
                      fill="#5be3a0" if status == "Open" else "#ff7b8f")
        c.bind("<Button-1>", lambda e: self.close())
        self.after(TOAST_SECONDS * 1000, self.close)

    def close(self):
        if self in self.app.toasts:
            self.app.toasts.remove(self)
            self.destroy()
            self.app.place_toasts()


# ---------------------------------------------------------------- Alarm සැකසුම් window එක
class AlarmManager(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.settings = app.settings
        self.title("Alarm සැකසුම්")
        self.geometry("540x680")
        self.configure(bg=BG)
        self.attributes("-topmost", bool(self.settings["topmost"]))
        self.ui = {}
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        for key in "ABC":
            tab = tk.Frame(nb, bg=BG)
            nb.add(tab, text=f"Alarm {key}")
            self.build_group_tab(tab, key)

    def build_group_tab(self, parent, key):
        g = self.settings["groups"][key]
        mklabel(parent, g["title"], size=11, color=ACCENT, bold=True, wraplength=490).pack(pady=(12, 2))
        mklabel(parent, "ශබ්දය: මෘදු සීනුව (සියලුම Alarm වලට)", size=9, color="#a6adc8").pack(pady=(0, 6))

        tree = ttk.Treeview(parent, columns=("t", "v", "o"), show="headings", height=12, selectmode="browse")
        for col, text, w in (("t", "වෙලාව", 140), ("v", "Volume", 140), ("o", "සක්‍රිය", 100)):
            tree.heading(col, text=text)
            tree.column(col, width=w, anchor="center")
        tree.pack(fill="both", expand=True, padx=14, pady=8)

        btns = tk.Frame(parent, bg=BG)
        btns.pack(pady=2)
        items = (("➕ එකතු කරන්න", lambda k=key: self.alarm_dialog(k)),
                 ("✏ වෙනස් කරන්න", lambda k=key: self.edit_selected(k)),
                 ("🗑 මකන්න", lambda k=key: self.delete_selected(k)),
                 ("⏻ සක්‍රිය/අක්‍රිය", lambda k=key: self.toggle_selected(k)),
                 ("▶ ශබ්දය අහන්න", lambda k=key: self.test_selected(k)))
        for i, (text, cmd) in enumerate(items):
            mkbutton(btns, text, cmd).grid(row=i // 3, column=i % 3, padx=4, pady=3, sticky="ew")

        bulk = tk.Frame(parent, bg=BG)
        bulk.pack(pady=(10, 12))
        mklabel(bulk, "සියලුම Alarm වල volume:").pack(side="left")
        scale = tk.Scale(bulk, from_=0, to=100, orient="horizontal", length=160, bg=BG, fg=FG,
                         highlightthickness=0, troughcolor=PANEL)
        scale.set(80)
        scale.pack(side="left", padx=6)
        mkbutton(bulk, "යොදන්න", lambda k=key: self.apply_all_volume(k)).pack(side="left")
        self.ui[key] = {"tree": tree, "bulk": scale}
        self.refresh_tree(key)

    def refresh_tree(self, key):
        tree = self.ui[key]["tree"]
        tree.delete(*tree.get_children())
        for i, a in enumerate(self.settings["groups"][key]["alarms"]):
            tree.insert("", "end", iid=str(i),
                        values=(fmt_hm(a["h"], a["m"]) + "  (AM/PM)", f"{a['vol']}%", "✔" if a["on"] else "✘"))

    def selected(self, key):
        sel = self.ui[key]["tree"].selection()
        if not sel:
            messagebox.showinfo("තෝරන්න", "මුලින් ලිස්ට් එකෙන් Alarm එකක් තෝරන්න.", parent=self)
            return None
        return int(sel[0])

    def changed(self, key):
        self.settings["groups"][key]["alarms"].sort(key=lambda a: (a["h"], a["m"]))
        self.refresh_tree(key)
        self.app.save()

    def edit_selected(self, key):
        i = self.selected(key)
        if i is not None:
            self.alarm_dialog(key, i)

    def delete_selected(self, key):
        i = self.selected(key)
        if i is not None and messagebox.askyesno("මකන්නද?", "මේ Alarm එක මකන්නද?", parent=self):
            del self.settings["groups"][key]["alarms"][i]
            self.changed(key)

    def toggle_selected(self, key):
        i = self.selected(key)
        if i is not None:
            a = self.settings["groups"][key]["alarms"][i]
            a["on"] = not a["on"]
            self.changed(key)
            self.ui[key]["tree"].selection_set(str(i))

    def test_selected(self, key):
        i = self.selected(key)
        if i is not None:
            self.app.play([("alarm", self.settings["groups"][key]["alarms"][i]["vol"])])

    def apply_all_volume(self, key):
        v = int(self.ui[key]["bulk"].get())
        for a in self.settings["groups"][key]["alarms"]:
            a["vol"] = v
        self.changed(key)

    def alarm_dialog(self, key, index=None):
        g = self.settings["groups"][key]
        cur = g["alarms"][index] if index is not None else {"h": 1, "m": 0, "vol": 80, "on": True}
        win = tk.Toplevel(self)
        win.title("Alarm එක")
        win.configure(bg=BG)
        win.transient(self)
        win.resizable(False, False)
        win.attributes("-topmost", bool(self.settings["topmost"]))
        hv, mv = tk.StringVar(value=str(cur["h"])), tk.StringVar(value=f"{cur['m']:02d}")
        vv = tk.IntVar(value=cur["vol"])

        frm = tk.Frame(win, bg=BG)
        frm.pack(padx=22, pady=16)
        mklabel(frm, "පැය (1-12):").grid(row=0, column=0, sticky="w", pady=6)
        tk.Spinbox(frm, from_=1, to=12, width=5, textvariable=hv, wrap=True, justify="center",
                   font=(NUM_FONT, 12)).grid(row=0, column=1, padx=8)
        mklabel(frm, "මිනිත්තු (0-59):").grid(row=1, column=0, sticky="w", pady=6)
        tk.Spinbox(frm, from_=0, to=59, width=5, textvariable=mv, wrap=True, justify="center",
                   format="%02.0f", font=(NUM_FONT, 12)).grid(row=1, column=1, padx=8)
        mklabel(frm, "Volume:").grid(row=2, column=0, sticky="w", pady=6)
        tk.Scale(frm, from_=0, to=100, orient="horizontal", variable=vv, length=200, bg=BG, fg=FG,
                 highlightthickness=0, troughcolor=PANEL).grid(row=2, column=1, padx=8)
        mklabel(frm, "මේ වෙලාව AM සහ PM දෙකේදීම නාද වෙනවා.", size=9, color="#a6adc8").grid(
            row=3, column=0, columnspan=2, pady=(6, 0))

        def do_save():
            try:
                h, m = int(hv.get()), int(mv.get())
                if not (1 <= h <= 12 and 0 <= m <= 59):
                    raise ValueError
            except ValueError:
                messagebox.showerror("වැරදියි", "පැය 1-12 අතර සහ මිනිත්තු 0-59 අතර අගයන් දෙන්න.", parent=win)
                return
            for j, a in enumerate(g["alarms"]):
                if j != index and a["h"] == h and a["m"] == m:
                    messagebox.showerror("දැනටමත් තියෙනවා", "මේ වෙලාව මේ කණ්ඩායමේ දැනටමත් තියෙනවා.", parent=win)
                    return
            new = {"h": h, "m": m, "vol": int(vv.get()), "on": cur["on"]}
            if index is None:
                g["alarms"].append(new)
            else:
                g["alarms"][index] = new
            self.changed(key)
            win.destroy()

        row = tk.Frame(win, bg=BG)
        row.pack(pady=(0, 16))
        mkbutton(row, "▶ අහන්න", lambda: self.app.play([("alarm", int(vv.get()))])).pack(side="left", padx=4)
        mkbutton(row, "සේව් කරන්න", do_save).pack(side="left", padx=4)
        mkbutton(row, "අවලංගු", win.destroy).pack(side="left", padx=4)
        win.grab_set()


# ---------------------------------------------------------------- Sessions සහ Killzones window එක
class SessionManager(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.s = app.settings
        self.title("Forex Sessions සහ Killzones")
        self.geometry("640x620")
        self.configure(bg=BG)
        self.attributes("-topmost", bool(self.s["topmost"]))

        mklabel(self, "Forex Sessions සහ ICT Killzones", size=13, color=ACCENT, bold=True).pack(pady=(12, 2))
        mklabel(self, "'වෙළඳපොළ වෙලාව' ඒ වෙළඳපොළේම වෙලාවෙන් (DST ස්වයංක්‍රීයයි). 'ඔබේ වෙලාව' මේ PC එකේ වෙලාවෙන්, අදට අනුව.",
                size=9, color="#a6adc8", wraplength=600).pack(padx=12)

        cols = (("n", "නම", 170), ("k", "වර්ගය", 70), ("m", "වෙළඳපොළ වෙලාව", 130), ("l", "ඔබේ වෙලාව", 170), ("o", "සක්‍රිය", 50))
        self.tree = ttk.Treeview(self, columns=[c[0] for c in cols], show="headings", height=9, selectmode="browse")
        for cid, text, w in cols:
            self.tree.heading(cid, text=text)
            self.tree.column(cid, width=w, anchor="center" if cid != "n" else "w")
        self.tree.pack(fill="x", padx=12, pady=10)

        btns = tk.Frame(self, bg=BG)
        btns.pack()
        for i, (text, cmd) in enumerate((("✏ වෙලාව වෙනස් කරන්න", self.edit), ("⏻ සක්‍රිය/අක්‍රිය", self.toggle),
                                         ("▶ Test (ශබ්දය + notification)", self.test), ("↺ Default වෙත", self.reset))):
            mkbutton(btns, text, cmd).grid(row=i // 2, column=i % 2, padx=4, pady=3, sticky="ew")

        for key, label, snd in (("session_vol", "Session ශබ්දයේ volume:", "session"),
                                ("kill_vol", "Killzone ශබ්දයේ volume:", "kill")):
            row = tk.Frame(self, bg=BG)
            row.pack(pady=(10, 0))
            mklabel(row, label).pack(side="left")
            sc = tk.Scale(row, from_=0, to=100, orient="horizontal", length=180, bg=BG, fg=FG,
                          highlightthickness=0, troughcolor=PANEL,
                          command=lambda v, k=key: self.s.__setitem__(k, int(float(v))))
            sc.set(self.s[key])
            sc.bind("<ButtonRelease-1>", lambda e: self.app.save())
            sc.pack(side="left", padx=6)
            mkbutton(row, "▶", lambda k=key, sn=snd: self.app.play([(sn, self.s[k])])).pack(side="left")

        tk.Checkbutton(self, text="Notification (පොඩි පණිවිඩය) පෙන්වන්න", variable=app.v_notify,
                       command=app.apply_notify, bg=BG, fg=FG, selectcolor=PANEL, activebackground=BG,
                       activeforeground=FG, font=(UI_FONT, 10)).pack(pady=14)
        mklabel(self, "Killzone වෙලාවන් ICT (Inner Circle Trader) ක්‍රමයේ New York වෙලාවෙන්. "
                "මූලාශ්‍ර අනුව සුළු වෙනස්කම් තියෙනවා, ඒ නිසා ඕන නම් වෙනස් කරන්න.",
                size=9, color="#a6adc8", wraplength=600).pack(padx=12)
        self.refresh()

    def span_texts(self, e):
        u = self.app.sync.utc()
        d = (u + timedelta(hours=tz_offset(e["tz"], u))).date()
        s, en = entry_span(e, d)
        sl, el = utc_to_pc_local(s), utc_to_pc_local(en)
        return f"{fmt12(sl)} – {fmt12(el)}" + (" (+1)" if el.date() > sl.date() else "")

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for i, e in enumerate(self.s["entries"]):
            self.tree.insert("", "end", iid=str(i), values=(
                e["name"], "Session" if e["kind"] == "session" else "Killzone",
                f"{e['start']}–{e['end']} ({TZ_LABEL[e['tz']]})", self.span_texts(e), "✔" if e["on"] else "✘"))

    def selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("තෝරන්න", "මුලින් ලිස්ට් එකෙන් එකක් තෝරන්න.", parent=self)
            return None
        return int(sel[0])

    def toggle(self):
        i = self.selected()
        if i is not None:
            self.s["entries"][i]["on"] = not self.s["entries"][i]["on"]
            self.app.save()
            self.refresh()
            self.tree.selection_set(str(i))

    def test(self):
        i = self.selected()
        if i is not None:
            self.app.test_entry(self.s["entries"][i])

    def reset(self):
        if messagebox.askyesno("Default වෙත", "Sessions සහ Killzones වෙලාවන් Default වෙත යළි සකසන්නද?", parent=self):
            self.s["entries"] = default_entries()
            self.app.save()
            self.refresh()

    def edit(self):
        i = self.selected()
        if i is None:
            return
        e = self.s["entries"][i]
        win = tk.Toplevel(self)
        win.title(e["name"])
        win.configure(bg=BG)
        win.transient(self)
        win.resizable(False, False)
        win.attributes("-topmost", bool(self.s["topmost"]))
        sv, ev = tk.StringVar(value=e["start"]), tk.StringVar(value=e["end"])
        frm = tk.Frame(win, bg=BG)
        frm.pack(padx=22, pady=16)
        mklabel(frm, f"{e['name']}  ({TZ_LABEL[e['tz']]} වෙලාවෙන්, 24 පැය HH:MM)", bold=True, color=ACCENT).grid(
            row=0, column=0, columnspan=2, pady=(0, 8))
        for r, (text, var) in enumerate((("ආරම්භය:", sv), ("අවසානය:", ev)), start=1):
            mklabel(frm, text).grid(row=r, column=0, sticky="w", pady=6)
            tk.Entry(frm, textvariable=var, width=8, justify="center", font=(NUM_FONT, 12)).grid(row=r, column=1, padx=8)
        mklabel(frm, "උදා: 08:00 සහ 17:00. රෑ 12 ට අවසන් නම් 00:00.", size=9, color="#a6adc8").grid(
            row=3, column=0, columnspan=2, pady=(6, 0))

        def do_save():
            try:
                a, b = parse_hm(sv.get()), parse_hm(ev.get())
            except Exception:
                messagebox.showerror("වැරදියි", "වෙලාව HH:MM ආකාරයෙන් දෙන්න (උදා: 08:00).", parent=win)
                return
            e["start"], e["end"] = f"{a[0]:02d}:{a[1]:02d}", f"{b[0]:02d}:{b[1]:02d}"
            self.app.save()
            self.refresh()
            win.destroy()

        row = tk.Frame(win, bg=BG)
        row.pack(pady=(0, 16))
        mkbutton(row, "සේව් කරන්න", do_save).pack(side="left", padx=4)
        mkbutton(row, "අවලංගු", win.destroy).pack(side="left", padx=4)
        win.grab_set()


# ---------------------------------------------------------------- ප්‍රධාන ඔරලෝසු window එක
class Tip(tk.Toplevel):
    """Mouse එක ඔරලෝසුව උඩට ගියාම ඔරලෝසුවට උඩින් පෙනෙන විනිවිද පෙනෙන ලියවිල්ල"""

    def __init__(self, root):
        super().__init__(root)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.92)
        self.configure(bg=KEY)
        try:
            self.attributes("-transparentcolor", KEY)
        except tk.TclError:
            pass
        f = tkfont.Font(family=NUM_FONT, size=-12, weight="bold")
        self.w, self.h = int(f.measure(COPYRIGHT)) + 8, 20
        c = tk.Canvas(self, width=self.w, height=self.h, highlightthickness=0, bd=0, bg=KEY)
        c.pack()
        for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):  # ලා පසුබිම් උඩත් පේන්න අඳුරු රාමුවක්
            c.create_text(self.w / 2 + dx, self.h / 2 + dy, text=COPYRIGHT, fill=OUTLINE, font=f)
        c.create_text(self.w / 2, self.h / 2, text=COPYRIGHT, fill="#f4f6ff", font=f)
        self.geometry(f"{self.w}x{self.h}")


def digital_h(d):
    return max(26, int(d * 0.30))


def window_size(s):
    m, d = s["mode"], s["d"]
    if m == "analog":
        return d, d
    if m == "digital":
        return s["dw"], s["dh"]
    return d, d + 4 + digital_h(d)  # Analog (රවුම) + යට පොඩි Digital කොටුව


def rrect(x0, y0, x1, y1, r):
    return [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1,
            x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]


class ClockApp:
    def __init__(self, root):
        self.root = root
        self.settings = load_settings()
        self.sync = TimeSync()
        self.sync.start()
        self.ringing_until = 0
        self.sound_until = 0
        self.alarm_win = None
        self.session_win = None
        self.toasts = []
        self.drag = None
        self.hover = False
        self.tip = None
        self.tip_job = None
        self.phase = 0
        self.last_text = ""
        self.last_sec = -1
        self.acx = self.acy = self.aR = None
        self.dig_text = None
        self.dig_shadows = []

        s = self.settings
        root.title("ඔරලෝසුව")
        root.overrideredirect(True)  # සීමාවන් නැති window එකක්
        root.configure(bg=KEY)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        w, h = window_size(s)
        x = s["x"] if s["x"] is not None else sw - w - 24
        y = s["y"] if s["y"] is not None else 24
        x = min(max(int(x), -w + 40), sw - 40)
        y = min(max(int(y), 0), sh - 30)
        root.geometry(f"{w}x{h}+{x}+{y}")
        root.attributes("-alpha", s["alpha"] / 100)
        root.attributes("-topmost", bool(s["topmost"]))
        try:
            root.attributes("-transparentcolor", KEY)  # KEY වර්ණය සම්පූර්ණයෙන්ම විනිවිද පෙනෙනවා
        except tk.TclError:
            pass

        self.font = tkfont.Font(family=NUM_FONT, size=-24, weight="bold")
        self.nfont = tkfont.Font(family=NUM_FONT, size=-12, weight="bold")
        self.canvas = tk.Canvas(root, highlightthickness=0, bd=0, bg=KEY)
        self.canvas.pack(fill="both", expand=True)

        self.v_top = tk.BooleanVar(value=bool(s["topmost"]))
        self.v_24 = tk.BooleanVar(value=bool(s["use24h"]))
        self.v_sec = tk.BooleanVar(value=bool(s["seconds"]))
        self.v_notify = tk.BooleanVar(value=bool(s["notify"]))
        self.v_bg = tk.BooleanVar(value=bool(s["bg"]))
        self.v_mode = tk.StringVar(value=s["mode"])
        self.v_alpha = tk.IntVar(value=s["alpha"])
        self.v_color = tk.StringVar(value=s["color"])

        st = ttk.Style()
        st.theme_use("clam")
        st.configure("TNotebook", background=BG, borderwidth=0)
        st.configure("TNotebook.Tab", background=PANEL, foreground=FG, padding=(14, 6), font=(UI_FONT, 10))
        st.map("TNotebook.Tab", background=[("selected", ACCENT)], foreground=[("selected", BG)])
        st.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG, rowheight=26,
                     font=(UI_FONT, 11), borderwidth=0)
        st.configure("Treeview.Heading", background=BG, foreground=ACCENT, font=(UI_FONT, 10, "bold"))
        st.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", BG)])

        c = self.canvas
        c.bind("<Configure>", self.on_configure)
        c.bind("<Enter>", self.on_enter)
        c.bind("<Leave>", self.on_leave)
        c.bind("<Motion>", self.on_motion)
        c.bind("<ButtonPress-1>", self.on_press)
        c.bind("<B1-Motion>", self.on_drag)
        c.bind("<ButtonRelease-1>", self.on_release)
        c.bind("<Button-3>", self.show_menu)
        c.bind("<MouseWheel>", self.on_wheel)

        root.update_idletasks()
        self.last_key = self.minute_key(self.sync.now())
        self.tick()
        root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ------------------------------------------------ පෙනුම ඇඳීම
    def sample_text(self):
        s = self.settings
        base = "00:00:00" if s["seconds"] else "00:00"
        return base if s["use24h"] else base + " AM"

    def on_configure(self, e):
        self.layout(e.width, e.height)
        self.place_toasts()
        self.place_tip()

    def relayout(self):
        self.layout(*window_size(self.settings))

    def layout(self, w, h):
        c, s = self.canvas, self.settings
        c.delete("static")
        c.delete("hands")
        self.acx = None
        self.dig_text = None
        self.dig_shadows = []
        col = TEXT_COLORS[s["color"]]
        D = 0
        if s["mode"] in ("analog", "both"):
            D = min(w, h) if s["mode"] == "analog" else w
            self.draw_analog(D, col)
        if s["mode"] in ("digital", "both"):
            self.draw_digital(0, 0 if s["mode"] == "digital" else D + 4, w, h, col)
        self.last_text = ""
        self.render(self.sync.now())
        if self.hover:
            self.show_grip()

    def draw_analog(self, D, col):
        c, s = self.canvas, self.settings
        cx = cy = D / 2
        R = D / 2 - 2
        self.acx, self.acy, self.aR = cx, cy, R
        ring = max(1, round(D / 70))
        if s["bg"]:
            c.create_oval(cx - R, cy - R, cx + R, cy + R, fill=FACE, outline=RING, width=ring, tags="static")
        else:  # විනිවිද පෙනෙන: ඉතා සියුම් අඳුරු තිත් (click කරන්න පුළුවන් වෙන්න)
            c.create_oval(cx - R, cy - R, cx + R, cy + R, fill="#000000", stipple="gray12", outline=RING,
                          width=ring, tags="static")
        for i in range(60):
            major = i % 5 == 0
            if not major and D < 110:
                continue
            a = math.radians(i * 6 - 90)
            r1, r2 = R * (0.86 if major else 0.93), R * 0.97
            c.create_line(cx + r1 * math.cos(a), cy + r1 * math.sin(a), cx + r2 * math.cos(a), cy + r2 * math.sin(a),
                          fill=col if major else MINOR, width=max(1, round(D / 80)) if major else 1, tags="static")
        if D >= 100:
            self.nfont.configure(size=-max(8, int(D * 0.085)))
            for n in (range(1, 13) if D >= 130 else (12, 3, 6, 9)):
                a = math.radians(n * 30 - 90)
                c.create_text(cx + R * 0.70 * math.cos(a), cy + R * 0.70 * math.sin(a), text=str(n), fill=col,
                              font=self.nfont, tags="static")

    def draw_digital(self, x0, y0, x1, y1, col):
        c, s = self.canvas, self.settings
        w, h = x1 - x0, y1 - y0
        pts = rrect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, min(h * 0.3, 12))
        if s["bg"]:
            c.create_polygon(pts, smooth=True, fill=FACE, outline=RING, tags="static")
        else:
            c.create_polygon(pts, smooth=True, fill="#000000", stipple="gray12", outline=RING, tags="static")
        sample = self.sample_text()
        px = max(7, min(int(h * 0.58), int(w * 0.88 / (len(sample) * 0.56))))
        while px > 6:
            self.font.configure(size=-px)
            if self.font.measure(sample) <= w * 0.9:
                break
            px -= 1
        cx, cy = x0 + w / 2, y0 + h / 2
        for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):  # අකුරු වටා අඳුරු සිහින් රාමුවක්
            self.dig_shadows.append(c.create_text(cx + dx, cy + dy, text="", fill=OUTLINE, font=self.font, tags="static"))
        self.dig_text = c.create_text(cx, cy, text="", fill=col, font=self.font, tags="static")

    def draw_hands(self, now):
        c, s = self.canvas, self.settings
        c.delete("hands")
        cx, cy, R = self.acx, self.acy, self.aR
        minute = now.minute + now.second / 60
        hour = now.hour % 12 + minute / 60
        col = RED if self.phase else TEXT_COLORS[s["color"]]
        specs = [(hour * 30, 0.50, max(3, R * 0.07), col), (minute * 6, 0.76, max(2, R * 0.05), col)]
        if s["seconds"]:
            specs.append((now.second * 6, 0.88, max(1, R * 0.022), SEC_COLOR))
        for ang, L, wd, color in specs:
            a = math.radians(ang - 90)
            x, y = cx + R * L * math.cos(a), cy + R * L * math.sin(a)
            c.create_line(cx, cy, x, y, width=wd + 2, fill=OUTLINE, capstyle="round", tags="hands")
            c.create_line(cx, cy, x, y, width=wd, fill=color, capstyle="round", tags="hands")
        r0 = max(3, R * 0.06)
        c.create_oval(cx - r0, cy - r0, cx + r0, cy + r0, fill=SEC_COLOR, outline=OUTLINE, tags="hands")

    def render(self, now):
        s = self.settings
        if self.dig_text:
            if s["use24h"]:
                text = now.strftime("%H:%M:%S" if s["seconds"] else "%H:%M")
            else:
                text = now.strftime("%I:%M:%S %p" if s["seconds"] else "%I:%M %p").lstrip("0")
            if text != self.last_text:
                self.last_text = text
                for item in self.dig_shadows + [self.dig_text]:
                    self.canvas.itemconfig(item, text=text)
            self.canvas.itemconfig(self.dig_text, fill=RED if self.phase else TEXT_COLORS[s["color"]])
        if self.acx is not None:
            self.draw_hands(now)

    def show_grip(self):
        self.hide_grip()
        if self.acx is None:
            return
        gx, gy, r = self.acx + self.aR * 0.7071, self.acy + self.aR * 0.7071, 5
        self.canvas.create_oval(gx - r, gy - r, gx + r, gy + r, fill=ACCENT, outline=OUTLINE, tags="grip")

    def hide_grip(self):
        self.canvas.delete("grip")

    def on_enter(self, e):
        self.hover = True
        self.show_grip()
        self.canvas.focus_set()
        if self.tip_job is None:
            self.tip_job = self.root.after(250, self.show_tip)  # පොඩි පමාවක් (ඉක්මනින් පාස් වෙද්දී නොපෙන්වන්න)

    def on_leave(self, e):
        self.hover = False
        self.hide_grip()
        self.cancel_tip()

    def show_tip(self):
        self.tip_job = None
        if not self.hover:
            return
        if self.tip is None or not self.tip.winfo_exists():
            self.tip = Tip(self.root)
        self.place_tip()

    def cancel_tip(self):
        if self.tip_job is not None:
            self.root.after_cancel(self.tip_job)
            self.tip_job = None
        if self.tip is not None and self.tip.winfo_exists():
            self.tip.destroy()
        self.tip = None

    def place_tip(self):
        t = self.tip
        if t is None or not t.winfo_exists():
            return
        r = self.root
        sw = r.winfo_screenwidth()
        x = min(max(r.winfo_x() + r.winfo_width() // 2 - t.w // 2, 0), sw - t.w)
        y = r.winfo_y() - t.h - 4  # ඔරලෝසුවට උඩින්; තිරයේ උඩම නම් පහළින්
        if y < 0:
            y = r.winfo_y() + r.winfo_height() + 4
        t.geometry(f"{t.w}x{t.h}+{x}+{y}")

    # ------------------------------------------------ Drag, resize
    def edges(self, x, y):
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        m = max(3, min(6, min(w, h) // 5))
        return (x < m, x >= w - m, y < m, y >= h - m)

    def on_motion(self, e):
        cur = ""
        if "grip" in self.canvas.gettags("current"):
            cur = "size_nw_se"
        elif self.settings["mode"] == "digital":
            l, r, t, b = self.edges(e.x, e.y)
            if (l and t) or (r and b):
                cur = "size_nw_se"
            elif (r and t) or (l and b):
                cur = "size_ne_sw"
            elif l or r:
                cur = "sb_h_double_arrow"
            elif t or b:
                cur = "sb_v_double_arrow"
        self.canvas.config(cursor=cur)

    def on_press(self, e):
        r = self.root
        edges = self.edges(e.x, e.y) if self.settings["mode"] == "digital" else (False,) * 4
        if "grip" in self.canvas.gettags("current"):
            kind = "grip"
        elif any(edges):
            kind = "edge"
        else:
            kind = "move"
        self.drag = {"mx": e.x_root, "my": e.y_root, "x": r.winfo_x(), "y": r.winfo_y(),
                     "w": r.winfo_width(), "h": r.winfo_height(), "edges": edges, "kind": kind, "moved": False}

    def on_drag(self, e):
        d = self.drag
        if not d:
            return
        dx, dy = e.x_root - d["mx"], e.y_root - d["my"]
        if abs(dx) > 3 or abs(dy) > 3:
            d["moved"] = True
        if not d["moved"]:
            return
        if d["kind"] == "move":
            self.root.geometry(f"+{d['x'] + dx}+{d['y'] + dy}")
            self.place_toasts()
            self.place_tip()
        elif d["kind"] == "grip":
            D = int((e.x_root - d["x"] + e.y_root - d["y"]) / 2 / 0.8536)
            D = max(MIN_D, min(MAX_D, D))
            d["D"] = D
            w, h = window_size(dict(self.settings, d=D))
            self.root.geometry(f"{w}x{h}+{d['x']}+{d['y']}")
        else:
            l, r, t, b = d["edges"]
            nx, ny, nw, nh = d["x"], d["y"], d["w"], d["h"]
            if r:
                nw = max(MIN_DW, d["w"] + dx)
            if b:
                nh = max(MIN_DH, d["h"] + dy)
            if l:
                nw = max(MIN_DW, d["w"] - dx)
                nx = d["x"] + d["w"] - nw
            if t:
                nh = max(MIN_DH, d["h"] - dy)
                ny = d["y"] + d["h"] - nh
            self.root.geometry(f"{nw}x{nh}+{nx}+{ny}")

    def on_release(self, e):
        d, self.drag = self.drag, None
        if not d:
            return
        s, r = self.settings, self.root
        if d["moved"]:
            if d["kind"] == "grip":
                s["d"] = d.get("D", s["d"])
            elif d["kind"] == "edge":
                s["dw"], s["dh"] = r.winfo_width(), r.winfo_height()
            s["x"], s["y"] = r.winfo_x(), r.winfo_y()
            self.save()
        elif self.ringing_until or time.time() < self.sound_until:
            self.stop_alarm()  # ක්ලික් කළාම ශබ්දය නවතිනවා

    def on_wheel(self, e):
        step = 1 if e.delta > 0 else -1
        f, s = 1.08 ** step, self.settings
        if s["mode"] == "digital":
            s["dw"] = max(MIN_DW, int(s["dw"] * f))
            s["dh"] = max(MIN_DH, int(s["dh"] * f))
        else:
            nd = int(round(s["d"] * f))
            s["d"] = max(MIN_D, min(MAX_D, nd if nd != s["d"] else s["d"] + step))
        self.apply_size()
        self.save()

    def apply_size(self):
        w, h = window_size(self.settings)
        self.root.geometry(f"{w}x{h}+{self.root.winfo_x()}+{self.root.winfo_y()}")
        self.root.update_idletasks()

    def remember_geometry(self):
        self.settings["x"], self.settings["y"] = self.root.winfo_x(), self.root.winfo_y()
        self.save()

    # ------------------------------------------------ Right-click menu
    def next_alarm_text(self, now):
        cur = now.hour * 60 + now.minute
        best = None
        for g in self.settings["groups"].values():
            for a in g["alarms"]:
                if not a["on"]:
                    continue
                base = (a["h"] % 12) * 60 + a["m"]
                for cand in (base, base + 720):
                    d = (cand - cur) % 1440 or 1440
                    if best is None or d < best[0]:
                        best = (d, a)
        if best is None:
            return "සක්‍රිය Alarm කිසිවක් නැහැ"
        d, a = best
        h, m = divmod(d, 60)
        when = f"{h} පැය {m} මිනිත්තුවකින්" if h else f"මිනිත්තු {m}කින්"
        return f"ඊළඟ Alarm: {fmt_hm(a['h'], a['m'])} ({when})"

    def next_event_text(self):
        u = self.sync.utc()
        ev = next_event(self.settings["entries"], u)
        if not ev:
            return "ඊළඟ Session/Killzone: නැහැ"
        d = int((ev[0] - u).total_seconds() // 60)
        h, m = divmod(d, 60)
        when = f"{h} පැය {m} මිනිත්තුවකින්" if h else f"මිනිත්තු {m}කින්"
        return f"ඊළඟ: {ev[1]} {ev[2]} ({when})"

    def show_menu(self, e):
        self.cancel_tip()
        f = (UI_FONT, 10)
        m = tk.Menu(self.root, tearoff=0, font=f)
        m.add_command(label=self.next_alarm_text(self.sync.now()), state="disabled")
        m.add_command(label=self.next_event_text(), state="disabled")
        m.add_command(label=self.sync.status, state="disabled")
        m.add_separator()
        m.add_command(label="🔇 ශබ්දය නවත්වන්න", command=self.stop_alarm,
                      state="normal" if (self.ringing_until or time.time() < self.sound_until) else "disabled")
        m.add_command(label="🔔 Alarm සැකසුම්...", command=self.open_alarms)
        m.add_command(label="📈 Sessions සහ Killzones...", command=self.open_sessions)
        m.add_command(label="🔄 දැන්ම Internet වෙලාවට sync කරන්න", command=lambda: self.sync.wake.set())
        m.add_separator()
        sm = tk.Menu(m, tearoff=0, font=f)
        for val, label in (("analog", "Analog විතරක්"), ("digital", "Digital විතරක්"), ("both", "Analog + Digital දෙකම")):
            sm.add_radiobutton(label=label, variable=self.v_mode, value=val, command=self.apply_mode)
        m.add_cascade(label="🕒 පෙනුම (Analog / Digital)", menu=sm)
        m.add_checkbutton(label="🔲 පසුබිම (රවුම / කොටුව) පෙන්වන්න", variable=self.v_bg, command=self.apply_bg)
        sz = tk.Menu(m, tearoff=0, font=f)
        for label, d in SIZE_PRESETS:
            sz.add_command(label=label, command=lambda d=d: self.set_preset(d))
        m.add_cascade(label="📏 ප්‍රමාණය (Scroll කරලත් පුළුවන්)", menu=sz)
        m.add_checkbutton(label="📌 හැමවිටම උඩින් තබන්න (Always on top)", variable=self.v_top,
                          command=self.apply_topmost)
        m.add_separator()
        m.add_checkbutton(label="💬 Session/Killzone notifications", variable=self.v_notify, command=self.apply_notify)
        m.add_checkbutton(label="24 පැය ක්‍රමය", variable=self.v_24, command=self.apply_format)
        m.add_checkbutton(label="තත්පර පෙන්වන්න", variable=self.v_sec, command=self.apply_format)
        sub = tk.Menu(m, tearoff=0, font=f)
        for p in ALPHAS:
            sub.add_radiobutton(label=f"{p}%", variable=self.v_alpha, value=p, command=self.apply_alpha)
        m.add_cascade(label="🪟 විනිවිදභාවය (Transparency)", menu=sub)
        sub2 = tk.Menu(m, tearoff=0, font=f)
        for name in TEXT_COLORS:
            sub2.add_radiobutton(label=name, variable=self.v_color, value=name, command=self.apply_color)
        m.add_cascade(label="🎨 වර්ණය", menu=sub2)
        m.add_separator()
        m.add_command(label="✖ වසන්න", command=self.on_close)
        try:
            m.tk_popup(e.x_root, e.y_root)
        finally:
            m.grab_release()

    def apply_mode(self):
        self.settings["mode"] = self.v_mode.get()
        self.apply_size()
        self.relayout()
        self.save()

    def apply_bg(self):
        self.settings["bg"] = bool(self.v_bg.get())
        self.relayout()
        self.save()

    def set_preset(self, d):
        s = self.settings
        s["d"], s["dw"], s["dh"] = d, int(d * 1.15), max(MIN_DH, int(d * 0.34))
        self.apply_size()
        self.relayout()
        self.save()

    def apply_topmost(self):
        self.settings["topmost"] = bool(self.v_top.get())
        self.root.attributes("-topmost", self.settings["topmost"])
        self.save()

    def apply_notify(self):
        self.settings["notify"] = bool(self.v_notify.get())
        self.save()

    def apply_format(self):
        self.settings["use24h"] = bool(self.v_24.get())
        self.settings["seconds"] = bool(self.v_sec.get())
        self.relayout()
        self.save()

    def apply_alpha(self):
        self.settings["alpha"] = int(self.v_alpha.get())
        self.root.attributes("-alpha", self.settings["alpha"] / 100)
        self.save()

    def apply_color(self):
        self.settings["color"] = self.v_color.get()
        self.relayout()
        self.save()

    def open_alarms(self):
        if self.alarm_win is not None and self.alarm_win.winfo_exists():
            self.alarm_win.lift()
            return
        self.alarm_win = AlarmManager(self)

    def open_sessions(self):
        if self.session_win is not None and self.session_win.winfo_exists():
            self.session_win.lift()
            return
        self.session_win = SessionManager(self)

    # ------------------------------------------------ ශබ්ද සහ notifications
    def play(self, items):
        dur = play_sequence(self.root, items)
        self.sound_until = time.time() + dur

    def notify(self, name, status, kind):
        if not self.settings["notify"]:
            return
        self.toasts.append(Toast(self, name, status, kind))
        self.place_toasts()

    def place_toasts(self):
        if not self.toasts:
            return
        r = self.root
        sw, sh = r.winfo_screenwidth(), r.winfo_screenheight()
        mx, my, mw, mh = r.winfo_x(), r.winfo_y(), r.winfo_width(), r.winfo_height()
        total = sum(t.h + 6 for t in self.toasts)
        down = my + mh + 8 + total <= sh - 10
        y = my + mh + 8 if down else my - 8
        for t in self.toasts:
            x = min(max(mx + mw - t.w, 0), sw - t.w)
            if down:
                ty, y = y, y + t.h + 6
            else:
                y -= t.h
                ty, y = y, y - 6
            t.geometry(f"{t.w}x{t.h}+{x}+{ty}")

    def test_entry(self, e):
        key = "session" if e["kind"] == "session" else "kill"
        self.notify(e["name"], "Open", e["kind"])
        self.play([(key, self.settings[key + "_vol"])])

    # ------------------------------------------------ වෙලාව, Alarm සහ Session events
    @staticmethod
    def minute_key(now):
        return (now.year, now.month, now.day, now.hour, now.minute)

    def tick(self):
        now = self.sync.now()
        phase = 0
        if self.ringing_until:
            if time.time() > self.ringing_until:
                self.stop_alarm()
            else:  # Alarm එක නාද වෙද්දී රතු/සාමාන්‍ය ලෙස දැල්වෙනවා
                phase = int(time.time() * 2) % 2
        changed = phase != self.phase
        self.phase = phase
        if changed or now.second != self.last_sec:
            self.last_sec = now.second
            self.render(now)

        key = self.minute_key(now)
        if key != self.last_key:
            self.last_key = key
            self.on_new_minute(now)
        self.root.after(100, self.tick)

    def on_new_minute(self, now):
        s = self.settings
        seq = []
        h12 = now.hour % 12 or 12
        for g in s["groups"].values():
            hit = next((a for a in g["alarms"] if a["on"] and a["h"] == h12 and a["m"] == now.minute), None)
            if hit:
                seq.append(("alarm", hit["vol"]))
                self.ringing_until = time.time() + 30
                break
        events = due_events(s["entries"], self.sync.utc())
        if any(e["kind"] == "session" for e, _ in events):
            seq.append(("session", s["session_vol"]))
        if any(e["kind"] == "kill" for e, _ in events):
            seq.append(("kill", s["kill_vol"]))
        for e, what in events:
            self.notify(e["name"], "Open" if what == "open" else "Closed", e["kind"])
        if seq:
            self.play(seq)

    def stop_alarm(self):
        stop_sound()
        self.ringing_until = 0
        self.sound_until = 0
        self.phase = 0
        self.render(self.sync.now())

    # ------------------------------------------------ සේව් / වසා දැමීම
    def save(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print("Settings සේව් කළ නොහැකි විය:", e)

    def on_close(self):
        self.remember_geometry()
        stop_sound()
        self.root.destroy()


def main():
    root = tk.Tk()
    ClockApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
