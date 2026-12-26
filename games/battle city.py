import os
import json
import random
import pygame
from core.ui import GREEN, DIM_GREEN, DARK_GREEN, BG_COLOR
from core.system import SAVES_DIR

GAME_ID = "tanks"
GAME_TITLE = "ГОЛОДИСК #02: СТАЛЬНОЙ РУБЕЖ"
GAME_TITLE_EN = "HOLOTAPE #02: STEEL FRONTIER"
SAVE_FILE = os.path.join(SAVES_DIR, "tanks_autosave.json")
GRID = 15
DIRS = [(0, -1), (0, 1), (-1, 0), (1, 0)]
BONUS_KINDS = ("speed", "shield", "freeze")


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


def _build_map(wave):
    # 1: кирпич, 2: бетон, 3: кусты
    cells = {}
    hq = (7, 13)
    for gx, gy in [(6, 13), (6, 12), (7, 12), (8, 12), (8, 13)]:
        cells[f"{gx},{gy}"] = 1
    reserved = {hq, (5, 13), (1, 1), (7, 1), (13, 1)} | {
        (int(k.split(",")[0]), int(k.split(",")[1])) for k in cells
    }
    brick_p = min(0.32, 0.22 + wave * 0.02)
    for gx in range(1, GRID - 1):
        for gy in range(2, GRID - 2):
            if (gx, gy) in reserved:
                continue
            r = random.random()
            if r < brick_p:
                cells[f"{gx},{gy}"] = 1
            elif r < brick_p + 0.07:
                cells[f"{gx},{gy}"] = 2
            elif r < brick_p + 0.16:
                cells[f"{gx},{gy}"] = 3
    return cells


def _new_enemy(x, y):
    return {"x": x, "y": y, "dx": 0, "dy": 1, "cd": random.uniform(0.5, 1.1)}


def _cell_hits(x, y, cells, solid=(1, 2), r=0.34):
    res = []
    for gx in range(max(0, int(x - r)), min(GRID, int(x + r) + 1)):
        for gy in range(max(0, int(y - r)), min(GRID, int(y + r) + 1)):
            key = f"{gx},{gy}"
            if cells.get(key) in solid:
                if abs(x - (gx + 0.5)) < 0.5 + r and abs(y - (gy + 0.5)) < 0.5 + r:
                    res.append(key)
    return res


def _move_tank(t_obj, dx, dy, spd, dt, cells, others):
    if dx or dy:
        t_obj["dx"], t_obj["dy"] = dx, dy
    nx = max(0.45, min(GRID - 0.45, t_obj["x"] + dx * spd * dt))
    ny = max(0.45, min(GRID - 0.45, t_obj["y"] + dy * spd * dt))
    if _cell_hits(nx, ny, cells):
        return False
    if abs(nx - 7.5) < 0.82 and abs(ny - 13.5) < 0.82:
        return False
    if any(o is not t_obj and abs(nx - o["x"]) < 0.72 and abs(ny - o["y"]) < 0.72 for o in others):
        return False
    t_obj["x"], t_obj["y"] = nx, ny
    return True


