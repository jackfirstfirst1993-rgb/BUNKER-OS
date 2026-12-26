import os
import sys
import json
import datetime
import subprocess
import pygame

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA_DIR = os.path.join(BASE_DIR, "data")
LOGS_DIR = os.path.join(DATA_DIR, "Logs")
SAVES_DIR = os.path.join(DATA_DIR, "Saves")
MUSIC_DIR = os.path.join(DATA_DIR, "Music")
VIDEO_DIR = os.path.join(DATA_DIR, "Video")
TOOLS_DIR = os.path.join(BASE_DIR, "tools")
PLUGINS_DIR = os.path.join(BASE_DIR, "plugins")
EVENT_LOG = os.path.join(LOGS_DIR, "event.log")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

DEFAULT_CONFIG = {
    "language": "ru",
    "password": "123",
    "performance": "auto",
    "vault_open_date": "2026-11-27",
    "branding": {
        "corp_name": "BUNKER-OS INDUSTRIES",
        "os_title": "UNIFIED OPERATING SYSTEM v4.02",
        "network_name": "BUNKNET",
        "monitor_name": "P.I.P.-UNIT",
        "radio_name": "BUNK-WAVE",
        "arcade_name": "BUNKER FUN!"
    },
    "safe_exec_dirs": ["C:\\Games", "D:\\Games"],
    "extra_music_dirs": ["C:\\Music"]
}


def ensure_portable_dirs():
    for d in (DATA_DIR, LOGS_DIR, SAVES_DIR, MUSIC_DIR, VIDEO_DIR, TOOLS_DIR, PLUGINS_DIR):
        os.makedirs(d, exist_ok=True)


def load_config():
    ensure_portable_dirs()
    if not os.path.isfile(CONFIG_PATH):
        save_config(DEFAULT_CONFIG)
        return json.loads(json.dumps(DEFAULT_CONFIG))
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        for k, v in DEFAULT_CONFIG.items():
            if k not in cfg:
                cfg[k] = v
        return cfg
    except Exception:
        return json.loads(json.dumps(DEFAULT_CONFIG))


def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def detect_hardware_profile(mode="auto"):
    mode_norm = str(mode).lower().strip()
    if mode_norm in ("low", "retro", "high", "modern"):
        is_low = mode_norm in ("low", "retro")
    else:
        cores = os.cpu_count() or 2
        ram_gb = 4.0
        try:
            import psutil
            ram_gb = psutil.virtual_memory().total / (1024 ** 3)
        except Exception:
            pass
        is_low = (cores <= 2) or (ram_gb <= 4.2)

    if is_low:
        return {
            "name": "LOW (RETRO / E7500)",
            "fps": 24,
            "arcade_fps": 45,
            "tv_size": (512, 384),
            "osc_step": 6,
            "vlc_flags": ["--no-video-title-show", "--quiet", "--avcodec-fast", "--avcodec-skiploopfilter=4"]
        }
    return {
        "name": "HIGH (MODERN)",
        "fps": 60,
        "arcade_fps": 60,
        "tv_size": (960, 720),
        "osc_step": 3,
        "vlc_flags": ["--no-video-title-show", "--quiet"]
    }


class Translator:
    def __init__(self, lang_code, branding):
        self.lang_code = lang_code
        self.branding = branding
        self.strings = {}
        self.load(lang_code)

    def load(self, lang_code):
        self.lang_code = lang_code
        lang_file = os.path.join(BASE_DIR, "lang", f"{lang_code}.json")
        if not os.path.isfile(lang_file):
            lang_file = os.path.join(BASE_DIR, "lang", "ru.json")
        try:
            with open(lang_file, "r", encoding="utf-8") as f:
                self.strings = json.load(f)
        except Exception:
            self.strings = {}

    def toggle(self, cfg):
        new_lang = "en" if self.lang_code == "ru" else "ru"
        self.load(new_lang)
        cfg["language"] = new_lang
        save_config(cfg)
        return new_lang

    def t(self, key, **kwargs):
        text = self.strings.get(key, key)
        data = {**self.branding, **kwargs}
        try:
            return text.format(**data)
        except Exception:
            return text

    def __call__(self, key, **kwargs):
        return self.t(key, **kwargs)


def log_event(text):
    try:
        os.makedirs(LOGS_DIR, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        with open(EVENT_LOG, "a", encoding="utf-8") as f:
            f.write(f"[{stamp}] {text}\n")
    except Exception:
        pass


def get_vault_day(open_date_str="2026-11-27"):
    try:
        open_dt = datetime.datetime.strptime(open_date_str, "%Y-%m-%d")
    except Exception:
        open_dt = datetime.datetime(2026, 11, 27)
    delta = datetime.datetime.now() - open_dt
    return max(0, delta.days)


def emergency_exit(stop_audio_fn=None):
    if stop_audio_fn:
        try:
            stop_audio_fn()
        except Exception:
            pass
    log_event("АВАРИЙНЫЙ ВЫХОД В WINDOWS / EMERGENCY EXIT")
    subprocess.Popen("explorer.exe")
    pygame.quit()
    sys.exit()
