import os
import sys
import time
import random
import traceback
import importlib.util
import pygame

__author__ = "Evgeny Luzin (Евгений Лузин) & AI Co-Pilot"
__version__ = "1.0.0"

from modules.lore import complaints_book_screen
from core.system import (
    BASE_DIR, DATA_DIR, LOGS_DIR, MUSIC_DIR, PLUGINS_DIR,
    load_config, detect_hardware_profile, Translator, log_event as _raw_log_event, emergency_exit
)


def log_event(text):
    msg = str(text)
    try:
        if "translator" in globals() and translator.lang_code == "en":
            for ru_s, en_s in (
                ("СИСТЕМА ЗАПУЩЕНА | ПРОФИЛЬ:", "SYSTEM BOOTED | PROFILE:"),
                ("ВХОД: ПАРОЛЬ ПРИНЯТ", "LOGIN: PASSWORD ACCEPTED"),
                ("ВХОД: НЕВЕРНЫЙ ПАРОЛЬ — ЗАПУСК ВЗЛОМА", "LOGIN: INVALID PASSWORD — HACK INITIATED"),
                ("ВЗЛОМ УСПЕШЕН", "HACK: SUCCESS"),
                ("ВЗЛОМ: ПАРОЛЬ ПОДОБРАН", "HACK: PASSWORD CRACKED"),
                ("ВЗЛОМ: ТЕРМИНАЛ ЗАБЛОКИРОВАН", "HACK: TERMINAL LOCKED"),
                ("ВЗЛОМ: ПРОВАЛ", "HACK: FAILED"),
                ("ПЛАГИН ПОДКЛЮЧЁН:", "PLUGIN LOADED:"),
                ("ОШИБКА ПЛАГИНА", "PLUGIN ERROR"),
                ("РАДИО:", "RADIO:"),
                ("ЗАПУСК СЕТИ", "LAUNCHING NETWORK"),
                ("ВЫКЛЮЧЕНИЕ ТЕРМИНАЛА", "TERMINAL SHUTDOWN"),
                ("АВАРИЙНЫЙ ВЫХОД В WINDOWS", "EMERGENCY EXIT TO WINDOWS"),
                ("НАСТРОЙКИ ОБНОВЛЕНЫ:", "SETTINGS UPDATED:"),
                ("СМОТРИТЕЛЬ=", "OVERSEER="),
                ("ДАТА=", "DATE="),
            ):
                msg = msg.replace(ru_s, en_s)
    except Exception:
        pass
    _raw_log_event(msg)


from core.audio import AudioManager
from core.ui import TerminalUI, GREEN, DIM_GREEN, DARK_GREEN, BG_COLOR, is_vol_up, is_vol_down
from modules.hack import hack_minigame
from modules.media import radio_menu, playlist_menu, tv_menu
from modules.files import files_menu, logs_menu
from modules.shelter import update_and_draw_vault_hud, vault_shelter_screen, holotapes_menu, VAULT
from modules.tools import cmd_menu, status_menu, launch_browser, settings_menu


def check_skip_or_f12(exit_fn):
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            exit_fn()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F12:
                exit_fn()
            if event.key == pygame.K_ESCAPE:
                return True
    return False


def boot_static(ui, snd, exit_fn):
    start_time = time.time()
    next_click = 0
    clock = pygame.time.Clock()
    while time.time() - start_time < 2.0:
        if check_skip_or_f12(exit_fn):
            return
        now = time.time()
        if now >= next_click:
            snd.floppy_seek.play()
            next_click = now + random.uniform(0.25, 0.55)
        ui.screen.fill(BG_COLOR)
        for _ in range(14):
            y = random.randint(0, ui.HEIGHT)
            h = random.randint(1, 4)
            c = random.choice((DIM_GREEN, DARK_GREEN, GREEN))
            pygame.draw.rect(ui.screen, c, (random.randint(0, 60), y, ui.WIDTH - random.randint(0, 120), h))
        ui.draw_scanlines()
        pygame.display.flip()
        clock.tick(20)


def bios_boot(ui, snd, t, exit_fn):
    bios_lines = [
        (t("boot_bios_1"), 0.30, True),
        (t("boot_bios_2"), 0.22, False),
        ("-" * 50, 0.12, False),
        (t("boot_cpu"), 0.30, True),
        (t("boot_ram"), 0.35, True),
        (t("boot_tape"), 0.40, True),
        (t("boot_audio"), 0.35, True),
        (t("boot_proto"), 0.35, True),
    ]
    margin_x = int(ui.WIDTH * 0.06)
    margin_y = int(ui.HEIGHT * 0.08)
    step_y = ui.font_size + 8
    shown_lines = []
    clock = pygame.time.Clock()

    for text, delay, click in bios_lines:
        if check_skip_or_f12(exit_fn):
            return
        shown_lines.append(text)
        if click:
            snd.floppy_step.play()
        ui.screen.fill(BG_COLOR)
        for i, line in enumerate(shown_lines):
            ui.draw_text(line, margin_x, margin_y + i * step_y, GREEN if i < 2 else DIM_GREEN)
        ui.draw_text("_", margin_x, margin_y + len(shown_lines) * step_y, GREEN)
        ui.draw_scanlines()
        pygame.display.flip()
        wait_until = time.time() + delay
        while time.time() < wait_until:
            if check_skip_or_f12(exit_fn):
                return
            clock.tick(30)


