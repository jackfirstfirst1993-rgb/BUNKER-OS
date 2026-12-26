import os
import json
import random
import datetime
import pygame
from core.system import SAVES_DIR
from core.ui import GREEN, DIM_GREEN, DARK_GREEN, BG_COLOR

BRIEFING_SAVE_FILE = os.path.join(SAVES_DIR, "complaints_book.json")

FOUNDER_LORE_RU = """====================================================================
  [ОБНАРУЖЕН НЕОПОЗНАННЫЙ НОСИТЕЛЬ: DISK_A:/BACKUP_1999_FINAL.HLD]
  СТАТУС: ФАЙЛ ЗАТЕСАЛСЯ В БИБЛИОТЕКУ ИГР ПО ОШИБКЕ АРХИВАРИУСА
====================================================================

[ПРИМЕЧАНИЕ СИСАДМИНА УБЕЖИЩА]:
Хотел записать на эту дискету свежий "Патрол", но поверх вылезли
старые сводки о нашем Великом (и Ужасном) Отце-Основателе.
Удалять жалко — почитайте на досуге, откуда у нашего бункера ноги
растут. Данные разных академий расходятся, не обессудьте!

          .---.
        .'_..._'.
       / /  _  \\ \\       "ВЕЛИКИЙ И УЖАСНЫЙ"

      | |  (o)  | |      ЕВГЕНИЙ ЛУЗИН (УЗИН / Л'ОЗИН)
      | |   _   | |      (Отец-Основатель
       \\ \\ '---' /       и Главный Прораб)
        '._____.'
       ___|   |___
      /   |   |   \\
     /    |___|    \\

    |  [BUNKER-OS]  |

--------------------------------------------------------------------
ВЕРСИЯ №1: СЕВЕРО-АМЕРИКАНСКИЕ ОБЪЕДИНЕННЫЕ ШТАТЫ (САОШ)
Источник: Обгоревший жесткий диск из бункера в Неваде
--------------------------------------------------------------------
       .---------.
      /  _     _  \\      Д-р Бобби Смит-Кокакольный

     |  [O]---[O]  |     (Институт Диет-Колы и Бункеров,
     |      ^      |      штат Невада)
      \\   '---'   /
       '-._____.-'

Американские историки клянутся, что его звали ЮДЖИН Л. УЗИН
(Eugene L. Uzin). Гениальный стартапер, который по ошибке вырыл
40-метровый винный погреб вместо обычного, прикрутил люк от
субмарины и спас нацию от ядерного пепла. Код BUNKER-OS он якобы
написал за одну ночь на коленке, попивая диетическую колу.

--------------------------------------------------------------------
ВЕРСИЯ №2: ПАРИЖСКАЯ АКАДЕМИЯ ИЗЯЩНЫХ ИСКУССТВ И ВЫЖИВАНИЯ
Источник: Перфокарта, найденная в руинах Эйфелевой башни
--------------------------------------------------------------------
         .-----.
      .-'       '-.      Проф. Жан-Пьер де ля Круассан
     '--.-------.--'     (Парижская Академия Изящных

        | (o) (o) |       Бункеров и Шансона)
        |    ^    |
        |  ~===~  |
         '-------'

Французские академики отвергают версию САОШ. По их данным, мир
спас утонченный аристократ и парфюмер ЭЖЕН Л'ОЗИН (Eugene L'Ouzine)
из Прованса. Убежища он проектировал как "подземные шато для
ценителей прекрасного", а плеер VLC вшил в терминал Смотрителя
исключительно ради трансляций показа мод из разрушенного Милана.

--------------------------------------------------------------------
ВЕРСИЯ №3: РОССИЙСКАЯ АКАДЕМИЯ НАУК (РАН-ПОСТЪЯДЕР)
Источник: Тетрадь в клеточку из гаражного кооператива "Заря"
--------------------------------------------------------------------
         .-----.
       .'   *   '.       Акад. Иванов-Петровлысый
      /  ==   ==  \\      (Почетный Бетономешатель РАН,

     |  (o)   (o)  |      кавалер ордена Синей Изоленты)
     |      ^      |
      \\  #######  /
       '.#######.'

Отечественные ученые считают оба западных варианта наглой ложью.
Истинный создатель сети бункеров — наш родной прораб ЕВГЕНИЙ
ЛЕОНИДОВИЧ ЛУЗИН. Никакого шато он не строил, а варил бетон марки
М1000 и скупал списанные люки от подлодок. Именно он ввел священный
график "сутки через трое" и примотал вентиляцию синей изолентой.

--------------------------------------------------------------------
[ЗАКЛЮЧЕНИЕ СОВЕТА СТАРЕЙШИН УБЕЖИЩА]:
Неважно, круассаны он ел, бургеры или сушки с чаем — главное, что
стены толстые, генератор гудит, а ядер-жуки сидят снаружи!
Слава Великому и Ужасному Евгению Лузину (Узину / Л'Озину)!
===================================================================="""
FOUNDER_LORE_EN = """====================================================================
  [UNIDENTIFIED MEDIA DETECTED: DISK_A:/BACKUP_1999_FINAL.HLD]
  STATUS: FILE MIXED INTO GAME ARCHIVE BY ARCHIVIST ERROR
====================================================================

[VAULT SYSADMIN NOTE]:
Tried to write a fresh copy of 'Patrol' onto this floppy, but old
files about our Great (and Terrible) Founding Father surfaced.
Too good to delete — read on your break where our Vault came from.

          .---.
        .'_..._'.
       / /  _  \\ \\       "THE GREAT AND TERRIBLE"

      | |  (o)  | |      EVGENY LUZIN (UZIN / L'OUZINE)
      | |   _   | |      (Founding Father
       \\ \\ '---' /       & Chief Foreman)
        '._____.'
       ___|   |___
      /   |   |   \\
     /    |___|    \\

    |  [BUNKER-OS]  |

--------------------------------------------------------------------
THEORY #1: UNITED AMERICAN STATES (UAS)
Source: Charred hard drive from a Nevada bunker
--------------------------------------------------------------------
American historians swear his name was EUGENE L. UZIN. A brilliant
startup founder who accidentally dug a 40-meter wine cellar, bolted
a submarine hatch onto it, and saved the nation from nuclear ash,
writing BUNKER-OS in one night while sipping diet cola.

--------------------------------------------------------------------
THEORY #2: PARISIAN ACADEMY OF FINE ARTS & SURVIVAL
Source: Punch card found in the ruins of the Eiffel Tower
--------------------------------------------------------------------
French scholars reject the UAS claim. According to them, the world
was saved by refined aristocrat EUGENE L'OUZINE of Provence, who
designed vaults as 'underground chateaus' and embedded VLC purely
to stream fashion shows from ruined Milan.

--------------------------------------------------------------------
THEORY #3: ACADEMY OF POST-NUCLEAR SCIENCES
Source: Checkered notebook from Garage Co-op 'Zarya'
--------------------------------------------------------------------
Domestic scientists call both Western versions pure fiction. The
true creator is Chief Foreman EVGENY LEONIDOVICH LUZIN, who poured
M1000 concrete, bought decommissioned submarine hatches, invented the
sacred '1-day-on, 3-days-off' shift, and fixed vents with blue tape.

--------------------------------------------------------------------
[VAULT COUNCIL CONCLUSION]:
Whether he ate croissants, burgers, or tea biscuits — the walls are
thick, the generator hums, and the rad-roaches stay outside!
Glory to Great Evgeny Luzin (Uzin / L'Ouzine)!
===================================================================="""

