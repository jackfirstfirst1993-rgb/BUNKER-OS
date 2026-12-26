import os
import math
import time
import ctypes
import random
import datetime
import pygame
from core.ui import GREEN, DIM_GREEN, DARK_GREEN, BG_COLOR, format_ms, is_vol_up, is_vol_down
from core.system import DATA_DIR, VIDEO_DIR, MUSIC_DIR
from core.audio import AudioManager

TV_M3U_PATH = os.path.join(DATA_DIR, "tv.m3u")


def _resolve_cam_source(cam_num):
    is_night = not (7 <= datetime.datetime.now().hour < 21)
    timed_file = os.path.join(VIDEO_DIR, f"cam{cam_num}_{'night' if is_night else 'day'}.mp4")
    if os.path.isfile(timed_file):
        return timed_file
    plain_file = os.path.join(VIDEO_DIR, f"cam{cam_num}.mp4")
    if os.path.isfile(plain_file):
        return plain_file
    return f"VIRTUAL_CAM_{cam_num}"


def get_default_tv_channels(is_en=False):
    if is_en:
        return [
            ("CAM 01 // PERIMETER (WASTELAND)", _resolve_cam_source(1)),
            ("CAM 02 // BLAST DOOR (ENTRANCE)", _resolve_cam_source(2)),
            ("CAM 03 // REACTOR CORE (TELEMETRY)", _resolve_cam_source(3)),
        ]
    return [
        ("КАМЕРА 01 // ПЕРИМЕТР (ПУСТОШЬ)", _resolve_cam_source(1)),
        ("КАМЕРА 02 // ГЕРМОЗАТВОР (ВХОД)", _resolve_cam_source(2)),
        ("КАМЕРА 03 // РЕАКТОРНЫЙ ЗАЛ (ТЕЛЕМЕТРИЯ)", _resolve_cam_source(3)),
    ]


def load_tv_list(is_en=False):
    channels = get_default_tv_channels(is_en)
    if os.path.isfile(TV_M3U_PATH):
        channels.extend(AudioManager.parse_m3u(TV_M3U_PATH))
    return channels