def login_screen(ctx):
    ui = ctx["ui"]
    snd = ctx["snd"]
    t = ctx["t"]
    cfg = ctx["cfg"]
    exit_fn = ctx["emergency_exit"]
    password = str(cfg.get("password", "123"))

    typed = ""
    status_msg = ""
    clock = pygame.time.Clock()

    while True:
        ui.screen.fill(BG_COLOR)
        margin_x = int(ui.WIDTH * 0.06)
        margin_y = int(ui.HEIGHT * 0.08)
        step_y = ui.font_size + 8

        ui.draw_text(t("login_header"), margin_x, margin_y)
        ui.draw_text(t("boot_bios_2"), margin_x, margin_y + step_y)
        ui.draw_text(t("login_sub"), margin_x, margin_y + step_y * 2, DIM_GREEN)
        ui.draw_text("-" * 48, margin_x, margin_y + step_y * 3, DARK_GREEN)
        ui.draw_text(t("login_prompt"), margin_x, margin_y + step_y * 5)

        cursor = "_" if int(time.time() * 2) % 2 == 0 else " "
        stars = "*" * len(typed)
        ui.draw_text(f"{t('login_pass')}{stars}{cursor}", margin_x, margin_y + step_y * 7)
        if status_msg:
            ui.draw_text(status_msg, margin_x, margin_y + step_y * 9)
        ui.draw_text(t("login_hint"), margin_x, ui.HEIGHT - step_y * 2, DARK_GREEN)
        ui.draw_scanlines()
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                exit_fn()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F12:
                    exit_fn()
                elif event.key == pygame.K_RETURN:
                    if typed == password:
                        snd.enter.play()
                        log_event("ВХОД: ПАРОЛЬ ПРИНЯТ")
                        return
                    else:
                        snd.error.play()
                        status_msg = t("login_denied")
                        log_event("ВХОД: НЕВЕРНЫЙ ПАРОЛЬ — ЗАПУСК ВЗЛОМА")
                        ui.screen.fill(BG_COLOR)
                        ui.draw_text(t("login_denied"), margin_x, margin_y + step_y * 2, GREEN)
                        ui.draw_scanlines()
                        pygame.display.flip()
                        time.sleep(1.0)
                        pygame.event.clear()
                        if hack_minigame(ctx):
                            snd.enter.play()
                            log_event("ВЗЛОМ УСПЕШЕН")
                            return
                        else:
                            snd.error.play()
                            status_msg = t("login_locked")
                            typed = ""
                elif event.key == pygame.K_BACKSPACE:
                    snd.key.play()
                    typed = typed[:-1]
                elif event.unicode and event.unicode.isprintable() and len(typed) < 16:
                    snd.key.play()
                    typed += event.unicode
        clock.tick(ui.hw["fps"])


