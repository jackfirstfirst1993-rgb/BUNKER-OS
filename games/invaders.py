import os
import json
import random
import pygame
from core.ui import GREEN, DIM_GREEN, DARK_GREEN, BG_COLOR
from core.system import SAVES_DIR

GAME_ID = "invaders"
GAME_TITLE = "ГОЛОДИСК #03: ОРБИТАЛЬНЫЙ ЩИТ"
GAME_TITLE_EN = "HOLOTAPE #03: ORBITAL SHIELD"
SAVE_FILE = os.path.join(SAVES_DIR, "invaders_autosave.json")


def _save_state(data):
    try:
        os.makedirs(SAVES_DIR, exist_ok=True)
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass


def _load_state():
    if os.path.isfile(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return None


def _clear_save():
    if os.path.isfile(SAVE_FILE):
        try:
            os.remove(SAVE_FILE)
        except Exception:
            pass


def _spawn_wave(wave):
    aliens = []
    rows, cols = 4, 9
    for r in range(rows):
        for c in range(cols):
            aliens.append({
                "x": 0.14 + c * 0.08,
                "y": 0.18 + r * 0.065,
                "pts": (rows - r) * 15,
            })
    return aliens


def _spawn_shields():
    shields = []
    for s_idx in range(4):
        bx = 0.18 + s_idx * 0.20
        for dx in range(4):
            for dy in range(2):
                shields.append({"x": bx + dx * 0.016, "y": 0.74 + dy * 0.025, "hp": 3})
    return shields


def play(ctx):
    ui = ctx["ui"]
    snd = ctx["snd"]
    t = ctx["t"]
    emergency_exit = ctx["emergency_exit"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")

    saved = _load_state()
    if saved:
        aliens = saved["aliens"]
        shields = saved["shields"]
        ship_x = saved["ship_x"]
        alien_dir = saved["alien_dir"]
        wave = saved["wave"]
        lives = saved["lives"]
        score = saved["score"]
        paused = True
        restored = True
    else:
        wave = 1
        aliens = _spawn_wave(wave)
        shields = _spawn_shields()
        ship_x = 0.50
        alien_dir = 1
        lives = 3
        score = 0
        paused = False
        restored = False

    bullets = []
    enemy_bullets = []
    fire_cd = 0.0
    enemy_fire_cd = 0.9
    game_over = False
    clock = pygame.time.Clock()

    def do_save():
        if not game_over:
            _save_state({
                "aliens": aliens,
                "shields": shields,
                "ship_x": ship_x,
                "alien_dir": alien_dir,
                "wave": wave,
                "lives": lives,
                "score": score,
            })

    while True:
        dt = clock.tick(ui.hw["fps"]) / 1000.0
        fire_cd = max(0.0, fire_cd - dt)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                do_save()
                emergency_exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F12:
                    do_save()
                    emergency_exit()
                elif event.key == pygame.K_ESCAPE:
                    snd.key.play()
                    do_save()
                    return score
                elif event.key in (pygame.K_p, pygame.K_z) or event.unicode.lower() in ("p", "з"):
                    if not game_over:
                        snd.key.play()
                        paused = not paused
                        restored = False
                elif game_over and event.key == pygame.K_RETURN:
                    snd.enter.play()
                    return score

        keys = pygame.key.get_pressed()
        if not paused and not game_over:
            if keys[pygame.K_LEFT]:
                ship_x = max(0.08, ship_x - 0.55 * dt)
            if keys[pygame.K_RIGHT]:
                ship_x = min(0.92, ship_x + 0.55 * dt)
            if (keys[pygame.K_SPACE] or keys[pygame.K_UP]) and fire_cd <= 0.0 and len(bullets) < 2:
                snd.key.play()
                bullets.append({"x": ship_x, "y": 0.83})
                fire_cd = 0.28

            # Движение армады пришельцев
            speed_x = (0.032 + wave * 0.008 + (36 - len(aliens)) * 0.0014) * dt * alien_dir
            hit_edge = False
            for a in aliens:
                a["x"] += speed_x
                if a["x"] > 0.91 or a["x"] < 0.09:
                    hit_edge = True
            if hit_edge:
                alien_dir *= -1
                for a in aliens:
                    a["y"] += 0.018
                    if a["y"] >= 0.72:
                        game_over = True
                        _clear_save()
                        snd.error.play()

            # Ответный огонь пришельцев
            enemy_fire_cd -= dt
            if enemy_fire_cd <= 0.0 and aliens:
                shooter = random.choice(aliens)
                enemy_bullets.append({"x": shooter["x"], "y": shooter["y"] + 0.02})
                enemy_fire_cd = max(0.35, 1.25 - wave * 0.12)

            # Полёт снарядов игрока
            for b in bullets[:]:
                b["y"] -= 0.85 * dt
                if b["y"] < 0.13:
                    bullets.remove(b)
                    continue
                hit = False
                for sh in shields[:]:
                    if abs(b["x"] - sh["x"]) < 0.015 and abs(b["y"] - sh["y"]) < 0.018:
                        sh["hp"] -= 1
                        if sh["hp"] <= 0:
                            shields.remove(sh)
                        bullets.remove(b)
                        hit = True
                        break
                if hit:
                    continue
                for a in aliens[:]:
                    if abs(b["x"] - a["x"]) < 0.028 and abs(b["y"] - a["y"]) < 0.022:
                        snd.enter.play()
                        score += a["pts"]
                        aliens.remove(a)
                        bullets.remove(b)
                        break

            # Полёт вражеских плазмозарядов
            for eb in enemy_bullets[:]:
                eb["y"] += (0.42 + wave * 0.04) * dt
                if eb["y"] > 0.88:
                    enemy_bullets.remove(eb)
                    continue
                hit_sh = False
                for sh in shields[:]:
                    if abs(eb["x"] - sh["x"]) < 0.015 and abs(eb["y"] - sh["y"]) < 0.018:
                        sh["hp"] -= 1
                        if sh["hp"] <= 0:
                            shields.remove(sh)
                        enemy_bullets.remove(eb)
                        hit_sh = True
                        break
                if hit_sh:
                    continue
                if abs(eb["x"] - ship_x) < 0.032 and abs(eb["y"] - 0.84) < 0.022:
                    enemy_bullets.remove(eb)
                    snd.error.play()
                    lives -= 1
                    if lives <= 0:
                        game_over = True
                        _clear_save()

            if not aliens and not game_over:
                snd.radio_tune.play()
                wave += 1
                score += 250
                aliens = _spawn_wave(wave)
                bullets.clear()
                enemy_bullets.clear()

        # Отрисовка
        screen.fill(BG_COLOR)
        mx = int(W * 0.06)
        my = int(H * 0.05)
        step_y = ui.font_size + 8

        ui.draw_text("ORBITAL SHIELD // SPACE INVADERS" if is_en else "ОРБИТАЛЬНЫЙ ЩИТ // SPACE INVADERS", mx, my)
        ui.draw_clock_widget(mx, my)

        hud = (
            f"SCORE: {score}   |   WAVE: {wave}   |   SHIELDS: {'▲ ' * max(0, lives)}"
            if is_en else
            f"СЧЁТ: {score}   |   ВОЛНА: {wave}   |   ЖИЗНИ: {'▲ ' * max(0, lives)}"
        )
        ui.draw_text(hud, mx, my + step_y, DIM_GREEN, ui.small_font)

        fx, fy = int(W * 0.06), int(H * 0.13)
        fw, fh = int(W * 0.88), int(H * 0.76)
        pygame.draw.rect(screen, DARK_GREEN, (fx, fy, fw, fh), 2)

        # Защитные баррикады бункера
        for sh in shields:
            sx, sy = int(W * sh["x"]), int(H * sh["y"])
            col = GREEN if sh["hp"] == 3 else (DIM_GREEN if sh["hp"] == 2 else DARK_GREEN)
            pygame.draw.rect(screen, col, (sx - 7, sy - 5, 14, 10))

        # Захватчики
        anim = int(pygame.time.get_ticks() // 350) % 2
        for a in aliens:
            ax, ay = int(W * a["x"]), int(H * a["y"])
            pygame.draw.rect(screen, GREEN, (ax - 12, ay - 7, 24, 12), 2)
            leg = 4 if anim else -2
            pygame.draw.line(screen, GREEN, (ax - 10, ay + 5), (ax - 10 - leg, ay + 10), 2)
            pygame.draw.line(screen, GREEN, (ax + 10, ay + 5), (ax + 10 + leg, ay + 10), 2)
            pygame.draw.rect(screen, BG_COLOR, (ax - 6, ay - 3, 4, 4))
            pygame.draw.rect(screen, BG_COLOR, (ax + 2, ay - 3, 4, 4))

        # Лазерная турель защитника
        px, py = int(W * ship_x), int(H * 0.84)
        pygame.draw.polygon(screen, GREEN, [(px, py - 14), (px - 18, py + 8), (px + 18, py + 8)], 2)
        pygame.draw.line(screen, GREEN, (px, py - 18), (px, py - 8), 2)

        for b in bullets:
            bx, by = int(W * b["x"]), int(H * b["y"])
            pygame.draw.rect(screen, (255, 195, 45), (bx - 2, by - 7, 4, 14))

        for eb in enemy_bullets:
            bx, by = int(W * eb["x"]), int(H * eb["y"])
            pygame.draw.rect(screen, (255, 70, 60), (bx - 2, by - 6, 4, 12))

        if paused:
            msg = (
                "SAVED WAVE RESTORED — PRESS [P]" if (is_en and restored) else
                ("ВОЛНА ВОССТАНОВЛЕНА — НАЖМИТЕ [P / З]" if restored else ("PAUSED [P]" if is_en else "ПАУЗА [P / З]"))
            )
            ui.draw_text(msg, int(W * 0.34), int(H * 0.50), (255, 195, 45), ui.small_font)
        elif game_over:
            ui.draw_text(
                "ORBITAL PERIMETER BREACHED! [ENTER]" if is_en else "ОРБИТАЛЬНЫЙ ПЕРИМЕТР ПРОРВАН! [ENTER]",
                int(W * 0.30), int(H * 0.50), (255, 70, 60), ui.small_font
            )

        hint = (
            "LEFT/RIGHT: MOVE | SPACE/UP: FIRE | P: PAUSE | ESC: SAVE & EXIT"
            if is_en else
            "ВЛЕВО/ВПРАВО: ДВИЖЕНИЕ | ПРОБЕЛ/ВВЕРХ: ОГОНЬ | P(З): ПАУЗА | ESC: СОХР. И ВЫХОД"
        )
        ui.draw_text(hint, mx, H - step_y * 1.4, DARK_GREEN, ui.small_font)
        ui.draw_scanlines()
        pygame.display.flip()