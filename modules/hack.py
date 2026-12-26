import time
import random
import pygame
from core.ui import GREEN, DIM_GREEN, DARK_GREEN, BG_COLOR

HACK_WORDS_POOL = {
    5: ["VAULT", "BUNKR", "RADIO", "WATER", "POWER", "GECKO", "ARMOR", "LASER", "CORES", "GUARD", "STEEL", "NUKES", "ATOMS", "FORCE"],
    6: ["ATOMIC", "PLASMA", "ACCESS", "MASTER", "FUSION", "SIGNAL", "BUNKER", "PATROL", "CIPHER", "DECODE", "ENIGMA", "MATRIX", "SYSTEM", "SHIELD"],
    7: ["SHELTER", "REACTOR", "SENSORS", "CIRCUIT", "UPGRADE", "TURRETS", "ARCHIVE", "COMMAND", "MONITOR", "VOLTAGE", "SCANNER", "DEFENSE"],
    8: ["TERMINAL", "SECURITY", "HOLOTAPE", "OVERSEER", "PROTOCOL", "CONSPIRE", "PASSWORD", "MAINFRAME", "RADIATION", "GENERATOR", "LOCKDOWN"],
}

JUNK_CHARS = "!@#$%^&*-_+=|\\:;\"'<>,.?/~`"


def _similarity(a, b):
    return sum(1 for x, y in zip(a, b) if x == y)


def _build_canonical_dump():
    word_len = random.choice((5, 6, 7, 8))
    pool = HACK_WORDS_POOL[word_len]
    secret = random.choice(pool)
    words = random.sample(pool, min(11, len(pool)))
    if secret not in words:
        words[0] = secret
    random.shuffle(words)

    rows_per_col = 16
    row_width = 12
    total_chars = rows_per_col * 2 * row_width
    chars = [random.choice(JUNK_CHARS) for _ in range(total_chars)]
    token_map = {}

    occupied = set()
    for w in words:
        for _ in range(80):
            row_idx = random.randrange(0, rows_per_col * 2)
            col_start = random.randint(0, row_width - word_len)
            start = row_idx * row_width + col_start
            end = start + word_len
            span = set(range(max(0, start - 1), min(total_chars, end + 1)))
            if not (span & occupied):
                for i, ch in enumerate(w):
                    chars[start + i] = ch
                    token_map[start + i] = ("WORD", w, start, end)
                occupied.update(range(start, end))
                break

    bracket_pairs = (("(", ")"), ("[", "]"), ("{", "}"), ("<", ">"))
    for _ in range(18):
        row_idx = random.randrange(0, rows_per_col * 2)
        c1 = random.randint(0, row_width - 3)
        c2 = random.randint(c1 + 1, min(row_width - 1, c1 + 6))
        start = row_idx * row_width + c1
        end = row_idx * row_width + c2 + 1
        span = set(range(start, end))
        if not (span & occupied):
            op_ch, cl_ch = random.choice(bracket_pairs)
            chars[start] = op_ch
            chars[end - 1] = cl_ch
            label = "".join(chars[start:end])
            token_map[start] = ("BRACKET", label, start, end)
            occupied.update(span)

    base_addr = random.randint(0xF800, 0xFA00) & 0xFFF0
    return chars, token_map, secret, base_addr, rows_per_col, row_width