def radio_menu(ctx):
    ui = ctx["ui"]
    audio = ctx["audio"]
    snd = ctx["snd"]
    t = ctx["t"]
    log_event = ctx["log_event"]
    emergency_exit = ctx["emergency_exit"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")

    selected = 0
    scroll = 0
    clock = pygame.time.Clock()

    while True:
        stations = audio.load_radio_list()
        all_options = stations + [
            ("TURN OFF RECEIVER (SILENCE)" if is_en else "ОТКЛЮЧИТЬ ПРИЁМНИК (ТИШИНА)", "STOP"),
            (t("back"), "BACK"),
        ]
        if selected >= len(all_options):
            selected = 0

        screen.fill(BG_COLOR)
        margin_x = int(W * 0.06)
        margin_y = int(H * 0.08)
        step_y = ui.font_size + 10

        ui.draw_text(f"{t.branding['radio_name']} // {'RADIO RECEIVER' if is_en else 'РАДИОПРИЁМНИК'}", margin_x, margin_y)
        ui.draw_text("SELECT FREQUENCY:" if is_en else "ВЫБЕРИТЕ ЧАСТОТУ ВЕЩАНИЯ:", margin_x, margin_y + step_y, DIM_GREEN)
        ui.draw_clock_widget(margin_x, margin_y)
        ui.draw_text("=" * 56, margin_x, margin_y + step_y * 2, DARK_GREEN)

        list_w = int(W * 0.55)
        list_top = int(margin_y + step_y * 3.5)
        list_bottom = int(H - step_y * 4.5)
        max_rows = max(1, (list_bottom - list_top) // step_y)

        if selected < scroll:
            scroll = selected
        elif selected >= scroll + max_rows:
            scroll = selected - max_rows + 1

        visible = all_options[scroll:scroll + max_rows]
        for row_i, (label, _) in enumerate(visible):
            real_i = scroll + row_i
            y = list_top + row_i * step_y
            if real_i == selected:
                pygame.draw.rect(screen, DARK_GREEN, (margin_x - 8, y - 2, list_w, ui.font_size + 6))
                ui.draw_text(f"> {label[:32]}", margin_x, y, GREEN)
            else:
                ui.draw_text(f"  {label[:32]}", margin_x, y, GREEN)

        osc_x = margin_x + list_w + 24
        osc_y = int(margin_y + step_y * 3.5)
        osc_w = W - osc_x - margin_x
        osc_h = int(step_y * 6.5)
        if osc_w > 120:
            ui.draw_text("SIGNAL OSCILLOSCOPE:" if is_en else "ОСЦИЛЛОГРАФ СИГНАЛА:", osc_x, osc_y - ui.small_font_size - 6, DIM_GREEN, ui.small_font)
            ui.draw_oscilloscope(osc_x, osc_y, osc_w, osc_h)

        ui.draw_radio_status_bar(margin_x, step_y)
        hint = "ENTER: TUNE | -/+: VOLUME | ESC: BACK" if is_en else "ENTER: НАСТРОЙКА | Х/Ъ (+/-): ГРОМКОСТЬ | ESC: НАЗАД"
        ui.draw_text(hint, margin_x, H - step_y * 2, DARK_GREEN)
        ui.draw_scanlines()
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                emergency_exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F12:
                    emergency_exit()
                elif event.key == pygame.K_ESCAPE:
                    snd.key.play()
                    return
                elif event.key == pygame.K_UP:
                    snd.key.play()
                    selected = (selected - 1) % len(all_options)
                elif event.key == pygame.K_DOWN:
                    snd.key.play()
                    selected = (selected + 1) % len(all_options)
                elif is_vol_up(event.key):
                    audio.change_volume(10)
                    snd.key.play()
                elif is_vol_down(event.key):
                    audio.change_volume(-10)
                    snd.key.play()
                elif event.key == pygame.K_RETURN:
                    name, target = all_options[selected]
                    if target == "BACK":
                        snd.key.play()
                        return
                    elif target == "STOP":
                        snd.enter.play()
                        audio.stop()
                    else:
                        snd.radio_tune.play()
                        log_event(f"РАДИО: {name}")
                        audio.play_source(name, target)
        clock.tick(ui.hw["fps"])


def playlist_menu(ctx):
    ui = ctx["ui"]
    audio = ctx["audio"]
    snd = ctx["snd"]
    t = ctx["t"]
    cfg = ctx["cfg"]
    log_event = ctx["log_event"]
    emergency_exit = ctx["emergency_exit"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")

    playlists = [
        ("PORTABLE ARCHIVE (data\\Music)" if is_en else "АРХИВ УБЕЖИЩА (data\\Music)", MUSIC_DIR),
    ]
    for extra_dir in cfg.get("extra_music_dirs", []):
        if os.path.exists(extra_dir):
            playlists.append((f"EXTERNAL ({extra_dir})" if is_en else f"ВНЕШНИЙ АРХИВ ({extra_dir})", extra_dir))

    left_options = playlists + [
        ("NEXT TRACK >>" if is_en else "СЛЕДУЮЩИЙ ТРЕК >>", "NEXT"),
        ("<< PREVIOUS TRACK" if is_en else "<< ПРЕДЫДУЩИЙ ТРЕК", "PREV"),
        ("STOP PLAYER" if is_en else "ОСТАНОВИТЬ ПЛЕЕР", "STOP"),
        (t("back"), "BACK"),
    ]

    left_selected = 0
    right_selected = 0
    active_pane = 0
    right_scroll = 0
    clock = pygame.time.Clock()

    while True:
        screen.fill(BG_COLOR)
        margin_x = int(W * 0.06)
        margin_y = int(H * 0.08)
        step_y = ui.font_size + 10

        ui.draw_text(f"{t.branding['corp_name']} // {'AUDIO ARCHIVE' if is_en else 'ФОНОТЕКА'}", margin_x, margin_y)
        ui.draw_text("TAB: SWITCH PANE  |  ENTER: PLAY" if is_en else "TAB: СМЕНА ПАНЕЛИ  |  ENTER: ЗАПУСК", margin_x, margin_y + step_y, DIM_GREEN)
        ui.draw_clock_widget(margin_x, margin_y)
        ui.draw_text("=" * 56, margin_x, margin_y + step_y * 2, DARK_GREEN)

        left_w = int(W * 0.44)
        for idx, (label, _) in enumerate(left_options):
            y = margin_y + step_y * (3.5 + idx)
            if active_pane == 0 and idx == left_selected:
                pygame.draw.rect(screen, DARK_GREEN, (margin_x - 8, y - 2, left_w, ui.font_size + 6))
                ui.draw_text(f"> {label[:30]}", margin_x, y, GREEN)
            else:
                ui.draw_text(f"  {label[:30]}", margin_x, y, GREEN if active_pane == 0 else DIM_GREEN)

        box_x = margin_x + left_w + 18
        box_y = int(margin_y + step_y * 3.5)
        box_w = W - box_x - margin_x
        box_h = int(step_y * 7.5)
        border_col = GREEN if active_pane == 1 else DARK_GREEN
        pygame.draw.rect(screen, border_col, (box_x, box_y, box_w, box_h), 2)
        ui.draw_text("TRACK LIST (TAB):" if is_en else "СПИСОК ТРЕКОВ (TAB):", box_x, box_y - ui.small_font_size - 6, GREEN if active_pane == 1 else DIM_GREEN, ui.small_font)

        if audio.playlist_tracks:
            line_h = ui.small_font_size + 8
            max_visible = max(1, (box_h - 12) // line_h)
            playing_idx = audio.get_active_track_index()

            if active_pane == 0 and playing_idx >= 0:
                right_selected = playing_idx

            if right_selected < right_scroll:
                right_scroll = right_selected
            elif right_selected >= right_scroll + max_visible:
                right_scroll = right_selected - max_visible + 1

            visible_slice = list(enumerate(audio.playlist_tracks))[right_scroll:right_scroll + max_visible]
            for row_i, (t_idx, (t_name, _)) in enumerate(visible_slice):
                ty = box_y + 6 + row_i * line_h
                prefix = "*" if t_idx == playing_idx else " "
                text_line = f"{prefix}{t_idx + 1:02d}. {t_name}"[:36]
                if active_pane == 1 and t_idx == right_selected:
                    pygame.draw.rect(screen, DARK_GREEN, (box_x + 4, ty - 1, box_w - 8, ui.small_font_size + 4))
                    ui.draw_text(f">{text_line}", box_x + 8, ty, GREEN, ui.small_font)
                else:
                    col = GREEN if t_idx == playing_idx else DIM_GREEN
                    ui.draw_text(f" {text_line}", box_x + 8, ty, col, ui.small_font)
        else:
            ui.draw_text("PLAYLIST EMPTY" if is_en else "ПЛЕЙЛИСТ НЕ ЗАГРУЖЕН", box_x + 12, box_y + 12, DIM_GREEN, ui.small_font)

        prog_y = H - step_y * 5
        ui.draw_track_progress_bar(margin_x, prog_y, int(W * 0.55))
        ui.draw_radio_status_bar(margin_x, step_y)
        hint = "TAB: PANE | N/B: NEXT/PREV | -/+: VOL | ESC: BACK" if is_en else "TAB: ПАНЕЛЬ | N/B: СЛЕД/ПРЕД ТРЕК | Х/Ъ: ГРОМКОСТЬ | ESC: НАЗАД"
        ui.draw_text(hint, margin_x, H - step_y * 2, DARK_GREEN)
        ui.draw_scanlines()
        pygame.display.flip()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                emergency_exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F12:
                    emergency_exit()
                elif event.key == pygame.K_ESCAPE:
                    snd.key.play()
                    return
                elif event.key == pygame.K_TAB and audio.playlist_tracks:
                    snd.key.play()
                    active_pane = 1 - active_pane
                elif event.key == pygame.K_UP:
                    snd.key.play()
                    if active_pane == 0:
                        left_selected = (left_selected - 1) % len(left_options)
                    elif audio.playlist_tracks:
                        right_selected = (right_selected - 1) % len(audio.playlist_tracks)
                elif event.key == pygame.K_DOWN:
                    snd.key.play()
                    if active_pane == 0:
                        left_selected = (left_selected + 1) % len(left_options)
                    elif audio.playlist_tracks:
                        right_selected = (right_selected + 1) % len(audio.playlist_tracks)
                elif event.key == pygame.K_n:
                    snd.key.play()
                    audio.next_track()
                elif event.key == pygame.K_b:
                    snd.key.play()
                    audio.prev_track()
                elif is_vol_up(event.key):
                    audio.change_volume(10)
                    snd.key.play()
                elif is_vol_down(event.key):
                    audio.change_volume(-10)
                    snd.key.play()
                elif event.key == pygame.K_RETURN:
                    if active_pane == 1 and audio.playlist_tracks:
                        snd.enter.play()
                        audio.play_playlist_index(right_selected)
                    else:
                        name, target = left_options[left_selected]
                        if target == "BACK":
                            snd.key.play()
                            return
                        elif target == "STOP":
                            snd.enter.play()
                            audio.stop()
                        elif target == "NEXT":
                            snd.key.play()
                            audio.next_track()
                        elif target == "PREV":
                            snd.key.play()
                            audio.prev_track()
                        else:
                            snd.enter.play()
                            log_event(f"ФОНОТЕКА: {name}")
                            audio.play_source(name, target)
                            right_selected = 0
                            right_scroll = 0
        clock.tick(ui.hw["fps"])


def play_video_with_mask(ctx, filepath):
    ui = ctx["ui"]
    audio = ctx["audio"]
    snd = ctx["snd"]
    t = ctx["t"]
    log_event = ctx["log_event"]
    emergency_exit = ctx["emergency_exit"]
    if not audio.has_vlc:
        return
    audio.stop()
    log_event(f"ВИДЕО: {os.path.basename(filepath)}")
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")
    filename = os.path.basename(filepath)
    margin_x = int(W * 0.05)
    margin_y = int(H * 0.05)
    step_y = ui.font_size + 8
    vid_x = margin_x + 12
    vid_y = int(margin_y + step_y * 2.3)
    vid_w = W - vid_x * 2
    vid_h = int(H - vid_y - step_y * 3.2)
    vid_vlc = audio.vlc.Instance(ui.hw["vlc_flags"])
    v_player = vid_vlc.media_player_new()
    v_media = vid_vlc.media_new(filepath)
    v_player.set_media(v_media)
    v_player.audio_set_volume(audio.volume)
    hwnd = pygame.display.get_wm_info().get("window")
    if hwnd:
        v_player.set_hwnd(hwnd)
    v_player.play()
    time.sleep(0.15)
    is_paused = False
    clock = pygame.time.Clock()
    while True:
        state = v_player.get_state()
        if state in (audio.vlc.State.Ended, audio.vlc.State.Error):
            break
        screen.fill(BG_COLOR, (0, 0, W, vid_y - 4))
        screen.fill(BG_COLOR, (0, vid_y + vid_h + 4, W, H - (vid_y + vid_h + 4)))
        screen.fill(BG_COLOR, (0, vid_y - 4, vid_x - 4, vid_h + 8))
        screen.fill(BG_COLOR, (vid_x + vid_w + 4, vid_y - 4, W - (vid_x + vid_w + 4), vid_h + 8))
        ui.draw_text(f"VIDEO MONITOR // {filename[:42]}", margin_x, margin_y)
        ui.draw_clock_widget(margin_x, margin_y)
        ui.draw_text("=" * 58, margin_x, margin_y + step_y * 1.5, DARK_GREEN)
        pygame.draw.rect(screen, GREEN, (vid_x - 4, vid_y - 4, vid_w + 8, vid_h + 8), 2)
        cur_ms = v_player.get_time()
        tot_ms = v_player.get_length()
        bar_y = vid_y + vid_h + 14
        bar_w = int(W * 0.62)
        pygame.draw.rect(screen, DARK_GREEN, (margin_x, bar_y, bar_w, 14), 1)
        vol_word = "VOL" if is_en else "ГРОМКОСТЬ"
        if tot_ms and tot_ms > 0 and cur_ms >= 0:
            fill_w = int((bar_w - 4) * max(0.0, min(1.0, cur_ms / float(tot_ms))))
            if fill_w > 0:
                pygame.draw.rect(screen, GREEN, (margin_x + 2, bar_y + 2, fill_w, 10))
            t_label = f"{format_ms(cur_ms)} / {format_ms(tot_ms)}  |  {vol_word}: {audio.volume}%"
        else:
            t_label = f"{'BUFFERING...' if is_en else 'ЗАГРУЗКА КАДРА...'}  |  {vol_word}: {audio.volume}%"
        ui.draw_text(t_label, margin_x + bar_w + 14, bar_y - 2, DIM_GREEN, ui.small_font)
        st_txt = ("[PAUSED] " if is_en else "[ПАУЗА] ") if is_paused else ""
        hint = (
            f"{st_txt}SPACE: PAUSE | ARROWS: +/-10S | -/+: VOL | ESC: EXIT"
            if is_en
            else f"{st_txt}ПРОБЕЛ: ПАУЗА | СТРЕЛКИ: +/-10 СЕК | Х/Ъ: ГРОМКОСТЬ | ESC: ВЫХОД"
        )
        ui.draw_text(hint, margin_x, H - step_y * 1.4, DARK_GREEN, ui.small_font)
        pygame.display.flip()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                v_player.stop()
                emergency_exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F12:
                    v_player.stop()
                    emergency_exit()
                elif event.key == pygame.K_ESCAPE:
                    snd.key.play()
                    v_player.stop()
                    return
                elif event.key == pygame.K_SPACE:
                    v_player.pause()
                    is_paused = not is_paused
                elif event.key == pygame.K_RIGHT:
                    v_player.set_time(max(0, v_player.get_time() + 10000))
                elif event.key == pygame.K_LEFT:
                    v_player.set_time(max(0, v_player.get_time() - 10000))
                elif is_vol_up(event.key):
                    audio.change_volume(10)
                    v_player.audio_set_volume(audio.volume)
                elif is_vol_down(event.key):
                    audio.change_volume(-10)
                    v_player.audio_set_volume(audio.volume)
        clock.tick(25)
    v_player.stop()
def render_virtual_cctv(ctx, cam_id, ch_name, cur_idx, total_ch):
    from modules.shelter import VAULT
    VAULT.step(ctx, background=True)

    ui = ctx["ui"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (ctx["t"].lang_code == "en")
    AMBER, RED = (255, 195, 45), (255, 70, 60)

    mx = int(W * 0.05)
    my = int(H * 0.06)
    now = time.time()
    alert_room = VAULT.get_active_alert_room()

    for _ in range(18):
        ny = random.randint(0, H)
        nx = random.randint(0, W - 80)
        nw = random.randint(15, 90)
        pygame.draw.line(screen, DARK_GREEN, (nx, ny), (nx + nw, ny), 1)

    b_len = 28
    pad = int(W * 0.04)
    for cx, cy, dx, dy in (
        (pad, pad, 1, 1),
        (W - pad, pad, -1, 1),
        (pad, H - pad, 1, -1),
        (W - pad, H - pad, -1, -1),
    ):
        pygame.draw.line(screen, DIM_GREEN, (cx, cy), (cx + b_len * dx, cy), 2)
        pygame.draw.line(screen, DIM_GREEN, (cx, cy), (cx, cy + b_len * dy), 2)

    if cam_id == "VIRTUAL_CAM_1":
        pan = math.sin(now * 0.45) * (W * 0.14)
        angle_deg = int(math.sin(now * 0.45) * 28)
        horizon_y = int(H * 0.56)
        pygame.draw.line(screen, DIM_GREEN, (pad, horizon_y), (W - pad, horizon_y), 2)

        is_night = not (7 <= datetime.datetime.now().hour < 21)
        sky_x = int(W * 0.72 + pan * 0.5)
        sky_y = int(H * 0.24)
        if is_night:
            for s_i in range(14):
                sx = int((s_i * 131 + pan * 0.3) % (W - pad * 2)) + pad
                sy = int(pad + 20 + (s_i * 37) % max(40, horizon_y - pad - 50))
                if int(now * 2 + s_i) % 5 != 0:
                    screen.fill(GREEN, (sx, sy, 2, 2))
            pygame.draw.circle(screen, GREEN, (sky_x, sky_y), 18, 2)
            pygame.draw.circle(screen, BG_COLOR, (sky_x + 7, sky_y - 4), 15)
            mode_str = "NIGHT VISION (IR)"
        else:
            pygame.draw.circle(screen, AMBER, (sky_x, sky_y), 20, 2)
            for r_i in range(8):
                ang = r_i * (math.pi / 4.0) + now * 0.2
                pygame.draw.line(
                    screen, DIM_GREEN,
                    (int(sky_x + math.cos(ang) * 24), int(sky_y + math.sin(ang) * 24)),
                    (int(sky_x + math.cos(ang) * 32), int(sky_y + math.sin(ang) * 32)), 1
                )
            mode_str = "DAYLIGHT"

        ruins = [(-320, 95, 70), (-160, 130, 55), (40, 80, 90), (220, 145, 60), (410, 105, 80)]
        for rx_off, rw, rh in ruins:
            rx = int(W // 2 + rx_off + pan)
            if pad < rx < W - pad - rw:
                pygame.draw.rect(screen, DARK_GREEN, (rx, horizon_y - rh, rw, rh))
                pygame.draw.rect(screen, GREEN if is_night else DIM_GREEN, (rx, horizon_y - rh, rw, rh), 1)

        fence_y = int(H * 0.74)
        pygame.draw.line(screen, GREEN, (pad, fence_y), (W - pad, fence_y), 1)
        for fx in range(pad + 20, W - pad, 90):
            fx_p = int(fx + pan * 1.4)
            if pad < fx_p < W - pad:
                pygame.draw.line(screen, DIM_GREEN, (fx_p, fence_y - 35), (fx_p, fence_y + 25), 2)

        for i in range(22):
            px = int((i * 97 + now * 28 + pan) % (W - pad * 2)) + pad
            py = int((i * 53 + now * 36) % (H - pad * 2)) + pad
            screen.fill(DIM_GREEN, (px, py, 2, 2))

        rad_val = 0.84 if (alert_room and "РАДИАЦ" in alert_room.alert) else 0.14 + abs(math.sin(now * 0.7)) * 0.05
        tele = f"MODE: {mode_str}  |  PAN: {angle_deg:+03d} DEG  |  RAD: {rad_val:.2f} mSv/h"
        ui.draw_text(tele, mx, H - int(H * 0.13), AMBER if rad_val > 0.5 else DIM_GREEN, ui.small_font)

    elif cam_id == "VIRTUAL_CAM_2":
        cx, cy = W // 2, int(H * 0.52)
        door_r = min(W, H) // 4
        pygame.draw.rect(screen, DARK_GREEN, (cx - door_r - 40, cy - door_r - 20, (door_r + 40) * 2, door_r * 2 + 30), 2)
        pygame.draw.circle(screen, DARK_GREEN, (cx, cy), door_r)
        pygame.draw.circle(screen, GREEN, (cx, cy), door_r, 3)
        pygame.draw.circle(screen, DIM_GREEN, (cx, cy), int(door_r * 0.72), 2)

        jitter = random.uniform(-0.03, 0.03) if alert_room else 0.0
        for a_i in range(12):
            ang = (a_i * math.pi / 6.0) + jitter
            x1 = int(cx + math.cos(ang) * (door_r * 0.72))
            y1 = int(cy + math.sin(ang) * (door_r * 0.72))
            x2 = int(cx + math.cos(ang) * (door_r * 0.96))
            y2 = int(cy + math.sin(ang) * (door_r * 0.96))
            pygame.draw.line(screen, GREEN, (x1, y1), (x2, y2), 4)

        ui.draw_text("SECTOR 00", cx - ui.small_font.size("SECTOR 00")[0] // 2, cy - 10, GREEN, ui.small_font)
        lamp_col = (RED if int(now * 4) % 2 == 0 else AMBER) if alert_room else GREEN
        pygame.draw.circle(screen, lamp_col, (cx, cy - door_r - 36), 8)
        lock_txt = "LOCKDOWN // ALERT ACTIVE!" if alert_room else "SEALED // PRESSURE: 101.3 kPa"
        ui.draw_text(lock_txt, mx, H - int(H * 0.13), RED if alert_room else DIM_GREEN, ui.small_font)

    else:
        cx, cy = W // 2, int(H * 0.50)
        r_outer = min(W, H) // 5
        pwr_ratio = max(0.05, VAULT.power / 100.0)
        spin = now * (6.5 * pwr_ratio)

        pygame.draw.line(screen, DIM_GREEN, (pad + 20, cy), (cx - r_outer, cy), 4)
        pygame.draw.line(screen, DIM_GREEN, (cx + r_outer, cy), (W - pad - 20, cy), 4)
        pygame.draw.circle(screen, DARK_GREEN, (cx, cy), r_outer)
        pygame.draw.circle(screen, GREEN if VAULT.power > 30 else RED, (cx, cy), r_outer, 3)

        for b_i in range(6):
            ang = spin + b_i * (math.pi / 3.0)
            bx = int(cx + math.cos(ang) * (r_outer - 10))
            by = int(cy + math.sin(ang) * (r_outer - 10))
            pygame.draw.line(screen, GREEN, (cx, cy), (bx, by), 3)

        pulse_x = int(pad + 20 + ((now * 260 * pwr_ratio) % max(40, W - pad * 2 - 40)))
        pygame.draw.circle(screen, AMBER if VAULT.power < 35 else GREEN, (pulse_x, cy), 5)

        tele = f"REACTOR OUTPUT: {int(VAULT.power)}%  |  DWELLERS: {VAULT.total_dwellers}  |  STATUS: {'CRITICAL' if VAULT.power < 30 else 'NOMINAL'}"
        ui.draw_text(tele, mx, H - int(H * 0.13), RED if VAULT.power < 30 else DIM_GREEN, ui.small_font)

    ch_word = "CHANNEL" if is_en else "КАНАЛ"
    ui.draw_text(f"{ch_word} [{cur_idx + 1}/{total_ch}]: {ch_name[:38]}", mx, my, GREEN, ui.small_font)
    if int(now * 2) % 2 == 0:
        pygame.draw.circle(screen, RED, (mx + 8, my + ui.small_font_size + 14), 5)
    ui.draw_text("REC // LIVE FEED", mx + 20, my + ui.small_font_size + 6, RED if alert_room else DIM_GREEN, ui.small_font)
    ui.draw_clock_widget(mx, my)
def play_tv_fullscreen(ctx, channels, start_idx):
    ui = ctx["ui"]
    audio = ctx["audio"]
    snd = ctx["snd"]
    t = ctx["t"]
    log_event = ctx["log_event"]
    emergency_exit = ctx["emergency_exit"]
    if not channels:
        return

    audio.stop()
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")

    cur_idx = start_idx % len(channels)
    last_switch_time = 0.0

    VID_W, VID_H = ui.hw["tv_size"]
    PITCH = VID_W * 4
    frame_buf = ctypes.create_string_buffer(PITCH * VID_H)
    frame_ptr = ctypes.cast(frame_buf, ctypes.c_void_p)
    frame_ready = [False]

    tv_vlc = None
    t_player = None
    if audio.has_vlc:
        LockCB = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))
        UnlockCB = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))
        DisplayCB = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p)

        def _lock(opaque, planes):
            planes[0] = frame_ptr
            return None

        def _unlock(opaque, picture, planes):
            frame_ready[0] = True

        def _display(opaque, picture):
            pass

        cb_lock = LockCB(_lock)
        cb_unlock = UnlockCB(_unlock)
        cb_display = DisplayCB(_display)

        flags = list(ui.hw["vlc_flags"]) + ["--http-user-agent=Mozilla/5.0"]
        tv_vlc = audio.vlc.Instance(flags)
        t_player = tv_vlc.media_player_new()
        t_player.video_set_callbacks(cb_lock, cb_unlock, cb_display, None)
        t_player.video_set_format("RV32", VID_W, VID_H, PITCH)
        t_player.audio_set_volume(audio.volume)

    def tune_channel(idx):
        ch_name, ch_url = channels[idx]
        log_event(f"ТВ / КАМЕРА: {ch_name}")
        frame_ready[0] = False
        if t_player:
            t_player.stop()
        if not ch_url.startswith("VIRTUAL_CAM_") and tv_vlc and t_player:
            media = tv_vlc.media_new(ch_url)
            t_player.set_media(media)
            t_player.play()
        return ch_name, ch_url, time.time()

    ch_name, ch_url, tune_started = tune_channel(cur_idx)
    clock = pygame.time.Clock()

    while True:
        is_virtual = ch_url.startswith("VIRTUAL_CAM_")
        is_broken = False

        if not is_virtual:
            if not t_player:
                is_broken = True
            else:
                state = t_player.get_state()
                is_local_file = os.path.isfile(ch_url)
                if state == audio.vlc.State.Ended and is_local_file:
                    _, _, tune_started = tune_channel(cur_idx)
                    state = t_player.get_state()
                is_broken = (state == audio.vlc.State.Error) or (
                    state not in (audio.vlc.State.Playing, audio.vlc.State.Paused) and (time.time() - tune_started > 7.0)
                )
                if is_broken and state != audio.vlc.State.Stopped:
                    t_player.stop()
                    frame_ready[0] = False

        screen.fill(BG_COLOR)
        margin_x = int(W * 0.05)
        margin_y = int(H * 0.06)
        step_y = ui.font_size + 8
        ch_word = "CHANNEL" if is_en else "КАНАЛ"

        if is_virtual:
            render_virtual_cctv(ctx, ch_url, ch_name, cur_idx, len(channels))
        elif frame_ready[0] and not is_broken:
            raw_surf = pygame.image.frombuffer(frame_buf, (VID_W, VID_H), "BGRA")
            video_surf = pygame.transform.scale(raw_surf, (W, H))
            screen.blit(video_surf, (0, 0))
            ui.draw_text(f"{ch_word} [{cur_idx + 1}/{len(channels)}]: {ch_name[:48]}", margin_x, margin_y, GREEN, ui.small_font)
            ui.draw_clock_widget(margin_x, margin_y)
        else:
            for _ in range(16):
                y = random.randint(0, H)
                h = random.randint(1, 5)
                c = random.choice((DIM_GREEN, DARK_GREEN, GREEN))
                pygame.draw.rect(screen, c, (random.randint(0, 60), y, W - random.randint(0, 120), h))
            ui.draw_text(f"{ch_word} [{cur_idx + 1}/{len(channels)}]: {ch_name[:42]}", margin_x, margin_y)
            ui.draw_clock_widget(margin_x, margin_y)
            if is_en:
                msg = "NO SIGNAL // CAMERA OFFLINE" if is_broken else "TUNING FREQUENCY... SEARCHING SIGNAL..."
            else:
                msg = "НЕТ СИГНАЛА // КАМЕРА НЕ ОТВЕЧАЕТ" if is_broken else "НАСТРОЙКА ЧАСТОТЫ... ПОИСК СИГНАЛА..."
            ui.draw_text(msg, margin_x, H // 2, GREEN)

        hint = (
            "UP/DOWN: CHANNELS | SPACE: PAUSE | -/+: VOL | ESC: MENU"
            if is_en
            else "СТРЕЛКИ ВВЕРХ/ВНИЗ: КАНАЛЫ | ПРОБЕЛ: ПАУЗА | Х/Ъ: ГРОМКОСТЬ | ESC: В МЕНЮ"
        )
        ui.draw_text(hint, margin_x, H - step_y * 1.6, DARK_GREEN, ui.small_font)
        ui.draw_scanlines()
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                if t_player:
                    t_player.stop()
                emergency_exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F12:
                    if t_player:
                        t_player.stop()
                    emergency_exit()
                elif event.key == pygame.K_ESCAPE:
                    snd.key.play()
                    if t_player:
                        t_player.stop()
                    pygame.event.clear()
                    return
                elif event.key in (pygame.K_DOWN, pygame.K_PAGEDOWN):
                    if getattr(event, "repeat", False) or (time.time() - last_switch_time < 0.35):
                        continue
                    last_switch_time = time.time()
                    snd.radio_tune.play()
                    cur_idx = (cur_idx + 1) % len(channels)
                    ch_name, ch_url, tune_started = tune_channel(cur_idx)
                elif event.key in (pygame.K_UP, pygame.K_PAGEUP):
                    if getattr(event, "repeat", False) or (time.time() - last_switch_time < 0.35):
                        continue
                    last_switch_time = time.time()
                    snd.radio_tune.play()
                    cur_idx = (cur_idx - 1) % len(channels)
                    ch_name, ch_url, tune_started = tune_channel(cur_idx)
                elif event.key == pygame.K_SPACE and not getattr(event, "repeat", False):
                    if t_player and not is_virtual:
                        t_player.pause()
                elif is_vol_up(event.key):
                    audio.change_volume(10)
                    if t_player:
                        t_player.audio_set_volume(audio.volume)
                elif is_vol_down(event.key):
                    audio.change_volume(-10)
                    if t_player:
                        t_player.audio_set_volume(audio.volume)
        clock.tick(25)
def tv_menu(ctx):
    ui = ctx["ui"]
    audio = ctx["audio"]
    snd = ctx["snd"]
    t = ctx["t"]
    emergency_exit = ctx["emergency_exit"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")

    selected = 0
    scroll = 0
    clock = pygame.time.Clock()

    while True:
        channels = load_tv_list(is_en)
        options = channels + [(t("back"), "BACK")]
        if selected >= len(options):
            selected = 0

        screen.fill(BG_COLOR)
        margin_x = int(W * 0.06)
        margin_y = int(H * 0.08)
        step_y = ui.font_size + 10

        ui.draw_text(f"{t.branding['corp_name']} CCTV // {'TELEVISION' if is_en else 'КАМЕРЫ И ТВ'}", margin_x, margin_y)
        ui.draw_text("SELECT CHANNEL:" if is_en else "ВЫБЕРИТЕ КАНАЛ ДЛЯ ПОДКЛЮЧЕНИЯ:", margin_x, margin_y + step_y, DIM_GREEN)
        ui.draw_clock_widget(margin_x, margin_y)
        ui.draw_text("=" * 56, margin_x, margin_y + step_y * 2, DARK_GREEN)

        list_top = int(margin_y + step_y * 3.5)
        list_bottom = int(H - step_y * 4.5)
        max_rows = max(1, (list_bottom - list_top) // step_y)

        if selected < scroll:
            scroll = selected
        elif selected >= scroll + max_rows:
            scroll = selected - max_rows + 1

        visible = options[scroll:scroll + max_rows]
        for row_i, (label, _) in enumerate(visible):
            real_i = scroll + row_i
            y = list_top + row_i * step_y
            if real_i == selected:
                pygame.draw.rect(screen, DARK_GREEN, (margin_x - 8, y - 2, int(W * 0.88), ui.font_size + 6))
                ui.draw_text(f"> {label[:52]}", margin_x, y, GREEN)
            else:
                ui.draw_text(f"  {label[:52]}", margin_x, y, GREEN)

        ui.draw_radio_status_bar(margin_x, step_y)
        hint = "ENTER: WATCH | ON AIR: UP/DOWN - CHANNELS, -/+ - VOL, ESC - BACK" if is_en else "ENTER: ЭФИР | В ЭФИРЕ: СТРЕЛКИ ВВЕРХ/ВНИЗ - КАНАЛЫ, Х/Ъ - ЗВУК, ESC - МЕНЮ"
        ui.draw_text(hint, margin_x, H - step_y * 2, DARK_GREEN, ui.small_font)
        ui.draw_scanlines()
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                emergency_exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F12:
                    emergency_exit()
                elif event.key == pygame.K_ESCAPE:
                    snd.key.play()
                    return
                elif event.key == pygame.K_UP:
                    snd.key.play()
                    selected = (selected - 1) % len(options)
                elif event.key == pygame.K_DOWN:
                    snd.key.play()
                    selected = (selected + 1) % len(options)
                elif is_vol_up(event.key):
                    audio.change_volume(10)
                    snd.key.play()
                elif is_vol_down(event.key):
                    audio.change_volume(-10)
                    snd.key.play()
                elif event.key == pygame.K_RETURN:
                    _, target = options[selected]
                    if target == "BACK":
                        snd.key.play()
                        return
                    else:
                        snd.radio_tune.play()
                        play_tv_fullscreen(ctx, channels, selected)
        clock.tick(ui.hw["fps"])
