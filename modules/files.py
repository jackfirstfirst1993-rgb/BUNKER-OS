import os
import shutil
import string
import textwrap
import subprocess
import pygame
from core.ui import GREEN, DIM_GREEN, DARK_GREEN, BG_COLOR, is_vol_up, is_vol_down
from core.system import BASE_DIR, LOGS_DIR
from modules.media import play_video_with_mask


def format_file_size(size_bytes, is_en=False):
    units = ("B", "KB", "MB", "GB") if is_en else ("Б", "КБ", "МБ", "ГБ")
    if size_bytes < 1024:
        return f"{size_bytes} {units[0]}"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.0f} {units[1]}"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} {units[2]}"
    return f"{size_bytes / (1024 * 1024 * 1024):.2f} {units[3]}"


def get_parent_dir_or_root(cur_p):
    if not cur_p:
        return ""
    norm = cur_p.rstrip("\\")
    if len(norm) <= 2 and norm.endswith(":"):
        return ""
    parent = os.path.dirname(norm)
    if len(parent) == 2 and parent.endswith(":"):
        parent += "\\"
    return parent


def get_available_drives(is_en=False):
    drives = []
    tag = "<DRIVE>" if is_en else "<ДИСК>"
    prefix = "DRIVE" if is_en else "ДИСК"
    for letter in string.ascii_uppercase:
        drive_path = f"{letter}:\\"
        if os.path.exists(drive_path):
            drives.append((f"[{prefix} {letter}:]", tag, drive_path, "DIR"))
    return drives


def list_directory_entries(path, is_en=False):
    if not path:
        return get_available_drives(is_en)
    up_target = get_parent_dir_or_root(path)
    entries = [("..", "<UP>" if is_en else "<ВВЕРХ>", up_target, "UP")]
    try:
        items = os.listdir(path)
    except Exception:
        return entries + [("<ACCESS DENIED>" if is_en else "<НЕТ ДОСТУПА>", "", path, "ERR")]

    dirs, files = [], []
    dir_tag = "<DIR>" if is_en else "<ПАПКА>"
    for name in sorted(items, key=lambda s: s.lower()):
        full = os.path.join(path, name)
        if os.path.isdir(full):
            dirs.append((f"[{name}]", dir_tag, full, "DIR"))
        else:
            try:
                sz_str = format_file_size(os.path.getsize(full), is_en)
            except Exception:
                sz_str = "?"
            files.append((name, sz_str, full, "FILE"))
    return entries + dirs + files


