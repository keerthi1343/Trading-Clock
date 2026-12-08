"""
Forex Clock By Keerthi  (Windows 11)  -  Version 1.0.0
Created by Keerthi Dissanayake (keerthi1343@yahoo.com)

Analog / Digital clock, alarms (A/B/C groups + repeating interval), Forex sessions and ICT killzones
with live countdown, country based time zone (automatic DST), system tray, start with Windows,
multi-language UI, About and EULA windows.
"""
import base64
import io
import json
import math
import os
import queue
import random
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
try:
    import winreg
except ImportError:
    winreg = None
try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None
try:
    from PIL import Image, ImageDraw, ImageFont
except Exception:
    Image = ImageDraw = ImageFont = None
TRAY_ERR = ""
try:
    import pystray
except Exception as _e:
    pystray = None
    TRAY_ERR = repr(_e)

# ---------------------------------------------------------------- App info and paths
APP_NAME = "Forex Clock By Keerthi"
VERSION = "1.0.0"
COPYRIGHT = "2026 Keerthi. All rights reserved"
BASE = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))


def _data_dir():
    root = os.environ.get("APPDATA")
    d = os.path.join(root, APP_NAME) if root else BASE
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        d = BASE
    return d


DATA_DIR = _data_dir()  # settings are kept here (Program Files is read-only for normal users)
LOG_FILE = os.path.join(DATA_DIR, "app.log")
STATUS = {"tray": "not started"}


def log(msg):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + str(msg) + "\n")
    except Exception:
        pass


def resource_path(name):
    return os.path.join(getattr(sys, "_MEIPASS", BASE), name)


SETTINGS_FILE = os.path.join(DATA_DIR, "clock_settings.json")
TEMP_WAV = os.path.join(tempfile.gettempdir(), "forex_clock_alarm.wav")
RATE = 22050
NTP_SERVERS = ["time.windows.com", "pool.ntp.org", "time.google.com"]
SYNC_EVERY = 15 * 60
TOAST_SECONDS = 7
SNAP = 16  # screen edge magnet distance (px)

BG, FG, ACCENT, PANEL, RED = "#1e1e2e", "#cdd6f4", "#89b4fa", "#313244", "#f38ba8"
NUM_FONT = "Segoe UI"
GLASS_TOP1, GLASS_TOP2 = "#5a6592", "#3f4970"
GLASS_BOT1, GLASS_BOT2 = "#2b3252", "#1b2036"
GLASS_HILITE, GLASS_BORDER = "#a9b4e0", "#7b86b8"
KEY = "#010101"
FACE, OUTLINE, RING, MINOR, SEC_COLOR = "#1c2133", "#0a0d18", "#7b86b8", "#6c7086", "#ff6b6b"
TEXT_COLORS = {"white": "#f4f6ff", "blue": "#8fd3ff", "gold": "#ffd479", "green": "#9cf5c0", "pink": "#ffa8cf"}
OLD_COLORS = {"සුදු": "white", "නිල්": "blue", "රන්": "gold", "කොළ": "green", "රෝස": "pink"}
ALPHAS = (40, 55, 70, 85, 100)
SIZE_PRESETS = (("sz_s", 100), ("sz_m", 130), ("sz_l", 190), ("sz_xl", 260))
MIN_D, MAX_D, MIN_DW, MIN_DH = 70, 700, 60, 24
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

# ---------------------------------------------------------------- Translations
EN = {
    "next_alarm": "Next alarm: {t} ({when})", "no_alarm": "No active alarms",
    "next_event": "Next: {name} {what} ({when})", "no_event": "Next session/killzone: none",
    "in_hm": "in {h}h {m}m", "in_m": "in {m} min",
    "sync_busy": "Syncing with internet time...", "sync_ok": "Synced with internet time (offset {off:+.2f}s)",
    "sync_fail": "Internet time unavailable (using PC clock)",
    "stop_sound": "Stop sound", "m_alarms": "Alarm settings...", "m_sessions": "Sessions & Killzones...",
    "m_settings": "Settings...", "m_sync": "Sync with internet time now",
    "m_view": "View (Analog / Digital)", "v_analog": "Analog only", "v_digital": "Digital only",
    "v_both": "Analog + Digital", "m_bg": "Show background (circle / box)",
    "m_size": "Size (mouse wheel works too)", "sz_s": "Small", "sz_m": "Medium", "sz_l": "Large",
    "sz_xl": "Extra large", "m_top": "Always on top", "m_opacity": "Opacity", "m_color": "Colour",
    "c_white": "White", "c_blue": "Blue", "c_gold": "Gold", "c_green": "Green", "c_pink": "Pink",
    "m_24h": "24-hour format", "m_sec": "Show seconds", "m_about": "About", "m_eula": "License agreement (EULA)",
    "m_close": "Close", "tray_toggle": "Show / hide clock",
    "aw_title": "Alarm settings", "tab_g": "Group {k}", "tab_interval": "Repeating",
    "grp_A": "Group A: 1:30 • 5:30 • 9:30",
    "grp_B": "Group B: 2:30 • 3:30 • 4:30 • 6:30 • 7:30 • 8:30 • 10:30 • 11:30 • 12:30",
    "grp_C": "Group C: every full hour (1:00 to 12:00)", "alarm_sound_note": "Sound: soft bell (all alarms)",
    "col_time": "Time", "col_vol": "Volume", "col_on": "On", "b_add": "Add", "b_edit": "Edit", "b_del": "Delete",
    "b_toggle": "On / Off", "b_play": "Play sound", "b_apply": "Apply", "b_save": "Save", "b_cancel": "Cancel",
    "all_vol": "Volume for all alarms:", "pick_first": "Select an item from the list first.", "pick_title": "Select",
    "confirm_del": "Delete this alarm?", "confirm_title": "Delete?", "dlg_title": "Alarm",
    "dlg_hour": "Hour (1-12):", "dlg_min": "Minute (0-59):", "dlg_vol": "Volume:",
    "dlg_note": "Rings at both AM and PM.", "err_title": "Invalid", "err_range": "Hour must be 1-12 and minute 0-59.",
    "err_dup": "This time already exists in this group.", "ampm": "(AM/PM)",
    "iv_title": "Repeating alarm", "iv_enable": "Ring every N minutes", "iv_every": "Every", "iv_minutes": "minutes",
    "iv_quick": "Quick choice:", "iv_vol": "Volume:", "b_test": "Test",
    "iv_note": "Rings at exact multiples of N minutes counted from midnight (5 = :00, :05, :10 ...). "
               "Use 30 for M30 and 60 for H1 candle closes.",
    "sw_title": "Forex Sessions & ICT Killzones",
    "sw_note": "Market time uses each market's own clock (DST is automatic). 'Your time' uses: {zone}.",
    "col_name": "Name", "col_type": "Type", "col_market": "Market time", "col_your": "Your time",
    "col_status": "Status", "type_session": "Session", "type_kill": "Killzone",
    "b_edit_time": "Edit times", "b_test2": "Test (sound + notification)", "b_reset": "Reset to defaults",
    "reset_title": "Reset", "reset_q": "Reset all session and killzone times to defaults?",
    "vol_session": "Session sound volume:", "vol_kill": "Killzone sound volume:",
    "cb_notify": "Show notifications", "cb_countdown": "Live countdown",
    "sw_footer": "Killzones follow the ICT convention in New York time. Sources differ slightly, so edit if you prefer other times.",
    "st_open": "Open - closes in {t}", "st_closed": "Closed - opens in {t}", "st_open_plain": "Open now",
    "st_closed_plain": "Closed", "dst_line": "Auto DST - New York: {ny} • London: {ldn} • Sydney: {syd}",
    "dst_on": "DST on", "dst_off": "DST off",
    "edit_hint": "{name} ({tz} clock, 24-hour HH:MM). Use 00:00 for midnight.", "err_hm": "Enter time as HH:MM (e.g. 08:00).",
    "start": "Start:", "end": "End:",
    "set_title": "Settings", "s_lang": "Language", "s_country": "Country / time zone",
    "s_pick": "Choose country...", "s_auto": "Use this PC's time zone", "s_current": "Clock time zone: {z}",
    "s_pc_tz": "This PC's time zone (automatic)", "s_startup": "Start with Windows",
    "s_alarms_on": "Enable all alarms", "s_notify_on": "Enable session / killzone notifications",
    "s_sess_sound": "Enable session / killzone sounds", "s_countdown": "Show live countdown in the Sessions window",
    "s_note_tz": "Clock, alarms, sessions and killzones follow the selected country's time zone (DST is automatic).",
    "s_nodata": "Time zone data not found, so this PC's time zone is used.",
    "s_startup_err": "Could not change the startup setting.", "b_close": "Close",
    "cp_title": "Choose country", "cp_search": "Search:", "b_select": "Select",
}

SI = {
    "next_alarm": "ඊළඟ Alarm: {t} ({when})", "no_alarm": "සක්‍රිය Alarm කිසිවක් නැහැ",
    "next_event": "ඊළඟ: {name} {what} ({when})", "no_event": "ඊළඟ Session/Killzone: නැහැ",
    "in_hm": "පැය {h} මිනිත්තු {m}කින්", "in_m": "මිනිත්තු {m}කින්",
    "sync_busy": "Internet වෙලාව සමග sync වෙමින්...", "sync_ok": "Internet වෙලාවට sync වුණා (වෙනස {off:+.2f}s)",
    "sync_fail": "Internet වෙලාව ගන්න බැරි වුණා (PC වෙලාව පාවිච්චි කරනවා)",
    "stop_sound": "ශබ්දය නවත්වන්න", "m_alarms": "Alarm සැකසුම්...", "m_sessions": "Sessions සහ Killzones...",
    "m_settings": "සැකසුම් (Settings)...", "m_sync": "දැන්ම Internet වෙලාවට sync කරන්න",
    "m_view": "පෙනුම (Analog / Digital)", "v_analog": "Analog විතරක්", "v_digital": "Digital විතරක්",
    "v_both": "Analog + Digital දෙකම", "m_bg": "පසුබිම (රවුම / කොටුව) පෙන්වන්න",
    "m_size": "ප්‍රමාණය (Scroll කරලත් පුළුවන්)", "sz_s": "පොඩි", "sz_m": "මධ්‍යම", "sz_l": "ලොකු",
    "sz_xl": "ඉතා ලොකු", "m_top": "හැමවිටම උඩින් තබන්න (Always on top)", "m_opacity": "විනිවිදභාවය",
    "m_color": "වර්ණය", "c_white": "සුදු", "c_blue": "නිල්", "c_gold": "රන්", "c_green": "කොළ", "c_pink": "රෝස",
    "m_24h": "24 පැය ක්‍රමය", "m_sec": "තත්පර පෙන්වන්න", "m_about": "මෙම ඇප් එක ගැන (About)",
    "m_eula": "බලපත්‍ර ගිවිසුම (EULA)", "m_close": "වසන්න", "tray_toggle": "ඔරලෝසුව පෙන්වන්න / සඟවන්න",
    "aw_title": "Alarm සැකසුම්", "tab_g": "කණ්ඩායම {k}", "tab_interval": "නැවත නැවත",
    "grp_A": "කණ්ඩායම A: 1:30 • 5:30 • 9:30",
    "grp_B": "කණ්ඩායම B: 2:30 • 3:30 • 4:30 • 6:30 • 7:30 • 8:30 • 10:30 • 11:30 • 12:30",
    "grp_C": "කණ්ඩායම C: පැය ගණන් (1:00 සිට 12:00 දක්වා)", "alarm_sound_note": "ශබ්දය: මෘදු සීනුව (සියලුම Alarm වලට)",
    "col_time": "වෙලාව", "col_vol": "Volume", "col_on": "සක්‍රිය", "b_add": "එකතු කරන්න", "b_edit": "වෙනස් කරන්න",
    "b_del": "මකන්න", "b_toggle": "සක්‍රිය/අක්‍රිය", "b_play": "ශබ්දය අහන්න", "b_apply": "යොදන්න",
    "b_save": "සේව් කරන්න", "b_cancel": "අවලංගු", "all_vol": "සියලුම Alarm වල volume:",
    "pick_first": "මුලින් ලිස්ට් එකෙන් එකක් තෝරන්න.", "pick_title": "තෝරන්න", "confirm_del": "මේ Alarm එක මකන්නද?",
    "confirm_title": "මකන්නද?", "dlg_title": "Alarm එක", "dlg_hour": "පැය (1-12):", "dlg_min": "මිනිත්තු (0-59):",
    "dlg_vol": "Volume:", "dlg_note": "මේ වෙලාව AM සහ PM දෙකේදීම නාද වෙනවා.", "err_title": "වැරදියි",
    "err_range": "පැය 1-12 අතර සහ මිනිත්තු 0-59 අතර අගයන් දෙන්න.", "err_dup": "මේ වෙලාව මේ කණ්ඩායමේ දැනටමත් තියෙනවා.",
    "iv_title": "නැවත නැවත නාද වන Alarm", "iv_enable": "විනාඩි N කට වරක් නාද කරන්න", "iv_every": "සෑම", "iv_minutes": "මිනිත්තුවකට වරක්",
    "iv_quick": "ඉක්මන් තේරීම:", "iv_vol": "Volume:", "b_test": "Test",
    "iv_note": "මධ්‍යම රාත්‍රියේ සිට ගණන් කර, N මිනිත්තුවල ගුණාකාර වෙලාවට නාද වෙනවා (5 = :00, :05, :10 ...). M30 සඳහා 30, H1 සඳහා 60 තෝරන්න.",
    "sw_title": "Forex Sessions සහ ICT Killzones",
    "sw_note": "'වෙළඳපොළ වෙලාව' ඒ වෙළඳපොළේම වෙලාවෙන් (DST ස්වයංක්‍රීයයි). 'ඔබේ වෙලාව' පාවිච්චි කරන්නේ: {zone}.",
    "col_name": "නම", "col_type": "වර්ගය", "col_market": "වෙළඳපොළ වෙලාව", "col_your": "ඔබේ වෙලාව", "col_status": "තත්වය",
    "type_session": "Session", "type_kill": "Killzone", "b_edit_time": "වෙලාව වෙනස් කරන්න",
    "b_test2": "Test (ශබ්දය + notification)", "b_reset": "Default වෙත", "reset_title": "Default වෙත",
    "reset_q": "Sessions සහ Killzones වෙලාවන් Default වෙත යළි සකසන්නද?", "vol_session": "Session ශබ්දයේ volume:",
    "vol_kill": "Killzone ශබ්දයේ volume:", "cb_notify": "Notification පෙන්වන්න", "cb_countdown": "සජීවී countdown",
    "sw_footer": "Killzone වෙලාවන් ICT ක්‍රමයේ New York වෙලාවෙන්. මූලාශ්‍ර අනුව සුළු වෙනස්කම් තියෙනවා, ඕන නම් වෙනස් කරන්න.",
    "st_open": "විවෘතයි - වැහෙන්නේ {t}කින්", "st_closed": "වසා ඇත - විවෘත වෙන්නේ {t}කින්", "st_open_plain": "දැන් විවෘතයි",
    "st_closed_plain": "වසා ඇත", "dst_line": "ස්වයංක්‍රීය DST - New York: {ny} • London: {ldn} • Sydney: {syd}",
    "dst_on": "DST ඇත", "dst_off": "DST නැත", "edit_hint": "{name} ({tz} වෙලාවෙන්, පැය 24 HH:MM). රෑ 12 ට 00:00 දෙන්න.",
    "err_hm": "වෙලාව HH:MM ආකාරයෙන් දෙන්න (උදා: 08:00).", "start": "ආරම්භය:", "end": "අවසානය:",
    "set_title": "සැකසුම්", "s_lang": "භාෂාව", "s_country": "රට / වෙලා කලාපය", "s_pick": "රට තෝරන්න...",
    "s_auto": "මේ PC එකේ වෙලා කලාපය පාවිච්චි කරන්න", "s_current": "ඔරලෝසුවේ වෙලා කලාපය: {z}",
    "s_pc_tz": "මේ PC එකේ වෙලා කලාපය (ස්වයංක්‍රීය)", "s_startup": "Windows පටන් ගද්දිම ඇරෙන්න",
    "s_alarms_on": "සියලුම Alarm සක්‍රිය කරන්න", "s_notify_on": "Session / Killzone notifications සක්‍රිය කරන්න",
    "s_sess_sound": "Session / Killzone ශබ්ද සක්‍රිය කරන්න", "s_countdown": "Sessions window එකේ සජීවී countdown පෙන්වන්න",
    "s_note_tz": "ඔරලෝසුව, Alarm, Sessions සහ Killzones තෝරපු රටේ වෙලා කලාපයට ස්වයංක්‍රීයව ගැලපෙනවා (DST ඇතුළුව).",
    "s_nodata": "වෙලා කලාප දත්ත හමු වුණේ නැහැ, ඒ නිසා මේ PC එකේ වෙලා කලාපය පාවිච්චි කරනවා.",
    "s_startup_err": "Startup සැකසුම වෙනස් කරන්න බැරි වුණා.", "b_close": "වසන්න", "cp_title": "රට තෝරන්න",
    "cp_search": "සොයන්න:", "b_select": "තෝරන්න",
}

TA = {
    "next_alarm": "அடுத்த அலாரம்: {t} ({when})", "no_alarm": "செயலில் உள்ள அலாரங்கள் இல்லை",
    "next_event": "அடுத்தது: {name} {what} ({when})", "no_event": "அடுத்த செஷன்/கில்சோன்: இல்லை",
    "in_hm": "{h} ம {m} நி இல்", "in_m": "{m} நிமிடத்தில்", "sync_busy": "இணைய நேரத்துடன் ஒத்திசைக்கிறது...",
    "sync_ok": "இணைய நேரத்துடன் ஒத்திசைந்தது (வேறுபாடு {off:+.2f}s)", "sync_fail": "இணைய நேரம் கிடைக்கவில்லை (PC கடிகாரம்)",
    "stop_sound": "ஒலியை நிறுத்து", "m_alarms": "அலாரம் அமைப்புகள்...", "m_sessions": "செஷன்கள் & கில்சோன்கள்...",
    "m_settings": "அமைப்புகள்...", "m_sync": "இப்போது இணைய நேரத்துடன் ஒத்திசை", "m_view": "தோற்றம் (அனலாக் / டிஜிட்டல்)",
    "v_analog": "அனலாக் மட்டும்", "v_digital": "டிஜிட்டல் மட்டும்", "v_both": "அனலாக் + டிஜிட்டல்",
    "m_bg": "பின்னணி காட்டு (வட்டம் / பெட்டி)", "m_size": "அளவு (மவுஸ் வீலும் வேலை செய்யும்)", "sz_s": "சிறியது",
    "sz_m": "நடுத்தரம்", "sz_l": "பெரியது", "sz_xl": "மிகப் பெரியது", "m_top": "எப்போதும் மேலே", "m_opacity": "ஒளிபுகுதன்மை",
    "m_color": "நிறம்", "c_white": "வெள்ளை", "c_blue": "நீலம்", "c_gold": "தங்கம்", "c_green": "பச்சை", "c_pink": "இளஞ்சிவப்பு",
    "m_24h": "24 மணி நேர வடிவம்", "m_sec": "விநாடிகளைக் காட்டு", "m_about": "இந்த செயலி பற்றி", "m_eula": "உரிம ஒப்பந்தம் (EULA)",
    "m_close": "மூடு", "tray_toggle": "கடிகாரத்தைக் காட்டு / மறை", "aw_title": "அலாரம் அமைப்புகள்", "tab_g": "குழு {k}",
    "tab_interval": "மீண்டும் மீண்டும்", "alarm_sound_note": "ஒலி: மென்மையான மணி (அனைத்து அலாரங்களுக்கும்)",
    "grp_C": "குழு C: ஒவ்வொரு மணி நேரமும் (1:00 முதல் 12:00 வரை)", "grp_A": "குழு A: 1:30 • 5:30 • 9:30",
    "grp_B": "குழு B: 2:30 • 3:30 • 4:30 • 6:30 • 7:30 • 8:30 • 10:30 • 11:30 • 12:30",
    "col_time": "நேரம்", "col_vol": "ஒலி அளவு", "col_on": "இயக்கம்", "b_add": "சேர்", "b_edit": "திருத்து", "b_del": "நீக்கு",
    "b_toggle": "இயக்கு / நிறுத்து", "b_play": "ஒலியைக் கேள்", "b_apply": "பயன்படுத்து", "b_save": "சேமி", "b_cancel": "ரத்து",
    "all_vol": "அனைத்து அலாரங்களின் ஒலி அளவு:", "pick_first": "முதலில் பட்டியலில் ஒன்றைத் தேர்ந்தெடுக்கவும்.",
    "pick_title": "தேர்ந்தெடு", "confirm_del": "இந்த அலாரத்தை நீக்கவா?", "confirm_title": "நீக்கவா?", "dlg_title": "அலாரம்",
    "dlg_hour": "மணி (1-12):", "dlg_min": "நிமிடம் (0-59):", "dlg_vol": "ஒலி அளவு:", "dlg_note": "AM மற்றும் PM இரண்டிலும் ஒலிக்கும்.",
    "err_title": "தவறு", "err_range": "மணி 1-12, நிமிடம் 0-59 இடையே இருக்க வேண்டும்.", "err_dup": "இந்த நேரம் ஏற்கனவே இந்தக் குழுவில் உள்ளது.",
    "iv_title": "மீண்டும் ஒலிக்கும் அலாரம்", "iv_enable": "ஒவ்வொரு N நிமிடத்திற்கும் ஒலி", "iv_every": "ஒவ்வொரு", "iv_minutes": "நிமிடங்கள்",
    "iv_quick": "விரைவுத் தேர்வு:", "iv_vol": "ஒலி அளவு:", "b_test": "சோதனை",
    "iv_note": "நள்ளிரவிலிருந்து N நிமிடங்களின் மடங்குகளில் ஒலிக்கும் (5 = :00, :05, :10 ...). M30க்கு 30, H1க்கு 60 தேர்வு செய்யவும்.",
    "sw_title": "Forex செஷன்கள் & ICT கில்சோன்கள்",
    "sw_note": "சந்தை நேரம் அந்தந்த சந்தையின் கடிகாரத்தில் (DST தானாக). 'உங்கள் நேரம்': {zone}.",
    "col_name": "பெயர்", "col_type": "வகை", "col_market": "சந்தை நேரம்", "col_your": "உங்கள் நேரம்", "col_status": "நிலை",
    "type_session": "செஷன்", "type_kill": "கில்சோன்", "b_edit_time": "நேரங்களைத் திருத்து", "b_test2": "சோதனை (ஒலி + அறிவிப்பு)",
    "b_reset": "இயல்புநிலைக்கு", "reset_title": "மீட்டமை", "reset_q": "அனைத்து செஷன் மற்றும் கில்சோன் நேரங்களையும் இயல்புநிலைக்கு மாற்றவா?",
    "vol_session": "செஷன் ஒலி அளவு:", "vol_kill": "கில்சோன் ஒலி அளவு:", "cb_notify": "அறிவிப்புகளைக் காட்டு", "cb_countdown": "நேரடி கவுண்ட்டவுன்",
    "sw_footer": "கில்சோன்கள் ICT முறைப்படி நியூயார்க் நேரத்தில் உள்ளன. மூலங்களுக்கு ஏற்ப சிறிது வேறுபடும், தேவைப்பட்டால் மாற்றவும்.",
    "st_open": "திறந்துள்ளது - {t} இல் மூடும்", "st_closed": "மூடியுள்ளது - {t} இல் திறக்கும்", "st_open_plain": "இப்போது திறந்துள்ளது",
    "st_closed_plain": "மூடியுள்ளது", "dst_line": "தானியங்கி DST - New York: {ny} • London: {ldn} • Sydney: {syd}",
    "dst_on": "DST உண்டு", "dst_off": "DST இல்லை", "edit_hint": "{name} ({tz} நேரம், 24 மணி HH:MM). நள்ளிரவுக்கு 00:00.",
    "err_hm": "நேரத்தை HH:MM வடிவில் உள்ளிடவும் (எ.கா. 08:00).", "start": "தொடக்கம்:", "end": "முடிவு:",
    "set_title": "அமைப்புகள்", "s_lang": "மொழி", "s_country": "நாடு / நேர மண்டலம்", "s_pick": "நாட்டைத் தேர்ந்தெடு...",
    "s_auto": "இந்த PC இன் நேர மண்டலத்தைப் பயன்படுத்து", "s_current": "கடிகார நேர மண்டலம்: {z}",
    "s_pc_tz": "இந்த PC இன் நேர மண்டலம் (தானாக)", "s_startup": "Windows தொடங்கும்போது இயக்கு",
    "s_alarms_on": "அனைத்து அலாரங்களையும் இயக்கு", "s_notify_on": "செஷன் / கில்சோன் அறிவிப்புகளை இயக்கு",
    "s_sess_sound": "செஷன் / கில்சோன் ஒலிகளை இயக்கு", "s_countdown": "செஷன்கள் சாளரத்தில் நேரடி கவுண்ட்டவுன் காட்டு",
    "s_note_tz": "கடிகாரம், அலாரங்கள், செஷன்கள், கில்சோன்கள் தேர்ந்தெடுத்த நாட்டின் நேர மண்டலத்தைப் பின்பற்றும் (DST தானாக).",
    "s_nodata": "நேர மண்டலத் தரவு கிடைக்கவில்லை, எனவே இந்த PC இன் நேர மண்டலம் பயன்படுத்தப்படுகிறது.",
    "s_startup_err": "தொடக்க அமைப்பை மாற்ற முடியவில்லை.", "b_close": "மூடு", "cp_title": "நாட்டைத் தேர்ந்தெடு",
    "cp_search": "தேடு:", "b_select": "தேர்ந்தெடு",
}

