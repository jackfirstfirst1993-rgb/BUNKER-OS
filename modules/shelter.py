import os
import json
import math
import time
import random
import string
import datetime
import traceback
import importlib.util
import pygame
from core.system import BASE_DIR, SAVES_DIR, LOGS_DIR

VAULT_SAVE_FILE = os.path.join(SAVES_DIR, "vault_shelter.json")
SCORES_SAVE_FILE = os.path.join(SAVES_DIR, "highscores.json")
VAULT_EVENT_LOG = os.path.join(LOGS_DIR, "vault_events.log")
GAMES_DIR = os.path.join(BASE_DIR, "games")

DEFAULT_SCORES = {
    "ATOMIC": [
        {"name": "BNK", "score": 1500},
        {"name": "VLT", "score": 1000},
        {"name": "OVR", "score": 650},
        {"name": "PIP", "score": 350},
        {"name": "SHL", "score": 150},
    ],
    "PATROL": [
        {"name": "MAX", "score": 1200},
        {"name": "VLT", "score": 850},
        {"name": "WST", "score": 500},
        {"name": "GEC", "score": 300},
        {"name": "DOG", "score": 100},
    ],
    "invaders": [
        {"name": "OVR", "score": 1200},
        {"name": "BNK", "score": 900},
        {"name": "VLT", "score": 600},
        {"name": "RAD", "score": 350},
        {"name": "PIP", "score": 150},
    ],
    "minesweeper": [
        {"name": "SAP", "score": 1000},
        {"name": "OVR", "score": 750},
        {"name": "VLT", "score": 500},
        {"name": "SHL", "score": 300},
        {"name": "DOG", "score": 100},
    ],
    "tetris": [
        {"name": "BLK", "score": 1500},
        {"name": "BNK", "score": 1100},
        {"name": "OVR", "score": 750},
        {"name": "PIP", "score": 400},
        {"name": "VLT", "score": 200},
    ],
}

ROOM_TYPES = {
    "EMPTY": {"name": "ПУСТОЙ ОТСЕК", "cost": 0, "power": 0.0, "max_w": 0, "max_lvl": 1},
    "POWER": {"name": "ГЕНЕРАТОР", "cost": 50, "power": 0.0, "max_w": 3, "max_lvl": 10},
    "DINER": {"name": "СТОЛОВАЯ", "cost": 60, "power": 0.45, "max_w": 3, "max_lvl": 10},
    "WATER": {"name": "ВОДОКАЧКА", "cost": 60, "power": 0.45, "max_w": 3, "max_lvl": 10},
    "QUARTERS": {"name": "ЖИЛОЙ БЛОК", "cost": 80, "power": 0.30, "max_w": 0, "max_lvl": 10},
    "GUARD": {"name": "ПОСТ ОХРАНЫ", "cost": 90, "power": 0.50, "max_w": 3, "max_lvl": 5},
    "MEDBAY": {"name": "МЕДПУНКТ", "cost": 85, "power": 0.45, "max_w": 2, "max_lvl": 5},
    "RADIO": {"name": "РАДИОРУБКА", "cost": 75, "power": 0.40, "max_w": 2, "max_lvl": 10},
    "CINEMA": {"name": "КИНОЗАЛ", "cost": 110, "power": 0.60, "max_w": 1, "max_lvl": 1},
    "MUSEUM": {"name": "МУЗЕЙ", "cost": 110, "power": 0.35, "max_w": 1, "max_lvl": 1},
}

BUILD_ORDER = ["POWER", "DINER", "WATER", "QUARTERS", "GUARD", "MEDBAY", "RADIO", "CINEMA", "MUSEUM"]

EXPEDITION_RANGES = [
    {"name": "БЛИЖНИЙ ПЕРИМЕТР (2 МИН)", "sec": 120, "food": 6.0, "water": 6.0, "caps": 15, "risk": 0.04, "min_c": 25, "max_c": 55},
    {"name": "РУИНЫ ГОРОДА (5 МИН)", "sec": 300, "food": 12.0, "water": 12.0, "caps": 30, "risk": 0.08, "min_c": 65, "max_c": 140},
    {"name": "ГЛУБОКАЯ ПУСТОШЬ (10 МИН)", "sec": 600, "food": 20.0, "water": 20.0, "caps": 50, "risk": 0.12, "min_c": 150, "max_c": 320},
]

EN_ROOMS = {
    "EMPTY": "EMPTY BAY",
    "POWER": "GENERATOR",
    "DINER": "DINER",
    "WATER": "WATER PLANT",
    "QUARTERS": "QUARTERS",
    "GUARD": "GUARD POST",
    "MEDBAY": "MEDBAY",
    "RADIO": "RADIO ROOM",
    "CINEMA": "CINEMA",
    "MUSEUM": "MUSEUM",
}

EN_RANGES = [
    "NEAR PERIMETER (2 MIN)",
    "CITY RUINS (5 MIN)",
    "DEEP WASTELAND (10 MIN)",
]

EN_ALERTS = {
    "ЯДЕРЖУКИ": "NUKE-BEETLES",
    "ПОЖАР": "FIRE",
    "РЕЙДЕРЫ": "RAIDERS",
    "УТЕЧКА РАДИАЦИИ": "RAD-LEAK",
}


def _tr_log(msg, is_en=False):
    if not is_en or not msg:
        return msg
    res = str(msg)
    pairs = [
        ("ТЕЛЕМЕТРИЯ БУНКЕРА ЗАГРУЖЕНА ИЗ ПАМЯТИ.", "VAULT TELEMETRY LOADED FROM MEMORY."),
        ("СИСТЕМЫ УБЕЖИЩА В ШТАТНОМ РЕЖИМЕ.", "VAULT SYSTEMS NOMINAL."),
        ("НОВОЕ УБЕЖИЩЕ ВВЕДЕНО В ЭКСПЛУАТАЦИЮ.", "NEW VAULT COMMISSIONED."),
        ("ОСМОТРЕН ОТСЕК", "INSPECTED BAY"),
        ("(ТРЕБУЕТСЯ ВОССТАНОВЛЕНИЕ УРОВНЯ).", "(LEVEL RESTORATION REQUIRED)."),
        ("РАЗМОРОЗКА ЗАВЕРШЕНА: ПЕРСОНАЛ ВЕРНУЛСЯ НА ПОСТЫ!", "THAW COMPLETE: PERSONNEL RETURNED TO POSTS!"),
        ("АКТИВИРОВАН ПРОТОКОЛ АНАБИОЗА: БУНКЕР ЗАКОНСЕРВИРОВАН.", "CRYO-STASIS PROTOCOL ACTIVATED: VAULT CONSERVED."),
        ("ОТКЛЮЧЕНИЕ АНАБИОЗА: РАЗМОРОЗКА СИСТЕМ (3 МИН)...", "DISENGAGING STASIS: THAWING SYSTEMS (3 MIN)..."),
        ("ИДЁТ РАЗМОРОЗКА КРИОКАМЕР — ДОЖДИТЕСЬ ЗАВЕРШЕНИЯ!", "CRYO-CHAMBERS THAWING — PLEASE WAIT!"),
        ("НЕЛЬЗЯ ВКЛЮЧИТЬ АНАБИОЗ ВО ВРЕМЯ ТРЕВОГИ!", "CANNOT ACTIVATE STASIS DURING ACTIVE ALERT!"),
        ("ПОПОЛНЕНИЕ В УБЕЖИЩЕ! НАСЕЛЕНИЕ:", "NEW DWELLER ARRIVED! POPULATION:"),
        ("ЖИТЕЛЬ ПОКИНУЛ УБЕЖИЩЕ (МОРАЛЬ", "DWELLER LEFT VAULT (MORALE"),
        ("ОСТАЛОСЬ:", "REMAINING:"),
        ("ТРЕВОГА УР.", "ALERT LV."),
        ("УСТРАНЕНО! +25 КР.", "RESOLVED! +25 CAPS."),
        ("ОХРАНА СЕКТОРА ПОЛНОСТЬЮ ОТБИЛА ЧП УР.", "SECTOR SECURITY REPELLED ALERT LV."),
        ("ПОГИБ РАБОЧИЙ!", "WORKER KILLED!"),
        ("ЗАЩИТА", "DEFENSE"),
        ("УРОН", "DAMAGE"),
        ("УР.", "LV."),
        ("ЯДЕРЖУКИ", "NUKE-BEETLES"),
        ("ПОЖАР", "FIRE"),
        ("РЕЙДЕРЫ", "RAIDERS"),
        ("УТЕЧКА РАДИАЦИИ", "RAD-LEAK"),
        ("МОДЕРНИЗАЦИЯ:", "UPGRADED:"),
        ("ДО УР.", "TO LV."),
        ("ПОСТРОЕНО:", "CONSTRUCTED:"),
        ("ДЕМОНТАЖ:", "SCRAPPED:"),
        ("СВЕРХУРОЧНЫЕ:", "OVERTIME:"),
        ("РАБОЧИЙ НАЗНАЧЕН В", "WORKER ASSIGNED TO"),
        ("(ШТАТНАЯ СМЕНА).", "(REGULAR SHIFT)."),
        ("РАБОЧИЙ ОСВОБОЖДЁН НА ОТДЫХ.", "WORKER RELEASED TO REST."),
        ("НА ОБЪЕКТЕ УЖЕ МАКСИМУМ РАБОТНИКОВ", "MAX WORKERS ALREADY ASSIGNED"),
        ("СМЕНА И БОДРСТВУЮЩИЙ РЕЗЕРВ ИСЧЕРПАНЫ (ОСТАЛЬНЫЕ СПЯТ)!", "SHIFT & AWAKE RESERVE EXHAUSTED (OTHERS RESTING)!"),
        ("ДОСТИГНУТ ПРЕДЕЛ МОДЕРНИЗАЦИИ", "MAX UPGRADE LEVEL REACHED"),
        ("РОЙТЕ ВГЛУБЬ!", "DIG DEEPER!"),
        ("НЕДОСТАТОЧНО КРЫШЕК!", "INSUFFICIENT CAPS!"),
        ("НУЖНО", "NEED"),
        ("КРЫШЕК ДЛЯ МОДЕРНИЗАЦИИ!", "CAPS FOR UPGRADE!"),
        ("НАЧАТА ПРОХОДКА ГОРИЗОНТА", "EXCAVATION STARTED ON FLOOR"),
        ("ГОРИЗОНТ", "FLOOR"),
        ("ПРОЛОЖЕН! БРИГАДА ВЕРНУЛАСЬ В РЕЗЕРВ.", "EXCAVATED! CREW RETURNED TO RESERVE."),
        ("ПРОХОДКА ЭТАЖА УЖЕ ВЕДЁТСЯ!", "FLOOR EXCAVATION ALREADY IN PROGRESS!"),
        ("РАЗВЕДКА ВЕРНУЛАСЬ:", "RECON RETURNED:"),
        ("+ ПРИВЕЛИ ВЫЖИВШЕГО!", "+ BROUGHT A SURVIVOR!"),
        ("ГРУППА РАЗВЕДКИ", "RECON SQUAD"),
        ("ПРОПАЛА В ПУСТОШИ!", "LOST IN THE WASTELAND!"),
        ("ЧЕЛ.", "PERS."),
        ("КР.", "CAPS"),
        ("ЭТ.", "FL."),
        ("АВАРИЙНЫЙ ПРОТОКОЛ", "EMERGENCY PROTOCOL"),
        ("ЗАКУПКА ПАЙКОВ (-20% КР.)!", "EMERGENCY RATIONS PURCHASE (-20% CAPS)!"),
        ("ЧП (", "ALERT ("),
        ("ЧП ", "ALERT "),
        ("СВ:", "OT:"),
        ("ДО LV.", "TO LV."),
        ("ЭТ.", "FL."),

    ]
    for ru_s, en_s in pairs:
        res = res.replace(ru_s, en_s)
    for ru_r, en_r in EN_ROOMS.items():
        res = res.replace(ROOM_TYPES[ru_r]["name"], en_r)
    return res


