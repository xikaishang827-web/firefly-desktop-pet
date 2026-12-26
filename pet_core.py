"""Data, persistence, and dialogue for 流萤 · 萤火桌宠.

The visual windows live in pet_ui.py; this module deliberately has no Qt
dependency so the state and dialogue layers can be tested on their own.
"""
from __future__ import annotations

import json
import os
import random
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Iterable, Sequence

APP_NAME = "流萤 · 萤火桌宠"
APP_TITLE = "萤火桌宠"
VERSION = "1.2.0"
FOCUS_SECONDS = 25 * 60
MAX_BOND = 100
DEFAULT_BOND = 68

# 「睡前约定」：默认每天晚上 22:30 自动进入睡眠并发出晚安提醒。
# 如果电脑在设定时间时不在线，只要在宽限窗口内启动程序，也会补发一次。
DEFAULT_BEDTIME_ENABLED = True
DEFAULT_BEDTIME_HOUR = 22
DEFAULT_BEDTIME_MINUTE = 30
BEDTIME_GRACE_HOURS = 4

# 「情感陪伴」：久坐与喝水提醒的默认间隔（分钟），以及提醒文案的冷却。
DEFAULT_SIT_INTERVAL_MIN = 60
DEFAULT_WATER_INTERVAL_MIN = 45
REMINDER_MIN_INTERVAL_MIN = 20  # 同类提醒至少间隔这么久，避免刷屏
IDLE_RESET_SECONDS = 90  # 鼠标/键盘静默超过该时间视为已经离开座位

# 「实用工具」：待办与倒数日的持久化文件名。
TODO_FILE = "todos.json"
ANNIVERSARY_FILE = "anniversaries.json"

# Each entry is (spoken line, expression frame).
GREETINGS: list[tuple[str, str]] = [
    ("开拓者，今天也一起去看萤火虫吧。", "idle"),
    ("你来啦。我刚把今天的萤火收进灯里。", "happy"),
    ("今天的风很温柔，适合慢慢走一走。", "idle"),
    ("开拓者，今天也一起去看萤火虫吧。我会一直在这里，陪你慢慢走。", "idle"),
    ("只要你还记得我，我就一直在。", "shy"),
]

CHAT_LINES: list[tuple[str, str]] = [
    ("你知道吗？萤火虫发光的频率，像是在说“我在这里”。", "idle"),
    ("如果累了，就靠在我这里休息一下吧。我不会走开。", "shy"),
    ("今天有好好吃饭吗？哪怕是小小的一口也好。", "idle"),
    ("梦里的天空，总是比现实更亮一点。", "idle"),
    ("嘿……被这样看着，我会有点不好意思的。", "shy"),
    ("等这场梦醒来，我们还要一起去看真正的星空。", "happy"),
    ("我也会害怕，但只要你在，我就想再勇敢一点。", "shy"),
    ("橡果蛋糕要趁热吃。嗯，这是很重要的常识。", "happy"),
    ("你专注的时候，我会安静地陪着你。", "idle"),
    ("下雨的话也没关系，我带了伞。", "idle"),
    ("走慢一点吧，我想把这段路记得更久一些。", "shy"),
    ("晚安之前，要记得原谅今天的自己。", "idle"),
    ("有时我会想，如果梦有颜色，大概就是今晚这种青色。", "idle"),
    ("把灯留在这里吧。只要你回头，就能看见我。", "shy"),
    ("今天的夜空很安静，适合把没说出口的话慢慢讲完。", "idle"),
    ("别担心，我会把每一步都记在萤火里。", "happy"),
    ("唔……刚才想到哪里了？啊，对了，是萤火虫。", "confused"),
    ("脑袋里好像有好多星星在转……不过见到你就不晕了。", "dizzy"),
    ("诶？今天的星星好像比昨天更亮了一点。", "surprised"),
]