def hack_minigame(ctx):
    ui = ctx["ui"]
    snd = ctx["snd"]
    t = ctx["t"]
    log_event = ctx["log_event"]
    emergency_exit = ctx["emergency_exit"]
    screen = ui.screen
    W, H = ui.WIDTH, ui.HEIGHT

    pygame.key.set_repeat(0)
    pygame.event.clear()
    clock = pygame.time.Clock()

    try:
        chars, token_map, secret, base_addr, rows_per_col, row_width = _build_canonical_dump()
        word_len = len(secret)
        attempts_left = 4
        used_brackets = set()

        cur_block, cur_row, cur_col = 0, 0, 0
        log_lines = ["", "", "", "", ""]

        margin_x = int(W * 0.05)
        margin_y = int(H * 0.06)
        step_y = max(18, int(H // 30))

        # Шрифт создаём ОДИН раз до цикла (критично для скорости на E7500)
        dump_top = int(margin_y + step_y * 3.8)
        dump_step_y = max(16, int((H - dump_top - step_y * 2.5) // rows_per_col))
        dump_font_size = max(13, min(ui.small_font_size + 2, dump_step_y - 3))
        dump_font = pygame.font.SysFont("consolas, courier new, lucida console", dump_font_size, bold=True)
        char_w = max(8, dump_font.size("W")[0])
        col_positions = [margin_x, margin_x + char_w * 21]

        def cursor_to_idx(block, row, col):
            return (block * rows_per_col + row) * row_width + col

        is_en = (t.lang_code == "en")

        while True:
            if attempts_left <= 0:
                screen.fill(BG_COLOR)
                ui.draw_text("TERMINAL LOCKED" if is_en else "ТЕРМИНАЛ ЗАБЛОКИРОВАН", margin_x, H // 2, GREEN)
                ui.draw_scanlines()
                pygame.display.flip()
                time.sleep(1.2)
                log_event("ВЗЛОМ: ТЕРМИНАЛ ЗАБЛОКИРОВАН")
                return False

            screen.fill(BG_COLOR)
            ui.draw_text(t("main_header"), margin_x, margin_y)
            ui.draw_text("ENTER PASSWORD" if is_en else "ВВЕДИТЕ ПАРОЛЬ", margin_x, margin_y + step_y)

            squares = " ".join(["■"] * attempts_left)
            att_lbl = f"{attempts_left} ATTEMPT(S) LEFT: {squares}" if is_en else f"{attempts_left} ПОПЫТКИ ОСТАЛОСЬ: {squares}"
            ui.draw_text(att_lbl, margin_x, margin_y + step_y * 2.3)

            active_idx = cursor_to_idx(cur_block, cur_row, cur_col)
            active_token = token_map.get(active_idx)
            highlight_range = set()
            preview_text = ""

            if active_token:
                t_kind, t_val, t_start, t_end = active_token
                if t_kind == "WORD" or (t_kind == "BRACKET" and t_start not in used_brackets):
                    highlight_range = set(range(t_start, t_end))
                    preview_text = t_val
            if not highlight_range:
                highlight_range = {active_idx}
                preview_text = chars[active_idx]

            for block in (0, 1):
                bx = col_positions[block]
                for r in range(rows_per_col):
                    ry = dump_top + r * dump_step_y
                    addr = base_addr + (block * rows_per_col + r) * row_width
                    ui.draw_text(f"0x{addr:04X}", bx, ry, DIM_GREEN, dump_font)
                    text_x = bx + char_w * 7
                    for c in range(row_width):
                        idx = cursor_to_idx(block, r, c)
                        ch = chars[idx]
                        cx = text_x + c * char_w
                        if idx in highlight_range:
                            pygame.draw.rect(screen, GREEN, (cx - 1, ry, char_w, dump_step_y - 1))
                            ui.draw_text(ch, cx, ry, BG_COLOR, dump_font)
                        else:
                            ui.draw_text(ch, cx, ry, GREEN, dump_font)

            log_x = col_positions[1] + char_w * 20
            if log_x < W - 140:
                max_log_rows = rows_per_col - 2
                visible_logs = log_lines[-max_log_rows:]
                for i, line in enumerate(visible_logs):
                    ly = dump_top + i * dump_step_y
                    ui.draw_text(line, log_x, ly, DIM_GREEN if i < len(visible_logs) - 2 else GREEN, dump_font)

                cursor_blink = "█" if int(time.time() * 3) % 2 == 0 else " "
                prompt_y = dump_top + (rows_per_col - 1) * dump_step_y
                ui.draw_text(f">{preview_text}{cursor_blink}", log_x, prompt_y, GREEN, dump_font)

            hint_txt = (
                "ARROWS: MOVE | ENTER: SELECT WORD/BRACKETS | ESC: CANCEL"
                if is_en
                else "СТРЕЛКИ: КУРСОР ПО ПАМЯТИ | ENTER: ВЫБОР СЛОВА / СКОБОК | ESC: ОТМЕНА"
            )
            ui.draw_text(hint_txt, margin_x, H - step_y * 1.6, DARK_GREEN, ui.small_font)
            ui.draw_scanlines()
            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    emergency_exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_F12:
                        emergency_exit()
                    elif event.key == pygame.K_ESCAPE:
                        return False
                    elif event.key == pygame.K_UP:
                        snd.key.play()
                        cur_row = (cur_row - 1) % rows_per_col
                    elif event.key == pygame.K_DOWN:
                        snd.key.play()
                        cur_row = (cur_row + 1) % rows_per_col
                    elif event.key == pygame.K_LEFT:
                        snd.key.play()
                        if cur_col > 0:
                            cur_col -= 1
                        else:
                            cur_block = 1 - cur_block
                            cur_col = row_width - 1
                    elif event.key == pygame.K_RIGHT:
                        snd.key.play()
                        if cur_col < row_width - 1:
                            cur_col += 1
                        else:
                            cur_block = 1 - cur_block
                            cur_col = 0
                    elif event.key == pygame.K_RETURN:
                        if getattr(event, "repeat", False):
                            continue
                        if active_token:
                            t_kind, t_val, t_start, t_end = active_token
                            if t_kind == "WORD":
                                snd.enter.play()
                                log_lines.append(f">{t_val}")
                                if t_val == secret:
                                    screen.fill(BG_COLOR)
                                    ok_msg = "ACCESS GRANTED. LOADING TERMINAL..." if is_en else "ДОСТУП РАЗРЕШЁН. ЗАГРУЗКА ТЕРМИНАЛА..."
                                    ui.draw_text(ok_msg, margin_x, H // 2, GREEN)
                                    ui.draw_scanlines()
                                    pygame.display.flip()
                                    time.sleep(0.8)
                                    log_event("ВЗЛОМ: ПАРОЛЬ ПОДОБРАН")
                                    return True
                                else:
                                    attempts_left -= 1
                                    sim = _similarity(t_val, secret)
                                    log_lines.append(">Entry denied." if is_en else ">Отказ в доступе")
                                    log_lines.append(f">{sim}/{word_len} correct." if is_en else f">{sim}/{word_len} правильно.")
                                    snd.error.play()
                                    if attempts_left <= 0:
                                        time.sleep(0.9)
                                        log_event("ВЗЛОМ: ПРОВАЛ (0 ПОПЫТОК)")
                                        return False
                            elif t_kind == "BRACKET" and t_start not in used_brackets:
                                used_brackets.add(t_start)
                                snd.radio_tune.play()
                                log_lines.append(f">{t_val}")
                                dud_words = {}
                                for tok in token_map.values():
                                    if tok[0] == "WORD" and tok[1] != secret:
                                        dud_words[tok[2]] = (tok[1], tok[2], tok[3])
                                if attempts_left < 4 and random.random() < 0.35:
                                    attempts_left = 4
                                    log_lines.append(">Allowance replenished." if is_en else ">Попытки восстановлены.")
                                elif dud_words:
                                    _, d_start, d_end = random.choice(list(dud_words.values()))
                                    for pos in range(d_start, d_end):
                                        chars[pos] = "."
                                        token_map.pop(pos, None)
                                    log_lines.append(">Dud removed." if is_en else ">Пустышка удалена.")
                                else:
                                    log_lines.append(">Block error." if is_en else ">Сбой блока.")
            clock.tick(ui.hw["fps"])
    finally:
        pygame.key.set_repeat(300, 40)