def play(ctx):
    ui, snd, t = ctx["ui"], ctx["snd"], ctx["t"]
    emergency_exit = ctx["emergency_exit"]
    screen, W, H = ui.screen, ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")

    saved = _load_state()
    if saved:
        cells, player, enemies = saved["cells"], saved["player"], saved["enemies"]
        bonuses, wave, lives, score = saved["bonuses"], saved["wave"], saved["lives"], saved["score"]
        timers = saved["timers"]
        paused, restored = True, True
    else:
        wave, lives, score = 1, 3, 0
        cells = _build_map(wave)
        player = {"x": 5.5, "y": 13.5, "dx": 0, "dy": -1, "cd": 0.0}
        enemies = [_new_enemy(1.5, 1.5), _new_enemy(7.5, 1.5), _new_enemy(13.5, 1.5)]
        bonuses = []
        timers = {"speed": 0.0, "shield": 2.0, "freeze": 0.0}
        paused, restored = False, False

    bullets, left_to_spawn = [], max(3, 5 + wave * 2 - len(enemies))
    spawn_cd, game_over, fail_reason = 1.5, False, ""
    clock = pygame.time.Clock()

    def do_save():
        if not game_over:
            _save_state({
                "cells": cells, "player": player, "enemies": enemies,
                "bonuses": bonuses, "wave": wave, "lives": lives,
                "score": score, "timers": timers,
                "left_to_spawn": left_to_spawn, "spawn_cd": spawn_cd,
            })

    while True:
        dt = min(0.05, clock.tick(ui.hw["fps"]) / 1000.0)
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
            for k in timers:
                timers[k] = max(0.0, timers[k] - dt)
            player["cd"] = max(0.0, player["cd"] - dt)

            dx = int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(keys[pygame.K_LEFT] or keys[pygame.K_a])
            dy = int(keys[pygame.K_DOWN] or keys[pygame.K_s]) - int(keys[pygame.K_UP] or keys[pygame.K_w])
            if dx:
                dy = 0
            p_spd = 5.4 if timers["speed"] > 0 else 3.6
            if dx or dy:
                _move_tank(player, dx, dy, p_spd, dt, cells, enemies)
            if keys[pygame.K_SPACE] and player["cd"] <= 0.0:
                snd.key.play()
                bullets.append({"x": player["x"], "y": player["y"], "dx": player["dx"], "dy": player["dy"], "own": True})
                player["cd"] = 0.28

            for bn in bonuses[:]:
                bn["ttl"] -= dt
                if bn["ttl"] <= 0:
                    bonuses.remove(bn)
                elif abs(player["x"] - bn["x"]) < 0.65 and abs(player["y"] - bn["y"]) < 0.65:
                    snd.radio_tune.play()
                    timers[bn["kind"]] = 7.0
                    score += 50
                    bonuses.remove(bn)

            spawn_cd -= dt
            if left_to_spawn > 0 and len(enemies) < 4 and spawn_cd <= 0.0:
                sx, sy = random.choice([(1.5, 1.5), (7.5, 1.5), (13.5, 1.5)])
                if not any(abs(sx - o["x"]) < 0.9 and abs(sy - o["y"]) < 0.9 for o in enemies + [player]):
                    enemies.append(_new_enemy(sx, sy))
                    left_to_spawn -= 1
                    spawn_cd = 2.2

            if timers["freeze"] <= 0:
                for en in enemies:
                    moved = _move_tank(en, en["dx"], en["dy"], 2.1 + wave * 0.15, dt, cells, enemies + [player])
                    if not moved or random.random() < 0.9 * dt:
                        en["dx"], en["dy"] = random.choice(DIRS)
                    en["cd"] -= dt
                    if en["cd"] <= 0.0:
                        bullets.append({"x": en["x"], "y": en["y"], "dx": en["dx"], "dy": en["dy"], "own": False})
                        en["cd"] = max(0.7, 1.7 - wave * 0.08)

            for b in bullets[:]:
                b["x"] += b["dx"] * 10.5 * dt
                b["y"] += b["dy"] * 10.5 * dt
                if not (0.0 < b["x"] < GRID and 0.0 < b["y"] < GRID):
                    bullets.remove(b)
                    continue
                hits = _cell_hits(b["x"], b["y"], cells, solid=(1, 2), r=0.12)
                if hits:
                    if cells.get(hits[0]) == 1:
                        del cells[hits[0]]
                    bullets.remove(b)
                    continue
                if abs(b["x"] - 7.5) < 0.48 and abs(b["y"] - 13.5) < 0.48:
                    bullets.remove(b)
                    game_over, fail_reason = True, "hq"
                    _clear_save()
                    snd.error.play()
                    continue
                if b["own"]:
                    for en in enemies[:]:
                        if abs(b["x"] - en["x"]) < 0.44 and abs(b["y"] - en["y"]) < 0.44:
                            snd.enter.play()
                            score += 100
                            if random.random() < 0.35 and len(bonuses) < 2:
                                bonuses.append({"x": en["x"], "y": en["y"], "kind": random.choice(BONUS_KINDS), "ttl": 10.0})
                            enemies.remove(en)
                            bullets.remove(b)
                            break
                elif abs(b["x"] - player["x"]) < 0.42 and abs(b["y"] - player["y"]) < 0.42:
                    bullets.remove(b)
                    if timers["shield"] <= 0:
                        snd.error.play()
                        lives -= 1
                        player.update({"x": 5.5, "y": 13.5, "dx": 0, "dy": -1})
                        timers["shield"] = 2.5
                        if lives <= 0:
                            game_over, fail_reason = True, "lives"
                            _clear_save()

            if not enemies and left_to_spawn == 0 and not game_over:
                snd.radio_tune.play()
                wave += 1
                score += 250
                cells = _build_map(wave)
                bullets.clear()
                bonuses.clear()
                left_to_spawn = 5 + wave * 2

        # ===== Отрисовка =====
        screen.fill(BG_COLOR)
        mx, my, step_y = int(W * 0.06), int(H * 0.05), ui.font_size + 8
        ui.draw_text("STEEL FRONTIER // BATTLE CITY" if is_en else GAME_TITLE, mx, my)
        ui.draw_clock_widget(mx, my)

        fx, fy = int(W * 0.06), int(H * 0.13)
        fw, fh = int(W * 0.88), int(H * 0.76)
        pygame.draw.rect(screen, DARK_GREEN, (fx, fy, fw, fh), 2)
        side = min(fw, fh)
        ox, oy, cs = fx + (fw - side) // 2, fy + (fh - side) // 2, side / GRID
        pygame.draw.rect(screen, DARK_GREEN, (ox, oy, side, side), 1)

        def px(gx):
            return int(ox + gx * cs)

        def py(gy):
            return int(oy + gy * cs)

        # Стены (кирпич/бетон); кусты пропускаем — рисуются позже поверх танков
        for key, kind in cells.items():
            if kind == 3:
                continue
            gx, gy = map(int, key.split(","))
            r = pygame.Rect(px(gx) + 1, py(gy) + 1, int(cs) - 2, int(cs) - 2)
            if kind == 1:
                pygame.draw.rect(screen, (180, 95, 45), r)
                pygame.draw.line(screen, BG_COLOR, (r.left, r.centery), (r.right, r.centery), 1)
            else:
                pygame.draw.rect(screen, DIM_GREEN, r)
                pygame.draw.rect(screen, GREEN, r, 1)

        # Штаб
        hq_r = pygame.Rect(px(7) + 2, py(13) + 2, int(cs) - 4, int(cs) - 4)
        hq_col = (255, 70, 60) if fail_reason == "hq" else (255, 195, 45)
        pygame.draw.polygon(screen, hq_col, [
            (hq_r.centerx, hq_r.top + 2), (hq_r.right - 2, hq_r.centery),
            (hq_r.centerx, hq_r.bottom - 2), (hq_r.left + 2, hq_r.centery),
        ], 2)
        pygame.draw.line(screen, hq_col, (hq_r.left + 3, hq_r.centery - 2), (hq_r.right - 3, hq_r.centery - 2), 2)

        def draw_tank(t_obj, col):
            cx, cy, s = px(t_obj["x"]), py(t_obj["y"]), max(8, int(cs * 0.36))
            pygame.draw.rect(screen, col, (cx - s, cy - s, s * 2, s * 2), 2)
            pygame.draw.line(
                screen, col,
                (cx, cy),
                (cx + int(t_obj["dx"] * s * 1.45), cy + int(t_obj["dy"] * s * 1.45)),
                3,
            )

        draw_tank(player, GREEN)
        if timers["shield"] > 0:
            pygame.draw.circle(screen, GREEN, (px(player["x"]), py(player["y"])), int(cs * 0.52), 1)
        for en in enemies:
            draw_tank(en, DIM_GREEN if timers["freeze"] > 0 else (255, 70, 60))

        # Кусты рисуются поверх танков и скрывают их
        for key, kind in cells.items():
            if kind != 3:
                continue
            gx, gy = map(int, key.split(","))
            x0, y0, s = px(gx), py(gy), int(cs)
            pygame.draw.rect(screen, DARK_GREEN, (x0 + 2, y0 + 2, s - 4, s - 4))
            for i in range(3, s - 2, 5):
                pygame.draw.line(screen, GREEN, (x0 + i, y0 + 3), (x0 + i - 2, y0 + s - 3), 1)

        # Бонусы
        tags = {"speed": "S", "shield": "O", "freeze": "F"}
        for bn in bonuses:
            bx, by = px(bn["x"]), py(bn["y"])
            pygame.draw.rect(screen, (255, 195, 45), (bx - 9, by - 9, 18, 18), 1)
            ui.draw_text(tags[bn["kind"]], bx - 4, by - 8, (255, 195, 45), ui.small_font)

        # Снаряды
        for b in bullets:
            col = (255, 195, 45) if b["own"] else (255, 70, 60)
            pygame.draw.rect(screen, col, (px(b["x"]) - 2, py(b["y"]) - 2, 5, 5))

        buffs = " ".join(k[0].upper() for k, v in timers.items() if v > 0)
        hud = (
            f"SCORE: {score} | WAVE: {wave} | LIVES: {'▲ ' * max(0, lives)} | {buffs}"
            if is_en else
            f"СЧЁТ: {score} | ВОЛНА: {wave} | ЖИЗНИ: {'▲ ' * max(0, lives)} | {buffs}"
        )
        ui.draw_text(hud, mx, my + step_y, DIM_GREEN, ui.small_font)

        if paused:
            msg = (
                "SAVED BATTLE RESTORED — PRESS [P]" if (is_en and restored) else
                ("БОЙ ВОССТАНОВЛЕН — НАЖМИТЕ [P / З]" if restored else ("PAUSED [P]" if is_en else "ПАУЗА [P / З]"))
            )
            ui.draw_text(msg, int(W * 0.33), int(H * 0.50), (255, 195, 45), ui.small_font)
        elif game_over:
            msg = (
                ("HQ DESTROYED! [ENTER]" if fail_reason == "hq" else "TANK LOST! [ENTER]")
                if is_en else
                ("ШТАБ УНИЧТОЖЕН! [ENTER]" if fail_reason == "hq" else "ТАНК ПОДБИТ! [ENTER]")
            )
            ui.draw_text(msg, int(W * 0.34), int(H * 0.50), (255, 70, 60), ui.small_font)

        hint = (
            "WASD/ARROWS: MOVE | SPACE: FIRE | P: PAUSE | ESC: SAVE & EXIT"
            if is_en else
            "WASD/СТРЕЛКИ: ХОД | ПРОБЕЛ: ОГОНЬ | P(З): ПАУЗА | ESC: СОХР. И ВЫХОД"
        )
        ui.draw_text(hint, mx, H - step_y * 1.4, DARK_GREEN, ui.small_font)
        ui.draw_scanlines()
        pygame.display.flip()