COMPLAINTS_RU = {
    "high": [
        "Нашел лапу рад-жука в чае — интересный букет получился, с легкой кислинкой!",
        "Спорили в столовой: месье Л'Озин был графом из Прованса или нашим прорабом? Решили, что графом-прорабом!",
        "В водокачке вода сегодня почти не светится. Спасибо, Смотритель, заботишься!",
        "Смена сутки через трое — это же чистый курорт! На поверхности вообще без выходных.",
        "Рейдеры опять долбились в дверь, но мы им в щелочку спели шансон — ушли в слезах.",
        "В столовой выдали сухарь 2024 года урожая. Выдержанный, как коньяк месье Лузина!",
        "Поставил раскладушку прямо у генератора — тепло, уютно, волосы прикольно встают дыбом.",
        "Поймал в вентиляции мутировавшего таракана. Научил приносить гаечный ключ!",
        "Скинулись с мужиками крышками, купили на посту охраны новую рогатку. Теперь мы сила!",
    ],
    "mid": [
        "В генераторной опять что-то искрит. Замотал синей изолентой по заветам РАН — дотянет.",
        "Вода на вкус как ржавый гвоздь, но хотя бы мокрая. Жить можно.",
        "Опять спорили в курилке: если Узин из Люксембурга, откуда у него люк от советской подлодки?",
        "Ядер-жук пробежал мимо столовой, посмотрел на нашу кашу и сам ушел обратно в вентиляцию.",
        "Сижу на посту охраны. Рейдеров нет, скучно. Проверяю, сколько раз моргнет лампа за минуту.",
        "Смена как смена: три часа крутишь вентиль, пять часов делаешь вид, что крутишь вентиль.",
        "В жилом блоке кто-то храпит так, что срабатывает датчик сейсмической активности.",
        "Слышал, на поверхности ядерная зима. Ну хоть комаров нет, и то хлеб.",
        "Нач. охраны: Техник 2 часа 5 раз подряд вскрывал заклинившую гермодверь отвёрткой, забыв просто опустить стекло в соседнем окне поста.",

    ],
    "low": [
        "Вода на исходе, еды нет, зато Смотритель сидит в теплом кресле и кнопки нажимает!",
        "Если я еще раз пойду в генераторную без выходного, я подключу клеммы к стулу Смотрителя.",
        "У рейдеров сила 5, у нашей охраны 3. Может, сразу ключ от гермодвери им вынесем, чего тянуть?",
        "Какой еще парижский аристократ?! Только наш Лузин мог так криво спроектировать вентиляцию!",
        "Вчера в супе плавал болт М12. Сегодня только гайка. Куда делся болт, я спрашиваю?!",
        "Сверхурочные за крышки? Да за такие гроши пусть ядер-жуки сами воду качают!",
        "Кто-то написал на стене жилого блока 'Смотритель — жадина'. Не знаю кто, но почерк красивый.",
    ],
}

