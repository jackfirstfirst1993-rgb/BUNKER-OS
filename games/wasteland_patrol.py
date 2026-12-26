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

GAME_ID = "PATROL"
GAME_TITLE = "ГОЛОДИСК #06: WASTELAND PATROL"
GAME_TITLE_EN = "HOLOTAPE #06: WASTELAND PATROL"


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
    road_y = int(H * 0.78)

    def reset_state():
        return {
            "rx": float(W * 0.22),
            "ry": float(road_y),
            "vy": 0.0,
            "ground": True,
            "obs": [],
            "drones": [],
            "bullets": [],
            "obs_t": 1.4,
            "drone_t": 2.8,
            "dist": 0.0,
            "score": 0,
            "wheel": 0.0,
            "over": False,
            "checked_hs": False,
            "ruins": [[i * (W // 6), random.randint(50, int(H * 0.22))] for i in range(8)],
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
            spd = (W * 0.32) + min(W * 0.20, st["dist"] * 0.04)
            if keys[pygame.K_RIGHT]:
                spd *= 1.35
                st["rx"] = min(W * 0.36, st["rx"] + W * 0.14 * dt)
            elif keys[pygame.K_LEFT]:
                spd *= 0.72
                st["rx"] = max(mx + 60, st["rx"] - W * 0.14 * dt)
            else:
                target_rx = W * 0.22
                if st["rx"] > target_rx:
                    st["rx"] = max(target_rx, st["rx"] - W * 0.06 * dt)
                elif st["rx"] < target_rx:
                    st["rx"] = min(target_rx, st["rx"] + W * 0.06 * dt)

            st["dist"] += spd * dt * 0.1
            st["wheel"] += spd * dt * 0.06
            if not st["ground"]:
                st["vy"] += H * 1.85 * dt
                st["ry"] += st["vy"] * dt
                if st["ry"] >= road_y:
                    st["ry"] = float(road_y)
                    st["vy"] = 0.0
                    st["ground"] = True

            for item in st["ruins"]:
                item[0] -= spd * 0.25 * dt
                if item[0] < -110:
                    item[0] = W + 30
                    item[1] = random.randint(50, int(H * 0.22))

            st["obs_t"] -= dt
            if st["obs_t"] <= 0:
                st["obs"].append({"x": float(W + 40), "kind": random.choice(["CRATER", "ROCK", "ROCK"])})
                st["obs_t"] = random.uniform(1.3, 2.3)

            st["drone_t"] -= dt
            if st["drone_t"] <= 0:
                st["drones"].append({"x": float(W + 40), "y": float(random.randint(top_y + 40, int(H * 0.36))), "vx": -random.uniform(W * 0.16, W * 0.24), "ph": random.uniform(0, 6.28)})
                st["drone_t"] = random.uniform(2.5, 4.5)

            for b in st["bullets"][:]:
                b["x"] += b["vx"] * dt
                b["y"] += b["vy"] * dt
                if b["x"] > W or b["y"] < top_y:
                    st["bullets"].remove(b)

            for d in st["drones"][:]:
                d["x"] += d["vx"] * dt
                d["ph"] += 4.0 * dt
                d["y"] += math.sin(d["ph"]) * 40 * dt
                hit = False
                for b in st["bullets"][:]:
                    if abs(b["x"] - d["x"]) < 28 and abs(b["y"] - d["y"]) < 18:
                        st["bullets"].remove(b)
                        hit = True
                        st["score"] += 100
                        snd_error.play()
                        break
                if hit or d["x"] < -60:
                    st["drones"].remove(d)

            r_rect = pygame.Rect(int(st["rx"] - 34), int(st["ry"] - 34), 68, 28)
            for ob in st["obs"][:]:
                ob["x"] -= spd * dt
                if ob["kind"] == "ROCK":
                    destroyed = False
                    for b in st["bullets"][:]:
                        if ob["x"] <= b["x"] <= ob["x"] + 42 and road_y - 40 <= b["y"] <= road_y:
                            st["bullets"].remove(b)
                            destroyed = True
                            st["score"] += 50
                            snd_error.play()
                            break
                    if destroyed:
                        st["obs"].remove(ob)
                        continue
                    if r_rect.colliderect(pygame.Rect(int(ob["x"] + 4), road_y - 32, 34, 32)):
                        snd_error.play()
                        st["over"] = True
                else:
                    if st["ground"] and (ob["x"] + 12 < st["rx"] < ob["x"] + 50):
                        snd_error.play()
                        st["over"] = True
                if ob["x"] < -80 and ob in st["obs"]:
                    st["obs"].remove(ob)
        else:
            if not st["checked_hs"]:
                st["checked_hs"] = True
                total_pts = int(st["score"] + st["dist"])
                st["score"] = total_pts
                if is_new_highscore(GAME_ID, total_pts):
                    initials = arcade_initials_screen(ctx, "WASTELAND PATROL", total_pts)
                    record_highscore(GAME_ID, initials, total_pts)
                    log_event(f"ГОЛОДИСК WASTELAND PATROL: НОВЫЙ РЕКОРД {total_pts} [{initials}]")

        screen.fill(BG)
        draw_text("HOLOTAPE // WASTELAND PATROL", mx, int(H * 0.05), GREEN)
        hud_dist = (
            f"DISTANCE: {int(st['dist'])} M   |   SCORE: {st['score']}"
            if is_en else
            f"ДИСТАНЦИЯ: {int(st['dist'])} М   |   СЧЁТ: {st['score']}"
        )
        draw_text(hud_dist, int(W * 0.56), int(H * 0.05), GREEN)
        pygame.draw.line(screen, DARK_GREEN, (mx, top_y), (W - mx, top_y), 2)
        for rx_bg, rh_bg in st["ruins"]:
            pygame.draw.rect(screen, DARK_GREEN, (int(rx_bg), road_y - rh_bg, 80, rh_bg), 1)
        pygame.draw.line(screen, GREEN, (mx, road_y), (W - mx, road_y), 2)
        pygame.draw.line(screen, DARK_GREEN, (mx, road_y + 38), (W - mx, road_y + 38), 2)

        for ob in st["obs"]:
            ix = int(ob["x"])
            if ob["kind"] == "CRATER":
                pygame.draw.rect(screen, BG, (ix, road_y - 2, 62, 42))
                pygame.draw.lines(screen, GREEN, False, [(ix, road_y), (ix + 14, road_y + 30), (ix + 48, road_y + 30), (ix + 62, road_y)], 2)
            else:
                pts = [(ix, road_y), (ix + 10, road_y - 32), (ix + 30, road_y - 36), (ix + 42, road_y)]
                pygame.draw.polygon(screen, DARK_GREEN, pts)
                pygame.draw.polygon(screen, AMBER, pts, 2)

        for d in st["drones"]:
            ix, iy = int(d["x"]), int(d["y"])
            pygame.draw.ellipse(screen, RED, (ix - 20, iy - 9, 40, 18), 2)
            pygame.draw.line(screen, GREEN, (ix - 28, iy - 13), (ix + 28, iy - 13), 2)
        for b in st["bullets"]:
            pygame.draw.circle(screen, GREEN, (int(b["x"]), int(b["y"])), 4)

        rx, ry = int(st["rx"]), int(st["ry"])
        hull = [(rx - 42, ry - 13), (rx - 34, ry - 32), (rx + 16, ry - 32), (rx + 44, ry - 17), (rx + 44, ry - 11), (rx - 42, ry - 11)]
        pygame.draw.polygon(screen, DARK_GREEN, hull)
        pygame.draw.polygon(screen, GREEN, hull, 2)
        pygame.draw.rect(screen, GREEN, (rx - 12, ry - 41, 22, 9), 2)
        for off in (-26, 0, 26):
            bnc = int(math.sin(st["wheel"] + off) * 2) if st["ground"] else 0
            pygame.draw.circle(screen, BG, (rx + off, ry - 8 + bnc), 8)
            pygame.draw.circle(screen, GREEN, (rx + off, ry - 8 + bnc), 8, 2)

        hint_ctrl = (
            "←/→: SPEED | ↑: JUMP | SPACE: FIRE | R: RESTART | ESC: EJECT HOLOTAPE"
            if is_en else
            "←/→: СКОРОСТЬ | ↑: ПРЫЖОК | ПРОБЕЛ: ОГОНЬ | R: ЗАНОВО | ESC: ИЗВЛЕЧЬ ГОЛОДИСК"
        )
        draw_text(hint_ctrl, mx, int(H * 0.93), DARK_GREEN, small_font)
        if st["over"]:
            mw, mh = int(W * 0.46), int(H * 0.22)
            bx, by = (W - mw) // 2, (H - mh) // 2
            pygame.draw.rect(screen, BG, (bx, by, mw, mh))
            pygame.draw.rect(screen, RED, (bx, by, mw, mh), 3)
            draw_text("ROVER DESTROYED" if is_en else "ВЕЗДЕХОД УНИЧТОЖЕН", bx + 28, by + 20, RED)
            draw_text(f"FINAL SCORE: {st['score']}" if is_en else f"ИТОГОВЫЙ СЧЁТ: {st['score']}", bx + 28, by + 60, GREEN)
            draw_text("R: NEW PATROL   |   ESC: EXIT" if is_en else "R: НОВЫЙ ПАТРУЛЬ   |   ESC: ВЫХОД", bx + 28, by + mh - 34, DIM_GREEN, small_font)

        draw_scanlines()
        pygame.display.flip()

        for event in pygame.event.get():
            if _handle_global_event(event, emergency_exit):
                continue
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    snd_key.play()
                    return
                elif event.key == pygame.K_UP and st["ground"] and not st["over"]:
                    snd_tune.play()
                    st["vy"] = -H * 0.74
                    st["ground"] = False
                elif event.key == pygame.K_SPACE and not st["over"] and len(st["bullets"]) < 6:
                    snd_key.play()
                    st["bullets"].append({"x": st["rx"] + 46, "y": st["ry"] - 20, "vx": W * 0.68, "vy": 0.0})
                    st["bullets"].append({"x": st["rx"], "y": st["ry"] - 36, "vx": 0.0, "vy": -H * 0.85})
                elif event.key == pygame.K_r and st["over"]:
                    snd_enter.play()
                    st = reset_state()