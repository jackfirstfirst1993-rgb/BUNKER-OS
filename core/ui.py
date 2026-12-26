import math
import time
import random
import datetime
import pygame
from core.system import get_vault_day

GREEN = (45, 255, 105)
DIM_GREEN = (30, 175, 68)
DARK_GREEN = (22, 105, 42)
BG_COLOR = (2, 10, 4)


def format_ms(ms):
    if ms is None or ms <= 0:
        return "00:00"
    sec = int(ms // 1000)
    return f"{sec // 60:02d}:{sec % 60:02d}"


def is_vol_up(key):
    return key in (pygame.K_EQUALS, pygame.K_KP_PLUS, pygame.K_RIGHTBRACKET)


def is_vol_down(key):
    return key in (pygame.K_MINUS, pygame.K_KP_MINUS, pygame.K_LEFTBRACKET)


class TerminalUI:
    def __init__(self, cfg, hw_profile, translator, audio_mgr):
        self.cfg = cfg
        self.hw = hw_profile
        self.tr = translator
        self.audio = audio_mgr

        info = pygame.display.Info()
        self.real_w, self.real_h = info.current_w, info.current_h
        self._real_screen = pygame.display.set_mode(
            (self.real_w, self.real_h), pygame.FULLSCREEN
        )

        # Виртуальный холст 1024x600 для экранов с шириной < 1024 (например, 800x600)
        if self.real_w < 1024:
            self.WIDTH, self.HEIGHT = 1024, 600
            self.screen = pygame.Surface((self.WIDTH, self.HEIGHT))
            self._scaled_buf = pygame.Surface((self.real_w, self.real_h))
        else:
            self.WIDTH, self.HEIGHT = self.real_w, self.real_h
            self.screen = self._real_screen
            self._scaled_buf = None

        self._orig_flip = pygame.display.flip
        self._orig_update = pygame.display.update
        pygame.display.flip = self.present
        pygame.display.update = self.present

        try:
            hwnd = pygame.display.get_wm_info().get("window")
            if hwnd:
                import ctypes
                user32 = ctypes.windll.user32
                user32.ShowWindow(hwnd, 9)
                user32.SetForegroundWindow(hwnd)
                user32.SetFocus(hwnd)
        except Exception:
            pass

        pygame.mouse.set_visible(False)
        pygame.event.set_blocked(pygame.MOUSEMOTION)

        self.font_size = max(16, self.HEIGHT // 28)
        self.clock_font_size = max(14, int(self.font_size * 0.75))
        self.small_font_size = max(14, int(self.font_size * 0.68))

        font_names = "consolas, courier new, fixedsys, terminal"
        self.font = pygame.font.SysFont(font_names, self.font_size, bold=True)
        self.clock_font = pygame.font.SysFont(font_names, self.clock_font_size, bold=True)
        self.small_font = pygame.font.SysFont(font_names, self.small_font_size, bold=True)

        # Кэш проверки новой планёрки (чтобы не читать диск каждый кадр)
        self._briefing_cache = False
        self._briefing_last_check = 0.0
        self._briefing_last_lang = None

        self._scanline_surf = None
        self.rebuild_scanlines()

    def rebuild_scanlines(self):
        self._scanline_surf = pygame.Surface((self.WIDTH, self.HEIGHT), pygame.SRCALPHA)
        prof_name = str(self.hw.get("name", "")).upper()
        cfg_perf = str(self.cfg.get("performance", "")).upper()
        is_retro_or_lowres = ("RETRO" in prof_name or cfg_perf == "RETRO" or self.real_w < 1280)
        scan_alpha = 40 if is_retro_or_lowres else 125
        scan_step = 3 if is_retro_or_lowres else 4
        for y in range(0, self.HEIGHT, scan_step):
            pygame.draw.line(self._scanline_surf, (0, 0, 0, scan_alpha), (0, y), (self.WIDTH, y), 1)
        self._scanline_surf = self._scanline_surf.convert_alpha()

    def present(self, *args, **kwargs):
        if self._scaled_buf is not None:
            real_surf = pygame.display.get_surface()
            if real_surf is not None:
                self._real_screen = real_surf
            pygame.transform.smoothscale(self.screen, (self.real_w, self.real_h), self._scaled_buf)
            self._real_screen.blit(self._scaled_buf, (0, 0))
        self._orig_flip()

    def draw_scanlines(self):
        self.screen.blit(self._scanline_surf, (0, 0))

    def draw_text(self, text, x, y, color=GREEN, custom_font=None):
        f = custom_font if custom_font else self.font
        surf = f.render(str(text), True, color)
        self.screen.blit(surf, (x, y))

    def draw_clock_widget(self, margin_x, margin_y, show_vault_events=True):
        days_ru = ("ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ", "ВС")
        days_en = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")
        now = datetime.datetime.now()
        days_arr = days_en if self.tr.lang_code == "en" else days_ru
        day_str = days_arr[now.weekday()]
        line1 = f"{day_str} {now.strftime('%H:%M')}"
        line2 = now.strftime("%d/%m/%Y")
        v_days = get_vault_day(self.cfg.get("vault_open_date", "2026-11-27"))
        line3 = self.tr.t("vault_day", days=v_days)

        surf1 = self.clock_font.render(line1, True, GREEN)
        surf2 = self.clock_font.render(line2, True, DIM_GREEN)
        surf3 = self.clock_font.render(line3, True, DIM_GREEN)
        right_edge = self.WIDTH - margin_x
        self.screen.blit(surf1, (right_edge - surf1.get_width(), margin_y))
        self.screen.blit(surf2, (right_edge - surf2.get_width(), margin_y + self.clock_font_size + 4))
        self.screen.blit(surf3, (right_edge - surf3.get_width(), margin_y + (self.clock_font_size + 4) * 2))

        if show_vault_events:
            try:
                from modules.shelter import VAULT
                from modules.lore import check_and_update_briefing

                now_ts = time.time()
                if (
                    now_ts - self._briefing_last_check >= 10.0
                    or self._briefing_last_lang != self.tr.lang_code
                ):
                    self._briefing_cache = check_and_update_briefing(
                        VAULT.morale, len(VAULT.expeditions) > 0, self.tr.lang_code
                    )
                    self._briefing_last_check = now_ts
                    self._briefing_last_lang = self.tr.lang_code

                has_briefing = self._briefing_cache
                unread = getattr(VAULT, "unread_events", 0)
                y_ind = margin_y + (self.clock_font_size + 4) * 4 + 4
                if unread > 0:
                    blink_col = (140, 255, 170) if (int(now_ts * 3) % 2 == 0) else GREEN
                    ev_txt = f"[NEW VAULT EVENTS: +{unread}]" if self.tr.lang_code == "en" else f"[НОВОЕ СОБЫТИЕ: +{unread}]"
                    ev_surf = self.clock_font.render(ev_txt, True, blink_col)
                    self.screen.blit(ev_surf, (right_edge - ev_surf.get_width(), y_ind))
                    y_ind += self.clock_font_size + 4
                if has_briefing:
                    b_col = (255, 210, 70) if (int(now_ts * 2) % 2 == 0) else GREEN
                    b_txt = "[BRIEFING: NEW!]" if self.tr.lang_code == "en" else "[ПЛАНЁРКА: НОВАЯ!]"
                    b_surf = self.clock_font.render(b_txt, True, b_col)
                    self.screen.blit(b_surf, (right_edge - b_surf.get_width(), y_ind))
            except Exception:
                pass

    def draw_radio_status_bar(self, margin_x, step_y):
        self.audio.update_metadata()
        st = self.audio.current_station
        is_active = not any(w in st for w in ("НЕТ СИГНАЛА", "NO SIGNAL", "ERROR", "EMPTY", "NOT READY"))
        status = self.tr.t("radio_bar", station=st, vol=self.audio.radio_volume)
        self.draw_text(status, margin_x, self.HEIGHT - step_y * 4, GREEN if is_active else DIM_GREEN)
        if is_active and self.audio.current_track_tag:
            tag_text = self.tr.t("radio_track", track=self.audio.current_track_tag[:64])
            self.draw_text(tag_text, margin_x, self.HEIGHT - step_y * 3, DIM_GREEN)

    def draw_scrollbar(self, x, top_y, height, total_items, visible_rows, scroll_offset):
        if total_items <= visible_rows or height <= 10:
            return
        pygame.draw.rect(self.screen, DARK_GREEN, (x, top_y, 8, height), 1)
        thumb_h = max(16, int(height * (visible_rows / float(total_items))))
        max_scroll = max(1, total_items - visible_rows)
        ratio = min(1.0, max(0.0, scroll_offset / float(max_scroll)))
        thumb_y = top_y + int((height - thumb_h) * ratio)
        pygame.draw.rect(self.screen, GREEN, (x + 2, thumb_y + 1, 4, max(6, thumb_h - 2)))

    def draw_track_progress_bar(self, x, y, w):
        if not self.audio.has_vlc or not self.audio.radio_player:
            return
        cur_ms = self.audio.radio_player.get_time()
        tot_ms = self.audio.radio_player.get_length()
        bar_h = 14
        pygame.draw.rect(self.screen, DARK_GREEN, (x, y, w, bar_h), 1)
        if tot_ms and tot_ms > 0 and cur_ms >= 0:
            ratio = max(0.0, min(1.0, cur_ms / float(tot_ms)))
            fill_w = int((w - 4) * ratio)
            if fill_w > 0:
                pygame.draw.rect(self.screen, GREEN, (x + 2, y + 2, fill_w, bar_h - 4))
            time_str = f"{format_ms(cur_ms)} / {format_ms(tot_ms)}"
        else:
            time_str = "STREAM / LIVE"
        self.draw_text(time_str, x + w + 14, y - 2, DIM_GREEN, self.small_font)

    def draw_oscilloscope(self, x, y, w, h):
        pygame.draw.rect(self.screen, DARK_GREEN, (x, y, w, h), 2)
        mid_y = y + h // 2
        pygame.draw.line(self.screen, DARK_GREEN, (x, mid_y), (x + w, mid_y), 1)
        for gx in range(x + w // 4, x + w, w // 4):
            pygame.draw.line(self.screen, DARK_GREEN, (gx, y), (gx, y + h), 1)
        is_playing = self.audio.has_vlc and self.audio.radio_player and self.audio.radio_player.is_playing()
        t = time.time() * 9.0
        step = self.hw.get("osc_step", 4)
        points = []
        for px in range(4, w - 4, step):
            norm_x = px / float(w)
            if is_playing:
                vol_scale = max(0.15, self.audio.radio_volume / 100.0)
                env = math.sin(norm_x * math.pi)
                wave1 = math.sin(norm_x * 18.0 + t)
                wave2 = math.sin(norm_x * 43.0 - t * 1.7) * 0.5
                jitter = random.uniform(-0.25, 0.25)
                amp = (wave1 + wave2 + jitter) * (h * 0.26) * env * vol_scale
            else:
                amp = random.uniform(-2.0, 2.0)
            py = int(mid_y + amp)
            py = max(y + 4, min(y + h - 4, py))
            points.append((x + px, py))
        if len(points) > 1:
            pygame.draw.lines(self.screen, GREEN, False, points, 2)
