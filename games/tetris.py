import os
import json
import random
import pygame
from core.ui import GREEN, DIM_GREEN, DARK_GREEN, BG_COLOR
from core.system import SAVES_DIR

GAME_ID = "tetris"
GAME_TITLE = "ГОЛОДИСК #05: СТАКАН-3000"
GAME_TITLE_EN = "HOLOTAPE #05: STAKAN-3000"
SAVE_FILE = os.path.join(SAVES_DIR, "tetris_autosave.json")

SHAPES = [
    [[1, 1, 1, 1]],
    [[1, 1], [1, 1]],
    [[0, 1, 0], [1, 1, 1]],
    [[1, 0, 0], [1, 1, 1]],
    [[0, 0, 1], [1, 1, 1]],
    [[0, 1, 1], [1, 1, 0]],
    [[1, 1, 0], [0, 1, 1]],
]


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


def play(ctx):
    ui = ctx["ui"]
    snd = ctx["snd"]
    t = ctx["t"]
    emergency_exit = ctx["emergency_exit"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT
    is_en = (t.lang_code == "en")

    COLS, ROWS = 10, 20
    saved = _load_state()
    if saved:
        board = saved["board"]
        cur_shape = saved["cur_shape"]
        next_shape = saved["next_shape"]
        px, py = saved["px"], saved["py"]
        score = saved["score"]
        lines = saved["lines"]
        restored_msg = True
    else:
        board = [[0] * COLS for _ in range(ROWS)]
        cur_shape = [row[:] for row in random.choice(SHAPES)]
        next_shape = [row[:] for row in random.choice(SHAPES)]
        px, py = COLS // 2 - len(cur_shape[0]) // 2, 0
        score = 0
        lines = 0
        restored_msg = False

    def valid(shape, ox, oy):
        for r, row in enumerate(shape):
            for c, val in enumerate(row):
                if val:
                    nx, ny = ox + c, oy + r
                    if nx < 0 or nx >= COLS or ny >= ROWS:
                        return False
                    if ny >= 0 and board[ny][nx]:
                        return False
        return True

    def rotate(shape):
        return [list(row) for row in zip(*shape[::-1])]

    paused = restored_msg
    game_over = False
    drop_timer = 0.0
    clock = pygame.time.Clock()

    while True:
        dt = clock.tick(ui.hw["fps"]) / 1000.0
        level = 1 + lines // 10
        speed = max(0.08, 0.55 - (level - 1) * 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                if not game_over:
                    _save_state({"board": board, "cur_shape": cur_shape, "next_shape": next_shape, "px": px, "py": py, "score": score, "lines": lines})
                emergency_exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F12:
                    if not game_over:
                        _save_state({"board": board, "cur_shape": cur_shape, "next_shape": next_shape, "px": px, "py": py, "score": score, "lines": lines})
                    emergency_exit()
                elif event.key == pygame.K_ESCAPE:
                    snd.key.play()
                    if not game_over:
                        _save_state({"board": board, "cur_shape": cur_shape, "next_shape": next_shape, "px": px, "py": py, "score": score, "lines": lines})
                    return score
                elif event.key == pygame.K_p and not game_over:
                    snd.key.play()
                    paused = not paused
                    restored_msg = False
                elif game_over:
                    if event.key == pygame.K_RETURN:
                        snd.enter.play()
                        return score
                elif not paused:
                    if event.key == pygame.K_LEFT and valid(cur_shape, px - 1, py):
                        snd.key.play()
                        px -= 1
                    elif event.key == pygame.K_RIGHT and valid(cur_shape, px + 1, py):
                        snd.key.play()
                        px += 1
                    elif event.key == pygame.K_DOWN and valid(cur_shape, px, py + 1):
                        px, py = px, py + 1
                        score += 1
                    elif event.key == pygame.K_UP:
                        rot = rotate(cur_shape)
                        if valid(rot, px, py):
                            snd.key.play()
                            cur_shape = rot
                    elif event.key == pygame.K_SPACE:
                        snd.enter.play()
                        while valid(cur_shape, px, py + 1):
                            py += 1
                            score += 2
                        drop_timer = speed

        if not paused and not game_over:
            drop_timer += dt
            if drop_timer >= speed:
                drop_timer = 0.0
                if valid(cur_shape, px, py + 1):
                    py += 1
                else:
                    for r, row in enumerate(cur_shape):
                        for c, val in enumerate(row):
                            if val and py + r >= 0:
                                board[py + r][px + c] = 1
                    new_board = [row for row in board if not all(row)]
                    cleared = ROWS - len(new_board)
                    if cleared > 0:
                        snd.enter.play()
                        lines += cleared
                        score += [0, 100, 300, 500, 800][min(4, cleared)] * level
                        board = [[0] * COLS for _ in range(cleared)] + new_board
                    cur_shape = next_shape
                    next_shape = [row[:] for row in random.choice(SHAPES)]
                    px, py = COLS // 2 - len(cur_shape[0]) // 2, 0
                    if not valid(cur_shape, px, py):
                        snd.error.play()
                        game_over = True
                        _clear_save()

        screen.fill(BG_COLOR)
        mx = int(W * 0.06)
        my = int(H * 0.06)
        step_y = ui.font_size + 8
        ui.draw_text("STACK-3000 // HOLOTAPE" if is_en else "СТАКАН-3000 // ГОЛОДИСК", mx, my)
        ui.draw_clock_widget(mx, my)

        cell = max(14, min(int((H * 0.72) // ROWS), int((W * 0.42) // COLS)))
        bx = int(W * 0.30)
        by = int(H * 0.16)
        pygame.draw.rect(screen, GREEN, (bx - 4, by - 4, COLS * cell + 8, ROWS * cell + 8), 2)

        for r in range(ROWS):
            for c in range(COLS):
                rx, ry = bx + c * cell, by + r * cell
                if board[r][c]:
                    pygame.draw.rect(screen, GREEN, (rx + 1, ry + 1, cell - 2, cell - 2))
                else:
                    pygame.draw.rect(screen, DARK_GREEN, (rx + cell // 2, ry + cell // 2, 2, 2))

        if not game_over:
            for r, row in enumerate(cur_shape):
                for c, val in enumerate(row):
                    if val and py + r >= 0:
                        rx, ry = bx + (px + c) * cell, by + (py + r) * cell
                        pygame.draw.rect(screen, (255, 195, 45), (rx + 1, ry + 1, cell - 2, cell - 2))

        sx = bx + COLS * cell + 36
        ui.draw_text(f"{'SCORE' if is_en else 'ОЧКИ'}: {score}", sx, by, GREEN)
        ui.draw_text(f"{'LINES' if is_en else 'ЛИНИИ'}: {lines}", sx, by + step_y, DIM_GREEN)
        ui.draw_text(f"{'LEVEL' if is_en else 'УРОВЕНЬ'}: {level}", sx, by + step_y * 2, DIM_GREEN)
        ui.draw_text("NEXT:" if is_en else "ДАЛЕЕ:", sx, by + step_y * 4, DIM_GREEN, ui.small_font)
        for r, row in enumerate(next_shape):
            for c, val in enumerate(row):
                if val:
                    pygame.draw.rect(screen, GREEN, (sx + c * cell, by + step_y * 5 + r * cell, cell - 2, cell - 2))

        if paused:
            msg = "SAVED GAME RESTORED - PRESS [P]" if (is_en and restored_msg) else ("ПАРТИЯ ВОССТАНОВЛЕНА - НАЖМИТЕ [P]" if restored_msg else ("PAUSED [P]" if is_en else "ПАУЗА [P]"))
            ui.draw_text(msg, bx, by + (ROWS * cell) // 2 - 12, (255, 195, 45), ui.small_font)
        elif game_over:
            ui.draw_text("STACK OVERFLOW! [ENTER]" if is_en else "СТАКАН ПЕРЕПОЛНЕН! [ENTER]", bx, by + (ROWS * cell) // 2 - 12, (255, 70, 60), ui.small_font)

        hint = "ARROWS: MOVE/ROTATE | SPACE: DROP | P: PAUSE | ESC: SAVE & EXIT" if is_en else "СТРЕЛКИ: ХОД/ПОВОРОТ | ПРОБЕЛ: СБРОС | P: ПАУЗА | ESC: СОХР. И ВЫХОД"
        ui.draw_text(hint, mx, H - step_y * 1.6, DARK_GREEN, ui.small_font)
        ui.draw_scanlines()
        pygame.display.flip()
