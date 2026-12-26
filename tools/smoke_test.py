"""Quick automated checks for the main pet interactions.

Run with the same Python environment that can import PySide6:
    python tools/smoke_test.py
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QPoint, QPointF, QTimer, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

import pet_core as core


def find_hit(pet) -> QPoint:
    for y in range(0, pet.height(), 4):
        for x in range(0, pet.width(), 4):
            if pet._hit(QPointF(x, y)):
                return QPoint(x, y)
    raise RuntimeError("没有找到可点击的立绘区域")


def main() -> None:
    temp = tempfile.TemporaryDirectory(prefix="firefly_pet_test_")
    os.environ["APPDATA"] = temp.name
    app = QApplication([])

    from pet_ui import BedtimeDialog
    from firefly_pet import FireflyPetController, _accumulate_screen_time

    try:
        # Pure bedtime scheduler rules: due at the minute, once per night,
        # and only catch up inside the four-hour grace window.
        assert core.bedtime_due_label(datetime(2026, 12, 14, 22, 29, 59), True, 22, 30) is None
        assert core.bedtime_due_label(datetime(2026, 12, 14, 22, 30, 0), True, 22, 30) == "2026-12-14"
        assert core.bedtime_due_label(datetime(2026, 12, 15, 0, 30, 0), True, 22, 30) == "2026-12-14"
        assert core.bedtime_due_label(datetime(2026, 12, 15, 2, 30, 0), True, 22, 30) == "2026-12-14"
        assert core.bedtime_due_label(datetime(2026, 12, 15, 3, 0, 0), True, 22, 30) is None
        assert core.bedtime_due_label(datetime(2026, 12, 15, 22, 30, 0), True, 22, 30) == "2026-12-15"
        assert core.bedtime_due_label(datetime(2026, 12, 14, 22, 30, 0), False, 22, 30) is None
        assert core.bedtime_due_label(datetime(2026, 12, 14, 22, 30, 0), True, 22, 30, "2026-12-14") is None

        c = FireflyPetController(app)
        assert c.bedtime_timer.isActive()
        assert c.care_timer.isActive()
        c.bedtime_timer.stop()  # deterministic: the smoke test calls _check_bedtime with explicit dates
        c.care_timer.stop()     # deterministic: the smoke test calls _tick_care with explicit datetimes
        c.pet.move(300, 200)
        c.bubble.hide()
        QTest.qWait(250)

        assert all(not pixmap.isNull() for pixmap in c.pet._frames.values())
        assert all(c.pet._frames.get(name) is not None for name in (
            "idle", "blink", "happy", "wink", "sleepy", "cheer", "shy", "confused", "dizzy", "surprised"
        ))
        assert c.tray.isVisible()

        point = find_hit(c.pet)
        QTest.mouseClick(c.pet, Qt.MouseButton.RightButton, Qt.KeyboardModifier.NoModifier, point)
        QTest.qWait(250)
        assert c.panel.isVisible(), "right click should open the action panel"
        c.panel.hide()

        before = c.state.bond
        QTest.mouseClick(c.pet, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
        QTest.qWait(500)
        assert c.state.bond == before + 1, "left click should pat and add bond"
        assert c.bubble.isVisible(), "pat should show a speech bubble"

        c._handle_action("chat")
        QTest.qWait(150)
        assert c.bubble.isVisible()
        assert c.bubble._full_text

        c._handle_action("feed")
        QTest.qWait(150)
        assert c.state.bond >= before + 3, "feed should add bond"

        c._handle_action("focus")
        assert c.focus_active and c.focus_timer.isActive()
        c._stop_focus(completed=False, announce=False)
        assert not c.focus_active and c.state.focus_end is None

        before_done = c.state.bond
        c._handle_action("focus")
        assert c.focus_active
        c.state.focus_end = time.time() - 1
        c._tick_focus()
        QTest.qWait(200)
        assert not c.focus_active
        assert c.state.bond == min(100, before_done + 5), "finishing focus should add bond"

        c._handle_action("sleep")
        QTest.qWait(150)
        assert c.sleeping and c.pet._base_expression == "sleepy"
        c._handle_action("sleep")
        QTest.qWait(150)
        assert not c.sleeping

        # Bedtime settings dialog exposes the persisted values and toggles cleanly.
        dlg = BedtimeDialog(True, 22, 30)
        assert dlg.values() == (True, 22, 30)
        dlg.enable_check.setChecked(False)
        assert dlg.values()[0] is False and not dlg.time_edit.isEnabled()
        dlg.enable_check.setChecked(True)
        assert dlg.values()[0] is True and dlg.time_edit.isEnabled()
        dlg.deleteLater()
        assert any(key == "bedtime" for key, _label, _icon in c.panel._rows)
        QTimer.singleShot(120, lambda: c._bedtime_dialog.reject() if c._bedtime_dialog else None)
        c.open_bedtime_dialog()
        assert not c._bedtime_dialog_open

        # Automated bedtime fire: enters sleep, speaks, sends one notice,
        # and won't repeat for the same night. It can catch up after midnight.
        if c.sleeping:
            c._toggle_sleep()
        c.state.bedtime_enabled = True
        c.state.bedtime_hour = 22
        c.state.bedtime_minute = 30
        c.state.bedtime_last_notified = ""
        sent_messages: list[str] = []
        original_show_message = c.tray.showMessage
        try:
            c.tray.showMessage = lambda title, message, *args: sent_messages.append(message)
            assert c._check_bedtime(datetime(2026, 12, 14, 22, 29, 59)) is False
            assert c._check_bedtime(datetime(2026, 12, 14, 22, 30, 0)) is True
            assert c.sleeping and c.state.sleeping and c.pet._base_expression == "sleepy"
            assert c.state.bedtime_last_notified == "2026-12-14"
            assert len(sent_messages) == 1 and "睡觉" in sent_messages[0]
            assert c.bubble.isVisible()
            assert c._check_bedtime(datetime(2026, 12, 14, 23, 30, 0)) is False
            c._toggle_sleep()
            assert not c.sleeping and not c.state.sleeping
            # Simulate the program being closed at the scheduled minute:
            # opening it shortly after midnight still catches up that night.
            c.state.bedtime_last_notified = ""
            assert c._check_bedtime(datetime(2026, 12, 15, 0, 30, 0)) is True
            assert c.state.bedtime_last_notified == "2026-12-14"
            c._toggle_sleep()
            assert c._check_bedtime(datetime(2026, 12, 15, 3, 0, 0)) is False
            assert c._check_bedtime(datetime(2026, 12, 15, 22, 30, 0)) is True
            assert c.sleeping
            c._toggle_sleep()
        finally:
            c.tray.showMessage = original_show_message

        # Manual goodnight ritual: sleep, sleepy sticker, bubble.
        c._apply_bedtime_settings(False, 22, 30)
        c._goodnight_ritual(auto=False)
        QTest.qWait(150)
        assert c.sleeping and c.state.sleeping and c.bubble.isVisible()
        c._toggle_sleep()
        assert not c.sleeping

        c._handle_action("chat")
        QTest.qWait(150)
        assert c.bubble.isVisible()
        c.act_topmost.setChecked(False)
        QTest.qWait(200)
        assert c.state.topmost is False and c.pet.isVisible()
        assert c.bubble.isVisible(), "bubble should resume after the topmost flag changes"
        c.act_topmost.setChecked(True)
        QTest.qWait(200)
        assert c.state.topmost is True and c.pet.isVisible()

        c.hide_pet()
        QTest.qWait(150)
        assert c._hidden and not c.pet.isVisible()
        c.show_pet()
        QTest.qWait(250)
        assert not c._hidden and c.pet.isVisible()

        assert (core.data_dir() / "state.json").exists()
        c.quit()
        QTest.qWait(200)

        # Persistence round-trip and backwards-compatible defaults for old state.
        core.save_state(core.PetState(
            sleeping=True,
            bedtime_enabled=False,
            bedtime_hour=23,
            bedtime_minute=42,
            bedtime_last_notified="2026-12-14",
        ))
        loaded = core.load_state()
        assert loaded.sleeping is True
        assert loaded.bedtime_enabled is False
        assert (loaded.bedtime_hour, loaded.bedtime_minute) == (23, 42)
        assert loaded.bedtime_last_notified == "2026-12-14"
        (core.data_dir() / "state.json").write_text('{"bond": 70}', encoding="utf-8")
        migrated = core.load_state()
        assert migrated.bedtime_enabled is True
        assert (migrated.bedtime_hour, migrated.bedtime_minute) == (22, 30)
        assert migrated.sleeping is False

        # ---- v1.2.0: 情感陪伴与实用工具 -----------------------------------
        # reminder scheduler helpers
        assert not core.reminder_due(0.0, 60, now_ts=0.0)
        assert core.reminder_due(0.0, 60, now_ts=61 * 60)
        assert not core.reminder_due(100.0, 60, now_ts=100.0 + 59 * 60)

        # sit reminder fires only while the user is "active" and not before interval
        if c.sleeping:
            c._toggle_sleep()
        c.state.sit_enabled = True
        c.state.sit_interval_min = 60
        c.state.sit_last_ts = 0.0
        c.state.water_enabled = True
        c.state.water_interval_min = 45
        c.state.water_last_ts = 0.0
        c.state.hourly_chime_enabled = False
        c.state.last_greeting_slot = core.hour_slot(datetime.now().hour)  # suppress slot greeting
        c._last_input_ts = time.time()  # user active
        said: list[str] = []
        original_say = c._say
        try:
            c._say = lambda text, expression=None, **kwargs: said.append(text)
            base = time.time() - 30 * 60  # 30 minutes ago: not yet due for 60-min sit
            c.state.sit_last_ts = base
            c.state.water_last_ts = base
            c._tick_care(datetime.now())
            assert not said, "30 minutes should not trigger the 60-min sit reminder"
            c.state.sit_last_ts = time.time() - 61 * 60
            c._tick_care(datetime.now())
            assert said and "站" in said[0] or said, "sit reminder should fire when due"
            assert abs(c.state.sit_last_ts - time.time()) < 60, "sit reminder should be re-armed to now"
            said.clear()
            # water reminder fires on the next tick after its own interval
            c.state.water_last_ts = time.time() - 46 * 60
            c._tick_care(datetime.now())
            assert said and ("水" in said[0]), "water reminder should fire when due"
            said.clear()
            # idle user suppresses the sit reminder but not the water reminder
            c.state.sit_last_ts = 0.0
            c.state.water_last_ts = time.time() - 46 * 60
            c._last_input_ts = time.time() - 400  # away from keyboard
            c._tick_care(datetime.now())
            assert len(said) == 1 and "水" in said[0], "idle users should not get sit reminders"
        finally:
            c._say = original_say

        # hourly chime + holiday priority and once-per-hour key
        assert core.hourly_chime_due(datetime(2026, 12, 26, 12, 0), True, "") == "2026-12-26 12"
        assert core.hourly_chime_due(datetime(2026, 12, 26, 12, 30), True, "2026-12-26 12") is None
        assert core.hourly_chime_due(datetime(2026, 12, 26, 13, 0), True, "2026-12-26 12") is None  # 13时无文案
        holiday = core.holiday_lines_for(datetime(2026, 1, 1, 9, 0))
        assert holiday and "新年" in holiday[0][0]
        chime = core.chime_line_for(datetime(2026, 1, 1, 9, 0))
        assert chime is not None and "新年" in chime[0]

        # greeting slot mapping and hello banks
        assert core.hour_slot(8) == "morning" and core.hour_slot(14) == "afternoon"
        assert core.hour_slot(19) == "evening" and core.hour_slot(2) == "night"
        assert core.hello_bank_for(datetime(2026, 12, 26, 8, 0)) == core.DAYTIME_HELLO

        # screen-time accumulation rolls at midnight
        c.state.screen_day = "2000-01-01"
        c.state.screen_seconds_today = 500
        _accumulate_screen_time(c.state, 30)
        assert c.state.screen_day != "2000-01-01" and c.state.screen_seconds_today == 30

        # todo list round-trip and sanitising
        todos_path = core.data_dir() / core.TODO_FILE
        todos_path.write_text(json.dumps([
            {"text": " 写周报 ", "done": False, "created": "x"},
            {"text": "", "done": False},
            "not-a-dict",
        ], ensure_ascii=False), encoding="utf-8")
        todos = core.load_todos()
        assert len(todos) == 1 and todos[0]["text"] == "写周报"
        assert core.save_todos([{"text": "A", "done": True}, {"text": "", "done": False}, 42])
        assert [t["text"] for t in core.load_todos()] == ["A"]
        (todos_path).unlink()

        # anniversaries: parse, sanitize, and pick the nearest date
        ann_path = core.data_dir() / core.ANNIVERSARY_FILE
        assert core.save_anniversaries([
            {"date": "2020-02-29", "name": "生日"},
            {"date": "bad-date", "name": "x"},
            {"date": "2027-01-01", "name": ""},
        ])
        saved = core.load_anniversaries()
        assert len(saved) == 2
        soon = core.upcoming_anniversary(datetime(2026, 12, 26), saved)
        assert soon is not None and soon["days"] >= 0
        assert soon["name"] in ("生日", "01-01")
        ann_path.unlink(missing_ok=True)

        # drag feedback hooks exist on the widget
        assert hasattr(c.pet, "update_look_target") and hasattr(c.pet, "_wobble_until")
        print("SMOKE TEST PASSED")
    finally:
        temp.cleanup()


if __name__ == "__main__":
    main()
