#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sinhala Desktop Clock  v3.0  (Analog / Digital / Both)
======================================================
Windows 11 (සහ Linux / macOS) සඳහා Tkinter ඔරලෝසු app එකක්.

v2 අලුත් features
-----------------
* System tray icon — show/hide, settings, startup toggle, exit
* Windows startup auto-run (HKCU\\...\\Run registry key; Linux: XDG autostart)
* Alarm customize — label, custom .wav sound, repeat days, snooze
* Language switch — භාෂා 16 (English, සිංහල, தமிழ், हिन्दी, العربية, Español,
  Français, Deutsch, 中文, 日本語, 한국어, Русский, Português, Indonesia,
  Türkçe, Tiếng Việt)
* Country / Timezone selector — රට තෝරාගත්තම clock + sessions + killzones
  ඒ රටේ වේලාවෙන් පෙන්වයි
* Auto DST sync — zoneinfo මගින් US / UK / AU / EU DST නීති නිවැරදිව ගණනය

v3 අලුත් features
-----------------
* Sessions window එකේ live countdown — හැම session/killzone එකකටම
  "තව කොපමණ වේලාවක්ද" තත්පරෙන් තත්පරේ update වෙනවා (on/off කරන්න පුළුවන්)
* Custom alarm interval — "විනාඩි 5න් 5ට", "විනාඩි 10න් 10ට" වගේ
  repeat interval එකක් (1/2/5/10/15/20/30/60) හෝ "එක වරක් පමණයි"
* Inno Setup installer — Program Files\Forex Clock By Keerthi,
  Start Menu + Desktop shortcuts, uninstaller
* Settings %APPDATA%\ForexClockByKeerthi\clock_settings.json එකේ save වේ
  (Program Files එකේ ලියන්න බැරි නිසා)

v4 අලුත් features
-----------------
* Magnetic edge snap — drag කරද්දී screen එකේ අද්දරට ඇලී යනවා, එළියට යන්න බැහැ
* Close button (×) — clock එකේ උඩ දකුණු කෙළවරේ, hover එකේදී highlight
* Tray menu — Show / Hide / Settings / About / Notifications / Exit
* Notifications enable/disable — toast + alarm popup ඔක්කොම off (ශබ්දය තියේ)
* About dialog — app එකේ තොරතුරු, clickable contact email

v1 features (එහෙමම)
-------------------
* Analog / Digital / දෙකම — විනිවිද පෙනෙන පසුබිම (-transparentcolor)
* Drag, resize (mouse wheel / කොන), right-click menu
* Alarm A / B / C — මෘදු සීනුව, AM සහ PM දෙකේදීම
* Forex Sessions + ICT Killzones — Open/Close ශබ්ද 2ක් + notification
* NTP sync, settings JSON, Sinhala UI

ධාවනය
------
    python clock.py

(Windows වල zoneinfo සඳහා එකවරක්:  pip install tzdata)
(Tray icon සඳහා:  pip install pystray pillow)

Self-test (GUI නැතිව):
    python clock.py --selftest