def load_plugins(ctx):
    if not os.path.isdir(PLUGINS_DIR):
        return
    for fn in sorted(os.listdir(PLUGINS_DIR)):
        if fn.endswith(".py") and not fn.startswith("_"):
            path = os.path.join(PLUGINS_DIR, fn)
            try:
                spec = importlib.util.spec_from_file_location(fn[:-3], path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                if hasattr(mod, "register_addon"):
                    mod.register_addon(ctx)
                    log_event(f"ПЛАГИН ПОДКЛЮЧЁН: {fn}")
            except Exception as err:
                log_event(f"ОШИБКА ПЛАГИНА {fn}: {err}")


def main_menu(ctx, custom_items):
    ui = ctx["ui"]
    audio = ctx["audio"]
    snd = ctx["snd"]
    t = ctx["t"]
    cfg = ctx["cfg"]
    exit_fn = ctx["emergency_exit"]

    selected = 0
    scroll = 0
    confirm_shutdown = False
    clock = pygame.time.Clock()
    VAULT.last_tick = time.time()

    while True:
        menu_items = [
            (t("menu_radio"), lambda: radio_menu(ctx)),
            (t("menu_music"), lambda: playlist_menu(ctx)),
            (t("menu_tv"), lambda: tv_menu(ctx)),
            (t("menu_browser"), lambda: launch_browser(ctx)),
            (t("menu_files"), lambda: files_menu(ctx)),
            (t("menu_logs"), lambda: logs_menu(ctx)),
            (t("menu_cmd"), lambda: cmd_menu(ctx)),
            (t("menu_status"), lambda: status_menu(ctx)),
            (t("menu_shelter"), lambda: vault_shelter_screen(ctx)),
            ("ПЛАНЁРКА // КНИГА Ж. И П." if t.lang_code != "en" else "BRIEFING // COMPLAINTS BOOK", lambda: complaints_book_screen(ctx)),
            (t("menu_holotapes"), lambda: holotapes_menu(ctx)),
        ]
        menu_items.extend(custom_items)
        menu_items.extend([
            ("НАСТРОЙКИ СМОТРИТЕЛЯ" if t.lang_code != "en" else "OVERSEER SETTINGS", lambda: settings_menu(ctx)),
            (t("menu_lang"), "TOGGLE_LANG"),
            (t("menu_explorer"), "EXPLORER"),
            (t("menu_shutdown"), "SHUTDOWN"),
        ])

        if selected >= len(menu_items):
            selected = 0

        ui.screen.fill(BG_COLOR)
        margin_x = int(ui.WIDTH * 0.06)
        margin_y = int(ui.HEIGHT * 0.08)
        step_y = ui.font_size + 10

        ui.draw_text(t("main_header"), margin_x, margin_y)
        overseer_tag = cfg.get("overseer_name", "OVERSEER")
        ui.draw_text(f"{t('main_status')} [{overseer_tag}]", margin_x, margin_y + step_y, DIM_GREEN)
        ui.draw_clock_widget(margin_x, margin_y)
        update_and_draw_vault_hud(ctx, margin_x, margin_y)
        ui.draw_text("=" * 56, margin_x, margin_y + step_y * 2, DARK_GREEN)

        list_top = int(margin_y + step_y * 3.8)
        list_bottom = int(ui.HEIGHT - step_y * 4.5)
        max_rows = max(1, (list_bottom - list_top) // step_y)
        if selected < scroll:
            scroll = selected
        elif selected >= scroll + max_rows:
            scroll = selected - max_rows + 1
        visible = menu_items[scroll:scroll + max_rows]
        for row_i, (label, _) in enumerate(visible):
            real_i = scroll + row_i
            y = list_top + row_i * step_y
            if real_i == selected:
                pygame.draw.rect(ui.screen, DARK_GREEN, (margin_x - 8, y - 2, int(ui.WIDTH * 0.88), ui.font_size + 6))
                ui.draw_text(f"> {label}", margin_x, y, GREEN)
            else:
                ui.draw_text(f"  {label}", margin_x, y, GREEN)
        if len(menu_items) > max_rows:
            sc_txt = f"[{selected + 1}/{len(menu_items)}]"
            ui.draw_scrollbar(ui.WIDTH - margin_x - 10, list_top, max_rows * step_y, len(menu_items), max_rows, scroll)
            ui.draw_text(sc_txt, ui.WIDTH - margin_x - ui.small_font.size(sc_txt)[0], list_top - ui.small_font_size - 4, DIM_GREEN, ui.small_font)
        ui.draw_radio_status_bar(margin_x, step_y)
        ui.draw_text(t("main_hint"), margin_x, ui.HEIGHT - step_y * 2, DARK_GREEN, ui.small_font)
        if confirm_shutdown:
            mw, mh = int(ui.WIDTH * 0.56), int(ui.HEIGHT * 0.24)
            bx, by = (ui.WIDTH - mw) // 2, (ui.HEIGHT - mh) // 2
            pygame.draw.rect(ui.screen, BG_COLOR, (bx, by, mw, mh))
            pygame.draw.rect(ui.screen, (255, 80, 70), (bx, by, mw, mh), 3)
            is_en = (t.lang_code == "en")
            q1 = "WARNING: POWER OFF REACTOR & PC?" if is_en else "ВНИМАНИЕ: ОТКЛЮЧИТЬ ПИТАНИЕ ТЕРМИНАЛА И ПК?"
            q2 = "[ ENTER / Y — SHUTDOWN ]     [ ESC / N — CANCEL ]" if is_en else "[ ENTER / Y — ВЫКЛЮЧИТЬ ]     [ ESC / N — ОТМЕНА ]"
            ui.draw_text(q1, bx + 20, by + 24, (255, 195, 45), ui.small_font)
            ui.draw_text(q2, bx + 20, by + mh - 36, GREEN, ui.small_font)
        ui.draw_scanlines()
        pygame.display.flip()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                VAULT.save()
                exit_fn()
            if event.type == pygame.KEYDOWN:
                if confirm_shutdown:
                    if event.key in (pygame.K_RETURN, pygame.K_y):
                        snd.enter.play()
                        VAULT.save()
                        audio.stop()
                        log_event("ВЫКЛЮЧЕНИЕ ТЕРМИНАЛА")
                        os.system("shutdown /s /t 1")
                        pygame.quit()
                        sys.exit()
                    elif event.key in (pygame.K_ESCAPE, pygame.K_n):
                        snd.key.play()
                        confirm_shutdown = False
                        continue
                if event.key == pygame.K_F12:
                    VAULT.save()
                    exit_fn()
                elif event.key == pygame.K_F2:
                    snd.enter.play()
                    vault_shelter_screen(ctx)
                elif event.key == pygame.K_F9:
                    snd.key.play()
                    t.toggle(cfg)
                    if "НЕТ СИГНАЛА" in audio.current_station or "NO SIGNAL" in audio.current_station:
                        audio.current_station = t("radio_off")
                elif event.key == pygame.K_UP:
                    snd.key.play()
                    selected = (selected - 1) % len(menu_items)
                elif event.key == pygame.K_DOWN:
                    snd.key.play()
                    selected = (selected + 1) % len(menu_items)
                elif is_vol_up(event.key):
                    audio.change_volume(10)
                    snd.key.play()
                elif is_vol_down(event.key):
                    audio.change_volume(-10)
                    snd.key.play()
                elif event.key == pygame.K_RETURN:
                    snd.enter.play()
                    _, action = menu_items[selected]
                    if action == "TOGGLE_LANG":
                        t.toggle(cfg)
                        if "НЕТ СИГНАЛА" in audio.current_station or "NO SIGNAL" in audio.current_station:
                            audio.current_station = t("radio_off")
                    elif action == "EXPLORER":
                        VAULT.save()
                        exit_fn()
                    elif action == "SHUTDOWN":
                        confirm_shutdown = True
                    elif callable(action):
                        action()
        clock.tick(ui.hw["fps"])


if __name__ == "__main__":
    try:
        pygame.mixer.pre_init(22050, -16, 1, 1024)
        pygame.init()
        pygame.key.set_repeat(300, 40)
        cfg = load_config()
        hw_profile = detect_hardware_profile(cfg.get("performance", "auto"))
        translator = Translator(cfg.get("language", "ru"), cfg.get("branding", {}))
        audio_mgr = AudioManager(translator)
        ui = TerminalUI(cfg, hw_profile, translator, audio_mgr)
        try:
            ico_path = os.path.join(BASE_DIR, "bunker.ico")
            if os.path.isfile(ico_path):
                pygame.display.set_icon(pygame.image.load(ico_path))
        except Exception:
            pass

        def do_exit():
            emergency_exit(audio_mgr.stop)

        class _Snd:
            pass

        snd = _Snd()
        snd.floppy_seek = audio_mgr.snd_floppy_seek
        snd.floppy_step = audio_mgr.snd_floppy_step
        snd.key = audio_mgr.snd_key
        snd.enter = audio_mgr.snd_enter
        snd.error = audio_mgr.snd_error
        snd.radio_tune = audio_mgr.snd_radio_tune
        custom_menu_items = []
        ctx = {
            "cfg": cfg,
            "ui": ui,
            "audio": audio_mgr,
            "snd": snd,
            "t": translator,
            "log_event": log_event,
            "emergency_exit": do_exit,
            "register_menu_item": lambda label, fn: custom_menu_items.append((label, fn)),
            "screen": ui.screen,
            "WIDTH": ui.WIDTH,
            "HEIGHT": ui.HEIGHT,
            "GREEN": GREEN,
            "DIM_GREEN": DIM_GREEN,
            "DARK_GREEN": DARK_GREEN,
            "BG_COLOR": BG_COLOR,
            "font": ui.font,
            "clock_font": ui.clock_font,
            "clock_font_size": ui.clock_font_size,
            "small_font": ui.small_font,
            "draw_text": ui.draw_text,
            "draw_scanlines": ui.draw_scanlines,
            "draw_clock_widget": ui.draw_clock_widget,
            "draw_radio_status_bar": ui.draw_radio_status_bar,
            "snd_key": snd.key,
            "snd_enter": snd.enter,
            "snd_error": snd.error,
            "snd_radio_tune": snd.radio_tune,
        }
        load_plugins(ctx)
        boot_static(ui, snd, do_exit)
        bios_boot(ui, snd, translator, do_exit)
        log_event(f"СИСТЕМА ЗАПУЩЕНА | ПРОФИЛЬ: {hw_profile['name']}")
        login_screen(ctx)
        main_menu(ctx, custom_menu_items)
    except Exception:
        pygame.quit()
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(os.path.join(DATA_DIR, "error.log"), "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())