HI = {
    "next_alarm": "अगला अलार्म: {t} ({when})", "no_alarm": "कोई सक्रिय अलार्म नहीं", "next_event": "अगला: {name} {what} ({when})",
    "no_event": "अगला सेशन/किलज़ोन: कोई नहीं", "in_hm": "{h} घं {m} मि में", "in_m": "{m} मिनट में",
    "sync_busy": "इंटरनेट समय से सिंक हो रहा है...", "sync_ok": "इंटरनेट समय से सिंक हुआ (अंतर {off:+.2f}s)",
    "sync_fail": "इंटरनेट समय उपलब्ध नहीं (PC घड़ी)", "stop_sound": "ध्वनि रोकें", "m_alarms": "अलार्म सेटिंग्स...",
    "m_sessions": "सेशन और किलज़ोन...", "m_settings": "सेटिंग्स...", "m_sync": "अभी इंटरनेट समय से सिंक करें",
    "m_view": "दृश्य (एनालॉग / डिजिटल)", "v_analog": "सिर्फ एनालॉग", "v_digital": "सिर्फ डिजिटल", "v_both": "एनालॉग + डिजिटल",
    "m_bg": "पृष्ठभूमि दिखाएँ (गोला / बॉक्स)", "m_size": "आकार (माउस व्हील भी काम करता है)", "sz_s": "छोटा",
    "sz_m": "मध्यम", "sz_l": "बड़ा", "sz_xl": "बहुत बड़ा", "m_top": "हमेशा ऊपर", "m_opacity": "पारदर्शिता", "m_color": "रंग",
    "c_white": "सफ़ेद", "c_blue": "नीला", "c_gold": "सुनहरा", "c_green": "हरा", "c_pink": "गुलाबी", "m_24h": "24 घंटे का प्रारूप",
    "m_sec": "सेकंड दिखाएँ", "m_about": "इस ऐप के बारे में", "m_eula": "लाइसेंस समझौता (EULA)", "m_close": "बंद करें",
    "tray_toggle": "घड़ी दिखाएँ / छिपाएँ", "aw_title": "अलार्म सेटिंग्स", "tab_g": "समूह {k}", "tab_interval": "दोहराव",
    "alarm_sound_note": "ध्वनि: मुलायम घंटी (सभी अलार्म)", "grp_A": "समूह A: 1:30 • 5:30 • 9:30",
    "grp_B": "समूह B: 2:30 • 3:30 • 4:30 • 6:30 • 7:30 • 8:30 • 10:30 • 11:30 • 12:30", "grp_C": "समूह C: हर पूरा घंटा (1:00 से 12:00)",
    "col_time": "समय", "col_vol": "वॉल्यूम", "col_on": "चालू", "b_add": "जोड़ें", "b_edit": "बदलें", "b_del": "हटाएँ",
    "b_toggle": "चालू / बंद", "b_play": "ध्वनि सुनें", "b_apply": "लागू करें", "b_save": "सहेजें", "b_cancel": "रद्द करें",
    "all_vol": "सभी अलार्म का वॉल्यूम:", "pick_first": "पहले सूची से एक चुनें।", "pick_title": "चुनें",
    "confirm_del": "यह अलार्म हटाएँ?", "confirm_title": "हटाएँ?", "dlg_title": "अलार्म", "dlg_hour": "घंटा (1-12):",
    "dlg_min": "मिनट (0-59):", "dlg_vol": "वॉल्यूम:", "dlg_note": "AM और PM दोनों में बजेगा।", "err_title": "गलत",
    "err_range": "घंटा 1-12 और मिनट 0-59 के बीच होना चाहिए।", "err_dup": "यह समय इस समूह में पहले से है।",
    "iv_title": "दोहराने वाला अलार्म", "iv_enable": "हर N मिनट पर बजाएँ", "iv_every": "हर", "iv_minutes": "मिनट",
    "iv_quick": "त्वरित चयन:", "iv_vol": "वॉल्यूम:", "b_test": "टेस्ट",
    "iv_note": "आधी रात से गिनकर N मिनट के गुणकों पर बजता है (5 = :00, :05, :10 ...)। M30 के लिए 30 और H1 के लिए 60 चुनें।",
    "sw_title": "Forex सेशन और ICT किलज़ोन", "sw_note": "बाज़ार का समय उसी बाज़ार की घड़ी में (DST अपने-आप)। 'आपका समय': {zone}।",
    "col_name": "नाम", "col_type": "प्रकार", "col_market": "बाज़ार समय", "col_your": "आपका समय", "col_status": "स्थिति",
    "type_session": "सेशन", "type_kill": "किलज़ोन", "b_edit_time": "समय बदलें", "b_test2": "टेस्ट (ध्वनि + सूचना)",
    "b_reset": "डिफ़ॉल्ट पर", "reset_title": "रीसेट", "reset_q": "सभी सेशन और किलज़ोन समय डिफ़ॉल्ट पर रीसेट करें?",
    "vol_session": "सेशन ध्वनि वॉल्यूम:", "vol_kill": "किलज़ोन ध्वनि वॉल्यूम:", "cb_notify": "सूचनाएँ दिखाएँ",
    "cb_countdown": "लाइव काउंटडाउन", "sw_footer": "किलज़ोन ICT परंपरा के अनुसार न्यूयॉर्क समय में हैं। स्रोतों में थोड़ा अंतर है, ज़रूरत हो तो बदलें।",
    "st_open": "खुला - {t} में बंद", "st_closed": "बंद - {t} में खुलेगा", "st_open_plain": "अभी खुला है", "st_closed_plain": "बंद",
    "dst_line": "ऑटो DST - New York: {ny} • London: {ldn} • Sydney: {syd}", "dst_on": "DST चालू", "dst_off": "DST बंद",
    "edit_hint": "{name} ({tz} घड़ी, 24 घंटे HH:MM)। आधी रात के लिए 00:00।", "err_hm": "समय HH:MM में दें (जैसे 08:00)।",
    "start": "शुरू:", "end": "अंत:", "set_title": "सेटिंग्स", "s_lang": "भाषा", "s_country": "देश / समय क्षेत्र",
    "s_pick": "देश चुनें...", "s_auto": "इस PC का समय क्षेत्र उपयोग करें", "s_current": "घड़ी का समय क्षेत्र: {z}",
    "s_pc_tz": "इस PC का समय क्षेत्र (स्वचालित)", "s_startup": "Windows के साथ शुरू करें", "s_alarms_on": "सभी अलार्म चालू करें",
    "s_notify_on": "सेशन / किलज़ोन सूचनाएँ चालू करें", "s_sess_sound": "सेशन / किलज़ोन ध्वनियाँ चालू करें",
    "s_countdown": "सेशन विंडो में लाइव काउंटडाउन दिखाएँ",
    "s_note_tz": "घड़ी, अलार्म, सेशन और किलज़ोन चुने गए देश के समय क्षेत्र का पालन करते हैं (DST अपने-आप)।",
    "s_nodata": "समय क्षेत्र डेटा नहीं मिला, इसलिए इस PC का समय क्षेत्र उपयोग हो रहा है।",
    "s_startup_err": "स्टार्टअप सेटिंग बदल नहीं सके।", "b_close": "बंद करें", "cp_title": "देश चुनें", "cp_search": "खोजें:", "b_select": "चुनें",
}

ZH = {
    "next_alarm": "下一个闹钟：{t}（{when}）", "no_alarm": "没有启用的闹钟", "next_event": "下一个：{name} {what}（{when}）",
    "no_event": "下一个时段/Killzone：无", "in_hm": "{h}小时{m}分钟后", "in_m": "{m}分钟后", "sync_busy": "正在与网络时间同步...",
    "sync_ok": "已与网络时间同步（偏差 {off:+.2f}s）", "sync_fail": "无法获取网络时间（使用电脑时钟）",
    "stop_sound": "停止声音", "m_alarms": "闹钟设置...", "m_sessions": "交易时段与 Killzone...", "m_settings": "设置...",
    "m_sync": "立即同步网络时间", "m_view": "显示（模拟 / 数字）", "v_analog": "仅模拟", "v_digital": "仅数字", "v_both": "模拟 + 数字",
    "m_bg": "显示背景（圆形 / 方框）", "m_size": "大小（也可滚动鼠标滚轮）", "sz_s": "小", "sz_m": "中", "sz_l": "大", "sz_xl": "特大",
    "m_top": "始终置顶", "m_opacity": "不透明度", "m_color": "颜色", "c_white": "白色", "c_blue": "蓝色", "c_gold": "金色",
    "c_green": "绿色", "c_pink": "粉色", "m_24h": "24小时制", "m_sec": "显示秒数", "m_about": "关于", "m_eula": "许可协议 (EULA)",
    "m_close": "关闭", "tray_toggle": "显示 / 隐藏时钟", "aw_title": "闹钟设置", "tab_g": "第 {k} 组", "tab_interval": "重复",
    "alarm_sound_note": "声音：柔和钟声（所有闹钟）", "grp_A": "A 组：1:30 • 5:30 • 9:30",
    "grp_B": "B 组：2:30 • 3:30 • 4:30 • 6:30 • 7:30 • 8:30 • 10:30 • 11:30 • 12:30", "grp_C": "C 组：每个整点（1:00 到 12:00）",
    "col_time": "时间", "col_vol": "音量", "col_on": "启用", "b_add": "添加", "b_edit": "编辑", "b_del": "删除", "b_toggle": "开 / 关",
    "b_play": "试听", "b_apply": "应用", "b_save": "保存", "b_cancel": "取消", "all_vol": "所有闹钟音量：",
    "pick_first": "请先在列表中选择一项。", "pick_title": "请选择", "confirm_del": "删除此闹钟？", "confirm_title": "删除？",
    "dlg_title": "闹钟", "dlg_hour": "小时 (1-12)：", "dlg_min": "分钟 (0-59)：", "dlg_vol": "音量：", "dlg_note": "上午和下午都会响铃。",
    "err_title": "无效", "err_range": "小时须为 1-12，分钟须为 0-59。", "err_dup": "此组中已有该时间。",
    "iv_title": "重复闹钟", "iv_enable": "每 N 分钟响铃", "iv_every": "每", "iv_minutes": "分钟", "iv_quick": "快速选择：",
    "iv_vol": "音量：", "b_test": "测试",
    "iv_note": "从午夜起按 N 分钟的整数倍响铃（5 = :00、:05、:10 ...）。M30 选 30，H1 选 60。",
    "sw_title": "外汇交易时段与 ICT Killzone", "sw_note": "市场时间按各市场当地时钟（夏令时自动）。“您的时间”使用：{zone}。",
    "col_name": "名称", "col_type": "类型", "col_market": "市场时间", "col_your": "您的时间", "col_status": "状态",
    "type_session": "时段", "type_kill": "Killzone", "b_edit_time": "编辑时间", "b_test2": "测试（声音 + 通知）",
    "b_reset": "恢复默认", "reset_title": "重置", "reset_q": "将所有时段和 Killzone 时间恢复为默认？",
    "vol_session": "时段声音音量：", "vol_kill": "Killzone 声音音量：", "cb_notify": "显示通知", "cb_countdown": "实时倒计时",
    "sw_footer": "Killzone 采用 ICT 惯例（纽约时间）。各来源略有差异，可按需修改。",
    "st_open": "开市 - {t} 后收市", "st_closed": "休市 - {t} 后开市", "st_open_plain": "当前开市", "st_closed_plain": "休市",
    "dst_line": "自动夏令时 - 纽约：{ny} • 伦敦：{ldn} • 悉尼：{syd}", "dst_on": "夏令时开", "dst_off": "夏令时关",
    "edit_hint": "{name}（{tz} 时钟，24小时制 HH:MM）。午夜请用 00:00。", "err_hm": "请按 HH:MM 输入时间（如 08:00）。",
    "start": "开始：", "end": "结束：", "set_title": "设置", "s_lang": "语言", "s_country": "国家 / 时区", "s_pick": "选择国家...",
    "s_auto": "使用本电脑的时区", "s_current": "时钟时区：{z}", "s_pc_tz": "本电脑时区（自动）", "s_startup": "随 Windows 启动",
    "s_alarms_on": "启用所有闹钟", "s_notify_on": "启用时段 / Killzone 通知", "s_sess_sound": "启用时段 / Killzone 声音",
    "s_countdown": "在时段窗口显示实时倒计时", "s_note_tz": "时钟、闹钟、时段和 Killzone 均跟随所选国家的时区（夏令时自动）。",
    "s_nodata": "未找到时区数据，因此使用本电脑的时区。", "s_startup_err": "无法更改开机启动设置。", "b_close": "关闭",
    "cp_title": "选择国家", "cp_search": "搜索：", "b_select": "选择",
}

# --- strings for the clock-face feature (all existing languages)
EN.update({"m_face": "Clock face", "m_dial": "Dial colour", "d_auto": "Auto (as in photo)", "c_black": "Black",
           "c_cream": "Cream", "f_transparent": "Transparent", "m_bg": "Show background (digital box)"})
SI.update({"m_face": "ඔරලෝසු මුහුණත", "m_dial": "මුහුණතේ වර්ණය", "d_auto": "ස්වයංක්‍රීය (ඡායාරූපය අනුව)", "c_black": "කළු",
           "c_cream": "ක්‍රීම්", "f_transparent": "විනිවිද පෙනෙන"})
TA.update({"m_face": "கடிகார முகம்", "m_dial": "டயல் நிறம்", "d_auto": "தானியங்கி (புகைப்படம் போல)", "c_black": "கருப்பு",
           "c_cream": "கிரீம்", "f_transparent": "ஒளிபுகும்"})
HI.update({"m_face": "घड़ी का चेहरा", "m_dial": "डायल का रंग", "d_auto": "ऑटो (फोटो जैसा)", "c_black": "काला",
           "c_cream": "क्रीम", "f_transparent": "पारदर्शी"})
ZH.update({"m_face": "表盘样式", "m_dial": "表盘颜色", "d_auto": "自动（同照片）", "c_black": "黑色", "c_cream": "奶油色",
           "f_transparent": "透明"})

# --- more languages: the most visible texts are translated (long help notes fall back to English)
_KEYS = ["next_alarm", "no_alarm", "next_event", "no_event", "in_hm", "in_m", "sync_busy", "sync_ok", "sync_fail",
         "stop_sound", "m_alarms", "m_sessions", "m_settings", "m_sync", "m_view", "v_analog", "v_digital", "v_both",
         "m_bg", "m_size", "sz_s", "sz_m", "sz_l", "sz_xl", "m_top", "m_opacity", "m_color", "c_white", "c_blue",
         "c_gold", "c_green", "c_pink", "m_24h", "m_sec", "m_about", "m_eula", "m_close", "tray_toggle",
         "m_face", "m_dial", "d_auto", "c_black", "c_cream", "f_transparent",
         "set_title", "s_lang", "s_country", "s_pick", "s_auto", "s_startup", "s_alarms_on", "s_notify_on",
         "s_sess_sound", "s_countdown", "b_close",
         "aw_title", "tab_g", "tab_interval", "col_time", "col_vol", "col_on", "b_add", "b_edit", "b_del", "b_toggle",
         "b_play", "b_save", "b_cancel",
         "sw_title", "col_name", "col_type", "col_market", "col_your", "col_status", "type_session", "type_kill",
         "st_open", "st_closed", "vol_session", "vol_kill", "cb_notify", "cb_countdown"]


def _pk(*v):
    assert len(v) == len(_KEYS), (len(v), len(_KEYS), v[:2])
    return dict(zip(_KEYS, v))


FIL = _pk(
    "Susunod na alarma: {t} ({when})", "Walang aktibong alarma", "Susunod: {name} {what} ({when})", "Susunod na session/killzone: wala",
    "sa loob ng {h}o {m}m", "sa loob ng {m} min", "Nagsi-sync sa oras ng internet...", "Naka-sync sa oras ng internet (pagkakaiba {off:+.2f}s)",
    "Walang oras mula sa internet (gamit ang orasan ng PC)", "Itigil ang tunog", "Mga setting ng alarma...", "Sessions at Killzones...",
    "Mga Setting...", "I-sync ngayon sa oras ng internet", "Tingin (Analog / Digital)", "Analog lang", "Digital lang", "Analog + Digital",
    "Ipakita ang background", "Laki (gumagana rin ang mouse wheel)", "Maliit", "Katamtaman", "Malaki", "Napakalaki", "Laging nasa ibabaw",
    "Opacity", "Kulay", "Puti", "Asul", "Ginto", "Berde", "Rosas", "24-oras na format", "Ipakita ang segundo", "Tungkol dito",
    "Kasunduan sa lisensya (EULA)", "Isara", "Ipakita / itago ang orasan",
    "Mukha ng orasan", "Kulay ng dial", "Auto (ayon sa larawan)", "Itim", "Cream", "Transparent",
    "Mga Setting", "Wika", "Bansa / time zone", "Pumili ng bansa...", "Gamitin ang time zone ng PC na ito", "Magsimula kasama ng Windows",
    "I-enable ang lahat ng alarma", "I-enable ang mga notification ng session / killzone", "I-enable ang mga tunog ng session / killzone",
    "Ipakita ang live countdown sa Sessions window", "Isara",
    "Mga setting ng alarma", "Grupo {k}", "Paulit-ulit", "Oras", "Lakas", "Naka-on", "Idagdag", "I-edit", "Burahin", "On / Off",
    "I-play ang tunog", "I-save", "Kanselahin",
    "Forex Sessions at ICT Killzones", "Pangalan", "Uri", "Oras ng merkado", "Oras mo", "Katayuan", "Session", "Killzone",
    "Bukas - magsasara sa {t}", "Sarado - magbubukas sa {t}", "Lakas ng tunog ng session:", "Lakas ng tunog ng killzone:",
    "Ipakita ang mga notification", "Live countdown")

FR = _pk(
    "Prochaine alarme : {t} ({when})", "Aucune alarme active", "Prochain : {name} {what} ({when})", "Prochaine session/killzone : aucune",
    "dans {h} h {m} min", "dans {m} min", "Synchronisation avec l'heure Internet...", "Synchronisé avec l'heure Internet (écart {off:+.2f}s)",
    "Heure Internet indisponible (horloge du PC)", "Arrêter le son", "Paramètres des alarmes...", "Sessions et Killzones...",
    "Paramètres...", "Synchroniser maintenant avec l'heure Internet", "Affichage (analogique / numérique)", "Analogique seulement",
    "Numérique seulement", "Analogique + numérique", "Afficher l'arrière-plan", "Taille (la molette fonctionne aussi)", "Petite", "Moyenne",
    "Grande", "Très grande", "Toujours au premier plan", "Opacité", "Couleur", "Blanc", "Bleu", "Or", "Vert", "Rose", "Format 24 heures",
    "Afficher les secondes", "À propos", "Contrat de licence (CLUF)", "Fermer", "Afficher / masquer l'horloge",
    "Cadran de l'horloge", "Couleur du cadran", "Auto (comme sur la photo)", "Noir", "Crème", "Transparent",
    "Paramètres", "Langue", "Pays / fuseau horaire", "Choisir le pays...", "Utiliser le fuseau horaire de ce PC", "Démarrer avec Windows",
    "Activer toutes les alarmes", "Activer les notifications session / killzone", "Activer les sons session / killzone",
    "Afficher le compte à rebours dans la fenêtre Sessions", "Fermer",
    "Paramètres des alarmes", "Groupe {k}", "Répétition", "Heure", "Volume", "Actif", "Ajouter", "Modifier", "Supprimer",
    "Activer / Désactiver", "Écouter", "Enregistrer", "Annuler",
    "Sessions Forex et Killzones ICT", "Nom", "Type", "Heure du marché", "Votre heure", "État", "Session", "Killzone",
    "Ouvert - ferme dans {t}", "Fermé - ouvre dans {t}", "Volume du son des sessions :", "Volume du son des killzones :",
    "Afficher les notifications", "Compte à rebours en direct")

ES = _pk(
    "Próxima alarma: {t} ({when})", "No hay alarmas activas", "Siguiente: {name} {what} ({when})", "Siguiente sesión/killzone: ninguna",
    "en {h} h {m} min", "en {m} min", "Sincronizando con la hora de Internet...", "Sincronizado con la hora de Internet (diferencia {off:+.2f}s)",
    "Hora de Internet no disponible (reloj del PC)", "Detener sonido", "Ajustes de alarma...", "Sesiones y Killzones...", "Ajustes...",
    "Sincronizar ahora con la hora de Internet", "Vista (analógico / digital)", "Solo analógico", "Solo digital", "Analógico + digital",
    "Mostrar fondo", "Tamaño (la rueda del ratón también sirve)", "Pequeño", "Mediano", "Grande", "Muy grande", "Siempre visible",
    "Opacidad", "Color", "Blanco", "Azul", "Dorado", "Verde", "Rosa", "Formato de 24 horas", "Mostrar segundos", "Acerca de",
    "Acuerdo de licencia (EULA)", "Cerrar", "Mostrar / ocultar reloj",
    "Esfera del reloj", "Color de la esfera", "Auto (como en la foto)", "Negro", "Crema", "Transparente",
    "Ajustes", "Idioma", "País / zona horaria", "Elegir país...", "Usar la zona horaria de este PC", "Iniciar con Windows",
    "Activar todas las alarmas", "Activar notificaciones de sesión / killzone", "Activar sonidos de sesión / killzone",
    "Mostrar cuenta atrás en la ventana de Sesiones", "Cerrar",
    "Ajustes de alarma", "Grupo {k}", "Repetitiva", "Hora", "Volumen", "Activa", "Añadir", "Editar", "Eliminar",
    "Activar / Desactivar", "Reproducir", "Guardar", "Cancelar",
    "Sesiones de Forex y Killzones ICT", "Nombre", "Tipo", "Hora del mercado", "Tu hora", "Estado", "Sesión", "Killzone",
    "Abierto - cierra en {t}", "Cerrado - abre en {t}", "Volumen del sonido de sesión:", "Volumen del sonido de killzone:",
    "Mostrar notificaciones", "Cuenta atrás en vivo")