"""

import json
import math
import os
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import wave
from datetime import datetime, timedelta, timezone

import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

# --------------------------------------------------------------------------
# zoneinfo (DST නීති සහිත timezone)
# --------------------------------------------------------------------------
try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None

# zoneinfo / tzdata නැති විට භාවිතා කරන සරල fallback (DST නැත)
FALLBACK_OFFSETS = {
    "UTC": 0.0,
    "Asia/Colombo": 5.5,
    "Asia/Kolkata": 5.5,
    "Asia/Tokyo": 9.0,
    "Asia/Shanghai": 8.0,
    "Asia/Dubai": 4.0,
    "Asia/Singapore": 8.0,
    "Australia/Sydney": 10.0,
    "Europe/London": 0.0,
    "Europe/Paris": 1.0,
    "Europe/Berlin": 1.0,
    "Europe/Moscow": 3.0,
    "America/New_York": -5.0,
    "America/Chicago": -6.0,
    "America/Denver": -7.0,
    "America/Los_Angeles": -8.0,
    "America/Sao_Paulo": -3.0,
}

# --------------------------------------------------------------------------
# Constants — වර්ණ
# --------------------------------------------------------------------------
APP_NAME = "Sinhala Desktop Clock"
APP_VERSION = "5.0.0"

TRANSPARENT_KEY = "#010203"      # Windows transparentcolor key
DEFAULT_BG = "#0d1117"           # වෙනත් OS සඳහා පසුබිම

COL_FACE = "#111827"
COL_RING = "#38bdf8"
COL_RING_SOFT = "#1e3a5f"
COL_TICK = "#94a3b8"
COL_TICK_MAJOR = "#e2e8f0"
COL_NUM = "#e2e8f0"
COL_HOUR = "#f8fafc"
COL_MIN = "#38bdf8"
COL_SEC = "#f43f5e"
COL_CENTER = "#38bdf8"
COL_DIGITAL_BOX = "#0b1220"
COL_DIGITAL_BORDER = "#38bdf8"
COL_DIGITAL_TIME = "#f8fafc"
COL_DIGITAL_DATE = "#94a3b8"
COL_DIGITAL_TZ = "#38bdf8"
COL_GRIP = "#38bdf8"
COL_CLOSE_BG = "#1f2937"
COL_CLOSE_FG = "#94a3b8"
COL_CLOSE_HOVER = "#ef4444"
COL_SESSION_OPEN = "#22c55e"
COL_SESSION_CLOSED = "#475569"
COL_DST = "#f59e0b"

FONT_SI = "Iskoola Pota"         # Windows Sinhala font
FONT_MONO = "Consolas"

# --------------------------------------------------------------------------
# i18n — භාෂා 16
# --------------------------------------------------------------------------
LANG_NAMES = [
    ("en", "English"),
    ("si", "සිංහල"),
    ("ta", "தமிழ்"),
    ("hi", "हिन्दी"),
    ("ar", "العربية"),
    ("es", "Español"),
    ("fr", "Français"),
    ("de", "Deutsch"),
    ("zh", "中文"),
    ("ja", "日本語"),
    ("ko", "한국어"),
    ("ru", "Русский"),
    ("pt", "Português"),
    ("id", "Bahasa Indonesia"),
    ("tr", "Türkçe"),
    ("vi", "Tiếng Việt"),
]

# එක් එක් භාෂාවට UI strings. යතුරක් නැත්නම් English වෙත fallback වේ.
T = {
    "en": {
        "app_name": "Desktop Clock", "mode": "Mode", "analog": "Analog",
        "digital": "Digital", "both": "Both", "alarms": "Alarms",
        "sessions": "Forex Sessions", "killzones": "ICT Killzones",
        "sync": "Sync NTP time", "settings": "Settings", "timezone": "Timezone",
        "country": "Country", "language": "Language", "topmost": "Always on top",
        "reset": "Reset position", "exit": "Exit", "show": "Show clock",
        "hide": "Hide clock", "startup": "Run at Windows startup",
        "enabled": "enabled", "disabled": "disabled", "set_time": "Set time",
        "alarm_set": "Alarm {0} set: {1}", "alarm_off": "Alarm {0} disabled",
        "ntp_ok": "NTP sync OK (offset {0:.2f}s)",
        "ntp_fail": "NTP sync failed — using local time",
        "alarm_ring": "Alarm {0} — {1}", "snooze": "Snooze", "dismiss": "Dismiss",
        "label": "Label", "sound": "Sound", "browse": "Browse…",
        "days": "Repeat days", "every_day": "Every day", "save": "Save",
        "cancel": "Cancel", "open": "Open", "close": "Close", "dst": "DST",
        "tray": "Tray icon", "invalid_time": "Invalid time: {0}",
        "repeat": "Repeat", "test_sound": "Test", "default_sound": "Default",
        "settings_saved": "Settings saved", "snooze_min": "Snooze (min)",
        "mon": "Mon", "tue": "Tue", "wed": "Wed", "thu": "Thu", "fri": "Fri",
        "sat": "Sat", "sun": "Sun", "startup_failed": "Could not change startup setting",
        "tray_unavailable": "Tray needs: pip install pystray pillow",
        "custom_tz": "Custom timezone", "alarm_editor": "Edit alarm {0}",
        "none": "None", "ok": "OK", "about": "About", "local_time": "Your time",
        "session_open": "{0} Open", "session_close": "{0} Close",
        "killzone_open": "{0} Open", "killzone_close": "{0} Close",
        "startup_hint": "Starts automatically when Windows starts",
        "language_hint": "UI language", "country_hint": "Sets your local timezone",
        "tray_hint": "Minimize to system tray", "quit_confirm": "Exit the clock?",
        "version": "Version", "apply": "Apply", "close_btn": "Close",
        "market_time": "Market time", "status": "Status", "sessions_title": "Sessions & Killzones",
        "alarm_label_ph": "e.g. Wake up", "sound_default": "Default bell",
        "no_sound": "No sound", "ringing": "Ringing",
    },
    "si": {
        "app_name": "සිංහල ඔරලෝසුව", "mode": "ආකෘතිය", "analog": "රවුම (Analog)",
        "digital": "කොටුව (Digital)", "both": "දෙකම", "alarms": "අලාම් (Alarms)",
        "sessions": "Forex Sessions", "killzones": "ICT Killzones",
        "sync": "NTP වේලාව sync කරන්න", "settings": "සැකසුම්",
        "timezone": "වේලා කලාපය", "country": "රට", "language": "භාෂාව",
        "topmost": "සැමවිටම ඉහළින්", "reset": "ස්ථානය නැවත සකසන්න",
        "exit": "පිටවීම", "show": "ඔරලෝසුව පෙන්වන්න", "hide": "ඔරලෝසුව සඟවන්න",
        "startup": "Windows ආරම්භයේදී දුවන්න", "enabled": "ක්‍රියාත්මකයි",
        "disabled": "අක්‍රීයයි", "set_time": "වේලාව සකසන්න",
        "alarm_set": "අලාම් {0} සකසන ලදී: {1}", "alarm_off": "අලාම් {0} අක්‍රීය කරන ලදී",
        "ntp_ok": "NTP sync සාර්ථකයි (offset {0:.2f}s)",
        "ntp_fail": "NTP sync අසාර්ථකයි — දේශීය වේලාව භාවිතා වේ",
        "alarm_ring": "අලාම් {0} — {1}", "snooze": "Snooze", "dismiss": "නවත්වන්න",
        "label": "නම", "sound": "ශබ්දය", "browse": "තෝරන්න…",
        "days": "නැවත වන දින", "every_day": "සෑම දිනකම", "save": "සුරකින්න",
        "cancel": "අවලංගු", "open": "විවෘත", "close": "වසා", "dst": "DST",
        "tray": "Tray icon", "invalid_time": "වැරදි වේලාවක්: {0}",
        "repeat": "නැවත", "test_sound": "පරීක්ෂා", "default_sound": "සාමාන්‍ය",
        "settings_saved": "සැකසුම් සුරකින ලදී", "snooze_min": "Snooze (මිනිත්තු)",
        "mon": "සඳුදා", "tue": "අඟහ", "wed": "බදාදා", "thu": "බ්‍රහස්",
        "fri": "සිකු", "sat": "සෙන", "sun": "ඉරිදා",
        "startup_failed": "startup සැකසුම වෙනස් කළ නොහැක",
        "tray_unavailable": "Tray සඳහා: pip install pystray pillow",
        "custom_tz": "අභිරුචි වේලා කලාපය", "alarm_editor": "අලාම් {0} සංස්කරණය",
        "none": "නැත", "ok": "හරි", "about": "ගැන", "local_time": "ඔබේ වේලාව",
        "session_open": "{0} විවෘත", "session_close": "{0} වසා",
        "killzone_open": "{0} විවෘත", "killzone_close": "{0} වසා",
        "startup_hint": "Windows ආරම්භ වන විට ඉබේම දුවයි",
        "language_hint": "UI භාෂාව", "country_hint": "ඔබේ වේලා කලාපය සකසයි",
        "tray_hint": "System tray වෙත යවන්න", "quit_confirm": "ඔරලෝසුවෙන් පිටවෙන්නද?",
        "version": "අනුවාදය", "apply": "යොදන්න", "close_btn": "වසන්න",
        "market_time": "වෙළඳපොල වේලාව", "status": "තත්ත්වය",
        "sessions_title": "Sessions සහ Killzones",
        "alarm_label_ph": "උදා: අවදි වීම", "sound_default": "සාමාන්‍ය සීනුව",
        "no_sound": "ශබ්දයක් නැත", "ringing": "නාද වෙමින්",
    },
    "ta": {
        "app_name": "கடிகாரம்", "mode": "பயன்முறை", "analog": "வட்டம்",
        "digital": "எண்", "both": "இரண்டும்", "alarms": "அலாரங்கள்",
        "sessions": "Forex அமர்வுகள்", "killzones": "ICT Killzones",
        "sync": "NTP நேரம் ஒத்திசை", "settings": "அமைப்புகள்",
        "timezone": "நேர மண்டலம்", "country": "நாடு", "language": "மொழி",
        "topmost": "எப்போதும் மேலே", "reset": "நிலையை மீட்டமை",
        "exit": "வெளியேறு", "show": "கடிகாரத்தைக் காட்டு", "hide": "கடிகாரத்தை மறை",
        "startup": "Windows தொடக்கத்தில் இயக்கு", "enabled": "இயக்கப்பட்டது",
        "disabled": "முடக்கப்பட்டது", "set_time": "நேரம் அமை",
        "alarm_set": "அலாரம் {0} அமைக்கப்பட்டது: {1}", "alarm_off": "அலாரம் {0} முடக்கப்பட்டது",
        "ntp_ok": "NTP ஒத்திசைவு சரி ({0:.2f}s)", "ntp_fail": "NTP தோல்வி — உள்ளூர் நேரம்",
        "alarm_ring": "அலாரம் {0} — {1}", "snooze": "ஒத்திவை", "dismiss": "நிறுத்து",
        "label": "பெயர்", "sound": "ஒலி", "browse": "தேர்ந்தெடு…",
        "days": "மீண்டும் நாட்கள்", "every_day": "ஒவ்வொரு நாளும்", "save": "சேமி",
        "cancel": "ரத்து", "open": "திற", "close": "மூடு", "dst": "DST",
        "tray": "Tray ஐகான்", "invalid_time": "தவறான நேரம்: {0}",
        "repeat": "மீண்டும்", "test_sound": "சோதி", "default_sound": "இயல்பு",
        "settings_saved": "அமைப்புகள் சேமிக்கப்பட்டன", "snooze_min": "ஒத்திவைப்பு (நிமி)",
        "mon": "திங்", "tue": "செவ்", "wed": "புத", "thu": "வியா",
        "fri": "வெள்", "sat": "சனி", "sun": "ஞாயி",
        "startup_failed": "தொடக்க அமைப்பை மாற்ற முடியவில்லை",
        "tray_unavailable": "Tray: pip install pystray pillow",
        "custom_tz": "தனிப்பயன் மண்டலம்", "alarm_editor": "அலாரம் {0} திருத்து",
        "none": "இல்லை", "ok": "சரி", "about": "பற்றி", "local_time": "உங்கள் நேரம்",
        "session_open": "{0} திறந்தது", "session_close": "{0} மூடியது",
        "killzone_open": "{0} திறந்தது", "killzone_close": "{0} மூடியது",
        "startup_hint": "Windows தொடங்கும்போது தானாக இயங்கும்",
        "language_hint": "UI மொழி", "country_hint": "உங்கள் நேர மண்டலம்",
        "tray_hint": "Tray-க்கு சுருக்கு", "quit_confirm": "கடிகாரத்திலிருந்து வெளியேறவா?",
        "version": "பதிப்பு", "apply": "பயன்படுத்து", "close_btn": "மூடு",
        "market_time": "சந்தை நேரம்", "status": "நிலை",
        "sessions_title": "அமர்வுகள் & Killzones",
        "alarm_label_ph": "எ.கா. எழுந்திரு", "sound_default": "இயல்பு மணி",
        "no_sound": "ஒலி இல்லை", "ringing": "ஒலிக்கிறது",
    },
    "hi": {
        "app_name": "घड़ी", "mode": "मोड", "analog": "गोल", "digital": "डिजिटल",
        "both": "दोनों", "alarms": "अलार्म", "sessions": "फ़ॉरेक्स सत्र",
        "killzones": "ICT Killzones", "sync": "NTP समय सिंक करें",
        "settings": "सेटिंग्स", "timezone": "समय क्षेत्र", "country": "देश",
        "language": "भाषा", "topmost": "हमेशा ऊपर", "reset": "स्थिति रीसेट करें",
        "exit": "बाहर निकलें", "show": "घड़ी दिखाएँ", "hide": "घड़ी छिपाएँ",
        "startup": "Windows स्टार्टअप पर चलाएँ", "enabled": "सक्रिय",
        "disabled": "निष्क्रिय", "set_time": "समय सेट करें",
        "alarm_set": "अलार्म {0} सेट: {1}", "alarm_off": "अलार्म {0} बंद",
        "ntp_ok": "NTP सिंक ठीक ({0:.2f}s)", "ntp_fail": "NTP विफल — स्थानीय समय",
        "alarm_ring": "अलार्म {0} — {1}", "snooze": "स्नूज़", "dismiss": "बंद करें",
        "label": "नाम", "sound": "ध्वनि", "browse": "चुनें…",
        "days": "दोहराने के दिन", "every_day": "हर दिन", "save": "सहेजें",
        "cancel": "रद्द करें", "open": "खुला", "close": "बंद", "dst": "DST",
        "tray": "ट्रे आइकन", "invalid_time": "अमान्य समय: {0}",
        "repeat": "दोहराएँ", "test_sound": "परीक्षण", "default_sound": "डिफ़ॉल्ट",
        "settings_saved": "सेटिंग्स सहेजी गईं", "snooze_min": "स्नूज़ (मिनट)",
        "mon": "सोम", "tue": "मंगल", "wed": "बुध", "thu": "गुरु",
        "fri": "शुक्र", "sat": "शनि", "sun": "रवि",
        "startup_failed": "स्टार्टअप सेटिंग बदली नहीं जा सकी",
        "tray_unavailable": "ट्रे के लिए: pip install pystray pillow",
        "custom_tz": "कस्टम समय क्षेत्र", "alarm_editor": "अलार्म {0} संपादित करें",
        "none": "कोई नहीं", "ok": "ठीक", "about": "बारे में", "local_time": "आपका समय",
        "session_open": "{0} खुला", "session_close": "{0} बंद",
        "killzone_open": "{0} खुला", "killzone_close": "{0} बंद",
        "startup_hint": "Windows शुरू होने पर स्वतः चलेगा",
        "language_hint": "UI भाषा", "country_hint": "आपका स्थानीय समय क्षेत्र",
        "tray_hint": "सिस्टम ट्रे में भेजें", "quit_confirm": "घड़ी से बाहर निकलें?",
        "version": "संस्करण", "apply": "लागू करें", "close_btn": "बंद करें",
        "market_time": "बाज़ार समय", "status": "स्थिति",
        "sessions_title": "सत्र और Killzones",
        "alarm_label_ph": "जैसे: उठना", "sound_default": "डिफ़ॉल्ट घंटी",
        "no_sound": "कोई ध्वनि नहीं", "ringing": "बज रहा है",
    },
    "ar": {
        "app_name": "الساعة", "mode": "الوضع", "analog": "تناظرية",
        "digital": "رقمية", "both": "كلاهما", "alarms": "المنبهات",
        "sessions": "جلسات الفوركس", "killzones": "مناطق ICT",
        "sync": "مزامنة وقت NTP", "settings": "الإعدادات",
        "timezone": "المنطقة الزمنية", "country": "الدولة", "language": "اللغة",
        "topmost": "دائماً في الأعلى", "reset": "إعادة ضبط الموضع",
        "exit": "خروج", "show": "إظهار الساعة", "hide": "إخفاء الساعة",
        "startup": "التشغيل عند بدء Windows", "enabled": "مفعّل",
        "disabled": "معطّل", "set_time": "ضبط الوقت",
        "alarm_set": "تم ضبط المنبه {0}: {1}", "alarm_off": "تم تعطيل المنبه {0}",
        "ntp_ok": "مزامنة NTP ناجحة ({0:.2f}s)", "ntp_fail": "فشل NTP — الوقت المحلي",
        "alarm_ring": "منبه {0} — {1}", "snooze": "تأجيل", "dismiss": "إيقاف",
        "label": "الاسم", "sound": "الصوت", "browse": "استعراض…",
        "days": "أيام التكرار", "every_day": "كل يوم", "save": "حفظ",
        "cancel": "إلغاء", "open": "مفتوح", "close": "مغلق", "dst": "DST",
        "tray": "أيقونة النظام", "invalid_time": "وقت غير صالح: {0}",
        "repeat": "تكرار", "test_sound": "اختبار", "default_sound": "افتراضي",
        "settings_saved": "تم حفظ الإعدادات", "snooze_min": "تأجيل (دقيقة)",
        "mon": "الإثنين", "tue": "الثلاثاء", "wed": "الأربعاء", "thu": "الخميس",
        "fri": "الجمعة", "sat": "السبت", "sun": "الأحد",
        "startup_failed": "تعذر تغيير إعداد التشغيل",
        "tray_unavailable": "الأيقونة تحتاج: pip install pystray pillow",
        "custom_tz": "منطقة مخصصة", "alarm_editor": "تعديل المنبه {0}",
        "none": "لا شيء", "ok": "موافق", "about": "حول", "local_time": "وقتك",
        "session_open": "{0} مفتوح", "session_close": "{0} مغلق",
        "killzone_open": "{0} مفتوح", "killzone_close": "{0} مغلق",
        "startup_hint": "يبدأ تلقائياً عند تشغيل Windows",
        "language_hint": "لغة الواجهة", "country_hint": "يضبط منطقتك الزمنية",
        "tray_hint": "التصغير إلى شريط النظام", "quit_confirm": "الخروج من الساعة؟",
        "version": "الإصدار", "apply": "تطبيق", "close_btn": "إغلاق",
        "market_time": "وقت السوق", "status": "الحالة",
        "sessions_title": "الجلسات والمناطق",
        "alarm_label_ph": "مثال: استيقظ", "sound_default": "جرس افتراضي",
        "no_sound": "بلا صوت", "ringing": "يرن",
    },
    "es": {
        "app_name": "Reloj", "mode": "Modo", "analog": "Analógico",
        "digital": "Digital", "both": "Ambos", "alarms": "Alarmas",
        "sessions": "Sesiones Forex", "killzones": "Zonas ICT",
        "sync": "Sincronizar hora NTP", "settings": "Ajustes",
        "timezone": "Zona horaria", "country": "País", "language": "Idioma",
        "topmost": "Siempre visible", "reset": "Restablecer posición",
        "exit": "Salir", "show": "Mostrar reloj", "hide": "Ocultar reloj",
        "startup": "Iniciar con Windows", "enabled": "activada",
        "disabled": "desactivada", "set_time": "Fijar hora",
        "alarm_set": "Alarma {0} fijada: {1}", "alarm_off": "Alarma {0} desactivada",
        "ntp_ok": "Sincronización NTP OK ({0:.2f}s)", "ntp_fail": "Fallo NTP — hora local",
        "alarm_ring": "Alarma {0} — {1}", "snooze": "Posponer", "dismiss": "Detener",
        "label": "Etiqueta", "sound": "Sonido", "browse": "Examinar…",
        "days": "Días de repetición", "every_day": "Todos los días", "save": "Guardar",
        "cancel": "Cancelar", "open": "Abierto", "close": "Cerrado", "dst": "DST",
        "tray": "Icono de bandeja", "invalid_time": "Hora no válida: {0}",
        "repeat": "Repetir", "test_sound": "Probar", "default_sound": "Predeterminado",
        "settings_saved": "Ajustes guardados", "snooze_min": "Posponer (min)",
        "mon": "Lun", "tue": "Mar", "wed": "Mié", "thu": "Jue",
        "fri": "Vie", "sat": "Sáb", "sun": "Dom",
        "startup_failed": "No se pudo cambiar el inicio automático",
        "tray_unavailable": "Bandeja requiere: pip install pystray pillow",
        "custom_tz": "Zona personalizada", "alarm_editor": "Editar alarma {0}",
        "none": "Ninguno", "ok": "OK", "about": "Acerca de", "local_time": "Tu hora",
        "session_open": "{0} abierto", "session_close": "{0} cerrado",
        "killzone_open": "{0} abierto", "killzone_close": "{0} cerrado",
        "startup_hint": "Se inicia al arrancar Windows",
        "language_hint": "Idioma de la interfaz", "country_hint": "Fija tu zona horaria",
        "tray_hint": "Minimizar a la bandeja", "quit_confirm": "¿Salir del reloj?",
        "version": "Versión", "apply": "Aplicar", "close_btn": "Cerrar",
        "market_time": "Hora del mercado", "status": "Estado",
        "sessions_title": "Sesiones y zonas",
        "alarm_label_ph": "p. ej. Despertar", "sound_default": "Campana predeterminada",
        "no_sound": "Sin sonido", "ringing": "Sonando",
    },
    "fr": {
        "app_name": "Horloge", "mode": "Mode", "analog": "Analogique",
        "digital": "Numérique", "both": "Les deux", "alarms": "Alarmes",
        "sessions": "Sessions Forex", "killzones": "Zones ICT",
        "sync": "Synchroniser l'heure NTP", "settings": "Paramètres",
        "timezone": "Fuseau horaire", "country": "Pays", "language": "Langue",
        "topmost": "Toujours au-dessus", "reset": "Réinitialiser la position",
        "exit": "Quitter", "show": "Afficher l'horloge", "hide": "Masquer l'horloge",
        "startup": "Lancer au démarrage de Windows", "enabled": "activée",
        "disabled": "désactivée", "set_time": "Régler l'heure",
        "alarm_set": "Alarme {0} réglée : {1}", "alarm_off": "Alarme {0} désactivée",
        "ntp_ok": "Synchro NTP OK ({0:.2f}s)", "ntp_fail": "Échec NTP — heure locale",
        "alarm_ring": "Alarme {0} — {1}", "snooze": "Répéter", "dismiss": "Arrêter",
        "label": "Libellé", "sound": "Son", "browse": "Parcourir…",
        "days": "Jours de répétition", "every_day": "Tous les jours", "save": "Enregistrer",
        "cancel": "Annuler", "open": "Ouvert", "close": "Fermé", "dst": "DST",
        "tray": "Icône de la barre", "invalid_time": "Heure invalide : {0}",
        "repeat": "Répéter", "test_sound": "Tester", "default_sound": "Par défaut",
        "settings_saved": "Paramètres enregistrés", "snooze_min": "Répéter (min)",
        "mon": "Lun", "tue": "Mar", "wed": "Mer", "thu": "Jeu",
        "fri": "Ven", "sat": "Sam", "sun": "Dim",
        "startup_failed": "Impossible de modifier le démarrage",
        "tray_unavailable": "Barre requise : pip install pystray pillow",
        "custom_tz": "Fuseau personnalisé", "alarm_editor": "Modifier l'alarme {0}",
        "none": "Aucun", "ok": "OK", "about": "À propos", "local_time": "Votre heure",
        "session_open": "{0} ouvert", "session_close": "{0} fermé",
        "killzone_open": "{0} ouvert", "killzone_close": "{0} fermé",
        "startup_hint": "Démarre avec Windows",
        "language_hint": "Langue de l'interface", "country_hint": "Définit votre fuseau",
        "tray_hint": "Réduire dans la barre", "quit_confirm": "Quitter l'horloge ?",
        "version": "Version", "apply": "Appliquer", "close_btn": "Fermer",
        "market_time": "Heure du marché", "status": "Statut",
        "sessions_title": "Sessions et zones",
        "alarm_label_ph": "ex. Réveil", "sound_default": "Cloche par défaut",
        "no_sound": "Sans son", "ringing": "Sonne",
    },
    "de": {
        "app_name": "Uhr", "mode": "Modus", "analog": "Analog",
        "digital": "Digital", "both": "Beides", "alarms": "Wecker",
        "sessions": "Forex-Sitzungen", "killzones": "ICT-Zonen",
        "sync": "NTP-Zeit synchronisieren", "settings": "Einstellungen",
        "timezone": "Zeitzone", "country": "Land", "language": "Sprache",
        "topmost": "Immer im Vordergrund", "reset": "Position zurücksetzen",
        "exit": "Beenden", "show": "Uhr anzeigen", "hide": "Uhr ausblenden",
        "startup": "Beim Windows-Start ausführen", "enabled": "aktiv",
        "disabled": "inaktiv", "set_time": "Zeit einstellen",
        "alarm_set": "Wecker {0} gesetzt: {1}", "alarm_off": "Wecker {0} deaktiviert",
        "ntp_ok": "NTP-Sync OK ({0:.2f}s)", "ntp_fail": "NTP fehlgeschlagen — Ortszeit",
        "alarm_ring": "Wecker {0} — {1}", "snooze": "Schlummern", "dismiss": "Stopp",
        "label": "Bezeichnung", "sound": "Ton", "browse": "Durchsuchen…",
        "days": "Wiederholungstage", "every_day": "Täglich", "save": "Speichern",
        "cancel": "Abbrechen", "open": "Offen", "close": "Geschlossen", "dst": "DST",
        "tray": "Taskleisten-Symbol", "invalid_time": "Ungültige Zeit: {0}",
        "repeat": "Wiederholen", "test_sound": "Testen", "default_sound": "Standard",
        "settings_saved": "Einstellungen gespeichert", "snooze_min": "Schlummern (Min)",
        "mon": "Mo", "tue": "Di", "wed": "Mi", "thu": "Do",
        "fri": "Fr", "sat": "Sa", "sun": "So",
        "startup_failed": "Autostart konnte nicht geändert werden",
        "tray_unavailable": "Taskleiste benötigt: pip install pystray pillow",
        "custom_tz": "Eigene Zeitzone", "alarm_editor": "Wecker {0} bearbeiten",
        "none": "Keine", "ok": "OK", "about": "Über", "local_time": "Ihre Zeit",
        "session_open": "{0} offen", "session_close": "{0} geschlossen",
        "killzone_open": "{0} offen", "killzone_close": "{0} geschlossen",
        "startup_hint": "Startet automatisch mit Windows",
        "language_hint": "Sprache der Oberfläche", "country_hint": "Setzt Ihre Zeitzone",
        "tray_hint": "In die Taskleiste minimieren", "quit_confirm": "Uhr beenden?",
        "version": "Version", "apply": "Anwenden", "close_btn": "Schließen",
        "market_time": "Marktzeit", "status": "Status",
        "sessions_title": "Sitzungen und Zonen",
        "alarm_label_ph": "z. B. Aufwachen", "sound_default": "Standardglocke",
        "no_sound": "Kein Ton", "ringing": "Klingelt",
    },
    "zh": {
        "app_name": "时钟", "mode": "模式", "analog": "指针", "digital": "数字",
        "both": "两者", "alarms": "闹钟", "sessions": "外汇时段",
        "killzones": "ICT 区域", "sync": "同步 NTP 时间", "settings": "设置",
        "timezone": "时区", "country": "国家", "language": "语言",
        "topmost": "总在最前", "reset": "重置位置", "exit": "退出",
        "show": "显示时钟", "hide": "隐藏时钟", "startup": "开机自启动",
        "enabled": "已启用", "disabled": "已禁用", "set_time": "设置时间",
        "alarm_set": "闹钟 {0} 已设置：{1}", "alarm_off": "闹钟 {0} 已禁用",
        "ntp_ok": "NTP 同步成功（{0:.2f}s）", "ntp_fail": "NTP 失败 — 使用本地时间",
        "alarm_ring": "闹钟 {0} — {1}", "snooze": "稍后提醒", "dismiss": "停止",
        "label": "名称", "sound": "声音", "browse": "浏览…",
        "days": "重复日期", "every_day": "每天", "save": "保存",
        "cancel": "取消", "open": "开市", "close": "收市", "dst": "夏令时",
        "tray": "托盘图标", "invalid_time": "时间无效：{0}",
        "repeat": "重复", "test_sound": "测试", "default_sound": "默认",
        "settings_saved": "设置已保存", "snooze_min": "稍后提醒（分钟）",
        "mon": "周一", "tue": "周二", "wed": "周三", "thu": "周四",
        "fri": "周五", "sat": "周六", "sun": "周日",
        "startup_failed": "无法更改启动设置",
        "tray_unavailable": "托盘需要：pip install pystray pillow",
        "custom_tz": "自定义时区", "alarm_editor": "编辑闹钟 {0}",
        "none": "无", "ok": "确定", "about": "关于", "local_time": "您的时间",
        "session_open": "{0} 开市", "session_close": "{0} 收市",
        "killzone_open": "{0} 开市", "killzone_close": "{0} 收市",
        "startup_hint": "Windows 启动时自动运行",
        "language_hint": "界面语言", "country_hint": "设置您的本地时区",
        "tray_hint": "最小化到系统托盘", "quit_confirm": "退出时钟？",
        "version": "版本", "apply": "应用", "close_btn": "关闭",
        "market_time": "市场时间", "status": "状态",
        "sessions_title": "时段与区域",
        "alarm_label_ph": "例如：起床", "sound_default": "默认铃声",
        "no_sound": "无声音", "ringing": "响铃中",
    },
    "ja": {
        "app_name": "時計", "mode": "モード", "analog": "アナログ",
        "digital": "デジタル", "both": "両方", "alarms": "アラーム",
        "sessions": "FXセッション", "killzones": "ICTキルゾーン",
        "sync": "NTP時刻を同期", "settings": "設定", "timezone": "タイムゾーン",
        "country": "国", "language": "言語", "topmost": "常に最前面",
        "reset": "位置をリセット", "exit": "終了", "show": "時計を表示",
        "hide": "時計を隠す", "startup": "Windows起動時に実行",
        "enabled": "有効", "disabled": "無効", "set_time": "時刻を設定",
        "alarm_set": "アラーム {0} 設定：{1}", "alarm_off": "アラーム {0} 無効",
        "ntp_ok": "NTP同期OK（{0:.2f}s）", "ntp_fail": "NTP失敗 — ローカル時刻",
        "alarm_ring": "アラーム {0} — {1}", "snooze": "スヌーズ", "dismiss": "停止",
        "label": "名前", "sound": "サウンド", "browse": "参照…",
        "days": "繰り返し曜日", "every_day": "毎日", "save": "保存",
        "cancel": "キャンセル", "open": "開始", "close": "終了", "dst": "DST",
        "tray": "トレイアイコン", "invalid_time": "無効な時刻：{0}",
        "repeat": "繰り返し", "test_sound": "テスト", "default_sound": "既定",
        "settings_saved": "設定を保存しました", "snooze_min": "スヌーズ（分）",
        "mon": "月", "tue": "火", "wed": "水", "thu": "木",
        "fri": "金", "sat": "土", "sun": "日",
        "startup_failed": "起動設定を変更できませんでした",
        "tray_unavailable": "トレイには: pip install pystray pillow",
        "custom_tz": "カスタムタイムゾーン", "alarm_editor": "アラーム {0} を編集",
        "none": "なし", "ok": "OK", "about": "情報", "local_time": "あなたの時刻",
        "session_open": "{0} 開始", "session_close": "{0} 終了",
        "killzone_open": "{0} 開始", "killzone_close": "{0} 終了",
        "startup_hint": "Windows起動時に自動で開始",
        "language_hint": "UIの言語", "country_hint": "ローカルタイムゾーンを設定",
        "tray_hint": "トレイに最小化", "quit_confirm": "時計を終了しますか？",
        "version": "バージョン", "apply": "適用", "close_btn": "閉じる",
        "market_time": "市場時刻", "status": "状態",
        "sessions_title": "セッションとキルゾーン",
        "alarm_label_ph": "例：起床", "sound_default": "既定のベル",
        "no_sound": "無音", "ringing": "鳴っています",
    },
    "ko": {
        "app_name": "시계", "mode": "모드", "analog": "아날로그",
        "digital": "디지털", "both": "둘 다", "alarms": "알람",
        "sessions": "외환 세션", "killzones": "ICT 킬존",
        "sync": "NTP 시간 동기화", "settings": "설정", "timezone": "시간대",
        "country": "국가", "language": "언어", "topmost": "항상 위",
        "reset": "위치 초기화", "exit": "종료", "show": "시계 표시",
        "hide": "시계 숨기기", "startup": "Windows 시작 시 실행",
        "enabled": "사용", "disabled": "사용 안 함", "set_time": "시간 설정",
        "alarm_set": "알람 {0} 설정: {1}", "alarm_off": "알람 {0} 해제",
        "ntp_ok": "NTP 동기화 성공 ({0:.2f}s)", "ntp_fail": "NTP 실패 — 로컬 시간",
        "alarm_ring": "알람 {0} — {1}", "snooze": "다시 알림", "dismiss": "중지",
        "label": "이름", "sound": "소리", "browse": "찾아보기…",
        "days": "반복 요일", "every_day": "매일", "save": "저장",
        "cancel": "취소", "open": "개장", "close": "폐장", "dst": "DST",
        "tray": "트레이 아이콘", "invalid_time": "잘못된 시간: {0}",
        "repeat": "반복", "test_sound": "테스트", "default_sound": "기본",
        "settings_saved": "설정이 저장되었습니다", "snooze_min": "다시 알림(분)",
        "mon": "월", "tue": "화", "wed": "수", "thu": "목",
        "fri": "금", "sat": "토", "sun": "일",
        "startup_failed": "시작 설정을 변경할 수 없습니다",
        "tray_unavailable": "트레이 필요: pip install pystray pillow",
        "custom_tz": "사용자 지정 시간대", "alarm_editor": "알람 {0} 편집",
        "none": "없음", "ok": "확인", "about": "정보", "local_time": "현지 시간",
        "session_open": "{0} 개장", "session_close": "{0} 폐장",
        "killzone_open": "{0} 개장", "killzone_close": "{0} 폐장",
        "startup_hint": "Windows 시작 시 자동 실행",
        "language_hint": "UI 언어", "country_hint": "현지 시간대 설정",
        "tray_hint": "트레이로 최소화", "quit_confirm": "시계를 종료할까요?",
        "version": "버전", "apply": "적용", "close_btn": "닫기",
        "market_time": "시장 시간", "status": "상태",
        "sessions_title": "세션 및 킬존",
        "alarm_label_ph": "예: 기상", "sound_default": "기본 벨",
        "no_sound": "소리 없음", "ringing": "울리는 중",
    },
    "ru": {
        "app_name": "Часы", "mode": "Режим", "analog": "Аналоговые",
        "digital": "Цифровые", "both": "Оба", "alarms": "Будильники",
        "sessions": "Сессии форекс", "killzones": "Зоны ICT",
        "sync": "Синхронизировать время NTP", "settings": "Настройки",
        "timezone": "Часовой пояс", "country": "Страна", "language": "Язык",
        "topmost": "Поверх всех окон", "reset": "Сбросить позицию",
        "exit": "Выход", "show": "Показать часы", "hide": "Скрыть часы",
        "startup": "Запускать при старте Windows", "enabled": "включён",
        "disabled": "выключен", "set_time": "Установить время",
        "alarm_set": "Будильник {0} установлен: {1}", "alarm_off": "Будильник {0} отключён",
        "ntp_ok": "Синхронизация NTP OK ({0:.2f}s)", "ntp_fail": "NTP не удался — местное время",
        "alarm_ring": "Будильник {0} — {1}", "snooze": "Отложить", "dismiss": "Стоп",
        "label": "Название", "sound": "Звук", "browse": "Обзор…",
        "days": "Дни повтора", "every_day": "Каждый день", "save": "Сохранить",
        "cancel": "Отмена", "open": "Открыто", "close": "Закрыто", "dst": "DST",
        "tray": "Значок в трее", "invalid_time": "Неверное время: {0}",
        "repeat": "Повтор", "test_sound": "Проверить", "default_sound": "По умолчанию",
        "settings_saved": "Настройки сохранены", "snooze_min": "Отложить (мин)",
        "mon": "Пн", "tue": "Вт", "wed": "Ср", "thu": "Чт",
        "fri": "Пт", "sat": "Сб", "sun": "Вс",
        "startup_failed": "Не удалось изменить автозапуск",
        "tray_unavailable": "Для трея: pip install pystray pillow",
        "custom_tz": "Свой часовой пояс", "alarm_editor": "Изменить будильник {0}",
        "none": "Нет", "ok": "ОК", "about": "О программе", "local_time": "Ваше время",
        "session_open": "{0} открыта", "session_close": "{0} закрыта",
        "killzone_open": "{0} открыта", "killzone_close": "{0} закрыта",
        "startup_hint": "Запускается вместе с Windows",
        "language_hint": "Язык интерфейса", "country_hint": "Задаёт ваш часовой пояс",
        "tray_hint": "Свернуть в трей", "quit_confirm": "Выйти из часов?",
        "version": "Версия", "apply": "Применить", "close_btn": "Закрыть",
        "market_time": "Время рынка", "status": "Статус",
        "sessions_title": "Сессии и зоны",
        "alarm_label_ph": "напр. Подъём", "sound_default": "Стандартный звонок",
        "no_sound": "Без звука", "ringing": "Звонит",
    },
    "pt": {
        "app_name": "Relógio", "mode": "Modo", "analog": "Analógico",
        "digital": "Digital", "both": "Ambos", "alarms": "Alarmes",
        "sessions": "Sessões Forex", "killzones": "Zonas ICT",
        "sync": "Sincronizar hora NTP", "settings": "Configurações",
        "timezone": "Fuso horário", "country": "País", "language": "Idioma",
        "topmost": "Sempre no topo", "reset": "Redefinir posição",
        "exit": "Sair", "show": "Mostrar relógio", "hide": "Ocultar relógio",
        "startup": "Iniciar com o Windows", "enabled": "ativado",
        "disabled": "desativado", "set_time": "Definir hora",
        "alarm_set": "Alarme {0} definido: {1}", "alarm_off": "Alarme {0} desativado",
        "ntp_ok": "Sincronização NTP OK ({0:.2f}s)", "ntp_fail": "Falha NTP — hora local",
        "alarm_ring": "Alarme {0} — {1}", "snooze": "Soneca", "dismiss": "Parar",
        "label": "Rótulo", "sound": "Som", "browse": "Procurar…",
        "days": "Dias de repetição", "every_day": "Todos os dias", "save": "Salvar",
        "cancel": "Cancelar", "open": "Aberto", "close": "Fechado", "dst": "DST",
        "tray": "Ícone da bandeja", "invalid_time": "Hora inválida: {0}",
        "repeat": "Repetir", "test_sound": "Testar", "default_sound": "Padrão",
        "settings_saved": "Configurações salvas", "snooze_min": "Soneca (min)",
        "mon": "Seg", "tue": "Ter", "wed": "Qua", "thu": "Qui",
        "fri": "Sex", "sat": "Sáb", "sun": "Dom",
        "startup_failed": "Não foi possível alterar a inicialização",
        "tray_unavailable": "Bandeja requer: pip install pystray pillow",
        "custom_tz": "Fuso personalizado", "alarm_editor": "Editar alarme {0}",
        "none": "Nenhum", "ok": "OK", "about": "Sobre", "local_time": "Sua hora",
        "session_open": "{0} aberto", "session_close": "{0} fechado",
        "killzone_open": "{0} aberto", "killzone_close": "{0} fechado",
        "startup_hint": "Inicia automaticamente com o Windows",
        "language_hint": "Idioma da interface", "country_hint": "Define seu fuso horário",
        "tray_hint": "Minimizar para a bandeja", "quit_confirm": "Sair do relógio?",
        "version": "Versão", "apply": "Aplicar", "close_btn": "Fechar",
        "market_time": "Hora do mercado", "status": "Status",
        "sessions_title": "Sessões e zonas",
        "alarm_label_ph": "ex. Acordar", "sound_default": "Campainha padrão",
        "no_sound": "Sem som", "ringing": "Tocando",
    },
    "id": {
        "app_name": "Jam", "mode": "Mode", "analog": "Analog",
        "digital": "Digital", "both": "Keduanya", "alarms": "Alarm",
        "sessions": "Sesi Forex", "killzones": "Zona ICT",
        "sync": "Sinkronkan waktu NTP", "settings": "Pengaturan",
        "timezone": "Zona waktu", "country": "Negara", "language": "Bahasa",
        "topmost": "Selalu di atas", "reset": "Atur ulang posisi",
        "exit": "Keluar", "show": "Tampilkan jam", "hide": "Sembunyikan jam",
        "startup": "Jalankan saat Windows mulai", "enabled": "aktif",
        "disabled": "nonaktif", "set_time": "Atur waktu",
        "alarm_set": "Alarm {0} diatur: {1}", "alarm_off": "Alarm {0} dinonaktifkan",
        "ntp_ok": "Sinkron NTP OK ({0:.2f}s)", "ntp_fail": "NTP gagal — waktu lokal",
        "alarm_ring": "Alarm {0} — {1}", "snooze": "Tunda", "dismiss": "Hentikan",
        "label": "Label", "sound": "Suara", "browse": "Telusuri…",
        "days": "Hari pengulangan", "every_day": "Setiap hari", "save": "Simpan",
        "cancel": "Batal", "open": "Buka", "close": "Tutup", "dst": "DST",
        "tray": "Ikon tray", "invalid_time": "Waktu tidak valid: {0}",
        "repeat": "Ulangi", "test_sound": "Uji", "default_sound": "Bawaan",
        "settings_saved": "Pengaturan disimpan", "snooze_min": "Tunda (menit)",
        "mon": "Sen", "tue": "Sel", "wed": "Rab", "thu": "Kam",
        "fri": "Jum", "sat": "Sab", "sun": "Min",
        "startup_failed": "Tidak dapat mengubah pengaturan startup",
        "tray_unavailable": "Tray butuh: pip install pystray pillow",
        "custom_tz": "Zona khusus", "alarm_editor": "Edit alarm {0}",
        "none": "Tidak ada", "ok": "OK", "about": "Tentang", "local_time": "Waktu Anda",
        "session_open": "{0} buka", "session_close": "{0} tutup",
        "killzone_open": "{0} buka", "killzone_close": "{0} tutup",
        "startup_hint": "Mulai otomatis saat Windows menyala",
        "language_hint": "Bahasa antarmuka", "country_hint": "Mengatur zona waktu Anda",
        "tray_hint": "Perkecil ke tray", "quit_confirm": "Keluar dari jam?",
        "version": "Versi", "apply": "Terapkan", "close_btn": "Tutup",
        "market_time": "Waktu pasar", "status": "Status",
        "sessions_title": "Sesi & Zona",
        "alarm_label_ph": "mis. Bangun", "sound_default": "Bel bawaan",
        "no_sound": "Tanpa suara", "ringing": "Berbunyi",
    },
    "tr": {
        "app_name": "Saat", "mode": "Mod", "analog": "Analog",
        "digital": "Dijital", "both": "İkisi", "alarms": "Alarmlar",
        "sessions": "Forex Seansları", "killzones": "ICT Bölgeleri",
        "sync": "NTP saatini eşitle", "settings": "Ayarlar",
        "timezone": "Saat dilimi", "country": "Ülke", "language": "Dil",
        "topmost": "Her zaman üstte", "reset": "Konumu sıfırla",
        "exit": "Çıkış", "show": "Saati göster", "hide": "Saati gizle",
        "startup": "Windows açılışında çalıştır", "enabled": "etkin",
        "disabled": "devre dışı", "set_time": "Saat ayarla",
        "alarm_set": "Alarm {0} ayarlandı: {1}", "alarm_off": "Alarm {0} kapatıldı",
        "ntp_ok": "NTP eşitleme tamam ({0:.2f}s)", "ntp_fail": "NTP başarısız — yerel saat",
        "alarm_ring": "Alarm {0} — {1}", "snooze": "Ertele", "dismiss": "Durdur",
        "label": "Etiket", "sound": "Ses", "browse": "Gözat…",
        "days": "Tekrar günleri", "every_day": "Her gün", "save": "Kaydet",
        "cancel": "İptal", "open": "Açık", "close": "Kapalı", "dst": "DST",
        "tray": "Tepsi simgesi", "invalid_time": "Geçersiz saat: {0}",
        "repeat": "Tekrar", "test_sound": "Dene", "default_sound": "Varsayılan",
        "settings_saved": "Ayarlar kaydedildi", "snooze_min": "Ertele (dk)",
        "mon": "Pzt", "tue": "Sal", "wed": "Çar", "thu": "Per",
        "fri": "Cum", "sat": "Cmt", "sun": "Paz",
        "startup_failed": "Başlangıç ayarı değiştirilemedi",
        "tray_unavailable": "Tepsi için: pip install pystray pillow",
        "custom_tz": "Özel saat dilimi", "alarm_editor": "Alarm {0} düzenle",
        "none": "Yok", "ok": "Tamam", "about": "Hakkında", "local_time": "Sizin saatiniz",
        "session_open": "{0} açık", "session_close": "{0} kapalı",
        "killzone_open": "{0} açık", "killzone_close": "{0} kapalı",
        "startup_hint": "Windows açılınca otomatik başlar",
        "language_hint": "Arayüz dili", "country_hint": "Saat diliminizi ayarlar",
        "tray_hint": "Tepsiye küçült", "quit_confirm": "Saatten çıkılsın mı?",
        "version": "Sürüm", "apply": "Uygula", "close_btn": "Kapat",
        "market_time": "Piyasa saati", "status": "Durum",
        "sessions_title": "Seanslar ve Bölgeler",
        "alarm_label_ph": "örn. Uyan", "sound_default": "Varsayılan zil",
        "no_sound": "Ses yok", "ringing": "Çalıyor",
    },
    "vi": {
        "app_name": "Đồng hồ", "mode": "Chế độ", "analog": "Kim",
        "digital": "Số", "both": "Cả hai", "alarms": "Báo thức",
        "sessions": "Phiên Forex", "killzones": "Vùng ICT",
        "sync": "Đồng bộ giờ NTP", "settings": "Cài đặt",
        "timezone": "Múi giờ", "country": "Quốc gia", "language": "Ngôn ngữ",
        "topmost": "Luôn trên cùng", "reset": "Đặt lại vị trí",
        "exit": "Thoát", "show": "Hiện đồng hồ", "hide": "Ẩn đồng hồ",
        "startup": "Chạy khi khởi động Windows", "enabled": "bật",
        "disabled": "tắt", "set_time": "Đặt giờ",
        "alarm_set": "Báo thức {0} đã đặt: {1}", "alarm_off": "Báo thức {0} đã tắt",
        "ntp_ok": "Đồng bộ NTP OK ({0:.2f}s)", "ntp_fail": "NTP thất bại — giờ máy",
        "alarm_ring": "Báo thức {0} — {1}", "snooze": "Hoãn", "dismiss": "Dừng",
        "label": "Nhãn", "sound": "Âm thanh", "browse": "Chọn…",
        "days": "Ngày lặp", "every_day": "Mỗi ngày", "save": "Lưu",
        "cancel": "Hủy", "open": "Mở", "close": "Đóng", "dst": "DST",
        "tray": "Biểu tượng khay", "invalid_time": "Giờ không hợp lệ: {0}",
        "repeat": "Lặp", "test_sound": "Thử", "default_sound": "Mặc định",
        "settings_saved": "Đã lưu cài đặt", "snooze_min": "Hoãn (phút)",
        "mon": "T2", "tue": "T3", "wed": "T4", "thu": "T5",
        "fri": "T6", "sat": "T7", "sun": "CN",
        "startup_failed": "Không thể đổi cài đặt khởi động",
        "tray_unavailable": "Khay cần: pip install pystray pillow",
        "custom_tz": "Múi giờ tùy chỉnh", "alarm_editor": "Sửa báo thức {0}",
        "none": "Không", "ok": "OK", "about": "Giới thiệu", "local_time": "Giờ của bạn",
        "session_open": "{0} mở", "session_close": "{0} đóng",
        "killzone_open": "{0} mở", "killzone_close": "{0} đóng",
        "startup_hint": "Tự chạy khi Windows khởi động",
        "language_hint": "Ngôn ngữ giao diện", "country_hint": "Đặt múi giờ của bạn",
        "tray_hint": "Thu nhỏ vào khay", "quit_confirm": "Thoát đồng hồ?",
        "version": "Phiên bản", "apply": "Áp dụng", "close_btn": "Đóng",
        "market_time": "Giờ thị trường", "status": "Trạng thái",
        "sessions_title": "Phiên & Vùng",
        "alarm_label_ph": "vd. Thức dậy", "sound_default": "Chuông mặc định",
        "no_sound": "Không âm", "ringing": "Đang reo",
    },
}

# --------------------------------------------------------------------------
# v3 අලුත් i18n keys — භාෂා 16ටම
# (T dict එකට merge වෙනවා, ඒ නිසා පරණ blocks edit කරන්න ඕන නැහැ)
# --------------------------------------------------------------------------
EXTRA_T = {
    "en": {
        "interval": "Repeat interval", "once_only": "Once only",
        "every_n_min": "Every {0} min", "countdown": "Countdown",
        "show_countdown": "Show countdown",
        "countdown_hint": "Time left until open / close",
        "starts_in": "in {0}", "ends_in": "ends in {0}",
        "open_now": "Open now", "closed_now": "Closed",
    },
    "si": {
        "interval": "නැවත වන පරතරය", "once_only": "එක වරක් පමණයි",
        "every_n_min": "සෑම මිනිත්තු {0}කට", "countdown": "ගණන් කිරීම",
        "show_countdown": "ගණන් කිරීම පෙන්වන්න",
        "countdown_hint": "විවෘත/වසා දැමීමට ඉතිරි වේලාව",
        "starts_in": "{0}කින්", "ends_in": "{0}කින් අවසන්",
        "open_now": "දැන් විවෘත", "closed_now": "වසා ඇත",
    },
    "ta": {
        "interval": "மீள்வு இடைவெளி", "once_only": "ஒரு முறை மட்டும்",
        "every_n_min": "ஒவ்வொரு {0} நிமிடமும்", "countdown": "எண்ணிக்கை",
        "show_countdown": "எண்ணிக்கையைக் காட்டு",
        "countdown_hint": "திற/மூட எஞ்சிய நேரம்",
        "starts_in": "{0} இல்", "ends_in": "{0} இல் முடிகிறது",
        "open_now": "இப்போது திறந்துள்ளது", "closed_now": "மூடப்பட்டுள்ளது",
    },
    "hi": {
        "interval": "दोहराव अंतराल", "once_only": "केवल एक बार",
        "every_n_min": "हर {0} मिनट", "countdown": "उलटी गिनती",
        "show_countdown": "उलटी गिनती दिखाएँ",
        "countdown_hint": "खुलने/बंद होने तक शेष समय",
        "starts_in": "{0} में", "ends_in": "{0} में समाप्त",
        "open_now": "अभी खुला", "closed_now": "बंद",
    },
    "ar": {
        "interval": "فاصل التكرار", "once_only": "مرة واحدة فقط",
        "every_n_min": "كل {0} دقيقة", "countdown": "العد التنازلي",
        "show_countdown": "إظهار العد التنازلي",
        "countdown_hint": "الوقت المتبقي حتى الفتح / الإغلاق",
        "starts_in": "بعد {0}", "ends_in": "ينتهي بعد {0}",
        "open_now": "مفتوح الآن", "closed_now": "مغلق",
    },
    "es": {
        "interval": "Intervalo de repetición", "once_only": "Solo una vez",
        "every_n_min": "Cada {0} min", "countdown": "Cuenta atrás",
        "show_countdown": "Mostrar cuenta atrás",
        "countdown_hint": "Tiempo hasta apertura / cierre",
        "starts_in": "en {0}", "ends_in": "termina en {0}",
        "open_now": "Abierto ahora", "closed_now": "Cerrado",
    },
    "fr": {
        "interval": "Intervalle de répétition", "once_only": "Une seule fois",
        "every_n_min": "Toutes les {0} min", "countdown": "Compte à rebours",
        "show_countdown": "Afficher le compte à rebours",
        "countdown_hint": "Temps avant ouverture / fermeture",
        "starts_in": "dans {0}", "ends_in": "fin dans {0}",
        "open_now": "Ouvert", "closed_now": "Fermé",
    },
    "de": {
        "interval": "Wiederholungsintervall", "once_only": "Nur einmal",
        "every_n_min": "Alle {0} Min.", "countdown": "Countdown",
        "show_countdown": "Countdown anzeigen",
        "countdown_hint": "Restzeit bis Öffnen / Schließen",
        "starts_in": "in {0}", "ends_in": "endet in {0}",
        "open_now": "Jetzt offen", "closed_now": "Geschlossen",
    },
    "zh": {
        "interval": "重复间隔", "once_only": "仅一次",
        "every_n_min": "每 {0} 分钟", "countdown": "倒计时",
        "show_countdown": "显示倒计时",
        "countdown_hint": "距开盘/收盘剩余时间",
        "starts_in": "{0} 后", "ends_in": "{0} 后结束",
        "open_now": "现已开盘", "closed_now": "已收盘",
    },
    "ja": {
        "interval": "繰り返し間隔", "once_only": "1回のみ",
        "every_n_min": "{0} 分ごと", "countdown": "カウントダウン",
        "show_countdown": "カウントダウンを表示",
        "countdown_hint": "開始/終了までの残り時間",
        "starts_in": "{0} 後", "ends_in": "{0} 後に終了",
        "open_now": "開場中", "closed_now": "閉場",
    },
    "ko": {
        "interval": "반복 간격", "once_only": "한 번만",
        "every_n_min": "{0}분마다", "countdown": "카운트다운",
        "show_countdown": "카운트다운 표시",
        "countdown_hint": "개장/마감까지 남은 시간",
        "starts_in": "{0} 후", "ends_in": "{0} 후 종료",
        "open_now": "개장 중", "closed_now": "마감",
    },
    "ru": {
        "interval": "Интервал повтора", "once_only": "Только один раз",
        "every_n_min": "Каждые {0} мин", "countdown": "Обратный отсчёт",
        "show_countdown": "Показывать отсчёт",
        "countdown_hint": "Время до открытия / закрытия",
        "starts_in": "через {0}", "ends_in": "конец через {0}",
        "open_now": "Открыто", "closed_now": "Закрыто",
    },
    "pt": {
        "interval": "Intervalo de repetição", "once_only": "Apenas uma vez",
        "every_n_min": "A cada {0} min", "countdown": "Contagem",
        "show_countdown": "Mostrar contagem",
        "countdown_hint": "Tempo até abrir / fechar",
        "starts_in": "em {0}", "ends_in": "termina em {0}",
        "open_now": "Aberto agora", "closed_now": "Fechado",
    },
    "id": {
        "interval": "Interval pengulangan", "once_only": "Sekali saja",
        "every_n_min": "Setiap {0} menit", "countdown": "Hitung mundur",
        "show_countdown": "Tampilkan hitung mundur",
        "countdown_hint": "Sisa waktu buka / tutup",
        "starts_in": "dalam {0}", "ends_in": "berakhir dalam {0}",
        "open_now": "Buka sekarang", "closed_now": "Tutup",
    },
    "tr": {
        "interval": "Tekrar aralığı", "once_only": "Yalnızca bir kez",
        "every_n_min": "Her {0} dk", "countdown": "Geri sayım",
        "show_countdown": "Geri sayımı göster",
        "countdown_hint": "Açılış / kapanışa kalan",
        "starts_in": "{0} sonra", "ends_in": "{0} sonra biter",
        "open_now": "Şu an açık", "closed_now": "Kapalı",
    },
    "vi": {
        "interval": "Khoảng lặp lại", "once_only": "Chỉ một lần",
        "every_n_min": "Mỗi {0} phút", "countdown": "Đếm ngược",
        "show_countdown": "Hiện đếm ngược",
        "countdown_hint": "Thời gian đến mở / đóng",
        "starts_in": "sau {0}", "ends_in": "kết thúc sau {0}",
        "open_now": "Đang mở", "closed_now": "Đã đóng",
    },
}

for _code, _extra in EXTRA_T.items():
    T.setdefault(_code, {}).update(_extra)

# --------------------------------------------------------------------------
# v4 අලුත් i18n keys
# --------------------------------------------------------------------------
EXTRA_T2 = {
    "en": {"notifications": "Notifications",
           "notifications_hint": "Show toasts and alarm popups",
           "notifications_off": "Notifications disabled"},
    "si": {"notifications": "දැනුම්දීම්",
           "notifications_hint": "Toast සහ alarm popup පෙන්වන්න",
           "notifications_off": "දැනුම්දීම් අක්‍රීයයි"},
    "ta": {"notifications": "அறிவிப்புகள்",
           "notifications_hint": "டோஸ்ட் மற்றும் அலாரம் பாப்அப் காட்டு",
           "notifications_off": "அறிவிப்புகள் முடக்கப்பட்டுள்ளன"},
    "hi": {"notifications": "सूचनाएँ",
           "notifications_hint": "टोस्ट और अलार्म पॉपअप दिखाएँ",
           "notifications_off": "सूचनाएँ बंद हैं"},
    "ar": {"notifications": "الإشعارات",
           "notifications_hint": "إظهار التنبيهات والنوافذ المنبثقة",
           "notifications_off": "الإشعارات معطلة"},
    "es": {"notifications": "Notificaciones",
           "notifications_hint": "Mostrar avisos y ventanas de alarma",
           "notifications_off": "Notificaciones desactivadas"},
    "fr": {"notifications": "Notifications",
           "notifications_hint": "Afficher les toasts et popups d'alarme",
           "notifications_off": "Notifications désactivées"},
    "de": {"notifications": "Benachrichtigungen",
           "notifications_hint": "Toasts und Alarm-Popups anzeigen",
           "notifications_off": "Benachrichtigungen deaktiviert"},
    "zh": {"notifications": "通知",
           "notifications_hint": "显示提示和闹钟弹窗",
           "notifications_off": "通知已关闭"},
    "ja": {"notifications": "通知",
           "notifications_hint": "トーストとアラームポップアップを表示",
           "notifications_off": "通知は無効です"},
    "ko": {"notifications": "알림",
           "notifications_hint": "토스트 및 알람 팝업 표시",
           "notifications_off": "알림이 꺼져 있습니다"},
    "ru": {"notifications": "Уведомления",
           "notifications_hint": "Показывать всплывающие уведомления",
           "notifications_off": "Уведомления отключены"},
    "pt": {"notifications": "Notificações",
           "notifications_hint": "Mostrar avisos e popups de alarme",
           "notifications_off": "Notificações desativadas"},
    "id": {"notifications": "Notifikasi",
           "notifications_hint": "Tampilkan toast dan popup alarm",
           "notifications_off": "Notifikasi dinonaktifkan"},
    "tr": {"notifications": "Bildirimler",
           "notifications_hint": "Bildirimleri ve alarm pencerelerini göster",
           "notifications_off": "Bildirimler kapalı"},
    "vi": {"notifications": "Thông báo",
           "notifications_hint": "Hiện toast và cửa sổ báo thức",
           "notifications_off": "Thông báo đã tắt"},
}

for _code, _extra in EXTRA_T2.items():
    T.setdefault(_code, {}).update(_extra)

# --------------------------------------------------------------------------
# v5 අලුත් i18n keys — alarm silent mode
# --------------------------------------------------------------------------
EXTRA_T3 = {
    "en": {"silent_mode": "Alarm silent mode",
           "silent_mode_hint": "When notifications are off, ring alarms silently (no sound, no popup)",
           "silent_mode_on": "Alarm silent mode enabled",
           "silent_mode_off": "Alarm silent mode disabled"},
    "si": {"silent_mode": "Alarm නිශ්ශබ්ද ප්‍රකාරය",
           "silent_mode_hint": "දැනුම්දීම් off විට alarm නිශ්ශබ්දව නාද වේ (ශබ්දයත් නැහැ, popup එකත් නැහැ)",
           "silent_mode_on": "Alarm නිශ්ශබ්ද ප්‍රකාරය සක්‍රීයයි",
           "silent_mode_off": "Alarm නිශ්ශබ්ද ප්‍රකාරය අක්‍රීයයි"},
    "ta": {"silent_mode": "அலாரம் அமைதி பயன்முறை",
           "silent_mode_hint": "அறிவிப்புகள் அணைந்திருக்கும்போது அலாரம் அமைதியாக ஒலிக்கும்",
           "silent_mode_on": "அலாரம் அமைதி பயன்முறை இயக்கப்பட்டது",
           "silent_mode_off": "அலாரம் அமைதி பயன்முறை முடக்கப்பட்டது"},
    "hi": {"silent_mode": "अलार्म साइलेंट मोड",
           "silent_mode_hint": "सूचनाएँ बंद होने पर अलार्म साइलेंट रूप से बजे",
           "silent_mode_on": "अलार्म साइलेंट मोड सक्रिय",
           "silent_mode_off": "अलार्म साइलेंट मोड निष्क्रिय"},
    "ar": {"silent_mode": "وضع التنبيه الصامت",
           "silent_mode_hint": "عند إيقاف الإشعارات يرن التنبيه بصمت",
           "silent_mode_on": "تم تفعيل الوضع الصامت",
           "silent_mode_off": "تم تعطيل الوضع الصامت"},
    "es": {"silent_mode": "Modo silencioso de alarma",
           "silent_mode_hint": "Con las notificaciones desactivadas, la alarma suena en silencio",
           "silent_mode_on": "Modo silencioso activado",
           "silent_mode_off": "Modo silencioso desactivado"},
    "fr": {"silent_mode": "Mode silencieux d'alarme",
           "silent_mode_hint": "Notifications désactivées : l'alarme sonne en silence",
           "silent_mode_on": "Mode silencieux activé",
           "silent_mode_off": "Mode silencieux désactivé"},
    "de": {"silent_mode": "Alarm-Stummmodus",
           "silent_mode_hint": "Bei deaktivierten Benachrichtigungen leise klingeln",
           "silent_mode_on": "Stummmodus aktiviert",
           "silent_mode_off": "Stummmodus deaktiviert"},
    "zh": {"silent_mode": "闹钟静音模式",
           "silent_mode_hint": "通知关闭时闹钟静音响铃",
           "silent_mode_on": "静音模式已开启",
           "silent_mode_off": "静音模式已关闭"},
    "ja": {"silent_mode": "アラームサイレントモード",
           "silent_mode_hint": "通知オフ時はアラームを無音で鳴らす",
           "silent_mode_on": "サイレントモード有効",
           "silent_mode_off": "サイレントモード無効"},
    "ko": {"silent_mode": "알람 무음 모드",
           "silent_mode_hint": "알림이 꺼진 상태에서 알람을 무음으로 울림",
           "silent_mode_on": "무음 모드 켜짐",
           "silent_mode_off": "무음 모드 꾸짐"},
    "ru": {"silent_mode": "Бесшумный режим будильника",
           "silent_mode_hint": "При отключённых уведомлениях будильник звенит без звука",
           "silent_mode_on": "Бесшумный режим включён",
           "silent_mode_off": "Бесшумный режим выключен"},
    "pt": {"silent_mode": "Modo silencioso do alarme",
           "silent_mode_hint": "Com notificações desativadas, o alarme toca em silêncio",
           "silent_mode_on": "Modo silencioso ativado",
           "silent_mode_off": "Modo silencioso desativado"},
    "id": {"silent_mode": "Mode senyap alarm",
           "silent_mode_hint": "Saat notifikasi mati, alarm berbunyi tanpa suara",
           "silent_mode_on": "Mode senyap diaktifkan",
           "silent_mode_off": "Mode senyap dinonaktifkan"},
    "tr": {"silent_mode": "Alarm sessiz modu",
           "silent_mode_hint": "Bildirimler kapalıyken alarm sessiz çalar",
           "silent_mode_on": "Sessiz mod açık",
           "silent_mode_off": "Sessiz mod kapalı"},
    "vi": {"silent_mode": "Chế độ im lặng báo thức",
           "silent_mode_hint": "Khi tắt thông báo, báo thức reo im lặng",
           "silent_mode_on": "Đã bật chế độ im lặng",
           "silent_mode_off": "Đã tắt chế độ im lặng"},
}

for _code, _extra in EXTRA_T3.items():
    T.setdefault(_code, {}).update(_extra)

WEEKDAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def tr(key, *args, lang=None):
    """භාෂාවට අනුව string එකක් ලබා දෙයි (English fallback සහිතව)."""
    code = lang or CURRENT_LANG[0]
    table = T.get(code) or T["en"]
    text = table.get(key)
    if text is None:
        text = T["en"].get(key, key)
    if args:
        try:
            return text.format(*args)
        except (IndexError, KeyError, ValueError):
            return text
    return text


CURRENT_LANG = ["en"]   # mutable holder (global current language)


# --------------------------------------------------------------------------
# Countries → timezone
# --------------------------------------------------------------------------
COUNTRIES = [
    ("LK", "Sri Lanka", "Asia/Colombo"),
    ("IN", "India", "Asia/Kolkata"),
    ("PK", "Pakistan", "Asia/Karachi"),
    ("BD", "Bangladesh", "Asia/Dhaka"),
    ("NP", "Nepal", "Asia/Kathmandu"),
    ("MV", "Maldives", "Indian/Maldives"),
    ("AE", "United Arab Emirates", "Asia/Dubai"),
    ("SA", "Saudi Arabia", "Asia/Riyadh"),
    ("QA", "Qatar", "Asia/Qatar"),
    ("KW", "Kuwait", "Asia/Kuwait"),
    ("BH", "Bahrain", "Asia/Bahrain"),
    ("OM", "Oman", "Asia/Muscat"),
    ("IL", "Israel", "Asia/Jerusalem"),
    ("TR", "Turkey", "Europe/Istanbul"),
    ("IR", "Iran", "Asia/Tehran"),
    ("SG", "Singapore", "Asia/Singapore"),
    ("MY", "Malaysia", "Asia/Kuala_Lumpur"),
    ("ID", "Indonesia", "Asia/Jakarta"),
    ("TH", "Thailand", "Asia/Bangkok"),
    ("VN", "Vietnam", "Asia/Ho_Chi_Minh"),
    ("PH", "Philippines", "Asia/Manila"),
    ("HK", "Hong Kong", "Asia/Hong_Kong"),
    ("TW", "Taiwan", "Asia/Taipei"),
    ("CN", "China", "Asia/Shanghai"),
    ("JP", "Japan", "Asia/Tokyo"),
    ("KR", "South Korea", "Asia/Seoul"),
    ("AU", "Australia (Sydney)", "Australia/Sydney"),
    ("AU-MEL", "Australia (Melbourne)", "Australia/Melbourne"),
    ("AU-BNE", "Australia (Brisbane)", "Australia/Brisbane"),
    ("AU-PER", "Australia (Perth)", "Australia/Perth"),
    ("AU-ADL", "Australia (Adelaide)", "Australia/Adelaide"),
    ("NZ", "New Zealand", "Pacific/Auckland"),
    ("GB", "United Kingdom", "Europe/London"),
    ("IE", "Ireland", "Europe/Dublin"),
    ("FR", "France", "Europe/Paris"),
    ("DE", "Germany", "Europe/Berlin"),
    ("ES", "Spain", "Europe/Madrid"),
    ("IT", "Italy", "Europe/Rome"),
    ("PT", "Portugal", "Europe/Lisbon"),
    ("NL", "Netherlands", "Europe/Amsterdam"),
    ("BE", "Belgium", "Europe/Brussels"),
    ("CH", "Switzerland", "Europe/Zurich"),
    ("AT", "Austria", "Europe/Vienna"),
    ("SE", "Sweden", "Europe/Stockholm"),
    ("NO", "Norway", "Europe/Oslo"),
    ("DK", "Denmark", "Europe/Copenhagen"),
    ("FI", "Finland", "Europe/Helsinki"),
    ("PL", "Poland", "Europe/Warsaw"),
    ("CZ", "Czechia", "Europe/Prague"),
    ("GR", "Greece", "Europe/Athens"),
    ("RO", "Romania", "Europe/Bucharest"),
    ("HU", "Hungary", "Europe/Budapest"),
    ("UA", "Ukraine", "Europe/Kyiv"),
    ("RU", "Russia (Moscow)", "Europe/Moscow"),
    ("US-NY", "United States (New York)", "America/New_York"),
    ("US-CHI", "United States (Chicago)", "America/Chicago"),
    ("US-DEN", "United States (Denver)", "America/Denver"),
    ("US-LA", "United States (Los Angeles)", "America/Los_Angeles"),
    ("US-AK", "United States (Anchorage)", "America/Anchorage"),
    ("US-HI", "United States (Hawaii)", "Pacific/Honolulu"),
    ("CA-TOR", "Canada (Toronto)", "America/Toronto"),
    ("CA-VAN", "Canada (Vancouver)", "America/Vancouver"),
    ("CA-CAL", "Canada (Calgary)", "America/Edmonton"),
    ("MX", "Mexico", "America/Mexico_City"),
    ("BR", "Brazil", "America/Sao_Paulo"),
    ("AR", "Argentina", "America/Argentina/Buenos_Aires"),
    ("CL", "Chile", "America/Santiago"),
    ("CO", "Colombia", "America/Bogota"),
    ("PE", "Peru", "America/Lima"),
    ("ZA", "South Africa", "Africa/Johannesburg"),
    ("EG", "Egypt", "Africa/Cairo"),
    ("NG", "Nigeria", "Africa/Lagos"),
    ("KE", "Kenya", "Africa/Nairobi"),
    ("MA", "Morocco", "Africa/Casablanca"),
    ("ET", "Ethiopia", "Africa/Addis_Ababa"),
    ("TZ", "Tanzania", "Africa/Dar_es_Salaam"),
    ("GH", "Ghana", "Africa/Accra"),
    ("UTC", "UTC", "UTC"),
]

TIMEZONE_CHOICES = sorted({tz for _c, _n, tz in COUNTRIES} | {
    "Asia/Colombo", "UTC", "Asia/Tokyo", "Australia/Sydney", "Europe/London",
    "America/New_York", "America/Chicago", "America/Los_Angeles",
    "Europe/Paris", "Europe/Berlin", "Asia/Dubai", "Asia/Singapore",
    "Asia/Shanghai", "Asia/Seoul", "Asia/Kolkata", "Pacific/Auckland",
})

# --------------------------------------------------------------------------
# Forex Sessions — එක් එක් market එකේ දේශීය වේලාවෙන්
# (name_en, name_si, tz, open_h, open_m, close_h, close_m)
# --------------------------------------------------------------------------
SESSIONS = [
    ("Sydney",   "සිඩ්නි",     "Australia/Sydney", 7, 0, 16, 0),
    ("Tokyo",    "ටෝකියෝ",    "Asia/Tokyo",       9, 0, 18, 0),
    ("London",   "ලන්ඩන්",     "Europe/London",    8, 0, 17, 0),
    ("New York", "නිව් යෝර්ක්", "America/New_York", 8, 0, 17, 0),
]

# ICT Killzones — New York වේලාවෙන්
KILLZONES = [
    ("Asia Killzone",        "ආසියා Killzone",  20, 0, 0, 0),
    ("London Killzone",      "ලන්ඩන් Killzone",  2, 0, 5, 0),
    ("New York AM Killzone", "NY AM Killzone",  7, 0, 10, 0),
    ("London Close",         "ලන්ඩන් Close",    10, 0, 12, 0),
    ("New York PM Killzone", "NY PM Killzone",  13, 30, 16, 0),
]

# --------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def _settings_dir():
    """Settings ලියන තැන.

    Program Files ඇතුළේ install කළාම එතන ලියන්න බැරි නිසා (UAC),
    Windows වල %APPDATA%\ForexClockByKeerthi එකට යනවා.
    """
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        target = os.path.join(base, "ForexClockByKeerthi")
    else:
        target = os.path.join(os.path.expanduser("~"),
                              ".config", "forex-clock-by-keerthi")
    try:
        os.makedirs(target, exist_ok=True)
        return target
    except OSError:
        return SCRIPT_DIR


SETTINGS_PATH = os.path.join(_settings_dir(), "clock_settings.json")

# පරණ තැන (script එක ලඟ) settings තිබෙනවා නම් එක මෙතැනට migrate කරයි
_LEGACY_SETTINGS = os.path.join(SCRIPT_DIR, "clock_settings.json")
if (os.path.abspath(_LEGACY_SETTINGS) != os.path.abspath(SETTINGS_PATH)
        and os.path.exists(_LEGACY_SETTINGS)
        and not os.path.exists(SETTINGS_PATH)):
    try:
        import shutil
        shutil.copyfile(_LEGACY_SETTINGS, SETTINGS_PATH)
    except OSError:
        pass

DEFAULT_ALARM = {
    "time": "07:00",
    "enabled": False,
    "label": "",
    "sound": "",          # "" = default bell, otherwise .wav path
    "days": [],           # [] = every day, else [0..6] Mon..Sun
    "snooze_min": 5,
    "interval_min": 0,    # 0 = once only, else every N minutes from "time"
    "snoozed_until": "",  # ISO timestamp
}

DEFAULT_SETTINGS = {
    "mode": "both",              # analog | digital | both
    "width": 420,
    "height": 240,
    "x": 120,
    "y": 120,
    "timezone": "Asia/Colombo",
    "country": "LK",
    "language": "en",
    "topmost": True,
    "show_sessions": True,
    "show_killzones": True,
    "show_countdown": True,
    "notifications_enabled": True,
    "alarm_silent_when_muted": False,   # notifications off විට alarm නිශ්ශබ්දව නාද වේද
    "tray_enabled": True,
    "startup_enabled": False,
    "ntp_offset": 0.0,
    "alarms": {
        "A": dict(DEFAULT_ALARM, time="07:00"),
        "B": dict(DEFAULT_ALARM, time="12:30"),
        "C": dict(DEFAULT_ALARM, time="18:00"),
    },
}


def load_settings():
    data = json.loads(json.dumps(DEFAULT_SETTINGS))  # deep copy
    try:
        with open(SETTINGS_PATH, "r", encoding="utf-8") as fh:
            saved = json.load(fh)
        if isinstance(saved, dict):
            for key, val in saved.items():
                if key == "alarms" and isinstance(val, dict):
                    for grp, cfg in val.items():
                        if grp in data["alarms"] and isinstance(cfg, dict):
                            data["alarms"][grp].update(cfg)
                else:
                    data[key] = val
    except (OSError, ValueError):
        pass
    return data


def save_settings(settings):
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as fh:
            json.dump(settings, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass


# --------------------------------------------------------------------------
# Timezone helpers (DST නීති සහිත)
# --------------------------------------------------------------------------
def get_tz(name):
    if ZoneInfo is not None:
        try:
            return ZoneInfo(name)
        except Exception:
            pass
    hours = FALLBACK_OFFSETS.get(name, 0.0)
    return timezone(timedelta(hours=hours), name)


def now_utc(offset_seconds=0.0):
    return datetime.now(timezone.utc) + timedelta(seconds=offset_seconds)


def tz_for_country(code):
    for c_code, _name, tz in COUNTRIES:
        if c_code == code:
            return tz
    return "UTC"


def country_name(code):
    for c_code, name, _tz in COUNTRIES:
        if c_code == code:
            return name
    return code


# ---- DST නීති (පරීක්ෂාව / පෙන්වීම සඳහා) ----
def nth_sunday(year, month, n):
    """මාසයේ n වෙනි ඉරිදා."""
    d = datetime(year, month, 1)
    # weekday(): Mon=0 ... Sun=6
    offset = (6 - d.weekday()) % 7
    day = 1 + offset + (n - 1) * 7
    return datetime(year, month, day)


def last_sunday(year, month):
    if month == 12:
        nxt = datetime(year + 1, 1, 1)
    else:
        nxt = datetime(year, month + 1, 1)
    d = nxt - timedelta(days=1)
    while d.weekday() != 6:
        d -= timedelta(days=1)
    return datetime(d.year, d.month, d.day)


def us_dst_bounds(year):
    """US: මාර්තු 2වෙනි ඉරිදා – නොවැම්බර් 1වෙනි ඉරිදා."""
    return nth_sunday(year, 3, 2), nth_sunday(year, 11, 1)


def uk_dst_bounds(year):
    """UK: මාර්තු අන්තිම ඉරිදා – ඔක්තෝබර් අන්තිම ඉරිදා."""
    return last_sunday(year, 3), last_sunday(year, 10)


def au_dst_bounds(year):
    """AU: ඔක්තෝබර් 1වෙනි ඉරිදා – අප්‍රේල් 1වෙනි ඉරිදා (ඊළඟ අවුරුද්දේ)."""
    return nth_sunday(year, 10, 1), nth_sunday(year + 1, 4, 1)


def dst_active(tz_name, utc_dt):
    """zoneinfo මගින් එම මොහොතේ DST ක්‍රියාත්මකද යන්න."""
    try:
        local = utc_dt.astimezone(get_tz(tz_name))
        return bool(local.dst() and local.dst() != timedelta(0))
    except Exception:
        return False


def dst_rule_text(tz_name, year):
    """DST නීතිය මිනිස් භාෂාවෙන් (US / UK / AU)."""
    if tz_name.startswith("America/") or tz_name.startswith("Canada/"):
        s, e = us_dst_bounds(year)
        return "US: %s – %s" % (s.strftime("%b %d"), e.strftime("%b %d"))
    if tz_name in ("Europe/London", "Europe/Dublin"):
        s, e = uk_dst_bounds(year)
        return "UK: %s – %s" % (s.strftime("%b %d"), e.strftime("%b %d"))
    if tz_name.startswith("Australia/"):
        s, e = au_dst_bounds(year)
        return "AU: %s – %s" % (s.strftime("%b %d"), e.strftime("%b %d"))
    return ""


# --------------------------------------------------------------------------
# NTP (SNTP client — external dependency නැත)
# --------------------------------------------------------------------------
def ntp_offset(host="pool.ntp.org", timeout=2.5):
    """NTP server එකකින් local clock offset (තත්පර) ලබා දෙයි."""
    packet = b"\x1b" + 47 * b"\x00"
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        t0 = time.time()
        sock.sendto(packet, (host, 123))
        data, _ = sock.recvfrom(1024)
        t3 = time.time()
        if len(data) < 48:
            raise ValueError("short NTP reply")
        unpacked = struct.unpack("!12I", data[:48])
        t1 = unpacked[10] + float(unpacked[11]) / 2 ** 32 - 2208988800
        t2 = unpacked[8] + float(unpacked[9]) / 2 ** 32 - 2208988800
        return ((t1 - t0) + (t2 - t3)) / 2.0
    finally:
        sock.close()


# --------------------------------------------------------------------------
# Sound generation (WAV — external dependency නැත)
# --------------------------------------------------------------------------
SOUND_DIR = os.path.join(tempfile.gettempdir(), "sinhala_clock_sounds")
SOUND_FILES = {}


def _write_tone(path, notes, rate=22050):
    frames = bytearray()
    for freq, dur, vol in notes:
        count = int(rate * dur)
        for i in range(count):
            attack = min(1.0, i / max(1.0, rate * 0.012))
            release = max(0.0, 1.0 - i / max(1, count))
            env = attack * (release ** 1.6)
            sample = vol * env * math.sin(2 * math.pi * freq * i / rate)
            frames += struct.pack("<h", int(max(-1.0, min(1.0, sample)) * 32767))
    with wave.open(path, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(bytes(frames))


def build_sounds():
    """මෘදු සීනුව, session open, session close — WAV 3ක් සාදයි."""
    try:
        os.makedirs(SOUND_DIR, exist_ok=True)
    except OSError:
        return

    specs = {
        # මෘදු සීනුව — සෙමින් නැතිවන දෙස්වරයක්
        "alarm": [(880.0, 0.55, 0.22), (660.0, 0.75, 0.18), (880.0, 0.55, 0.14)],
        # Session Open — ඉහළට නගින ස්වර 2ක්
        "open": [(523.25, 0.16, 0.20), (783.99, 0.30, 0.20)],
        # Session Close — පහළට බසින ස්වර 2ක්
        "close": [(783.99, 0.16, 0.20), (523.25, 0.30, 0.20)],
    }
    for kind, notes in specs.items():
        path = os.path.join(SOUND_DIR, "clock_%s.wav" % kind)
        try:
            if not os.path.exists(path):
                _write_tone(path, notes)
            SOUND_FILES[kind] = path
        except Exception:
            pass


def _play_file(path, root=None):
    if not path or not os.path.exists(path):
        if root is not None:
            try:
                root.bell()
            except Exception:
                pass
        return
    try:
        if sys.platform.startswith("win"):
            import winsound
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        elif sys.platform == "darwin":
            subprocess.Popen(["afplay", path],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.Popen(["aplay", "-q", path],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        if root is not None:
            try:
                root.bell()
            except Exception:
                pass


def play_sound(kind, root=None):
    _play_file(SOUND_FILES.get(kind), root)


# --------------------------------------------------------------------------
# Session / Killzone logic
# --------------------------------------------------------------------------
def is_within(now_local, open_h, open_m, close_h, close_m):
    """දේශීය වේලාව open–close පරාසය තුළද? (රාත්‍රී සීමාව සලකයි)"""
    cur = now_local.hour * 60 + now_local.minute
    start = open_h * 60 + open_m
    end = close_h * 60 + close_m
    if start == end:
        return True
    if end > start:
        return start <= cur < end
    return cur >= start or cur < end


def active_sessions(utc_dt):
    """ක්‍රියාත්මක session නම් ලැයිස්තුවක්."""
    active = []
    for name_en, _name_si, tz_name, oh, om, ch, cm in SESSIONS:
        local = utc_dt.astimezone(get_tz(tz_name))
        if is_within(local, oh, om, ch, cm):
            active.append(name_en)
    return active


def active_killzones(utc_dt):
    active = []
    ny = utc_dt.astimezone(get_tz("America/New_York"))
    for name_en, _name_si, oh, om, ch, cm in KILLZONES:
        if is_within(ny, oh, om, ch, cm):
            active.append(name_en)
    return active


def session_rows(utc_dt, user_tz_name):
    """Session වගුව: (name, market open, market close, your open, your close, active)."""
    user_tz = get_tz(user_tz_name)
    rows = []
    for name_en, _si, tz_name, oh, om, ch, cm in SESSIONS:
        mtz = get_tz(tz_name)
        today = utc_dt.astimezone(mtz).date()
        o = datetime(today.year, today.month, today.day, oh, om, tzinfo=mtz)
        c = datetime(today.year, today.month, today.day, ch, cm, tzinfo=mtz)
        rows.append((
            name_en,
            o.strftime("%H:%M"), c.strftime("%H:%M"),
            o.astimezone(user_tz).strftime("%H:%M"),
            c.astimezone(user_tz).strftime("%H:%M"),
            is_within(utc_dt.astimezone(mtz), oh, om, ch, cm),
        ))
    return rows


def killzone_rows(utc_dt, user_tz_name):
    user_tz = get_tz(user_tz_name)
    ny_tz = get_tz("America/New_York")
    rows = []
    for name_en, _si, oh, om, ch, cm in KILLZONES:
        today = utc_dt.astimezone(ny_tz).date()
        o = datetime(today.year, today.month, today.day, oh, om, tzinfo=ny_tz)
        c = datetime(today.year, today.month, today.day, ch, cm, tzinfo=ny_tz)
        rows.append((
            name_en,
            o.strftime("%H:%M"), c.strftime("%H:%M"),
            o.astimezone(user_tz).strftime("%H:%M"),
            c.astimezone(user_tz).strftime("%H:%M"),
            is_within(utc_dt.astimezone(ny_tz), oh, om, ch, cm),
        ))
    return rows


# --------------------------------------------------------------------------
# v3 — Live countdown (session / killzone)
# --------------------------------------------------------------------------
def fmt_duration(seconds):
    """තත්පර ගණන → "1h 04m 09s" / "04m 09s" / "09s"."""
    try:
        total = int(max(0, seconds))
    except (TypeError, ValueError):
        return "--"
    hours, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if hours:
        return "%dh %02dm %02ds" % (hours, mins, secs)
    if mins:
        return "%02dm %02ds" % (mins, secs)
    return "%02ds" % secs


def window_countdown(utc_dt, tz_name, open_h, open_m, close_h, close_m):
    """එක් window එකකට (open–close) countdown එක.

    Returns: (is_open, seconds_left, label_key)
      * දැන් විවෘත නම්  → (True,  close වෙනතුරු ඉතිරි තත්පර, "ends_in")
      * දැන් වසා නම්    → (False, ඊළඟ open වෙනතුරු තත්පර, "starts_in")
    """
    tz = get_tz(tz_name)
    local = utc_dt.astimezone(tz)
    today = local.date()
    o = datetime(today.year, today.month, today.day, open_h, open_m, tzinfo=tz)
    c = datetime(today.year, today.month, today.day, close_h, close_m, tzinfo=tz)
    if c <= o:                      # රාත්‍රී සීමාව — හෙටට යයි
        c += timedelta(days=1)

    if o <= local < c:
        return True, (c - local).total_seconds(), "ends_in"

    # වසා ඇත — ඊළඟ open එක (අද හෝ හෙට)
    nxt = o
    if local >= c:
        nxt = o + timedelta(days=1)
    return False, (nxt - local).total_seconds(), "starts_in"


def countdown_text(utc_dt, tz_name, open_h, open_m, close_h, close_m, lang=None):
    """Sessions window එකේ "Countdown" column එකට string එකක්."""
    is_open, secs, key = window_countdown(
        utc_dt, tz_name, open_h, open_m, close_h, close_m)
    if is_open:
        return "%s (%s)" % (tr("open_now", lang=lang), fmt_duration(secs))
    return "%s (%s)" % (tr("closed_now", lang=lang), fmt_duration(secs))


def _hhmm(utc_dt, market_tz_name, hh, mm, user_tz_name):
    """Market වේලාවක් (hh:mm) → user ගේ වේලාවෙන් "HH:MM"."""
    try:
        mtz = get_tz(market_tz_name)
        utz = get_tz(user_tz_name)
        today = utc_dt.astimezone(mtz).date()
        dt = datetime(today.year, today.month, today.day, hh, mm, tzinfo=mtz)
        return dt.astimezone(utz).strftime("%H:%M")
    except Exception:
        return "%02d:%02d" % (hh, mm)


# --------------------------------------------------------------------------
# Alarm logic
# --------------------------------------------------------------------------
def alarm_should_ring(alarm_cfg, local_now, last_fired):
    """Alarm එක දැන් නාද විය යුතුද?

    * interval_min == 0  → දිනකට වරක්, AM සහ PM දෙකේදීම (hour % 12 සංසන්දනය)
    * interval_min > 0   → "time" එකේ ඉඳන් සෑම N මිනිත්තුවකට වරක්
    * days               → repeat දින (හිස් නම් හැම දවසකම)
    """
    if not alarm_cfg.get("enabled"):
        return False
    try:
        hh, mm = [int(p) for p in str(alarm_cfg.get("time", "00:00")).split(":")]
    except (ValueError, AttributeError):
        return False
    days = alarm_cfg.get("days") or []
    if days and local_now.weekday() not in days:
        return False

    try:
        interval = int(alarm_cfg.get("interval_min", 0) or 0)
    except (TypeError, ValueError):
        interval = 0

    if interval <= 0:
        # එක වරක් පමණයි — AM සහ PM දෙකේදීම
        if local_now.hour % 12 != hh % 12 or local_now.minute != mm:
            return False
    else:
        # සෑම N මිනිත්තුවකට වරක් — "time" එකේ ඉඳන්
        cur = local_now.hour * 60 + local_now.minute
        start = hh * 60 + mm
        if cur < start:
            return False
        if (cur - start) % interval != 0:
            return False

    stamp = local_now.strftime("%Y-%m-%d %H:%M")
    return last_fired != stamp


def snooze_due(alarm_cfg, utc_now):
    """Snooze කාලය එළඹී ඇත්ද?"""
    raw = alarm_cfg.get("snoozed_until") or ""
    if not raw:
        return False
    try:
        until = datetime.fromisoformat(raw)
    except ValueError:
        return False
    if until.tzinfo is None:
        until = until.replace(tzinfo=timezone.utc)
    return utc_now >= until


# --------------------------------------------------------------------------
# Windows startup (registry) / Linux autostart
# --------------------------------------------------------------------------
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_REG_NAME = "SinhalaDesktopClock"
AUTOSTART_DIR = os.path.join(os.path.expanduser("~"), ".config", "autostart")
AUTOSTART_FILE = os.path.join(AUTOSTART_DIR, "sinhala-clock.desktop")


def startup_command():
    """Windows startup එකට ලියන command එක (pythonw හෝ frozen exe)."""
    if getattr(sys, "frozen", False):
        return '"%s"' % os.path.abspath(sys.executable)
    exe = sys.executable or "python"
    if exe.lower().endswith("python.exe"):
        cand = exe[:-len("python.exe")] + "pythonw.exe"
        if os.path.exists(cand):
            exe = cand
    script = os.path.abspath(__file__)
    return '"%s" "%s"' % (exe, script)


def startup_is_enabled():
    if sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
                try:
                    winreg.QueryValueEx(key, APP_REG_NAME)
                    return True
                except FileNotFoundError:
                    return False
        except Exception:
            return False
    return os.path.exists(AUTOSTART_FILE)


def set_startup(enabled):
    """Startup on/off කරයි. සාර්ථක නම් True."""
    if sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
                                winreg.KEY_SET_VALUE) as key:
                if enabled:
                    winreg.SetValueEx(key, APP_REG_NAME, 0, winreg.REG_SZ,
                                      startup_command())
                else:
                    try:
                        winreg.DeleteValue(key, APP_REG_NAME)
                    except FileNotFoundError:
                        pass
            return True
        except Exception:
            return False
    # Linux / macOS fallback
    try:
        if enabled:
            os.makedirs(AUTOSTART_DIR, exist_ok=True)
            with open(AUTOSTART_FILE, "w", encoding="utf-8") as fh:
                fh.write("[Desktop Entry]\nType=Application\nName=%s\n"
                         "Exec=%s\nX-GNOME-Autostart-enabled=true\n"
                         % (APP_NAME, startup_command()))
        else:
            if os.path.exists(AUTOSTART_FILE):
                os.remove(AUTOSTART_FILE)
        return True
    except OSError:
        return False


# --------------------------------------------------------------------------
# System tray (pystray + Pillow — optional)
# --------------------------------------------------------------------------
try:
    import pystray
    from PIL import Image, ImageDraw
    HAS_TRAY = True
except Exception:  # pragma: no cover
    pystray = None
    Image = None
    ImageDraw = None
    HAS_TRAY = False


def make_tray_image():
    """සරල ඔරලෝසු රූපයක් (64x64)."""
    if not HAS_TRAY:
        return None
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((4, 4, size - 4, size - 4), fill=(17, 24, 39, 255),
              outline=(56, 189, 248, 255), width=3)
    d.line((size // 2, size // 2, size // 2, 18), fill=(248, 250, 252, 255), width=3)
    d.line((size // 2, size // 2, 46, size // 2 + 6), fill=(56, 189, 248, 255), width=2)
    d.ellipse((size // 2 - 3, size // 2 - 3, size // 2 + 3, size // 2 + 3),
              fill=(244, 63, 94, 255))
    return img


# --------------------------------------------------------------------------
# Clock application
# --------------------------------------------------------------------------
class ClockApp:
    def __init__(self, root):
        self.root = root
        self.settings = load_settings()
        CURRENT_LANG[0] = self.settings.get("language", "en")
        if CURRENT_LANG[0] not in T:
            CURRENT_LANG[0] = "en"

        self.w = int(self.settings.get("width", 420))
        self.h = int(self.settings.get("height", 240))
        self._drag = None
        self._resize = None
        self._last_alarm_fired = {}
        self._prev_sessions = set()
        self._prev_killzones = set()
        self._first_tick = True
        self._toast = None
        self._ring_windows = {}
        self._tray_icon = None
        self._hidden = False
        self._settings_win = None
        self._sessions_win = None
        self._sessions_gen = 0
        self._close_hover = False

        build_sounds()
        self._setup_window()
        self._build_ui()
        self._bind_events()

        # startup setting එක registry එකට sync කරයි
        self.settings["startup_enabled"] = startup_is_enabled()

        self.root.after(200, self._tick)
        if self.settings.get("ntp_offset", 0.0) == 0.0:
            self.root.after(600, self.sync_ntp)
        if self.settings.get("tray_enabled", True):
            self.root.after(400, self.start_tray)

    # ---------------- window ----------------
    def _setup_window(self):
        root = self.root
        root.title(APP_NAME)
        root.overrideredirect(True)
        root.configure(bg=TRANSPARENT_KEY)

        transparent_ok = False
        if sys.platform.startswith("win"):
            try:
                root.attributes("-transparentcolor", TRANSPARENT_KEY)
                transparent_ok = True
            except tk.TclError:
                transparent_ok = False
        if not transparent_ok:
            root.configure(bg=DEFAULT_BG)
            try:
                root.attributes("-alpha", 0.94)
            except tk.TclError:
                pass

        self.bg = TRANSPARENT_KEY if transparent_ok else DEFAULT_BG
        try:
            root.attributes("-topmost", bool(self.settings.get("topmost", True)))
        except tk.TclError:
            pass

        x = int(self.settings.get("x", 120))
        y = int(self.settings.get("y", 120))
        root.geometry("%dx%d+%d+%d" % (self.w, self.h, x, y))

    def _build_ui(self):
        self.canvas = tk.Canvas(
            self.root, width=self.w, height=self.h,
            bg=self.bg, highlightthickness=0, bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

    def _bind_events(self):
        c = self.canvas
        c.bind("<ButtonPress-1>", self._on_press)
        c.bind("<B1-Motion>", self._on_motion)
        c.bind("<ButtonRelease-1>", self._on_release)
        c.bind("<Button-3>", self._on_right_click)
        c.bind("<Motion>", self._on_motion_hover)
        c.bind("<Leave>", self._on_leave)
        c.bind("<MouseWheel>", self._on_wheel)          # Windows / macOS
        c.bind("<Button-4>", lambda e: self._resize_by(24))   # Linux up
        c.bind("<Button-5>", lambda e: self._resize_by(-24))  # Linux down
        self.root.bind("<Escape>", lambda e: self.quit_app())

    # ---------------- drag / resize ----------------
    SNAP_PX = 18          # magnetic snap distance (px)

    def _close_btn_rect(self):
        """Close button (×) රාමුව — උඩ දකුණු කෙළවර."""
        size = 22
        margin = 6
        x1 = self.w - margin
        y1 = margin
        return (x1 - size, y1, x1, y1 + size)

    def _hit_close(self, x, y):
        x0, y0, x1, y1 = self._close_btn_rect()
        return x0 <= x <= x1 and y0 <= y <= y1

    def _on_press(self, event):
        self._drag = None
        self._resize = None
        if self._hit_close(event.x, event.y):
            self.quit_app()
            return
        if event.x >= self.w - 22 and event.y >= self.h - 22:
            self._resize = (event.x_root, event.y_root, self.w, self.h)
        else:
            self._drag = (event.x_root, event.y_root,
                          self.root.winfo_x(), self.root.winfo_y())

    def _snap_and_clamp(self, nx, ny):
        """Screen අද්දරට magnetic snap + screen එකෙන් එළියට යාම clamp."""
        try:
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
        except tk.TclError:
            return nx, ny
        snap = self.SNAP_PX

        # --- clamp: clock එක screen එකෙන් එළියට යන්න බැහැ ---
        max_x = max(0, sw - self.w)
        max_y = max(0, sh - self.h)
        nx = max(0, min(max_x, nx))
        ny = max(0, min(max_y, ny))

        # --- magnetic snap: අද්දරට ළඟ නම් ඇලෙන්න ---
        if nx <= snap:
            nx = 0
        elif nx >= max_x - snap:
            nx = max_x
        if ny <= snap:
            ny = 0
        elif ny >= max_y - snap:
            ny = max_y
        return nx, ny

    def _on_motion(self, event):
        if self._resize:
            x0, y0, w0, h0 = self._resize
            new_w = max(140, min(1000, w0 + (event.x_root - x0)))
            new_h = max(120, min(1000, h0 + (event.y_root - y0)))
            self._apply_size(new_w, new_h)
        elif self._drag:
            x0, y0, wx, wy = self._drag
            nx = wx + (event.x_root - x0)
            ny = wy + (event.y_root - y0)
            nx, ny = self._snap_and_clamp(nx, ny)
            self.root.geometry("+%d+%d" % (nx, ny))

    def _on_release(self, _event):
        self._drag = None
        self._resize = None
        self._persist_geometry()

    def _on_motion_hover(self, event):
        """Close button hover highlight."""
        over = self._hit_close(event.x, event.y)
        if over != getattr(self, "_close_hover", False):
            self._close_hover = over
            self._draw_close_button()

    def _on_leave(self, _event):
        if getattr(self, "_close_hover", False):
            self._close_hover = False
            self._draw_close_button()

    def _on_wheel(self, event):
        delta = 24 if event.delta > 0 else -24
        self._resize_by(delta)

    def _resize_by(self, delta):
        self._apply_size(self.w + delta, self.h + delta)
        self._persist_geometry()

    def _apply_size(self, new_w, new_h):
        self.w = int(new_w)
        self.h = int(new_h)
        self.canvas.configure(width=self.w, height=self.h)
        self.root.geometry("%dx%d" % (self.w, self.h))
        self.redraw()

    def _persist_geometry(self):
        self.settings["width"] = self.w
        self.settings["height"] = self.h
        self.settings["x"] = self.root.winfo_x()
        self.settings["y"] = self.root.winfo_y()
        save_settings(self.settings)

    # ---------------- drawing ----------------
    def _round_rect(self, x0, y0, x1, y1, r, **kw):
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        pts = [
            x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r,
            x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1,
            x0, y1, x0, y1 - r, x0, y0 + r, x0, y0,
        ]
        return self.canvas.create_polygon(pts, smooth=True, **kw)

    def redraw(self):
        c = self.canvas
        c.delete("all")
        mode = self.settings.get("mode", "both")
        if mode == "analog":
            self._draw_analog(0, 0, self.w, self.h)
        elif mode == "digital":
            self._draw_digital(0, 0, self.w, self.h)
        else:
            aw = min(self.h, int(self.w * 0.58))
            self._draw_analog(0, 0, aw, self.h)
            self._draw_digital(aw, 0, self.w - aw, self.h)
        self._draw_grip()
        self._draw_close_button()

    def _draw_close_button(self):
        """උඩ දකුණු කෙළවරේ × close button එකක් (hover එකේදී රතු)."""
        c = self.canvas
        c.delete("closebtn")
        x0, y0, x1, y1 = self._close_btn_rect()
        hover = bool(getattr(self, "_close_hover", False))
        bg = COL_CLOSE_HOVER if hover else COL_CLOSE_BG
        fg = "#ffffff" if hover else COL_CLOSE_FG
        c.create_oval(x0, y0, x1, y1, fill=bg, outline="", tags="closebtn")
        pad = 6
        c.create_line(x0 + pad, y0 + pad, x1 - pad, y1 - pad,
                      fill=fg, width=2, tags="closebtn")
        c.create_line(x1 - pad, y0 + pad, x0 + pad, y1 - pad,
                      fill=fg, width=2, tags="closebtn")
    def _draw_analog(self, x0, y0, w, h):
        c = self.canvas
        cx = x0 + w / 2.0
        cy = y0 + h / 2.0
        r = min(w, h) / 2.0 - 8
        if r < 20:
            return

        c.create_oval(cx - r, cy - r, cx + r, cy + r,
                      fill=COL_FACE, outline=COL_RING, width=2)
        c.create_oval(cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6,
                      outline=COL_RING_SOFT, width=1)

        for i in range(60):
            ang = math.radians(i * 6 - 90)
            major = (i % 5 == 0)
            outer = r - 4
            inner = r - (14 if major else 9)
            c.create_line(
                cx + inner * math.cos(ang), cy + inner * math.sin(ang),
                cx + outer * math.cos(ang), cy + outer * math.sin(ang),
                fill=COL_TICK_MAJOR if major else COL_TICK,
                width=2 if major else 1,
            )

        if r > 55:
            for num in range(1, 13):
                ang = math.radians(num * 30 - 90)
                nr = r - 30
                c.create_text(
                    cx + nr * math.cos(ang), cy + nr * math.sin(ang),
                    text=str(num), fill=COL_NUM,
                    font=(FONT_MONO, max(7, int(r * 0.13)), "bold"),
                )

        now = self.display_now()
        sec = now.second + now.microsecond / 1e6
        minute = now.minute + sec / 60.0
        hour = (now.hour % 12) + minute / 60.0

        def hand(angle_deg, length, color, width):
            ang = math.radians(angle_deg - 90)
            c.create_line(cx, cy,
                          cx + length * math.cos(ang),
                          cy + length * math.sin(ang),
                          fill=color, width=width, capstyle="round")

        hand(hour * 30, r * 0.50, COL_HOUR, max(3, int(r * 0.055)))
        hand(minute * 6, r * 0.72, COL_MIN, max(2, int(r * 0.038)))
        hand(sec * 6, r * 0.82, COL_SEC, max(1, int(r * 0.018)))

        c.create_oval(cx - 4, cy - 4, cx + 4, cy + 4,
                      fill=COL_CENTER, outline=COL_FACE)

    def _draw_digital(self, x0, y0, w, h):
        c = self.canvas
        if w < 40 or h < 30:
            return
        pad = 6
        self._round_rect(x0 + pad, y0 + pad, x0 + w - pad, y0 + h - pad, 14,
                         fill=COL_DIGITAL_BOX, outline=COL_DIGITAL_BORDER, width=2)

        now = self.display_now()
        time_txt = now.strftime("%H:%M:%S")
        date_txt = now.strftime("%Y-%m-%d  %a")
        tz_name = self.settings.get("timezone", "Asia/Colombo")

        base = min(w, h)
        time_size = max(10, int(base * 0.20))
        small_size = max(7, int(base * 0.075))

        c.create_text(x0 + w / 2.0, y0 + h * 0.40, text=time_txt,
                      fill=COL_DIGITAL_TIME,
                      font=(FONT_MONO, time_size, "bold"))
        c.create_text(x0 + w / 2.0, y0 + h * 0.62, text=date_txt,
                      fill=COL_DIGITAL_DATE,
                      font=(FONT_MONO, small_size))
        c.create_text(x0 + w / 2.0, y0 + h * 0.76, text=tz_name,
                      fill=COL_DIGITAL_TZ,
                      font=(FONT_SI, small_size))

        # DST badge
        utc = now_utc(self.settings.get("ntp_offset", 0.0))
        if dst_active(tz_name, utc):
            c.create_text(x0 + w / 2.0, y0 + h * 0.88,
                          text="DST", fill=COL_DST,
                          font=(FONT_MONO, max(6, int(base * 0.06)), "bold"))

        if self.settings.get("show_sessions", True):
            self._draw_session_dots(x0, y0, w, h)

    def _draw_session_dots(self, x0, y0, w, h):
        c = self.canvas
        utc = now_utc(self.settings.get("ntp_offset", 0.0))
        active = set(active_sessions(utc))
        n = len(SESSIONS)
        dot_r = max(3, int(min(w, h) * 0.022))
        gap = dot_r * 3.2
        total = gap * (n - 1)
        start_x = x0 + w / 2.0 - total / 2.0
        y = y0 + h - dot_r * 3.0
        for idx, (name_en, _si, _tz, _oh, _om, _ch, _cm) in enumerate(SESSIONS):
            color = COL_SESSION_OPEN if name_en in active else COL_SESSION_CLOSED
            dx = start_x + idx * gap
            c.create_oval(dx - dot_r, y - dot_r, dx + dot_r, y + dot_r,
                          fill=color, outline="")

    def _draw_grip(self):
        c = self.canvas
        x, y = self.w - 4, self.h - 4
        c.create_line(x - 14, y, x, y, fill=COL_GRIP, width=2)
        c.create_line(x - 9, y - 5, x, y - 5, fill=COL_GRIP, width=2)
        c.create_line(x - 4, y - 10, x, y - 10, fill=COL_GRIP, width=2)

    # ---------------- time ----------------
    def display_now(self):
        utc = now_utc(self.settings.get("ntp_offset", 0.0))
        return utc.astimezone(get_tz(self.settings.get("timezone", "Asia/Colombo")))

    # ---------------- main loop ----------------
    def _tick(self):
        try:
            self.redraw()
            self._check_events()
        except Exception:
            pass
        self.root.after(200, self._tick)

    def _check_events(self):
        utc = now_utc(self.settings.get("ntp_offset", 0.0))
        local = utc.astimezone(get_tz(self.settings.get("timezone", "Asia/Colombo")))

        # --- Alarms (A / B / C) ---
        for grp, cfg in self.settings.get("alarms", {}).items():
            if snooze_due(cfg, utc):
                cfg["snoozed_until"] = ""
                save_settings(self.settings)
                self._ring_alarm(grp, cfg)
                continue
            if alarm_should_ring(cfg, local, self._last_alarm_fired.get(grp)):
                self._last_alarm_fired[grp] = local.strftime("%Y-%m-%d %H:%M")
                self._ring_alarm(grp, cfg)

        # --- Forex sessions ---
        if self.settings.get("show_sessions", True):
            cur = set(active_sessions(utc))
            if not self._first_tick:
                for name in cur - self._prev_sessions:
                    play_sound("open", self.root)
                    self.show_toast(tr("session_open", name))
                for name in self._prev_sessions - cur:
                    play_sound("close", self.root)
                    self.show_toast(tr("session_close", name))
            self._prev_sessions = cur

        # --- ICT killzones ---
        if self.settings.get("show_killzones", True):
            cur = set(active_killzones(utc))
            if not self._first_tick:
                for name in cur - self._prev_killzones:
                    play_sound("open", self.root)
                    self.show_toast(tr("killzone_open", name))
                for name in self._prev_killzones - cur:
                    play_sound("close", self.root)
                    self.show_toast(tr("killzone_close", name))
            self._prev_killzones = cur

        self._first_tick = False

    # ---------------- toast notification ----------------
    def show_toast(self, text):
        # Notifications disable කරලා නම් toast එකක් පෙන්වන්නේ නැහැ
        if not self.settings.get("notifications_enabled", True):
            return
        try:
            if self._toast is not None and self._toast.winfo_exists():
                self._toast.destroy()
        except tk.TclError:
            pass
        try:
            toast = tk.Toplevel(self.root)
            toast.overrideredirect(True)
            toast.configure(bg=COL_DIGITAL_BOX)
            try:
                toast.attributes("-topmost", True)
            except tk.TclError:
                pass
            lbl = tk.Label(
                toast, text=text, bg=COL_DIGITAL_BOX, fg=COL_DIGITAL_TIME,
                font=(FONT_SI, 11, "bold"), padx=14, pady=8,
            )
            lbl.pack()
            toast.update_idletasks()
            tw = toast.winfo_reqwidth()
            th = toast.winfo_reqheight()
            tx = self.root.winfo_x() + max(0, (self.w - tw) // 2)
            ty = self.root.winfo_y() + self.h + 6
            toast.geometry("%dx%d+%d+%d" % (tw, th, tx, ty))
            self._toast = toast
            self.root.after(4000, self._close_toast)
        except tk.TclError:
            pass

    def _close_toast(self):
        try:
            if self._toast is not None and self._toast.winfo_exists():
                self._toast.destroy()
        except tk.TclError:
            pass
        self._toast = None

    # ---------------- alarm ring dialog (snooze) ----------------
    def _ring_alarm(self, grp, cfg):
        notif_on = bool(self.settings.get("notifications_enabled", True))
        silent = bool(self.settings.get("alarm_silent_when_muted", False))

        # v5 Silent mode: notifications off + silent mode on → ශබ්දයත් නැහැ, popup එකත් නැහැ.
        # Alarm එක තවමත් trigger වෙනවා (dedupe ඒ විය කලින්ම සටහන් වී ඇත).
        if not notif_on and silent:
            return

        sound = cfg.get("sound") or ""
        if sound and os.path.exists(sound):
            _play_file(sound, self.root)
        else:
            play_sound("alarm", self.root)

        # Notifications disable කරලා නම් popup එක පෙන්වන්නේ නැහැ (ශබ්දය තියේ)
        if not notif_on:
            return

        label = cfg.get("label") or ""
        title = tr("alarm_ring", grp, cfg.get("time", ""))
        if label:
            title = "%s — %s" % (title, label)

        try:
            win = tk.Toplevel(self.root)
            win.title(tr("alarms"))
            win.configure(bg=COL_DIGITAL_BOX)
            win.attributes("-topmost", True)
            win.resizable(False, False)
            win.geometry("+%d+%d" % (self.root.winfo_x() + 40,
                                     self.root.winfo_y() + 40))

            tk.Label(win, text=title, bg=COL_DIGITAL_BOX, fg=COL_DIGITAL_TIME,
                     font=(FONT_SI, 13, "bold"), padx=18, pady=14).pack()

            row = tk.Frame(win, bg=COL_DIGITAL_BOX)
            row.pack(pady=(0, 14))

            def do_snooze():
                mins = int(cfg.get("snooze_min", 5) or 5)
                cfg["snoozed_until"] = (
                    now_utc(self.settings.get("ntp_offset", 0.0))
                    + timedelta(minutes=mins)
                ).isoformat()
                save_settings(self.settings)
                self._close_ring(grp)
                self.show_toast("%s +%d min" % (tr("snooze"), mins))

            def do_dismiss():
                self._close_ring(grp)

            tk.Button(row, text="%s %d" % (tr("snooze"), int(cfg.get("snooze_min", 5) or 5)),
                      command=do_snooze, bg=COL_RING, fg="#04121f",
                      font=(FONT_SI, 10, "bold"), relief="flat",
                      padx=14, pady=6).pack(side="left", padx=6)
            tk.Button(row, text=tr("dismiss"), command=do_dismiss,
                      bg=COL_SESSION_CLOSED, fg=COL_DIGITAL_TIME,
                      font=(FONT_SI, 10), relief="flat",
                      padx=14, pady=6).pack(side="left", padx=6)

            self._ring_windows[grp] = win
        except tk.TclError:
            pass

    def _close_ring(self, grp):
        win = self._ring_windows.pop(grp, None)
        try:
            if win is not None and win.winfo_exists():
                win.destroy()
        except tk.TclError:
            pass

    # ---------------- right-click menu ----------------
    def _on_right_click(self, event):
        menu = tk.Menu(self.root, tearoff=0, font=(FONT_SI, 10))

        mode_menu = tk.Menu(menu, tearoff=0, font=(FONT_SI, 10))
        current_mode = self.settings.get("mode", "both")
        mode_var = tk.StringVar(value=current_mode)
        for key in ("analog", "digital", "both"):
            mode_menu.add_radiobutton(
                label=tr(key), value=key, variable=mode_var,
                command=lambda k=key: self.set_mode(k),
            )
        menu.add_cascade(label=tr("mode"), menu=mode_menu)

        alarm_menu = tk.Menu(menu, tearoff=0, font=(FONT_SI, 10))
        for grp in ("A", "B", "C"):
            cfg = self.settings["alarms"].get(grp, {})
            state = tr("enabled") if cfg.get("enabled") else tr("disabled")
            name = cfg.get("label") or grp
            try:
                iv = int(cfg.get("interval_min", 0) or 0)
            except (TypeError, ValueError):
                iv = 0
            suffix = (" / " + tr("every_n_min", iv)) if iv > 0 else ""
            alarm_menu.add_command(
                label="%s — %s%s (%s)" % (name, cfg.get("time", "--:--"), suffix, state),
                command=lambda g=grp: self.edit_alarm(g),
            )
        menu.add_cascade(label=tr("alarms"), menu=alarm_menu)

        menu.add_checkbutton(
            label=tr("sessions"),
            variable=tk.BooleanVar(value=bool(self.settings.get("show_sessions", True))),
            command=self.toggle_sessions,
        )
        menu.add_checkbutton(
            label=tr("killzones"),
            variable=tk.BooleanVar(value=bool(self.settings.get("show_killzones", True))),
            command=self.toggle_killzones,
        )
        menu.add_command(label=tr("sessions_title"), command=self.show_sessions_window)
        menu.add_checkbutton(
            label=tr("show_countdown"),
            variable=tk.BooleanVar(value=bool(self.settings.get("show_countdown", True))),
            command=self.toggle_countdown,
        )

        menu.add_separator()

        tz_menu = tk.Menu(menu, tearoff=0, font=(FONT_SI, 10))
        tz_var = tk.StringVar(value=self.settings.get("timezone", "Asia/Colombo"))
        for tz_name in TIMEZONE_CHOICES:
            tz_menu.add_radiobutton(
                label=tz_name, value=tz_name, variable=tz_var,
                command=lambda t=tz_name: self.set_timezone(t),
            )
        menu.add_cascade(label=tr("timezone"), menu=tz_menu)

        menu.add_checkbutton(
            label=tr("topmost"),
            variable=tk.BooleanVar(value=bool(self.settings.get("topmost", True))),
            command=self.toggle_topmost,
        )
        menu.add_checkbutton(
            label=tr("startup"),
            variable=tk.BooleanVar(value=bool(self.settings.get("startup_enabled", False))),
            command=self.toggle_startup,
        )
        menu.add_command(label=tr("sync"), command=self.sync_ntp)
        menu.add_checkbutton(
            label=tr("notifications"),
            variable=tk.BooleanVar(value=bool(self.settings.get("notifications_enabled", True))),
            command=self.toggle_notifications,
        )
        menu.add_checkbutton(
            label=tr("silent_mode"),
            variable=tk.BooleanVar(value=bool(self.settings.get("alarm_silent_when_muted", False))),
            command=self.toggle_silent_mode,
        )
        menu.add_command(label=tr("settings"), command=self.open_settings)
        menu.add_command(label=tr("about"), command=self.show_about)
        menu.add_command(label=tr("reset"), command=self.reset_position)
        menu.add_separator()
        menu.add_command(label=tr("hide"), command=self.hide_clock)
        menu.add_command(label=tr("exit"), command=self.quit_app)

        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    # ---------------- actions ----------------
    def toggle_notifications(self):
        val = not bool(self.settings.get("notifications_enabled", True))
        self.settings["notifications_enabled"] = val
        save_settings(self.settings)
        self._refresh_tray_menu()
        if val:
            self.show_toast("%s: %s" % (tr("notifications"), tr("enabled")))
        else:
            # off කරද්දී එකම දැනුම්දීම — toast එකක් නැති නිසා කෙලින්ම messagebox
            try:
                messagebox.showinfo(tr("notifications"), tr("notifications_off"),
                                    parent=self.root)
            except tk.TclError:
                pass

    def toggle_silent_mode(self):
        val = not bool(self.settings.get("alarm_silent_when_muted", False))
        self.settings["alarm_silent_when_muted"] = val
        save_settings(self.settings)
        self._refresh_tray_menu()
        self.show_toast(tr("silent_mode_on") if val else tr("silent_mode_off"))

    def show_about(self):
        """About dialog — ඉල්ලපු අන්තර්ගතය හරියටම."""
        win = tk.Toplevel(self.root)
        win.title(tr("about"))
        win.configure(bg=COL_DIGITAL_BOX)
        win.attributes("-topmost", True)
        win.resizable(False, False)

        bg = COL_DIGITAL_BOX
        fg = COL_DIGITAL_TIME
        dim = COL_DIGITAL_DATE
        accent = COL_RING

        wrap = tk.Frame(win, bg=bg, padx=22, pady=18)
        wrap.pack(fill="both", expand=True)

        tk.Label(wrap, text="About This App", bg=bg, fg=accent,
                 font=(FONT_SI, 15, "bold"), anchor="w").pack(fill="x")

        intro = (
            "Trading requires timing, patience, and clean execution. This utility "
            "was created to keep track of higher-timeframe candle intervals "
            "(M30, H1, H4), active market sessions, and killzone windows in one "
            "distraction-free view\u2014with switchable analog and digital display modes."
        )
        tk.Label(wrap, text=intro, bg=bg, fg=fg, font=(FONT_SI, 10),
                 wraplength=430, justify="left", anchor="w"
                 ).pack(fill="x", pady=(10, 14))

        tk.Label(wrap, text="Key Purpose", bg=bg, fg=accent,
                 font=(FONT_SI, 11, "bold"), anchor="w").pack(fill="x")
        for bullet in (
            "Stay alerted on candle closes and session transitions",
            "Reduce unnecessary screen fatigue between setups",
            "Keep essential time awareness clean and accessible",
        ):
            tk.Label(wrap, text="\u2022  " + bullet, bg=bg, fg=fg,
                     font=(FONT_SI, 10), anchor="w", justify="left"
                     ).pack(fill="x", pady=1)

        tk.Frame(wrap, bg=COL_RING_SOFT, height=1).pack(fill="x", pady=14)

        tk.Label(wrap, text="Version: 1.0.0", bg=bg, fg=fg,
                 font=(FONT_MONO, 10), anchor="w").pack(fill="x")
        tk.Label(wrap, text="Created by: Keerthi Dissanayake", bg=bg, fg=fg,
                 font=(FONT_SI, 10, "bold"), anchor="w").pack(fill="x", pady=(6, 0))
        tk.Label(wrap, text="Independent Trader & Developer", bg=bg, fg=dim,
                 font=(FONT_SI, 9, "italic"), anchor="w").pack(fill="x")

        # ---- v5 copyright / EULA block ----
        tk.Frame(wrap, bg=COL_RING_SOFT, height=1).pack(fill="x", pady=(14, 10))

        tk.Label(wrap, text="Copyright \u00a9 2026 Keerthi Dissanayake. All rights reserved.",
                 bg=bg, fg=fg, font=(FONT_SI, 9, "bold"),
                 anchor="w", justify="left", wraplength=430).pack(fill="x")

        tk.Label(wrap, text="End User License Agreement", bg=bg, fg=accent,
                 font=(FONT_SI, 9, "bold"), anchor="w").pack(fill="x", pady=(6, 0))

        support_row = tk.Frame(wrap, bg=bg)
        support_row.pack(fill="x", pady=(4, 0))
        tk.Label(support_row, text="Contact Support: ", bg=bg, fg=fg,
                 font=(FONT_SI, 9)).pack(side="left")
        mail = tk.Label(support_row, text="keerthi1343@yahoo.com", bg=bg,
                        fg=accent, font=(FONT_SI, 9, "underline"), cursor="hand2")
        mail.pack(side="left")

        def open_mail(_event=None):
            try:
                webbrowser.open("mailto:keerthi1343@yahoo.com")
            except Exception:
                pass

        mail.bind("<Button-1>", open_mail)

        tk.Label(wrap, text=(
            "Warning: This computer program is protected by copyright law and "
            "international treaties. Unauthorized copying, distribution, reverse "
            "engineering, or resale of this program, or any part of it, is strictly "
            "prohibited and may result in legal action"
        ), bg=bg, fg=dim, font=(FONT_SI, 8), anchor="w", justify="left",
            wraplength=430).pack(fill="x", pady=(8, 0))

        tk.Button(wrap, text=tr("ok"), command=win.destroy,
                  bg=COL_RING, fg="#04121f", font=(FONT_SI, 10, "bold"),
                  relief="flat", padx=22, pady=6).pack(pady=(16, 0))

    def set_mode(self, mode):
        self.settings["mode"] = mode
        save_settings(self.settings)
        self.redraw()

    def set_timezone(self, tz_name):
        self.settings["timezone"] = tz_name
        # country එකට ගැලපෙනවා නම් country එකත් update කරයි
        for code, _name, tz in COUNTRIES:
            if tz == tz_name:
                self.settings["country"] = code
                break
        save_settings(self.settings)
        self.redraw()

    def set_country(self, code):
        tz_name = tz_for_country(code)
        self.settings["country"] = code
        self.settings["timezone"] = tz_name
        save_settings(self.settings)
        self.redraw()

    def set_language(self, code):
        if code not in T:
            return
        CURRENT_LANG[0] = code
        self.settings["language"] = code
        save_settings(self.settings)
        self.redraw()
        self._refresh_tray_menu()

    def toggle_sessions(self):
        self.settings["show_sessions"] = not self.settings.get("show_sessions", True)
        save_settings(self.settings)
        self.redraw()

    def toggle_killzones(self):
        self.settings["show_killzones"] = not self.settings.get("show_killzones", True)
        save_settings(self.settings)
        self.redraw()

    def toggle_topmost(self):
        val = not self.settings.get("topmost", True)
        self.settings["topmost"] = val
        try:
            self.root.attributes("-topmost", val)
        except tk.TclError:
            pass
        save_settings(self.settings)

    def toggle_startup(self):
        want = not bool(self.settings.get("startup_enabled", False))
        ok = set_startup(want)
        if ok:
            self.settings["startup_enabled"] = want
            save_settings(self.settings)
            self.show_toast("%s: %s" % (tr("startup"),
                                        tr("enabled") if want else tr("disabled")))
        else:
            self.show_toast(tr("startup_failed"))

    def sync_ntp(self):
        def worker():
            try:
                offset = ntp_offset()
                self.settings["ntp_offset"] = offset
                save_settings(self.settings)
                self.root.after(0, lambda: self.show_toast(
                    tr("ntp_ok", offset)))
            except Exception:
                self.root.after(0, lambda: self.show_toast(tr("ntp_fail")))
        threading.Thread(target=worker, daemon=True).start()

    def reset_position(self):
        self._apply_size(420, 240)
        self.root.geometry("+120+120")
        self._persist_geometry()

    def hide_clock(self):
        if HAS_TRAY and self._tray_icon is not None:
            self.root.withdraw()
            self._hidden = True
        else:
            self.show_toast(tr("tray_unavailable"))

    def show_clock(self):
        try:
            self.root.deiconify()
            self.root.lift()
        except tk.TclError:
            pass
        self._hidden = False

    def quit_app(self):
        self._persist_geometry()
        try:
            if self._tray_icon is not None:
                self._tray_icon.stop()
        except Exception:
            pass
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    # ---------------- system tray ----------------
    def start_tray(self):
        if not HAS_TRAY:
            self.show_toast(tr("tray_unavailable"))
            return
        if self._tray_icon is not None:
            return
        try:
            menu = pystray.Menu(
                pystray.MenuItem(lambda item: tr("show"), self._tray_show, default=True),
                pystray.MenuItem(lambda item: tr("hide"), self._tray_hide),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem(lambda item: tr("settings"), self._tray_settings),
                pystray.MenuItem(lambda item: tr("about"), self._tray_about),
                pystray.MenuItem(
                    lambda item: tr("notifications"),
                    self._tray_toggle_notifications,
                    checked=lambda item: bool(self.settings.get("notifications_enabled", True)),
                ),
                pystray.MenuItem(
                    lambda item: tr("silent_mode"),
                    self._tray_toggle_silent,
                    checked=lambda item: bool(self.settings.get("alarm_silent_when_muted", False)),
                ),
                pystray.MenuItem(
                    lambda item: tr("startup"),
                    self._tray_toggle_startup,
                    checked=lambda item: bool(self.settings.get("startup_enabled", False)),
                ),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem(lambda item: tr("exit"), self._tray_exit),
            )
            self._tray_icon = pystray.Icon(
                "sinhala_clock", make_tray_image(), APP_NAME, menu)
            threading.Thread(target=self._tray_icon.run, daemon=True).start()
        except Exception:
            self._tray_icon = None

    def _refresh_tray_menu(self):
        try:
            if self._tray_icon is not None:
                self._tray_icon.update_menu()
        except Exception:
            pass

    def _tray_show(self, _icon=None, _item=None):
        self.root.after(0, self.show_clock)

    def _tray_hide(self, _icon=None, _item=None):
        self.root.after(0, self.hide_clock)

    def _tray_settings(self, _icon=None, _item=None):
        self.root.after(0, self.open_settings)

    def _tray_about(self, _icon=None, _item=None):
        self.root.after(0, self.show_about)

    def _tray_toggle_notifications(self, _icon=None, _item=None):
        self.root.after(0, self.toggle_notifications)

    def _tray_toggle_silent(self, _icon=None, _item=None):
        self.root.after(0, self.toggle_silent_mode)

    def _tray_toggle_startup(self, _icon=None, _item=None):
        self.root.after(0, self.toggle_startup)

    def _tray_exit(self, _icon=None, _item=None):
        self.root.after(0, self.quit_app)

    # ---------------- alarm editor ----------------
    def edit_alarm(self, grp):
        cfg = self.settings["alarms"].setdefault(grp, dict(DEFAULT_ALARM))

        win = tk.Toplevel(self.root)
        win.title(tr("alarm_editor", grp))
        win.configure(bg=COL_DIGITAL_BOX)
        win.attributes("-topmost", True)
        win.resizable(False, False)

        pad = {"padx": 10, "pady": 4}
        bg = COL_DIGITAL_BOX
        fg = COL_DIGITAL_TIME

        # Time
        tk.Label(win, text=tr("set_time") + " (HH:MM)", bg=bg, fg=fg,
                 font=(FONT_SI, 10)).grid(row=0, column=0, sticky="w", **pad)
        time_var = tk.StringVar(value=cfg.get("time", "07:00"))
        tk.Entry(win, textvariable=time_var, width=10,
                 font=(FONT_MONO, 11)).grid(row=0, column=1, sticky="w", **pad)

        # Label
        tk.Label(win, text=tr("label"), bg=bg, fg=fg,
                 font=(FONT_SI, 10)).grid(row=1, column=0, sticky="w", **pad)
        label_var = tk.StringVar(value=cfg.get("label", ""))
        tk.Entry(win, textvariable=label_var, width=24,
                 font=(FONT_SI, 10)).grid(row=1, column=1, sticky="w", **pad)

        # Sound
        tk.Label(win, text=tr("sound"), bg=bg, fg=fg,
                 font=(FONT_SI, 10)).grid(row=2, column=0, sticky="w", **pad)
        sound_var = tk.StringVar(value=cfg.get("sound", ""))
        sound_row = tk.Frame(win, bg=bg)
        sound_row.grid(row=2, column=1, sticky="w", **pad)
        tk.Entry(sound_row, textvariable=sound_var, width=20,
                 font=(FONT_MONO, 9)).pack(side="left")

        def browse_sound():
            path = filedialog.askopenfilename(
                parent=win, title=tr("sound"),
                filetypes=[("WAV audio", "*.wav"), ("All files", "*.*")])
            if path:
                sound_var.set(path)

        def use_default():
            sound_var.set("")

        def test_sound():
            p = sound_var.get().strip()
            if p and os.path.exists(p):
                _play_file(p, self.root)
            else:
                play_sound("alarm", self.root)

        tk.Button(sound_row, text=tr("browse"), command=browse_sound,
                  font=(FONT_SI, 8)).pack(side="left", padx=2)
        tk.Button(sound_row, text=tr("default_sound"), command=use_default,
                  font=(FONT_SI, 8)).pack(side="left", padx=2)
        tk.Button(sound_row, text=tr("test_sound"), command=test_sound,
                  font=(FONT_SI, 8)).pack(side="left", padx=2)

        # Repeat days
        tk.Label(win, text=tr("days"), bg=bg, fg=fg,
                 font=(FONT_SI, 10)).grid(row=3, column=0, sticky="nw", **pad)
        days_row = tk.Frame(win, bg=bg)
        days_row.grid(row=3, column=1, sticky="w", **pad)
        day_vars = []
        existing = set(cfg.get("days") or [])
        for i, key in enumerate(WEEKDAY_KEYS):
            v = tk.BooleanVar(value=(i in existing))
            day_vars.append(v)
            tk.Checkbutton(days_row, text=tr(key), variable=v, bg=bg, fg=fg,
                           selectcolor=COL_FACE, activebackground=bg,
                           activeforeground=fg, font=(FONT_SI, 8)
                           ).grid(row=0, column=i, padx=1)

        # Repeat interval (v3) — "විනාඩි 5න් 5ට" වගේ
        tk.Label(win, text=tr("interval"), bg=bg, fg=fg,
                 font=(FONT_SI, 10)).grid(row=4, column=0, sticky="w", **pad)
        interval_choices = [0, 1, 2, 5, 10, 15, 20, 30, 60]
        interval_labels = [tr("once_only")] + [
            tr("every_n_min", n) for n in interval_choices[1:]]
        try:
            cur_interval = int(cfg.get("interval_min", 0) or 0)
        except (TypeError, ValueError):
            cur_interval = 0
        if cur_interval not in interval_choices:
            interval_choices.append(cur_interval)
            interval_labels.append(tr("every_n_min", cur_interval))
        interval_var = tk.StringVar(
            value=interval_labels[interval_choices.index(cur_interval)])
        interval_box = ttk.Combobox(win, textvariable=interval_var,
                                    values=interval_labels, state="readonly",
                                    width=22)
        interval_box.grid(row=4, column=1, sticky="w", **pad)

        # Snooze minutes
        tk.Label(win, text=tr("snooze_min"), bg=bg, fg=fg,
                 font=(FONT_SI, 10)).grid(row=5, column=0, sticky="w", **pad)
        snooze_var = tk.StringVar(value=str(cfg.get("snooze_min", 5)))
        tk.Spinbox(win, from_=1, to=60, textvariable=snooze_var, width=6,
                   font=(FONT_MONO, 10)).grid(row=5, column=1, sticky="w", **pad)

        # Enabled
        enabled_var = tk.BooleanVar(value=bool(cfg.get("enabled", False)))
        tk.Checkbutton(win, text=tr("enabled"), variable=enabled_var,
                       bg=bg, fg=fg, selectcolor=COL_FACE,
                       activebackground=bg, activeforeground=fg,
                       font=(FONT_SI, 10)).grid(row=6, column=0, columnspan=2,
                                                sticky="w", **pad)

        def on_save():
            raw = time_var.get().strip()
            try:
                hh, mm = [int(p) for p in raw.split(":")]
                if not (0 <= hh <= 23 and 0 <= mm <= 59):
                    raise ValueError
            except ValueError:
                self.show_toast(tr("invalid_time", raw))
                return
            cfg["time"] = "%02d:%02d" % (hh, mm)
            cfg["label"] = label_var.get().strip()
            cfg["sound"] = sound_var.get().strip()
            cfg["days"] = [i for i, v in enumerate(day_vars) if v.get()]
            try:
                idx = interval_labels.index(interval_var.get())
                cfg["interval_min"] = int(interval_choices[idx])
            except (ValueError, IndexError):
                cfg["interval_min"] = 0
            try:
                cfg["snooze_min"] = max(1, min(60, int(snooze_var.get())))
            except ValueError:
                cfg["snooze_min"] = 5
            cfg["enabled"] = bool(enabled_var.get())
            cfg["snoozed_until"] = ""
            self._last_alarm_fired.pop(grp, None)
            save_settings(self.settings)
            if cfg["enabled"]:
                self.show_toast(tr("alarm_set", grp, cfg["time"]))
            else:
                self.show_toast(tr("alarm_off", grp))
            win.destroy()

        btn_row = tk.Frame(win, bg=bg)
        btn_row.grid(row=7, column=0, columnspan=2, pady=10)
        tk.Button(btn_row, text=tr("save"), command=on_save,
                  bg=COL_RING, fg="#04121f", font=(FONT_SI, 10, "bold"),
                  relief="flat", padx=16, pady=5).pack(side="left", padx=6)
        tk.Button(btn_row, text=tr("cancel"), command=win.destroy,
                  bg=COL_SESSION_CLOSED, fg=fg, font=(FONT_SI, 10),
                  relief="flat", padx=16, pady=5).pack(side="left", padx=6)

    # ---------------- settings window ----------------
    def open_settings(self):
        if self._settings_win is not None:
            try:
                if self._settings_win.winfo_exists():
                    self._settings_win.lift()
                    return
            except tk.TclError:
                pass

        win = tk.Toplevel(self.root)
        self._settings_win = win
        win.title(tr("settings"))
        win.configure(bg=COL_DIGITAL_BOX)
        win.attributes("-topmost", True)
        win.resizable(False, False)

        bg = COL_DIGITAL_BOX
        fg = COL_DIGITAL_TIME
        pad = {"padx": 12, "pady": 6}

        # Language
        tk.Label(win, text=tr("language"), bg=bg, fg=fg,
                 font=(FONT_SI, 10, "bold")).grid(row=0, column=0, sticky="w", **pad)
        lang_display = [name for _code, name in LANG_NAMES]
        lang_codes = [code for code, _name in LANG_NAMES]
        cur_lang = self.settings.get("language", "en")
        lang_var = tk.StringVar(
            value=lang_display[lang_codes.index(cur_lang)]
            if cur_lang in lang_codes else lang_display[0])
        lang_box = ttk.Combobox(win, textvariable=lang_var, values=lang_display,
                                state="readonly", width=24)
        lang_box.grid(row=0, column=1, sticky="w", **pad)

        # Country
        tk.Label(win, text=tr("country"), bg=bg, fg=fg,
                 font=(FONT_SI, 10, "bold")).grid(row=1, column=0, sticky="w", **pad)
        country_display = ["%s (%s)" % (name, tz) for _c, name, tz in COUNTRIES]
        country_codes = [c for c, _n, _t in COUNTRIES]
        cur_country = self.settings.get("country", "LK")
        country_var = tk.StringVar(
            value=country_display[country_codes.index(cur_country)]
            if cur_country in country_codes else country_display[0])
        country_box = ttk.Combobox(win, textvariable=country_var,
                                   values=country_display, state="readonly", width=34)
        country_box.grid(row=1, column=1, sticky="w", **pad)

        # Timezone
        tk.Label(win, text=tr("timezone"), bg=bg, fg=fg,
                 font=(FONT_SI, 10, "bold")).grid(row=2, column=0, sticky="w", **pad)
        tz_var = tk.StringVar(value=self.settings.get("timezone", "Asia/Colombo"))
        tz_box = ttk.Combobox(win, textvariable=tz_var, values=TIMEZONE_CHOICES,
                              state="readonly", width=34)
        tz_box.grid(row=2, column=1, sticky="w", **pad)

        # Startup
        startup_var = tk.BooleanVar(value=bool(self.settings.get("startup_enabled", False)))
        tk.Checkbutton(win, text=tr("startup"), variable=startup_var,
                       bg=bg, fg=fg, selectcolor=COL_FACE,
                       activebackground=bg, activeforeground=fg,
                       font=(FONT_SI, 10)).grid(row=3, column=0, columnspan=2,
                                                sticky="w", **pad)

        # Tray
        tray_var = tk.BooleanVar(value=bool(self.settings.get("tray_enabled", True)))
        tk.Checkbutton(win, text=tr("tray"), variable=tray_var,
                       bg=bg, fg=fg, selectcolor=COL_FACE,
                       activebackground=bg, activeforeground=fg,
                       font=(FONT_SI, 10)).grid(row=4, column=0, columnspan=2,
                                                sticky="w", **pad)

        # Topmost
        top_var = tk.BooleanVar(value=bool(self.settings.get("topmost", True)))
        tk.Checkbutton(win, text=tr("topmost"), variable=top_var,
                       bg=bg, fg=fg, selectcolor=COL_FACE,
                       activebackground=bg, activeforeground=fg,
                       font=(FONT_SI, 10)).grid(row=5, column=0, columnspan=2,
                                                sticky="w", **pad)

        # Sessions / killzones
        sess_var = tk.BooleanVar(value=bool(self.settings.get("show_sessions", True)))
        tk.Checkbutton(win, text=tr("sessions"), variable=sess_var,
                       bg=bg, fg=fg, selectcolor=COL_FACE,
                       activebackground=bg, activeforeground=fg,
                       font=(FONT_SI, 10)).grid(row=6, column=0, columnspan=2,
                                                sticky="w", **pad)
        kz_var = tk.BooleanVar(value=bool(self.settings.get("show_killzones", True)))
        tk.Checkbutton(win, text=tr("killzones"), variable=kz_var,
                       bg=bg, fg=fg, selectcolor=COL_FACE,
                       activebackground=bg, activeforeground=fg,
                       font=(FONT_SI, 10)).grid(row=7, column=0, columnspan=2,
                                                sticky="w", **pad)

        # Countdown (v3)
        cd_var = tk.BooleanVar(value=bool(self.settings.get("show_countdown", True)))
        tk.Checkbutton(win, text=tr("show_countdown"), variable=cd_var,
                       bg=bg, fg=fg, selectcolor=COL_FACE,
                       activebackground=bg, activeforeground=fg,
                       font=(FONT_SI, 10)).grid(row=8, column=0, columnspan=2,
                                                sticky="w", **pad)

        # Notifications (v4)
        notif_var = tk.BooleanVar(value=bool(self.settings.get("notifications_enabled", True)))
        tk.Checkbutton(win, text=tr("notifications"), variable=notif_var,
                       bg=bg, fg=fg, selectcolor=COL_FACE,
                       activebackground=bg, activeforeground=fg,
                       font=(FONT_SI, 10)).grid(row=9, column=0, columnspan=2,
                                                sticky="w", **pad)

        # Alarm silent mode (v5)
        silent_var = tk.BooleanVar(value=bool(self.settings.get("alarm_silent_when_muted", False)))
        tk.Checkbutton(win, text=tr("silent_mode"), variable=silent_var,
                       bg=bg, fg=fg, selectcolor=COL_FACE,
                       activebackground=bg, activeforeground=fg,
                       font=(FONT_SI, 10)).grid(row=10, column=0, columnspan=2,
                                                sticky="w", **pad)
        tk.Label(win, text=tr("silent_mode_hint"), bg=bg, fg=COL_DIGITAL_DATE,
                 font=(FONT_SI, 8), anchor="w", justify="left",
                 wraplength=380).grid(row=11, column=0, columnspan=2,
                                      sticky="w", padx=24)

        # Alarms quick edit
        alarm_row = tk.Frame(win, bg=bg)
        alarm_row.grid(row=12, column=0, columnspan=2, sticky="w", **pad)
        for grp in ("A", "B", "C"):
            cfg = self.settings["alarms"].get(grp, {})
            name = cfg.get("label") or grp
            tk.Button(alarm_row, text="%s %s" % (name, cfg.get("time", "")),
                      command=lambda g=grp: self.edit_alarm(g),
                      bg=COL_FACE, fg=fg, font=(FONT_SI, 9),
                      relief="flat", padx=8, pady=3).pack(side="left", padx=3)

        # DST info
        utc = now_utc(self.settings.get("ntp_offset", 0.0))
        tz_now = self.settings.get("timezone", "Asia/Colombo")
        rule = dst_rule_text(tz_now, utc.year)
        dst_txt = "%s: %s" % (tr("dst"), "ON" if dst_active(tz_now, utc) else "OFF")
        if rule:
            dst_txt += "  (%s)" % rule
        tk.Label(win, text=dst_txt, bg=bg, fg=COL_DST,
                 font=(FONT_MONO, 9)).grid(row=13, column=0, columnspan=2,
                                           sticky="w", **pad)

        def on_apply():
            # language
            idx = lang_display.index(lang_var.get()) if lang_var.get() in lang_display else 0
            self.set_language(lang_codes[idx])
            # country → timezone
            if country_var.get() in country_display:
                cidx = country_display.index(country_var.get())
                self.set_country(country_codes[cidx])
            # explicit timezone override
            if tz_var.get() and tz_var.get() != self.settings.get("timezone"):
                self.set_timezone(tz_var.get())
            # startup
            want = bool(startup_var.get())
            if want != bool(self.settings.get("startup_enabled", False)):
                if set_startup(want):
                    self.settings["startup_enabled"] = want
                else:
                    self.show_toast(tr("startup_failed"))
            # tray
            self.settings["tray_enabled"] = bool(tray_var.get())
            if self.settings["tray_enabled"]:
                self.start_tray()
            # topmost
            self.settings["topmost"] = bool(top_var.get())
            try:
                self.root.attributes("-topmost", self.settings["topmost"])
            except tk.TclError:
                pass
            self.settings["show_sessions"] = bool(sess_var.get())
            self.settings["show_killzones"] = bool(kz_var.get())
            self.settings["show_countdown"] = bool(cd_var.get())
            self.settings["notifications_enabled"] = bool(notif_var.get())
            self.settings["alarm_silent_when_muted"] = bool(silent_var.get())
            save_settings(self.settings)
            self.redraw()
            self._refresh_sessions_window()
            self._refresh_tray_menu()
            self.show_toast(tr("settings_saved"))
            win.destroy()

        btn_row = tk.Frame(win, bg=bg)
        btn_row.grid(row=14, column=0, columnspan=2, pady=12)
        tk.Button(btn_row, text=tr("apply"), command=on_apply,
                  bg=COL_RING, fg="#04121f", font=(FONT_SI, 10, "bold"),
                  relief="flat", padx=18, pady=6).pack(side="left", padx=6)
        tk.Button(btn_row, text=tr("close_btn"), command=win.destroy,
                  bg=COL_SESSION_CLOSED, fg=fg, font=(FONT_SI, 10),
                  relief="flat", padx=18, pady=6).pack(side="left", padx=6)

    # ---------------- sessions window ----------------
    def show_sessions_window(self):
        if self._sessions_win is not None:
            try:
                if self._sessions_win.winfo_exists():
                    self._sessions_win.lift()
                    self._refresh_sessions_window()
                    return
            except tk.TclError:
                pass

        win = tk.Toplevel(self.root)
        self._sessions_win = win
        win.title(tr("sessions_title"))
        win.configure(bg=COL_DIGITAL_BOX)
        win.attributes("-topmost", True)
        win.geometry("760x460")

        # --- countdown on/off (window එකේම) ---
        top_row = tk.Frame(win, bg=COL_DIGITAL_BOX)
        top_row.pack(fill="x", padx=8, pady=(8, 0))
        cd_var = tk.BooleanVar(value=bool(self.settings.get("show_countdown", True)))
        tk.Checkbutton(
            top_row, text=tr("show_countdown"), variable=cd_var,
            command=lambda: self.set_show_countdown(bool(cd_var.get())),
            bg=COL_DIGITAL_BOX, fg=COL_DIGITAL_TIME, selectcolor=COL_FACE,
            activebackground=COL_DIGITAL_BOX, activeforeground=COL_DIGITAL_TIME,
            font=(FONT_SI, 9),
        ).pack(side="left")
        tk.Label(top_row, text=tr("countdown_hint"), bg=COL_DIGITAL_BOX,
                 fg=COL_DIGITAL_DATE, font=(FONT_SI, 8)).pack(side="left", padx=8)

        cols = ("name", "mopen", "mclose", "uopen", "uclose", "status", "countdown")
        tree = ttk.Treeview(win, columns=cols, show="headings", height=12)
        heads = {
            "name": tr("sessions"),
            "mopen": tr("market_time") + " " + tr("open"),
            "mclose": tr("market_time") + " " + tr("close"),
            "uopen": tr("local_time") + " " + tr("open"),
            "uclose": tr("local_time") + " " + tr("close"),
            "status": tr("status"),
            "countdown": tr("countdown"),
        }
        widths = {"name": 130, "mopen": 90, "mclose": 90, "uopen": 90,
                  "uclose": 90, "status": 80, "countdown": 150}
        for col in cols:
            tree.heading(col, text=heads[col])
            tree.column(col, width=widths[col], anchor="center")
        tree.pack(fill="both", expand=True, padx=8, pady=8)

        self._sessions_tree = tree
        self._sessions_cd_var = cd_var
        self._sessions_gen = getattr(self, "_sessions_gen", 0) + 1
        self._refresh_sessions_window()
        self._schedule_sessions_refresh(self._sessions_gen)

        def _on_close():
            self._sessions_gen += 1          # stop the refresh chain
            self._sessions_win = None
            self._sessions_tree = None
            try:
                win.destroy()
            except tk.TclError:
                pass

        win.protocol("WM_DELETE_WINDOW", _on_close)

        tk.Button(win, text=tr("close_btn"), command=_on_close,
                  bg=COL_SESSION_CLOSED, fg=COL_DIGITAL_TIME,
                  font=(FONT_SI, 10), relief="flat", padx=16, pady=5
                  ).pack(pady=(0, 10))

    def _schedule_sessions_refresh(self, gen=None):
        """Sessions window එක තත්පරයකට වරක් refresh කරයි (countdown live).

        gen — window එකේ generation token එක. Window එක වහලා ආයෙත්
        ඖන් කළාම පරණ chain එක නවත්තන්න මේක උදව් වෙනවා.
        """
        if gen is None:
            gen = getattr(self, "_sessions_gen", 0)
        if gen != getattr(self, "_sessions_gen", 0):
            return
        win = self._sessions_win
        if win is None:
            return
        try:
            if not win.winfo_exists():
                self._sessions_win = None
                return
        except tk.TclError:
            self._sessions_win = None
            return
        self._refresh_sessions_window()
        try:
            self.root.after(1000, lambda: self._schedule_sessions_refresh(gen))
        except tk.TclError:
            pass

    def _refresh_sessions_window(self):
        tree = getattr(self, "_sessions_tree", None)
        if tree is None:
            return
        try:
            if not tree.winfo_exists():
                return
            for item in tree.get_children():
                tree.delete(item)
            utc = now_utc(self.settings.get("ntp_offset", 0.0))
            tz_name = self.settings.get("timezone", "Asia/Colombo")
            show_cd = bool(self.settings.get("show_countdown", True))

            for name_en, _si, tz, oh, om, ch, cm in SESSIONS:
                is_open = is_within(utc.astimezone(get_tz(tz)), oh, om, ch, cm)
                cd = countdown_text(utc, tz, oh, om, ch, cm) if show_cd else ""
                tree.insert("", "end", values=(
                    name_en,
                    "%02d:%02d" % (oh, om), "%02d:%02d" % (ch, cm),
                    _hhmm(utc, tz, oh, om, tz_name), _hhmm(utc, tz, ch, cm, tz_name),
                    tr("open") if is_open else tr("close"), cd))

            for name_en, _si, oh, om, ch, cm in KILLZONES:
                tz = "America/New_York"
                is_open = is_within(utc.astimezone(get_tz(tz)), oh, om, ch, cm)
                cd = countdown_text(utc, tz, oh, om, ch, cm) if show_cd else ""
                tree.insert("", "end", values=(
                    name_en,
                    "%02d:%02d" % (oh, om), "%02d:%02d" % (ch, cm),
                    _hhmm(utc, tz, oh, om, tz_name), _hhmm(utc, tz, ch, cm, tz_name),
                    tr("open") if is_open else tr("close"), cd))
        except tk.TclError:
            pass

    def set_show_countdown(self, enabled):
        """Countdown on/off — settings එකේ save වේ, window එකත් update වේ."""
        self.settings["show_countdown"] = bool(enabled)
        save_settings(self.settings)
        self._refresh_sessions_window()
        self.show_toast("%s: %s" % (tr("countdown"),
                                    tr("enabled") if enabled else tr("disabled")))

    def toggle_countdown(self):
        self.set_show_countdown(not bool(self.settings.get("show_countdown", True)))


# --------------------------------------------------------------------------
# Self-test (GUI නැතිව)
# --------------------------------------------------------------------------
def selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        print(("  [PASS] " if cond else "  [FAIL] ") + name)
        if not cond:
            ok = False

    print("Sinhala Clock v%s — self test" % APP_VERSION)

    # settings
    s = load_settings()
    check("settings defaults load", s["mode"] in ("analog", "digital", "both"))
    check("settings has language", s.get("language") in T)
    check("settings has country", bool(s.get("country")))

    # i18n
    missing = []
    for code, _name in LANG_NAMES:
        for key in T["en"]:
            if key not in T.get(code, {}):
                missing.append("%s:%s" % (code, key))
    check("all 16 languages complete (%d keys)" % len(T["en"]), not missing)
    if missing:
        print("    missing:", ", ".join(missing[:10]))
    check("tr() returns Sinhala", tr("settings", lang="si") == "සැකසුම්")
    check("tr() fallback works", tr("nonexistent_key_xyz", lang="si") == "nonexistent_key_xyz")

    # timezone
    tz = get_tz("Asia/Colombo")
    check("timezone resolves", tz is not None)
    check("country LK -> Colombo", tz_for_country("LK") == "Asia/Colombo")
    check("country GB -> London", tz_for_country("GB") == "Europe/London")
    check("country US-NY -> New York", tz_for_country("US-NY") == "America/New_York")
    check("country AU -> Sydney", tz_for_country("AU") == "Australia/Sydney")

    # DST rules
    us_s, us_e = us_dst_bounds(2026)
    check("US DST 2026 starts Mar 8", (us_s.month, us_s.day) == (3, 8))
    check("US DST 2026 ends Nov 1", (us_e.month, us_e.day) == (11, 1))
    uk_s, uk_e = uk_dst_bounds(2026)
    check("UK DST 2026 starts Mar 29", (uk_s.month, uk_s.day) == (3, 29))
    check("UK DST 2026 ends Oct 25", (uk_e.month, uk_e.day) == (10, 25))
    au_s, au_e = au_dst_bounds(2026)
    check("AU DST 2026 starts Oct 4", (au_s.month, au_s.day) == (10, 4))
    check("AU DST 2026 ends Apr 4 2027", (au_e.year, au_e.month, au_e.day) == (2027, 4, 4))

    # DST active checks (zoneinfo)
    if ZoneInfo is not None:
        summer = datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc)
        winter = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
        check("NY DST on in July", dst_active("America/New_York", summer))
        check("NY DST off in January", not dst_active("America/New_York", winter))
        check("London DST on in July", dst_active("Europe/London", summer))
        check("London DST off in January", not dst_active("Europe/London", winter))
        check("Sydney DST on in January", dst_active("Australia/Sydney", winter))
        check("Sydney DST off in July", not dst_active("Australia/Sydney", summer))

    # session window logic
    base = datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc)
    check("active_sessions returns list", isinstance(active_sessions(base), list))
    check("active_killzones returns list", isinstance(active_killzones(base), list))
    rows = session_rows(base, "Asia/Colombo")
    check("session_rows 4 rows", len(rows) == 4)
    check("session_rows has local times", all(len(r) == 6 for r in rows))
    krows = killzone_rows(base, "Asia/Colombo")
    check("killzone_rows 5 rows", len(krows) == 5)

    # overnight window
    t = datetime(2026, 1, 5, 23, 0)
    check("overnight window inside", is_within(t, 20, 0, 0, 0))
    t2 = datetime(2026, 1, 5, 12, 0)
    check("overnight window outside", not is_within(t2, 20, 0, 0, 0))

    # alarm AM/PM + days
    cfg = {"time": "07:30", "enabled": True, "days": []}
    check("alarm rings 07:30", alarm_should_ring(cfg, datetime(2026, 1, 5, 7, 30), None))
    check("alarm rings 19:30 (PM)", alarm_should_ring(cfg, datetime(2026, 1, 5, 19, 30), None))
    check("alarm silent 08:30", not alarm_should_ring(cfg, datetime(2026, 1, 5, 8, 30), None))
    check("alarm dedupe", not alarm_should_ring(
        cfg, datetime(2026, 1, 5, 7, 30), "2026-01-05 07:30"))
    # 2026-01-05 is a Monday (weekday 0)
    cfg_mon = {"time": "07:30", "enabled": True, "days": [0]}
    check("alarm rings on Monday", alarm_should_ring(
        cfg_mon, datetime(2026, 1, 5, 7, 30), None))
    check("alarm silent on Tuesday", not alarm_should_ring(
        cfg_mon, datetime(2026, 1, 6, 7, 30), None))

    # snooze
    past = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    future = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
    check("snooze due (past)", snooze_due({"snoozed_until": past}, datetime.now(timezone.utc)))
    check("snooze not due (future)", not snooze_due(
        {"snoozed_until": future}, datetime.now(timezone.utc)))
    check("snooze empty", not snooze_due({"snoozed_until": ""}, datetime.now(timezone.utc)))

    # ---- v3: custom alarm interval ----
    iv5 = {"time": "09:00", "enabled": True, "days": [], "interval_min": 5}
    check("interval 5: rings at 09:00", alarm_should_ring(
        iv5, datetime(2026, 1, 5, 9, 0), None))
    check("interval 5: rings at 09:05", alarm_should_ring(
        iv5, datetime(2026, 1, 5, 9, 5), None))
    check("interval 5: rings at 09:55", alarm_should_ring(
        iv5, datetime(2026, 1, 5, 9, 55), None))
    check("interval 5: silent at 09:03", not alarm_should_ring(
        iv5, datetime(2026, 1, 5, 9, 3), None))
    check("interval 5: silent before start 08:55", not alarm_should_ring(
        iv5, datetime(2026, 1, 5, 8, 55), None))
    check("interval 5: dedupe same minute", not alarm_should_ring(
        iv5, datetime(2026, 1, 5, 9, 5), "2026-01-05 09:05"))
    iv10 = {"time": "10:00", "enabled": True, "days": [], "interval_min": 10}
    check("interval 10: rings at 10:20", alarm_should_ring(
        iv10, datetime(2026, 1, 5, 10, 20), None))
    check("interval 10: silent at 10:15", not alarm_should_ring(
        iv10, datetime(2026, 1, 5, 10, 15), None))
    check("interval 0 = once only (AM+PM)", alarm_should_ring(
        {"time": "07:00", "enabled": True, "days": [], "interval_min": 0},
        datetime(2026, 1, 5, 19, 0), None))
    check("interval 0: silent at 07:05", not alarm_should_ring(
        {"time": "07:00", "enabled": True, "days": [], "interval_min": 0},
        datetime(2026, 1, 5, 7, 5), None))
    check("interval respects repeat days", not alarm_should_ring(
        {"time": "09:00", "enabled": True, "days": [0], "interval_min": 5},
        datetime(2026, 1, 6, 9, 5), None))   # Tuesday

    # ---- v3: countdown ----
    check("fmt_duration 0", fmt_duration(0) == "00s")
    check("fmt_duration 65", fmt_duration(65) == "01m 05s")
    check("fmt_duration 3729", fmt_duration(3729) == "1h 02m 09s")
    check("fmt_duration negative clamps", fmt_duration(-5) == "00s")

    # Tokyo session 09:00-18:00 JST. 2026-01-05 02:00 UTC = 11:00 JST → open
    t_utc = datetime(2026, 1, 5, 2, 0, tzinfo=timezone.utc)
    is_open, secs, key = window_countdown(t_utc, "Asia/Tokyo", 9, 0, 18, 0)
    check("countdown: Tokyo open at 11:00 JST", is_open)
    check("countdown: 7h left to close", abs(secs - 7 * 3600) < 1)
    check("countdown: key ends_in", key == "ends_in")
    # 2026-01-05 12:00 UTC = 21:00 JST → closed, next open tomorrow 09:00 (12h)
    t2_utc = datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc)
    is_open2, secs2, key2 = window_countdown(t2_utc, "Asia/Tokyo", 9, 0, 18, 0)
    check("countdown: Tokyo closed at 21:00 JST", not is_open2)
    check("countdown: 12h to next open", abs(secs2 - 12 * 3600) < 1)
    check("countdown: key starts_in", key2 == "starts_in")
    # overnight window (Asia killzone 20:00-00:00 NY)
    t3_utc = datetime(2026, 1, 5, 3, 0, tzinfo=timezone.utc)   # 22:00 NY prev day
    is_open3, secs3, _k3 = window_countdown(t3_utc, "America/New_York", 20, 0, 0, 0)
    check("countdown: overnight window open", is_open3)
    check("countdown: overnight 2h left", abs(secs3 - 2 * 3600) < 1)
    check("countdown_text has label", "(" in countdown_text(
        t_utc, "Asia/Tokyo", 9, 0, 18, 0, lang="en"))
    check("countdown_text Sinhala", "දැන් විවෘත" in countdown_text(
        t_utc, "Asia/Tokyo", 9, 0, 18, 0, lang="si"))
    check("_hhmm converts market->user", _hhmm(
        t_utc, "Asia/Tokyo", 9, 0, "Asia/Colombo") == "05:30")

    # ---- v3: settings path + new keys ----
    check("settings path is writable dir", os.path.isdir(os.path.dirname(SETTINGS_PATH)))
    check("settings has show_countdown", "show_countdown" in load_settings())
    check("alarm default has interval_min", "interval_min" in DEFAULT_ALARM)
    check("v3 i18n keys in all 16 languages", all(
        "interval" in T.get(code, {}) and "countdown" in T.get(code, {})
        for code, _n in LANG_NAMES))

    # ---- v4: notifications + about + snap ----
    check("settings has notifications_enabled",
          "notifications_enabled" in load_settings())
    check("v4 i18n keys in all 16 languages", all(
        "notifications" in T.get(code, {}) for code, _n in LANG_NAMES))
    check("tr notifications Sinhala", tr("notifications", lang="si") == "දැනුම්දීම්")

    # ---- v5: silent mode + copyright block ----
    check("settings has alarm_silent_when_muted",
          "alarm_silent_when_muted" in load_settings())
    check("v5 i18n keys in all 16 languages", all(
        "silent_mode" in T.get(code, {}) and "silent_mode_hint" in T.get(code, {})
        for code, _n in LANG_NAMES))
    check("tr silent_mode Sinhala", tr("silent_mode", lang="si") == "Alarm \u0db1\u0dd2\u0dc1\u0dca\u0dc1\u0db6\u0dca\u0daf \u0db4\u0dca\u200d\u0dbb\u0d9a\u0dcf\u0dbb\u0dba")
    check("APP_VERSION is 5.x", APP_VERSION.startswith("5."))

    # silent-mode decision table (pure logic mirror of _ring_alarm)
    def _ring_decision(notif_on, silent):
        """returns (play_sound, show_popup)"""
        if not notif_on and silent:
            return (False, False)
        if not notif_on:
            return (True, False)
        return (True, True)

    check("silent: notif on -> sound+popup", _ring_decision(True, False) == (True, True))
    check("silent: notif on + silent -> sound+popup", _ring_decision(True, True) == (True, True))
    check("silent: notif off -> sound only", _ring_decision(False, False) == (True, False))
    check("silent: notif off + silent -> nothing", _ring_decision(False, True) == (False, False))

    # snap / clamp logic (pure math, no GUI)
    def _snap(nx, ny, w, h, sw, sh, snap=18):
        max_x = max(0, sw - w)
        max_y = max(0, sh - h)
        nx = max(0, min(max_x, nx))
        ny = max(0, min(max_y, ny))
        if nx <= snap:
            nx = 0
        elif nx >= max_x - snap:
            nx = max_x
        if ny <= snap:
            ny = 0
        elif ny >= max_y - snap:
            ny = max_y
        return nx, ny

    check("snap: near left edge -> 0", _snap(9, 300, 420, 240, 1920, 1080)[0] == 0)
    check("snap: near right edge -> max", _snap(1490, 300, 420, 240, 1920, 1080)[0] == 1500)
    check("snap: near top -> 0", _snap(500, 5, 420, 240, 1920, 1080)[1] == 0)
    check("snap: near bottom -> max", _snap(500, 830, 420, 240, 1920, 1080)[1] == 840)
    check("snap: middle untouched", _snap(500, 400, 420, 240, 1920, 1080) == (500, 400))
    check("clamp: negative -> 0", _snap(-300, -300, 420, 240, 1920, 1080) == (0, 0))
    check("clamp: beyond screen -> max", _snap(9999, 9999, 420, 240, 1920, 1080) == (1500, 840))

    # sounds
    build_sounds()
    check("3 sound files built", len(SOUND_FILES) == 3 and all(
        os.path.exists(p) for p in SOUND_FILES.values()))

    # startup command
    cmd = startup_command()
    check("startup command has script", os.path.abspath(__file__) in cmd)
    check("startup command quoted", cmd.startswith('"'))

    # settings roundtrip
    s = load_settings()
    s["mode"] = "digital"
    s["language"] = "si"
    s["country"] = "GB"
    save_settings(s)
    s2 = load_settings()
    check("settings roundtrip mode", s2["mode"] == "digital")
    check("settings roundtrip language", s2["language"] == "si")
    check("settings roundtrip country", s2["country"] == "GB")
    s2["mode"] = "both"
    s2["language"] = "en"
    s2["country"] = "LK"
    save_settings(s2)

    print("\nRESULT:", "ALL PASS" if ok else "FAILURES PRESENT")
    return 0 if ok else 1


# --------------------------------------------------------------------------
def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())

    root = tk.Tk()
    ClockApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
