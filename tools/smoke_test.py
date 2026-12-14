"""Quick automated checks for the main pet interactions.

Run with the same Python environment that can import PySide6:
    python tools/smoke_test.py
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QPoint, QPointF, Qt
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

    from firefly_pet import FireflyPetController

    try:
        c = FireflyPetController(app)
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
        print("SMOKE TEST PASSED")
    finally:
        temp.cleanup()


if __name__ == "__main__":
    main()