PAT_LINES: list[tuple[str, str]] = [
    ("被摸摸头了……好像，有点安心。", "shy"),
    ("嘿嘿，再摸一下，我也不会介意的。", "wink"),
    ("唔……头发要被你揉乱啦。", "shy"),
    ("只要这样待着，我就很高兴。", "happy"),
    ("开拓者的手心，暖暖的。", "shy"),
]

FEED_LINES: list[tuple[str, str]] = [
    ("橡果蛋糕！嗯……是梦一样甜的味道。", "wink"),
    ("这份甜味，我会好好记住的。", "shy"),
    ("慢一点吃也可以，我不着急。", "idle"),
    ("谢谢你。下一次，换我做给你吃吧。", "happy"),
    ("是草莓的味道……嘿嘿，被发现了。", "shy"),
]

FOCUS_START_LINES: list[tuple[str, str]] = [
    ("好，我陪你一起专注。累了就看看我。", "idle"),
    ("灯已经准备好了。我们就从这一刻开始吧。", "idle"),
    ("安静下来以后，连萤火都变亮了。", "idle"),
]

FOCUS_STOP_LINES: list[tuple[str, str]] = [
    ("今天先到这里。剩下的，明天再慢慢来。", "idle"),
    ("没关系，能坐下来一会儿，就已经很好了。", "idle"),
]

FOCUS_DONE_LINES: list[tuple[str, str]] = [
    ("专注结束啦！你做得很好，起身看看窗外吧。", "cheer"),
    ("二十五分钟，辛苦啦。喝口水，再伸个懒腰吧。", "cheer"),
]

SLEEP_LINES: list[tuple[str, str]] = [
    ("嘘……流萤在梦里数萤火虫。", "sleepy"),
    ("晚安。如果做了好梦，要讲给我听。", "sleepy"),
]

GOODNIGHT_LINES: list[tuple[str, str]] = [
    ("把今天的事交给星星吧。晚安，开拓者，做个好梦。", "sleepy"),
    ("愿你今晚的梦里，有一整片萤火虫和很轻的风。晚安。", "sleepy"),
    ("夜深了，别再熬夜啦。我会在这里守着你，晚安。", "sleepy"),
    ("关掉屏幕，盖好被子，去睡个好觉吧。晚安，明天见。", "sleepy"),
    ("今晚也辛苦啦。你值得一个软软的、长长的好梦。晚安。", "sleepy"),
    ("嘘——萤火虫都困了。我们也睡觉吧，晚安，开拓者。", "sleepy"),
]

WAKE_LINES: list[tuple[str, str]] = [
    ("早安……我刚刚梦见了一片很亮的星空。", "idle"),
    ("唔，睡得有点迷糊。现在是什么时候了？", "shy"),
]

SIT_LINES: list[tuple[str, str]] = [
    ("已经坐了挺久啦……要不要站起来，活动一下肩膀？", "confused"),
    ("唔，一直盯着屏幕，眼睛也会累的。起来走走吧，我在这儿等你。", "worried"),
    ("开拓者，伸展一下手指，看看窗外的远处吧。", "idle"),
    ("悄悄说：久坐对腰不好哦。我陪你一起站起来！", "shy"),
]

WATER_LINES: list[tuple[str, str]] = [
    ("叮——喝水时间到！保持水润，才有力气继续冒险。", "wink"),
    ("嗯……喉咙有没有干干的？去喝一口水再回来吧。", "idle"),
    ("流萤检查过了，你的水杯需要支援啦！", "surprised"),
]

HOURLY_LINES: dict[int, tuple[str, str]] = {
    7: ("早上好，开拓者。新的一天，也请多多指教。", "happy"),
    12: ("中午啦，吃过饭了吗？别忘了稍作休息。", "idle"),
    18: ("傍晚了呢。今天的辛苦，就到这里吧。", "idle"),
    22: ("夜深了……如果还不困，就再陪我一会儿吧。", "sleepy"),
}

