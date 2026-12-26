import os
import time
import random
import pygame
from urllib.parse import unquote
from core.system import TOOLS_DIR, DATA_DIR

RADIO_M3U_PATH = os.path.join(DATA_DIR, "radio.m3u")
RADIO_CSV_PATH = os.path.join(DATA_DIR, "radio.csv")
TV_M3U_PATH = os.path.join(DATA_DIR, "tv.m3u")

# Только открытые радиопотоки без личных токенов для публичного релиза
DEFAULT_RADIO_STATIONS = [
    ("СТАРОЕ РАДИО (СССР 30-60е)", "https://staroeradio.ru/radio/music128"),
    ("MEGATON CAFE (40s-50s SWING)", "http://us2.internet-radio.com:8443/stream"),
    ("DARK VAULT AMBIENT (SOMAFM)", "https://ice5.somafm.com/dronezone-128-mp3"),
    ("TERMINAL SYNTH (DEF CON)", "https://ice5.somafm.com/defcon-128-mp3"),
]


def make_mech_sound(duration_ms, step_period, volume=70):
    sample_rate = 22050
    n_samples = int(sample_rate * duration_ms / 1000.0)
    buf = bytearray()
    for i in range(n_samples):
        decay = 1.0 - (i / n_samples)
        wave = 1 if (i % step_period) < (step_period // 2) else -1
        jitter = random.randint(-15, 15)
        val = max(-127, min(127, int((wave * volume + jitter) * decay)))
        sample = val * 256
        if sample < 0:
            sample += 65536
        buf.append(sample & 0xFF)
        buf.append((sample >> 8) & 0xFF)
    return pygame.mixer.Sound(buffer=bytes(buf))


class AudioManager:
    def __init__(self, translator):
        self.tr = translator
        self.snd_floppy_seek = make_mech_sound(38, 140, volume=65)
        self.snd_floppy_step = make_mech_sound(18, 95, volume=50)
        self.snd_key = make_mech_sound(14, 55, volume=55)
        self.snd_enter = make_mech_sound(45, 70, volume=80)
        self.snd_error = make_mech_sound(220, 260, volume=85)
        self.snd_radio_tune = make_mech_sound(110, 40, volume=50)

        self.has_vlc = False
        self.vlc = None
        self.vlc_instance = None
        self.radio_player = None
        self.list_player = None
        self.current_media_list = None
        self.playlist_tracks = []
        self.current_station = self.tr.t("radio_off")
        self.current_track_tag = ""
        self.radio_volume = 80
        self.last_meta_check = 0.0
        self.is_playlist_mode = False

        self._init_vlc()

    def _init_vlc(self):
        candidates = [
            os.path.join(TOOLS_DIR, "vlc"),
            r"C:\Program Files\VideoLAN\VLC",
            r"C:\Program Files (x86)\VideoLAN\VLC",
        ]
        try:
            for base_dir in candidates:
                if os.path.isfile(os.path.join(base_dir, "libvlc.dll")):
                    os.environ["PATH"] = base_dir + os.pathsep + os.environ.get("PATH", "")
                    os.environ["VLC_PLUGIN_PATH"] = os.path.join(base_dir, "plugins")
                    if hasattr(os, "add_dll_directory"):
                        os.add_dll_directory(base_dir)
                    break

            import vlc
            self.vlc = vlc
            self.vlc_instance = vlc.Instance("--no-video", "--quiet", "--http-user-agent=Mozilla/5.0")
            if self.vlc_instance:
                self.radio_player = self.vlc_instance.media_player_new()
                self.list_player = self.vlc_instance.media_list_player_new()
                self.list_player.set_media_player(self.radio_player)
                self.radio_player.audio_set_volume(self.radio_volume)
                self.has_vlc = True
        except Exception as err:
            self.has_vlc = False
            self.current_station = f"VLC ERROR: {type(err).__name__}"

    @staticmethod
    def parse_m3u(m3u_path):
        items = []
        base_folder = os.path.dirname(m3u_path)
        lines = []
        for enc in ("utf-8", "utf-8-sig", "cp1251"):
            try:
                with open(m3u_path, "r", encoding=enc) as f:
                    lines = f.readlines()
                break
            except UnicodeDecodeError:
                lines = []
        pending_title = ""
        for line in lines:
            line = line.strip()
            if not line:
                continue
            if line.startswith("#EXTINF"):
                if "," in line:
                    pending_title = line.split(",", 1)[1].strip()
                continue
            if line.startswith("#"):
                continue
            full_path = line if os.path.isabs(line) or "://" in line else os.path.join(base_folder, line)
            title = pending_title if pending_title else os.path.basename(full_path)
            items.append((title, full_path))
            pending_title = ""
        return items

    def play_source(self, name, target):
        if not self.has_vlc or not self.radio_player:
            self.current_station = "VLC NOT READY"
            return

        self.list_player.stop()
        self.radio_player.stop()
        self.current_track_tag = ""
        self.playlist_tracks = []
        self.is_playlist_mode = False

        if os.path.isdir(target):
            audio_exts = (".mp3", ".ogg", ".wav", ".flac", ".aac", ".m4a")
            files = []
            for root, _, filenames in os.walk(target):
                for fn in sorted(filenames):
                    if fn.lower().endswith(audio_exts):
                        full_p = os.path.join(root, fn)
                        files.append(full_p)
                        self.playlist_tracks.append((os.path.splitext(fn)[0], full_p))
            if not files:
                self.current_station = "EMPTY FOLDER"
                return
            self.current_media_list = self.vlc_instance.media_list_new(files)
            self.list_player.set_media_list(self.current_media_list)
            self.list_player.set_playback_mode(self.vlc.PlaybackMode.loop)
            self.list_player.play()
            self.is_playlist_mode = True
            self.current_station = f"{name} ({len(files)})"
        elif target.lower().endswith(".m3u") and os.path.isfile(target):
            parsed = self.parse_m3u(target)
            if not parsed:
                self.current_station = "EMPTY PLAYLIST"
                return
            files = []
            for title, full_p in parsed:
                files.append(full_p)
                self.playlist_tracks.append((os.path.splitext(title)[0], full_p))
            self.current_media_list = self.vlc_instance.media_list_new(files)
            self.list_player.set_media_list(self.current_media_list)
            self.list_player.set_playback_mode(self.vlc.PlaybackMode.loop)
            self.list_player.play()
            self.is_playlist_mode = True
            self.current_station = f"{name} ({len(files)})"
        else:
            if self.list_player:
                self.list_player.stop()
                self.list_player.set_media_list(self.vlc_instance.media_list_new([]))
            media = self.vlc_instance.media_new(target)
            self.radio_player.set_media(media)
            self.radio_player.play()
            self.current_station = name
            self.is_playlist_mode = False

    def play_playlist_index(self, idx):
        if self.has_vlc and self.list_player and self.is_playlist_mode and 0 <= idx < len(self.playlist_tracks):
            self.list_player.play_item_at_index(idx)

    def next_track(self):
        if self.has_vlc and self.list_player and self.is_playlist_mode:
            self.list_player.next()

    def prev_track(self):
        if self.has_vlc and self.list_player and self.is_playlist_mode:
            self.list_player.previous()

    def get_active_track_index(self):
        if not self.has_vlc or not self.radio_player or not self.is_playlist_mode:
            return -1
        media = self.radio_player.get_media()
        if not media:
            return -1
        mrl = unquote(media.get_mrl()).replace("\\", "/").lower()
        for idx, (_, path) in enumerate(self.playlist_tracks):
            fname = os.path.basename(path).replace("\\", "/").lower()
            if fname in mrl:
                return idx
        return -1

    def stop_radio(self):
        if self.has_vlc:
            if self.list_player:
                self.list_player.stop()
            if self.radio_player:
                self.radio_player.stop()
        self.is_playlist_mode = False
        self.current_station = self.tr.t("radio_off")
        self.current_track_tag = ""

    def change_volume(self, delta):
        self.radio_volume = max(0, min(100, self.radio_volume + delta))
        if self.has_vlc and self.radio_player:
            self.radio_player.audio_set_volume(self.radio_volume)

    def update_metadata(self):
        if not self.has_vlc or not self.radio_player:
            return
        now = time.time()
        if now - self.last_meta_check < 1.2:
            return
        self.last_meta_check = now
        media = self.radio_player.get_media()
        if not media:
            return
        now_playing = media.get_meta(self.vlc.Meta.NowPlaying)
        title = media.get_meta(self.vlc.Meta.Title)
        artist = media.get_meta(self.vlc.Meta.Artist)
        candidate = ""
        if now_playing:
            candidate = str(now_playing).strip()
        elif artist and title:
            candidate = f"{artist} - {title}".strip()
        elif title:
            candidate = str(title).strip()
        if any(bad in candidate.lower() for bad in ("token=", "http://", "https://")):
            self.current_track_tag = ""
        else:
            self.current_track_tag = candidate
    def stop(self):
        self.stop_radio()

    @property
    def volume(self):
        return self.radio_volume

    def load_radio_list(self):
        stations = list(DEFAULT_RADIO_STATIONS)
        if os.path.isfile(RADIO_M3U_PATH):
            stations.extend(self.parse_m3u(RADIO_M3U_PATH))
        if os.path.isfile(RADIO_CSV_PATH):
            lines = []
            for enc in ("utf-8", "utf-8-sig", "cp1251"):
                try:
                    with open(RADIO_CSV_PATH, "r", encoding=enc) as f:
                        lines = f.readlines()
                    break
                except Exception:
                    lines = []
            for line in lines:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                for sep in ("\t", ";", ","):
                    if sep in line:
                        parts = line.split(sep)
                        break
                else:
                    if "  " in line and ("http://" in line or "https://" in line):
                        parts = line.rsplit(None, 1)
                    else:
                        continue
                if len(parts) >= 2:
                    name = parts[0].strip().strip('"')
                    url = parts[1].strip().strip('"')
                    if url.startswith(("http://", "https://", "rtsp://")) or os.path.isfile(url):
                        stations.append((name or os.path.basename(url), url))
        return stations
parse_m3u = AudioManager.parse_m3u
