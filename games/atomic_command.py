import math
import time
import random
import pygame
from modules.shelter import (
    VAULT,
    is_new_highscore,
    record_highscore,
    arcade_initials_screen,
    _handle_global_event,
)

GAME_ID = "ATOMIC"
GAME_TITLE = "ГОЛОДИСК #01: ATOMIC COMMAND"
GAME_TITLE_EN = "HOLOTAPE #01: ATOMIC COMMAND"


def play(ctx):
    screen = ctx["screen"]
    W, H = ctx["WIDTH"], ctx["HEIGHT"]
    GREEN, DIM_GREEN, DARK_GREEN, BG = ctx["GREEN"], ctx["DIM_GREEN"], ctx["DARK_GREEN"], ctx["BG_COLOR"]
    AMBER, RED = (255, 195, 45), (255, 70, 60)
    small_font = ctx["small_font"]
    draw_text, draw_scanlines = ctx["draw_text"], ctx["draw_scanlines"]
    snd_key, snd_enter, snd_error, snd_tune = ctx["snd_key"], ctx["snd_enter"], ctx["snd_error"], ctx["snd_radio_tune"]
    log_event, emergency_exit = ctx["log_event"], ctx["emergency_exit"]
    is_en = (ctx["t"].lang_code == "en")
    mx = int(W * 0.05)
    top_y = int(H * 0.12)
    ground_y = int(H * 0.86)

    def reset_state():
        return {
            "cities": [
                {"x": int(W * 0.16), "name": "SECTOR ALPHA" if is_en else "СЕКТОР АЛЬФА", "alive": True},
                {"x": int(W * 0.33), "name": "SECTOR BETA" if is_en else "СЕКТОР БЕТА", "alive": True},
                {"x": int(W * 0.67), "name": "SECTOR GAMMA" if is_en else "СЕКТОР ГАММА", "alive": True},
                {"x": int(W * 0.84), "name": "VAULT 01" if is_en else "БУНКЕР 01", "alive": True},
            ],
            "cx": float(W // 2),
            "cy": float(H // 2),
            "enemies": [],
            "inters": [],
            "exps": [],
            "wave": 1,
            "score": 0,
            "to_spawn": 8,
            "spawn_t": 1.0,
            "over": False,
            "checked_hs": False,
        }

    st = reset_state()
    clock = pygame.time.Clock()
    VAULT.last_tick = time.time()
    target_fps = ctx["ui"].hw["arcade_fps"]

    while True:
        dt = clock.tick(target_fps) / 1000.0
        VAULT.step(ctx, background=True)
        keys = pygame.key.get_pressed()
        if not st["over"]:
            spd = W * 0.45 * dt
            if keys[pygame.K_LEFT]:
                st["cx"] = max(mx + 20, st["cx"] - spd)
            if keys[pygame.K_RIGHT]:
                st["cx"] = min(W - mx - 20, st["cx"] + spd)
            if keys[pygame.K_UP]:
                st["cy"] = max(top_y + 20, st["cy"] - spd)
            if keys[pygame.K_DOWN]:
                st["cy"] = min(ground_y - 25, st["cy"] + spd)

            if st["to_spawn"] > 0:
                st["spawn_t"] -= dt
                if st["spawn_t"] <= 0:
                    alive_c = [c["x"] for c in st["cities"] if c["alive"]] + [W // 2]
                    tx = float(random.choice(alive_c))
                    sx = float(random.randint(mx + 30, W - mx - 30))
                    sy = float(top_y + 6)
                    dx, dy = tx - sx, float(ground_y) - sy
                    dist = max(1.0, math.hypot(dx, dy))
                    v = (H * 0.045) + min(H * 0.14, st["score"] * 0.035) + (st["wave"] - 1) * 5
                    st["enemies"].append({"sx": sx, "sy": sy, "x": sx, "y": sy, "vx": dx / dist * v, "vy": dy / dist * v})
                    st["to_spawn"] -= 1
                    st["spawn_t"] = max(0.55, 2.4 - min(1.4, st["score"] * 0.0005))

            for it in st["inters"][:]:
                prev_d = math.hypot(it["tx"] - it["x"], it["ty"] - it["y"])
                it["x"] += it["vx"] * dt
                it["y"] += it["vy"] * dt
                new_d = math.hypot(it["tx"] - it["x"], it["ty"] - it["y"])
                if new_d >= prev_d or new_d < 8:
                    snd_error.play()
                    st["exps"].append({"x": it["tx"], "y": it["ty"], "r": 4.0, "max_r": W * 0.055, "grow": True, "enemy": False})
                    st["inters"].remove(it)

            for ex in st["exps"][:]:
                if ex["grow"]:
                    ex["r"] += W * 0.14 * dt
                    if ex["r"] >= ex["max_r"]:
                        ex["grow"] = False
                else:
                    ex["r"] -= W * 0.10 * dt
                    if ex["r"] <= 2:
                        st["exps"].remove(ex)

            for em in st["enemies"][:]:
                em["x"] += em["vx"] * dt
                em["y"] += em["vy"] * dt
                hit = any(not ex["enemy"] and math.hypot(em["x"] - ex["x"], em["y"] - ex["y"]) <= ex["r"] for ex in st["exps"])
                if hit:
                    snd_error.play()
                    st["score"] += 25 * st["wave"]
                    st["exps"].append({"x": em["x"], "y": em["y"], "r": 4.0, "max_r": W * 0.035, "grow": True, "enemy": False})
                    st["enemies"].remove(em)
                    continue
                if em["y"] >= ground_y:
                    snd_error.play()
                    st["exps"].append({"x": em["x"], "y": float(ground_y), "r": 4.0, "max_r": W * 0.045, "grow": True, "enemy": True})
                    for c in st["cities"]:
                        if c["alive"] and abs(c["x"] - em["x"]) < W * 0.055:
                            c["alive"] = False
                    st["enemies"].remove(em)

            if not any(c["alive"] for c in st["cities"]):
                st["over"] = True
            if not st["over"] and st["to_spawn"] == 0 and not st["enemies"]:
                st["score"] += sum(100 for c in st["cities"] if c["alive"])
                st["wave"] += 1
                st["to_spawn"] = 7 + st["wave"] * 2
                st["spawn_t"] = 1.4
        else:
            if not st["checked_hs"]:
                st["checked_hs"] = True
                if is_new_highscore(GAME_ID, st["score"]):
                    initials = arcade_initials_screen(ctx, "ATOMIC COMMAND", st["score"])
                    record_highscore(GAME_ID, initials, st["score"])
                    log_event(f"ГОЛОДИСК ATOMIC COMMAND: НОВЫЙ РЕКОРД {st['score']} [{initials}]")

        screen.fill(BG)
        draw_text("HOLOTAPE // ATOMIC COMMAND", mx, int(H * 0.05), GREEN)
        hud_score = f"WAVE: {st['wave']}   |   SCORE: {st['score']}" if is_en else f"ВОЛНА: {st['wave']}   |   СЧЁТ: {st['score']}"
        draw_text(hud_score, int(W * 0.62), int(H * 0.05), GREEN)
        pygame.draw.line(screen, DARK_GREEN, (mx, top_y), (W - mx, top_y), 2)
        pygame.draw.line(screen, GREEN, (mx, ground_y), (W - mx, ground_y), 2)
        tx = W // 2
        pygame.draw.polygon(screen, GREEN, [(tx - 22, ground_y), (tx + 22, ground_y), (tx + 9, ground_y - 16), (tx - 9, ground_y - 16)], 2)

        dest_lbl = "DESTROYED" if is_en else "УНИЧТОЖЕНО"
        for c in st["cities"]:
            if c["alive"]:
                pygame.draw.rect(screen, DARK_GREEN, (c["x"] - 28, ground_y - 24, 56, 24))
                pygame.draw.rect(screen, GREEN, (c["x"] - 28, ground_y - 24, 56, 24), 2)
                draw_text(c["name"], c["x"] - small_font.size(c["name"])[0] // 2, ground_y + 6, DIM_GREEN, small_font)
            else:
                pygame.draw.line(screen, RED, (c["x"] - 24, ground_y - 4), (c["x"] + 24, ground_y - 4), 2)
                draw_text(dest_lbl, c["x"] - small_font.size(dest_lbl)[0] // 2, ground_y + 6, RED, small_font)

        for em in st["enemies"]:
            pygame.draw.line(screen, DIM_GREEN, (int(em["sx"]), int(em["sy"])), (int(em["x"]), int(em["y"])), 1)
            pygame.draw.circle(screen, AMBER, (int(em["x"]), int(em["y"])), 4)
        for it in st["inters"]:
            pygame.draw.line(screen, GREEN, (int(it["sx"]), int(it["sy"])), (int(it["x"]), int(it["y"])), 1)
            pygame.draw.circle(screen, GREEN, (int(it["x"]), int(it["y"])), 3)
        for ex in st["exps"]:
            pygame.draw.circle(screen, RED if ex["enemy"] else GREEN, (int(ex["x"]), int(ex["y"])), int(ex["r"]), 2)

        cx, cy = int(st["cx"]), int(st["cy"])
        pygame.draw.circle(screen, GREEN, (cx, cy), 12, 1)
        pygame.draw.line(screen, GREEN, (cx - 18, cy), (cx + 18, cy), 1)
        pygame.draw.line(screen, GREEN, (cx, cy - 18), (cx, cy + 18), 1)
        hint_ctrl = (
            "ARROWS: AIM | SPACE: FIRE | R: RESTART | ESC: EJECT HOLOTAPE"
            if is_en else
            "СТРЕЛКИ: ПРИЦЕЛ | ПРОБЕЛ: ОГОНЬ | R: ЗАНОВО | ESC: ИЗВЛЕЧЬ ГОЛОДИСК"
        )
        draw_text(hint_ctrl, mx, int(H * 0.93), DARK_GREEN, small_font)

        if st["over"]:
            mw, mh = int(W * 0.46), int(H * 0.22)
            bx, by = (W - mw) // 2, (H - mh) // 2
            pygame.draw.rect(screen, BG, (bx, by, mw, mh))
            pygame.draw.rect(screen, RED, (bx, by, mw, mh), 3)
            draw_text("ALL SECTORS DESTROYED" if is_en else "ВСЕ СЕКТОРЫ УНИЧТОЖЕНЫ", bx + 28, by + 20, RED)
            draw_text(f"FINAL SCORE: {st['score']}" if is_en else f"ИТОГОВЫЙ СЧЁТ: {st['score']}", bx + 28, by + 60, GREEN)
            draw_text("R: NEW ATTEMPT   |   ESC: EXIT" if is_en else "R: НОВАЯ ПОПЫТКА   |   ESC: ВЫХОД", bx + 28, by + mh - 34, DIM_GREEN, small_font)

        draw_scanlines()
        pygame.display.flip()

        for event in pygame.event.get():
            if _handle_global_event(event, emergency_exit):
                continue
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    snd_key.play()
                    return
                elif event.key == pygame.K_SPACE and not st["over"] and len(st["inters"]) < 3:
                    snd_tune.play()
                    sx, sy = float(W // 2), float(ground_y - 16)
                    dx, dy = st["cx"] - sx, st["cy"] - sy
                    dist = max(1.0, math.hypot(dx, dy))
                    spd_i = H * 0.72
                    st["inters"].append({"sx": sx, "sy": sy, "x": sx, "y": sy, "tx": st["cx"], "ty": st["cy"], "vx": dx / dist * spd_i, "vy": dy / dist * spd_i})
                elif event.key == pygame.K_r and st["over"]:
                    snd_enter.play()
                    st = reset_state()