DAYTIME_HELLO: list[tuple[str, str]] = [
    ("早上好呀，开拓者。今天也是适合出发的日子。", "happy"),
    ("早安。萤火虫们都睡了，换我陪你。", "idle"),
]

AFTERNOON_HELLO: list[tuple[str, str]] = [
    ("下午好。阳光正好，适合慢慢做事。", "idle"),
    ("午后的风很轻，要一起歇一会儿吗？", "shy"),
]

EVENING_HELLO: list[tuple[str, str]] = [
    ("晚上好。辛苦了一天，慢慢来就好。", "idle"),
    ("夜晚的萤火最亮。我在这里陪你。", "shy"),
]

# 农历/节气复杂的节日不内置，只覆盖公历固定日期；括号内是给流萤的称呼。
HOLIDAY_LINES: dict[tuple[int, int], list[tuple[str, str]]] = {
    (1, 1): [("新年快乐，开拓者！今年的每一步，都有我陪你。", "cheer")],
    (2, 14): [("今天是情人节……那个，这个蛋糕，分你一半。", "shy")],
    (5, 1): [("劳动节快乐！记得让手和眼睛都休息一下。", "wink")],
    (6, 1): [("儿童节快乐。今天，我们都是小孩子。", "happy")],
    (10, 1): [("假期开始啦！想好要去哪里玩了吗？", "excited")],
    (12, 24): [("平安夜呢。愿你今晚被温柔的光包围。", "shy")],
    (12, 25): [("圣诞节快乐！我准备了小小的星星礼物。", "wink")],
    (12, 31): [("今年的最后一天。谢谢你陪我走过，明年也请多指教。", "happy")],
}