SCOUT_REPORTS_RU = {
    "high": [
        "[ОТДЕЛ РАЗВЕДКИ] Выходил на поверхность — красота! Радиация приятно бодрит, аж веснушки засветились.",
        "[ОТДЕЛ РАЗВЕДКИ] Видел вдалеке стаю рад-жуков. Помахал им каской — они в ответ лапками помахали!",
        "[ОТДЕЛ РАЗВЕДКИ] Нашел на руинах старую вывеску 'L'Ouzine Paris'. Чуть не прослезился — правда был француз!",
        "[ОТДЕЛ РАЗВЕДКИ] Свежий воздух Пустоши после нашей вентиляции — чистый бальзам! Правда, противогаз жмет.",
    ],
    "mid": [
        "[ОТДЕЛ РАЗВЕДКИ] Нашел целый чемодан довоенных фантиков. Богатство так себе, но шуршат приятно.",
        "[ОТДЕЛ РАЗВЕДКИ] Опять отправили в дождь. Зонтиков месье Л'Озина на складе, как назло, не осталось.",
        "[ОТДЕЛ РАЗВЕДКИ] Рейдеры посмотрели на мой дырявый противогаз, вздохнули и ушли. За своего приняли.",
        "[ОТДЕЛ РАЗВЕДКИ] Главное — не наступить в светящуюся лужу. Наступил. Теперь читаю в темноте без фонарика.",
        "[ОТДЕЛ РАЗВЕДКИ] А сапоги нынче хреновые стали, подошва отходит.",
    ],
    "low": [
        "[ОТДЕЛ РАЗВЕДКИ] Отправили в разведку с одним гаечным ключом. В следующий раз сразу вилку выдай, Смотритель.",
        "[ОТДЕЛ РАЗВЕДКИ] На Пустоши шансов выжить больше, чем в нашей столовой после вчерашней каши.",
        "[ОТДЕЛ РАЗВЕДКИ] Выдали противогаз, заклеенный синей изолентой. Дышать нельзя, зато смотрится патриотично.",
        "[ОТДЕЛ РАЗВЕДКИ] Если не вернусь из следующей разведки — прошу считать меня ушедшим в бессрочный отпуск.",
    ],
}
COMPLAINTS_EN = {
    "high": [
        "Found a nuke-beetle leg in my afternoon tea — bold flavor profile, slight citrus kick!",
        "Debated in the diner: was Monsieur L'Ouzine a French count or a Nevada contractor? Settled on 'Count of Concrete'!",
        "The water from the pump barely glows in the dark today. Thanks for caring, Overseer!",
        "This '1-on, 3-off' shift schedule feels like a beach resort compared to the Wasteland.",
        "Raiders banged on the blast door again, so we sang polka through the intercom. They left crying.",
        "Diner served a 2024 vintage hardtack cracker. Aged finer than Monsieur Luzin's reserve!",
        "Moved my cot right next to the reactor — warm, cozy, and my hair stands up for free.",
        "Found a weird bootleg holotape about the Founder in the arcade list. That guy was everywhere!",
        "Caught a mutated roach in the vents. Trained him to fetch a 10mm socket wrench!",
        "Chipped in some caps with the boys and bought a new slingshot for Guard Duty. Unstoppable now!",
    ],
    "mid": [
        "Generator is sparking again. Wrapped it in blue duct tape per Academy specs — should hold.",
        "Water tastes like a rusty penny, but hey, at least it's wet. Five stars.",
        "Argued on break: if Uzin was from Luxembourg, where did he score a Soviet sub hatch?",
        "A nuke-beetle peeked into the diner, took one look at our mystery meat, and crawled right back.",
        "Pulling guard duty. No raiders, dead quiet. Counting how many times the bulb flickers per minute.",
        "Same old shift: three hours turning a valve, five hours pretending to turn a valve.",
        "Someone in the living quarters snores loud enough to trip the seismic alarm.",
        "Got paid in bottlecaps again. Might play solitary checkers — nowhere else to spend them.",
        "Heard it's nuclear winter up top. Well, at least there are no mosquitoes.",
        "Chief of Security: Tech spent 2 hours picking the jammed blast door 5 times in a row, forgetting he could just roll down the guard booth window.",

    ],
    "low": [
        "Water's running dry, food's low, yet the Overseer sits in a padded chair pushing buttons!",
        "Make me pull one more double shift in the reactor and I'm wiring the terminals to your chair.",
        "Raiders are Level 5, our guards are Level 3. Why not just hand them the blast door keys now?",
        "Parisian aristocrat my foot! Only Foreman Luzin could route air ducts like a pretzel.",
        "Yesterday there was a hex bolt in my stew. Today just a nut. Where did the bolt go, Overseer?!",
        "Overtime pay in caps? For this chump change, let the nuke-beetles pump the water!",
        "Someone spray-painted 'Overseer is a cheapskate' on the barracks wall. Great penmanship, though.",
        "If morale drops any lower, we're renaming this place 'The E.L. Luzin Memorial Bunker'.",
    ],
}