AR = _pk(
    "المنبّه التالي: {t} ({when})", "لا توجد منبّهات مفعّلة", "التالي: {name} {what} ({when})", "الجلسة/Killzone التالية: لا يوجد",
    "بعد {h} س {m} د", "بعد {m} دقيقة", "جارٍ المزامنة مع وقت الإنترنت...", "تمت المزامنة مع وقت الإنترنت (الفرق {off:+.2f}ث)",
    "وقت الإنترنت غير متاح (استخدام ساعة الحاسوب)", "إيقاف الصوت", "إعدادات المنبّه...", "الجلسات و Killzones...", "الإعدادات...",
    "مزامنة وقت الإنترنت الآن", "العرض (عقارب / رقمي)", "عقارب فقط", "رقمي فقط", "عقارب + رقمي", "إظهار الخلفية",
    "الحجم (عجلة الماوس تعمل أيضًا)", "صغير", "متوسط", "كبير", "كبير جدًا", "دائمًا في المقدمة", "الشفافية", "اللون", "أبيض", "أزرق",
    "ذهبي", "أخضر", "وردي", "نظام 24 ساعة", "إظهار الثواني", "حول التطبيق", "اتفاقية الترخيص (EULA)", "إغلاق", "إظهار / إخفاء الساعة",
    "شكل الساعة", "لون الميناء", "تلقائي (كما في الصورة)", "أسود", "كريمي", "شفاف",
    "الإعدادات", "اللغة", "الدولة / المنطقة الزمنية", "اختر الدولة...", "استخدام المنطقة الزمنية لهذا الحاسوب", "التشغيل مع ويندوز",
    "تفعيل جميع المنبّهات", "تفعيل إشعارات الجلسات / Killzone", "تفعيل أصوات الجلسات / Killzone",
    "إظهار العد التنازلي المباشر في نافذة الجلسات", "إغلاق",
    "إعدادات المنبّه", "المجموعة {k}", "متكرر", "الوقت", "الصوت", "مفعّل", "إضافة", "تعديل", "حذف", "تشغيل / إيقاف", "تشغيل الصوت",
    "حفظ", "إلغاء",
    "جلسات الفوركس و ICT Killzones", "الاسم", "النوع", "وقت السوق", "وقتك", "الحالة", "جلسة", "Killzone",
    "مفتوح - يُغلق بعد {t}", "مغلق - يُفتح بعد {t}", "مستوى صوت الجلسات:", "مستوى صوت Killzone:", "إظهار الإشعارات",
    "العد التنازلي المباشر")

ARZ = _pk(
    "المنبّه الجاي: {t} ({when})", "مفيش منبّهات شغالة", "الجاي: {name} {what} ({when})", "الجلسة/الكيل زون الجاية: مفيش",
    "كمان {h} س {m} د", "كمان {m} دقيقة", "بيتزامن مع وقت الإنترنت...", "اتزامن مع وقت الإنترنت (الفرق {off:+.2f}ث)",
    "وقت الإنترنت مش متاح (بنستخدم ساعة الجهاز)", "وقّف الصوت", "إعدادات المنبّه...", "الجلسات و Killzones...", "الإعدادات...",
    "زامن مع وقت الإنترنت دلوقتي", "الشكل (عقارب / رقمي)", "عقارب بس", "رقمي بس", "عقارب + رقمي", "اعرض الخلفية",
    "الحجم (عجلة الماوس بتشتغل كمان)", "صغير", "متوسط", "كبير", "كبير أوي", "دايمًا فوق", "الشفافية", "اللون", "أبيض", "أزرق",
    "دهبي", "أخضر", "وردي", "نظام 24 ساعة", "اعرض الثواني", "عن التطبيق", "اتفاقية الترخيص (EULA)", "قفل", "اعرض / اخفي الساعة",
    "شكل الساعة", "لون الميناء", "تلقائي (زي الصورة)", "أسود", "كريمي", "شفاف",
    "الإعدادات", "اللغة", "البلد / المنطقة الزمنية", "اختار البلد...", "استخدم المنطقة الزمنية بتاعة الجهاز", "شغّل مع ويندوز",
    "فعّل كل المنبّهات", "فعّل إشعارات الجلسات / Killzone", "فعّل أصوات الجلسات / Killzone",
    "اعرض العد التنازلي المباشر في نافذة الجلسات", "قفل",
    "إعدادات المنبّه", "المجموعة {k}", "متكرر", "الوقت", "الصوت", "شغّال", "أضف", "عدّل", "احذف", "تشغيل / إيقاف", "شغّل الصوت",
    "احفظ", "إلغاء",
    "جلسات الفوركس و ICT Killzones", "الاسم", "النوع", "وقت السوق", "وقتك", "الحالة", "جلسة", "Killzone",
    "مفتوح - هيقفل بعد {t}", "مقفول - هيفتح بعد {t}", "مستوى صوت الجلسات:", "مستوى صوت Killzone:", "اعرض الإشعارات",
    "العد التنازلي المباشر")

BN = _pk(
    "পরবর্তী অ্যালার্ম: {t} ({when})", "কোনো সক্রিয় অ্যালার্ম নেই", "পরবর্তী: {name} {what} ({when})", "পরবর্তী সেশন/কিলজোন: নেই",
    "{h} ঘণ্টা {m} মিনিট পরে", "{m} মিনিট পরে", "ইন্টারনেট সময়ের সাথে সিঙ্ক হচ্ছে...", "ইন্টারনেট সময়ের সাথে সিঙ্ক হয়েছে (পার্থক্য {off:+.2f}s)",
    "ইন্টারনেট সময় পাওয়া যায়নি (পিসির ঘড়ি ব্যবহার হচ্ছে)", "শব্দ বন্ধ করুন", "অ্যালার্ম সেটিংস...", "সেশন ও কিলজোন...", "সেটিংস...",
    "এখনই ইন্টারনেট সময়ের সাথে সিঙ্ক করুন", "প্রদর্শন (অ্যানালগ / ডিজিটাল)", "শুধু অ্যানালগ", "শুধু ডিজিটাল", "অ্যানালগ + ডিজিটাল",
    "ব্যাকগ্রাউন্ড দেখান", "আকার (মাউস হুইলেও কাজ করে)", "ছোট", "মাঝারি", "বড়", "অনেক বড়", "সবসময় উপরে", "স্বচ্ছতা", "রং", "সাদা",
    "নীল", "সোনালি", "সবুজ", "গোলাপি", "২৪ ঘণ্টার ফরম্যাট", "সেকেন্ড দেখান", "এই অ্যাপ সম্পর্কে", "লাইসেন্স চুক্তি (EULA)", "বন্ধ করুন",
    "ঘড়ি দেখান / লুকান",
    "ঘড়ির মুখ", "ডায়ালের রং", "অটো (ছবির মতো)", "কালো", "ক্রিম", "স্বচ্ছ",
    "সেটিংস", "ভাষা", "দেশ / টাইম জোন", "দেশ বেছে নিন...", "এই পিসির টাইম জোন ব্যবহার করুন", "উইন্ডোজের সাথে চালু হোক",
    "সব অ্যালার্ম চালু করুন", "সেশন / কিলজোন নোটিফিকেশন চালু করুন", "সেশন / কিলজোন শব্দ চালু করুন",
    "সেশন উইন্ডোতে লাইভ কাউন্টডাউন দেখান", "বন্ধ করুন",
    "অ্যালার্ম সেটিংস", "গ্রুপ {k}", "পুনরাবৃত্ত", "সময়", "ভলিউম", "চালু", "যোগ করুন", "সম্পাদনা", "মুছুন", "চালু / বন্ধ", "শব্দ শুনুন",
    "সংরক্ষণ", "বাতিল",
    "ফরেক্স সেশন ও ICT কিলজোন", "নাম", "ধরন", "বাজারের সময়", "আপনার সময়", "অবস্থা", "সেশন", "কিলজোন",
    "খোলা - {t} পরে বন্ধ হবে", "বন্ধ - {t} পরে খুলবে", "সেশন শব্দের ভলিউম:", "কিলজোন শব্দের ভলিউম:", "নোটিফিকেশন দেখান",
    "লাইভ কাউন্টডাউন")

PT = _pk(
    "Próximo alarme: {t} ({when})", "Nenhum alarme ativo", "Próximo: {name} {what} ({when})", "Próxima sessão/killzone: nenhuma",
    "em {h} h {m} min", "em {m} min", "Sincronizando com a hora da Internet...", "Sincronizado com a hora da Internet (diferença {off:+.2f}s)",
    "Hora da Internet indisponível (relógio do PC)", "Parar o som", "Configurações de alarme...", "Sessões e Killzones...", "Configurações...",
    "Sincronizar agora com a hora da Internet", "Visual (analógico / digital)", "Somente analógico", "Somente digital", "Analógico + digital",
    "Mostrar fundo", "Tamanho (a roda do mouse também funciona)", "Pequeno", "Médio", "Grande", "Muito grande", "Sempre no topo",
    "Opacidade", "Cor", "Branco", "Azul", "Dourado", "Verde", "Rosa", "Formato de 24 horas", "Mostrar segundos", "Sobre",
    "Contrato de licença (EULA)", "Fechar", "Mostrar / ocultar relógio",
    "Mostrador do relógio", "Cor do mostrador", "Auto (como na foto)", "Preto", "Creme", "Transparente",
    "Configurações", "Idioma", "País / fuso horário", "Escolher país...", "Usar o fuso horário deste PC", "Iniciar com o Windows",
    "Ativar todos os alarmes", "Ativar notificações de sessão / killzone", "Ativar sons de sessão / killzone",
    "Mostrar contagem regressiva na janela de Sessões", "Fechar",
    "Configurações de alarme", "Grupo {k}", "Repetitivo", "Hora", "Volume", "Ativo", "Adicionar", "Editar", "Excluir", "Ligar / Desligar",
    "Ouvir", "Salvar", "Cancelar",
    "Sessões Forex e Killzones ICT", "Nome", "Tipo", "Hora do mercado", "Sua hora", "Estado", "Sessão", "Killzone",
    "Aberto - fecha em {t}", "Fechado - abre em {t}", "Volume do som da sessão:", "Volume do som da killzone:", "Mostrar notificações",
    "Contagem regressiva ao vivo")

ID = _pk(
    "Alarm berikutnya: {t} ({when})", "Tidak ada alarm aktif", "Berikutnya: {name} {what} ({when})", "Sesi/killzone berikutnya: tidak ada",
    "dalam {h} j {m} mnt", "dalam {m} mnt", "Menyinkronkan dengan waktu internet...", "Tersinkron dengan waktu internet (selisih {off:+.2f}s)",
    "Waktu internet tidak tersedia (memakai jam PC)", "Hentikan suara", "Pengaturan alarm...", "Sesi & Killzone...", "Pengaturan...",
    "Sinkronkan sekarang dengan waktu internet", "Tampilan (analog / digital)", "Analog saja", "Digital saja", "Analog + digital",
    "Tampilkan latar belakang", "Ukuran (roda mouse juga bisa)", "Kecil", "Sedang", "Besar", "Sangat besar", "Selalu di atas", "Opasitas",
    "Warna", "Putih", "Biru", "Emas", "Hijau", "Merah muda", "Format 24 jam", "Tampilkan detik", "Tentang", "Perjanjian lisensi (EULA)",
    "Tutup", "Tampilkan / sembunyikan jam",
    "Wajah jam", "Warna dial", "Otomatis (seperti di foto)", "Hitam", "Krem", "Transparan",
    "Pengaturan", "Bahasa", "Negara / zona waktu", "Pilih negara...", "Gunakan zona waktu PC ini", "Mulai bersama Windows",
    "Aktifkan semua alarm", "Aktifkan notifikasi sesi / killzone", "Aktifkan suara sesi / killzone",
    "Tampilkan hitung mundur langsung di jendela Sesi", "Tutup",
    "Pengaturan alarm", "Grup {k}", "Berulang", "Waktu", "Volume", "Aktif", "Tambah", "Ubah", "Hapus", "Hidup / Mati", "Putar suara",
    "Simpan", "Batal",
    "Sesi Forex & Killzone ICT", "Nama", "Jenis", "Waktu pasar", "Waktu Anda", "Status", "Sesi", "Killzone",
    "Buka - tutup dalam {t}", "Tutup - buka dalam {t}", "Volume suara sesi:", "Volume suara killzone:", "Tampilkan notifikasi",
    "Hitung mundur langsung")

UR = _pk(
    "اگلا الارم: {t} ({when})", "کوئی فعال الارم نہیں", "اگلا: {name} {what} ({when})", "اگلا سیشن/Killzone: کوئی نہیں",
    "{h} گھنٹے {m} منٹ میں", "{m} منٹ میں", "انٹرنیٹ وقت سے سنک ہو رہا ہے...", "انٹرنیٹ وقت سے سنک ہو گیا (فرق {off:+.2f}s)",
    "انٹرنیٹ وقت دستیاب نہیں (پی سی کی گھڑی استعمال ہو رہی ہے)", "آواز بند کریں", "الارم کی ترتیبات...", "سیشنز اور Killzones...",
    "ترتیبات...", "ابھی انٹرنیٹ وقت سے سنک کریں", "منظر (اینالاگ / ڈیجیٹل)", "صرف اینالاگ", "صرف ڈیجیٹل", "اینالاگ + ڈیجیٹل",
    "پس منظر دکھائیں", "سائز (ماؤس وہیل بھی کام کرتا ہے)", "چھوٹا", "درمیانہ", "بڑا", "بہت بڑا", "ہمیشہ اوپر", "شفافیت", "رنگ", "سفید",
    "نیلا", "سنہری", "سبز", "گلابی", "24 گھنٹے کا فارمیٹ", "سیکنڈ دکھائیں", "اس ایپ کے بارے میں", "لائسنس معاہدہ (EULA)", "بند کریں",
    "گھڑی دکھائیں / چھپائیں",
    "گھڑی کا چہرہ", "ڈائل کا رنگ", "خودکار (تصویر کے مطابق)", "کالا", "کریم", "شفاف",
    "ترتیبات", "زبان", "ملک / ٹائم زون", "ملک منتخب کریں...", "اس پی سی کا ٹائم زون استعمال کریں", "ونڈوز کے ساتھ شروع کریں",
    "تمام الارم فعال کریں", "سیشن / Killzone نوٹیفکیشن فعال کریں", "سیشن / Killzone آوازیں فعال کریں",
    "سیشنز ونڈو میں لائیو کاؤنٹ ڈاؤن دکھائیں", "بند کریں",
    "الارم کی ترتیبات", "گروپ {k}", "بار بار", "وقت", "آواز", "فعال", "شامل کریں", "ترمیم", "حذف کریں", "آن / آف", "آواز سنیں",
    "محفوظ کریں", "منسوخ",
    "فاریکس سیشنز اور ICT Killzones", "نام", "قسم", "مارکیٹ کا وقت", "آپ کا وقت", "حالت", "سیشن", "Killzone",
    "کھلا - {t} میں بند ہوگا", "بند - {t} میں کھلے گا", "سیشن آواز کی بلندی:", "Killzone آواز کی بلندی:", "نوٹیفکیشن دکھائیں",
    "لائیو کاؤنٹ ڈاؤن")

RU = _pk(
    "Следующий будильник: {t} ({when})", "Нет активных будильников", "Далее: {name} {what} ({when})", "Следующая сессия/killzone: нет",
    "через {h} ч {m} мин", "через {m} мин", "Синхронизация с интернет-временем...", "Синхронизировано с интернет-временем (разница {off:+.2f}с)",
    "Интернет-время недоступно (часы ПК)", "Остановить звук", "Настройки будильника...", "Сессии и Killzones...", "Настройки...",
    "Синхронизировать сейчас", "Вид (аналоговые / цифровые)", "Только аналоговые", "Только цифровые", "Аналоговые + цифровые",
    "Показать фон", "Размер (работает и колесо мыши)", "Маленький", "Средний", "Большой", "Очень большой", "Поверх всех окон",
    "Прозрачность", "Цвет", "Белый", "Синий", "Золотой", "Зелёный", "Розовый", "24-часовой формат", "Показывать секунды", "О программе",
    "Лицензионное соглашение (EULA)", "Закрыть", "Показать / скрыть часы",
    "Циферблат", "Цвет циферблата", "Авто (как на фото)", "Чёрный", "Кремовый", "Прозрачный",
    "Настройки", "Язык", "Страна / часовой пояс", "Выбрать страну...", "Использовать часовой пояс этого ПК", "Запускать вместе с Windows",
    "Включить все будильники", "Включить уведомления о сессиях / killzone", "Включить звуки сессий / killzone",
    "Показывать живой обратный отсчёт в окне сессий", "Закрыть",
    "Настройки будильника", "Группа {k}", "Повторяющийся", "Время", "Громкость", "Вкл", "Добавить", "Изменить", "Удалить", "Вкл / Выкл",
    "Прослушать", "Сохранить", "Отмена",
    "Сессии Forex и ICT Killzones", "Название", "Тип", "Время рынка", "Ваше время", "Статус", "Сессия", "Killzone",
    "Открыто - закроется через {t}", "Закрыто - откроется через {t}", "Громкость звука сессий:", "Громкость звука killzone:",
    "Показывать уведомления", "Живой обратный отсчёт")

DE = _pk(
    "Nächster Wecker: {t} ({when})", "Keine aktiven Wecker", "Als Nächstes: {name} {what} ({when})", "Nächste Session/Killzone: keine",
    "in {h} Std {m} Min", "in {m} Min", "Synchronisiere mit Internetzeit...", "Mit Internetzeit synchronisiert (Abweichung {off:+.2f}s)",
    "Internetzeit nicht verfügbar (PC-Uhr wird verwendet)", "Ton stoppen", "Wecker-Einstellungen...", "Sessions & Killzones...",
    "Einstellungen...", "Jetzt mit Internetzeit synchronisieren", "Ansicht (Analog / Digital)", "Nur analog", "Nur digital",
    "Analog + Digital", "Hintergrund anzeigen", "Größe (Mausrad funktioniert auch)", "Klein", "Mittel", "Groß", "Sehr groß",
    "Immer im Vordergrund", "Deckkraft", "Farbe", "Weiß", "Blau", "Gold", "Grün", "Rosa", "24-Stunden-Format", "Sekunden anzeigen",
    "Über", "Lizenzvereinbarung (EULA)", "Schließen", "Uhr anzeigen / ausblenden",
    "Zifferblatt", "Zifferblattfarbe", "Auto (wie auf dem Foto)", "Schwarz", "Creme", "Transparent",
    "Einstellungen", "Sprache", "Land / Zeitzone", "Land auswählen...", "Zeitzone dieses PCs verwenden", "Mit Windows starten",
    "Alle Wecker aktivieren", "Session-/Killzone-Benachrichtigungen aktivieren", "Session-/Killzone-Töne aktivieren",
    "Live-Countdown im Sessions-Fenster anzeigen", "Schließen",
    "Wecker-Einstellungen", "Gruppe {k}", "Wiederholend", "Zeit", "Lautstärke", "An", "Hinzufügen", "Bearbeiten", "Löschen", "An / Aus",
    "Ton abspielen", "Speichern", "Abbrechen",
    "Forex-Sessions & ICT-Killzones", "Name", "Typ", "Marktzeit", "Ihre Zeit", "Status", "Session", "Killzone",
    "Offen - schließt in {t}", "Geschlossen - öffnet in {t}", "Lautstärke Session-Ton:", "Lautstärke Killzone-Ton:",
    "Benachrichtigungen anzeigen", "Live-Countdown")

JA = _pk(
    "次のアラーム：{t}（{when}）", "有効なアラームはありません", "次：{name} {what}（{when}）", "次のセッション/キルゾーン：なし",
    "{h}時間{m}分後", "{m}分後", "インターネット時刻と同期中...", "インターネット時刻と同期しました（差 {off:+.2f}秒）",
    "インターネット時刻を取得できません（PCの時計を使用）", "サウンドを停止", "アラーム設定...", "セッションとキルゾーン...", "設定...",
    "今すぐインターネット時刻と同期", "表示（アナログ／デジタル）", "アナログのみ", "デジタルのみ", "アナログ＋デジタル", "背景を表示",
    "サイズ（マウスホイールも使えます）", "小", "中", "大", "特大", "常に手前に表示", "不透明度", "色", "白", "青", "金", "緑", "ピンク",
    "24時間表示", "秒を表示", "このアプリについて", "使用許諾契約 (EULA)", "閉じる", "時計の表示／非表示",
    "時計の文字盤", "文字盤の色", "自動（写真どおり）", "黒", "クリーム", "透明",
    "設定", "言語", "国／タイムゾーン", "国を選択...", "このPCのタイムゾーンを使用", "Windows起動時に開始",
    "すべてのアラームを有効にする", "セッション／キルゾーン通知を有効にする", "セッション／キルゾーン音を有効にする",
    "セッション画面にライブカウントダウンを表示", "閉じる",
    "アラーム設定", "グループ {k}", "繰り返し", "時刻", "音量", "有効", "追加", "編集", "削除", "オン／オフ", "再生", "保存", "キャンセル",
    "FXセッションとICTキルゾーン", "名前", "種類", "市場時間", "あなたの時間", "状態", "セッション", "キルゾーン",
    "オープン - {t}後にクローズ", "クローズ - {t}後にオープン", "セッション音の音量：", "キルゾーン音の音量：", "通知を表示",
    "ライブカウントダウン")

PCM = _pk(
    "Next alarm: {t} ({when})", "No alarm dey active", "Next: {name} {what} ({when})", "Next session/killzone: nothing",
    "after {h}h {m}m", "after {m} min", "E dey sync with internet time...", "E don sync with internet time (difference {off:+.2f}s)",
    "Internet time no dey available (we dey use PC clock)", "Stop di sound", "Alarm settings...", "Sessions & Killzones...", "Settings...",
    "Sync with internet time now", "How e go look (Analog / Digital)", "Analog only", "Digital only", "Analog + Digital",
    "Show background", "Size (mouse wheel dey work too)", "Small", "Medium", "Big", "Very big", "Always dey for top", "How clear e be",
    "Colour", "White", "Blue", "Gold", "Green", "Pink", "24-hour format", "Show seconds", "About dis app", "License agreement (EULA)",
    "Close", "Show / hide clock",
    "Clock face", "Dial colour", "Auto (as e dey for di photo)", "Black", "Cream", "Transparent",
    "Settings", "Language", "Country / time zone", "Choose country...", "Use dis PC time zone", "Start wit Windows",
    "Turn on all alarm", "Turn on session / killzone notification", "Turn on session / killzone sound",
    "Show live countdown for Sessions window", "Close",
    "Alarm settings", "Group {k}", "Repeating", "Time", "Volume", "On", "Add", "Edit", "Delete", "On / Off", "Play sound", "Save", "Cancel",
    "Forex Sessions & ICT Killzones", "Name", "Type", "Market time", "Your time", "Status", "Session", "Killzone",
    "Open - e go close after {t}", "Close - e go open after {t}", "Session sound volume:", "Killzone sound volume:",
    "Show notification", "Live countdown")

MR = _pk(
    "पुढील अलार्म: {t} ({when})", "कोणताही सक्रिय अलार्म नाही", "पुढे: {name} {what} ({when})", "पुढील सेशन/किलझोन: नाही",
    "{h} तास {m} मिनिटांत", "{m} मिनिटांत", "इंटरनेट वेळेशी सिंक होत आहे...", "इंटरनेट वेळेशी सिंक झाले (फरक {off:+.2f}s)",
    "इंटरनेट वेळ मिळाली नाही (पीसीचे घड्याळ वापरत आहे)", "आवाज थांबवा", "अलार्म सेटिंग्ज...", "सेशन्स आणि किलझोन्स...", "सेटिंग्ज...",
    "आता इंटरनेट वेळेशी सिंक करा", "दृश्य (ॲनालॉग / डिजिटल)", "फक्त ॲनालॉग", "फक्त डिजिटल", "ॲनालॉग + डिजिटल", "पार्श्वभूमी दाखवा",
    "आकार (माउस व्हील देखील चालते)", "लहान", "मध्यम", "मोठा", "खूप मोठा", "नेहमी वर", "पारदर्शकता", "रंग", "पांढरा", "निळा", "सोनेरी",
    "हिरवा", "गुलाबी", "२४ तासांचे स्वरूप", "सेकंद दाखवा", "या ॲपबद्दल", "परवाना करार (EULA)", "बंद करा", "घड्याळ दाखवा / लपवा",
    "घड्याळाचा चेहरा", "डायलचा रंग", "ऑटो (फोटोप्रमाणे)", "काळा", "क्रीम", "पारदर्शक",
    "सेटिंग्ज", "भाषा", "देश / टाइम झोन", "देश निवडा...", "या पीसीचा टाइम झोन वापरा", "Windows सोबत सुरू करा",
    "सर्व अलार्म सुरू करा", "सेशन / किलझोन सूचना सुरू करा", "सेशन / किलझोन आवाज सुरू करा",
    "सेशन्स विंडोमध्ये लाइव्ह काउंटडाउन दाखवा", "बंद करा",
    "अलार्म सेटिंग्ज", "गट {k}", "पुनरावृत्ती", "वेळ", "आवाज", "चालू", "जोडा", "संपादित करा", "हटवा", "चालू / बंद", "आवाज ऐका",
    "जतन करा", "रद्द करा",
    "फॉरेक्स सेशन्स आणि ICT किलझोन्स", "नाव", "प्रकार", "बाजाराची वेळ", "तुमची वेळ", "स्थिती", "सेशन", "किलझोन",
    "उघडे - {t} नंतर बंद होईल", "बंद - {t} नंतर उघडेल", "सेशन आवाजाची पातळी:", "किलझोन आवाजाची पातळी:", "सूचना दाखवा",
    "लाइव्ह काउंटडाउन")

