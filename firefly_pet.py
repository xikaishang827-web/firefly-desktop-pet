"""流萤 · 萤火桌宠 — a small, offline Windows desktop companion.

Run from source:
    python firefly_pet.py

Build a single executable:
    powershell -ExecutionPolicy Bypass -File tools/build.ps1
"""
from __future__ import annotations

import random
import sys
import time
from collections import deque
from datetime import datetime

from PySide6.QtCore import QObject, QPoint, QRect, QTimer, Qt
from PySide6.QtGui import QAction, QCursor, QGuiApplication, QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QDialog, QMenu, QSystemTrayIcon

import pet_core as core
from pet_ui import (
    ActionPanel,
    BedtimeDialog,
    BubbleWindow,
    DockWindow,
    DOCK_Y_OFFSET,
    PET_H,
    PET_W,
    PetWindow,
    ui_font,
)


class FireflyPetController(QObject):
    def __init__(self, app: QApplication) -> None:
        super().__init__(app)
        self.app = app
        self.app.setQuitOnLastWindowClosed(False)

        self.state = core.load_state()
        self.icon = QIcon(str(core.resource_path("assets", "firefly.ico")))
        if self.icon.isNull():
            self.icon = QIcon(str(core.resource_path("assets", "firefly_icon_512.png")))

        self.pet = PetWindow()
        self.bubble = BubbleWindow()
        self.dock = DockWindow()
        self.panel = ActionPanel()

        self.focus_active = False
        self.focus_remaining = 0
        self.sleeping = bool(self.state.sleeping)
        self.recent_lines: deque[str] = deque(maxlen=7)
        self._hidden = False
        self._quitting = False
        self._bedtime_dialog_open = False
        self._bedtime_dialog: BedtimeDialog | None = None

        self.focus_timer = QTimer(self)
        self.focus_timer.setInterval(1000)
        self.focus_timer.timeout.connect(self._tick_focus)

        self.bedtime_timer = QTimer(self)
        self.bedtime_timer.setInterval(15000)
        self.bedtime_timer.timeout.connect(self._check_bedtime)

        # 陪伴调度：每 30 秒检查一次久坐/喝水/整点/时段问候，并累计屏幕时长。
        self.care_timer = QTimer(self)
        self.care_timer.setInterval(30000)
        self.care_timer.timeout.connect(self._tick_care)
        self._last_input_ts = time.time()

        self._dock_hide_timer = QTimer(self)
        self._dock_hide_timer.setSingleShot(True)
        self._dock_hide_timer.timeout.connect(self._hide_dock_if_idle)

        self._build_tray()
        self._connect_signals()
        self._restore_runtime_state()
        self._place_initial_window()
        self._apply_topmost(self.state.topmost)
        self.pet.show()
        self._refresh_ui()
        due_now = self._check_bedtime()
        if not self.sleeping and not due_now:
            self._show_initial_message()
        self._show_dock()
        self._dock_hide_timer.start(5800)
        self.bedtime_timer.start()
        self.care_timer.start()
        self._reset_idle_clock()

    # ------------------------------------------------------------------
    # tray menu
    # ------------------------------------------------------------------
    def _build_tray(self) -> None:
        self.tray = QSystemTrayIcon(self.icon, self)
        self.tray.setToolTip(f"{core.APP_NAME} · {core.VERSION}")

        self.menu = QMenu()
        self.menu.setStyleSheet(
            """
            QMenu {
                background-color: #0D2A2C;
                color: #EFF8F2;
                border: 1px solid #2E514B;
                border-radius: 10px;
                padding: 7px 6px;
                font-family: "Microsoft YaHei UI";
                font-size: 10.5pt;
            }
            QMenu::item {
                padding: 7px 30px 7px 14px;
                border-radius: 7px;
                margin: 1px 4px;
            }
            QMenu::item:selected { background-color: #214E47; }
            QMenu::item:disabled { color: #698079; }
            QMenu::separator { height: 1px; background: #34514B; margin: 6px 10px; }
            """
        )

        self.act_visibility = QAction("隐藏流萤", self.menu)
        self.act_chat = QAction("聊聊天", self.menu)
        self.act_pat = QAction("摸摸头", self.menu)
        self.act_feed = QAction("喂一颗蛋糕", self.menu)
        self.act_focus = QAction("启动萤火专注", self.menu)
        self.act_sleep = QAction("休息一下", self.menu)
        self.act_goodnight = QAction("对她说晚安", self.menu)
        self.act_bedtime = QAction("睡前约定…", self.menu)
        self.act_sit = QAction("久坐提醒：开", self.menu)
        self.act_sit.setCheckable(True)
        self.act_sit.setChecked(self.state.sit_enabled)
        self.act_water = QAction("喝水提醒：开", self.menu)
        self.act_water.setCheckable(True)
        self.act_water.setChecked(self.state.water_enabled)
        self.act_hourly = QAction("整点问候：开", self.menu)
        self.act_hourly.setCheckable(True)
        self.act_hourly.setChecked(self.state.hourly_chime_enabled)
        self.act_todo = QAction("待办清单…", self.menu)
        self.act_anniversary = QAction("倒数日…", self.menu)
        self.act_topmost = QAction("保持置顶", self.menu)
        self.act_topmost.setCheckable(True)
        self.act_topmost.setChecked(self.state.topmost)
        self.act_quit = QAction("退出桌宠", self.menu)

        self.menu.addAction(self.act_visibility)
        self.menu.addSeparator()
        self.menu.addAction(self.act_chat)
        self.menu.addAction(self.act_pat)
        self.menu.addAction(self.act_feed)
        self.menu.addAction(self.act_focus)
        self.menu.addAction(self.act_sleep)
        self.menu.addAction(self.act_goodnight)
        self.menu.addAction(self.act_bedtime)
        self.menu.addSeparator()
        self.menu.addAction(self.act_sit)
        self.menu.addAction(self.act_water)
        self.menu.addAction(self.act_hourly)
        self.menu.addAction(self.act_todo)
        self.menu.addAction(self.act_anniversary)
        self.menu.addSeparator()
        self.menu.addAction(self.act_topmost)
        self.menu.addAction(self.act_quit)

        self.act_visibility.triggered.connect(self.toggle_visibility)
        self.act_chat.triggered.connect(lambda: self._tray_action("chat"))
        self.act_pat.triggered.connect(lambda: self._tray_action("pat"))
        self.act_feed.triggered.connect(lambda: self._tray_action("feed"))
        self.act_focus.triggered.connect(lambda: self._tray_action("focus"))
        self.act_sleep.triggered.connect(lambda: self._tray_action("sleep"))
        self.act_goodnight.triggered.connect(lambda: self._tray_action("goodnight"))
        self.act_bedtime.triggered.connect(self.open_bedtime_dialog)
        self.act_sit.toggled.connect(self._set_sit_enabled)
        self.act_water.toggled.connect(self._set_water_enabled)
        self.act_hourly.toggled.connect(self._set_hourly_enabled)
        self.act_todo.triggered.connect(self.manage_todos)
        self.act_anniversary.triggered.connect(self.manage_anniversaries)
        self.act_topmost.toggled.connect(self._apply_topmost)
        self.act_quit.triggered.connect(self.quit)

        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _tray_action(self, name: str) -> None:
        if name in ("chat", "pat", "feed") and not self._hidden:
            self._make_sure_dock_context()
        self._handle_action(name)

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            if self._hidden:
                self.show_pet()
            else:
                self._say_greeting()

    # ------------------------------------------------------------------
    # startup / state
    # ------------------------------------------------------------------
    def _restore_runtime_state(self) -> None:
        if self.state.focus_end:
            remaining = core.remaining_seconds(self.state.focus_end)
            if remaining > 0:
                self.focus_active = True
                self.focus_remaining = remaining
                self.focus_timer.start()
            else:
                self.state.focus_end = None
                core.save_state(self.state)
        self.pet.set_sleeping(self.sleeping)
        self.pet.set_focus(self.focus_active, self.focus_remaining)
        self.dock.set_focus_active(self.focus_active)
        self._refresh_panel()

    def _default_position(self) -> QPoint:
        available = QGuiApplication.primaryScreen().availableGeometry()
        # leave room for the wider compact bubble and hover dock to stay centred
        x = available.right() - PET_W - 92
        y = available.bottom() - PET_H - self.dock.height() - 16
        return QPoint(max(available.left(), x), max(available.top(), y))

    def _position_is_usable(self, x: int, y: int) -> bool:
        rect = QRect(x, y, PET_W, PET_H)
        for screen in QGuiApplication.screens():
            if screen.availableGeometry().intersects(rect):
                return True
        return False

    def _place_initial_window(self) -> None:
        if self.state.pet_x is not None and self.state.pet_y is not None and self._position_is_usable(self.state.pet_x, self.state.pet_y):
            self.pet.move(int(self.state.pet_x), int(self.state.pet_y))
        else:
            self.pet.move(self._default_position())

    def _available_rect(self) -> QRect:
        screen = QGuiApplication.screenAt(self.pet.frameGeometry().center())
        if screen is None:
            screen = QGuiApplication.primaryScreen()
        return screen.availableGeometry()

    def _apply_topmost(self, on: bool) -> None:
        self.state.topmost = bool(on)
        if hasattr(self, "act_topmost") and self.act_topmost.isChecked() != bool(on):
            self.act_topmost.blockSignals(True)
            self.act_topmost.setChecked(bool(on))
            self.act_topmost.blockSignals(False)
        pet_visible = self.pet.isVisible()
        bubble_visible = self.bubble.isVisible()
        dock_visible = self.dock.isVisible()
        bubble_text = self.bubble._full_text
        bubble_duration = self.bubble._duration_ms
        for window in (self.pet, self.bubble, self.dock):
            window.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, bool(on))
        if pet_visible:
            self.pet.show()
        if bubble_visible and bubble_text:
            self.bubble.show_message(bubble_text, bubble_duration)
            self._place_bubble()
        if dock_visible:
            self.dock.show()
        core.save_state(self.state)

    # ------------------------------------------------------------------
    # signals
    # ------------------------------------------------------------------
    def _connect_signals(self) -> None:
        self.pet.patRequested.connect(self.do_pat)
        self.pet.rightClicked.connect(self.open_panel)
        self.pet.hoverChanged.connect(self._on_pet_hover)
        self.pet.moved.connect(self._reposition_overlays)
        self.pet.moveFinished.connect(self._on_pet_move_finished)
        self.pet.hideRequested.connect(self.hide_pet)
        self.dock.actionTriggered.connect(self._handle_action)
        self.dock.hoverChanged.connect(self._on_dock_hover)
        self.panel.actionTriggered.connect(self._handle_action)
        self.focus_timer.timeout.connect(self._tick_focus)

    # ------------------------------------------------------------------
    # presentation helpers
    # ------------------------------------------------------------------
    def _place_bubble(self) -> None:
        self.bubble.place_above(self.pet.frameGeometry(), self._available_rect())

    def _place_dock(self) -> None:
        available = self._available_rect()
        x = self.pet.x() + (PET_W - self.dock.width()) // 2
        y = self.pet.y() + DOCK_Y_OFFSET
        y = min(y, available.bottom() - self.dock.height() - 4)
        x = max(available.left() + 4, min(x, available.right() - self.dock.width() - 4))
        self.dock.move(int(x), int(y))

    def _reposition_overlays(self) -> None:
        if self.pet.isVisible():
            if self.dock.isVisible():
                self._place_dock()
            if self.bubble.isVisible():
                self._place_bubble()

    def _on_pet_move_finished(self) -> None:
        self.state.pet_x = self.pet.x()
        self.state.pet_y = self.pet.y()
        core.save_state(self.state)
        self._reposition_overlays()

    def _on_pet_hover(self, entered: bool) -> None:
        if entered:
            self._dock_hide_timer.stop()
            if not self.panel.isVisible():
                self._show_dock()
        else:
            self._schedule_dock_hide()

    def _on_dock_hover(self, entered: bool) -> None:
        if entered:
            self._dock_hide_timer.stop()
        else:
            self._schedule_dock_hide()

    def _show_dock(self) -> None:
        if self._hidden or not self.pet.isVisible() or self.panel.isVisible():
            return
        self._place_dock()
        self.dock.show()
        self.dock.raise_()

    def _schedule_dock_hide(self, delay: int = 560) -> None:
        self._dock_hide_timer.start(delay)

    def _hide_dock_if_idle(self) -> None:
        cursor = QCursor.pos()
        if self.pet.isVisible() and self.pet.frameGeometry().contains(cursor):
            return
        if self.dock.isVisible() and self.dock.frameGeometry().contains(cursor):
            return
        self.dock.hide()

    def _say(self, text: str, expression: str | None = "idle", hold_ms: int = 4300,
             duration_ms: int = 4500) -> None:
        if self._hidden:
            return
        self.bubble.show_message(text, duration_ms)
        self._place_bubble()
        self.bubble.raise_()
        if self.sleeping and expression not in (None, "sleepy"):
            expression = None
        if expression is not None:
            self.pet.set_expression(expression, hold_ms)

    def _pick(self, bank: list[tuple[str, str]]) -> tuple[str, str]:
        line, expression = core.pick_line(bank, self.recent_lines)
        self.recent_lines.append(line)
        return line, expression

    def _say_greeting(self) -> None:
        line, expression = self._pick(core.GREETINGS)
        self._say(line, expression)

    def _show_initial_message(self) -> None:
        if not self.state.seen_guide:
            self._say(
                "开拓者，今天也一起去看萤火虫吧。左键摸摸我，右键还有更多小秘密。",
                "idle",
                hold_ms=5200,
                duration_ms=6200,
            )
            self.state.seen_guide = True
            core.save_state(self.state)
        else:
            self._say_greeting()

    # ------------------------------------------------------------------
    # actions
    # ------------------------------------------------------------------
    def _make_sure_dock_context(self) -> None:
        # Keeps the hover dock available when an action is launched from the tray.
        if not self.panel.isVisible():
            self._show_dock()

    def _ensure_awake(self) -> None:
        if self.sleeping:
            self.sleeping = False
            self.state.sleeping = False
            self.pet.set_sleeping(False)
            core.save_state(self.state)
            self._refresh_ui()

    def _add_bond(self, delta: int) -> None:
        self.state.bond = max(0, min(core.MAX_BOND, self.state.bond + delta))
        core.save_state(self.state)
        self._refresh_panel()

    def _handle_action(self, name: str) -> None:
        if name == "close":
            self.panel.hide()
            return
        if name == "more":
            self.open_panel()
            return
        panel_was_open = self.panel.isVisible()
        if panel_was_open:
            self.panel.hide()
        if name == "hide":
            self.hide_pet()
            return
        if name == "exit":
            self.quit()
            return
        if name == "bedtime":
            self.open_bedtime_dialog()
            return
        if self._hidden and name in ("chat", "pat", "feed", "goodnight"):
            self.show_pet(show_greeting=False)
        if name == "chat":
            self._ensure_awake()
            line, expression = self._pick(core.CHAT_LINES)
            self._say(line, expression, hold_ms=5000)
        elif name == "pat":
            self.do_pat()
        elif name == "feed":
            self.do_feed()
        elif name == "focus":
            if self.focus_active:
                self._stop_focus(completed=False, announce=True)
            else:
                self._start_focus()
        elif name == "sleep":
            self._toggle_sleep()
        elif name == "goodnight":
            self._goodnight_ritual(auto=False)
        self._refresh_ui()

    def do_pat(self) -> None:
        self._ensure_awake()
        self._add_bond(1)
        line, expression = self._pick(core.PAT_LINES)
        self.pet.spawn_particles("heart", 7)
        self._say(line, expression, hold_ms=3800)
        self._refresh_ui()

    def do_feed(self) -> None:
        self._ensure_awake()
        self._add_bond(2)
        line, expression = self._pick(core.FEED_LINES)
        self.pet.spawn_particles("cake", 6)
        self.pet.spawn_particles("star", 5)
        self._say(line, expression, hold_ms=4100)
        self._refresh_ui()

    # -- focus ------------------------------------------------------------
    def _start_focus(self) -> None:
        self._ensure_awake()
        self.state.focus_end = time.time() + core.FOCUS_SECONDS
        self.focus_active = True
        self.focus_remaining = core.FOCUS_SECONDS
        self.focus_timer.start()
        core.save_state(self.state)
        self.pet.set_focus(True, self.focus_remaining)
        self.dock.set_focus_active(True)
        self.pet.spawn_particles("firefly", 6)
        line, expression = self._pick(core.FOCUS_START_LINES)
        self._say(line, expression, hold_ms=4600)
        self._refresh_ui()

    def _stop_focus(self, completed: bool, announce: bool = True) -> None:
        self.focus_timer.stop()
        was_active = self.focus_active
        self.focus_active = False
        self.focus_remaining = 0
        self.state.focus_end = None
        core.save_state(self.state)
        self.pet.set_focus(False, 0)
        self.dock.set_focus_active(False)
        if completed and was_active:
            self._add_bond(5)
            line, expression = self._pick(core.FOCUS_DONE_LINES)
            self._ensure_awake()
            self.pet.spawn_particles("heart", 7)
            if self._hidden:
                self.tray.showMessage(core.APP_NAME, line, self.icon, 5200)
            else:
                self._say(line, expression, hold_ms=5000)
        elif announce and was_active:
            line, expression = self._pick(core.FOCUS_STOP_LINES)
            self._say(line, expression, hold_ms=3600)
        self._refresh_ui()

    def _tick_focus(self) -> None:
        if not self.focus_active:
            return
        remaining = core.remaining_seconds(self.state.focus_end)
        if remaining <= 0:
            self.focus_remaining = 0
            self._stop_focus(completed=True, announce=True)
            return
        self.focus_remaining = remaining
        self.pet.set_focus(True, remaining)
        self._refresh_panel()

    # -- sleep ------------------------------------------------------------
    def _toggle_sleep(self) -> None:
        if self.sleeping:
            self.sleeping = False
            self.state.sleeping = False
            self.pet.set_sleeping(False)
            core.save_state(self.state)
            line, expression = self._pick(core.WAKE_LINES)
            self.pet.spawn_particles("star", 5)
            self._say(line, expression, hold_ms=4200)
        else:
            if self.focus_active:
                self._stop_focus(completed=False, announce=False)
            self.sleeping = True
            self.state.sleeping = True
            self.pet.set_sleeping(True)
            core.save_state(self.state)
            line, expression = self._pick(core.SLEEP_LINES)
            self._say(line, expression=None, duration_ms=4800)
        self._refresh_ui()

    # -- nightly bedtime ritual -------------------------------------------
    # -- 情感陪伴 / 实用工具 ------------------------------------------------
    def _reset_idle_clock(self) -> None:
        self._last_input_ts = time.time()

    def note_user_input(self) -> None:
        """Called whenever the user interacts with the pet or its overlays."""
        self._last_input_ts = time.time()

    def _tick_care(self, now: datetime | None = None) -> None:
        """Run the sit / water / hourly / greeting schedulers every 30 seconds."""
        self._accumulate_care_time()
        if self._hidden or self.sleeping or self._bedtime_dialog_open:
            return
        now = now or datetime.now()

        # 1) hourly chime / holiday greeting (highest priority, once per hour)
        chime = core.hourly_chime_due(now, self.state.hourly_chime_enabled,
                                      self.state.hourly_last_label)
        if chime:
            self.state.hourly_last_label = chime
            line, expression = core.chime_line_for(now) or ("到点啦。", "idle")
            core.save_state(self.state)
            self._say(line, expression, hold_ms=5200)
            return

        # 2) session greeting per time-of-day slot (once per app run slot)
        slot = core.hour_slot(now.hour)
        if slot != "night" and self.state.last_greeting_slot != slot:
            self.state.last_greeting_slot = slot
            core.save_state(self.state)
            bank = list(core.hello_bank_for(now))
            holiday = core.holiday_lines_for(now)
            if holiday:
                bank = list(holiday) + bank
            line, expression = self._pick(bank)
            self._say(line, expression, hold_ms=5000)
            return

        # 3) sit reminder: only while the user is actively at the computer
        idle_for = time.time() - self._last_input_ts
        if self.state.sit_enabled and idle_for < core.IDLE_RESET_SECONDS:
            if core.reminder_due(self.state.sit_last_ts, self.state.sit_interval_min):
                core.mark_reminder(self.state, "sit")
                core.save_state(self.state)
                line, expression = self._pick(core.SIT_LINES)
                self._say(line, expression, hold_ms=5200)
                return

        # 4) water reminder
        if self.state.water_enabled and core.reminder_due(self.state.water_last_ts,
                                                          self.state.water_interval_min):
            core.mark_reminder(self.state, "water")
            core.save_state(self.state)
            line, expression = self._pick(core.WATER_LINES)
            self._say(line, expression, hold_ms=5000)

    def _accumulate_care_time(self) -> None:
        _accumulate_screen_time(self.state, 30)

    def _set_sit_enabled(self, on: bool) -> None:
        self.state.sit_enabled = bool(on)
        if on:
            core.mark_reminder(self.state, "sit")
        core.save_state(self.state)
        self._refresh_ui()

    def _set_water_enabled(self, on: bool) -> None:
        self.state.water_enabled = bool(on)
        if on:
            core.mark_reminder(self.state, "water")
        core.save_state(self.state)
        self._refresh_ui()

    def _set_hourly_enabled(self, on: bool) -> None:
        self.state.hourly_chime_enabled = bool(on)
        core.save_state(self.state)
        self._refresh_ui()

    # -- 待办清单 -----------------------------------------------------------
    def manage_todos(self) -> None:
        todos = core.load_todos()
        pending = [f"{'☑' if t['done'] else '☐'} {t['text']}" for t in todos]
        text, ok = QInputDialog.getMultiLineText(
            None, "待办清单 · 流萤",
            "每行一条待办；行首 ☑ 表示已完成：\n",
            "\n".join(pending),
        )
        if not ok:
            return
        items = []
        now_label = datetime.now().strftime("%Y-%m-%d %H:%M")
        for raw in text.splitlines():
            raw = raw.strip()
            if not raw:
                continue
            done = raw.startswith("☑")
            body = raw.lstrip("☑☐ ").strip()
            if not body:
                continue
            items.append({"text": body, "done": done, "created": now_label})
        core.save_todos(items)
        remaining = sum(1 for item in items if not item["done"])
        if remaining:
            self._say(f"记好啦，还有 {remaining} 件事在等你。加油，我陪着你。", "happy")
        elif items:
            self._say("全部完成！今天的你超厉害！", "cheer")
        else:
            self._say("待办清单空空的，轻轻松松。", "idle")

    # -- 倒数日 -------------------------------------------------------------
    def manage_anniversaries(self) -> None:
        items = core.load_anniversaries()
        current = "\n".join(f"{item['date']} {item['name']}" for item in items)
        text, ok = QInputDialog.getMultiLineText(
            None, "倒数日 · 流萤",
            "每行一条：YYYY-MM-DD 名称（例如 2027-06-07 生日）。\n留空保存即清空全部：\n",
            current,
        )
        if not ok:
            return
        parsed = []
        for raw in text.splitlines():
            raw = raw.strip()
            if not raw:
                continue
            parts = raw.split(None, 1)
            pair = {"date": parts[0], "name": parts[1] if len(parts) > 1 else ""}
            if pair not in parsed:
                parsed.append(pair)
        core.save_anniversaries(parsed)
        upcoming = core.upcoming_anniversary(datetime.now(), parsed)
        if upcoming is None:
            self._say("倒数日清空啦。想记的日子，随时告诉我。", "idle")
            return
        days = upcoming["days"]
        when = "今天" if days == 0 else f"还有 {days} 天"
        self._say(f"{upcoming['name']}{when}就到啦！别忘记哦。", "happy")

    def _check_bedtime(self, now: datetime | None = None) -> bool:
        """Fire the automatically configured bedtime reminder at most once a night."""
        if self._bedtime_dialog_open:
            return False
        now = now or datetime.now()
        label = core.bedtime_due_label(
            now,
            self.state.bedtime_enabled,
            self.state.bedtime_hour,
            self.state.bedtime_minute,
            self.state.bedtime_last_notified,
        )
        if label is None:
            return False
        self.state.bedtime_last_notified = label
        self._goodnight_ritual(auto=True)
        return True

    def _goodnight_ritual(self, auto: bool = False) -> None:
        """Enter sleep, whisper good night, and optionally send a tray reminder."""
        if self.focus_active:
            self._stop_focus(completed=False, announce=False)
        self.sleeping = True
        self.state.sleeping = True
        self.pet.set_sleeping(True)
        if not auto and self._hidden:
            self.show_pet(show_greeting=False)
        if self.panel.isVisible():
            self.panel.hide()
        self.dock.hide()

        line, _expression = self._pick(core.GOODNIGHT_LINES)
        clock = core.format_bedtime(self.state.bedtime_hour, self.state.bedtime_minute)
        if auto:
            reminder = f"已经 {clock} 啦，该睡觉了。{line}"
            self.tray.showMessage("流萤的晚安提醒", reminder, self.icon, 12000)
        core.save_state(self.state)
        shown = f"{clock} 啦。{line}" if auto else line
        self._say(shown, expression=None, duration_ms=7000 if auto else 5600)
        if not self._hidden:
            self.pet.spawn_particles("star", 8)
        self._refresh_ui()

    def _apply_bedtime_settings(self, enabled: bool, hour: int, minute: int) -> None:
        self.state.bedtime_enabled = bool(enabled)
        self.state.bedtime_hour = max(0, min(23, int(hour)))
        self.state.bedtime_minute = max(0, min(59, int(minute)))
        # A saved schedule starts with the next occurrence.  If the newly
        # selected time is already inside tonight's grace window, skip that
        # occurrence instead of dropping the user into sleep immediately.
        self.state.bedtime_last_notified = ""
        if self.state.bedtime_enabled:
            due = core.bedtime_occurrence_label(
                datetime.now(), self.state.bedtime_hour, self.state.bedtime_minute
            )
            if due is not None:
                self.state.bedtime_last_notified = due
        core.save_state(self.state)
        self._refresh_ui()

    def open_bedtime_dialog(self) -> None:
        if self._bedtime_dialog_open:
            return
        self._bedtime_dialog_open = True
        self.bubble.hide()
        self.dock.hide()
        self.panel.hide()
        dialog = BedtimeDialog(
            self.state.bedtime_enabled,
            self.state.bedtime_hour,
            self.state.bedtime_minute,
            parent=self.pet,
        )
        self._bedtime_dialog = dialog
        dialog.adjustSize()
        available = self._available_rect()
        x = self.pet.x() + PET_W // 2 - dialog.width() // 2
        y = self.pet.y() - dialog.height() - 12
        if y < available.top() + 8:
            y = self.pet.y() + PET_H + 12
        x = max(available.left() + 8, min(x, available.right() - dialog.width() - 8))
        y = max(available.top() + 8, min(y, available.bottom() - dialog.height() - 8))
        dialog.move(int(x), int(y))
        accepted = False
        enabled, hour, minute = self.state.bedtime_enabled, self.state.bedtime_hour, self.state.bedtime_minute
        say_goodnight = False
        try:
            accepted = dialog.exec() == QDialog.DialogCode.Accepted
            enabled, hour, minute = dialog.values()
            say_goodnight = dialog.says_goodnight()
        finally:
            self._bedtime_dialog = None
            self._bedtime_dialog_open = False
            dialog.deleteLater()
        if accepted:
            self._apply_bedtime_settings(enabled, hour, minute)
            if say_goodnight:
                self._goodnight_ritual(auto=False)
            elif self.state.bedtime_enabled:
                self._say(
                    f"约定好啦。每晚 {core.format_bedtime(hour, minute)}，我会提醒你早点休息。",
                    "happy",
                    duration_ms=4600,
                )
            else:
                self._say(
                    "睡前自动提醒已经关掉啦。想睡的时候，随时对我说晚安。",
                    "idle",
                    duration_ms=4400,
                )
        # A reminder that became due while the dialog was open may fire now.
        self._check_bedtime()

    # -- visibility / quit ------------------------------------------------
    def hide_pet(self) -> None:
        if self._hidden:
            return
        self.state.pet_x = self.pet.x()
        self.state.pet_y = self.pet.y()
        core.save_state(self.state)
        self._hidden = True
        self.bubble.hide()
        self.dock.hide()
        self.panel.hide()
        self.pet.hide()
        self._dock_hide_timer.stop()
        self._refresh_ui()

    def show_pet(self, show_greeting: bool = True) -> None:
        if not self._hidden:
            self.pet.show()
            self.pet.raise_()
            return
        self._hidden = False
        if not self._position_is_usable(self.pet.x(), self.pet.y()):
            self.pet.move(self._default_position())
        self.pet.show()
        self.pet.raise_()
        self._refresh_ui()
        self._show_dock()
        self._dock_hide_timer.start(5200)
        if show_greeting:
            if self.sleeping:
                line, _expression = self._pick(core.SLEEP_LINES)
                self._say(line, expression=None, duration_ms=3600)
            else:
                self._say_greeting()

    def toggle_visibility(self) -> None:
        if self._hidden:
            self.show_pet()
        else:
            self.hide_pet()

    def _save_before_exit(self) -> None:
        if not self._quitting:
            self.state.pet_x = self.pet.x()
            self.state.pet_y = self.pet.y()
            core.save_state(self.state)
        self.tray.hide()

    def quit(self) -> None:
        if self._quitting:
            return
        self._quitting = True
        self.state.pet_x = self.pet.x()
        self.state.pet_y = self.pet.y()
        core.save_state(self.state)
        self.focus_timer.stop()
        self.bedtime_timer.stop()
        self.care_timer.stop()
        self._dock_hide_timer.stop()
        self.bubble.hide()
        self.dock.hide()
        self.panel.hide()
        self.tray.hide()
        self.pet._allow_close = True
        self.pet.close()
        self.app.quit()

    # ------------------------------------------------------------------
    # panel / refresh
    # ------------------------------------------------------------------
    def open_panel(self) -> None:
        if self._hidden:
            return
        self.bubble.hide()
        self.dock.hide()
        self.pet.set_expression("surprised", 2200)
        self._refresh_panel()
        available = self._available_rect()
        panel_w, panel_h = self.panel.width(), self.panel.height()
        x = self.pet.x() - panel_w - 16
        if x < available.left() + 8:
            x = self.pet.x() + PET_W + 16
            if x + panel_w > available.right() - 8:
                x = available.right() - panel_w - 8
        y = self.pet.y() + PET_H // 2 - panel_h // 2
        y = max(available.top() + 8, min(y, available.bottom() - panel_h - 8))
        self.panel.move(int(x), int(y))
        self.panel.show()
        self.panel.raise_()

    def _refresh_panel(self) -> None:
        if not hasattr(self, "panel"):
            return
        self.panel.set_state(
            self.state.bond,
            self.focus_active,
            self.focus_remaining if self.focus_active else core.FOCUS_SECONDS,
            self.sleeping,
            self.state.bedtime_enabled,
            self.state.bedtime_hour,
            self.state.bedtime_minute,
        )

    def _refresh_ui(self) -> None:
        self.act_visibility.setText("显示流萤" if self._hidden else "隐藏流萤")
        self.act_focus.setText("结束萤火专注" if self.focus_active else "启动萤火专注")
        self.act_sleep.setText("唤醒流萤" if self.sleeping else "休息一下")
        if self.state.bedtime_enabled:
            self.act_bedtime.setText(
                f"睡前约定…（每晚 {core.format_bedtime(self.state.bedtime_hour, self.state.bedtime_minute)}）"
            )
        else:
            self.act_bedtime.setText("睡前约定…（已关闭）")
        self.act_sit.blockSignals(True)
        self.act_sit.setChecked(bool(self.state.sit_enabled))
        self.act_sit.setText(f"久坐提醒：{'开' if self.state.sit_enabled else '关'}（每 {self.state.sit_interval_min} 分钟）")
        self.act_sit.blockSignals(False)
        self.act_water.blockSignals(True)
        self.act_water.setChecked(bool(self.state.water_enabled))
        self.act_water.setText(f"喝水提醒：{'开' if self.state.water_enabled else '关'}（每 {self.state.water_interval_min} 分钟）")
        self.act_water.blockSignals(False)
        self.act_hourly.blockSignals(True)
        self.act_hourly.setChecked(bool(self.state.hourly_chime_enabled))
        self.act_hourly.blockSignals(False)
        self.act_topmost.blockSignals(True)
        self.act_topmost.setChecked(bool(self.state.topmost))
        self.act_topmost.blockSignals(False)
        self.dock.set_focus_active(self.focus_active)
        self._refresh_panel()


def _accumulate_screen_time(state, seconds: int) -> None:
    """Roll the daily screen-time counter at midnight (kept module-level for tests)."""
    today = datetime.now().strftime("%Y-%m-%d")
    if state.screen_day != today:
        state.screen_day = today
        state.screen_seconds_today = 0
    state.screen_seconds_today = min(24 * 3600, state.screen_seconds_today + max(0, seconds))


def main() -> int:
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("FireflyPet")
    app.setApplicationDisplayName(core.APP_NAME)
    app.setOrganizationName("FireflyPet")
    app.setWindowIcon(QIcon(str(core.resource_path("assets", "firefly.ico"))))
    app.setStyle("Fusion")
    app.setFont(ui_font(12))
    controller = FireflyPetController(app)
    app.aboutToQuit.connect(controller._save_before_exit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