def resource_path(*parts: str) -> Path:
    """Resolve bundled files both from source and from a PyInstaller one-file exe."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base.joinpath(*parts)


def data_dir() -> Path:
    """Writable user data directory (never the temporary PyInstaller folder).

    Normal installs use %APPDATA%/FireflyPet. If that location is locked down
    (some classroom / sandbox profiles restrict new folders), fall back to the
    system temp directory or the home directory instead of crashing the pet.
    Last-resort read/write errors are also swallowed by load_state/save_state.
    """
    base = os.environ.get("APPDATA") or os.environ.get("XDG_CONFIG_HOME")
    candidates: list[Path] = []
    if base:
        candidates.append(Path(base) / "FireflyPet")
    candidates.append(Path(tempfile.gettempdir()) / "FireflyPet")
    candidates.append(Path.home() / ".firefly_pet")
    for folder in candidates:
        try:
            folder.mkdir(parents=True, exist_ok=True)
            if folder.is_dir():
                return folder
        except OSError:
            continue
    return candidates[-1]


@dataclass
class PetState:
    bond: int = DEFAULT_BOND
    focus_end: float | None = None
    topmost: bool = True
    pet_x: int | None = None
    pet_y: int | None = None
    seen_guide: bool = False
    sleeping: bool = False
    bedtime_enabled: bool = DEFAULT_BEDTIME_ENABLED
    bedtime_hour: int = DEFAULT_BEDTIME_HOUR
    bedtime_minute: int = DEFAULT_BEDTIME_MINUTE
    bedtime_last_notified: str = ""
    # 情感陪伴
    sit_enabled: bool = True
    sit_interval_min: int = DEFAULT_SIT_INTERVAL_MIN
    sit_last_ts: float = 0.0
    sit_last_input: float = 0.0
    water_enabled: bool = True
    water_interval_min: int = DEFAULT_WATER_INTERVAL_MIN
    water_last_ts: float = 0.0
    hourly_chime_enabled: bool = True
    hourly_last_label: str = ""
    last_greeting_slot: str = ""
    # 实用工具
    screen_seconds_today: int = 0
    screen_day: str = ""

    def clamp(self) -> "PetState":
        self.bond = max(0, min(MAX_BOND, int(self.bond)))
        if self.focus_end is not None:
            try:
                self.focus_end = float(self.focus_end)
            except (TypeError, ValueError):
                self.focus_end = None
        if self.pet_x is not None:
            self.pet_x = int(self.pet_x)
        if self.pet_y is not None:
            self.pet_y = int(self.pet_y)
        self.topmost = bool(self.topmost)
        self.seen_guide = bool(self.seen_guide)
        self.sleeping = bool(self.sleeping)
        self.bedtime_enabled = bool(self.bedtime_enabled)
        try:
            self.bedtime_hour = int(self.bedtime_hour)
        except (TypeError, ValueError):
            self.bedtime_hour = DEFAULT_BEDTIME_HOUR
        try:
            self.bedtime_minute = int(self.bedtime_minute)
        except (TypeError, ValueError):
            self.bedtime_minute = DEFAULT_BEDTIME_MINUTE
        self.bedtime_hour = max(0, min(23, self.bedtime_hour))
        self.bedtime_minute = max(0, min(59, self.bedtime_minute))
        if not isinstance(self.bedtime_last_notified, str):
            self.bedtime_last_notified = ""
        else:
            try:
                datetime.strptime(self.bedtime_last_notified, "%Y-%m-%d")
            except ValueError:
                self.bedtime_last_notified = ""
        self.sit_enabled = bool(self.sit_enabled)
        try:
            self.sit_interval_min = max(10, min(240, int(self.sit_interval_min)))
        except (TypeError, ValueError):
            self.sit_interval_min = DEFAULT_SIT_INTERVAL_MIN
        try:
            self.sit_last_ts = float(self.sit_last_ts)
        except (TypeError, ValueError):
            self.sit_last_ts = 0.0
        try:
            self.sit_last_input = float(self.sit_last_input)
        except (TypeError, ValueError):
            self.sit_last_input = 0.0
        self.water_enabled = bool(self.water_enabled)
        try:
            self.water_interval_min = max(10, min(180, int(self.water_interval_min)))
        except (TypeError, ValueError):
            self.water_interval_min = DEFAULT_WATER_INTERVAL_MIN
        try:
            self.water_last_ts = float(self.water_last_ts)
        except (TypeError, ValueError):
            self.water_last_ts = 0.0
        self.hourly_chime_enabled = bool(self.hourly_chime_enabled)
        if not isinstance(self.hourly_last_label, str):
            self.hourly_last_label = ""
        if not isinstance(self.last_greeting_slot, str):
            self.last_greeting_slot = ""
        try:
            self.screen_seconds_today = max(0, min(24 * 3600, int(self.screen_seconds_today)))
        except (TypeError, ValueError):
            self.screen_seconds_today = 0
        if not isinstance(self.screen_day, str):
            self.screen_day = ""
        return self


def load_state() -> PetState:
    path = data_dir() / "state.json"
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return PetState()
    if not isinstance(raw, dict):
        return PetState()
    allowed = {field: raw.get(field) for field in PetState.__dataclass_fields__ if field in raw}
    try:
        state = PetState(**allowed)
    except (TypeError, ValueError):
        return PetState()
    return state.clamp()


def save_state(state: PetState) -> None:
    """Atomic JSON write; an interrupted save can never truncate the previous file."""
    folder = data_dir()
    path = folder / "state.json"
    payload = json.dumps(asdict(state), ensure_ascii=False, indent=2)
    temp = path.with_suffix(".json.tmp")
    try:
        temp.write_text(payload, encoding="utf-8")
        os.replace(temp, path)
    except OSError:
        # The pet must keep working even when the profile folder is read-only.
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass


def remaining_seconds(focus_end: float | None, now: float | None = None) -> int:
    if not focus_end:
        return 0
    now = time.time() if now is None else now
    return max(0, int(round(focus_end - now)))


def format_clock(seconds: int) -> str:
    seconds = max(0, int(seconds))
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def format_bedtime(hour: int, minute: int) -> str:
    """Format a daily bedtime as a local HH:MM string."""
    return f"{max(0, min(23, int(hour))):02d}:{max(0, min(59, int(minute))):02d}"


def bedtime_occurrence_label(now: datetime, hour: int, minute: int,
                             grace_hours: float = BEDTIME_GRACE_HOURS) -> str | None:
    """Return the date label of the most recent bedtime still in its grace window.

    The label is the calendar date on which the scheduled bedtime occurred.
    A 22:30 bedtime can therefore be caught up during the following early
    morning; once more than ``grace_hours`` have passed, no stale reminder is
    fired.  The value is used as a one-per-night idempotency key in the state.
    """
    scheduled = now.replace(hour=int(hour), minute=int(minute), second=0, microsecond=0)
    if scheduled > now:
        scheduled -= timedelta(days=1)
    if now - scheduled > timedelta(hours=grace_hours):
        return None
    return scheduled.strftime("%Y-%m-%d")


def bedtime_due_label(now: datetime, enabled: bool, hour: int, minute: int,
                      last_notified: str = "") -> str | None:
    """Return a date label when tonight's reminder has not been sent yet."""
    if not enabled:
        return None
    label = bedtime_occurrence_label(now, hour, minute)
    if label is None or label == last_notified:
        return None
    return label