VI = _pk(
    "Báo thức tiếp theo: {t} ({when})", "Không có báo thức nào đang bật", "Tiếp theo: {name} {what} ({when})", "Phiên/killzone tiếp theo: không có",
    "sau {h} giờ {m} phút", "sau {m} phút", "Đang đồng bộ với giờ Internet...", "Đã đồng bộ với giờ Internet (chênh lệch {off:+.2f}s)",
    "Không có giờ Internet (dùng đồng hồ máy tính)", "Dừng âm thanh", "Cài đặt báo thức...", "Phiên giao dịch & Killzone...", "Cài đặt...",
    "Đồng bộ với giờ Internet ngay", "Hiển thị (Kim / Số)", "Chỉ đồng hồ kim", "Chỉ đồng hồ số", "Kim + Số", "Hiện nền",
    "Kích thước (con lăn chuột cũng dùng được)", "Nhỏ", "Vừa", "Lớn", "Rất lớn", "Luôn ở trên cùng", "Độ mờ", "Màu", "Trắng", "Xanh dương",
    "Vàng kim", "Xanh lá", "Hồng", "Định dạng 24 giờ", "Hiện giây", "Giới thiệu", "Thỏa thuận cấp phép (EULA)", "Đóng", "Hiện / ẩn đồng hồ",
    "Mặt đồng hồ", "Màu mặt số", "Tự động (như trong ảnh)", "Đen", "Kem", "Trong suốt",
    "Cài đặt", "Ngôn ngữ", "Quốc gia / múi giờ", "Chọn quốc gia...", "Dùng múi giờ của máy tính này", "Khởi động cùng Windows",
    "Bật tất cả báo thức", "Bật thông báo phiên / killzone", "Bật âm thanh phiên / killzone",
    "Hiện đếm ngược trực tiếp trong cửa sổ Phiên", "Đóng",
    "Cài đặt báo thức", "Nhóm {k}", "Lặp lại", "Giờ", "Âm lượng", "Bật", "Thêm", "Sửa", "Xóa", "Bật / Tắt", "Nghe thử", "Lưu", "Hủy",
    "Phiên Forex & Killzone ICT", "Tên", "Loại", "Giờ thị trường", "Giờ của bạn", "Trạng thái", "Phiên", "Killzone",
    "Mở - đóng sau {t}", "Đóng - mở sau {t}", "Âm lượng âm thanh phiên:", "Âm lượng âm thanh killzone:", "Hiện thông báo",
    "Đếm ngược trực tiếp")

TE = _pk(
    "తదుపరి అలారం: {t} ({when})", "యాక్టివ్ అలారాలు లేవు", "తదుపరి: {name} {what} ({when})", "తదుపరి సెషన్/కిల్‌జోన్: లేదు",
    "{h} గం {m} నిమిషాల్లో", "{m} నిమిషాల్లో", "ఇంటర్నెట్ సమయంతో సింక్ అవుతోంది...", "ఇంటర్నెట్ సమయంతో సింక్ అయింది (తేడా {off:+.2f}s)",
    "ఇంటర్నెట్ సమయం అందుబాటులో లేదు (PC గడియారం వాడుతున్నాం)", "శబ్దం ఆపండి", "అలారం సెట్టింగ్‌లు...", "సెషన్లు & కిల్‌జోన్లు...",
    "సెట్టింగ్‌లు...", "ఇప్పుడే ఇంటర్నెట్ సమయంతో సింక్ చేయండి", "వీక్షణ (అనలాగ్ / డిజిటల్)", "అనలాగ్ మాత్రమే", "డిజిటల్ మాత్రమే",
    "అనలాగ్ + డిజిటల్", "నేపథ్యం చూపించు", "పరిమాణం (మౌస్ వీల్ కూడా పనిచేస్తుంది)", "చిన్నది", "మధ్యస్థం", "పెద్దది", "చాలా పెద్దది",
    "ఎల్లప్పుడూ పైన", "పారదర్శకత", "రంగు", "తెలుపు", "నీలం", "బంగారం", "ఆకుపచ్చ", "గులాబీ", "24 గంటల ఫార్మాట్", "సెకన్లు చూపించు",
    "ఈ యాప్ గురించి", "లైసెన్స్ ఒప్పందం (EULA)", "మూసివేయి", "గడియారం చూపించు / దాచు",
    "గడియారం ముఖం", "డయల్ రంగు", "ఆటో (ఫోటోలో లాగా)", "నలుపు", "క్రీమ్", "పారదర్శకం",
    "సెట్టింగ్‌లు", "భాష", "దేశం / టైమ్ జోన్", "దేశాన్ని ఎంచుకోండి...", "ఈ PC టైమ్ జోన్ వాడండి", "Windowsతో పాటు ప్రారంభించు",
    "అన్ని అలారాలను ఆన్ చేయి", "సెషన్ / కిల్‌జోన్ నోటిఫికేషన్లు ఆన్ చేయి", "సెషన్ / కిల్‌జోన్ శబ్దాలు ఆన్ చేయి",
    "సెషన్ల విండోలో లైవ్ కౌంట్‌డౌన్ చూపించు", "మూసివేయి",
    "అలారం సెట్టింగ్‌లు", "గ్రూప్ {k}", "పునరావృతం", "సమయం", "వాల్యూమ్", "ఆన్", "జోడించు", "సవరించు", "తొలగించు", "ఆన్ / ఆఫ్",
    "శబ్దం వినండి", "సేవ్", "రద్దు",
    "ఫారెక్స్ సెషన్లు & ICT కిల్‌జోన్లు", "పేరు", "రకం", "మార్కెట్ సమయం", "మీ సమయం", "స్థితి", "సెషన్", "కిల్‌జోన్",
    "తెరిచి ఉంది - {t} లో మూసివేస్తుంది", "మూసి ఉంది - {t} లో తెరుస్తుంది", "సెషన్ శబ్దం వాల్యూమ్:", "కిల్‌జోన్ శబ్దం వాల్యూమ్:",
    "నోటిఫికేషన్లు చూపించు", "లైవ్ కౌంట్‌డౌన్")

SW = _pk(
    "Kengele inayofuata: {t} ({when})", "Hakuna kengele zinazotumika", "Ifuatayo: {name} {what} ({when})", "Kipindi/killzone kinachofuata: hakuna",
    "baada ya saa {h} dakika {m}", "baada ya dakika {m}", "Inasawazisha na saa ya mtandao...", "Imesawazishwa na saa ya mtandao (tofauti {off:+.2f}s)",
    "Saa ya mtandao haipatikani (inatumia saa ya kompyuta)", "Simamisha sauti", "Mipangilio ya kengele...", "Vipindi na Killzones...",
    "Mipangilio...", "Sawazisha sasa na saa ya mtandao", "Mwonekano (Analogi / Dijitali)", "Analogi pekee", "Dijitali pekee", "Analogi + Dijitali",
    "Onyesha mandharinyuma", "Ukubwa (gurudumu la kipanya pia linafanya kazi)", "Ndogo", "Wastani", "Kubwa", "Kubwa sana", "Daima juu",
    "Uwazi", "Rangi", "Nyeupe", "Samawati", "Dhahabu", "Kijani", "Waridi", "Mfumo wa saa 24", "Onyesha sekunde", "Kuhusu programu hii",
    "Makubaliano ya leseni (EULA)", "Funga", "Onyesha / ficha saa",
    "Uso wa saa", "Rangi ya kiwango", "Otomatiki (kama kwenye picha)", "Nyeusi", "Krimu", "Uwazi kamili",
    "Mipangilio", "Lugha", "Nchi / ukanda wa saa", "Chagua nchi...", "Tumia ukanda wa saa wa kompyuta hii", "Anza pamoja na Windows",
    "Washa kengele zote", "Washa arifa za kipindi / killzone", "Washa sauti za kipindi / killzone",
    "Onyesha kuhesabu kwa moja kwa moja kwenye dirisha la Vipindi", "Funga",
    "Mipangilio ya kengele", "Kundi {k}", "Inayojirudia", "Saa", "Sauti", "Imewashwa", "Ongeza", "Hariri", "Futa", "Washa / Zima",
    "Sikiliza sauti", "Hifadhi", "Ghairi",
    "Vipindi vya Forex na ICT Killzones", "Jina", "Aina", "Saa ya soko", "Saa yako", "Hali", "Kipindi", "Killzone",
    "Wazi - hufungwa baada ya {t}", "Imefungwa - hufunguliwa baada ya {t}", "Sauti ya kipindi:", "Sauti ya killzone:", "Onyesha arifa",
    "Kuhesabu moja kwa moja")

HA = _pk(
    "Ƙararrawa ta gaba: {t} ({when})", "Babu ƙararrawa mai aiki", "Na gaba: {name} {what} ({when})", "Zaman/killzone na gaba: babu",
    "cikin awa {h} mintuna {m}", "cikin mintuna {m}", "Ana daidaita lokaci da na intanet...", "An daidaita da lokacin intanet (bambanci {off:+.2f}s)",
    "Babu lokacin intanet (ana amfani da agogon kwamfuta)", "Dakatar da sauti", "Saitunan ƙararrawa...", "Zaman kasuwa da Killzones...",
    "Saituna...", "Daidaita yanzu da lokacin intanet", "Kallo (Analog / Dijital)", "Analog kawai", "Dijital kawai", "Analog + Dijital",
    "Nuna bango", "Girma (ƙugiyar linzamin kwamfuta ma tana aiki)", "Ƙarami", "Matsakaici", "Babba", "Babba sosai", "Koyaushe a sama",
    "Haske-ratsawa", "Launi", "Fari", "Shuɗi", "Zinariya", "Kore", "Hoda", "Tsarin awa 24", "Nuna daƙiƙu", "Game da wannan manhaja",
    "Yarjejeniyar lasisi (EULA)", "Rufe", "Nuna / ɓoye agogo",
    "Fuskar agogo", "Launin fuskar agogo", "Kai tsaye (kamar a hoto)", "Baƙi", "Kirim", "Mai bayyana",
    "Saituna", "Harshe", "Ƙasa / yankin lokaci", "Zaɓi ƙasa...", "Yi amfani da yankin lokaci na wannan kwamfuta", "Fara tare da Windows",
    "Kunna dukkan ƙararrawa", "Kunna sanarwar zaman kasuwa / killzone", "Kunna sautin zaman kasuwa / killzone",
    "Nuna ƙidayar kai tsaye a taga Zaman kasuwa", "Rufe",
    "Saitunan ƙararrawa", "Rukuni {k}", "Mai maimaitawa", "Lokaci", "Ƙarar sauti", "A kunne", "Ƙara", "Gyara", "Share", "Kunna / Kashe",
    "Saurari sauti", "Ajiye", "Soke",
    "Zaman Forex da ICT Killzones", "Suna", "Nau'i", "Lokacin kasuwa", "Lokacinka", "Matsayi", "Zama", "Killzone",
    "A buɗe - zai rufe cikin {t}", "A rufe - zai buɗe cikin {t}", "Ƙarar sautin zama:", "Ƙarar sautin killzone:", "Nuna sanarwa",
    "Ƙidayar kai tsaye")

TR = _pk(
    "Sonraki alarm: {t} ({when})", "Etkin alarm yok", "Sıradaki: {name} {what} ({when})", "Sonraki seans/killzone: yok",
    "{h} sa {m} dk sonra", "{m} dk sonra", "İnternet saatiyle eşitleniyor...", "İnternet saatiyle eşitlendi (fark {off:+.2f}s)",
    "İnternet saati alınamadı (bilgisayar saati kullanılıyor)", "Sesi durdur", "Alarm ayarları...", "Seanslar ve Killzone'lar...", "Ayarlar...",
    "İnternet saatiyle şimdi eşitle", "Görünüm (Analog / Dijital)", "Yalnızca analog", "Yalnızca dijital", "Analog + Dijital",
    "Arka planı göster", "Boyut (fare tekerleği de çalışır)", "Küçük", "Orta", "Büyük", "Çok büyük", "Her zaman üstte", "Saydamlık",
    "Renk", "Beyaz", "Mavi", "Altın", "Yeşil", "Pembe", "24 saat biçimi", "Saniyeleri göster", "Hakkında", "Lisans sözleşmesi (EULA)",
    "Kapat", "Saati göster / gizle",
    "Saat kadranı", "Kadran rengi", "Otomatik (fotoğraftaki gibi)", "Siyah", "Krem", "Şeffaf",
    "Ayarlar", "Dil", "Ülke / saat dilimi", "Ülke seç...", "Bu bilgisayarın saat dilimini kullan", "Windows ile başlat",
    "Tüm alarmları etkinleştir", "Seans / killzone bildirimlerini etkinleştir", "Seans / killzone seslerini etkinleştir",
    "Seanslar penceresinde canlı geri sayımı göster", "Kapat",
    "Alarm ayarları", "Grup {k}", "Tekrarlayan", "Saat", "Ses", "Açık", "Ekle", "Düzenle", "Sil", "Aç / Kapat", "Sesi dinle", "Kaydet", "İptal",
    "Forex Seansları ve ICT Killzone'ları", "Ad", "Tür", "Piyasa saati", "Sizin saatiniz", "Durum", "Seans", "Killzone",
    "Açık - {t} sonra kapanır", "Kapalı - {t} sonra açılır", "Seans sesi düzeyi:", "Killzone sesi düzeyi:", "Bildirimleri göster",
    "Canlı geri sayım")

LANGS = {"en": ("English", EN), "si": ("සිංහල", SI), "ta": ("தமிழ்", TA), "hi": ("हिन्दी", HI), "zh": ("中文 (简体)", ZH),
         "fil": ("Filipino", FIL), "fr": ("Français", FR), "es": ("Español", ES), "ar": ("العربية (الفصحى)", AR),
         "arz": ("مصرى (Egyptian Arabic)", ARZ), "bn": ("বাংলা", BN), "pt": ("Português", PT), "id": ("Bahasa Indonesia", ID),
         "ur": ("اردو", UR), "ru": ("Русский", RU), "de": ("Deutsch", DE), "ja": ("日本語", JA), "pcm": ("Naijá (Nigerian Pidgin)", PCM),
         "mr": ("मराठी", MR), "vi": ("Tiếng Việt", VI), "te": ("తెలుగు", TE), "sw": ("Kiswahili", SW), "ha": ("Hausa", HA),
         "tr": ("Türkçe", TR)}
LANG = "en"


def T(key, **kw):
    s = LANGS.get(LANG, (None, {}))[1].get(key) or EN.get(key) or key
    try:
        return s.format(**kw) if kw else s
    except Exception:
        return s


def set_lang(code):
    global LANG
    LANG = code if code in LANGS else "en"


def load_external_languages():
    """languages\\xx.json: {"code": "fr", "name": "Français", "strings": {...}}  ෆයිල් දාලා තවත් භාෂා එකතු කරන්න"""
    for folder in (os.path.join(BASE, "languages"), os.path.join(DATA_DIR, "languages")):
        try:
            for fn in sorted(os.listdir(folder)):
                if fn.lower().endswith(".json"):
                    with open(os.path.join(folder, fn), encoding="utf-8") as f:
                        d = json.load(f)
                    LANGS[d["code"]] = (d.get("name", d["code"]), d["strings"])
        except Exception:
            pass


FONT_BY_LANG = {"zh": "Microsoft YaHei UI", "ja": "Yu Gothic UI", "si": "Nirmala UI", "ta": "Nirmala UI", "hi": "Nirmala UI",
                "bn": "Nirmala UI", "mr": "Nirmala UI", "te": "Nirmala UI"}


def F(size=10, bold=False):
    return (FONT_BY_LANG.get(LANG, "Segoe UI"), size, "bold" if bold else "normal")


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



# ---------------------------------------------------------------- Internet time (NTP)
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
        self.status = ("busy",)
        self.wake = threading.Event()

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while True:
            self.status = ("busy",)
            off, _ = ntp_offset()
            if off is None:
                self.status, wait = ("fail",), 60
            else:
                self.offset, self.status, wait = off, ("ok", off), SYNC_EVERY
            self.wake.wait(wait)
            self.wake.clear()

    def text(self):
        st = self.status
        return T("sync_ok", off=st[1]) if st[0] == "ok" else T("sync_fail") if st[0] == "fail" else T("sync_busy")

    def utc(self):
        return datetime.fromtimestamp(time.time() + self.offset, timezone.utc).replace(tzinfo=None)


# ---------------------------------------------------------------- Time zones (zoneinfo, with built-in DST rules as a fallback)
IANA = {"NY": "America/New_York", "London": "Europe/London", "Sydney": "Australia/Sydney", "Tokyo": "Asia/Tokyo"}
ALIAS = {"Europe/Kyiv": "Europe/Kiev"}
TZ_STD = {"NY": (-5, -4), "London": (0, 1), "Sydney": (10, 11), "Tokyo": (9,)}
_zc = {}


def zinfo(key):
    if ZoneInfo is None or not key:
        return None
    if key not in _zc:
        z = None
        for k in (key, ALIAS.get(key)):
            if k and z is None:
                try:
                    z = ZoneInfo(k)
                except Exception:
                    z = None
        _zc[key] = z
    return _zc[key]


def utc_to_pc_local(u):
    return datetime.fromtimestamp(u.replace(tzinfo=timezone.utc).timestamp())


def pc_offset(u):
    return (utc_to_pc_local(u) - u).total_seconds() / 3600


def _sunday(year, month, n):
    if n > 0:
        d = datetime(year, month, 1)
        return d + timedelta(days=(6 - d.weekday()) % 7 + 7 * (n - 1))
    nxt = datetime(year + (month == 12), month % 12 + 1, 1)
    last = nxt - timedelta(days=1)
    return last - timedelta(days=(last.weekday() + 1) % 7)


def rule_offset(tz, u):
    y = u.year
    if tz == "NY":
        return -4 if _sunday(y, 3, 2) + timedelta(hours=7) <= u < _sunday(y, 11, 1) + timedelta(hours=6) else -5
    if tz == "London":
        return 1 if _sunday(y, 3, -1) + timedelta(hours=1) <= u < _sunday(y, 10, -1) + timedelta(hours=1) else 0
    if tz == "Sydney":
        return 10 if _sunday(y, 4, 1) + timedelta(hours=-8) <= u < _sunday(y, 10, 1) + timedelta(hours=-8) else 11
    if tz == "Tokyo":
        return 9
    return pc_offset(u)


def tz_offset(tz, u):
    """u (naive UTC) -> UTC offset hours of tz (market name or IANA key)"""
    z = zinfo(IANA.get(tz, tz))
    if z is not None:
        return u.replace(tzinfo=timezone.utc).astimezone(z).utcoffset().total_seconds() / 3600
    return rule_offset(tz, u)


def local_to_utc(local, tz):
    z = zinfo(IANA.get(tz, tz))
    if z is not None:
        return local.replace(tzinfo=z).astimezone(timezone.utc).replace(tzinfo=None)
    if tz in TZ_STD:
        for off in TZ_STD[tz]:
            u = local - timedelta(hours=off)
            if rule_offset(tz, u) == off:
                return u
        return local - timedelta(hours=TZ_STD[tz][0])
    return local - timedelta(hours=pc_offset(local))


def is_dst(tz, u):
    z = zinfo(IANA.get(tz, tz))
    if z is not None:
        return bool(u.replace(tzinfo=timezone.utc).astimezone(z).dst())
    return tz in TZ_STD and len(TZ_STD[tz]) > 1 and rule_offset(tz, u) == TZ_STD[tz][1]


def to_zone(u, key):
    """UTC -> selected clock time zone (key None = this PC's time zone)"""
    return utc_to_pc_local(u) if not key else u + timedelta(hours=tz_offset(key, u))


def fmt_off(h):
    sign = "-" if h < 0 else "+"
    m = int(round(abs(h) * 60))
    return f"{sign}{m // 60}:{m % 60:02d}"