SCOUT_REPORTS_EN = {
    "high": [
        "[RECON DEPT] Went topside — gorgeous view! That background radiation really brings out my freckles.",
        "[RECON DEPT] Spotted a pack of nuke-beetles. Waved my hard hat at them — they waved back. Classy!",
        "[RECON DEPT] Found a rusted 'L'Ouzine Paris' neon sign in the ruins. Guess the French guy was real!",
        "[RECON DEPT] Fresh Wasteland air beats our recycled vents any day — even through a tight gas mask.",
        "[RECON DEPT] Met a stray mutt outside. Tried to pet him, but he had two heads and I only have two hands.",
    ],
    "mid": [
        "[RECON DEPT] Found a whole briefcase of pre-war paper bills. Worthless, sure, but great for origami.",
        "[RECON DEPT] Sent out in acid rain again. Naturally, Monsieur Luzin forgot to stock umbrellas.",
        "[RECON DEPT] Raiders took one look at my patched gas mask, sighed, and walked away. Thought I was one of them.",
        "[RECON DEPT] Stepped in a glowing puddle. Silver lining: I can read in the dark without a wrist-comp now.",
        "[RECON DEPT] Checked a ruined diner topside — 'Out to Lunch' sign is still hanging. Respect the hustle.",
        "[RECON DEPT] Man, they really don't make combat boots like they used to...",
    ],
    "low": [
        "[RECON DEPT] Sent me out with nothing but a wrench. Next time just hand me a spork, Overseer.",
        "[RECON DEPT] Honestly, survival odds in the Wasteland beat eating yesterday's mystery stew again.",
        "[RECON DEPT] They say scouts might not make it back. With our shift schedule, that's a promotion.",
        "[RECON DEPT] Issued a gas mask held together by blue tape. Can't breathe, but it looks patriotic.",
        "[RECON DEPT] If I don't return from the next run, consider it my permanent PTO.",
    ],
}
def _load_briefings():
    if not os.path.isfile(BRIEFING_SAVE_FILE):
        return {"entries": [], "unread": False}
    try:
        with open(BRIEFING_SAVE_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and "entries" in d:
            return d
    except Exception:
        pass
    return {"entries": [], "unread": False}


def _save_briefings(data):
    os.makedirs(SAVES_DIR, exist_ok=True)
    try:
        with open(BRIEFING_SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def check_and_update_briefing(morale, has_scouts=False, lang="ru"):
    now = datetime.datetime.now()
    slot = None
    if now.hour >= 19:
        slot = f"{now.strftime('%Y-%m-%d')}_19"
    elif now.hour >= 9:
        slot = f"{now.strftime('%Y-%m-%d')}_09"
    if not slot:
        return _load_briefings().get("unread", False)

    data = _load_briefings()
    entries = data.get("entries", [])
    if any(e.get("slot") == slot for e in entries):
        return data.get("unread", False)

    is_en = (lang == "en")
    days_ru = ("ПОНЕДЕЛЬНИК", "ВТОРНИК", "СРЕДА", "ЧЕТВЕРГ", "ПЯТНИЦА", "СУББОТА", "ВОСКРЕСЕНЬЕ")
    days_en = ("MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY")
    day_name = days_en[now.weekday()] if is_en else days_ru[now.weekday()]
    shift_lbl = ("EVENING BRIEFING" if now.hour >= 19 else "MORNING BRIEFING") if is_en else ("ВЕЧЕРНЯЯ ПЛАНЁРКА" if now.hour >= 19 else "УТРЕННЯЯ ПЛАНЁРКА")
    header = f"{day_name} {now.strftime('%d/%m/%Y %H:%M')} — {shift_lbl}"

    tier = "high" if morale > 55 else ("mid" if morale >= 35 else "low")
    c_pool = COMPLAINTS_EN[tier] if is_en else COMPLAINTS_RU[tier]
    s_pool = SCOUT_REPORTS_EN[tier] if is_en else SCOUT_REPORTS_RU[tier]

    if random.random() < 0.20:
        lines = ["No complaints, suggestions, or recon reports for today." if is_en else "Жалоб, предложений и отчётов на сегодня нет."]
    else:
        cnt = random.randint(2, 3)
        lines = random.sample(c_pool, min(cnt, len(c_pool)))
        if has_scouts or random.random() < 0.55:
            lines[-1] = random.choice(s_pool)

    entries.insert(0, {"slot": slot, "ts": now.timestamp(), "header": header, "lines": lines})
    cutoff = now.timestamp() - 7 * 86400
    data["entries"] = [e for e in entries if e.get("ts", now.timestamp()) >= cutoff][:20]
    data["unread"] = True
    _save_briefings(data)
    return True


def open_founder_lore(ctx):
    from modules.files import read_text_file_screen
    is_en = (ctx["t"].lang_code == "en")
    txt = FOUNDER_LORE_EN if is_en else FOUNDER_LORE_RU
    os.makedirs(SAVES_DIR, exist_ok=True)
    tmp_path = os.path.join(SAVES_DIR, "_founder_lore.tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(txt)
    read_text_file_screen(ctx, tmp_path, newest_first=False)


def complaints_book_screen(ctx):
    from modules.files import read_text_file_screen
    from modules.shelter import VAULT
    is_en = (ctx["t"].lang_code == "en")
    check_and_update_briefing(VAULT.morale, len(VAULT.expeditions) > 0, ctx["t"].lang_code)
    data = _load_briefings()
    data["unread"] = False
    _save_briefings(data)

    title = "VAULT COMPLAINTS & SUGGESTIONS BOOK (7-DAY ARCHIVE)" if is_en else "КНИГА ЖАЛОБ И ПРЕДЛОЖЕНИЙ УБЕЖИЩА (АРХИВ ЗА 7 ДНЕЙ)"
    out = ["=" * 64, f"  {title}", "=" * 64, ""]
    if not data["entries"]:
        out.append("  No records yet. Briefings arrive daily at 09:00 and 19:00." if is_en else "  Записей пока нет. Сводки приходят ежедневно в 09:00 и 19:00.")
    else:
        for ent in data["entries"]:
            out.append(f"[{ent['header']}]")
            for ln in ent["lines"]:
                out.append(f"  * {ln}")
            out.append("-" * 64)

    os.makedirs(SAVES_DIR, exist_ok=True)
    tmp_path = os.path.join(SAVES_DIR, "_complaints.tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    read_text_file_screen(ctx, tmp_path, newest_first=False)