def read_text_file_screen(ctx, filepath, newest_first=False):
    ui = ctx["ui"]
    audio = ctx["audio"]
    snd = ctx["snd"]
    t = ctx["t"]
    emergency_exit = ctx["emergency_exit"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")

    filename = os.path.basename(filepath)
    raw_lines = []
    for enc in ("utf-8", "cp1251", "utf-8-sig", "cp866"):
        try:
            with open(filepath, "r", encoding=enc) as f:
                raw_lines = f.read().splitlines()
            break
        except Exception:
            raw_lines = ["ENCODING READ ERROR." if is_en else "ОШИБКА ЧТЕНИЯ КОДИРОВКИ ФАЙЛА."]

    if newest_first:
        raw_lines = list(reversed(raw_lines))

    char_w = max(8, int(ui.font_size * 0.62))
    max_chars = max(20, int((W * 0.86) // char_w))
    wrapped_lines = []
    for line in raw_lines:
        if not line.strip():
            wrapped_lines.append("")
        else:
            wrapped_lines.extend(textwrap.wrap(line, width=max_chars))

    scroll = 0
    clock = pygame.time.Clock()
    while True:
        screen.fill(BG_COLOR)
        margin_x = int(W * 0.06)
        margin_y = int(H * 0.08)
        step_y = ui.font_size + 10

        hdr = "ARCHIVE // " if is_en else "АРХИВ ЗАПИСЕЙ // "
        ui.draw_text(f"{hdr}{filename}", margin_x, margin_y)
        ui.draw_clock_widget(margin_x, margin_y)
        ui.draw_text("=" * 56, margin_x, margin_y + step_y * 1.6, DARK_GREEN)

        text_top = int(margin_y + step_y * 2.4)
        text_bottom = int(H - step_y * 2.6)
        line_h = ui.font_size + 8
        max_lines = max(1, (text_bottom - text_top) // line_h)

        visible = wrapped_lines[scroll:scroll + max_lines]
        for idx, text_line in enumerate(visible):
            ui.draw_text(text_line, margin_x, text_top + idx * line_h, GREEN)

        total_l = max(1, len(wrapped_lines))
        pct = min(100, int(((scroll + max_lines) / float(total_l)) * 100))
        hint = f"ARROWS / PGUP / PGDN: SCROLL ({pct}%)  |  ESC: BACK" if is_en else f"СТРЕЛКИ / PGUP / PGDN: ПРОКРУТКА ({pct}%)  |  ESC: НАЗАД"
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
                elif is_vol_up(event.key):
                    audio.change_volume(10)
                    snd.key.play()
                elif is_vol_down(event.key):
                    audio.change_volume(-10)
                    snd.key.play()
                elif event.key == pygame.K_DOWN and scroll + max_lines < len(wrapped_lines):
                    snd.key.play()
                    scroll += 1
                elif event.key == pygame.K_UP and scroll > 0:
                    snd.key.play()
                    scroll -= 1
                elif event.key == pygame.K_PAGEDOWN:
                    snd.key.play()
                    scroll = min(max(0, len(wrapped_lines) - max_lines), scroll + max_lines)
                elif event.key == pygame.K_PAGEUP:
                    snd.key.play()
                    scroll = max(0, scroll - max_lines)
        clock.tick(ui.hw["fps"])


def view_image_screen(ctx, filepath):
    ui = ctx["ui"]
    snd = ctx["snd"]
    t = ctx["t"]
    emergency_exit = ctx["emergency_exit"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")

    folder = os.path.dirname(filepath)
    img_exts = (".jpg", ".jpeg", ".png", ".bmp", ".gif")
    images = [
        os.path.join(folder, f)
        for f in sorted(os.listdir(folder), key=lambda s: s.lower())
        if f.lower().endswith(img_exts)
    ] or [filepath]
    idx = images.index(filepath) if filepath in images else 0

    def load_scaled(path):
        try:
            raw = pygame.image.load(path)
            iw, ih = raw.get_size()
            max_w, max_h = int(W * 0.86), int(H * 0.72)
            scale = min(max_w / float(iw), max_h / float(ih), 1.0)
            new_size = (max(1, int(iw * scale)), max(1, int(ih * scale)))
            return pygame.transform.smoothscale(raw, new_size), f"{iw}x{ih}"
        except Exception:
            return None, "ERROR"

    cur_surf, res_str = load_scaled(images[idx])
    clock = pygame.time.Clock()

    while True:
        screen.fill(BG_COLOR)
        margin_x = int(W * 0.05)
        margin_y = int(H * 0.06)
        step_y = ui.font_size + 8
        cur_name = os.path.basename(images[idx])

        ui.draw_text(f"PHOTO VIEWER // {cur_name[:34]} ({res_str})", margin_x, margin_y)
        ui.draw_clock_widget(margin_x, margin_y)
        ui.draw_text("=" * 58, margin_x, margin_y + step_y * 1.5, DARK_GREEN)

        box_x = margin_x
        box_y = int(margin_y + step_y * 2.3)
        box_w = W - margin_x * 2
        box_h = int(H - box_y - step_y * 2.5)
        pygame.draw.rect(screen, DARK_GREEN, (box_x, box_y, box_w, box_h), 2)

        if cur_surf:
            ix = box_x + (box_w - cur_surf.get_width()) // 2
            iy = box_y + (box_h - cur_surf.get_height()) // 2
            screen.blit(cur_surf, (ix, iy))
        else:
            ui.draw_text("IMAGE DECODE FAILED" if is_en else "НЕ УДАЛОСЬ ДЕКОДИРОВАТЬ ИЗОБРАЖЕНИЕ", box_x + 20, box_y + 20, GREEN)

        hint = f"LEFT/RIGHT: BROWSE ({idx + 1}/{len(images)})  |  ESC: CLOSE" if is_en else f"СТРЕЛКИ ВЛЕВО/ВПРАВО: ЛИСТАТЬ ({idx + 1}/{len(images)})  |  ESC: ЗАКРЫТЬ"
        ui.draw_text(hint, margin_x, H - step_y * 1.6, DARK_GREEN, ui.small_font)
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
                elif event.key == pygame.K_RIGHT and len(images) > 1:
                    snd.key.play()
                    idx = (idx + 1) % len(images)
                    cur_surf, res_str = load_scaled(images[idx])
                elif event.key == pygame.K_LEFT and len(images) > 1:
                    snd.key.play()
                    idx = (idx - 1) % len(images)
                    cur_surf, res_str = load_scaled(images[idx])
        clock.tick(ui.hw["fps"])


def _is_path_allowed(abs_path, cfg):
    p = os.path.normcase(os.path.abspath(abs_path))
    allowed = [BASE_DIR] + list(cfg.get("safe_exec_dirs", []))
    for d in allowed:
        base = os.path.normcase(os.path.abspath(d))
        if p == base or p.startswith(base + os.sep):
            return True
    return False


def open_file_in_terminal(ctx, filepath):
    audio = ctx["audio"]
    snd = ctx["snd"]
    cfg = ctx["cfg"]
    log_event = ctx["log_event"]
    is_en = (ctx["t"].lang_code == "en")

    ext = os.path.splitext(filepath)[1].lower()
    text_exts = (".txt", ".log", ".cfg", ".md", ".json", ".xml", ".csv")
    audio_exts = (".mp3", ".ogg", ".wav", ".flac", ".aac", ".m4a", ".m3u")
    video_exts = (".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm")
    image_exts = (".jpg", ".jpeg", ".png", ".bmp", ".gif")

    if ext in text_exts:
        read_text_file_screen(ctx, filepath)
        return ""
    elif ext in audio_exts:
        audio.play_source(os.path.basename(filepath), filepath)
        return f"{'PLAYING' if is_en else 'ЗАПУЩЕНО АУДИО'}: {os.path.basename(filepath)}"
    elif ext in video_exts:
        play_video_with_mask(ctx, filepath)
        return ""
    elif ext in image_exts:
        view_image_screen(ctx, filepath)
        return ""
    elif ext == ".exe":
        if not _is_path_allowed(filepath, cfg):
            snd.error.play()
            return "BLOCKED: .EXE ALLOWED ONLY IN GAMES/TERMINAL DIRS!" if is_en else "БЛОКИРОВКА: ЗАПУСК .EXE РАЗРЕШЁН ТОЛЬКО ИЗ ПАПОК ИГР!"
        try:
            log_event(f"ЗАПУСК EXE: {filepath}")
            exe_dir = os.path.dirname(filepath)
            parent_dir = os.path.dirname(exe_dir)
            if os.path.isfile(os.path.join(exe_dir, "fsgame.ltx")):
                work_dir = exe_dir
            elif os.path.isfile(os.path.join(parent_dir, "fsgame.ltx")):
                work_dir = parent_dir
            else:
                work_dir = exe_dir
            subprocess.Popen(filepath, cwd=work_dir)
            return f"{'LAUNCHED' if is_en else 'ЗАПУЩЕНА ПРОГРАММА'}: {os.path.basename(filepath)}"
        except Exception as err:
            snd.error.play()
            return f"EXEC ERROR: {type(err).__name__}"
    else:
        snd.error.play()
        return f"{'UNSUPPORTED FORMAT' if is_en else 'НЕИЗВЕСТНЫЙ ФОРМАТ'} ({ext or 'FILE'})"


def files_menu(ctx):
    ui = ctx["ui"]
    snd = ctx["snd"]
    t = ctx["t"]
    log_event = ctx["log_event"]
    emergency_exit = ctx["emergency_exit"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")

    # Левая панель стартует сразу в корне portable-папки, правая — в "Мой компьютер"
    panes_path = [BASE_DIR, ""]
    panes_sel = [0, 0]
    panes_scroll = [0, 0]
    active_pane = 0
    status_note = ""
    fm_font_size = max(14, int(ui.font_size * 0.78))
    fm_font = pygame.font.SysFont("fixedsys, terminal, consolas, courier new", fm_font_size, bold=True)
    clock = pygame.time.Clock()

    while True:
        screen.fill(BG_COLOR)
        margin_x = int(W * 0.05)
        margin_y = int(H * 0.07)
        step_y = ui.font_size + 10

        ui.draw_text(f"{t.branding['corp_name']} COMMANDER // {'MY COMPUTER' if is_en else 'МОЙ КОМПЬЮТЕР'}", margin_x, margin_y)
        ui.draw_clock_widget(margin_x, margin_y)
        ui.draw_text("=" * 58, margin_x, margin_y + step_y * 1.5, DARK_GREEN)

        gap = 18
        pane_w = (W - margin_x * 2 - gap) // 2
        pane_y = int(margin_y + step_y * 2.5)
        pane_h = int(H - pane_y - step_y * 5.2)
        line_h = fm_font_size + 8
        max_rows = max(1, (pane_h - 14) // line_h)

        for p_idx in (0, 1):
            px = margin_x + p_idx * (pane_w + gap)
            is_act = (p_idx == active_pane)
            cur_p = panes_path[p_idx]
            default_root_title = "MY COMPUTER (DRIVES)" if is_en else "МОЙ КОМПЬЮТЕР (ДИСКИ)"
            title_p = cur_p if cur_p else default_root_title
            ui.draw_text(title_p[-34:], px, pane_y - fm_font_size - 6, GREEN if is_act else DIM_GREEN, fm_font)
            pygame.draw.rect(screen, GREEN if is_act else DARK_GREEN, (px, pane_y, pane_w, pane_h), 2)

            entries = list_directory_entries(cur_p, is_en)
            if panes_sel[p_idx] >= len(entries):
                panes_sel[p_idx] = max(0, len(entries) - 1)
            if panes_sel[p_idx] < panes_scroll[p_idx]:
                panes_scroll[p_idx] = panes_sel[p_idx]
            elif panes_sel[p_idx] >= panes_scroll[p_idx] + max_rows:
                panes_scroll[p_idx] = panes_sel[p_idx] - max_rows + 1

            vis = entries[panes_scroll[p_idx]:panes_scroll[p_idx] + max_rows]
            for r_i, (label, size_label, _, kind) in enumerate(vis):
                real_i = panes_scroll[p_idx] + r_i
                ry = pane_y + 8 + r_i * line_h
                sz_surf = fm_font.render(size_label, True, GREEN if (is_act and real_i == panes_sel[p_idx]) else DIM_GREEN)
                sz_x = px + pane_w - sz_surf.get_width() - 10
                max_name_chars = max(12, int((pane_w - sz_surf.get_width() - 32) // max(7, fm_font_size * 0.6)))
                disp_name = label[:max_name_chars]
                if is_act and real_i == panes_sel[p_idx]:
                    pygame.draw.rect(screen, DARK_GREEN, (px + 4, ry - 1, pane_w - 8, fm_font_size + 4))
                    ui.draw_text(f">{disp_name}", px + 8, ry, GREEN, fm_font)
                else:
                    col = GREEN if kind in ("DIR", "UP") else DIM_GREEN
                    ui.draw_text(f" {disp_name}", px + 8, ry, col, fm_font)
                screen.blit(sz_surf, (sz_x, ry))

        if status_note:
            ui.draw_text(status_note, margin_x, H - step_y * 4.8, GREEN, ui.small_font)
        ui.draw_radio_status_bar(margin_x, step_y)
        hint = "TAB: PANE | ENTER: OPEN | BACKSPACE: UP | F5: COPY | ESC: MENU" if is_en else "TAB: ПАНЕЛЬ | ENTER: ОТКРЫТЬ | BACKSPACE: ВВЕРХ | F5: КОПИЯ | ESC: МЕНЮ"
        ui.draw_text(hint, margin_x, H - step_y * 1.8, DARK_GREEN, ui.small_font)
        ui.draw_scanlines()
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                emergency_exit()
            if event.type == pygame.KEYDOWN:
                cur_entries = list_directory_entries(panes_path[active_pane], is_en)
                if event.key == pygame.K_F12:
                    emergency_exit()
                elif event.key == pygame.K_ESCAPE:
                    snd.key.play()
                    return
                elif event.key == pygame.K_TAB:
                    snd.key.play()
                    active_pane = 1 - active_pane
                elif event.key == pygame.K_UP and cur_entries:
                    snd.key.play()
                    panes_sel[active_pane] = (panes_sel[active_pane] - 1) % len(cur_entries)
                elif event.key == pygame.K_DOWN and cur_entries:
                    snd.key.play()
                    panes_sel[active_pane] = (panes_sel[active_pane] + 1) % len(cur_entries)
                elif event.key == pygame.K_BACKSPACE:
                    snd.key.play()
                    panes_path[active_pane] = get_parent_dir_or_root(panes_path[active_pane])
                    panes_sel[active_pane] = 0
                    panes_scroll[active_pane] = 0
                elif event.key == pygame.K_F5 and cur_entries:
                    other_pane = 1 - active_pane
                    dst_dir = panes_path[other_pane]
                    _, _, src_path, kind = cur_entries[panes_sel[active_pane]]
                    if kind == "FILE" and dst_dir and os.path.isdir(dst_dir):
                        try:
                            shutil.copy2(src_path, dst_dir)
                            snd.enter.play()
                            status_note = f"{'COPIED' if is_en else 'СКОПИРОВАНО'}: {os.path.basename(src_path)} -> {dst_dir}"
                            log_event(f"КОПИРОВАНИЕ: {status_note}")
                        except Exception as err:
                            snd.error.play()
                            status_note = f"COPY ERROR: {type(err).__name__}"
                    else:
                        snd.error.play()
                        status_note = "SELECT FILE & OPEN TARGET FOLDER IN OTHER PANE" if is_en else "ВЫБЕРИТЕ ФАЙЛ И ОТКРОЙТЕ ПАПКУ НАЗНАЧЕНИЯ В СОСЕДНЕЙ ПАНЕЛИ"
                elif event.key == pygame.K_RETURN and cur_entries:
                    _, _, target, kind = cur_entries[panes_sel[active_pane]]
                    if kind in ("DIR", "UP"):
                        snd.key.play()
                        panes_path[active_pane] = target
                        panes_sel[active_pane] = 0
                        panes_scroll[active_pane] = 0
                        status_note = ""
                    elif kind == "FILE":
                        snd.enter.play()
                        status_note = open_file_in_terminal(ctx, target)
        clock.tick(ui.hw["fps"])


def logs_menu(ctx):
    ui = ctx["ui"]
    snd = ctx["snd"]
    t = ctx["t"]
    emergency_exit = ctx["emergency_exit"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")

    os.makedirs(LOGS_DIR, exist_ok=True)
    if not any(fn.lower().endswith(".txt") for fn in os.listdir(LOGS_DIR)):
        sample_path = os.path.join(LOGS_DIR, "01_OVERSEER_LOG.txt" if is_en else "01_ЗАПИСЬ_СМОТРИТЕЛЯ.txt")
        with open(sample_path, "w", encoding="utf-8") as f:
            f.write(
                f"{t.branding['corp_name']} // LOG #001\n\n"
                "Terminal initialized in standard mode.\n"
                f"Drop any .txt files into: {LOGS_DIR}"
            )

    selected = 0
    scroll = 0
    clock = pygame.time.Clock()
    while True:
        txt_files = sorted([fn for fn in os.listdir(LOGS_DIR) if fn.lower().endswith((".txt", ".log"))])
        options = [(fn, os.path.join(LOGS_DIR, fn)) for fn in txt_files] + [(t("back"), "BACK")]
        if selected >= len(options):
            selected = 0

        screen.fill(BG_COLOR)
        margin_x = int(W * 0.06)
        margin_y = int(H * 0.08)
        step_y = ui.font_size + 10

        ui.draw_text("OVERSEER'S LOG // PERSONAL RECORDS" if is_en else "ЖУРНАЛ СМОТРИТЕЛЯ // ЛИЧНЫЕ ЗАПИСИ", margin_x, margin_y)
        ui.draw_text(f"{'DIR' if is_en else 'КАТАЛОГ'}: {LOGS_DIR}"[-56:], margin_x, margin_y + step_y, DIM_GREEN)
        ui.draw_clock_widget(margin_x, margin_y)
        ui.draw_text("=" * 56, margin_x, margin_y + step_y * 2, DARK_GREEN)

        list_top = int(margin_y + step_y * 3.8)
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
                ui.draw_text(f"> {label[:50]}", margin_x, y, GREEN)
            else:
                ui.draw_text(f"  {label[:50]}", margin_x, y, GREEN)

        ui.draw_radio_status_bar(margin_x, step_y)
        hint = "ENTER: READ | -/+: VOL | ESC: BACK" if is_en else "ENTER: ОТКРЫТЬ ЗАПИСЬ | Х/Ъ (+/-): ГРОМКОСТЬ | ESC: НАЗАД"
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
                    selected = (selected - 1) % len(options)
                elif event.key == pygame.K_DOWN:
                    snd.key.play()
                    selected = (selected + 1) % len(options)
                elif is_vol_up(event.key):
                    ctx["audio"].change_volume(10)
                    snd.key.play()
                elif is_vol_down(event.key):
                    ctx["audio"].change_volume(-10)
                    snd.key.play()
                elif event.key == pygame.K_RETURN:
                    _, target = options[selected]
                    if target == "BACK":
                        snd.key.play()
                        return
                    else:
                        snd.enter.play()
                        fname_low = os.path.basename(target).lower()
                        is_event_log = fname_low in ("event.log", "vault_events.log")
                        if fname_low == "vault_events.log":
                            from modules.shelter import VAULT
                            VAULT.unread_events = 0
                        read_text_file_screen(ctx, target, newest_first=is_event_log)

        clock.tick(ui.hw["fps"])