import os
import time
import ctypes
import textwrap
import datetime
import subprocess
import pygame
from core.ui import GREEN, DIM_GREEN, DARK_GREEN, BG_COLOR
from core.system import BASE_DIR, TOOLS_DIR

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False


def cmd_menu(ctx):
    ui = ctx["ui"]
    snd = ctx["snd"]
    t = ctx["t"]
    log_event = ctx["log_event"]
    emergency_exit = ctx["emergency_exit"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")

    cwd = BASE_DIR
    history = [
        f"{t.branding['corp_name']} COMMAND INTERPRETER v2.0",
        "ENTER COMMAND (E.G. dir, ipconfig, ver, cls) AND PRESS ENTER." if is_en else "ВВЕДИТЕ КОМАНДУ (НАПРИМЕР: dir, ipconfig, ver, cls) И НАЖМИТЕ ENTER.",
        "",
    ]
    typed = ""
    scroll_offset = 0
    clock = pygame.time.Clock()

    while True:
        screen.fill(BG_COLOR)
        margin_x = int(W * 0.05)
        margin_y = int(H * 0.07)
        step_y = ui.font_size + 8

        ui.draw_text(f"TERMINAL CMD // {cwd}"[-56:], margin_x, margin_y)
        ui.draw_clock_widget(margin_x, margin_y)
        ui.draw_text("=" * 58, margin_x, margin_y + step_y * 1.5, DARK_GREEN)

        out_top = int(margin_y + step_y * 2.3)
        out_bottom = int(H - step_y * 3.4)
        line_h = ui.small_font_size + 6
        max_lines = max(1, (out_bottom - out_top) // line_h)

        end_idx = max(0, len(history) - scroll_offset)
        start_idx = max(0, end_idx - max_lines)
        visible = history[start_idx:end_idx]
        for idx, line in enumerate(visible):
            ui.draw_text(line, margin_x, out_top + idx * line_h, DIM_GREEN, ui.small_font)

        cursor = "_" if int(time.time() * 2) % 2 == 0 else " "
        prompt = f"{cwd}> {typed}{cursor}"
        ui.draw_text(prompt[-68:], margin_x, H - step_y * 2.8, GREEN, ui.small_font)

        hint = "ENTER: RUN | PGUP/PGDN: SCROLL | ESC: EXIT TO MENU" if is_en else "ENTER: ВЫПОЛНИТЬ | PGUP/PGDN: ПРОКРУТКА | ESC: ВЫХОД В МЕНЮ"
        ui.draw_text(hint, margin_x, H - step_y * 1.7, DARK_GREEN, ui.small_font)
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
                elif event.key == pygame.K_PAGEUP:
                    scroll_offset = min(max(0, len(history) - max_lines), scroll_offset + 5)
                elif event.key == pygame.K_PAGEDOWN:
                    scroll_offset = max(0, scroll_offset - 5)
                elif event.key == pygame.K_BACKSPACE:
                    snd.key.play()
                    typed = typed[:-1]
                elif event.key == pygame.K_RETURN:
                    snd.enter.play()
                    cmd_str = typed.strip()
                    history.append(f"{cwd}> {cmd_str}")
                    typed = ""
                    scroll_offset = 0
                    if not cmd_str:
                        continue
                    log_event(f"CMD: {cmd_str}")
                    if cmd_str.lower() in ("cls", "clear"):
                        history = []
                        continue
                    if cmd_str.lower() in ("exit", "quit"):
                        return
                    if cmd_str.lower().startswith("cd "):
                        new_dir = cmd_str[3:].strip().strip('"')
                        target_dir = new_dir if os.path.isabs(new_dir) else os.path.abspath(os.path.join(cwd, new_dir))
                        if os.path.isdir(target_dir):
                            cwd = target_dir
                        else:
                            history.append("SYSTEM: PATH NOT FOUND." if is_en else "СИСТЕМА: УКАЗАННЫЙ ПУТЬ НЕ НАЙДЕН.")
                        continue
                    try:
                        res = subprocess.run(cmd_str, shell=True, cwd=cwd, capture_output=True, timeout=8)
                        raw_out = res.stdout + res.stderr
                        text_out = raw_out.decode("cp866", errors="replace")
                        char_w = max(7, int(ui.small_font_size * 0.62))
                        wrap_w = max(30, int((W * 0.88) // char_w))
                        for raw_l in text_out.splitlines():
                            if not raw_l.strip():
                                history.append("")
                            else:
                                history.extend(textwrap.wrap(raw_l, width=wrap_w))
                    except subprocess.TimeoutExpired:
                        history.append("ERROR: COMMAND TIMEOUT (8 SEC)." if is_en else "ОШИБКА: ПРЕВЫШЕНО ВРЕМЯ ОЖИДАНИЯ КОМАНДЫ (8 СЕК).")
                    except Exception as err:
                        history.append(f"EXEC ERROR: {err}")
                else:
                    if event.unicode and event.unicode.isprintable() and len(typed) < 80:
                        snd.key.play()
                        typed += event.unicode
        clock.tick(ui.hw["fps"])


def status_menu(ctx):
    ui = ctx["ui"]
    snd = ctx["snd"]
    t = ctx["t"]
    emergency_exit = ctx["emergency_exit"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")
    clock = pygame.time.Clock()

    while True:
        screen.fill(BG_COLOR)
        margin_x = int(W * 0.06)
        margin_y = int(H * 0.08)
        step_y = ui.font_size + 12

        mon_name = t.branding.get("monitor_name", "P.I.P.-UNIT")
        ui.draw_text(f"{mon_name} // {'SYSTEM MONITOR' if is_en else 'СИСТЕМНЫЙ МОНИТОР'}", margin_x, margin_y)
        ui.draw_clock_widget(margin_x, margin_y)
        ui.draw_text("=" * 56, margin_x, margin_y + step_y * 1.5, DARK_GREEN)

        bars = []
        if HAS_PSUTIL:
            try:
                cpu = psutil.cpu_percent(interval=0.05)
                ram = psutil.virtual_memory().percent
                drive_root = os.path.splitdrive(BASE_DIR)[0] + "\\"
                disk = psutil.disk_usage(drive_root).percent
            except Exception:
                cpu, ram, disk = 0.0, 0.0, 0.0
            bars.append(("CPU", cpu))
            bars.append(("RAM" if is_en else "ОЗУ", ram))
            bars.append((f"{'DISK' if is_en else 'ДИСК'} {os.path.splitdrive(BASE_DIR)[0]}", disk))
            try:
                uptime = datetime.datetime.now() - datetime.datetime.fromtimestamp(psutil.boot_time())
                uptime_str = f"{uptime.days}{'D' if is_en else 'Д'} {uptime.seconds // 3600}{'H' if is_en else 'Ч'} {(uptime.seconds // 60) % 60}{'M' if is_en else 'М'}"
            except Exception:
                uptime_str = "N/A"
        else:
            bars.append(("CPU", 0.0))
            bars.append(("RAM" if is_en else "ОЗУ", 0.0))
            bars.append(("DISK", 0.0))
            uptime_str = "PSUTIL NOT INSTALLED"

        bar_x = margin_x + int(W * 0.22)
        bar_w = int(W * 0.53)
        for i, (label, val) in enumerate(bars):
            y = margin_y + step_y * (3 + i)
            ui.draw_text(f"{label}:", margin_x, y, GREEN)
            pygame.draw.rect(screen, DARK_GREEN, (bar_x, y, bar_w, ui.font_size + 4), 1)
            fill_w = int((bar_w - 4) * max(0.0, min(1.0, val / 100.0)))
            if fill_w > 0:
                col = GREEN if val < 70 else (DIM_GREEN if val < 90 else (255, 80, 80))
                pygame.draw.rect(screen, col, (bar_x + 2, y + 2, fill_w, ui.font_size), 0)
            ui.draw_text(f"{val:.0f}%", bar_x + bar_w + 14, y, DIM_GREEN, ui.small_font)

        ui.draw_text(f"UPTIME: {uptime_str}  |  PROFILE: {ui.hw['name']}", margin_x, margin_y + step_y * (4 + len(bars)), DIM_GREEN)
        ui.draw_text("-" * 52, margin_x, margin_y + step_y * (5 + len(bars)), DARK_GREEN, ui.small_font)
        ui.draw_text("BUNKER-OS v1.0  |  CONCEPT & OVERSEER: ЕВГЕНИЙ ЛУЗИН (EVGENY LUZIN)", margin_x, margin_y + step_y * (5.6 + len(bars)), DIM_GREEN, ui.small_font)
        ui.draw_text("CORE ENGINE & LOGIC: AI CO-PILOT (2026)", margin_x, margin_y + step_y * (6.2 + len(bars)), DIM_GREEN, ui.small_font)

        ui.draw_radio_status_bar(margin_x, step_y)
        ui.draw_text("ESC: BACK | F5: REFRESH" if is_en else "ESC: НАЗАД | F5: ОБНОВИТЬ", margin_x, H - step_y * 2, DARK_GREEN, ui.small_font)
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
                elif event.key == pygame.K_F5:
                    snd.key.play()
        clock.tick(2)


def launch_browser(ctx):
    ui = ctx["ui"]
    audio = ctx["audio"]
    snd = ctx["snd"]
    t = ctx["t"]
    log_event = ctx["log_event"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")

    audio.stop()
    net_name = t.branding.get("network_name", "BUNKNET")
    log_event(f"ЗАПУСК СЕТИ {net_name}")

    # Ищем links-g.exe сначала в portable-папке tools/links, затем в системе
    links_candidates = [
        os.path.join(TOOLS_DIR, "links", "links-g.exe"),
        r"C:\Program Files\Links\links-g.exe",
        r"C:\Program Files (x86)\Links\links-g.exe",
        r"C:\Links\links-g.exe",
    ]
    links_path = next((p for p in links_candidates if os.path.isfile(p)), None)

    if not links_path:
        log_event("ОШИБКА: links-g.exe НЕ НАЙДЕН")
        snd.error.play()
        screen.fill(BG_COLOR)
        msg = "links-g.exe NOT FOUND IN tools\\links\\" if is_en else "links-g.exe НЕ НАЙДЕН В ПАПКЕ tools\\links\\"
        ui.draw_text(msg, int(W * 0.06), H // 2, GREEN)
        ui.draw_scanlines()
        pygame.display.flip()
        time.sleep(1.5)
        return

    links_dir = os.path.dirname(links_path)
    lang_file = "start_en.html" if is_en else "start_ru.html"
    start_page = os.path.join(links_dir, lang_file)

    if not os.path.isfile(start_page):
        start_page = os.path.join(links_dir, "start.html")

    target_url = start_page if os.path.isfile(start_page) else "https://duckduckgo.com"

    screen.fill(BG_COLOR)
    init_msg = f"INITIALIZING {net_name} PROTOCOL..." if is_en else f"ИНИЦИАЛИЗАЦИЯ ПРОТОКОЛА {net_name}..."
    ui.draw_text(init_msg, int(W * 0.06), H // 2, GREEN)
    ui.draw_scanlines()
    pygame.display.flip()
    snd.radio_tune.play()
    time.sleep(1.0)

    pygame.key.set_repeat(0)
    pygame.event.clear()

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    pygame_hwnd = pygame.display.get_wm_info().get("window")
    if pygame_hwnd:
        user32.SetWindowPos(pygame_hwnd, -1, 0, 0, W, H, 0x0040)

    class _RECT(ctypes.Structure):
        _fields_ = [
            ("left", ctypes.c_long),
            ("top", ctypes.c_long),
            ("right", ctypes.c_long),
            ("bottom", ctypes.c_long),
        ]

    corner_rect = _RECT(W - 1, H - 1, W, H)
    user32.ClipCursor(ctypes.byref(corner_rect))
    user32.SetCursorPos(W - 1, H - 1)

    links_dir = os.path.dirname(links_path)
    links_env = os.environ.copy()
    links_env["LINKS_CONFIG"] = links_dir
    links_env["HOME"] = links_dir
    links_env["APPDATA"] = links_dir
    proc = subprocess.Popen([
        links_path,
        "-g",
        "-http.fake-user-agent",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        target_url,
    ], cwd=links_dir, env=links_env)

    GWL_STYLE = -16
    WS_CAPTION = 0x00C00000
    WS_THICKFRAME = 0x00040000
    WS_MINIMIZEBOX = 0x00020000
    WS_MAXIMIZEBOX = 0x00010000
    WS_SYSMENU = 0x00080000
    HWND_TOPMOST = -1
    SWP_FRAMECHANGED = 0x0020
    SWP_SHOWWINDOW = 0x0040

    def find_links_window():
        found = None
        rect = _RECT()

        def enum_cb(hwnd, lparam):
            nonlocal found
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                if "Links" in buf.value:
                    user32.GetWindowRect(hwnd, ctypes.byref(rect))
                    if (rect.right - rect.left) > 400 and (rect.bottom - rect.top) > 300:
                        found = hwnd
                        return False
            return True

        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
        return found

    target_hwnd = None
    for _ in range(60):
        time.sleep(0.05)
        target_hwnd = find_links_window()
        if target_hwnd:
            break

    if target_hwnd:
        style = user32.GetWindowLongW(target_hwnd, GWL_STYLE)
        style &= ~(WS_CAPTION | WS_THICKFRAME | WS_MINIMIZEBOX | WS_MAXIMIZEBOX | WS_SYSMENU)
        user32.SetWindowLongW(target_hwnd, GWL_STYLE, style)
        user32.ShowWindow(target_hwnd, 3)
        user32.SetWindowPos(target_hwnd, HWND_TOPMOST, 0, 0, W, H, SWP_FRAMECHANGED | SWP_SHOWWINDOW)
        user32.SetForegroundWindow(target_hwnd)

        # Проверяем и окно, и сам процесс (чтобы не зависнуть при сворачивании)
        while proc.poll() is None and user32.IsWindow(target_hwnd):
            time.sleep(0.1)
    else:
        proc.wait()

    user32.ClipCursor(None)

    if pygame_hwnd:
        fg_hwnd = user32.GetForegroundWindow()
        fg_tid = user32.GetWindowThreadProcessId(fg_hwnd, None)
        cur_tid = kernel32.GetCurrentThreadId()
        if fg_tid != cur_tid:
            user32.AttachThreadInput(fg_tid, cur_tid, True)
            user32.ShowWindow(pygame_hwnd, 9)
            user32.SetWindowPos(pygame_hwnd, HWND_TOPMOST, 0, 0, W, H, SWP_SHOWWINDOW)
            user32.SetForegroundWindow(pygame_hwnd)
            user32.AttachThreadInput(fg_tid, cur_tid, False)
        else:
            user32.ShowWindow(pygame_hwnd, 9)
            user32.SetWindowPos(pygame_hwnd, HWND_TOPMOST, 0, 0, W, H, SWP_SHOWWINDOW)
            user32.SetForegroundWindow(pygame_hwnd)
        user32.SetWindowPos(pygame_hwnd, -2, 0, 0, W, H, SWP_SHOWWINDOW)

    pygame.mouse.set_visible(False)
    time.sleep(0.15)
    pygame.event.clear()
    pygame.key.set_repeat(300, 40)

def settings_menu(ctx):
    from core.system import save_config, detect_hardware_profile
    ui = ctx["ui"]
    snd = ctx["snd"]
    t = ctx["t"]
    cfg = ctx["cfg"]
    log_event = ctx["log_event"]
    emergency_exit = ctx["emergency_exit"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")

    overseer = str(cfg.get("overseer_name", "OVERSEER"))
    open_date = str(cfg.get("vault_open_date", datetime.date.today().strftime("%Y-%m-%d")))
    password = str(cfg.get("password", "123"))
    perf_modes = ["auto", "retro", "modern"]
    perf = str(cfg.get("performance", "auto"))
    if perf not in perf_modes:
        perf = "auto"

    selected = 0
    editing = False
    edit_buf = ""
    status_msg = ""
    clock = pygame.time.Clock()

    while True:
        screen.fill(BG_COLOR)
        margin_x = int(W * 0.06)
        margin_y = int(H * 0.08)
        step_y = ui.font_size + 12

        ui.draw_text("OVERSEER SETTINGS" if is_en else "НАСТРОЙКИ СМОТРИТЕЛЯ", margin_x, margin_y)
        ui.draw_clock_widget(margin_x, margin_y)
        ui.draw_text("=" * 56, margin_x, margin_y + step_y * 1.5, DARK_GREEN)

        fields = [
            ("OVERSEER CALLSIGN" if is_en else "ПОЗЫВНОЙ СМОТРИТЕЛЯ", overseer, "NAME"),
            ("VAULT OPEN DATE (YYYY-MM-DD)" if is_en else "ДАТА ЗАСЕЛЕНИЯ (ГГГГ-ММ-ДД)", open_date, "DATE"),
            ("ACCESS PASSWORD" if is_en else "ПАРОЛЬ ДОСТУПА", password, "PASS"),
            ("GRAPHICS PROFILE" if is_en else "ПРОФИЛЬ ГРАФИКИ", perf.upper(), "PERF"),
            ("< SAVE & RETURN TO MENU" if is_en else "< СОХРАНИТЬ И ВЫЙТИ В МЕНЮ", "", "SAVE"),
        ]

        for idx, (lbl, val, f_id) in enumerate(fields):
            y = margin_y + step_y * (3 + idx * 1.2)
            is_sel = (idx == selected)
            if is_sel:
                pygame.draw.rect(screen, DARK_GREEN, (margin_x - 8, y - 2, int(W * 0.88), ui.font_size + 6))
            if f_id == "SAVE":
                ui.draw_text(f"> {lbl}" if is_sel else f"  {lbl}", margin_x, y, GREEN)
            else:
                if is_sel and editing:
                    cursor = "_" if int(time.time() * 2) % 2 == 0 else " "
                    disp_val = f"[{edit_buf}{cursor}]"
                else:
                    disp_val = f"[{val}]"
                pref = "> " if is_sel else "  "
                ui.draw_text(f"{pref}{lbl}: {disp_val}", margin_x, y, GREEN if is_sel else DIM_GREEN)

        if status_msg:
            ui.draw_text(status_msg, margin_x, margin_y + step_y * 9.5, GREEN, ui.small_font)

        ui.draw_radio_status_bar(margin_x, step_y)
        hint = (
            "ENTER: EDIT / APPLY | T: SET TODAY'S DATE | ESC: BACK"
            if is_en
            else "ENTER: ИЗМЕНИТЬ / ПРИМЕНИТЬ | T: ПОСТАВИТЬ СЕГОДНЯ | ESC: НАЗАД"
        )
        ui.draw_text(hint, margin_x, H - step_y * 2, DARK_GREEN, ui.small_font)
        ui.draw_scanlines()
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                emergency_exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F12:
                    emergency_exit()
                elif editing:
                    if event.key == pygame.K_ESCAPE:
                        snd.key.play()
                        editing = False
                    elif event.key == pygame.K_BACKSPACE:
                        snd.key.play()
                        edit_buf = edit_buf[:-1]
                    elif event.key == pygame.K_RETURN:
                        snd.enter.play()
                        val_clean = edit_buf.strip()
                        f_id = fields[selected][2]
                        if f_id == "NAME" and val_clean:
                            overseer = val_clean[:18]
                        elif f_id == "DATE":
                            try:
                                datetime.datetime.strptime(val_clean, "%Y-%m-%d")
                                open_date = val_clean
                                status_msg = ""
                            except ValueError:
                                snd.error.play()
                                status_msg = "FORMAT ERROR: USE YYYY-MM-DD" if is_en else "ОШИБКА ФОРМАТА: ВВЕДИТЕ ГГГГ-ММ-ДД"
                        elif f_id == "PASS" and val_clean:
                            password = val_clean[:16]
                        editing = False
                    elif event.unicode and event.unicode.isprintable() and len(edit_buf) < 18:
                        snd.key.play()
                        edit_buf += event.unicode
                else:
                    if event.key == pygame.K_ESCAPE:
                        snd.key.play()
                        return
                    elif event.key == pygame.K_UP:
                        snd.key.play()
                        selected = (selected - 1) % len(fields)
                    elif event.key == pygame.K_DOWN:
                        snd.key.play()
                        selected = (selected + 1) % len(fields)
                    elif event.key == pygame.K_t and fields[selected][2] == "DATE":
                        snd.enter.play()
                        open_date = datetime.date.today().strftime("%Y-%m-%d")
                        status_msg = "DATE SET TO TODAY" if is_en else "УСТАНОВЛЕНА СЕГОДНЯШНЯЯ ДАТА"
                    elif event.key == pygame.K_RETURN:
                        f_id = fields[selected][2]
                        if f_id in ("NAME", "DATE", "PASS"):
                            snd.enter.play()
                            editing = True
                            edit_buf = overseer if f_id == "NAME" else (open_date if f_id == "DATE" else password)
                        elif f_id == "PERF":
                            snd.key.play()
                            perf = perf_modes[(perf_modes.index(perf) + 1) % len(perf_modes)]
                        elif f_id == "SAVE":
                            snd.enter.play()
                            cfg["overseer_name"] = overseer
                            cfg["vault_open_date"] = open_date
                            cfg["password"] = password
                            cfg["performance"] = perf
                            save_config(cfg)
                            ui.hw = detect_hardware_profile(perf)
                            ui.rebuild_scanlines()
                            log_event(f"НАСТРОЙКИ ОБНОВЛЕНЫ: СМОТРИТЕЛЬ={overseer}, ДАТА={open_date}")
                            return
        clock.tick(ui.hw["fps"])