def next_bedtime(now: datetime, enabled: bool, hour: int, minute: int) -> datetime | None:
    """Return the next scheduled bedtime after ``now`` (or None if disabled)."""
    if not enabled:
        return None
    scheduled = now.replace(hour=int(hour), minute=int(minute), second=0, microsecond=0)
    if scheduled <= now:
        scheduled += timedelta(days=1)
    return scheduled


# ---------------------------------------------------------------------------
# 情感陪伴：久坐 / 喝水 / 整点 / 时段问候 / 节日
# ---------------------------------------------------------------------------
def reminder_due(last_ts: float, interval_min: int, now_ts: float | None = None) -> bool:
    """True when ``interval_min`` minutes have passed since ``last_ts``."""
    if interval_min <= 0:
        return False
    now_ts = time.time() if now_ts is None else now_ts
    return (now_ts - float(last_ts or 0)) >= interval_min * 60


def mark_reminder(state: PetState, kind: str, now_ts: float | None = None) -> None:
    """Record that a sit/water reminder has just been sent."""
    now_ts = time.time() if now_ts is None else now_ts
    if kind == "sit":
        state.sit_last_ts = now_ts
    elif kind == "water":
        state.water_last_ts = now_ts


def hour_slot(hh: int) -> str:
    """Map an hour onto a greeting slot for hello messages."""
    hh = max(0, min(23, int(hh)))
    if 5 <= hh < 11:
        return "morning"
    if 11 <= hh < 17:
        return "afternoon"
    if 17 <= hh < 23:
        return "evening"
    return "night"


def hello_bank_for(now: datetime) -> Sequence[tuple[str, str]]:
    slot = hour_slot(now.hour)
    if slot == "morning":
        return DAYTIME_HELLO
    if slot == "afternoon":
        return AFTERNOON_HELLO
    if slot == "evening":
        return EVENING_HELLO
    return GOODNIGHT_LINES  # late night: reuse the sleepy good-night bank


def hourly_chime_label(now: datetime) -> str | None:
    """Return 'YYYY-MM-DD HH' when this hour has a chime line, else None."""
    line = HOURLY_LINES.get(int(now.hour))
    if line is None:
        return None
    return now.strftime("%Y-%m-%d %H")


def hourly_chime_due(now: datetime, enabled: bool, last_label: str) -> str | None:
    if not enabled:
        return None
    label = hourly_chime_label(now)
    if label is None or label == last_label:
        return None
    return label