def _rname(r_type, is_en=False):
    return EN_ROOMS.get(r_type, r_type) if is_en else ROOM_TYPES[r_type]["name"]


def draw_room_icon(screen, r_type, cx, cy, size, col):
    """Рисует векторную ретро-пиктограмму модуля или отбойный молоток."""
    s = max(8, size // 2)
    if r_type == "POWER":
        pts = [(cx + 2, cy - s), (cx - s + 3, cy + 1), (cx + 1, cy + 1), (cx - 2, cy + s), (cx + s - 3, cy - 1), (cx - 1, cy - 1)]
        pygame.draw.polygon(screen, col, pts, 2)
    elif r_type == "DINER":
        pygame.draw.line(screen, col, (cx - s + 2, cy + s - 2), (cx + s - 3, cy - s + 3), 2)
        pygame.draw.line(screen, col, (cx + s - 5, cy - s + 1), (cx + s - 1, cy - s + 5), 2)
        pygame.draw.line(screen, col, (cx + s - 2, cy + s - 2), (cx - s + 4, cy - s + 4), 2)
        pygame.draw.circle(screen, col, (cx - s + 3, cy - s + 3), 3, 1)
    elif r_type == "WATER":
        pygame.draw.line(screen, col, (cx - s, cy - 3), (cx + 3, cy - 3), 2)
        pygame.draw.line(screen, col, (cx + 3, cy - 3), (cx + 3, cy + 2), 2)
        pygame.draw.line(screen, col, (cx - 3, cy - 7), (cx + 3, cy - 7), 2)
        pygame.draw.line(screen, col, (cx, cy - 7), (cx, cy - 3), 2)
        pygame.draw.polygon(screen, col, [(cx + 3, cy + 4), (cx, cy + s), (cx + 6, cy + s)], 1)
    elif r_type == "QUARTERS":
        pygame.draw.line(screen, col, (cx - s, cy + 4), (cx + s, cy + 4), 2)
        pygame.draw.line(screen, col, (cx - s, cy - 4), (cx - s, cy + 8), 2)
        pygame.draw.line(screen, col, (cx + s, cy), (cx + s, cy + 8), 2)
        pygame.draw.rect(screen, col, (cx - s + 2, cy, 6, 4), 1)
    elif r_type == "GUARD":
        shield = [(cx - s + 2, cy - s + 2), (cx + s - 2, cy - s + 2), (cx + s - 3, cy + 2), (cx, cy + s), (cx - s + 3, cy + 2)]
        pygame.draw.polygon(screen, col, shield, 2)
        pygame.draw.line(screen, col, (cx - s, cy + s), (cx + s, cy - s), 2)
    elif r_type == "MEDBAY":
        pygame.draw.rect(screen, col, (cx - s, cy - s, s * 2, s * 2), 2)
        pygame.draw.line(screen, col, (cx, cy - s + 4), (cx, cy + s - 4), 2)
        pygame.draw.line(screen, col, (cx - s + 4, cy), (cx + s - 4, cy), 2)
    elif r_type == "RADIO":
        pygame.draw.line(screen, col, (cx, cy - 2), (cx - 4, cy + s), 2)
        pygame.draw.line(screen, col, (cx, cy - 2), (cx + 4, cy + s), 2)
        pygame.draw.circle(screen, col, (cx, cy - 4), 2)
        pygame.draw.arc(screen, col, (cx - 8, cy - 10, 16, 12), 0.3, 2.8, 1)
        pygame.draw.arc(screen, col, (cx - 12, cy - 14, 24, 18), 0.3, 2.8, 1)
    elif r_type == "CINEMA":
        pygame.draw.rect(screen, col, (cx - 6, cy - 2, 12, 8), 2)
        pygame.draw.circle(screen, col, (cx - 4, cy - 6), 4, 1)
        pygame.draw.circle(screen, col, (cx + 4, cy - 6), 4, 1)
        pygame.draw.polygon(screen, col, [(cx + 6, cy), (cx + s + 2, cy - 4), (cx + s + 2, cy + 6), (cx + 6, cy + 4)], 1)
    elif r_type == "MUSEUM":
        pygame.draw.polygon(screen, col, [(cx, cy - s), (cx - s, cy - 3), (cx + s, cy - 3)], 2)
        for ox in (-s + 3, 0, s - 3):
            pygame.draw.line(screen, col, (cx + ox, cy - 3), (cx + ox, cy + s - 2), 2)
        pygame.draw.line(screen, col, (cx - s, cy + s - 2), (cx + s, cy + s - 2), 2)
    elif r_type == "JACKHAMMER":
        pygame.draw.line(screen, col, (cx - 7, cy - s), (cx + 7, cy - s), 3)
        pygame.draw.rect(screen, col, (cx - 4, cy - s + 2, 8, 10), 2)
        pygame.draw.line(screen, col, (cx, cy + 4), (cx, cy + s + 2), 2)


def _ensure_saves_dir():
    os.makedirs(SAVES_DIR, exist_ok=True)


def load_highscores():
    _ensure_saves_dir()
    if not os.path.isfile(SCORES_SAVE_FILE):
        save_highscores(DEFAULT_SCORES)
        return json.loads(json.dumps(DEFAULT_SCORES))
    try:
        with open(SCORES_SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else json.loads(json.dumps(DEFAULT_SCORES))
    except Exception:
        return json.loads(json.dumps(DEFAULT_SCORES))


def save_highscores(data):
    _ensure_saves_dir()
    try:
        with open(SCORES_SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def is_new_highscore(game_key, score):
    if score <= 0:
        return False
    scores = load_highscores().get(game_key, [])
    return len(scores) < 5 or score > scores[-1]["score"]


def record_highscore(game_key, initials, score):
    data = load_highscores()
    lst = data.get(game_key, [])
    lst.append({"name": (initials or "???"), "score": int(score)})
    lst.sort(key=lambda item: item["score"], reverse=True)
    data[game_key] = lst[:5]
    save_highscores(data)


def _handle_global_event(event, emergency_exit):
    if event.type == pygame.QUIT:
        emergency_exit()
        return True
    if event.type == pygame.KEYDOWN and event.key == pygame.K_F12:
        emergency_exit()
        return True
    return False


def arcade_initials_screen(ctx, game_title, score):
    screen = ctx["screen"]
    W, H = ctx["WIDTH"], ctx["HEIGHT"]
    GREEN, DIM_GREEN, DARK_GREEN, BG = ctx["GREEN"], ctx["DIM_GREEN"], ctx["DARK_GREEN"], ctx["BG_COLOR"]
    font, small_font = ctx["font"], ctx["small_font"]
    draw_text, draw_scanlines = ctx["draw_text"], ctx["draw_scanlines"]
    snd_key, snd_enter = ctx["snd_key"], ctx["snd_enter"]
    emergency_exit = ctx["emergency_exit"]
    corp = ctx["t"].branding.get("corp_name", "BUNKER-OS")
    is_en = (ctx["t"].lang_code == "en")
    alphabet = string.ascii_uppercase
    letters = [0, 0, 0]
    pos = 0
    clock = pygame.time.Clock()
    pygame.key.set_repeat(250, 70)
    try:
        while True:
            screen.fill(BG)
            mx = int(W * 0.08)
            my = int(H * 0.14)
            step_y = font.get_height() + 12
            title_txt = "NEW TERMINAL HIGH SCORE!" if is_en else "НОВЫЙ РЕКОРД ТЕРМИНАЛА!"
            sub_txt = f"HOLOTAPE: {game_title}   |   SCORE: {score}" if is_en else f"ГОЛОДИСК: {game_title}   |   СЧЁТ: {score}"
            prompt_txt = "ENTER OPERATOR INITIALS (3 CHARS):" if is_en else "ВВЕДИТЕ ИНИЦИАЛЫ ОПЕРАТОРА (3 СИМВОЛА):"
            hint_txt = (
                "UP/DOWN: LETTER | LEFT/RIGHT: SLOT | ENTER: SAVE"
                if is_en
                else "СТРЕЛКИ ВВЕРХ/ВНИЗ: БУКВА | ВЛЕВО/ВПРАВО: ПОЗИЦИЯ | ENTER: ЗАПИСАТЬ"
            )
            draw_text(f"{corp} ARCADE // {title_txt}", mx, my, GREEN)
            draw_text(sub_txt, mx, my + step_y, DIM_GREEN)
            draw_text("=" * 52, mx, my + step_y * 2, DARK_GREEN)
            draw_text(prompt_txt, mx, my + step_y * 3.5, GREEN)
            box_w, box_h = 64, 74
            start_x = mx + 40
            box_y = int(my + step_y * 5.2)
            for i in range(3):
                bx = start_x + i * (box_w + 24)
                is_cur = (i == pos)
                pygame.draw.rect(screen, DARK_GREEN if is_cur else BG, (bx, box_y, box_w, box_h))
                pygame.draw.rect(screen, GREEN if is_cur else DIM_GREEN, (bx, box_y, box_w, box_h), 3 if is_cur else 1)
                ch = alphabet[letters[i]]
                ch_surf = font.render(ch, True, GREEN)
                screen.blit(ch_surf, (bx + (box_w - ch_surf.get_width()) // 2, box_y + (box_h - ch_surf.get_height()) // 2))
                if is_cur:
                    draw_text("▲", bx + box_w // 2 - 8, box_y - 26, GREEN, small_font)
                    draw_text("▼", bx + box_w // 2 - 8, box_y + box_h + 6, GREEN, small_font)
            draw_text(hint_txt, mx, H - step_y * 2, DARK_GREEN, small_font)
            draw_scanlines()
            pygame.display.flip()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    emergency_exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_F12:
                        emergency_exit()
                    elif event.key == pygame.K_UP:
                        snd_key.play()
                        letters[pos] = (letters[pos] + 1) % len(alphabet)
                    elif event.key == pygame.K_DOWN:
                        snd_key.play()
                        letters[pos] = (letters[pos] - 1) % len(alphabet)
                    elif event.key == pygame.K_RIGHT:
                        snd_key.play()
                        pos = (pos + 1) % 3
                    elif event.key == pygame.K_LEFT:
                        snd_key.play()
                        pos = (pos - 1) % 3
                    elif event.key == pygame.K_RETURN:
                        if getattr(event, "repeat", False):
                            continue
                        snd_enter.play()
                        if pos < 2:
                            pos += 1
                        else:
                            return "".join(alphabet[idx] for idx in letters)
                    elif event.unicode and event.unicode.upper() in alphabet:
                        snd_key.play()
                        letters[pos] = alphabet.index(event.unicode.upper())
                        if pos < 2:
                            pos += 1
            clock.tick(30)
    finally:
        pygame.key.set_repeat(300, 40)


class _VaultRoom:
    def __init__(self, floor, col, r_type="EMPTY", workers=0, overtime=0, level=1):
        self.floor = floor
        self.col = col
        self.type = r_type
        self.workers = workers
        self.overtime = overtime
        self.level = level
        self.alert = None
        self.alert_lvl = 1
        self.alert_timer = 0.0
        self.damaged = False
        self.people_rel_x = [random.uniform(0.12, 0.88) for _ in range(6)]
        self.people_dir = [random.choice([-1, 1]) for _ in range(6)]

    def update(self, dt):
        active_men = 6 if self.type in ("CINEMA", "MUSEUM", "QUARTERS") else self.workers
        for i in range(active_men):
            self.people_rel_x[i] += self.people_dir[i] * 0.08 * dt
            if self.people_rel_x[i] < 0.08:
                self.people_rel_x[i] = 0.08
                self.people_dir[i] = 1
            elif self.people_rel_x[i] > 0.92:
                self.people_rel_x[i] = 0.92
                self.people_dir[i] = -1
        if self.alert:
            self.alert_timer -= dt

    def to_dict(self):
        return {
            "floor": self.floor,
            "col": self.col,
            "type": self.type,
            "workers": self.workers,
            "overtime": self.overtime,
            "level": self.level,
        }


def _play_alarm_siren():
    try:
        import array
        sr = 22050
        buf = array.array("h")
        for tone in (880, 580, 880, 580):
            for i in range(int(sr * 0.14)):
                v = 6500 if ((i * tone * 2) // sr) % 2 == 0 else -6500
                buf.append(v)
        pygame.mixer.Sound(buffer=buf.tobytes()).play(loops=1)
    except Exception:
        pass


class VaultSimulation:
    def __init__(self):
        self.cols = 3
        self.grid = []
        self.digging = None
        self.expeditions = []
        self.next_exp_id = 1
        self.power = 85.0
        self.food = 85.0
        self.water = 85.0
        self.caps = 150
        self.total_dwellers = 9
        self.morale = 85.0
        self.crisis_count = 0
        self.unread_events = 0
        self.cryo_mode = False
        self.thaw_timer = 0.0
        self.net_power = 0.0
        self.net_food = 0.0
        self.net_water = 0.0
        self.log = "СИСТЕМЫ УБЕЖИЩА В ШТАТНОМ РЕЖИМЕ."
        self.event_cd = random.uniform(300.0, 600.0)
        self.breed_cd = 180.0
        self.caps_acc = 0.0
        self.autosave_cd = 20.0
        self.last_tick = time.time()
        self.last_beep = 0.0
        if not self.load():
            self.init_new()

    def record_log(self, msg, notify=True, is_en=False):
        self.log = _tr_log(msg, is_en)
        if notify:
            self.unread_events += 1
        try:
            os.makedirs(LOGS_DIR, exist_ok=True)
            stamp = datetime.datetime.now().strftime("%d/%m %H:%M")
            with open(VAULT_EVENT_LOG, "a", encoding="utf-8") as f:
                f.write(f"[{stamp}] {self.log}\n")
        except Exception:
            pass

    def init_new(self):
        self.grid = [[_VaultRoom(f, c) for c in range(self.cols)] for f in range(3)]
        self.grid[0][0] = _VaultRoom(0, 0, "POWER", workers=1, level=1)
        self.grid[0][1] = _VaultRoom(0, 1, "DINER", workers=1, level=1)
        self.grid[0][2] = _VaultRoom(0, 2, "WATER", workers=1, level=1)
        self.grid[1][0] = _VaultRoom(1, 0, "QUARTERS", workers=0, level=1)
        self.grid[1][1] = _VaultRoom(1, 1, "GUARD", workers=0, level=1)
        self.digging = None
        self.expeditions = []
        self.power = 85.0
        self.food = 85.0
        self.water = 85.0
        self.caps = 150
        self.total_dwellers = 9
        self.morale = 85.0
        self.crisis_count = 0
        self.unread_events = 0
        self.record_log("НОВОЕ УБЕЖИЩЕ ВВЕДЕНО В ЭКСПЛУАТАЦИЮ.", notify=False)
        self.save()

    def get_regular_quota(self):
        return max(1, self.total_dwellers // 3)

    def get_awake_quota(self):
        return max(0, (self.total_dwellers - self.get_regular_quota()) // 2)

    def get_assigned_counts(self):
        reg_used = 0
        ot_used = 0
        for row in self.grid:
            for r in row:
                reg_used += max(0, r.workers - r.overtime)
                ot_used += r.overtime
        if self.digging:
            ot_d = self.digging.get("overtime", 0)
            reg_used += max(0, self.digging["workers"] - ot_d)
            ot_used += ot_d
        for e in self.expeditions:
            ot_e = e.get("overtime", 0)
            reg_used += max(0, e["count"] - ot_e)
            ot_used += ot_e
        return reg_used, ot_used

    def get_free_regular(self):
        reg_used, _ = self.get_assigned_counts()
        return max(0, self.get_regular_quota() - reg_used)

    def get_free_awake_reserve(self):
        _, ot_used = self.get_assigned_counts()
        return max(0, self.get_awake_quota() - ot_used)

    def get_resting_dwellers(self):
        reg_used, ot_used = self.get_assigned_counts()
        return max(0, self.total_dwellers - reg_used - ot_used)

    def save(self):
        _ensure_saves_dir()
        payload = {
            "unread_events": self.unread_events,
            "cryo_mode": self.cryo_mode,
            "thaw_timer": self.thaw_timer,
            "power": self.power,
            "food": self.food,
            "water": self.water,
            "morale": self.morale,
            "caps": self.caps,
            "total_dwellers": self.total_dwellers,
            "crisis_count": self.crisis_count,
            "digging": self.digging,
            "expeditions": self.expeditions,
            "grid": [[r.to_dict() for r in row] for row in self.grid],
        }
        try:
            with open(VAULT_SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def load(self):
        if not os.path.isfile(VAULT_SAVE_FILE):
            return False
        try:
            with open(VAULT_SAVE_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            self.power = float(d.get("power", 85.0))
            self.food = float(d.get("food", 85.0))
            self.water = float(d.get("water", 85.0))
            self.morale = float(d.get("morale", 80.0))
            self.caps = int(d.get("caps", 150))
            self.total_dwellers = int(d.get("total_dwellers", 6))
            self.crisis_count = int(d.get("crisis_count", 0))
            self.unread_events = int(d.get("unread_events", 0))
            self.cryo_mode = bool(d.get("cryo_mode", False))
            self.thaw_timer = float(d.get("thaw_timer", 0.0))
            self.digging = d.get("digging")
            self.expeditions = d.get("expeditions", [])
            gd = d.get("grid", [])
            if not gd:
                return False
            self.grid = []
            for f_idx, row_data in enumerate(gd):
                row = []
                for c_idx in range(self.cols):
                    try:
                        rd = row_data[c_idx]
                        row.append(_VaultRoom(
                            f_idx, c_idx, rd["type"],
                            rd.get("workers", 0), rd.get("overtime", 0), rd.get("level", 1)
                        ))
                    except Exception:
                        row.append(_VaultRoom(f_idx, c_idx))
                self.grid.append(row)
            self.log = "ТЕЛЕМЕТРИЯ БУНКЕРА ЗАГРУЖЕНА ИЗ ПАМЯТИ."
            return True
        except Exception:
            return False

    def get_pop_cap(self):
        cap = 4
        for row in self.grid:
            for r in row:
                if r.type == "QUARTERS":
                    cap += 4 * r.level
        return cap

    def get_guard_power(self, target_floor=0):
        sector = target_floor // 3
        best = 0
        for f_idx in range(sector * 3, min(len(self.grid), (sector + 1) * 3)):
            for r in self.grid[f_idx]:
                if r.type == "GUARD" and r.workers > 0:
                    eff_lvl = min(5, r.level) if r.workers >= 2 else max(1, r.level - 1)
                    best = max(best, eff_lvl)
        return best

    def get_medbay_level(self, target_floor=None):
        best = 0
        if target_floor is None:
            rows = self.grid
        else:
            sector = target_floor // 3
            rows = self.grid[sector * 3:min(len(self.grid), (sector + 1) * 3)]
        for row in rows:
            for r in row:
                if r.type == "MEDBAY" and r.workers > 0:
                    best = max(best, r.level)
        return best

    def get_radio_level(self):
        total = 0
        for row in self.grid:
            for r in row:
                if r.type == "RADIO" and r.workers > 0:
                    total += r.level
        return total

    def get_active_alert_room(self):
        for row in self.grid:
            for r in row:
                if r.alert:
                    return r
        return None

    def get_busy_workers(self):
        reg_used = 0
        ot_used = 0
        for row in self.grid:
            for r in row:
                reg_used += max(0, r.workers - r.overtime)
                ot_used += r.overtime
        if self.digging:
            reg_used += self.digging["workers"]
        reg_used += sum(e["count"] for e in self.expeditions)
        return reg_used, reg_used + ot_used, ot_used

    def add_event(self, msg, ctx=None, unread=True):
        is_en = bool(ctx and ctx["t"].lang_code == "en")
        self.record_log(msg, notify=unread, is_en=is_en)
        if unread and ctx and "snd_radio_tune" in ctx:
            ctx["snd_radio_tune"].play()

    def get_guard_defense(self):
        return self.get_guard_power()

    def has_medbay(self):
        return self.get_medbay_level() > 0

    def get_radio_bonus(self):
        return self.get_radio_level()

    def trigger_crisis(self, ctx=None):
        self.crisis_count += 1
        _play_alarm_siren()
        for row in self.grid:
            for r in row:
                if r.alert:
                    r.level = max(1, r.level - 2)
                    r.damaged = True
                    r.alert = None
        if self.total_dwellers > 6:
            lost = max(1, int(self.total_dwellers * 0.10))
            self.total_dwellers = max(6, self.total_dwellers - lost)
            _, tot_w, _ = self.get_busy_workers()
            while tot_w > self.total_dwellers:
                trimmed = False
                for row in self.grid:
                    for r in row:
                        if r.workers > 0:
                            if r.overtime > 0:
                                r.overtime -= 1
                                r.workers -= 1
                                tot_w -= 1
                                trimmed = True
                                break
                    if trimmed:
                        break
        self.power = max(45.0, self.power)
        self.food = max(45.0, self.food)
        self.water = max(45.0, self.water)
        self.morale = max(35.0, self.morale - 12.0)
        self.breed_cd = 240.0
        self.caps = max(50, int(self.caps * 0.80))
        self.add_event(f"АВАРИЙНЫЙ ПРОТОКОЛ #{self.crisis_count}: ЗАКУПКА ПАЙКОВ (-20% КР.)!", ctx, unread=True)
        self.save()

    def step(self, ctx=None, background=True):
        now = time.time()
        dt = min(1.0, now - self.last_tick)
        self.last_tick = now
        if dt <= 0:
            return
        if self.cryo_mode:
            self.net_power = 0.0
            self.net_food = 0.0
            self.net_water = 0.0
            return
        if self.thaw_timer > 0.0:
            self.thaw_timer = max(0.0, self.thaw_timer - dt)
            self.net_power = 0.0
            self.net_food = 0.0
            self.net_water = 0.0
            if self.thaw_timer == 0.0:
                self.add_event("РАЗМОРОЗКА ЗАВЕРШЕНА: ПЕРСОНАЛ ВЕРНУЛСЯ НА ПОСТЫ!", ctx)
                self.save()
            return
        speed = 0.5 if background else 1.0
        p_prod = p_use = f_prod = w_prod = 0.0
        total_levels = 0
        cinemas = museums = 0
        for row in self.grid:
            for r in row:
                r.update(dt)
                if r.type != "EMPTY":
                    total_levels += r.level
                if r.type == "CINEMA" and not r.alert:
                    cinemas += 1 + (0.35 if r.workers > 0 else 0)
                if r.type == "MUSEUM" and not r.alert:
                    museums += 1 + (0.35 if r.workers > 0 else 0)
                p_use += ROOM_TYPES[r.type]["power"] * 0.45
                if r.alert:
                    if r.alert_timer <= 0:
                        guard_def = self.get_guard_power(r.floor)
                        med_lvl = self.get_medbay_level(r.floor)
                        total_def = guard_def + (1 if med_lvl > 0 else 0)
                        net_dmg = max(0, r.alert_lvl - total_def)
                        if net_dmg > 0:
                            if ctx and "snd_error" in ctx:
                                ctx["snd_error"].play()
                            r.level = max(1, r.level - net_dmg)
                            r.damaged = True
                            self.caps = max(0, self.caps - 15 * net_dmg)
                            casualty_txt = ""
                            if r.alert_lvl >= 4 and guard_def == 0 and med_lvl == 0 and r.workers > 0 and self.total_dwellers > 3:
                                if r.overtime > 0:
                                    r.overtime -= 1
                                    r.workers -= 1
                                self.total_dwellers -= 1
                                self.morale = max(5.0, self.morale - 6.0)
                                casualty_txt = " ПОГИБ РАБОЧИЙ!"
                            self.add_event(
                                f"ЧП УР.{r.alert_lvl} ({r.floor + 1}-{r.col + 1}): ЗАЩИТА {total_def}, УРОН -{net_dmg} УР.{casualty_txt}",
                                ctx,
                            )
                        else:
                            self.add_event(f"ОХРАНА СЕКТОРА ПОЛНОСТЬЮ ОТБИЛА ЧП УР.{r.alert_lvl} ({r.floor + 1}-{r.col + 1})!", ctx)
                        r.alert = None
                        continue
                eff = r.workers * (1.0 + (r.level - 1) * 0.25)
                if r.type == "POWER":
                    p_prod += eff * 1.65
                elif r.type == "DINER" and self.power > 5:
                    f_prod += eff * 1.65
                elif r.type == "WATER" and self.power > 5:
                    w_prod += eff * 1.65
        exp_men = sum(e["count"] for e in self.expeditions)
        inside_pop = max(1, self.total_dwellers - exp_men)
        f_use = inside_pop * 0.11
        w_use = inside_pop * 0.11
        if self.digging:
            p_use += 0.85
            w_use += self.digging["workers"] * 0.30
            self.digging["timer"] -= dt * speed
            if self.digging["timer"] <= 0:
                new_f = self.digging["floor"]
                self.grid.append([_VaultRoom(new_f, c) for c in range(self.cols)])
                self.digging = None
                self.add_event(f"ГОРИЗОНТ #{new_f + 1} ПРОЛОЖЕН! БРИГАДА ВЕРНУЛАСЬ В РЕЗЕРВ.", ctx)
                self.save()
        self.net_power = (p_prod - p_use) * 60.0 * 0.08
        self.net_food = (f_prod - f_use) * 60.0 * 0.08
        self.net_water = (w_prod - w_use) * 60.0 * 0.08
        sim_dt = dt * 0.08 * speed
        self.power = max(0.0, min(100.0, self.power + (p_prod - p_use) * sim_dt))
        self.food = max(0.0, min(100.0, self.food + (f_prod - f_use) * sim_dt))
        self.water = max(0.0, min(100.0, self.water + (w_prod - w_use) * sim_dt))
        req_culture = math.ceil(len(self.grid) / 3.0)
        _, _, ot_cnt = self.get_busy_workers()
        supply_pen = (15.0 if (self.food < 30 or self.water < 30) else 0.0) + (15.0 if self.power < 10 else 0.0)
        target_morale = 95.0 - max(0.0, req_culture - cinemas) * 10.0 - max(0.0, req_culture - museums) * 10.0 - ot_cnt * 3.0 - supply_pen
        target_morale = max(5.0, min(100.0, target_morale))
        self.morale += (target_morale - self.morale) * min(1.0, dt * 0.15)
        if self.morale < 15.0 and self.total_dwellers > 3:
            self.breed_cd -= dt * speed
            if self.breed_cd <= 0:
                self.breed_cd = 120.0
                self.total_dwellers -= 1
                self.add_event(f"ЖИТЕЛЬ ПОКИНУЛ УБЕЖИЩЕ (МОРАЛЬ {int(self.morale)}%)! ОСТАЛОСЬ: {self.total_dwellers}", ctx)
        for ex in self.expeditions[:]:
            ex["timer"] -= dt * speed
            if ex["timer"] <= 0:
                self.expeditions.remove(ex)
                cfg_e = EXPEDITION_RANGES[ex["range_idx"]]
                risk = cfg_e["risk"] * (0.5 if self.has_medbay() else 1.0)
                survivors = sum(1 for _ in range(ex["count"]) if random.random() >= risk)
                lost = ex["count"] - survivors
                self.total_dwellers = max(2, self.total_dwellers - lost)
                if lost > 0:
                    self.morale = max(5.0, self.morale - 4.0 * lost)
                if survivors > 0:
                    loot = random.randint(cfg_e["min_c"], cfg_e["max_c"]) * survivors
                    self.caps += loot
                    recruit_chance = 0.10 + ex["range_idx"] * 0.08
                    found_man = 0
                    if self.total_dwellers < self.get_pop_cap() and random.random() < recruit_chance:
                        self.total_dwellers += 1
                        found_man = 1
                    extra_txt = " + ПРИВЕЛИ ВЫЖИВШЕГО!" if found_man else ""
                    loss_txt = f" (ПОГИБЛО: {lost})" if lost else ""
                    msg = f"РАЗВЕДКА ВЕРНУЛАСЬ: +{loot} КР.{extra_txt}{loss_txt}"
                else:
                    msg = f"ГРУППА РАЗВЕДКИ ({lost} ЧЕЛ.) ПРОПАЛА В ПУСТОШИ!"
                self.add_event(msg, ctx)
                self.save()
        self.breed_cd -= dt * speed
        if self.breed_cd <= 0:
            morale_bonus = 30.0 if self.morale > 75 else 0.0
            self.breed_cd = max(90.0, 220.0 - self.get_radio_bonus() * 15.0 - morale_bonus)
            if self.total_dwellers < self.get_pop_cap() and self.food > 45 and self.water > 45 and self.morale >= 45:
                self.total_dwellers += 1
                self.add_event(f"ПОПОЛНЕНИЕ В УБЕЖИЩЕ! НАСЕЛЕНИЕ: {self.total_dwellers}/{self.get_pop_cap()}", ctx)
        if self.power > 35 and self.food > 35 and self.water > 35:
            inc = (0.16 + total_levels * 0.025 + museums * 0.08 + self.get_radio_bonus() * 0.03) * speed
            self.caps_acc += inc * dt
            if self.caps_acc >= 1.0:
                g = int(self.caps_acc)
                self.caps += g
                self.caps_acc -= g
        self.event_cd -= dt * speed
        if self.event_cd <= 0:
            active_cnt = sum(1 for row in self.grid for r in row if r.alert is not None)
            last_al = getattr(self, "last_alert_real", 0.0)
            if active_cnt == 0 and (now - last_al) >= 180.0:
                cands = [r for row in self.grid for r in row if r.type != "EMPTY" and r.alert is None]
                if cands:
                    t = random.choice(cands)
                    t.alert = random.choice(["ЯДЕРЖУКИ", "ПОЖАР", "РЕЙДЕРЫ", "УТЕЧКА РАДИАЦИИ"])
                    t.alert_lvl = random.randint(1, min(5, 1 + len(self.grid) // 2))
                    t.alert_timer = 150.0 if background else 90.0
                    self.last_alert_real = now
                    _play_alarm_siren()
                    self.add_event(f"ТРЕВОГА УР.{t.alert_lvl}! {t.alert} -> ЭТ.{t.floor + 1}-{t.col + 1}!", ctx)
            self.event_cd = random.uniform(300.0, 720.0)
        self.autosave_cd -= dt
        if self.autosave_cd <= 0:
            self.save()
            self.autosave_cd = 20.0
        if self.food <= 0 or self.water <= 0:
            self.trigger_crisis(ctx)


VAULT = VaultSimulation()


def update_and_draw_vault_hud(ctx, margin_x, margin_y):
    VAULT.step(ctx, background=True)
    screen = ctx["screen"]
    W = ctx["WIDTH"]
    DIM_GREEN = ctx["DIM_GREEN"]
    AMBER, RED = (255, 195, 45), (255, 70, 60)
    clock_font = ctx["clock_font"]
    clock_font_size = ctx["clock_font_size"]
    is_en = (ctx["t"].lang_code == "en")
    alert_room = VAULT.get_active_alert_room()
    low_res = (VAULT.power < 30 or VAULT.food < 30 or VAULT.water < 30)
    if getattr(VAULT, "cryo_mode", False):
        col = (110, 225, 255)
        txt = f"[VAULT: CRYO-STASIS [F2] | {VAULT.caps} CAPS]" if is_en else f"[БУНКЕР: АНАБИОЗ [F2] | {VAULT.caps} КР.]"
    elif getattr(VAULT, "thaw_timer", 0.0) > 0.0:
        col = AMBER
        rem_s = int(VAULT.thaw_timer)
        txt = f"[VAULT: THAWING {rem_s}S [F2]]" if is_en else f"[БУНКЕР: РАЗМОРОЗКА {rem_s}С [F2]]"
    elif alert_room:
        col = RED if (int(time.time() * 3) % 2 == 0) else AMBER
        txt = (
            f"[VAULT: ALERT LV.{alert_room.alert_lvl} FL.{alert_room.floor + 1}-{alert_room.col + 1} [F2]]"
            if is_en
            else f"[БУНКЕР: ЧП УР.{alert_room.alert_lvl} ЭТ.{alert_room.floor + 1}-{alert_room.col + 1} [F2]]"
        )
    elif low_res:
        col = AMBER
        txt = f"[VAULT: LOW RES [F2] | {VAULT.caps} CAPS]" if is_en else f"[БУНКЕР: ДЕФИЦИТ [F2] | {VAULT.caps} КР.]"
    else:
        col = DIM_GREEN
        txt = f"[VAULT: NOMINAL [F2] | {VAULT.caps} CAPS]" if is_en else f"[БУНКЕР: ШТАТНО [F2] | {VAULT.caps} КР.]"
    surf = clock_font.render(txt, True, col)
    screen.blit(surf, (W - margin_x - surf.get_width(), margin_y + (clock_font_size + 4) * 3 + 2))


def vault_shelter_screen(ctx):
    screen = ctx["screen"]
    W, H = ctx["WIDTH"], ctx["HEIGHT"]
    GREEN, DIM_GREEN, DARK_GREEN, BG = ctx["GREEN"], ctx["DIM_GREEN"], ctx["DARK_GREEN"], ctx["BG_COLOR"]
    AMBER, RED = (255, 195, 45), (255, 70, 60)
    font, small_font = ctx["font"], ctx["small_font"]
    draw_text, draw_scanlines = ctx["draw_text"], ctx["draw_scanlines"]
    draw_clock_widget = ctx["draw_clock_widget"]
    snd_key, snd_enter, snd_error = ctx["snd_key"], ctx["snd_enter"], ctx["snd_error"]
    emergency_exit = ctx["emergency_exit"]
    corp = ctx["t"].branding.get("corp_name", "BUNKER-OS")
    is_en = (ctx["t"].lang_code == "en")
    sel_f, sel_c = 0, 0
    floor_scroll = 0
    active_al = VAULT.get_active_alert_room()
    if active_al:
        sel_f, sel_c = active_al.floor, active_al.col
    modal = None
    build_idx = 0
    exp_cnt = 1
    exp_rng = 0
    dig_workers = 2
    clock = pygame.time.Clock()
    VAULT.last_tick = time.time()
    while True:
        clock.tick(ctx["ui"].hw["fps"])
        VAULT.step(ctx, background=False)
        if sel_f < len(VAULT.grid) and VAULT.grid[sel_f][sel_c].damaged:
            VAULT.grid[sel_f][sel_c].damaged = False
            raw_inspect = f"ОСМОТРЕН ОТСЕК ЭТ.{sel_f + 1}-{sel_c + 1} (ТРЕБУЕТСЯ ВОССТАНОВЛЕНИЕ УРОВНЯ)."
            VAULT.log = _tr_log(raw_inspect, is_en)
        screen.fill(BG)
        mx = int(W * 0.05)
        my = int(H * 0.04)
        step_y = font.get_height() + 5
        reg_used, ot_cnt = VAULT.get_assigned_counts()
        quota = VAULT.get_regular_quota()
        aw_quota = VAULT.get_awake_quota()
        free_reg = max(0, quota - reg_used)
        free_aw = max(0, aw_quota - ot_cnt)
        total_avail = free_reg + free_aw
        exp_men = sum(e["count"] for e in VAULT.expeditions)
        draw_text(f"{corp} // {'VAULT OVERSEER CONSOLE' if is_en else 'ПУЛЬТ УБЕЖИЩА'}", mx, my, GREEN)
        if VAULT.cryo_mode:
            draw_text("[РЕЖИМ АНАБИОЗА]" if not is_en else "[CRYO-STASIS ACTIVE]", mx + int(W * 0.52), my, (110, 225, 255), small_font)
        elif VAULT.thaw_timer > 0:
            mm_t, ss_t = int(VAULT.thaw_timer) // 60, int(VAULT.thaw_timer) % 60
            draw_text(f"[РАЗМОРОЗКА: {mm_t:02d}:{ss_t:02d}]" if not is_en else f"[THAWING: {mm_t:02d}:{ss_t:02d}]", mx + int(W * 0.58), my, AMBER, small_font)
        stat_line = (
            f"CAPS: {VAULT.caps} | POP: {VAULT.total_dwellers}/{VAULT.get_pop_cap()} | "
            f"SHIFT: {reg_used}/{quota} | RESERVE(OT): {ot_cnt}/{aw_quota} | MORALE: {int(VAULT.morale)}%"
            if is_en else
            f"КРЫШКИ: {VAULT.caps} | НАСЕЛЕНИЕ: {VAULT.total_dwellers}/{VAULT.get_pop_cap()} | "
            f"СМЕНА: {reg_used}/{quota} | РЕЗЕРВ(СВ): {ot_cnt}/{aw_quota} | МОРАЛЬ: {int(VAULT.morale)}%"
        )
        draw_text(stat_line, mx, my + step_y, DIM_GREEN, small_font)
        draw_clock_widget(mx, my)
        bar_y = int(my + step_y * 2.0)
        bar_w = int(W * 0.21)
        bar_h = 14
        res_items = [
            ("POWER" if is_en else "ЭНЕРГИЯ", VAULT.power, VAULT.net_power),
            ("FOOD" if is_en else "ЕДА", VAULT.food, VAULT.net_food),
            ("WATER" if is_en else "ВОДА", VAULT.water, VAULT.net_water),
        ]
        for idx, (r_lbl, r_val, r_net) in enumerate(res_items):
            bx = mx + idx * (bar_w + int(W * 0.03))
            sign = "+" if r_net >= 0 else ""
            lbl_txt = f"{r_lbl}: {int(r_val)}% ({sign}{r_net:.1f}{'/m' if is_en else '/м'})"
            draw_text(lbl_txt, bx, bar_y - small_font.get_height() - 2, GREEN if r_val > 30 else RED, small_font)
            pygame.draw.rect(screen, DIM_GREEN, (bx, bar_y, bar_w, bar_h), 1)
            fw = int((bar_w - 4) * (r_val / 100.0))
            if fw > 0:
                pygame.draw.rect(screen, GREEN if r_val > 30 else RED, (bx + 2, bar_y + 2, fw, bar_h - 4))
        total_rows = len(VAULT.grid) + 1
        vis_rows = 4
        if sel_f >= total_rows:
            sel_f = total_rows - 1
        if sel_f < floor_scroll:
            floor_scroll = sel_f
        elif sel_f >= floor_scroll + vis_rows:
            floor_scroll = sel_f - vis_rows + 1
        grid_top = bar_y + bar_h + 14
        grid_bottom = int(H - step_y * 2.5)
        elev_w = 34
        gap_x, gap_y = 12, 10
        start_x = mx + elev_w + 12
        room_w = (W - start_x - mx - gap_x * (VAULT.cols - 1)) // VAULT.cols
        room_h = (grid_bottom - grid_top - gap_y * (vis_rows - 1)) // vis_rows
        elev_h = vis_rows * (room_h + gap_y) - gap_y
        pygame.draw.rect(screen, DARK_GREEN, (mx, grid_top, elev_w, elev_h), 1)
        cab_y = grid_top + (sel_f - floor_scroll) * (room_h + gap_y) + 6
        pygame.draw.rect(screen, GREEN, (mx + 4, cab_y, elev_w - 8, max(12, room_h - 12)), 2)
        for v_i in range(vis_rows):
            f = floor_scroll + v_i
            if f >= total_rows:
                break
            ry = grid_top + v_i * (room_h + gap_y)
            full_w = W - start_x - mx
            f_lbl = f"{'F' if is_en else 'Э'}{f + 1}" if f < len(VAULT.grid) else "↓"
            draw_text(f_lbl, mx + 5, ry + room_h // 2 - 8, GREEN if sel_f == f else DIM_GREEN, small_font)
            if f == len(VAULT.grid):
                is_sel = (sel_f == f)
                pygame.draw.rect(screen, GREEN if is_sel else DIM_GREEN, (start_x, ry, full_w, room_h), 3 if is_sel else 1)
                if VAULT.digging:
                    rem = max(0, int(VAULT.digging["timer"]))
                    mm, ss = rem // 60, rem % 60
                    is_frozen = VAULT.cryo_mode or (VAULT.thaw_timer > 0)
                    if is_frozen:
                        dig_txt = (
                            f"EXCAVATION FL.{f + 1} [PAUSED — STASIS] — LEFT: {mm:02d}:{ss:02d}"
                            if is_en else
                            f"ПРОКЛАДКА ГОРИЗОНТА #{f + 1} [ПАУЗА — АНАБИОЗ] — ОСТАЛОСЬ: {mm:02d}:{ss:02d}"
                        )
                        draw_text(dig_txt, start_x + 14, ry + room_h // 2 - 8, (110, 225, 255), small_font)
                        draw_room_icon(screen, "JACKHAMMER", start_x + full_w - 36, ry + room_h // 2, 26, DIM_GREEN)
                    else:
                        dig_txt = (
                            f"EXCAVATING FLOOR #{f + 1} — LEFT: {mm:02d}:{ss:02d}  |  CREW: {VAULT.digging['workers']}"
                            if is_en else
                            f"ПРОКЛАДКА ГОРИЗОНТА #{f + 1} — ОСТАЛОСЬ: {mm:02d}:{ss:02d}  |  БРИГАДА: {VAULT.digging['workers']} ЧЕЛ."
                        )
                        draw_text(dig_txt, start_x + 14, ry + 10, AMBER, small_font)
                        shake = int(math.sin(time.time() * 25) * 2)
                        draw_room_icon(screen, "JACKHAMMER", start_x + full_w - 36, ry + room_h // 2 + shake, 26, AMBER)
                        floor_y = ry + room_h - 10
                        pygame.draw.line(screen, DIM_GREEN, (start_x + 8, floor_y), (start_x + full_w - 60, floor_y), 1)
                        for w_i in range(VAULT.digging["workers"]):
                            px = start_x + 40 + w_i * 45 + int(math.sin(time.time() * 3 + w_i) * 8)
                            pygame.draw.circle(screen, GREEN, (px, floor_y - 16), 3, 1)
                            pygame.draw.line(screen, GREEN, (px, floor_y - 13), (px, floor_y - 2), 1)
                else:
                    dig_cost = 120 * (f + 1)
                    dig_prompt = (
                        f"[ HORIZON #{f + 1}: SOLID ROCK — ENTER: START DRILLING ({dig_cost} CAPS) ]"
                        if is_en else
                        f"[ ГОРИЗОНТ #{f + 1}: НЕРАЗВЕДАННАЯ ПОРОДА — ENTER: НАЧАТЬ ПРОХОДКУ ({dig_cost} КР.) ]"
                    )
                    draw_text(dig_prompt, start_x + 14, ry + room_h // 2 - 8, GREEN if is_sel else DIM_GREEN, small_font)
                continue
            for c in range(VAULT.cols):
                r = VAULT.grid[f][c]
                rx = start_x + c * (room_w + gap_x)
                is_sel = (f == sel_f and c == sel_c)
                if r.alert:
                    b_col = RED if int(time.time() * 4) % 2 == 0 else AMBER
                    b_w = 3
                elif r.damaged:
                    b_col = RED
                    b_w = 3 if is_sel else 2
                elif is_sel:
                    b_col = GREEN
                    b_w = 3
                else:
                    b_col = DIM_GREEN
                    b_w = 1
                if r.type != "EMPTY":
                    pygame.draw.rect(screen, DARK_GREEN, (rx, ry, room_w, room_h))
                pygame.draw.rect(screen, b_col, (rx, ry, room_w, room_h), b_w)
                cfg = ROOM_TYPES[r.type]
                max_l = cfg["max_lvl"]
                up_cost = 60 * r.level
                coord = f"[{f + 1}-{c + 1}] "
                r_title_name = _rname(r.type, is_en)
                max_tag = (" MAX" if is_en else " МАКС") if r.level >= max_l else ""
                lvl_tag = f"LV.{r.level}" if is_en else f"УР.{r.level}"
                title_r = f"{coord}{r_title_name}" if r.type == "EMPTY" else f"{coord}{r_title_name} [{lvl_tag}{max_tag}]"
                draw_text(title_r, rx + 8, ry + 6, GREEN if is_sel else DIM_GREEN, small_font)
                if r.type != "EMPTY":
                    draw_room_icon(screen, r.type, rx + room_w - 22, ry + 22, 22, GREEN if is_sel else DIM_GREEN)
                if r.alert:
                    al_name = EN_ALERTS.get(r.alert, r.alert) if is_en else r.alert
                    al_txt = (
                        f"! {al_name} LV.{r.alert_lvl} ({int(r.alert_timer)}s) !"
                        if is_en else f"! {al_name} УР.{r.alert_lvl} ({int(r.alert_timer)}с) !"
                    )
                    res_hint = "[SPACE] - RESOLVE" if is_en else "[ПРОБЕЛ] - УСТРАНИТЬ"
                    draw_text(al_txt, rx + 8, ry + room_h // 2 - 8, RED, small_font)
                    draw_text(res_hint, rx + 8, ry + room_h // 2 + 10, AMBER, small_font)
                elif r.type != "EMPTY":
                    ot_tag = (f" (+{r.overtime} OT)" if is_en else f" (+{r.overtime} СВ)") if r.overtime > 0 else ""
                    if cfg["max_w"] > 0:
                        w_lbl = "WORK" if is_en else "РАБ"
                        u_lbl = "UP" if is_en else "АП"
                        sub_txt = f"{w_lbl}: {r.workers}/{cfg['max_w']}{ot_tag}" + (f" | {u_lbl}:{up_cost}" if r.level < max_l else "")
                    else:
                        b_lbl = "BEDS" if is_en else "МЕСТ"
                        u_lbl = "UP" if is_en else "АП"
                        sub_txt = f"{b_lbl}: +{4 * r.level}" + (f" | {u_lbl}:{up_cost}" if r.level < max_l else "")
                    draw_text(sub_txt, rx + 8, ry + 6 + small_font.get_height() + 2, GREEN if is_sel else DIM_GREEN, small_font)
                    floor_y = ry + room_h - 10
                    pygame.draw.line(screen, DIM_GREEN, (rx + 6, floor_y), (rx + room_w - 6, floor_y), 1)
                    is_frozen = VAULT.cryo_mode or (VAULT.thaw_timer > 0)
                    if is_frozen:
                        if r.type == "QUARTERS":
                            total_draw = min(6, max(2, VAULT.total_dwellers // 4))
                            for i in range(total_draw):
                                px = int(rx + r.people_rel_x[i] * room_w)
                                py = floor_y - 2
                                p_col = (110, 225, 255) if VAULT.cryo_mode else AMBER
                                pygame.draw.rect(screen, p_col, (px - 4, py - 16, 8, 16), 1)
                                pygame.draw.circle(screen, p_col, (px, py - 12), 2, 1)
                    else:
                        visitors = min(4, max(0, VAULT.get_resting_dwellers() // 2)) if (r.type in ("CINEMA", "MUSEUM") and r.workers > 0) else 0
                        total_draw = min(6, r.workers + visitors)
                        for i in range(total_draw):
                            px = int(rx + r.people_rel_x[i] * room_w)
                            py = floor_y - 2
                            if i < r.workers:
                                p_col = AMBER if i >= (r.workers - r.overtime) else GREEN
                            else:
                                p_col = DIM_GREEN
                            pygame.draw.circle(screen, p_col, (px, py - 14), 3, 1)
                            pygame.draw.line(screen, p_col, (px, py - 11), (px, py - 4), 1)
                            pygame.draw.line(screen, p_col, (px - 3, py - 8), (px + 3, py - 8), 2)
                            pygame.draw.line(screen, p_col, (px, py - 4), (px - 2, py), 1)
                            pygame.draw.line(screen, p_col, (px, py - 4), (px + 2, py), 1)
        built_rooms = sum(1 for row in VAULT.grid for rm in row if rm.type != "EMPTY")
        dmg_rooms = [rm for row in VAULT.grid for rm in row if rm.damaged]
        if dmg_rooms:
            first_d = dmg_rooms[0]
            more_d = f" (+{len(dmg_rooms) - 1})" if len(dmg_rooms) > 1 else ""
            cnt_txt = (
                f"DAMAGED: FL.{first_d.floor + 1}-{first_d.col + 1}{more_d}!"
                if is_en else
                f"ПОВРЕЖДЕНО: ЭТ.{first_d.floor + 1}-{first_d.col + 1}{more_d}!"
            )
            cnt_col = RED if (int(time.time() * 4) % 2 == 0) else AMBER
        else:
            cnt_txt = (
                f"FLOORS: {len(VAULT.grid)} | BAYS: {built_rooms}/{len(VAULT.grid) * VAULT.cols}"
                if is_en else
                f"ЭТАЖЕЙ: {len(VAULT.grid)} | ОТСЕКОВ: {built_rooms}/{len(VAULT.grid) * VAULT.cols}"
            )
            cnt_col = DIM_GREEN
        cnt_surf = small_font.render(cnt_txt, True, cnt_col)
        screen.blit(cnt_surf, (W - mx - cnt_surf.get_width(), grid_bottom + 4))
        disp_log = _tr_log(VAULT.log, is_en)
        exp_info = (f" | IN WASTELAND: {exp_men}" if is_en else f" | В ПУСТОШИ: {exp_men} ЧЕЛ.") if exp_men > 0 else ""
        log_col = RED if ("ТРЕВОГА" in VAULT.log or "АВАРИЙНЫЙ" in VAULT.log or "ПРОПАЛА" in VAULT.log) else GREEN
        draw_text(f"> {disp_log}{exp_info}", mx, H - step_y * 2.1, log_col, small_font)
        hint_bar = (
            "ARROWS: MOVE |TAB: ALERT |ENTER: BUILD/UP |DEL: SCRAP |+/-: WORK |E: RECON |J: BOOK |SPACE: FIX |ESC: EXIT |C: CRYO"
            if is_en else
            "СТРЕЛКИ: ВЫБОР |TAB: ЧП |ENTER: СТРОИТЬ/АП |DEL: СНОС |+/-: РАБ |E: РАЗВЕДКА |J: КНИГА |ПРОБЕЛ: ЧП |ESC: МЕНЮ |C: АНАБИОЗ"
        )
        draw_text(hint_bar, mx, H - step_y * 1.1, DIM_GREEN, small_font)
        if modal == "BUILD":
            mw, mh = int(W * 0.46), int(H * 0.56)
            bx, by = (W - mw) // 2, (H - mh) // 2
            pygame.draw.rect(screen, BG, (bx, by, mw, mh))
            pygame.draw.rect(screen, GREEN, (bx, by, mw, mh), 3)
            draw_text("BUILD MODULE:" if is_en else "ПОСТРОЙКА МОДУЛЯ:", bx + 18, by + 14, GREEN, small_font)
            for idx, b_key in enumerate(BUILD_ORDER):
                c_cfg = ROOM_TYPES[b_key]
                ry_m = by + 44 + idx * (small_font.get_height() + 8)
                pref = "> " if idx == build_idx else "  "
                col = GREEN if idx == build_idx else DIM_GREEN
                cur_w = "CAPS" if is_en else "КР."
                draw_text(f"{pref}{_rname(b_key, is_en)} - {c_cfg['cost']} {cur_w}", bx + 20, ry_m, col, small_font)
                draw_room_icon(screen, b_key, bx + mw - 30, ry_m + 8, 16, col)
            draw_text("ENTER: BUILD | ESC: CANCEL" if is_en else "ENTER: ПОСТРОИТЬ | ESC: ОТМЕНА", bx + 18, by + mh - 26, DIM_GREEN, small_font)
        elif modal == "OVERTIME":
            mw, mh = int(W * 0.56), int(H * 0.28)
            bx, by = (W - mw) // 2, (H - mh) // 2
            pygame.draw.rect(screen, BG, (bx, by, mw, mh))
            pygame.draw.rect(screen, AMBER, (bx, by, mw, mh), 3)
            if is_en:
                draw_text("REGULAR SHIFT QUOTA FULL!", bx + 20, by + 16, AMBER, small_font)
                draw_text(f"OVERTIME CALL-UP COST: 25 CAPS  (TREASURY: {VAULT.caps} CAPS)", bx + 20, by + 46, GREEN, small_font)
                draw_text(f"DRAFT FROM AWAKE RESERVE ({free_aw} LEFT)? (-3% MORALE)", bx + 20, by + 76, DIM_GREEN, small_font)
                draw_text("[ ENTER — DRAFT (-25 CAPS) ]      [ ESC — CANCEL ]", bx + 20, by + mh - 32, GREEN, small_font)
            else:
                draw_text("ШТАТНАЯ СМЕНА (1/3) ИСЧЕРПАНА!", bx + 20, by + 16, AMBER, small_font)
                draw_text(f"СТОИМОСТЬ СВЕРХУРОЧНЫХ: 25 КР.  (В КАЗНЕ: {VAULT.caps} КР.)", bx + 20, by + 46, GREEN, small_font)
                draw_text(f"ВЫЗВАТЬ ИЗ БОДРСТВУЮЩЕГО РЕЗЕРВА (ОСТАЛОСЬ: {free_aw})? (-3% МОРАЛИ)", bx + 20, by + 76, DIM_GREEN, small_font)
                draw_text("[ ENTER — ВЫЗВАТЬ (-25 КР.) ]     [ ESC — ОТМЕНА ]", bx + 20, by + mh - 32, GREEN, small_font)
        elif modal == "EXPEDITION":
            mw, mh = int(W * 0.56), int(H * 0.36)
            bx, by = (W - mw) // 2, (H - mh) // 2
            cfg_e = EXPEDITION_RANGES[exp_rng]
            ot_need = max(0, exp_cnt - free_reg)
            c_food = cfg_e["food"] * exp_cnt
            c_water = cfg_e["water"] * exp_cnt
            c_caps = cfg_e["caps"] * exp_cnt + ot_need * 25
            risk_pct = int(cfg_e["risk"] * (50 if VAULT.has_medbay() else 100))
            pygame.draw.rect(screen, BG, (bx, by, mw, mh))
            pygame.draw.rect(screen, GREEN, (bx, by, mw, mh), 3)
            if is_en:
                draw_text("PREPARE WASTELAND RECON SQUAD:", bx + 20, by + 16, GREEN, small_font)
                draw_text(f"RANGE (UP/DOWN): < {EN_RANGES[exp_rng]} >", bx + 20, by + 48, AMBER, small_font)
                draw_text(f"SQUAD (LEFT/RIGHT): {exp_cnt} (OT: {ot_need}, AVAIL: {total_avail})", bx + 20, by + 78, GREEN, small_font)
                draw_text(f"COST: -{int(c_food)}% FOOD, -{int(c_water)}% WATER, -{c_caps} CAPS", bx + 20, by + 108, DIM_GREEN, small_font)
                draw_text(f"CASUALTY RISK: {risk_pct}% (MEDBAY HALVES RISK)", bx + 20, by + 136, DIM_GREEN, small_font)
                draw_text("[ ENTER — DISPATCH ]          [ ESC — CANCEL ]", bx + 20, by + mh - 32, GREEN, small_font)
            else:
                draw_text("ПОДГОТОВКА РАЗВЕДГРУППЫ В ПУСТОШЬ:", bx + 20, by + 16, GREEN, small_font)
                draw_text(f"ДАЛЬНОСТЬ (ВВЕРХ/ВНИЗ): < {cfg_e['name']} >", bx + 20, by + 48, AMBER, small_font)
                draw_text(f"СОСТАВ (ВЛЕВО/ВПРАВО): {exp_cnt} ЧЕЛ. (СВЕРХУР: {ot_need}, ДОСТУПНО: {total_avail})", bx + 20, by + 78, GREEN, small_font)
                draw_text(f"РАСХОД: -{int(c_food)}% ЕДЫ, -{int(c_water)}% ВОДЫ, -{c_caps} КР.", bx + 20, by + 108, DIM_GREEN, small_font)
                draw_text(f"РИСК ПОТЕРЬ: {risk_pct}% (МЕДПУНКТ СНИЖАЕТ ВДВОЕ)", bx + 20, by + 136, DIM_GREEN, small_font)
                draw_text("[ ENTER — ОТПРАВИТЬ ]          [ ESC — ОТМЕНА ]", bx + 20, by + mh - 32, GREEN, small_font)
        elif modal == "DIG":
            mw, mh = int(W * 0.56), int(H * 0.32)
            bx, by = (W - mw) // 2, (H - mh) // 2
            ot_need = max(0, dig_workers - free_reg)
            dig_cost = 120 * (len(VAULT.grid) + 1) + ot_need * 25
            dig_sec = max(60, 240 - (dig_workers - 1) * 45)
            pygame.draw.rect(screen, BG, (bx, by, mw, mh))
            pygame.draw.rect(screen, GREEN, (bx, by, mw, mh), 3)
            if is_en:
                draw_text(f"EXCAVATE NEW FLOOR #{len(VAULT.grid) + 1}:", bx + 20, by + 16, GREEN, small_font)
                draw_text(f"CREW (LEFT/RIGHT): {dig_workers} (OT: {ot_need}, AVAIL: {total_avail})", bx + 20, by + 48, AMBER, small_font)
                draw_text(f"DRILLING COST: {dig_cost} CAPS | TIME: {dig_sec // 60}M {dig_sec % 60:02d}S", bx + 20, by + 78, GREEN, small_font)
                draw_text("WARNING: POWER & WATER DRAIN INCREASES DURING DIGGING!", bx + 20, by + 108, DIM_GREEN, small_font)
                draw_text("[ ENTER — START DIG ]         [ ESC — CANCEL ]", bx + 20, by + mh - 32, GREEN, small_font)
            else:
                draw_text(f"ПРОХОДКА НОВОГО ГОРИЗОНТА #{len(VAULT.grid) + 1}:", bx + 20, by + 16, GREEN, small_font)
                draw_text(f"БРИГАДА (ВЛЕВО/ВПРАВО): {dig_workers} ЧЕЛ. (СВЕРХУР: {ot_need}, ДОСТУПНО: {total_avail})", bx + 20, by + 48, AMBER, small_font)
                draw_text(f"СТОИМОСТЬ БУРЕНИЯ: {dig_cost} КР. | ВРЕМЯ: {dig_sec // 60} МИН {dig_sec % 60:02d} СЕК", bx + 20, by + 78, GREEN, small_font)
                draw_text("ВНИМАНИЕ: НА ВРЕМЯ СТРОЙКИ РАСТЁТ РАСХОД ЭНЕРГИИ И ВОДЫ!", bx + 20, by + 108, DIM_GREEN, small_font)
                draw_text("[ ENTER — НАЧАТЬ ]          [ ESC — ОТМЕНА ]", bx + 20, by + mh - 32, GREEN, small_font)
        elif modal == "CRYO":
            mw, mh = int(W * 0.62), int(H * 0.30)
            bx, by = (W - mw) // 2, (H - mh) // 2
            pygame.draw.rect(screen, BG, (bx, by, mw, mh))
            pygame.draw.rect(screen, (110, 225, 255), (bx, by, mw, mh), 3)
            if is_en:
                draw_text("CRYO-CONSERVATION PROTOCOL (STASIS):", bx + 20, by + 16, (110, 225, 255), small_font)
                draw_text("USE ONLY IN CASE OF EXTREME NECESSITY!", bx + 20, by + 46, AMBER, small_font)
                draw_text("ALL DWELLERS MOVE TO QUARTERS; RESOURCES & ALERTS FREEZE.", bx + 20, by + 76, DIM_GREEN, small_font)
                draw_text("[ ENTER — ACTIVATE STASIS ]       [ ESC — CANCEL ]", bx + 20, by + mh - 32, GREEN, small_font)
            else:
                draw_text("ПРОТОКОЛ КРИО-КОНСЕРВАЦИИ (АНАБИОЗ):", bx + 20, by + 16, (110, 225, 255), small_font)
                draw_text("ИСПОЛЬЗОВАТЬ ТОЛЬКО В СЛУЧАЕ КРАЙНЕЙ НЕОБХОДИМОСТИ!", bx + 20, by + 46, AMBER, small_font)
                draw_text("ЖИТЕЛИ ПЕРЕВОДЯТСЯ В ЖИЛЫЕ БЛОКИ; РАСХОД И ЧП ОСТАНОВЛЕНЫ.", bx + 20, by + 76, DIM_GREEN, small_font)
                draw_text("[ ENTER — ЗАКОНСЕРВИРОВАТЬ ]      [ ESC — ОТМЕНА ]", bx + 20, by + mh - 32, GREEN, small_font)
        draw_scanlines()
        pygame.display.flip()
        for event in pygame.event.get():
            if _handle_global_event(event, emergency_exit):
                VAULT.save()
                continue
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    snd_key.play()
                    if modal:
                        modal = None
                    else:
                        VAULT.save()
                        return
                elif modal == "BUILD":
                    if event.key == pygame.K_UP:
                        snd_key.play()
                        build_idx = (build_idx - 1) % len(BUILD_ORDER)
                    elif event.key == pygame.K_DOWN:
                        snd_key.play()
                        build_idx = (build_idx + 1) % len(BUILD_ORDER)
                    elif event.key == pygame.K_RETURN:
                        chosen = BUILD_ORDER[build_idx]
                        cost = ROOM_TYPES[chosen]["cost"]
                        rm = VAULT.grid[sel_f][sel_c]
                        if VAULT.caps >= cost:
                            snd_enter.play()
                            VAULT.caps -= cost
                            rm.type = chosen
                            rm.level = 1
                            modal = None
                            VAULT.add_event(f"ПОСТРОЕНО: {ROOM_TYPES[chosen]['name']} (-{cost} КР.)", ctx, unread=False)
                            VAULT.save()
                        else:
                            snd_error.play()
                            VAULT.log = "НЕДОСТАТОЧНО КРЫШЕК!"
                elif modal == "OVERTIME":
                    if event.key == pygame.K_RETURN:
                        rm = VAULT.grid[sel_f][sel_c]
                        if VAULT.caps >= 25 and free_aw > 0:
                            snd_enter.play()
                            VAULT.caps -= 25
                            rm.workers += 1
                            rm.overtime += 1
                            VAULT.add_event(f"СВЕРХУРОЧНЫЕ: {ROOM_TYPES[rm.type]['name']} (-25 КР.)", ctx, unread=False)
                        else:
                            snd_error.play()
                            VAULT.log = "НЕТ СВОБОДНЫХ ЛЮДЕЙ ИЛИ КРЫШЕК (25 КР.)!"
                        modal = None
                elif modal == "EXPEDITION":
                    if event.key == pygame.K_LEFT and exp_cnt > 1:
                        snd_key.play()
                        exp_cnt -= 1
                    elif event.key == pygame.K_RIGHT and exp_cnt < min(3, total_avail):
                        snd_key.play()
                        exp_cnt += 1
                    elif event.key == pygame.K_UP:
                        snd_key.play()
                        exp_rng = (exp_rng - 1) % len(EXPEDITION_RANGES)
                    elif event.key == pygame.K_DOWN:
                        snd_key.play()
                        exp_rng = (exp_rng + 1) % len(EXPEDITION_RANGES)
                    elif event.key == pygame.K_RETURN:
                        r_cfg = EXPEDITION_RANGES[exp_rng]
                        ot_need = max(0, exp_cnt - free_reg)
                        tot_c = r_cfg["caps"] * exp_cnt + ot_need * 25
                        tot_f = r_cfg["food"] * exp_cnt
                        tot_w = r_cfg["water"] * exp_cnt
                        if total_avail >= exp_cnt and VAULT.caps >= tot_c and VAULT.food > tot_f + 5 and VAULT.water > tot_w + 5:
                            snd_enter.play()
                            VAULT.caps -= tot_c
                            VAULT.food -= tot_f
                            VAULT.water -= tot_w
                            VAULT.expeditions.append({"count": exp_cnt, "overtime": ot_need, "range_idx": exp_rng, "timer": float(r_cfg["sec"])})
                            VAULT.add_event(f"РАЗВЕДКА ({exp_cnt} ЧЕЛ., СВ:{ot_need}): {r_cfg['name']}", ctx, unread=False)
                            VAULT.save()
                            modal = None
                        else:
                            snd_error.play()
                            VAULT.log = "НЕДОСТАТОЧНО ПАЙКОВ, КРЫШЕК ИЛИ СМЕНЫ/РЕЗЕРВА!"
                elif modal == "DIG":
                    if event.key == pygame.K_LEFT and dig_workers > 1:
                        snd_key.play()
                        dig_workers -= 1
                    elif event.key == pygame.K_RIGHT and dig_workers < min(3, total_avail):
                        snd_key.play()
                        dig_workers += 1
                    elif event.key == pygame.K_RETURN:
                        ot_need = max(0, dig_workers - free_reg)
                        dig_cost = 120 * (len(VAULT.grid) + 1) + ot_need * 25
                        if total_avail >= dig_workers and VAULT.caps >= dig_cost and not VAULT.digging:
                            snd_enter.play()
                            VAULT.caps -= dig_cost
                            VAULT.digging = {
                                "floor": len(VAULT.grid),
                                "workers": dig_workers,
                                "overtime": ot_need,
                                "timer": float(max(60, int(240 / dig_workers))),
                            }
                            VAULT.add_event(f"НАЧАТА ПРОХОДКА ГОРИЗОНТА #{len(VAULT.grid) + 1} ({dig_workers} ЧЕЛ., СВ:{ot_need})", ctx, unread=False)
                            VAULT.save()
                            modal = None
                        else:
                            snd_error.play()
                            VAULT.log = "НЕ ХВАТАЕТ КРЫШЕК ИЛИ СВОБОДНОЙ СМЕНЫ/РЕЗЕРВА!"
                elif modal == "CRYO":
                    if event.key == pygame.K_RETURN:
                        snd_enter.play()
                        VAULT.cryo_mode = True
                        VAULT.thaw_timer = 0.0
                        VAULT.add_event("АКТИВИРОВАН ПРОТОКОЛ АНАБИОЗА: БУНКЕР ЗАКОНСЕРВИРОВАН.", ctx, unread=False)
                        VAULT.save()
                        modal = None
                else:
                    if event.key == pygame.K_UP:
                        snd_key.play()
                        sel_f = (sel_f - 1) % total_rows
                    elif event.key == pygame.K_DOWN:
                        snd_key.play()
                        sel_f = (sel_f + 1) % total_rows
                    elif event.key == pygame.K_LEFT and sel_f < len(VAULT.grid):
                        snd_key.play()
                        sel_c = (sel_c - 1) % VAULT.cols
                    elif event.key == pygame.K_RIGHT and sel_f < len(VAULT.grid):
                        snd_key.play()
                        sel_c = (sel_c + 1) % VAULT.cols
                    elif event.key == pygame.K_e:
                        if total_avail >= 1:
                            snd_enter.play()
                            exp_cnt, exp_rng = 1, 0
                            modal = "EXPEDITION"
                        else:
                            snd_error.play()
                            VAULT.log = "НЕТ СВОБОДНЫХ ЛЮДЕЙ В СМЕНЕ И БОДРСТВУЮЩЕМ РЕЗЕРВЕ!"
                    elif event.key == pygame.K_j:
                        from modules.lore import complaints_book_screen
                        snd_enter.play()
                        complaints_book_screen(ctx)
                        VAULT.last_tick = time.time()
                    elif event.key == pygame.K_c:
                        if VAULT.cryo_mode:
                            snd_enter.play()
                            VAULT.cryo_mode = False
                            VAULT.thaw_timer = 180.0
                            VAULT.add_event("ОТКЛЮЧЕНИЕ АНАБИОЗА: РАЗМОРОЗКА СИСТЕМ (3 МИН)...", ctx, unread=False)
                            VAULT.save()
                        elif VAULT.thaw_timer > 0:
                            snd_error.play()
                            VAULT.log = "ИДЁТ РАЗМОРОЗКА КРИОКАМЕР — ДОЖДИТЕСЬ ЗАВЕРШЕНИЯ!"
                        elif VAULT.get_active_alert_room():
                            snd_error.play()
                            VAULT.log = "НЕЛЬЗЯ ВКЛЮЧИТЬ АНАБИОЗ ВО ВРЕМЯ ТРЕВОГИ!"
                        else:
                            snd_enter.play()
                            modal = "CRYO"
                    elif event.key == pygame.K_TAB:
                        target_r = VAULT.get_active_alert_room()
                        if not target_r:
                            dmg_list = [rm for row in VAULT.grid for rm in row if rm.damaged]
                            target_r = dmg_list[0] if dmg_list else None
                        if target_r:
                            snd_key.play()
                            sel_f, sel_c = target_r.floor, target_r.col
                            VAULT.log = (
                                f"JUMPED TO PRIORITY BAY: FL.{sel_f + 1}-{sel_c + 1}"
                                if is_en else
                                f"ПЕРЕХОД К ПРОБЛЕМНОМУ ОТСЕКУ: ЭТ.{sel_f + 1}-{sel_c + 1}"
                            )
                        else:
                            snd_error.play()
                    elif event.key == pygame.K_RETURN:
                        if sel_f == len(VAULT.grid):
                            if VAULT.digging:
                                snd_error.play()
                                VAULT.log = "ПРОХОДКА ЭТАЖА УЖЕ ВЕДЁТСЯ!"
                            elif total_avail >= 1:
                                snd_enter.play()
                                dig_workers = min(2, total_avail)
                                modal = "DIG"
                            else:
                                snd_error.play()
                                VAULT.log = "НЕТ СВОБОДНЫХ РАБОЧИХ В СМЕНЕ ДЛЯ СТРОЙКИ!"
                        else:
                            rm = VAULT.grid[sel_f][sel_c]
                            if rm.type == "EMPTY":
                                snd_enter.play()
                                build_idx = 0
                                modal = "BUILD"
                            else:
                                max_l = ROOM_TYPES[rm.type]["max_lvl"]
                                if rm.level >= max_l:
                                    snd_error.play()
                                    VAULT.log = f"ДОСТИГНУТ ПРЕДЕЛ МОДЕРНИЗАЦИИ (УР.{max_l})! РОЙТЕ ВГЛУБЬ!"
                                else:
                                    up_cost = 60 * rm.level
                                    if VAULT.caps >= up_cost:
                                        snd_enter.play()
                                        VAULT.caps -= up_cost
                                        rm.level += 1
                                        VAULT.add_event(f"МОДЕРНИЗАЦИЯ: {ROOM_TYPES[rm.type]['name']} ДО УР.{rm.level}", ctx, unread=False)
                                        VAULT.save()
                                    else:
                                        snd_error.play()
                                        VAULT.log = f"НУЖНО {up_cost} КРЫШЕК ДЛЯ МОДЕРНИЗАЦИИ!"
                    elif event.key in (pygame.K_DELETE, pygame.K_BACKSPACE) and sel_f < len(VAULT.grid):
                        rm = VAULT.grid[sel_f][sel_c]
                        if rm.type != "EMPTY":
                            refund = ROOM_TYPES[rm.type]["cost"] // 2
                            old_name = ROOM_TYPES[rm.type]["name"]
                            rm.workers = 0
                            rm.overtime = 0
                            rm.level = 1
                            rm.alert = None
                            rm.type = "EMPTY"
                            VAULT.caps += refund
                            snd_enter.play()
                            VAULT.add_event(f"ДЕМОНТАЖ: {old_name} (+{refund} КР.)", ctx, unread=False)
                            VAULT.save()
                        else:
                            snd_error.play()
                    elif event.key == pygame.K_SPACE and sel_f < len(VAULT.grid):
                        rm = VAULT.grid[sel_f][sel_c]
                        if rm.alert:
                            snd_enter.play()
                            VAULT.add_event(f"ЧП ({rm.alert} УР.{rm.alert_lvl}) УСТРАНЕНО! +25 КР.", ctx, unread=False)
                            rm.alert = None
                            VAULT.caps += 25
                    elif event.key in (pygame.K_EQUALS, pygame.K_KP_PLUS, pygame.K_RIGHTBRACKET) and sel_f < len(VAULT.grid):
                        rm = VAULT.grid[sel_f][sel_c]
                        max_w = ROOM_TYPES[rm.type]["max_w"]
                        if rm.type == "EMPTY" or max_w == 0:
                            snd_error.play()
                        elif rm.workers >= max_w:
                            snd_error.play()
                            VAULT.log = f"НА ОБЪЕКТЕ УЖЕ МАКСИМУМ РАБОТНИКОВ ({max_w}/{max_w})!"
                        elif free_reg > 0:
                            snd_key.play()
                            rm.workers += 1
                            VAULT.log = f"РАБОЧИЙ НАЗНАЧЕН В {_rname(rm.type, is_en)} (ШТАТНАЯ СМЕНА)."
                        elif free_aw > 0:
                            snd_enter.play()
                            modal = "OVERTIME"
                        else:
                            snd_error.play()
                            VAULT.log = "СМЕНА И БОДРСТВУЮЩИЙ РЕЗЕРВ ИСЧЕРПАНЫ (ОСТАЛЬНЫЕ СПЯТ)!"
                    elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS, pygame.K_LEFTBRACKET) and sel_f < len(VAULT.grid):
                        rm = VAULT.grid[sel_f][sel_c]
                        if rm.workers > 0:
                            snd_key.play()
                            if rm.overtime > 0:
                                rm.overtime -= 1
                            rm.workers -= 1
                            VAULT.log = "РАБОЧИЙ ОСВОБОЖДЁН НА ОТДЫХ."


def discover_holotapes(is_en=False):
    from modules.lore import open_founder_lore
    os.makedirs(GAMES_DIR, exist_ok=True)
    found = []
    for fn in sorted(os.listdir(GAMES_DIR)):
        if fn.endswith(".py") and not fn.startswith("_"):
            path = os.path.join(GAMES_DIR, fn)
            try:
                spec = importlib.util.spec_from_file_location(fn[:-3], path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                if hasattr(mod, "play") and hasattr(mod, "GAME_ID"):
                    default_title = getattr(mod, "GAME_TITLE", fn[:-3].upper())
                    title = getattr(mod, "GAME_TITLE_EN", default_title) if is_en else default_title
                    found.append((title, mod.GAME_ID, mod.play))
            except Exception:
                pass
    lore_title = "[BACKUP_1999_FINAL.HLD] FOUNDER" if is_en else "[BACKUP_1999_FINAL.HLD] АРХИВ"
    found.append((lore_title, "LORE_ARCHIVE", open_founder_lore))
    return found


def holotapes_menu(ctx):
    screen = ctx["screen"]
    W, H = ctx["WIDTH"], ctx["HEIGHT"]
    GREEN, DIM_GREEN, DARK_GREEN, BG = ctx["GREEN"], ctx["DIM_GREEN"], ctx["DARK_GREEN"], ctx["BG_COLOR"]
    font, small_font = ctx["font"], ctx["small_font"]
    draw_text, draw_scanlines = ctx["draw_text"], ctx["draw_scanlines"]
    draw_clock_widget, draw_radio_status_bar = ctx["draw_clock_widget"], ctx["draw_radio_status_bar"]
    snd_key, snd_tune = ctx["snd_key"], ctx["snd_radio_tune"]
    emergency_exit = ctx["emergency_exit"]
    is_en = (ctx["t"].lang_code == "en")
    arcade_title = ctx["t"].branding.get("arcade_name", "BUNKER FUN!")
    selected = 0
    clock = pygame.time.Clock()
    VAULT.last_tick = time.time()
    while True:
        VAULT.step(ctx, background=True)
        scores_data = load_highscores()
        tapes = discover_holotapes(is_en)
        back_lbl = "< EJECT HOLOTAPE (BACK)" if is_en else "< ИЗВЛЕЧЬ ГОЛОДИСК (НАЗАД В МЕНЮ)"
        items = tapes + [(back_lbl, "BACK", None)]
        if selected >= len(items):
            selected = 0
        screen.fill(BG)
        mx = int(W * 0.06)
        my = int(H * 0.08)
        step_y = font.get_height() + 10
        draw_text(f"{arcade_title} // {'LOAD HOLOTAPE' if is_en else 'ЗАГРУЗИТЬ ГОЛОДИСК'}", mx, my, GREEN)
        draw_text("DETECTED DATA MEDIA:" if is_en else "ОБНАРУЖЕНЫ НОСИТЕЛИ ДАННЫХ:", mx, my + step_y, DIM_GREEN)
        draw_clock_widget(mx, my)
        update_and_draw_vault_hud(ctx, mx, my)
        draw_text("=" * 42, mx, my + step_y * 2, DARK_GREEN)
        left_w = int(W * 0.48)
        for idx, (label, _, _) in enumerate(items):
            y = my + step_y * (3.5 + idx)
            if idx == selected:
                pygame.draw.rect(screen, DARK_GREEN, (mx - 8, y - 2, left_w, font.get_height() + 6))
                draw_text(f"> {label[:34]}", mx, y, GREEN)
            else:
                draw_text(f"  {label[:34]}", mx, y, GREEN)
        box_x = mx + left_w + 22
        box_y = int(my + step_y * 3.5)
        box_w = W - box_x - mx
        box_h = int(step_y * 6.8)
        pygame.draw.rect(screen, DARK_GREEN, (box_x, box_y, box_w, box_h), 2)
        cur_key = items[selected][1]
        if cur_key == "LORE_ARCHIVE":
            draw_text("CLASSIFIED ARCHIVE:" if is_en else "СЕКРЕТНЫЙ АРХИВ:", box_x + 12, box_y + 10, GREEN, small_font)
            pygame.draw.line(screen, DARK_GREEN, (box_x + 10, box_y + 32), (box_x + box_w - 10, box_y + 32), 1)
            draw_text("DISK_A:/BACKUP_1999_FINAL.HLD", box_x + 14, box_y + 46, DIM_GREEN, small_font)
            draw_text("SUBJECT: FOUNDER E. LUZIN" if is_en else "ТЕМА: ОСНОВАТЕЛЬ Е. ЛУЗИН", box_x + 14, box_y + 72, DIM_GREEN, small_font)
            draw_text("PRESS ENTER TO READ" if is_en else "НАЖМИТЕ ENTER ДЛЯ ЧТЕНИЯ", box_x + 14, box_y + 106, GREEN, small_font)
        elif cur_key != "BACK":
            draw_text("HIGH SCORES (TOP-5):" if is_en else "ТАБЛИЦА РЕКОРДОВ (ТОП-5):", box_x + 12, box_y + 10, GREEN, small_font)
            pygame.draw.line(screen, DARK_GREEN, (box_x + 10, box_y + 32), (box_x + box_w - 10, box_y + 32), 1)
            top_list = scores_data.get(cur_key, [])
            if top_list:
                for r_i, entry in enumerate(top_list):
                    ry = box_y + 42 + r_i * (small_font.get_height() + 10)
                    col = GREEN if r_i == 0 else DIM_GREEN
                    draw_text(f"{r_i + 1}.  [{entry['name']}]   .....   {entry['score']}", box_x + 16, ry, col, small_font)
            else:
                draw_text("NO RECORDS YET." if is_en else "РЕКОРДОВ ПОКА НЕТ.", box_x + 16, box_y + 46, DIM_GREEN, small_font)
        else:
            draw_text("HOLOTAPE DRIVE EMPTY." if is_en else "ПРИВОД ГОЛОДИСКОВ ПУСТ.", box_x + 14, box_y + 16, DIM_GREEN, small_font)
        draw_radio_status_bar(mx, step_y)
        tape_hint = "ENTER: RUN HOLOTAPE | ESC: BACK" if is_en else "ENTER: ЗАПУСК ГОЛОДИСКА | ESC: НАЗАД"
        draw_text(tape_hint, mx, H - step_y * 2, DARK_GREEN, small_font)
        draw_scanlines()
        pygame.display.flip()
        for event in pygame.event.get():
            if _handle_global_event(event, emergency_exit):
                continue
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    snd_key.play()
                    return
                elif event.key == pygame.K_UP:
                    snd_key.play()
                    selected = (selected - 1) % len(items)
                elif event.key == pygame.K_DOWN:
                    snd_key.play()
                    selected = (selected + 1) % len(items)
                elif event.key == pygame.K_RETURN:
                    _, cmd, play_fn = items[selected]
                    if cmd == "BACK":
                        snd_key.play()
                        return
                    elif callable(play_fn):
                        snd_tune.play()
                        res_score = play_fn(ctx)
                        if isinstance(res_score, (int, float)) and is_new_highscore(cmd, int(res_score)):
                            initials = arcade_initials_screen(ctx, items[selected][0], int(res_score))
                            record_highscore(cmd, initials, int(res_score))
        clock.tick(ctx["ui"].hw["fps"])