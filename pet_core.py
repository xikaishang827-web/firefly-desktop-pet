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
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Sequence

APP_NAME = "流萤 · 萤火桌宠"
APP_TITLE = "萤火桌宠"
VERSION = "1.0.1"
FOCUS_SECONDS = 25 * 60
MAX_BOND = 100
DEFAULT_BOND = 68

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

WAKE_LINES: list[tuple[str, str]] = [
    ("早安……我刚刚梦见了一片很亮的星空。", "idle"),
    ("唔，睡得有点迷糊。现在是什么时候了？", "shy"),
]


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