# ---------------------------------------------------------------- Countries -> time zone
_C = """Afghanistan|Asia/Kabul
Albania|Europe/Tirane
Algeria|Africa/Algiers
Andorra|Europe/Andorra
Angola|Africa/Luanda
Argentina|America/Argentina/Buenos_Aires
Armenia|Asia/Yerevan
Australia - Sydney / Melbourne / Canberra|Australia/Sydney
Australia - Brisbane|Australia/Brisbane
Australia - Adelaide|Australia/Adelaide
Australia - Darwin|Australia/Darwin
Australia - Perth|Australia/Perth
Australia - Hobart|Australia/Hobart
Austria|Europe/Vienna
Azerbaijan|Asia/Baku
Bahamas|America/Nassau
Bahrain|Asia/Bahrain
Bangladesh|Asia/Dhaka
Barbados|America/Barbados
Belarus|Europe/Minsk
Belgium|Europe/Brussels
Belize|America/Belize
Benin|Africa/Porto-Novo
Bhutan|Asia/Thimphu
Bolivia|America/La_Paz
Bosnia and Herzegovina|Europe/Sarajevo
Botswana|Africa/Gaborone
Brazil - Sao Paulo / Brasilia|America/Sao_Paulo
Brazil - Manaus|America/Manaus
Brunei|Asia/Brunei
Bulgaria|Europe/Sofia
Burkina Faso|Africa/Ouagadougou
Burundi|Africa/Bujumbura
Cambodia|Asia/Phnom_Penh
Cameroon|Africa/Douala
Canada - Toronto / Montreal|America/Toronto
Canada - Vancouver|America/Vancouver
Canada - Edmonton / Calgary|America/Edmonton
Canada - Winnipeg|America/Winnipeg
Canada - Halifax|America/Halifax
Canada - St. John's|America/St_Johns
Cape Verde|Atlantic/Cape_Verde
Central African Republic|Africa/Bangui
Chad|Africa/Ndjamena
Chile|America/Santiago
China|Asia/Shanghai
Colombia|America/Bogota
Comoros|Indian/Comoro
Congo (DR)|Africa/Kinshasa
Congo (Republic)|Africa/Brazzaville
Costa Rica|America/Costa_Rica
Cote d'Ivoire|Africa/Abidjan
Croatia|Europe/Zagreb
Cuba|America/Havana
Cyprus|Asia/Nicosia
Czech Republic|Europe/Prague
Denmark|Europe/Copenhagen
Djibouti|Africa/Djibouti
Dominican Republic|America/Santo_Domingo
Ecuador|America/Guayaquil
Egypt|Africa/Cairo
El Salvador|America/El_Salvador
Equatorial Guinea|Africa/Malabo
Eritrea|Africa/Asmara
Estonia|Europe/Tallinn
Eswatini|Africa/Mbabane
Ethiopia|Africa/Addis_Ababa
Fiji|Pacific/Fiji
Finland|Europe/Helsinki
France|Europe/Paris
Gabon|Africa/Libreville
Gambia|Africa/Banjul
Georgia|Asia/Tbilisi
Germany|Europe/Berlin
Ghana|Africa/Accra
Greece|Europe/Athens
Guatemala|America/Guatemala
Guinea|Africa/Conakry
Guyana|America/Guyana
Haiti|America/Port-au-Prince
Honduras|America/Tegucigalpa
Hong Kong|Asia/Hong_Kong
Hungary|Europe/Budapest
Iceland|Atlantic/Reykjavik
India|Asia/Kolkata
Indonesia - Jakarta|Asia/Jakarta
Indonesia - Makassar / Bali|Asia/Makassar
Indonesia - Jayapura|Asia/Jayapura
Iran|Asia/Tehran
Iraq|Asia/Baghdad
Ireland|Europe/Dublin
Israel|Asia/Jerusalem
Italy|Europe/Rome
Jamaica|America/Jamaica
Japan|Asia/Tokyo
Jordan|Asia/Amman
Kazakhstan|Asia/Almaty
Kenya|Africa/Nairobi
Kosovo|Europe/Belgrade
Kuwait|Asia/Kuwait
Kyrgyzstan|Asia/Bishkek
Laos|Asia/Vientiane
Latvia|Europe/Riga
Lebanon|Asia/Beirut
Lesotho|Africa/Maseru
Liberia|Africa/Monrovia
Libya|Africa/Tripoli
Lithuania|Europe/Vilnius
Luxembourg|Europe/Luxembourg
Macau|Asia/Macau
Madagascar|Indian/Antananarivo
Malawi|Africa/Blantyre
Malaysia|Asia/Kuala_Lumpur
Maldives|Indian/Maldives
Mali|Africa/Bamako
Malta|Europe/Malta
Mauritania|Africa/Nouakchott
Mauritius|Indian/Mauritius
Mexico - Mexico City|America/Mexico_City
Mexico - Cancun|America/Cancun
Mexico - Tijuana|America/Tijuana
Moldova|Europe/Chisinau
Monaco|Europe/Monaco
Mongolia|Asia/Ulaanbaatar
Montenegro|Europe/Podgorica
Morocco|Africa/Casablanca
Mozambique|Africa/Maputo
Myanmar|Asia/Yangon
Namibia|Africa/Windhoek
Nepal|Asia/Kathmandu
Netherlands|Europe/Amsterdam
New Zealand|Pacific/Auckland
Nicaragua|America/Managua
Niger|Africa/Niamey
Nigeria|Africa/Lagos
North Korea|Asia/Pyongyang
North Macedonia|Europe/Skopje
Norway|Europe/Oslo
Oman|Asia/Muscat
Pakistan|Asia/Karachi
Palestine|Asia/Gaza
Panama|America/Panama
Papua New Guinea|Pacific/Port_Moresby
Paraguay|America/Asuncion
Peru|America/Lima
Philippines|Asia/Manila
Poland|Europe/Warsaw
Portugal|Europe/Lisbon
Puerto Rico|America/Puerto_Rico
Qatar|Asia/Qatar
Romania|Europe/Bucharest
Russia - Moscow|Europe/Moscow
Russia - Yekaterinburg|Asia/Yekaterinburg
Russia - Novosibirsk|Asia/Novosibirsk
Russia - Vladivostok|Asia/Vladivostok
Rwanda|Africa/Kigali
Samoa|Pacific/Apia
Saudi Arabia|Asia/Riyadh
Senegal|Africa/Dakar
Serbia|Europe/Belgrade
Seychelles|Indian/Mahe
Sierra Leone|Africa/Freetown
Singapore|Asia/Singapore
Slovakia|Europe/Bratislava
Slovenia|Europe/Ljubljana
Somalia|Africa/Mogadishu
South Africa|Africa/Johannesburg
South Korea|Asia/Seoul
South Sudan|Africa/Juba
Spain|Europe/Madrid
Sri Lanka|Asia/Colombo
Sudan|Africa/Khartoum
Suriname|America/Paramaribo
Sweden|Europe/Stockholm
Switzerland|Europe/Zurich
Syria|Asia/Damascus
Taiwan|Asia/Taipei
Tajikistan|Asia/Dushanbe
Tanzania|Africa/Dar_es_Salaam
Thailand|Asia/Bangkok
Togo|Africa/Lome
Tonga|Pacific/Tongatapu
Trinidad and Tobago|America/Port_of_Spain
Tunisia|Africa/Tunis
Turkey|Europe/Istanbul
Turkmenistan|Asia/Ashgabat
Uganda|Africa/Kampala
Ukraine|Europe/Kyiv
United Arab Emirates|Asia/Dubai
United Kingdom|Europe/London
United States - New York (Eastern)|America/New_York
United States - Chicago (Central)|America/Chicago
United States - Denver (Mountain)|America/Denver
United States - Phoenix (Arizona)|America/Phoenix
United States - Los Angeles (Pacific)|America/Los_Angeles
United States - Anchorage (Alaska)|America/Anchorage
United States - Honolulu (Hawaii)|Pacific/Honolulu
Uruguay|America/Montevideo
Uzbekistan|Asia/Tashkent
Venezuela|America/Caracas
Vietnam|Asia/Ho_Chi_Minh
Yemen|Asia/Aden
Zambia|Africa/Lusaka
Zimbabwe|Africa/Harare"""
COUNTRIES = [tuple(line.split("|")) for line in _C.strip().splitlines()]
COUNTRY_TZ = dict(COUNTRIES)


# ---------------------------------------------------------------- Sessions / Killzones (market local time, DST automatic)
def parse_hm(s):
    h, m = str(s).strip().split(":")
    h, m = int(h), int(m)
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError
    return h, m


def entry_span(e, d):
    sh, sm = parse_hm(e["start"])
    eh, em = parse_hm(e["end"])
    s = datetime(d.year, d.month, d.day, sh, sm)
    ed = d + timedelta(days=1) if (eh, em) <= (sh, sm) else d
    return local_to_utc(s, e["tz"]), local_to_utc(datetime(ed.year, ed.month, ed.day, eh, em), e["tz"])


def valid_start(e, d, s_utc):
    if e["kind"] == "session":
        return d.weekday() < 5
    ny = s_utc + timedelta(hours=tz_offset("NY", s_utc))  # Forex week: Sun 5PM -> Fri 5PM (New York)
    wd, mins = ny.weekday(), ny.hour * 60 + ny.minute
    return wd in (0, 1, 2, 3) or (wd == 6 and mins >= 17 * 60) or (wd == 4 and mins < 17 * 60)


def _days(e, now_utc, rng):
    today = (now_utc + timedelta(hours=tz_offset(e["tz"], now_utc))).date()
    for dd in rng:
        d = today + timedelta(days=dd)
        s, en = entry_span(e, d)
        if valid_start(e, d, s):
            yield s, en


def due_events(entries, now_utc):
    key = now_utc.replace(second=0, microsecond=0)
    out = []
    for e in entries:
        if not e["on"]:
            continue
        try:
            for s, en in _days(e, now_utc, (-1, 0, 1)):
                if s == key:
                    out.append((e, "open"))
                if en == key:
                    out.append((e, "close"))
        except ValueError:
            continue
    return out


def next_event(entries, now_utc):
    best = None
    for e in entries:
        if not e["on"]:
            continue
        try:
            for s, en in _days(e, now_utc, range(-1, 5)):
                for u, what in ((s, "Open"), (en, "Closed")):
                    if u > now_utc and (best is None or u < best[0]):
                        best = (u, e["name"], what)
        except ValueError:
            continue
    return best


def entry_status(e, now_utc):
    """('open', seconds until close) / ('closed', seconds until next open) / None"""
    nxt = None
    try:
        for s, en in _days(e, now_utc, range(-2, 9)):
            if s <= now_utc < en:
                return "open", (en - now_utc).total_seconds()
            if s > now_utc and (nxt is None or s < nxt):
                nxt = s
    except ValueError:
        return None
    return ("closed", (nxt - now_utc).total_seconds()) if nxt else None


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
        "lang": "en", "country": None, "use24h": False, "seconds": True, "topmost": True, "alpha": 85,
        "color": "white", "face": "classic", "dial": "auto", "x": None, "y": None, "mode": "both", "bg": False, "d": 130, "dw": 150, "dh": 44,
        "notify": True, "alarms_on": True, "sess_sound": True, "countdown": True,
        "session_vol": 80, "kill_vol": 80, "interval": {"on": False, "n": 5, "vol": 80},
        "entries": default_entries(),
        "groups": {"A": {"alarms": mk([1, 5, 9], 30)}, "B": {"alarms": mk([2, 3, 4, 6, 7, 8, 10, 11, 12], 30)},
                   "C": {"alarms": mk(range(1, 13), 0)}},
    }


def load_settings():
    s = default_settings()
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        for k in ("lang", "country", "use24h", "seconds", "topmost", "alpha", "color", "face", "dial", "x", "y", "mode", "bg", "d", "dw",
                  "dh", "notify", "alarms_on", "sess_sound", "countdown", "session_vol", "kill_vol"):
            if k in data:
                s[k] = data[k]
        if isinstance(data.get("interval"), dict):
            s["interval"].update({k: data["interval"][k] for k in ("on", "n", "vol") if k in data["interval"]})
        saved = {e.get("id"): e for e in data.get("entries", []) if isinstance(e, dict)}
        for e in s["entries"]:
            o = saved.get(e["id"])
            if o:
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
                s["groups"][k]["alarms"] = [{"h": int(a["h"]), "m": int(a["m"]), "vol": int(a.get("vol", 80)),
                                             "on": bool(a.get("on", True))} for a in g.get("alarms", [])]
    except Exception:
        pass
    s["color"] = OLD_COLORS.get(s["color"], s["color"])
    if s["color"] not in TEXT_COLORS:
        s["color"] = "white"
    if s["alpha"] not in ALPHAS:
        s["alpha"] = 85
    if s["mode"] not in ("analog", "digital", "both"):
        s["mode"] = "both"
    if s["face"] not in FACE_IDS:
        s["face"] = "classic"
    if s["dial"] not in DIALS:
        s["dial"] = "auto"
    if s["country"] not in COUNTRY_TZ:
        s["country"] = None
    try:
        s["d"] = max(MIN_D, min(MAX_D, int(s["d"])))
        s["dw"], s["dh"] = max(MIN_DW, int(s["dw"])), max(MIN_DH, int(s["dh"]))
        s["interval"]["n"] = max(1, min(1440, int(s["interval"]["n"])))
    except Exception:
        s["d"], s["dw"], s["dh"] = 130, 150, 44
        s["interval"] = {"on": False, "n": 5, "vol": 80}
    return s


