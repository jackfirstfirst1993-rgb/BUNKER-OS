import os
import json
import random
import pygame
from core.ui import GREEN, DIM_GREEN, DARK_GREEN, BG_COLOR
from core.system import SAVES_DIR

GAME_ID = "minesweeper"
GAME_TITLE = "ГОЛОДИСК #04: САПЁР ПУСТОШИ"
GAME_TITLE_EN = "HOLOTAPE #04: MINEFIELD"
SAVE_FILE = os.path.join(SAVES_DIR, "mines_autosave.json")

COLS, ROWS, MINES = 12, 12, 18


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


def _new_board(safe_r, safe_c):
    mines = [[0] * COLS for _ in range(ROWS)]
    placed = 0
    while placed < MINES:
        r = random.randint(0, ROWS - 1)
        c = random.randint(0, COLS - 1)
        if abs(r - safe_r) <= 1 and abs(c - safe_c) <= 1:
            continue
        if not mines[r][c]:
            mines[r][c] = 1
            placed += 1
    nums = [[0] * COLS for _ in range(ROWS)]
    for r in range(ROWS):
        for c in range(COLS):
            if mines[r][c]:
                nums[r][c] = -1
            else:
                cnt = 0
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < ROWS and 0 <= nc < COLS and mines[nr][nc]:
                            cnt += 1
                nums[r][c] = cnt
    return mines, nums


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
        mines = saved["mines"]
        nums = saved["nums"]
        state = saved["state"]  # 0=closed, 1=open, 2=flag
        first_move = saved["first_move"]
        elapsed = saved["elapsed"]
        cur_r, cur_c = saved["cur_r"], saved["cur_c"]
    else:
        mines = [[0] * COLS for _ in range(ROWS)]
        nums = [[0] * COLS for _ in range(ROWS)]
        state = [[0] * COLS for _ in range(ROWS)]
        first_move = True
        elapsed = 0.0
        cur_r, cur_c = ROWS // 2, COLS // 2

    game_over = False
    victory = False
    final_score = 0
    clock = pygame.time.Clock()

    def reveal(r, c):
        stack = [(r, c)]
        while stack:
            cr, cc = stack.pop()
            if not (0 <= cr < ROWS and 0 <= cc < COLS):
                continue
            if state[cr][cc] != 0:
                continue
            state[cr][cc] = 1
            if nums[cr][cc] == 0:
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if dr or dc:
                            stack.append((cr + dr, cc + dc))

    def check_win():
        for r in range(ROWS):
            for c in range(COLS):
                if not mines[r][c] and state[r][c] != 1:
                    return False
        return True

    while True:
        dt = clock.tick(ui.hw["fps"]) / 1000.0
        if not first_move and not game_over and not victory:
            elapsed += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                if not game_over and not victory and not first_move:
                    _save_state({"mines": mines, "nums": nums, "state": state, "first_move": first_move, "elapsed": elapsed, "cur_r": cur_r, "cur_c": cur_c})
                emergency_exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F12:
                    if not game_over and not victory and not first_move:
                        _save_state({"mines": mines, "nums": nums, "state": state, "first_move": first_move, "elapsed": elapsed, "cur_r": cur_r, "cur_c": cur_c})
                    emergency_exit()
                elif event.key == pygame.K_ESCAPE:
                    snd.key.play()
                    if not game_over and not victory and not first_move:
                        _save_state({"mines": mines, "nums": nums, "state": state, "first_move": first_move, "elapsed": elapsed, "cur_r": cur_r, "cur_c": cur_c})
                    return final_score
                elif game_over or victory:
                    if event.key == pygame.K_RETURN:
                        snd.enter.play()
                        return final_score
                else:
                    if event.key == pygame.K_UP:
                        snd.key.play()
                        cur_r = (cur_r - 1) % ROWS
                    elif event.key == pygame.K_DOWN:
                        snd.key.play()
                        cur_r = (cur_r + 1) % ROWS
                    elif event.key == pygame.K_LEFT:
                        snd.key.play()
                        cur_c = (cur_c - 1) % COLS
                    elif event.key == pygame.K_RIGHT:
                        snd.key.play()
                        cur_c = (cur_c + 1) % COLS
                    elif event.key == pygame.K_SPACE:
                        if state[cur_r][cur_c] == 0:
                            snd.key.play()
                            state[cur_r][cur_c] = 2
                        elif state[cur_r][cur_c] == 2:
                            snd.key.play()
                            state[cur_r][cur_c] = 0
                    elif event.key == pygame.K_RETURN:
                        if state[cur_r][cur_c] == 2:
                            continue
                        if first_move:
                            mines, nums = _new_board(cur_r, cur_c)
                            first_move = False
                        if mines[cur_r][cur_c]:
                            snd.error.play()
                            game_over = True
                            _clear_save()
                            for r in range(ROWS):
                                for c in range(COLS):
                                    if mines[r][c]:
                                        state[r][c] = 1
                        else:
                            snd.enter.play()
                            reveal(cur_r, cur_c)
                            if check_win():
                                victory = True
                                _clear_save()
                                final_score = max(250, int(3000 - elapsed * 10))
                                for r in range(ROWS):
                                    for c in range(COLS):
                                        if mines[r][c]:
                                            state[r][c] = 2

        screen.fill(BG_COLOR)
        mx = int(W * 0.06)
        my = int(H * 0.06)
        step_y = ui.font_size + 8
        ui.draw_text("MINEFIELD // HOLOTAPE" if is_en else "САПЁР ПУСТОШИ // ГОЛОДИСК", mx, my)
        ui.draw_clock_widget(mx, my)

        cell = max(20, min(int((H * 0.68) // ROWS), int((W * 0.52) // COLS)))
        bx = int(W * 0.14)
        by = int(H * 0.17)
        pygame.draw.rect(screen, GREEN, (bx - 4, by - 4, COLS * cell + 8, ROWS * cell + 8), 2)

        flags_used = sum(1 for r in range(ROWS) for c in range(COLS) if state[r][c] == 2)
        for r in range(ROWS):
            for c in range(COLS):
                rx, ry = bx + c * cell, by + r * cell
                st = state[r][c]
                if st == 0:
                    pygame.draw.rect(screen, DARK_GREEN, (rx + 2, ry + 2, cell - 4, cell - 4))
                elif st == 2:
                    pygame.draw.rect(screen, DARK_GREEN, (rx + 2, ry + 2, cell - 4, cell - 4))
                    ui.draw_text("F", rx + cell // 3, ry + 2, (255, 195, 45), ui.small_font)
                else:
                    pygame.draw.rect(screen, (20, 40, 20), (rx + 1, ry + 1, cell - 2, cell - 2), 1)
                    if mines[r][c]:
                        ui.draw_text("*", rx + cell // 3, ry + 2, (255, 70, 60), ui.small_font)
                    elif nums[r][c] > 0:
                        col = GREEN if nums[r][c] <= 2 else (255, 195, 45)
                        ui.draw_text(str(nums[r][c]), rx + cell // 3, ry + 2, col, ui.small_font)

                if r == cur_r and c == cur_c:
                    pygame.draw.rect(screen, (255, 195, 45), (rx, ry, cell, cell), 2)

        sx = bx + COLS * cell + 32
        ui.draw_text(f"{'MINES' if is_en else 'МИНЫ'}: {MINES - flags_used:02d}", sx, by, GREEN)
        ui.draw_text(f"{'TIME' if is_en else 'ВРЕМЯ'}: {int(elapsed):03d}s", sx, by + step_y, DIM_GREEN)

        if game_over:
            ui.draw_text("DETONATION! [ENTER]" if is_en else "ПОДРЫВ МИНЫ! [ENTER]", sx, by + step_y * 3, (255, 70, 60), ui.small_font)
        elif victory:
            ui.draw_text(f"{'CLEARED!' if is_en else 'ПОЛЕ ЧИСТО!'} +{final_score}", sx, by + step_y * 3, (255, 195, 45), ui.small_font)
            ui.draw_text("[ENTER]", sx, by + step_y * 4, GREEN, ui.small_font)

        hint = (
            "ARROWS: MOVE | ENTER: DIG | SPACE: FLAG | ESC: SAVE & EXIT"
            if is_en else
            "СТРЕЛКИ: КУРСОР | ENTER: ОТКРЫТЬ | ПРОБЕЛ: ФЛАЖОК | ESC: СОХР. И ВЫХОД"
        )
        ui.draw_text(hint, mx, H - step_y * 1.5, DARK_GREEN, ui.small_font)
        ui.draw_scanlines()
        pygame.display.flip()