def holiday_lines_for(now: datetime) -> Sequence[tuple[str, str]]:
    key = (int(now.month), int(now.day))
    return HOLIDAY_LINES.get(key, [])


def chime_line_for(now: datetime) -> tuple[str, str] | None:
    """Prefer a holiday line; fall back to the curated hourly line."""
    holiday = holiday_lines_for(now)
    if holiday:
        return random.choice(holiday)
    hourly = HOURLY_LINES.get(int(now.hour))
    if hourly is not None:
        return hourly
    return None


# ---------------------------------------------------------------------------
# 实用工具：待办 / 倒数日
# ---------------------------------------------------------------------------
def _load_json_list(path: Path) -> list[dict]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return []
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, dict)]


def _save_json_list(path: Path, items: list[dict]) -> bool:
    temp = path.with_suffix(".json.tmp")
    try:
        temp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temp, path)
        return True
    except OSError:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass
        return False


def _clean_todo(item: dict) -> dict | None:
    text = str(item.get("text", "")).strip()[:200]
    if not text:
        return None
    return {
        "text": text,
        "done": bool(item.get("done")),
        "created": str(item.get("created", ""))[:32],
    }


def load_todos() -> list[dict]:
    cleaned = []
    for item in _load_json_list(data_dir() / TODO_FILE):
        todo = _clean_todo(item)
        if todo is not None:
            cleaned.append(todo)
    return cleaned


def save_todos(items: list[dict]) -> bool:
    clean = []
    for item in items:
        if not isinstance(item, dict):
            continue
        todo = _clean_todo(item)
        if todo is not None:
            clean.append(todo)
    return _save_json_list(data_dir() / TODO_FILE, clean)


def load_anniversaries() -> list[dict]:
    return _load_json_list(data_dir() / ANNIVERSARY_FILE)


def save_anniversaries(items: list[dict]) -> bool:
    clean = []
    for item in items:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip()[:60]
        raw_date = str(item.get("date", "")).strip()
        try:
            parsed = datetime.strptime(raw_date, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            continue
        if not name:
            name = parsed.strftime("%m-%d")
        clean.append({"name": name, "date": parsed.isoformat()})
    return _save_json_list(data_dir() / ANNIVERSARY_FILE, clean)


def days_until(target: date, today: date | None = None) -> int:
    today = date.today() if today is None else today
    delta = (target - today).days
    if delta < 0:
        # next year's occurrence
        try:
            target = target.replace(year=today.year + 1)
        except ValueError:  # Feb 29
            target = date(today.year + 1, 2, 28)
        delta = (target - today).days
    return delta


def upcoming_anniversary(now: datetime | None = None,
                         items: Sequence[dict] | None = None) -> dict | None:
    """Return the anniversary happening soonest, with a computed ``days`` field."""
    now = now or datetime.now()
    entries = list(items if items is not None else load_anniversaries())
    best: dict | None = None
    for item in entries:
        try:
            target = datetime.strptime(str(item.get("date", "")), "%Y-%m-%d").date()
        except (TypeError, ValueError):
            continue
        candidate = dict(item)
        candidate["days"] = days_until(target, now.date())
        if best is None or candidate["days"] < best["days"]:
            best = candidate
    return best


def pick_line(bank: Sequence[tuple[str, str]], recent: Iterable[str] | None = None) -> tuple[str, str]:
    """Pick a line without immediately repeating something recently said."""
    if not bank:
        return ("", "idle")
    recent = list(recent or [])
    candidates = [entry for entry in bank if entry[0] not in recent]
    if not candidates:
        candidates = list(bank)
    return random.choice(candidates)


def bond_stage(bond: int) -> str:
    if bond >= 95:
        return "星河长明"
    if bond >= 82:
        return "萤火满怀"
    if bond >= 68:
        return "微光相伴"
    if bond >= 45:
        return "渐渐熟悉"
    return "初见微光"