# ---------------------------------------------------------------- Clock faces (rendered with Pillow, anti-aliased)
FACE_FONTS = {
    "sans_bold": ["arialbd.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
    "sans": ["arial.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "DejaVuSans.ttf"],
    "serif_bold": ["timesbd.ttf", "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf", "DejaVuSerif-Bold.ttf"],
    "serif": ["times.ttf", "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf", "DejaVuSerif.ttf"],
    "wide": ["bahnschrift.ttf", "arialbd.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
}
_fc = {}
ROMAN = ["I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]


def face_font(kind, px):
    key = (kind, int(px))
    if key not in _fc:
        f = None
        for name in FACE_FONTS[kind]:
            try:
                f = ImageFont.truetype(name, int(px))
                break
            except Exception:
                continue
        _fc[key] = f or ImageFont.load_default()
    return _fc[key]


def _h(style, col, sec, hw=.055, mw=.04, hl=.50, ml=.78, tail=.12, sl=.84, sw=.012, st=.20, stripe=None,
       hcol=None, mcol=None, nosec=False, hubr=.05):
    return {"style": style, "col": col, "sec": sec, "hw": hw, "mw": mw, "hl": hl, "ml": ml, "tail": tail, "sl": sl,
            "sw": sw, "st": st, "stripe": stripe, "hcol": hcol, "mcol": mcol, "nosec": nosec, "hubr": hubr}


def _face(i, name, bezel, bw, dial, ink, num, ticks, hands, **kw):
    d = {"id": i, "name": name, "bezel": bezel, "bw": bw, "dial": dial, "ink": ink, "num": num, "ticks": ticks,
         "hands": hands, "ring": 0, "shadow": True, "hub": "#2a2a2a", "sc": 1.0, "quads": None, "tickcol": None,
         "tickcol2": None, "numcol": None, "outer": None, "deco": (), "flat": False, "brand": None, "bpos": .37}
    d.update(kw)
    return d


# numerals = (kind, font, size, radius, horizontal stretch)   (fractions of the dial radius)
FACES = [
    _face("classic", "Classic White", ("#3c3c3c", "#0c0c0c"), .05, ("#f1f1f1", "#ffffff"), "#151515",
          ("arabic", "sans_bold", .215, .745, 1.0), "min", _h("baton", "#111111", "#d8171e", hw=.050, mw=.036, ml=.80), hub="#303030"),
    _face("wide", "Modern Wide", ("#505050", "#0e0e0e"), .10, ("#e4e4e4", "#ffffff"), "#0a0a0a",
          ("arabic", "wide", .19, .76, 1.45), "none", _h("stick", "#0a0a0a", "#0a0a0a", hw=.032, mw=.026, hl=.52, ml=.76, tail=.14, sw=.010, st=.12), hub="#111111"),
    _face("silver", "Silver Quartz", ("#f0f0f0", "#858585"), .075, ("#f2f2f2", "#ffffff"), "#101010",
          ("arabic", "sans_bold", .20, .735, 1.0), "bar", _h("outline", "#101010", "#d8171e", hw=.058, mw=.042, stripe="#ffffff"), hub="#202020"),
    _face("glossy", "Glossy Rim", ("#4a4a4a", "#050505"), .10, ("#d8d8d8", "#f6f6f6"), "#0d0d0d",
          ("arabic", "sans_bold", .19, .70, 1.0), "bar", _h("baton", "#0d0d0d", "#d8171e", hw=.05, mw=.036), hub="#202020"),
    _face("serif", "Serif Bold", ("#303030", "#000000"), .10, ("#eeeeee", "#ffffff"), "#050505",
          ("arabic", "serif_bold", .24, .725, 1.0), "bar", _h("spade", "#050505", "#d8171e", hw=.075, mw=.060, tail=.14), hub="#c9c9c9"),
    _face("rail", "Railroad", ("#2a2a2a", "#000000"), .10, ("#ececec", "#fdfdfd"), "#0a0a0a",
          ("arabic", "serif_bold", .20, .68, 1.0), "rail", _h("tapered", "#0a0a0a", "#0a0a0a", hw=.060, mw=.045, sw=.010, st=.22), hub="#1a1a1a"),
    _face("midnight", "Midnight Black", ("#2e2e2e", "#080808"), .04, ("#1b1b1b", "#262626"), "#f4f4f4",
          ("arabic", "sans", .19, .745, 1.0), "min", _h("baton", "#f7f7f7", "#f7f7f7", hw=.048, mw=.034), hub="#f7f7f7", shadow=False),
    _face("graphite", "Graphite", ("#bdbdbd", "#666666"), .055, ("#222222", "#303030"), "#f2f2f2",
          ("arabic", "sans_bold", .17, .73, 1.0), "block", _h("baton", "#f2f2f2", "#f2f2f2", hw=.055, mw=.045), hub="#f2f2f2", shadow=False),
    _face("minimal", "Minimal Black", ("#2f2f2f", "#0a0a0a"), .035, ("#171717", "#1d1d1d"), "#f7f7f7",
          ("none", "sans", 0, 0, 1.0), "hour", _h("baton", "#f7f7f7", "#f7f7f7", hw=.036, mw=.028), hub="#f7f7f7", shadow=False),
    _face("gold", "Gold Cream", ("#f8e28a", "#a47c1c"), .06, ("#e8d595", "#f5ebbd"), "#14110a",
          ("arabic", "sans_bold", .235, .735, 1.0), "min", _h("tapered", "#14110a", "#3a2f12", hw=.070, mw=.050), hub="#14110a"),
    _face("blue", "Blue Quartz", ("#3a74f5", "#0a2a95"), .10, ("#e9e9e9", "#ffffff"), "#0b0b0b",
          ("arabic", "serif", .23, .715, 1.0), "min", _h("outline", "#0b0b0b", "#0b0b0b", hw=.060, mw=.045, stripe="#ffffff"), hub="#0b0b0b"),
    _face("vintage", "Vintage Wood", ("#9d5e2c", "#3d1e0c"), .16, ("#e6cf9d", "#f2deb2"), "#17100a",
          ("roman", "serif_bold", .20, .70, 1.0), "rail", _h("spade", "#17100a", "#17100a", hw=.075, mw=.060, tail=.12, sw=.010), hub="#2a1a0c", ring=.48, bpos=.26),
    # ---- second photo set
    _face("rose", "Rose Serif", ("#262626", "#000000"), .10, ("#f5d6d6", "#fbe4e4"), "#111111",
          ("arabic", "serif", .25, .72, 1.0), "bar", _h("tapered", "#0d0d0d", "#e01b1b", hw=.075, mw=.062, ml=.76, tail=.13, sl=.86, st=.22), hub="#111111"),
    _face("glass", "Glass White", ("#767676", "#1c1c1c"), .075, ("#e6e6e6", "#ffffff"), "#363636",
          ("arabic", "sans_bold", .20, .70, 1.0), "bar", _h("tapered", "#161616", "#d8171e", hw=.065, mw=.05, ml=.80, sl=.88, st=.18), hub="#222222"),
    _face("arrows", "Minimal Arrows", ("#c4c4c4", "#9d9d9d"), .035, ("#f5f5f5", "#ffffff"), "#0b0b0b",
          ("quarters", "sans_bold", .21, .80, 1.0), "bar12", _h("arrow", "#ee82c6", "#ee82c6", hw=.13, mw=.13, hl=.50, ml=.66, tail=.0, nosec=True, hubr=.07,
                                                                 hcol="#ff8f7f", mcol="#ee82c6"), hub="#0b0b0b", flat=True),
    _face("class", "Classroom Red", ("#ff1f1f", "#e30000"), .055, ("#ffffff", "#ffffff"), "#111111",
          ("arabic", "sans", .15, .70, 1.0), "track", _h("cap", "#66ff00", "#1218ff", hw=.06, mw=.055, hl=.52, ml=.78, tail=.0, sw=.012, st=.0, hubr=.035,
                                                           hcol="#ffa51f", mcol="#66ff00"), hub="#66ff00", flat=True, shadow=False),
    _face("teach", "Teaching Yellow", ("#ffd400", "#ffd400"), .0, ("#ffd400", "#ffd400"), "#0a1a8c",
          ("arabic", "sans_bold", .205, .635, 1.0), "dots", _h("teardrop", "#0a1a8c", "#0a1a8c", hw=.15, mw=.12, hl=.46, ml=.78, tail=.0, nosec=True, hubr=.13,
                                                              hcol="#d32f2f", mcol="#0a1a8c"), hub="#d32f2f", flat=True, shadow=False,
          numcol="#d32f2f", outer=("sans", .078, .80, "#0a1a8c"), brand="#0a1a8c"),
    _face("pinkbow", "Pink Roman Bow", ("#f6cd7c", "#b9791f"), .12, ("#f7b9c3", "#fbcbd3"), "#5e1233",
          ("roman", "serif_bold", .17, .72, 1.0), "none", _h("spade", "#5a1230", "#5a1230", hw=.07, mw=.055, nosec=True, hubr=.045), hub="#5a1230",
          sc=.80, deco=("ribbons", "stars", "pearls", "bow"), ring=0, bpos=.26),
    _face("peach", "Peach Flat", ("#f08a6a", "#dd5a4c"), .09, ("#f9cfa6", "#f9cfa6"), "#9a2a32",
          ("quarters", "sans_bold", .17, .76, 1.0), "long", _h("tapered", "#a02a30", "#f2a735", hw=.06, mw=.045, hcol="#f0a330", mcol="#a02a30", hl=.46, ml=.72),
          hub="#f0a330", flat=True, shadow=False, sc=.86, quads=[(90, 270, "#f7c79c"), (270, 90, "#fde4c1")], deco=("sparkles", "stars")),
    _face("luxe", "Gold Luxe", ("#fbe08a", "#b07612"), .11, ("#f3e3c0", "#fbf1d8"), "#8f5d14",
          ("roman", "serif_bold", .17, .74, 1.0), "rail", _h("spade", "#c88a1c", "#d49a22", hw=.07, mw=.055, sw=.010, st=.10), hub="#c88a1c", sc=.90,
          deco=("ornaments",), bpos=.26),
    _face("quads", "Watercolor Quads", ("#17566b", "#17566b"), .03, ("#3aa0c8", "#3aa0c8"), "#ffffff",
          ("none", "sans", 0, 0, 1.0), "ovals", _h("tapered", "#0e2a43", "#ff4b2a", hw=.06, mw=.05, sw=.014, st=.18), hub="#f08a2a", flat=True, shadow=False,
          sc=.92, quads=[(180, 270, "#ffa53a"), (270, 360, "#fb6a5c"), (0, 180, "#3aa0c8")]),
    _face("pastel", "Pastel Bow", ("#a4c8de", "#6c9fbf"), .06, ("#eef3fb", "#ffffff"), "#6fa3c7",
          ("none", "sans", 0, 0, 1.0), "blocks12", _h("tapered", "#6fa3c7", "#7aa9c9", hw=.065, mw=.05, sw=.010, st=.22), hub="#e0b95a", sc=.84,
          tickcol="#f6b9cb", tickcol2="#e0b95a", deco=("sparkles", "bow")),
    _face("xmas", "Christmas Watercolor", ("#4d8fa6", "#3a7690"), .13, ("#f7eed7", "#fffaf0"), "#22305a",
          ("roman", "serif_bold", .17, .70, 1.0), "dots", _h("spade", "#223263", "#d94a4a", hw=.07, mw=.055, sw=.010), hub="#d9a43a", sc=.80,
          tickcol="#d94a4a", deco=("confetti", "baubles", "bow"), bpos=.26),
    _face("berry", "Berry Pink", ("#a8324a", "#b03a50"), .12, ("#f7c5c8", "#f9d2d4"), "#1d2a24",
          ("none", "sans", 0, 0, 1.0), "bar12", _h("baton", "#1d2a24", "#c9a227", hw=.055, mw=.04, sw=.010, st=.14), hub="#1d2a24", flat=True, sc=.86,
          deco=("confetti", "stars")),
    _face("clay", "Clay Blue", ("#8fb8e8", "#6f9fd8"), .20, ("#f08a62", "#f08a62"), "#f2c14e",
          ("none", "sans", 0, 0, 1.0), "dots12", _h("tapered", "#245c63", "#245c63", hw=.14, mw=.10, hl=.40, ml=.58, tail=.08, sw=.018, st=.0, hubr=.09),
          hub="#f2c14e", flat=True, sc=.86, tickcol="#f2c14e", tickcol2="#8fb8e8", deco=("confetti", "stars")),
    _face("oops", "Surprised Clock", ("#e9406a", "#c91f4e"), .13, ("#f9cc40", "#f9cc40"), "#1a1a1a",
          ("none", "sans", 0, 0, 1.0), "min", _h("baton", "#1a1a1a", "#1a1a1a", hw=.045, mw=.035, nosec=True, hubr=.05), hub="#1a1a1a", flat=True, sc=.74,
          deco=("drips", "face")),
]
FACE_BY_ID = {f["id"]: f for f in FACES}
FACE_IDS = set(FACE_BY_ID) | {"transparent"}
FACE_MENU = [(f["id"], f"{i + 1} · {f['name']}") for i, f in enumerate(FACES)] + [("transparent", "")]
DIAL_COLORS = {"black": (("#141414", "#1f1f1f"), "#f2f2f2"), "white": (("#ececec", "#ffffff"), "#141414"),
               "cream": (("#e9dcb0", "#f7eed0"), "#1c1710")}
DIALS = ("auto", "black", "white", "cream")
DIAL_KEYS = {"auto": "d_auto", "black": "c_black", "white": "c_white", "cream": "c_cream"}
HAVE_FACES = Image is not None and ImageDraw is not None and ImageFont is not None
_face_cache = {}


def face_spec(fid, override="auto"):
    sp = dict(FACE_BY_ID[fid])
    sp["hands"] = dict(sp["hands"])
    if override in DIAL_COLORS:
        dial, ink = DIAL_COLORS[override]
        sp.update(dial=dial, ink=ink, hub=ink, shadow=override != "black", quads=None, tickcol=None, tickcol2=None,
                  numcol=None, brand=None)
        sp["hands"].update(col=ink, hcol=None, mcol=None, sec="#e0332f",
                           stripe=dial[1] if sp["hands"]["style"] == "outline" else None)
        if sp["outer"]:
            sp["outer"] = sp["outer"][:3] + (ink,)
    return sp


# ---- decorations (drawn around / on the clock)
def _outline(d, pts, fill, line, w):
    d.polygon(pts, fill=fill)
    d.line(list(pts) + [pts[0]], fill=line, width=max(1, int(w)), joint="curve")


def _star(d, x, y, r, col, rot=0):
    pts = []
    for i in range(10):
        a = math.radians(rot + i * 36 - 90)
        rr = r if i % 2 == 0 else r * .45
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    d.polygon(pts, fill=col)


def _sparkle(d, x, y, r, col, w):
    for k in range(8):
        a = math.radians(k * 45)
        d.line([x + r * .3 * math.cos(a), y + r * .3 * math.sin(a), x + r * math.cos(a), y + r * math.sin(a)], fill=col, width=max(1, int(w)))


def _bow(d, x, y, w, col, dark):
    lw = w * .03
    _outline(d, [(x, y), (x - w, y - w * .55), (x - w * 1.05, y + w * .25)], col, dark, lw)
    _outline(d, [(x, y), (x + w, y - w * .55), (x + w * 1.05, y + w * .25)], col, dark, lw)
    _outline(d, [(x - w * .1, y), (x - w * .55, y + w * .9), (x - w * .28, y + w * .82), (x, y + w * .2)], col, dark, lw)
    _outline(d, [(x + w * .1, y), (x + w * .55, y + w * .9), (x + w * .28, y + w * .82), (x, y + w * .2)], col, dark, lw)
    d.ellipse([x - w * .2, y - w * .2, x + w * .2, y + w * .2], fill=col, outline=dark)


def _deco_back(d, deco, cx, cy, Rt, R, S, rng):
    if "confetti" in deco:
        cols = ["#e8624f", "#f2c14e", "#5aa6d6", "#8fd0b0", "#f08a62", "#e9406a"]
        for i in range(26):
            a = rng.uniform(0, 2 * math.pi)
            rr = rng.uniform(R * 1.12, Rt * .97)
            x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
            w, h, rot = Rt * rng.uniform(.03, .05), Rt * rng.uniform(.012, .02), rng.uniform(0, math.pi)
            pts = [(x + px * math.cos(rot) - py * math.sin(rot), y + px * math.sin(rot) + py * math.cos(rot))
                   for px, py in ((-w, -h), (w, -h), (w, h), (-w, h))]
            d.polygon(pts, fill=cols[i % len(cols)])
    if "stars" in deco:
        for ang, rr, sz in ((300, 1.12, .07), (62, 1.14, .06), (232, 1.13, .06), (126, 1.15, .07), (350, 1.10, .045), (190, 1.12, .045)):
            a = math.radians(ang)
            _star(d, cx + R * rr * math.sin(a), cy - R * rr * math.cos(a), Rt * sz, "#f3b73c", rot=ang / 3)
    if "sparkles" in deco:
        for ang, rr, sz, col in ((318, 1.16, .075, "#f5c76a"), (45, 1.17, .06, "#f0a35a"), (150, 1.15, .07, "#f3c46c"), (232, 1.15, .05, "#e98b5a")):
            a = math.radians(ang)
            _sparkle(d, cx + R * rr * math.sin(a), cy - R * rr * math.cos(a), Rt * sz, col, Rt * .006)
    if "drips" in deco:
        for dx, ln in ((-.62, .20), (-.38, .34), (-.14, .22), (.12, .50), (.38, .26), (.60, .16)):
            x = cx + R * dx
            w = R * .085
            y0, y1 = cy + R * .80, min(cy + R * (1.0 + ln), Rt * 2 * .5 + cy - S)
            d.rounded_rectangle([x - w / 2, y0, x + w / 2, y1], radius=w / 2, fill="#ffa31a")
    if "ribbons" in deco:
        w = R * .16
        for sgn in (-1, 1):
            p0, p1, p2 = (.25, -1.10), (1.55, -.35), (.95, 1.05)
            pts = []
            for k in range(26):
                u = k / 25
                bx = (1 - u) ** 2 * p0[0] + 2 * u * (1 - u) * p1[0] + u * u * p2[0]
                by = (1 - u) ** 2 * p0[1] + 2 * u * (1 - u) * p1[1] + u * u * p2[1]
                pts.append((cx + sgn * R * bx, cy + R * by))
            d.line(pts, fill="#ee8fa5", width=int(w), joint="curve")
            d.line(pts, fill="#f7b3c3", width=int(w * .35), joint="curve")


def _deco_front(d, deco, cx, cy, Rt, R, dr, bw, S, rng):
    if "pearls" in deco:
        rp = R - bw * .45
        for k in range(13):
            a = math.radians(108 + k * 12)
            x, y = cx + rp * math.sin(a), cy - rp * math.cos(a)
            r = R * (.04 + .02 * math.sin(math.pi * k / 12))
            d.ellipse([x - r, y - r, x + r, y + r], fill="#f8f3e4", outline="#d8ccaa")
    if "ornaments" in deco:
        for ang in (0, 90, 180, 270):
            a = math.radians(ang)
            x, y = cx + (R - bw * .5) * math.sin(a), cy - (R - bw * .5) * math.cos(a)
            rr = R * .07
            d.ellipse([x - rr, y - rr * .6, x + rr, y + rr * .6], fill="#e7b03a", outline="#8f5d14")
            d.ellipse([x - rr * .35, y - rr * .35, x + rr * .35, y + rr * .35], fill="#fbe08a", outline="#8f5d14")
    if "baubles" in deco:
        for ang, rr, col in ((315, 1.12, "#e8505a"), (45, 1.13, "#3d8aa8"), (150, 1.14, "#e8505a"), (215, 1.13, "#f0d060"), (255, 1.10, "#7aa9d6")):
            a = math.radians(ang)
            x, y = cx + R * rr * math.sin(a), cy - R * rr * math.cos(a)
            d.line([cx + R * .97 * math.sin(a), cy - R * .97 * math.cos(a), x, y], fill="#4b6a78", width=max(1, int(R * .012)))
            r = R * .075
            d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline="#ffffff")
    if "bow" in deco:
        _bow(d, cx, cy - R * 1.0, R * .30, "#ee8fa5", "#c45a76")
    if "face" in deco:
        for sx in (-1, 1):
            ex, ey = cx + sx * dr * .34, cy - dr * .12
            d.ellipse([ex - dr * .26, ey - dr * .34, ex + dr * .26, ey + dr * .34], fill="#eaf5fb", outline="#1a1a1a", width=max(1, int(dr * .03)))
            d.ellipse([ex - dr * .09 + sx * dr * .03, ey - dr * .14, ex + dr * .09 + sx * dr * .03, ey + dr * .16], fill="#1a1a1a")
        d.ellipse([cx - dr * .08, cy + dr * .36, cx + dr * .08, cy + dr * .56], fill="#3a1a14", outline="#1a1a1a")


def render_face(fid, D, override="auto"):
    """Static part of the clock (bezel, dial, ticks, numerals, decorations) as a D x D RGBA image"""
    key = (fid, D, override)
    if key in _face_cache:
        return _face_cache[key]
    sp = face_spec(fid, override)
    S = 3 if D <= 320 else 2
    N = D * S
    cx = cy = N / 2
    Rt = N / 2 - S
    R = Rt * sp["sc"]
    bw = sp["bw"] * R
    dr = R - bw
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rng = random.Random(11)
    _deco_back(d, sp["deco"], cx, cy, Rt, R, S, rng)
    if bw > 0:
        steps = max(2, int(bw))
        for i in range(steps):  # bezel: outer -> inner colour
            r = R - bw * i / steps
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=lerp_color(sp["bezel"][0], sp["bezel"][1], i / (steps - 1)))
    if sp["flat"]:
        d.ellipse([cx - dr, cy - dr, cx + dr, cy + dr], fill=sp["dial"][0])
    else:
        steps = max(8, min(int(dr), 140))
        for i in range(steps):  # dial: soft vignette (edge -> centre)
            r = dr * (1 - i / steps)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=lerp_color(sp["dial"][0], sp["dial"][1], i / (steps - 1)))
    for a0, a1, col in (sp["quads"] or []):
        d.pieslice([cx - dr, cy - dr, cx + dr, cy + dr], a0, a1, fill=col)
    if not sp["flat"]:
        sh = Image.new("RGBA", (N, N), (0, 0, 0, 0))  # inner shadow near the bezel
        sd = ImageDraw.Draw(sh)
        k = max(3, int(dr * .06))
        for i in range(k):
            r = dr - i
            sd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(0, 0, 0, int(70 * (1 - i / k) ** 2)), width=2)
        im = Image.alpha_composite(im, sh)
        d = ImageDraw.Draw(im)
    ink = sp["ink"]
    tcol = sp["tickcol"] or ink

    def pt(r, a):
        return cx + r * math.sin(a), cy - r * math.cos(a)

    def capsule(p1, p2, w, fill):
        d.line([p1, p2], fill=fill, width=max(1, int(w)))
        for p in (p1, p2):
            d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=fill)

    nk = sp["num"][0]
    kind = sp["ticks"]
    if kind == "rail":
        for rr in (.935, .965):
            d.ellipse([cx - dr * rr, cy - dr * rr, cx + dr * rr, cy + dr * rr], outline=ink, width=max(1, int(dr * .006)))
    if kind == "track":
        d.ellipse([cx - dr * .985, cy - dr * .985, cx + dr * .985, cy + dr * .985], fill="#dcdcff")
        d.ellipse([cx - dr * .865, cy - dr * .865, cx + dr * .865, cy + dr * .865], fill=sp["dial"][0])
    if sp["ring"]:
        rr = dr * sp["ring"]
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=ink, width=max(1, int(dr * .006)))
    for i in range(60):
        a, hr = math.radians(i * 6), i % 5 == 0
        n12 = i // 5
        if kind == "min":
            r1, r2, w = dr * (.90 if hr else .935), dr * .975, dr * (.014 if hr else .007)
        elif kind == "bar":
            r1, r2, w = (dr * .86, dr * .975, dr * .042) if hr else (dr * .945, dr * .975, dr * .008)
        elif kind == "rail":
            r1, r2, w = dr * (.90 if hr else .935), dr * .965, dr * (.016 if hr else .007)
        elif kind == "block":
            r1, r2, w = (dr * .90, dr * .975, dr * .035) if hr else (dr * .94, dr * .975, dr * .016)
        elif kind == "hour":
            if not hr:
                continue
            r1, r2, w = dr * .86, dr * .975, dr * .012
        elif kind == "track":
            r1, r2, w = (dr * .875, dr * .975, dr * .035) if hr else (dr * .90, dr * .96, dr * .014)
        elif kind == "long":
            if hr and n12 % 3:
                r1, r2, w = dr * .70, dr * .92, dr * .035
            elif hr:
                r1, r2, w = dr * .93, dr * .97, dr * .02
            else:
                r1, r2, w = dr * .91, dr * .95, dr * .01
        elif kind == "ovals":
            if not hr:
                continue
            capsule(pt(dr * .72, a), pt(dr * .90, a), dr * .045, "#ffffff")
            continue
        elif kind == "bar12":
            if not hr or (nk == "quarters" and n12 % 3 == 0):
                continue
            r1, r2, w = dr * .85, dr * .95, dr * .045
        elif kind == "dots":
            x, y = pt(dr * (.90 if sp["outer"] else .93), a)
            rr = dr * (.022 if hr else .015)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=tcol)
            continue
        elif kind == "dots12":
            if not hr:
                continue
            x, y = pt(dr * .76, a)
            rr = dr * .06
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=tcol if n12 % 2 == 0 else (sp["tickcol2"] or tcol))
            continue
        elif kind == "blocks12":
            if not hr:
                x, y = pt(dr * .93, a)
                rr = dr * .012
                d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=sp["tickcol2"] or tcol)
                continue
            x, y = pt(dr * .76, a)
            bw_, bh_ = dr * .15, dr * .10
            rot = math.radians(i * 6)
            pts = [(x + px * math.cos(rot) - py * math.sin(rot), y + px * math.sin(rot) + py * math.cos(rot))
                   for px, py in ((-bw_, -bh_), (bw_, -bh_), (bw_, bh_), (-bw_, bh_))]
            _outline(d, pts, tcol, "#eea4ba", dr * .008)
            continue
        else:  # "none"
            break
        d.line([pt(r1, a), pt(r2, a)], fill=tcol, width=max(1, int(w)))

    nk, nfont, nsize, nr, stretch = sp["num"]
    ncol = sp["numcol"] or ink
    if nk != "none":
        f = face_font(nfont, max(6, int(nsize * dr)))
        labels = ROMAN if nk == "roman" else [str(n) for n in range(1, 13)]
        for n in range(1, 13):
            if nk == "quarters" and n % 3:
                continue
            x, y = pt(nr * dr, math.radians(n * 30))
            text = labels[n - 1]
            if stretch == 1.0:
                try:
                    d.text((x, y), text, font=f, fill=ncol, anchor="mm")
                except Exception:
                    d.text((x, y), text, font=f, fill=ncol)
            else:  # horizontally stretched (wide) numerals
                bb = d.textbbox((0, 0), text, font=f)
                tw, th = bb[2] - bb[0] + 4, bb[3] - bb[1] + 4
                m = Image.new("L", (tw, th), 0)
                ImageDraw.Draw(m).text((2 - bb[0], 2 - bb[1]), text, font=f, fill=255)
                m = m.resize((int(tw * stretch), th), Image.LANCZOS)
                im.paste(Image.new("RGBA", m.size, ncol), (int(x - m.width / 2), int(y - m.height / 2)), m)
    if sp["outer"]:
        ofont, osize, orad, ocol = sp["outer"]
        f = face_font(ofont, max(6, int(osize * dr)))
        for n in range(1, 13):
            x, y = pt(orad * dr, math.radians(n * 30))
            d.text((x, y), str(n * 5), font=f, fill=ocol, anchor="mm")
    _deco_front(d, sp["deco"], cx, cy, Rt, R, dr, bw, S, rng)
    out = im.resize((D, D), Image.LANCZOS)
    if len(_face_cache) > 30:
        _face_cache.clear()
    _face_cache[key] = out
    return out


def _hand_poly(style, L, w, tail):
    if style == "stick":
        return [(-tail, -w / 2), (L, -w / 2), (L, w / 2), (-tail, w / 2)]
    if style == "tapered":
        return [(-tail, -w * .5), (0, -w * .55), (L, -w * .12), (L, w * .12), (0, w * .55), (-tail, w * .5)]
    if style == "spade":
        return [(-tail, -w * .2), (L * .40, -w * .2), (L * .54, -w * .9), (L * .67, -w * .2), (L, -w * .05),
                (L, w * .05), (L * .67, w * .2), (L * .54, w * .9), (L * .40, w * .2), (-tail, w * .2)]
    if style == "arrow":
        s = w * .09
        return [(-tail, -s), (L * .78, -s), (L * .78, -w * .5), (L, 0), (L * .78, w * .5), (L * .78, s), (-tail, s)]
    if style == "teardrop":
        return [(-tail, -w * .1), (0, -w * .5), (L * .3, -w * .42), (L * .8, -w * .14), (L, 0), (L * .8, w * .14),
                (L * .3, w * .42), (0, w * .5), (-tail, w * .1)]
    return [(-tail, -w / 2), (L * .92, -w / 2), (L, -w * .28), (L, w * .28), (L * .92, w / 2), (-tail, w / 2)]


def _place(pts, cx, cy, ang):
    s, c = math.sin(ang), math.cos(ang)
    return [(cx + x * s + y * c, cy - x * c + y * s) for x, y in pts]


