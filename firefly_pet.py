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

from PySide6.QtCore import QObject, QPoint, QRect, QTimer, Qt
from PySide6.QtGui import QAction, QCursor, QGuiApplication, QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

import pet_core as core
from pet_ui import (
    ActionPanel,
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
        self.sleeping = False
        self.recent_lines: deque[str] = deque(maxlen=7)
        self._hidden = False
        self._quitting = False

        self.focus_timer = QTimer(self)
        self.focus_timer.setInterval(1000)
        self.focus_timer.timeout.connect(self._tick_focus)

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
        self._show_initial_message()
        self._show_dock()
        self._dock_hide_timer.start(5800)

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
        self.menu.addSeparator()
        self.menu.addAction(self.act_topmost)
        self.menu.addAction(self.act_quit)

        self.act_visibility.triggered.connect(self.toggle_visibility)
        self.act_chat.triggered.connect(lambda: self._tray_action("chat"))
        self.act_pat.triggered.connect(lambda: self._tray_action("pat"))
        self.act_feed.triggered.connect(lambda: self._tray_action("feed"))
        self.act_focus.triggered.connect(lambda: self._tray_action("focus"))
        self.act_sleep.triggered.connect(lambda: self._tray_action("sleep"))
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
            self.pet.set_sleeping(False)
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
        if self._hidden and name in ("chat", "pat", "feed"):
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
            self.pet.set_sleeping(False)
            line, expression = self._pick(core.WAKE_LINES)
            self.pet.spawn_particles("star", 5)
            self._say(line, expression, hold_ms=4200)
        else:
            if self.focus_active:
                self._stop_focus(completed=False, announce=False)
            self.sleeping = True
            self.pet.set_sleeping(True)
            line, expression = self._pick(core.SLEEP_LINES)
            self._say(line, expression=None, duration_ms=4800)
        self._refresh_ui()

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
        )

    def _refresh_ui(self) -> None:
        self.act_visibility.setText("显示流萤" if self._hidden else "隐藏流萤")
        self.act_focus.setText("结束萤火专注" if self.focus_active else "启动萤火专注")
        self.act_sleep.setText("唤醒流萤" if self.sleeping else "休息一下")
        self.act_topmost.blockSignals(True)
        self.act_topmost.setChecked(bool(self.state.topmost))
        self.act_topmost.blockSignals(False)
        self.dock.set_focus_active(self.focus_active)
        self._refresh_panel()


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
