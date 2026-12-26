# 🖥️ BUNKER-OS // Retro CRT Terminal & Vault Overseer Console

[![License: GPL v3](https://img.shields.io/badge/LICENSE-GPL%20v3-14ff00?style=for-the-badge&logo=gnu&logoColor=14ff00&labelColor=0a190a)](LICENSE.txt)
[![Platform: Windows](https://img.shields.io/badge/PLATFORM-WINDOWS-14ff00?style=for-the-badge&logo=windows&logoColor=14ff00&labelColor=0a190a)](#%F0%9F%9A%80-quick-start)
[![Python: 3.8+](https://img.shields.io/badge/PYTHON-3.8%2B-14ff00?style=for-the-badge&logo=python&logoColor=14ff00&labelColor=0a190a)](#option-b-run-from-source)
[![Donate: Send Caps](https://img.shields.io/badge/DONATE-SEND%20CAPS-14ff00?style=for-the-badge&logo=githubsponsors&logoColor=14ff00&labelColor=0a190a)](#-support-the-bunker-voluntary-donations)

**BUNKER-OS** is a retro-futuristic green-phosphor CRT terminal shell and real-time underground Vault management simulator for Windows. Designed specifically to breathe new life into classic hardware (such as **Intel Core 2 Duo** machines, netbooks, and 4:3 CRT monitors in garages, workshops, or home setups) while running smoothly on modern PCs.

> 🇷🇺 **[Русская версия описания ниже](#-описание-на-русском-языке)**

---

## 📺 Preview & Screenshots

<p align="center">
  <a href="https://www.youtube.com/watch?v=wGIp8pS9INk" target="_blank">
    <img src="assets/00_trailer_cover.png" alt="BUNKER-OS Official Trailer & Live Demo" width="800">
  </a>
  <br>
  <b>▶️ <a href="https://www.youtube.com/watch?v=wGIp8pS9INk" target="_blank">Watch Official Gameplay Trailer on YouTube</a></b>
</p>

| Overseer Main Terminal | Vault Overseer Console (`[F2]`) |
| :---: | :---: |
| ![Main Menu](assets/01_main_menu.png) | ![Vault Console](assets/02_vault_overseer.png) |

| Radio & Live Oscilloscope | CCTV Surveillance Feed |
| :---: | :---: |
| ![Radio](assets/03_radio_oscilloscope.png) | ![CCTV](assets/04_cctv.png) |

| Holotapes Arcade Menu | Stack-3000 Holotape |
| :---: | :---: |
| ![Arcade Menu](assets/05_arcade.png) | ![Tetris](assets/06_tetris.png) |

---

## ✨ Key Features

* **Authentic CRT Interface:** Green phosphor palette, scanlines, procedural floppy drive & mechanical keyboard audio synthesis, boot diagnostics, and password / memory-hack login minigame.
* **Vault Overseer Console (`[F2]`):** Real-time underground bunker simulation that continues running in the background while you listen to the radio or read logs:
  * **10 Specialized Bays:** Power Generator, Diner, Water Purification, Living Quarters, Cinema, Museum, Guard Post, Medbay, Radio Room, and Workshop.
  * **Humane 3-Watch Labor Code:** 1/3 Regular Shift, 1/3 Awake Reserve (draftable for Overtime), and 1/3 protected Resting Watch, plus emergency Cryo-Stasis protocol (`[C]`).
  * **Sector Defense & Recon:** Respond to emergencies (Nuke-Beetles, Fires, Raiders, Rad-Leaks) with dual-tone alarm sirens and send scout teams into the Wasteland.
  * **Daily Briefings & Complaints Book (`[J]`):** Morning (09:00) and evening (19:00) dweller notes and Recon Department reports reflecting current Vault morale.
* **Multimedia & CCTV (`libVLC`):**
  * Online radio receiver with live audio oscilloscope (`data/radio.csv`) and local music player (`data/Music/`).
  * 3 Day/Night surveillance cameras (`cam1_day.mp4` / `cam1_night.mp4`, etc.) plus IPTV & RTSP IP-camera support (`data/tv.m3u`).
* **BUNKNET Browser & System Utilities:** Embedded graphical **Links2** browser, file manager, text/log reader, built-in Windows `CMD` shell, and real-time CPU/RAM/Disk monitor.
* **Holotapes Arcade (6 Retro Minigames with Auto-Save):** Built-in **Atomic Command**, **Wasteland Patrol**, **Steel Frontier**, **Orbital Shield**, **Minefield**, and **Stack-3000** with persistent TOP-5 highscores and automatic progress saving on `[ESC]` so you never lose a game during a Vault emergency.
* **Instant Bilingual Toggle (`[F9]`):** Switch between **Russian** and **English** on the fly from any menu.
* **Moddable Architecture:** Drop custom `.py` minigames into `games/` or menu add-ons into `plugins/`.

---

## 🚀 Quick Start

### Option A: Portable Release (No Python Required)
1. Download the latest archive from the **Releases** tab and extract it to any folder (e.g., `C:\BunkerTerminal`).
2. Run **`BunkerTerminal.exe`**.
3. *(Optional)* To replace the standard Windows desktop (`explorer.exe`) with BUNKER-OS for a dedicated terminal PC, run **`shell_scripts\SET_AS_SHELL.bat`**. To revert back, run **`shell_scripts\RESTORE_DESKTOP.bat`** or press **`[F12]`** inside the terminal.

### Option B: Run from Source
1. Install **Python 3.8+** (32-bit or 64-bit) and **VLC Media Player** (matching architecture) or place portable VLC binaries into `tools/vlc/`.
2. Place `links-g.exe` into `tools/links/`.
3. Install dependencies and launch:
   ```bash
   pip install pygame python-vlc psutil
   python main.py
   ```
   *(Default password: `123` — changeable in **Overseer Settings**).*

---

## ⌨️ Core Hotkeys

| Key | Action |
| :--- | :--- |
| **`[ARROWS]`** | Navigate menus, Vault bays, and lists |
| **`[ENTER]`** | Select / Build / Upgrade bay / Dig new floor |
| **`[F2]`** | Quick-jump to Vault Overseer Console |
| **`[F9]`** | Instant language switch (`RU` / `EN`) |
| **`[F12]`** | Emergency exit to Windows Explorer |
| **`[TAB]`** | Quick-jump to active alert or damaged bay |
| **`[SPACE]`** | Resolve active emergency in selected bay |
| **`[E]`** | Prepare Wasteland Recon expedition |
| **`[J]`** | Open Daily Briefing & Complaints Book |
| **`[C]`** | Activate / Disengage Cryo-Stasis protocol |
| **`[+]` / `[-]`** | Adjust volume or assign/remove bay workers |

---


## 🔋 Support the Bunker (Voluntary Donations)

**BUNKER-OS** is completely free and open-source under **GNU GPL v3.0**. There are no paywalls or locked features. If this terminal brought some retro-futuristic vibes to your old PC or workshop, you can send a voluntary tip ("Caps") to support future updates:

[![Send Caps (RU / SBP)](https://img.shields.io/badge/DONATE-SEND%20CAPS-14ff00?style=for-the-badge&logo=githubsponsors&logoColor=14ff00&labelColor=0a190a)](https://pay.cloudtips.ru/p/c7d1fad6) [![Send Caps (Global)](https://img.shields.io/badge/BOOSTY-VOLUNTARY%20TIP-f15f2c?style=for-the-badge&logo=boosty&logoColor=white&labelColor=1a1a1a)](https://boosty.to/evgenyluzin/donate)


> *All donations are strictly voluntary gifts with no goods, services, or obligations in return.*


---

## 📜 Credits & License

* **Concept, Design, Lore & Testing:** Evgeny Luzin (Евгений Лузин)
* **Core Engine & Logic:** AI Co-Pilot (2026)
* **Trailer Soundtrack:** *"Broken Hearts and Blue Moons"* by **kaazoom** (via Pixabay)
* **License:** Distributed under the **GNU General Public License v3.0 (GPL-3.0)**. See `LICENSE.txt` for details.

---

# 🇷🇺 Описание на русском языке

**BUNKER-OS** — ретро-терминал с зелёным ЭЛТ-экраном и симулятор Смотрителя подземного Убежища в реальном времени для Windows. Создан, чтобы дать вторую жизнь классическому «железу» (включая ПК уровня **Intel Core 2 Duo**, старые нетбуки и ЭЛТ-мониторы 4:3 в гараже или мастерской), но отлично работает и на современных компьютерах.

### Основные возможности
* **Атмосфера старого терминала:** зелёный люминофор, сканерные полосы, процедурный синтез звука дисковода и клавиш, экран загрузки BIOS и мини-игра взлома пароля.
* **Пульт Убежища (`[F2]`):** автономная симуляция бункера, живущая в реальном времени даже в фоновом режиме (10 типов отсеков, 3 вахты по Трудовому кодексу, протокол крио-консервации `[C]`, оборона секторов, разведка Пустоши, утренняя и вечерняя планёрка с «Книгой жалоб и предложений»).
* **Мультимедиа и Видеонаблюдение (`libVLC`):** интернет-радио с живым осциллографом (`data/radio.csv`), фонотека, 3 камеры наблюдения с автоматическим переключением **День / Ночь** (`data/Video/cam1_day.mp4` и др.) и поддержка IPTV / RTSP-камер (`data/tv.m3u`).
* **Браузер BUNKNET и утилиты:** встроенный графический браузер **Links2**, файловый менеджер, читалка журналов, командная строка `CMD` и монитор ресурсов ПК.
* **Аркадные голодиски с автосохранением (6 ретро-игр):** встроенные **Atomic Command**, **Wasteland Patrol**, **Steel Frontier**, **Orbital Shield**, **Minefield** и **Stack-3000** с таблицей рекордов TOP-5 и мгновенным сохранением партии при выходе по `[ESC]`, если в бункере сработала сирена тревоги.
* **Мгновенное переключение языка (`[F9]`):** полный перевод интерфейса, лора и справочников на русский и английский языки.

### Запуск из исходного кода
```bash
pip install pygame python-vlc psutil
python main.py
```
*(Пароль по умолчанию: `123` — меняется в пункте **«Настройки Смотрителя»**. Подробное руководство Смотрителя находится прямо в терминале в разделе **«Журнал Смотрителя»** → `README_RU.txt` / `README_EN.txt`).*