def compose_clock(static, fid, override, now, flash=False, show_sec=True):
    """Static face + live hands + the small 'By Keerthi' brand text (always on top of the hands)"""
    sp = face_spec(fid, override)
    hs = sp["hands"]
    D = static.width
    S = 3 if D <= 320 else 2
    N = D * S
    c = N / 2
    dr = (N / 2 - S) * sp["sc"] * (1 - sp["bw"])
    layer = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    sec = now.second
    minute = now.minute + sec / 60
    hour = now.hour % 12 + minute / 60
    hcol = "#ff4d4d" if flash else (hs["hcol"] or hs["col"])
    mcol = "#ff4d4d" if flash else (hs["mcol"] or hs["col"])
    hands = [(hour * 30, hs["hl"], hs["hw"], hcol), (minute * 6, hs["ml"], hs["mw"], mcol)]
    off = max(1.0, D / 70) * S / 2
    if sp["shadow"]:
        for ang, L, w, _ in hands:
            d.polygon(_place(_hand_poly(hs["style"], L * dr, w * dr, hs["tail"] * dr), c + off, c + off * 1.4, math.radians(ang)), fill=(0, 0, 0, 60))
    for ang, L, w, color in hands:
        a = math.radians(ang)
        d.polygon(_place(_hand_poly(hs["style"], L * dr, w * dr, hs["tail"] * dr), c, c, a), fill=color)
        if hs["style"] == "cap":  # round-ended thick hands
            for x, y in _place([(L * dr - w * dr * .0, 0), (0, 0)], c, c, a):
                d.ellipse([x - w * dr / 2, y - w * dr / 2, x + w * dr / 2, y + w * dr / 2], fill=color)
        if hs["style"] == "outline" and hs["stripe"]:
            inner = [(x, y * .32) for x, y in _hand_poly("baton", L * dr * .90, w * dr, 0)]
            d.polygon(_place([(x + L * dr * .10, y) for x, y in inner], c, c, a), fill=hs["stripe"])
    if show_sec and not hs["nosec"]:
        a = math.radians(sec * 6)
        sw = hs["sw"] * dr
        d.polygon(_place(_hand_poly("stick", hs["sl"] * dr, sw, hs["st"] * dr), c, c, a), fill=hs["sec"])
        if hs["st"] > 0:
            tx, ty = _place([(-hs["st"] * dr, 0)], c, c, a)[0]
            d.ellipse([tx - sw * 1.8, ty - sw * 1.8, tx + sw * 1.8, ty + sw * 1.8], fill=hs["sec"])
    hr = dr * hs["hubr"]
    d.ellipse([c - hr, c - hr, c + hr, c + hr], fill=sp["hub"], outline=(0, 0, 0, 120), width=max(1, S // 2))
    out = Image.alpha_composite(static, layer.resize((D, D), Image.LANCZOS))
    if D >= 90:  # brand text: small, below the hub, drawn after the hands so it is never hidden
        px = max(7, int(D * .058))
        col = sp["brand"] or sp["ink"]
        rgb = tuple(int(col[i:i + 2], 16) for i in (1, 3, 5))
        ImageDraw.Draw(out).text((D / 2, D / 2 + dr / S * sp["bpos"]), "By Keerthi", font=face_font("sans_bold", px),
                                 fill=rgb + (225,), anchor="mm")
    return out


# ---------------------------------------------------------------- Small helpers
def fmt_hm(h, m):
    return f"{h}:{m:02d}"


def fmt12(dt):
    return f"{dt.hour % 12 or 12}:{dt.minute:02d} {'AM' if dt.hour < 12 else 'PM'}"


def fmt_cd(sec):
    sec = int(max(0, sec))
    d, r = divmod(sec, 86400)
    h, r = divmod(r, 3600)
    m, s = divmod(r, 60)
    return (f"{d}d " if d else "") + f"{h:02d}:{m:02d}:{s:02d}"


def when_text(minutes):
    h, m = divmod(int(minutes), 60)
    return T("in_hm", h=h, m=m) if h else T("in_m", m=m)


def startup_enabled():
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, APP_NAME)
            return True
    except OSError:
        return False


def set_startup(on):
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if on:
                cmd = f'"{sys.executable}"' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{os.path.abspath(__file__)}"'
                winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(k, APP_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


def make_icon(size=64):
    """Tray / exe icon (a small analog clock)"""
    if Image is None:
        return None
    k = 4
    S = size * k
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([S * .03, S * .03, S * .97, S * .97], fill=FACE, outline=RING, width=max(2, S // 22))
    c = S / 2
    for i in (0, 3, 6, 9):
        a = math.radians(i * 30 - 90)
        d.line([c + S * .36 * math.cos(a), c + S * .36 * math.sin(a), c + S * .43 * math.cos(a), c + S * .43 * math.sin(a)],
               fill="#f4f6ff", width=max(2, S // 28))
    for ang, ln, wd, col in ((300, .24, S // 20, "#f4f6ff"), (60, .34, S // 26, "#f4f6ff"), (150, .36, S // 44, SEC_COLOR)):
        a = math.radians(ang - 90)
        d.line([c, c, c + S * ln * math.cos(a), c + S * ln * math.sin(a)], fill=col, width=wd)
    d.ellipse([c - S * .035, c - S * .035, c + S * .035, c + S * .035], fill=SEC_COLOR)
    return im.resize((size, size), Image.LANCZOS)


def load_app_icon(size=64):
    """icon.ico (bundled) -> PIL image for the tray; falls back to a drawn clock"""
    if Image is not None:
        try:
            ico = Image.open(resource_path("icon.ico"))
            try:
                ico.size = (size, size)
            except Exception:
                pass
            return ico.convert("RGBA")
        except Exception as e:
            log(f"icon.ico could not be loaded: {e!r}")
    return make_icon(size)


def lerp_color(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_glass(c, w, h):
    c.delete("glass")
    half = max(1, h // 2)
    for y in range(0, h, 2):
        col = lerp_color(GLASS_TOP1, GLASS_TOP2, y / half) if y < half else lerp_color(GLASS_BOT1, GLASS_BOT2, (y - half) / max(1, h - half))
        c.create_rectangle(0, y, w, y + 2, fill=col, outline="", tags="glass")
    c.create_line(3, 1, w - 3, 1, fill=GLASS_HILITE, tags="glass")
    c.create_rectangle(0, 0, w - 1, h - 1, outline=GLASS_BORDER, tags="glass")
    c.tag_lower("glass")


def mkbutton(parent, text, cmd):
    return tk.Button(parent, text=text, command=cmd, bg=PANEL, fg=FG, activebackground="#45475a",
                     activeforeground=FG, relief="flat", padx=10, pady=5, font=F(10))


def mklabel(parent, text, size=11, color=FG, bold=False, **kw):
    return tk.Label(parent, text=text, bg=BG, fg=color, font=F(size, bold), **kw)


def mkcheck(parent, text, var, cmd):
    return tk.Checkbutton(parent, text=text, variable=var, command=cmd, bg=BG, fg=FG, selectcolor=PANEL,
                          activebackground=BG, activeforeground=FG, font=F(10), anchor="w", justify="left")


# ---------------------------------------------------------------- About and EULA text
ABOUT = """# About This App
Trading requires timing, patience, and clean execution. This utility was created to keep track of higher-timeframe candle intervals (M30, H1, H4), active market sessions, and killzone windows in one distraction-free view—with switchable analog and digital display modes.
## Key Purpose
- Stay alerted on candle closes and session transitions
- Reduce unnecessary screen fatigue between setups
- Keep essential time awareness clean and accessible

@Version|1.0.0
@Created by|Keerthi Dissanayake
Independent Trader & Developer
@Contact|keerthi1343@yahoo.com"""

EULA = """# END USER LICENSE AGREEMENT (EULA)
@Version|1.0.0   |   Last Updated: December 2026
@Developer|Keerthi Dissanayake (keerthi1343@yahoo.com)

!IMPORTANT — PLEASE READ CAREFULLY BEFORE INSTALLING OR USING THIS SOFTWARE.
By clicking "Accept" (or "I Agree") or installing, copying, or using this software application ("Software"), you agree to be bound by the terms of this End User License Agreement. If you do not agree to these terms, click "Reject" (or "Decline") and do not install or use the Software.
## 1. LICENSE GRANT
Subject to your compliance with this Agreement, Keerthi Dissanayake ("Developer") grants you a limited, non-exclusive, non-transferable, revocable license to install and use the Software on your personal or business device in accordance with the license tier provided to you.
## 2. RESTRICTIONS
You shall NOT:
- Copy, distribute, sublicense, rent, lease, or resell the Software to any third party without prior written permission from the Developer.
- Reverse engineer, decompile, disassemble, or attempt to extract the source code of the Software, except where expressly permitted by applicable law.
- Remove, alter, or obscure any copyright, trademark, or proprietary notices on or within the Software.
- Bypass or tamper with any licensing, activation, or security mechanisms of the Software.
## 3. INTELLECTUAL PROPERTY
The Software, including its design, code, interface, audio alerts, and documentation, is the intellectual property of Keerthi Dissanayake and is protected by applicable copyright laws and international treaties. No ownership rights are transferred to you under this Agreement.
## 4. TRADING & INFORMATIONAL DISCLAIMER
This Software is provided strictly as a time-tracking, session/killzone awareness, and candle-interval utility. It does not provide financial, investment, or trading advice, nor does it guarantee trading profits or prevent losses. Trading financial markets involves substantial risk, and you are solely responsible for your trading decisions and actions.
## 5. NO WARRANTY
The Software is provided "AS IS" and "AS AVAILABLE," without warranty of any kind, whether express or implied, including implied warranties of merchantability, fitness for a particular purpose, or non-infringement. The Developer does not warrant that the Software will operate uninterrupted or error-free across all systems or market conditions.
## 6. LIMITATION OF LIABILITY
To the maximum extent permitted by applicable law, Keerthi Dissanayake shall not be liable for any indirect, incidental, special, consequential, or punitive damages—including loss of profits, trading losses, loss of data, or business interruption—arising out of or related to the use or inability to use the Software.
## 7. TERMINATION
This license remains effective until terminated. Your rights under this Agreement will terminate automatically without notice if you fail to comply with any of its terms. Upon termination, you must cease all use of the Software and delete all copies in your possession.
## 8. CONTACT
For support, licensing inquiries, or questions regarding this Agreement, contact:
Keerthi Dissanayake
Email: keerthi1343@yahoo.com

By clicking "Accept", you acknowledge that you have read, understood, and agree to be bound by this End User License Agreement."""


# ---------------------------------------------------------------- Small floating windows
class Toast(tk.Toplevel):
    """Open / Closed notification (a small glass box)"""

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


class Tip(tk.Toplevel):
    """Shown above the clock on hover: transparent copyright text + a close button"""

    def __init__(self, app):
        super().__init__(app.root)
        self.attributes("-topmost", True)
        self.overrideredirect(True)
        self.attributes("-alpha", 0.94)
        self.configure(bg=KEY)
        try:
            self.attributes("-transparentcolor", KEY)
        except tk.TclError:
            pass
        f = tkfont.Font(family=NUM_FONT, size=-12, weight="bold")
        tw, bw = int(f.measure(COPYRIGHT)), 20
        self.w, self.h = tw + bw + 18, 24
        c = tk.Canvas(self, width=self.w, height=self.h, highlightthickness=0, bd=0, bg=KEY)
        c.pack()
        for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            c.create_text(4 + dx, self.h / 2 + dy, anchor="w", text=COPYRIGHT, fill=OUTLINE, font=f)
        c.create_text(4, self.h / 2, anchor="w", text=COPYRIGHT, fill="#f4f6ff", font=f)
        bx = tw + 14
        btn = c.create_rectangle(bx, 2, bx + bw, 2 + bw, fill="#3a1f2b", outline="#ff6b6b")
        cross = c.create_text(bx + bw / 2, 2 + bw / 2, text="✕", fill="#ff9aa8", font=f)
        for item in (btn, cross):
            c.tag_bind(item, "<Button-1>", lambda e: app.quit_app())
            c.tag_bind(item, "<Enter>", lambda e: c.itemconfig(btn, fill="#ff6b6b"))
            c.tag_bind(item, "<Leave>", lambda e: c.itemconfig(btn, fill="#3a1f2b"))
        c.bind("<Enter>", lambda e: app.tip_enter())
        c.bind("<Leave>", lambda e: app.tip_leave())
        self.geometry(f"{self.w}x{self.h}")


class TextWindow(tk.Toplevel):
    """Nicely formatted read-only text (About / EULA)"""

    def __init__(self, app, title, markup, w=680, h=660):
        super().__init__(app.root)
        self.title(title)
        self.geometry(f"{w}x{h}")
        self.configure(bg=BG)
        self.attributes("-topmost", bool(app.settings["topmost"]))
        wrap = tk.Frame(self, bg=BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=8)
        txt = tk.Text(wrap, wrap="word", bg=PANEL, fg=FG, relief="flat", padx=24, pady=18, font=(NUM_FONT, 11),
                      spacing3=6, cursor="arrow", insertwidth=0, borderwidth=0)
        sb = ttk.Scrollbar(wrap, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        txt.pack(side="left", fill="both", expand=True)
        txt.tag_configure("h1", font=(NUM_FONT, 18, "bold"), foreground=ACCENT, spacing3=10)
        txt.tag_configure("h2", font=(NUM_FONT, 12, "bold"), foreground=ACCENT, spacing1=14, spacing3=4)
        txt.tag_configure("b", lmargin1=22, lmargin2=40, spacing3=4)
        txt.tag_configure("lbl", font=(NUM_FONT, 11, "bold"), foreground="#a6adc8")
        txt.tag_configure("imp", font=(NUM_FONT, 11, "bold"), foreground="#f9e2af")
        txt.tag_configure("gap", font=(NUM_FONT, 4))
        for line in markup.split("\n"):
            if line.startswith("# "):
                txt.insert("end", line[2:] + "\n", "h1")
            elif line.startswith("## "):
                txt.insert("end", line[3:] + "\n", "h2")
            elif line.startswith("- "):
                txt.insert("end", "•  " + line[2:] + "\n", "b")
            elif line.startswith("@"):
                label, val = line[1:].split("|", 1)
                txt.insert("end", label + ":  ", "lbl")
                txt.insert("end", val + "\n")
            elif line.startswith("!"):
                txt.insert("end", line[1:] + "\n", "imp")
            elif not line.strip():
                txt.insert("end", "\n", "gap")
            else:
                txt.insert("end", line + "\n")
        txt.configure(state="disabled")
        mkbutton(self, T("b_close"), self.destroy).pack(pady=(0, 10))


# ---------------------------------------------------------------- Alarm window
class AlarmManager(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.settings = app.settings
        self.title(T("aw_title"))
        self.geometry("560x700")
        self.configure(bg=BG)
        self.attributes("-topmost", bool(self.settings["topmost"]))
        self.ui = {}
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        for key in "ABC":
            tab = tk.Frame(nb, bg=BG)
            nb.add(tab, text=T("tab_g", k=key))
            self.build_group_tab(tab, key)
        tab = tk.Frame(nb, bg=BG)
        nb.add(tab, text=T("tab_interval"))
        self.build_interval_tab(tab)

    # ---- repeating (every N minutes)
    def build_interval_tab(self, parent):
        iv = self.settings["interval"]
        mklabel(parent, T("iv_title"), 13, ACCENT, True).pack(pady=(18, 6))
        self.v_iv = tk.BooleanVar(value=bool(iv["on"]))
        mkcheck(parent, T("iv_enable"), self.v_iv, self.iv_changed).pack(pady=6)
        row = tk.Frame(parent, bg=BG)
        row.pack(pady=8)
        mklabel(row, T("iv_every")).pack(side="left")
        self.v_n = tk.StringVar(value=str(iv["n"]))
        sp = tk.Spinbox(row, from_=1, to=1440, width=6, textvariable=self.v_n, justify="center",
                        font=(NUM_FONT, 13), command=self.iv_changed)
        sp.pack(side="left", padx=8)
        sp.bind("<FocusOut>", lambda e: self.iv_changed())
        sp.bind("<Return>", lambda e: self.iv_changed())
        mklabel(row, T("iv_minutes")).pack(side="left")
        quick = tk.Frame(parent, bg=BG)
        quick.pack(pady=8)
        mklabel(quick, T("iv_quick")).pack(side="left", padx=(0, 6))
        for n, label in ((5, "5"), (10, "10"), (15, "15"), (30, "30 (M30)"), (60, "60 (H1)"), (240, "240 (H4)")):
            mkbutton(quick, label, lambda n=n: self.set_n(n)).pack(side="left", padx=3)
        mklabel(parent, T("iv_note"), 9, "#a6adc8", wraplength=500, justify="left").pack(padx=24, pady=10)
        vrow = tk.Frame(parent, bg=BG)
        vrow.pack(pady=8)
        mklabel(vrow, T("iv_vol")).pack(side="left")
        sc = tk.Scale(vrow, from_=0, to=100, orient="horizontal", length=200, bg=BG, fg=FG, highlightthickness=0,
                      troughcolor=PANEL, command=lambda v: iv.__setitem__("vol", int(float(v))))
        sc.set(iv["vol"])
        sc.bind("<ButtonRelease-1>", lambda e: self.app.save())
        sc.pack(side="left", padx=8)
        mkbutton(vrow, "▶ " + T("b_test"), lambda: self.app.play([("alarm", iv["vol"])])).pack(side="left")

    def set_n(self, n):
        self.v_n.set(str(n))
        self.iv_changed()

    def iv_changed(self):
        iv = self.settings["interval"]
        iv["on"] = bool(self.v_iv.get())
        try:
            iv["n"] = max(1, min(1440, int(self.v_n.get())))
        except ValueError:
            pass
        self.v_n.set(str(iv["n"]))
        self.app.save()

    # ---- fixed time groups
    def build_group_tab(self, parent, key):
        mklabel(parent, T("grp_" + key), 11, ACCENT, True, wraplength=500).pack(pady=(12, 2))
        mklabel(parent, T("alarm_sound_note"), 9, "#a6adc8").pack(pady=(0, 6))
        tree = ttk.Treeview(parent, columns=("t", "v", "o"), show="headings", height=12, selectmode="browse")
        for col, text, w in (("t", T("col_time"), 150), ("v", T("col_vol"), 130), ("o", T("col_on"), 90)):
            tree.heading(col, text=text)
            tree.column(col, width=w, anchor="center")
        tree.pack(fill="both", expand=True, padx=14, pady=8)
        btns = tk.Frame(parent, bg=BG)
        btns.pack(pady=2)
        items = (("➕ " + T("b_add"), lambda k=key: self.alarm_dialog(k)), ("✏ " + T("b_edit"), lambda k=key: self.edit_selected(k)),
                 ("🗑 " + T("b_del"), lambda k=key: self.delete_selected(k)), ("⏻ " + T("b_toggle"), lambda k=key: self.toggle_selected(k)),
                 ("▶ " + T("b_play"), lambda k=key: self.test_selected(k)))
        for i, (text, cmd) in enumerate(items):
            mkbutton(btns, text, cmd).grid(row=i // 3, column=i % 3, padx=4, pady=3, sticky="ew")
        bulk = tk.Frame(parent, bg=BG)
        bulk.pack(pady=(10, 12))
        mklabel(bulk, T("all_vol")).pack(side="left")
        scale = tk.Scale(bulk, from_=0, to=100, orient="horizontal", length=150, bg=BG, fg=FG, highlightthickness=0,
                         troughcolor=PANEL)
        scale.set(80)
        scale.pack(side="left", padx=6)
        mkbutton(bulk, T("b_apply"), lambda k=key: self.apply_all_volume(k)).pack(side="left")
        self.ui[key] = {"tree": tree, "bulk": scale}
        self.refresh_tree(key)

    def refresh_tree(self, key):
        tree = self.ui[key]["tree"]
        tree.delete(*tree.get_children())
        for i, a in enumerate(self.settings["groups"][key]["alarms"]):
            tree.insert("", "end", iid=str(i), values=(fmt_hm(a["h"], a["m"]) + "  " + T("ampm"), f"{a['vol']}%", "✔" if a["on"] else "✘"))

    def selected(self, key):
        sel = self.ui[key]["tree"].selection()
        if not sel:
            messagebox.showinfo(T("pick_title"), T("pick_first"), parent=self)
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
        if i is not None and messagebox.askyesno(T("confirm_title"), T("confirm_del"), parent=self):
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
        win.title(T("dlg_title"))
        win.configure(bg=BG)
        win.transient(self)
        win.resizable(False, False)
        win.attributes("-topmost", bool(self.settings["topmost"]))
        hv, mv, vv = tk.StringVar(value=str(cur["h"])), tk.StringVar(value=f"{cur['m']:02d}"), tk.IntVar(value=cur["vol"])
        frm = tk.Frame(win, bg=BG)
        frm.pack(padx=22, pady=16)
        mklabel(frm, T("dlg_hour")).grid(row=0, column=0, sticky="w", pady=6)
        tk.Spinbox(frm, from_=1, to=12, width=5, textvariable=hv, wrap=True, justify="center", font=(NUM_FONT, 12)).grid(row=0, column=1, padx=8)
        mklabel(frm, T("dlg_min")).grid(row=1, column=0, sticky="w", pady=6)
        tk.Spinbox(frm, from_=0, to=59, width=5, textvariable=mv, wrap=True, justify="center", format="%02.0f",
                   font=(NUM_FONT, 12)).grid(row=1, column=1, padx=8)
        mklabel(frm, T("dlg_vol")).grid(row=2, column=0, sticky="w", pady=6)
        tk.Scale(frm, from_=0, to=100, orient="horizontal", variable=vv, length=200, bg=BG, fg=FG, highlightthickness=0,
                 troughcolor=PANEL).grid(row=2, column=1, padx=8)
        mklabel(frm, T("dlg_note"), 9, "#a6adc8").grid(row=3, column=0, columnspan=2, pady=(6, 0))

        def do_save():
            try:
                h, m = int(hv.get()), int(mv.get())
                if not (1 <= h <= 12 and 0 <= m <= 59):
                    raise ValueError
            except ValueError:
                messagebox.showerror(T("err_title"), T("err_range"), parent=win)
                return
            for j, a in enumerate(g["alarms"]):
                if j != index and a["h"] == h and a["m"] == m:
                    messagebox.showerror(T("err_title"), T("err_dup"), parent=win)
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
        mkbutton(row, "▶ " + T("b_play"), lambda: self.app.play([("alarm", int(vv.get()))])).pack(side="left", padx=4)
        mkbutton(row, T("b_save"), do_save).pack(side="left", padx=4)
        mkbutton(row, T("b_cancel"), win.destroy).pack(side="left", padx=4)
        win.grab_set()


# ---------------------------------------------------------------- Country picker and Settings window
class CountryPicker(tk.Toplevel):
    def __init__(self, app, parent, on_pick):
        super().__init__(parent)
        self.on_pick = on_pick
        self.title(T("cp_title"))
        self.geometry("460x520")
        self.configure(bg=BG)
        self.attributes("-topmost", bool(app.settings["topmost"]))
        u = app.sync.utc()
        self.items = [(f"{n}   (UTC{fmt_off(tz_offset(k, u))})", n) for n, k in sorted(COUNTRIES)]
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=12, pady=(12, 6))
        mklabel(top, T("cp_search")).pack(side="left")
        self.v = tk.StringVar()
        self.v.trace_add("write", lambda *a: self.fill())
        ent = tk.Entry(top, textvariable=self.v, font=(NUM_FONT, 11))
        ent.pack(side="left", fill="x", expand=True, padx=8)
        ent.focus_set()
        mid = tk.Frame(self, bg=BG)
        mid.pack(fill="both", expand=True, padx=12)
        sb = ttk.Scrollbar(mid, orient="vertical")
        self.lb = tk.Listbox(mid, bg=PANEL, fg=FG, font=F(10), activestyle="none", selectbackground=ACCENT,
                             selectforeground=BG, yscrollcommand=sb.set, borderwidth=0, highlightthickness=0)
        sb.config(command=self.lb.yview)
        sb.pack(side="right", fill="y")
        self.lb.pack(side="left", fill="both", expand=True)
        self.lb.bind("<Double-Button-1>", self.pick)
        row = tk.Frame(self, bg=BG)
        row.pack(pady=10)
        mkbutton(row, T("b_select"), self.pick).pack(side="left", padx=4)
        mkbutton(row, T("b_close"), self.destroy).pack(side="left", padx=4)
        self.fill()

    def fill(self):
        q = self.v.get().strip().lower()
        self.shown = [i for i in self.items if q in i[0].lower()]
        self.lb.delete(0, "end")
        for label, _ in self.shown:
            self.lb.insert("end", label)

    def pick(self, e=None):
        sel = self.lb.curselection()
        if sel:
            self.on_pick(self.shown[sel[0]][1])
            self.destroy()


class SettingsWindow(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        s = app.settings
        self.title(T("set_title"))
        self.geometry("560x640")
        self.configure(bg=BG)
        self.attributes("-topmost", bool(s["topmost"]))
        pad = {"padx": 22}
        mklabel(self, T("set_title"), 14, ACCENT, True).pack(anchor="w", pady=(14, 6), **pad)

        mklabel(self, T("s_lang"), 11, FG, True).pack(anchor="w", pady=(8, 4), **pad)
        codes = list(LANGS)
        cb = ttk.Combobox(self, state="readonly", values=[LANGS[c][0] for c in codes], font=F(10), width=32)
        cb.set(LANGS[LANG][0])
        cb.pack(anchor="w", **pad)
        cb.bind("<<ComboboxSelected>>", lambda e: app.root.after(60, lambda: app.set_language(codes[cb.current()])))

        mklabel(self, T("s_country"), 11, FG, True).pack(anchor="w", pady=(16, 4), **pad)
        self.cur = mklabel(self, "", 10, "#a6adc8", wraplength=500, justify="left")
        self.cur.pack(anchor="w", **pad)
        row = tk.Frame(self, bg=BG)
        row.pack(anchor="w", pady=6, **pad)
        mkbutton(row, "🌍 " + T("s_pick"), self.choose).pack(side="left", padx=(0, 6))
        mkbutton(row, T("s_auto"), lambda: self.set_country(None)).pack(side="left")
        mklabel(self, T("s_note_tz"), 9, "#a6adc8", wraplength=500, justify="left").pack(anchor="w", **pad)
        if zinfo("Asia/Colombo") is None:
            mklabel(self, T("s_nodata"), 9, "#f9e2af", wraplength=500, justify="left").pack(anchor="w", pady=4, **pad)

        mklabel(self, "", 4).pack()
        self.vars = {}
        for key, label, cmd in (("startup", "s_startup", self.on_startup), ("alarms_on", "s_alarms_on", self.on_flag("alarms_on")),
                                ("notify", "s_notify_on", self.on_notify), ("sess_sound", "s_sess_sound", self.on_flag("sess_sound")),
                                ("countdown", "s_countdown", self.on_flag("countdown"))):
            self.vars[key] = tk.BooleanVar(value=startup_enabled() if key == "startup" else bool(s[key]))
            mkcheck(self, T(label), self.vars[key], cmd).pack(anchor="w", pady=3, **pad)
        mklabel(self, f"Status  -  tray icon: {STATUS['tray']}   |   clock faces: {'ok' if HAVE_FACES else 'unavailable'}   |   "
                      f"time zones: {'ok' if zinfo('Asia/Colombo') else 'PC fallback'}   |   v{VERSION}", 8, "#7f849c",
                wraplength=500, justify="left").pack(anchor="w", padx=22, pady=(14, 0))
        mkbutton(self, T("b_close"), self.destroy).pack(pady=14)
        self.refresh()

    def refresh(self):
        self.cur.config(text=T("s_current", z=self.app.zone_desc()))

    def choose(self):
        CountryPicker(self.app, self, self.set_country)

    def set_country(self, name):
        self.app.set_country(name)
        self.refresh()

    def on_startup(self):
        want = bool(self.vars["startup"].get())
        if not set_startup(want):
            messagebox.showerror(T("err_title"), T("s_startup_err"), parent=self)
            self.vars["startup"].set(startup_enabled())
        elif self.app.tray and self.app.tray.icon:
            self.app.tray.icon.update_menu()

    def on_notify(self):
        self.app.v_notify.set(bool(self.vars["notify"].get()))
        self.app.apply_notify()

    def on_flag(self, key):
        def run():
            self.app.settings[key] = bool(self.vars[key].get())
            self.app.save()
        return run


# ---------------------------------------------------------------- Sessions / Killzones window
class SessionManager(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.s = app.settings
        self.n = 0
        self.title(T("sw_title"))
        self.geometry("880x700")
        self.configure(bg=BG)
        self.attributes("-topmost", bool(self.s["topmost"]))
        mklabel(self, T("sw_title"), 13, ACCENT, True).pack(pady=(12, 2))
        self.note = mklabel(self, "", 9, "#a6adc8", wraplength=820)
        self.note.pack(padx=12)
        self.dst = mklabel(self, "", 9, "#a6e3a1")
        self.dst.pack(pady=(2, 0))
        cols = (("n", T("col_name"), 165), ("k", T("col_type"), 75), ("m", T("col_market"), 120), ("l", T("col_your"), 180),
                ("s", T("col_status"), 250), ("o", T("col_on"), 50))
        self.tree = ttk.Treeview(self, columns=[c[0] for c in cols], show="headings", height=9, selectmode="browse")
        for cid, text, w in cols:
            self.tree.heading(cid, text=text)
            self.tree.column(cid, width=w, anchor="w" if cid in "ns" else "center")
        self.tree.pack(fill="x", padx=12, pady=10)
        btns = tk.Frame(self, bg=BG)
        btns.pack()
        for i, (text, cmd) in enumerate((("✏ " + T("b_edit_time"), self.edit), ("⏻ " + T("b_toggle"), self.toggle),
                                         ("▶ " + T("b_test2"), self.test), ("↺ " + T("b_reset"), self.reset))):
            mkbutton(btns, text, cmd).grid(row=i // 2, column=i % 2, padx=4, pady=3, sticky="ew")
        for key, label, snd in (("session_vol", "vol_session", "session"), ("kill_vol", "vol_kill", "kill")):
            row = tk.Frame(self, bg=BG)
            row.pack(pady=(10, 0))
            mklabel(row, T(label)).pack(side="left")
            sc = tk.Scale(row, from_=0, to=100, orient="horizontal", length=180, bg=BG, fg=FG, highlightthickness=0,
                          troughcolor=PANEL, command=lambda v, k=key: self.s.__setitem__(k, int(float(v))))
            sc.set(self.s[key])
            sc.bind("<ButtonRelease-1>", lambda e: self.app.save())
            sc.pack(side="left", padx=6)
            mkbutton(row, "▶", lambda k=key, sn=snd: self.app.play([(sn, self.s[k])])).pack(side="left")
        chk = tk.Frame(self, bg=BG)
        chk.pack(pady=12)
        self.v_notify = tk.BooleanVar(value=bool(self.s["notify"]))
        self.v_cd = tk.BooleanVar(value=bool(self.s["countdown"]))
        mkcheck(chk, T("cb_notify"), self.v_notify, self.on_notify).pack(side="left", padx=14)
        mkcheck(chk, T("cb_countdown"), self.v_cd, self.on_countdown).pack(side="left", padx=14)
        mklabel(self, T("sw_footer"), 9, "#a6adc8", wraplength=820).pack(padx=12)
        self.refresh()
        self.tick()

    def on_notify(self):
        self.app.v_notify.set(bool(self.v_notify.get()))
        self.app.apply_notify()

    def on_countdown(self):
        self.s["countdown"] = bool(self.v_cd.get())
        self.app.save()
        self.tick(once=True)

    def span_text(self, e, u):
        d = (u + timedelta(hours=tz_offset(e["tz"], u))).date()
        s, en = entry_span(e, d)
        sl, el = to_zone(s, self.app.disp_key), to_zone(en, self.app.disp_key)
        return f"{fmt12(sl)} – {fmt12(el)}" + (" (+1)" if el.date() > sl.date() else "")

    def status_text(self, e, u):
        st = entry_status(e, u) if e["on"] else None
        if st is None:
            return "—"
        if self.s["countdown"]:
            return T("st_open", t=fmt_cd(st[1])) if st[0] == "open" else T("st_closed", t=fmt_cd(st[1]))
        return T("st_open_plain") if st[0] == "open" else T("st_closed_plain")

    def dst_text(self, u):
        def one(tz):
            return f"{T('dst_on') if is_dst(tz, u) else T('dst_off')} (UTC{fmt_off(tz_offset(tz, u))})"
        return T("dst_line", ny=one("NY"), ldn=one("London"), syd=one("Sydney"))

    def refresh(self):
        u = self.app.sync.utc()
        self.note.config(text=T("sw_note", zone=self.app.zone_desc()))
        sel = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for i, e in enumerate(self.s["entries"]):
            self.tree.insert("", "end", iid=str(i), values=(
                e["name"], T("type_session") if e["kind"] == "session" else T("type_kill"), f"{e['start']}–{e['end']}",
                self.span_text(e, u), self.status_text(e, u), "✔" if e["on"] else "✘"))
        if sel:
            self.tree.selection_set(sel[0])

    def tick(self, once=False):
        try:
            if not self.winfo_exists():
                return
            u = self.app.sync.utc()
            for i, e in enumerate(self.s["entries"]):
                self.tree.set(str(i), "s", self.status_text(e, u))
            self.dst.config(text=self.dst_text(u))
            self.v_cd.set(bool(self.s["countdown"]))
            self.v_notify.set(bool(self.s["notify"]))
            if once:
                return
            self.n += 1
            if self.n % 60 == 0:  # DST / time changes are picked up automatically
                self.refresh()
            self.after(1000, self.tick)
        except tk.TclError:
            pass

    def selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(T("pick_title"), T("pick_first"), parent=self)
            return None
        return int(sel[0])

    def toggle(self):
        i = self.selected()
        if i is not None:
            self.s["entries"][i]["on"] = not self.s["entries"][i]["on"]
            self.app.save()
            self.refresh()

    def test(self):
        i = self.selected()
        if i is not None:
            self.app.test_entry(self.s["entries"][i])

    def reset(self):
        if messagebox.askyesno(T("reset_title"), T("reset_q"), parent=self):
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
        mklabel(frm, T("edit_hint", name=e["name"], tz=IANA.get(e["tz"], e["tz"])), 10, ACCENT, True, wraplength=320).grid(
            row=0, column=0, columnspan=2, pady=(0, 8))
        for r, (text, var) in enumerate(((T("start"), sv), (T("end"), ev)), start=1):
            mklabel(frm, text).grid(row=r, column=0, sticky="w", pady=6)
            tk.Entry(frm, textvariable=var, width=8, justify="center", font=(NUM_FONT, 12)).grid(row=r, column=1, padx=8)

        def do_save():
            try:
                a, b = parse_hm(sv.get()), parse_hm(ev.get())
            except Exception:
                messagebox.showerror(T("err_title"), T("err_hm"), parent=win)
                return
            e["start"], e["end"] = f"{a[0]:02d}:{a[1]:02d}", f"{b[0]:02d}:{b[1]:02d}"
            self.app.save()
            self.refresh()
            win.destroy()

        row = tk.Frame(win, bg=BG)
        row.pack(pady=(0, 16))
        mkbutton(row, T("b_save"), do_save).pack(side="left", padx=4)
        mkbutton(row, T("b_cancel"), win.destroy).pack(side="left", padx=4)
        win.grab_set()


# ---------------------------------------------------------------- Clock window geometry helpers
def digital_h(d):
    return max(26, int(d * 0.30))


def window_size(s):
    m, d = s["mode"], s["d"]
    if m == "analog":
        return d, d
    if m == "digital":
        return s["dw"], s["dh"]
    return d, d + 4 + digital_h(d)


def rrect(x0, y0, x1, y1, r):
    return [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]


# ---------------------------------------------------------------- System tray
class Tray:
    def __init__(self, app):
        self.icon = None
        q = app.cmdq

        def txt(key):
            return lambda item: T(key)

        def act(cmd):
            return lambda icon, item: q.put(cmd)

        menu = pystray.Menu(
            pystray.MenuItem(txt("tray_toggle"), act("toggle"), default=True),
            pystray.MenuItem(txt("m_settings"), act("settings")),
            pystray.MenuItem(txt("m_alarms"), act("alarms")),
            pystray.MenuItem(txt("m_sessions"), act("sessions")),
            pystray.MenuItem(txt("s_startup"), act("startup"), checked=lambda item: startup_enabled()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(txt("m_about"), act("about")),
            pystray.MenuItem(txt("m_eula"), act("eula")),
            pystray.MenuItem(txt("m_close"), act("exit")))
        self.icon = pystray.Icon("forex_clock_by_keerthi", load_app_icon(64), APP_NAME, menu)
        self.icon.run_detached()

    def refresh(self):
        try:
            self.icon.update_menu()
        except Exception:
            pass

    def stop(self):
        try:
            self.icon.stop()
        except Exception:
            pass


# ---------------------------------------------------------------- Main clock window
class ClockApp:
    def __init__(self, root):
        self.root = root
        self.settings = load_settings()
        set_lang(self.settings["lang"])
        self.disp_key = COUNTRY_TZ.get(self.settings["country"])
        self.sync = TimeSync()
        self.sync.start()
        self.cmdq = queue.Queue()
        self.ringing_until = self.sound_until = 0
        self.wins = {}
        self.toasts = []
        self.drag = None
        self.hover = False
        self.tip = self.tip_job = self.hide_job = None
        self.phase = 0
        self.last_text = ""
        self.last_sec = -1
        self.acx = self.acy = self.aR = None
        self.dig_text = None
        self.dig_shadows = []

        s = self.settings
        root.title(APP_NAME)
        try:
            root.iconbitmap(default=resource_path("icon.ico"))
        except Exception as e:
            log(f"iconbitmap: {e!r}")
        root.overrideredirect(True)
        root.configure(bg=KEY)
        l, t, r, b = self.work_area()
        w, h = window_size(s)
        x = s["x"] if s["x"] is not None else r - w - 24
        y = s["y"] if s["y"] is not None else t + 24
        x, y = self.fit_to_screen(int(x), int(y), w, h, snap=False)
        root.geometry(f"{w}x{h}+{x}+{y}")
        root.attributes("-alpha", s["alpha"] / 100)
        root.attributes("-topmost", bool(s["topmost"]))
        try:
            root.attributes("-transparentcolor", KEY)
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
        self.v_face = tk.StringVar(value=s["face"])
        self.v_dial = tk.StringVar(value=s["dial"])
        self.face_item = self.face_static = self.face_photo = None

        st = ttk.Style()
        st.theme_use("clam")
        st.configure("TNotebook", background=BG, borderwidth=0)
        st.configure("TNotebook.Tab", background=PANEL, foreground=FG, padding=(14, 6), font=F(10))
        st.map("TNotebook.Tab", background=[("selected", ACCENT)], foreground=[("selected", BG)])
        st.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG, rowheight=26, font=F(10), borderwidth=0)
        st.configure("Treeview.Heading", background=BG, foreground=ACCENT, font=F(10, True))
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
        self.tray = None
        if pystray is not None and Image is not None:
            try:
                self.tray = Tray(self)
                STATUS["tray"] = "active"
            except Exception as e:
                log(f"tray failed: {e!r}")
                STATUS["tray"] = "failed: " + repr(e)
        else:
            STATUS["tray"] = "unavailable: " + (TRAY_ERR or "Pillow missing")
            log("tray " + STATUS["tray"])
        self.last_key = self.minute_key(self.now())
        self.tick()
        root.protocol("WM_DELETE_WINDOW", self.quit_app)

    # ------------------------------------------------ time in the selected country
    def now(self):
        return to_zone(self.sync.utc(), self.disp_key)

    def zone_desc(self):
        if not self.disp_key:
            return T("s_pc_tz")
        u = self.sync.utc()
        return f"{self.settings['country']}  [{self.disp_key}, UTC{fmt_off(tz_offset(self.disp_key, u))}]"

    def set_country(self, name):
        self.settings["country"] = name
        self.disp_key = COUNTRY_TZ.get(name)
        self.save()
        self.last_key = self.minute_key(self.now())
        self.last_sec = -1
        w = self.wins.get("sessions")
        if w is not None and w.winfo_exists():
            w.refresh()

    # ------------------------------------------------ screen edges (magnet)
    def work_area(self):
        try:
            import ctypes
            from ctypes import wintypes
            r = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(r), 0):  # SPI_GETWORKAREA
                return r.left, r.top, r.right, r.bottom
        except Exception:
            pass
        return 0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight()

    def fit_to_screen(self, x, y, w, h, snap=True):
        l, t, r, b = self.work_area()
        x, y = max(l, min(x, r - w)), max(t, min(y, b - h))  # never outside the screen
        if snap:
            if x - l <= SNAP:
                x = l
            elif r - (x + w) <= SNAP:
                x = r - w
            if y - t <= SNAP:
                y = t
            elif b - (y + h) <= SNAP:
                y = b - h
        return x, y

    # ------------------------------------------------ drawing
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
        self.face_item = None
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
        self.render(self.now())
        if self.hover:
            self.show_grip()

    def draw_analog(self, D, col):
        c, s = self.canvas, self.settings
        cx = cy = D / 2
        R = D / 2 - 2
        self.acx, self.acy, self.aR = cx, cy, R
        if self.use_face_image():  # photo-style face (anti-aliased image)
            self.face_static = render_face(s["face"], D, s["dial"])
            self.face_item = c.create_image(0, 0, anchor="nw", tags="static")
            return
        ring = max(1, round(D / 70))
        if s["bg"]:
            c.create_oval(cx - R, cy - R, cx + R, cy + R, fill=FACE, outline=RING, width=ring, tags="static")
        else:
            c.create_oval(cx - R, cy - R, cx + R, cy + R, fill="#000000", stipple="gray12", outline=RING, width=ring, tags="static")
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
        for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            self.dig_shadows.append(c.create_text(cx + dx, cy + dy, text="", fill=OUTLINE, font=self.font, tags="static"))
        self.dig_text = c.create_text(cx, cy, text="", fill=col, font=self.font, tags="static")

    def use_face_image(self):
        return HAVE_FACES and self.settings["face"] in FACE_BY_ID

    def paint_face(self, now):
        s = self.settings
        img = compose_clock(self.face_static, s["face"], s["dial"], now, bool(self.phase), bool(s["seconds"]))
        buf = io.BytesIO()
        img.save(buf, "PNG", compress_level=1)
        self.face_photo = tk.PhotoImage(data=base64.b64encode(buf.getvalue()).decode("ascii"))
        self.canvas.itemconfig(self.face_item, image=self.face_photo)

    def draw_hands(self, now):
        c, s = self.canvas, self.settings
        if self.face_item is not None:
            self.paint_face(now)
            return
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

    # ------------------------------------------------ hover: copyright text + close button
    def on_enter(self, e):
        self.hover = True
        self.cancel_hide()
        self.show_grip()
        self.canvas.focus_set()
        if self.tip is None and self.tip_job is None:
            self.tip_job = self.root.after(250, self.show_tip)

    def on_leave(self, e):
        self.hover = False
        self.hide_grip()
        if self.tip_job is not None:
            self.root.after_cancel(self.tip_job)
            self.tip_job = None
        self.schedule_hide()

    def tip_enter(self):
        self.cancel_hide()

    def tip_leave(self):
        self.schedule_hide()

    def schedule_hide(self):
        self.cancel_hide()
        self.hide_job = self.root.after(400, self.cancel_tip)

    def cancel_hide(self):
        if self.hide_job is not None:
            self.root.after_cancel(self.hide_job)
            self.hide_job = None

    def show_tip(self):
        self.tip_job = None
        if not self.hover:
            return
        if self.tip is None or not self.tip.winfo_exists():
            self.tip = Tip(self)
        self.place_tip()

    def cancel_tip(self):
        self.hide_job = None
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
        l, top, rt, b = self.work_area()
        x = min(max(r.winfo_x() + r.winfo_width() // 2 - t.w // 2, l), rt - t.w)
        y = r.winfo_y() - t.h - 2
        if y < top:
            y = r.winfo_y() + r.winfo_height() + 2
        t.geometry(f"{t.w}x{t.h}+{x}+{y}")

    # ------------------------------------------------ drag, resize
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
        kind = "grip" if "grip" in self.canvas.gettags("current") else ("edge" if any(edges) else "move")
        self.drag = {"mx": e.x_root, "my": e.y_root, "x": r.winfo_x(), "y": r.winfo_y(), "w": r.winfo_width(),
                     "h": r.winfo_height(), "edges": edges, "kind": kind, "moved": False}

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
            x, y = self.fit_to_screen(d["x"] + dx, d["y"] + dy, d["w"], d["h"])  # sticks to edges like a magnet
            self.root.geometry(f"+{x}+{y}")
            self.place_toasts()
            self.place_tip()
        elif d["kind"] == "grip":
            D = max(MIN_D, min(MAX_D, int((e.x_root - d["x"] + e.y_root - d["y"]) / 2 / 0.8536)))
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
            if d["kind"] != "move":
                self.apply_size()
            s["x"], s["y"] = r.winfo_x(), r.winfo_y()
            self.save()
        elif self.ringing_until or time.time() < self.sound_until:
            self.stop_alarm()

    def on_wheel(self, e):
        step = 1 if e.delta > 0 else -1
        f, s = 1.08 ** step, self.settings
        if s["mode"] == "digital":
            s["dw"], s["dh"] = max(MIN_DW, int(s["dw"] * f)), max(MIN_DH, int(s["dh"] * f))
        else:
            nd = int(round(s["d"] * f))
            s["d"] = max(MIN_D, min(MAX_D, nd if nd != s["d"] else s["d"] + step))
        self.apply_size()
        self.save()

    def apply_size(self):
        w, h = window_size(self.settings)
        x, y = self.fit_to_screen(self.root.winfo_x(), self.root.winfo_y(), w, h, snap=False)
        self.root.geometry(f"{w}x{h}+{x}+{y}")
        self.root.update_idletasks()

    def remember_geometry(self):
        self.settings["x"], self.settings["y"] = self.root.winfo_x(), self.root.winfo_y()
        self.save()

    # ------------------------------------------------ right-click menu
    def next_alarm_text(self, now):
        cur = now.hour * 60 + now.minute
        best = None
        for g in self.settings["groups"].values():
            for a in g["alarms"]:
                if a["on"]:
                    base = (a["h"] % 12) * 60 + a["m"]
                    for cand in (base, base + 720):
                        d = (cand - cur) % 1440 or 1440
                        if best is None or d < best[0]:
                            best = (d, fmt_hm(a["h"], a["m"]))
        iv = self.settings["interval"]
        if iv["on"]:
            d = iv["n"] - (cur % iv["n"])
            if best is None or d < best[0]:
                best = (d, f"/{iv['n']}m")
        if best is None or not self.settings["alarms_on"]:
            return T("no_alarm")
        return T("next_alarm", t=best[1], when=when_text(best[0]))

    def next_event_text(self):
        u = self.sync.utc()
        ev = next_event(self.settings["entries"], u)
        if not ev:
            return T("no_event")
        return T("next_event", name=ev[1], what=ev[2], when=when_text((ev[0] - u).total_seconds() // 60))

    def show_menu(self, e):
        self.cancel_tip()
        f = F(10)
        m = tk.Menu(self.root, tearoff=0, font=f)
        m.add_command(label=self.next_alarm_text(self.now()), state="disabled")
        m.add_command(label=self.next_event_text(), state="disabled")
        m.add_command(label=self.sync.text(), state="disabled")
        m.add_separator()
        m.add_command(label="🔇 " + T("stop_sound"), command=self.stop_alarm,
                      state="normal" if (self.ringing_until or time.time() < self.sound_until) else "disabled")
        m.add_command(label="🔔 " + T("m_alarms"), command=self.open_alarms)
        m.add_command(label="📈 " + T("m_sessions"), command=self.open_sessions)
        m.add_command(label="⚙ " + T("m_settings"), command=self.open_settings)
        m.add_command(label="🔄 " + T("m_sync"), command=lambda: self.sync.wake.set())
        m.add_separator()
        sm = tk.Menu(m, tearoff=0, font=f)
        for val, key in (("analog", "v_analog"), ("digital", "v_digital"), ("both", "v_both")):
            sm.add_radiobutton(label=T(key), variable=self.v_mode, value=val, command=self.apply_mode)
        m.add_cascade(label="🕒 " + T("m_view"), menu=sm)
        if HAVE_FACES:
            fm = tk.Menu(m, tearoff=0, font=f)
            for n, (fid, name) in enumerate(FACE_MENU):
                fm.add_radiobutton(label=name or T("f_transparent"), variable=self.v_face, value=fid,
                                   command=self.apply_face, columnbreak=(n == 13))
            m.add_cascade(label="🕰 " + T("m_face"), menu=fm)
            dm = tk.Menu(m, tearoff=0, font=f)
            for did in DIALS:
                dm.add_radiobutton(label=T(DIAL_KEYS[did]), variable=self.v_dial, value=did, command=self.apply_face)
            m.add_cascade(label="🎨 " + T("m_dial"), menu=dm)
        m.add_checkbutton(label="🔲 " + T("m_bg"), variable=self.v_bg, command=self.apply_bg)
        sz = tk.Menu(m, tearoff=0, font=f)
        for key, d in SIZE_PRESETS:
            sz.add_command(label=T(key), command=lambda d=d: self.set_preset(d))
        m.add_cascade(label="📏 " + T("m_size"), menu=sz)
        m.add_checkbutton(label="📌 " + T("m_top"), variable=self.v_top, command=self.apply_topmost)
        m.add_checkbutton(label=T("m_24h"), variable=self.v_24, command=self.apply_format)
        m.add_checkbutton(label=T("m_sec"), variable=self.v_sec, command=self.apply_format)
        sub = tk.Menu(m, tearoff=0, font=f)
        for p in ALPHAS:
            sub.add_radiobutton(label=f"{p}%", variable=self.v_alpha, value=p, command=self.apply_alpha)
        m.add_cascade(label="🪟 " + T("m_opacity"), menu=sub)
        sub2 = tk.Menu(m, tearoff=0, font=f)
        for name in TEXT_COLORS:
            sub2.add_radiobutton(label=T("c_" + name), variable=self.v_color, value=name, command=self.apply_color)
        m.add_cascade(label="🎨 " + T("m_color"), menu=sub2)
        m.add_separator()
        m.add_command(label="ℹ " + T("m_about"), command=self.open_about)
        m.add_command(label="📄 " + T("m_eula"), command=self.open_eula)
        m.add_command(label="✖ " + T("m_close"), command=self.quit_app)
        try:
            m.tk_popup(e.x_root, e.y_root)
        finally:
            m.grab_release()

    def apply_mode(self):
        self.settings["mode"] = self.v_mode.get()
        self.apply_size()
        self.relayout()
        self.save()

    def apply_face(self):
        self.settings["face"] = self.v_face.get()
        self.settings["dial"] = self.v_dial.get()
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

    # ------------------------------------------------ windows
    def open_win(self, name, factory):
        w = self.wins.get(name)
        if w is not None and w.winfo_exists():
            w.deiconify()
            w.lift()
            return
        self.wins[name] = factory()

    def open_alarms(self):
        self.open_win("alarms", lambda: AlarmManager(self))

    def open_sessions(self):
        self.open_win("sessions", lambda: SessionManager(self))

    def open_settings(self):
        self.open_win("settings", lambda: SettingsWindow(self))

    def open_about(self):
        self.open_win("about", lambda: TextWindow(self, T("m_about"), ABOUT, 640, 560))

    def open_eula(self):
        self.open_win("eula", lambda: TextWindow(self, T("m_eula"), EULA, 720, 700))

    def set_language(self, code):
        set_lang(code)
        self.settings["lang"] = LANG
        self.save()
        for w in list(self.wins.values()):
            try:
                w.destroy()
            except tk.TclError:
                pass
        self.wins.clear()
        if self.tray:
            self.tray.refresh()
        self.open_settings()

    def apply_startup_toggle(self):
        set_startup(not startup_enabled())
        if self.tray:
            self.tray.refresh()

    # ------------------------------------------------ sound and notifications
    def play(self, items):
        self.sound_until = time.time() + play_sequence(self.root, items)

    def notify(self, name, status, kind):
        if self.settings["notify"]:
            self.toasts.append(Toast(self, name, status, kind))
            self.place_toasts()

    def place_toasts(self):
        if not self.toasts:
            return
        r = self.root
        l, top, rt, bt = self.work_area()
        mx, my, mw, mh = r.winfo_x(), r.winfo_y(), r.winfo_width(), r.winfo_height()
        down = my + mh + 8 + sum(t.h + 6 for t in self.toasts) <= bt - 10
        y = my + mh + 8 if down else my - 8
        for t in self.toasts:
            x = min(max(mx + mw - t.w, l), rt - t.w)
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

    # ------------------------------------------------ clock tick, alarms, events
    @staticmethod
    def minute_key(now):
        return (now.year, now.month, now.day, now.hour, now.minute)

    def run_cmd(self, cmd):
        if cmd == "toggle":
            if self.root.state() == "withdrawn":
                self.root.deiconify()
                self.root.attributes("-topmost", bool(self.settings["topmost"]))
            else:
                self.cancel_tip()
                self.root.withdraw()
        elif cmd == "startup":
            self.apply_startup_toggle()
        elif cmd == "exit":
            self.quit_app()
        else:
            {"settings": self.open_settings, "alarms": self.open_alarms, "sessions": self.open_sessions,
             "about": self.open_about, "eula": self.open_eula}[cmd]()

    def tick(self):
        try:
            while True:
                self.run_cmd(self.cmdq.get_nowait())
        except queue.Empty:
            pass
        now = self.now()
        phase = 0
        if self.ringing_until:
            if time.time() > self.ringing_until:
                self.stop_alarm()
            else:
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
        if s["alarms_on"]:
            h12, vol = now.hour % 12 or 12, None
            for g in s["groups"].values():
                hit = next((a for a in g["alarms"] if a["on"] and a["h"] == h12 and a["m"] == now.minute), None)
                if hit:
                    vol = hit["vol"]
                    break
            iv = s["interval"]
            if vol is None and iv["on"] and (now.hour * 60 + now.minute) % max(1, iv["n"]) == 0:
                vol = iv["vol"]
            if vol is not None:
                seq.append(("alarm", vol))
                self.ringing_until = time.time() + 30
        events = due_events(s["entries"], self.sync.utc())
        if s["sess_sound"]:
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
        self.ringing_until = self.sound_until = 0
        self.phase = 0
        self.render(self.now())

    # ------------------------------------------------ save / quit
    def save(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print("Could not save settings:", e)

    def quit_app(self):
        try:
            if self.root.state() != "withdrawn":
                self.remember_geometry()
        except tk.TclError:
            pass
        stop_sound()
        if self.tray:
            self.tray.stop()
        self.root.destroy()


def selftest():
    """Run by the build (clock.exe --selftest): checks that everything was bundled correctly"""
    lines, ok = [], True

    def chk(name, cond, detail=""):
        nonlocal ok
        lines.append(("OK    " if cond else "FAIL  ") + name + (f"   {detail}" if detail else ""))
        ok = ok and bool(cond)

    chk("Pillow", Image is not None)
    chk("pystray import", pystray is not None, TRAY_ERR)
    try:
        __import__("pystray._win32")
        chk("pystray Windows backend", True)
    except Exception as e:
        chk("pystray Windows backend", False, repr(e))
    chk("time zone data (Asia/Colombo)", zinfo("Asia/Colombo") is not None)
    chk("icon.ico bundled", os.path.exists(resource_path("icon.ico")))
    try:
        n = datetime(2026, 12, 3, 10, 9, 30)
        for f in FACES:
            compose_clock(render_face(f["id"], 120), f["id"], "auto", n)
        render_face("classic", 120).save(io.BytesIO(), "PNG")
        chk(f"{len(FACES)} clock faces render", True)
    except Exception as e:
        chk("clock faces render", False, repr(e))
    try:
        chk("tray icon image", load_app_icon(64) is not None)
    except Exception as e:
        chk("tray icon image", False, repr(e))
    chk("languages", len(LANGS) >= 24, str(len(LANGS)))
    try:
        with open(os.path.join(tempfile.gettempdir(), "forex_clock_selftest.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except Exception:
        pass
    return 0 if ok else 1


def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    load_external_languages()
    root = tk.Tk()
    ClockApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
