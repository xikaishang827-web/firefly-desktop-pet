"""Self-painted Qt windows for 流萤 · 萤火桌宠.

Everything on screen (except the chibi sprite frames) is drawn with QPainter so
the interface stays crisp at any DPI and needs nothing beyond PySide6.
"""
from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import (
    QEasingCurve,
    QElapsedTimer,
    QEvent,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSize,
    QTime,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QCursor,
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
    QGuiApplication,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from pet_core import (
    APP_NAME,
    bond_stage,
    format_bedtime,
    format_clock,
    next_bedtime,
    resource_path,
)

# ---------------------------------------------------------------------------
# Shared palette / typography
# ---------------------------------------------------------------------------
CREAM = QColor("#FFF8EC")
CREAM_DIM = QColor("#D6E5DD")
MINT = QColor("#9CEAD4")
MINT_BRIGHT = QColor("#D7FFF1")
GOLD = QColor("#F4D37A")
GOLD_BRIGHT = QColor("#FFF1B8")
TEAL_DARK = QColor("#0D2B2D")
TEAL_DARKER = QColor("#071D20")
INK = QColor("#2D4143")
MUTED = QColor("#8FB0A7")
ROSE = QColor("#F6A9BB")

# A Q-style sticker displayed at 116 logical px is about 3.5 cm on a 150 %
# scaled 16:10 laptop screen.  The bubble is deliberately compact so it does
# not cover the desktop; the dock and panel are scaled widgets as well.
PET_W, PET_H = 168, 176
SPRITE_SIZE = 116
SPRITE_X = (PET_W - SPRITE_SIZE) // 2
SPRITE_Y = 38

UI_SCALE = 0.82
DOCK_W, DOCK_H = 368, 74
BUBBLE_W, BUBBLE_H = 300, 64
PANEL_W, PANEL_H = 360, 534
DOCK_ACTUAL_W = int(round(DOCK_W * UI_SCALE))
DOCK_ACTUAL_H = int(round(DOCK_H * UI_SCALE))
PANEL_ACTUAL_W = int(round(PANEL_W * UI_SCALE))
PANEL_ACTUAL_H = int(round(PANEL_H * UI_SCALE))
DOCK_Y_OFFSET = PET_H + 2


def ui_font(size: int, weight: QFont.Weight = QFont.Weight.Normal, italic: bool = False,
            spacing: float | None = None) -> QFont:
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(size)
    font.setWeight(weight)
    font.setItalic(italic)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    if spacing is not None:
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    return font


def alpha(color: QColor, a: int) -> QColor:
    result = QColor(color)
    result.setAlpha(a)
    return result


def rgba(r: int, g: int, b: int, a: int) -> QColor:
    return QColor(r, g, b, a)


def soft_shadow(painter: QPainter, rect: QRectF, radius: float, dy: float = 5.0,
                strength: int = 110, spread: float = 14.0) -> None:
    painter.save()
    painter.setPen(Qt.PenStyle.NoPen)
    for factor, strength_factor in ((1.0, 0.09), (0.66, 0.15), (0.33, 0.23)):
        s = spread * factor
        color = QColor(0, 0, 0)
        color.setAlpha(max(1, int(strength * strength_factor)))
        painter.setBrush(color)
        painter.drawRoundedRect(rect.adjusted(-s, -s + dy, s, s + dy), radius + s, radius + s)
    painter.restore()


def rounded_path(rect: QRectF, radius: float) -> QPainterPath:
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    return path


def sparkle_path(cx: float, cy: float, radius: float) -> QPainterPath:
    path = QPainterPath()
    inner = radius * 0.26
    path.moveTo(cx, cy - radius)
    path.quadTo(cx + inner, cy - inner, cx + radius, cy)
    path.quadTo(cx + inner, cy + inner, cx, cy + radius)
    path.quadTo(cx - inner, cy + inner, cx - radius, cy)
    path.quadTo(cx - inner, cy - inner, cx, cy - radius)
    path.closeSubpath()
    return path


def heart_path(cx: float, cy: float, size: float) -> QPainterPath:
    # A rounded heart centred near (0, 0), in a 24x24 design box.
    path = QPainterPath()
    path.moveTo(0, 8.5)
    path.cubicTo(-2.0, 4.2, -9.0, 3.2, -9.0, -2.4)
    path.cubicTo(-9.0, -7.2, -2.2, -8.5, 0, -4.0)
    path.cubicTo(2.2, -8.5, 9.0, -7.2, 9.0, -2.4)
    path.cubicTo(9.0, 3.2, 2.0, 4.2, 0, 8.5)
    path.closeSubpath()
    path.translate(cx, cy)
    scale = size / 18.0
    path = QPainterPath()
    # Rebuild with size so the shape is sharp at every requested scale.
    path.moveTo(cx, cy + 8.5 * scale)
    path.cubicTo(cx - 2.0 * scale, cy + 4.2 * scale, cx - 9.0 * scale, cy + 3.2 * scale, cx - 9.0 * scale, cy - 2.4 * scale)
    path.cubicTo(cx - 9.0 * scale, cy - 7.2 * scale, cx - 2.2 * scale, cy - 8.5 * scale, cx, cy - 4.0 * scale)
    path.cubicTo(cx + 2.2 * scale, cy - 8.5 * scale, cx + 9.0 * scale, cy - 7.2 * scale, cx + 9.0 * scale, cy - 2.4 * scale)
    path.cubicTo(cx + 9.0 * scale, cy + 3.2 * scale, cx + 2.0 * scale, cy + 4.2 * scale, cx, cy + 8.5 * scale)
    path.closeSubpath()
    return path


_GLOW_PIXMAP: QPixmap | None = None


def glow_pixmap() -> QPixmap:
    global _GLOW_PIXMAP
    if _GLOW_PIXMAP is None:
        size = 128
        image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(0)
        p = QPainter(image)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        gradient = QRadialGradient(size / 2, size / 2, size / 2)
        gradient.setColorAt(0.0, rgba(255, 255, 230, 255))
        gradient.setColorAt(0.16, rgba(235, 255, 193, 225))
        gradient.setColorAt(0.38, rgba(150, 247, 204, 75))
        gradient.setColorAt(1.0, rgba(100, 230, 180, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(gradient))
        p.drawEllipse(0, 0, size, size)
        p.end()
        _GLOW_PIXMAP = QPixmap.fromImage(image)
    return _GLOW_PIXMAP


def firefly_glyph(painter: QPainter, center: QPointF, size: float, opacity: float = 1.0) -> None:
    """A tiny stylised firefly used as a signature icon."""
    painter.save()
    painter.translate(center)
    painter.scale(size / 24.0, size / 24.0)
    painter.setOpacity(painter.opacity() * opacity)
    painter.setPen(Qt.PenStyle.NoPen)

    # halo
    glow = QRadialGradient(0, 1, 13)
    glow.setColorAt(0.0, rgba(255, 248, 187, 100))
    glow.setColorAt(0.5, rgba(170, 255, 205, 45))
    glow.setColorAt(1.0, rgba(140, 255, 195, 0))
    painter.setBrush(QBrush(glow))
    painter.drawEllipse(QPointF(0, 1), 13, 13)

    # translucent wings
    painter.setBrush(rgba(188, 255, 232, 150))
    for angle, offset_x in ((-28, -5.4), (28, 5.4)):
        painter.save()
        painter.translate(offset_x, -5)
        painter.rotate(angle)
        painter.drawEllipse(QRectF(-6.3, -3.2, 12.6, 6.4))
        painter.restore()

    # body and light
    body = QPainterPath()
    body.moveTo(0, -3.0)
    body.cubicTo(4.2, -1.0, 4.0, 5.2, 0, 9.2)
    body.cubicTo(-4.0, 5.2, -4.2, -1.0, 0, -3.0)
    painter.setBrush(rgba(255, 224, 124, 255))
    painter.drawPath(body)
    painter.setBrush(rgba(255, 251, 211, 255))
    painter.drawEllipse(QPointF(-0.6, 1.6), 2.0, 2.8)
    painter.setBrush(rgba(101, 191, 155, 230))
    painter.drawEllipse(QPointF(0, -3.9), 1.8, 1.8)
    painter.restore()


def draw_icon(painter: QPainter, kind: str, center: QPointF, size: float,
              color: QColor, filled: bool = False) -> None:
    """Line icons drawn in a 24x24 design box."""
    painter.save()
    painter.translate(center)
    scale = size / 24.0
    painter.scale(scale, scale)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(color, 2.05)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    if kind == "chat":
        bubble = rounded_path(QRectF(-10, -9, 20, 14), 6)
        tail = QPainterPath()
        tail.moveTo(-6.2, 4.4)
        tail.lineTo(-8.2, 10.0)
        tail.lineTo(-1.2, 4.8)
        tail.closeSubpath()
        painter.drawPath(bubble.united(tail))
        painter.setBrush(color)
        painter.setPen(Qt.PenStyle.NoPen)
        for dx in (-4.0, 0.0, 4.0):
            painter.drawEllipse(QPointF(dx, -1.6), 1.15, 1.15)

    elif kind == "pat":
        path = QPainterPath()
        path.moveTo(0, 8.5)
        path.cubicTo(-2.0, 4.2, -9.0, 3.2, -9.0, -2.4)
        path.cubicTo(-9.0, -7.2, -2.2, -8.5, 0, -4.0)
        path.cubicTo(2.2, -8.5, 9.0, -7.2, 9.0, -2.4)
        path.cubicTo(9.0, 3.2, 2.0, 4.2, 0, 8.5)
        path.closeSubpath()
        painter.setBrush(alpha(color, 155 if filled else 70))
        painter.drawPath(path)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(sparkle_path(7.8, -8.5, 2.4))

    elif kind == "feed":
        # cupcake: cherry, frosting swirl and paper wrapper
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(0, -10.0), 2.5, 2.5)
        frosting = QPainterPath()
        frosting.moveTo(-8.0, -2.0)
        frosting.cubicTo(-10.2, -6.0, -6.6, -9.0, -2.4, -7.3)
        frosting.cubicTo(-0.8, -10.2, 5.0, -9.5, 5.0, -6.4)
        frosting.cubicTo(9.2, -6.4, 10.2, -1.6, 7.4, 0.8)
        frosting.cubicTo(7.2, 2.0, 6.8, 3.0, 6.4, 3.5)
        frosting.lineTo(-6.4, 3.5)
        frosting.cubicTo(-6.8, 3.0, -7.2, 2.0, -7.4, 0.8)
        frosting.cubicTo(-8.8, 0.4, -9.2, -1.2, -8.0, -2.0)
        frosting.closeSubpath()
        painter.setBrush(alpha(color, 55))
        painter.drawPath(frosting)
        wrapper = QPainterPath()
        wrapper.moveTo(-6.4, 3.8)
        wrapper.lineTo(-4.8, 10.0)
        wrapper.lineTo(4.8, 10.0)
        wrapper.lineTo(6.4, 3.8)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(wrapper)
        painter.drawLine(QPointF(-2.4, 5.0), QPointF(-2.4, 9.2))
        painter.drawLine(QPointF(0.0, 5.0), QPointF(0.0, 9.2))
        painter.drawLine(QPointF(2.4, 5.0), QPointF(2.4, 9.2))

    elif kind == "focus":
        painter.drawEllipse(QPointF(0, 2.0), 8.3, 8.3)
        painter.drawLine(QPointF(-2.0, -11.2), QPointF(2.0, -11.2))
        painter.drawLine(QPointF(0.0, -11.2), QPointF(0.0, -7.8))
        painter.drawLine(QPointF(0.0, 2.0), QPointF(0.0, -3.2))
        painter.drawLine(QPointF(0.0, 2.0), QPointF(4.2, 4.4))
        painter.drawEllipse(QPointF(0.0, 2.0), 1.25, 1.25)

    elif kind == "more":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        for dx in (-6.2, 0.0, 6.2):
            painter.drawEllipse(QPointF(dx, -0.2), 1.65, 1.65)

    elif kind == "sleep":
        moon = QPainterPath()
        moon.moveTo(4.2, -10.2)
        moon.cubicTo(-4.2, -9.4, -10.2, -2.2, -7.1, 5.0)
        moon.cubicTo(-4.0, 11.4, 4.2, 11.2, 8.4, 7.0)
        moon.cubicTo(1.4, 8.1, -4.0, 3.2, -4.0, -2.0)
        moon.cubicTo(-4.0, -5.0, -0.8, -8.0, 4.2, -10.2)
        moon.closeSubpath()
        painter.setBrush(alpha(color, 75 if not filled else 190))
        painter.drawPath(moon)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(sparkle_path(7.0, -7.0, 2.2))

    elif kind == "hide":
        eye = QPainterPath()
        eye.moveTo(-10.0, 0.0)
        eye.quadTo(0.0, -10.2, 10.0, 0.0)
        eye.quadTo(0.0, 10.2, -10.0, 0.0)
        painter.drawPath(eye)
        painter.drawEllipse(QPointF(0, 0), 2.8, 2.8)
        painter.drawLine(QPointF(-9.2, 9.4), QPointF(9.2, -9.4))

    elif kind == "exit":
        painter.drawArc(QRectF(-8.2, -8.2, 16.4, 16.4), 45 * 16, 270 * 16)
        painter.drawLine(QPointF(0.0, -11.0), QPointF(0.0, -1.0))

    elif kind == "close":
        painter.drawLine(QPointF(-5.0, -5.0), QPointF(5.0, 5.0))
        painter.drawLine(QPointF(-5.0, 5.0), QPointF(5.0, -5.0))

    painter.restore()


def load_pet_frames() -> dict[str, QPixmap]:
    names = ["idle", "happy", "wink", "sleepy", "cheer", "shy", "confused", "dizzy", "surprised", "blink"]
    frames: dict[str, QPixmap] = {}
    fallback: QPixmap | None = None
    for name in names:
        path = resource_path("assets", f"pet_{name}.png")
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            if fallback is None:
                fallback = QPixmap(SPRITE_SIZE, SPRITE_SIZE)
                fallback.fill(Qt.GlobalColor.transparent)
                p = QPainter(fallback)
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(rgba(156, 234, 212, 70))
                p.drawEllipse(QRectF(4, 4, SPRITE_SIZE - 8, SPRITE_SIZE - 8))
                p.setPen(alpha(CREAM, 220))
                p.setFont(ui_font(8))
                p.drawText(QRectF(0, 0, SPRITE_SIZE, SPRITE_SIZE), Qt.AlignmentFlag.AlignCenter, "缺少素材")
                p.end()
            frames[name] = fallback
        else:
            frames[name] = pixmap.scaled(
                QSize(SPRITE_SIZE, SPRITE_SIZE),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
    return frames


# ---------------------------------------------------------------------------
# Speech bubble (click-through overlay)
# ---------------------------------------------------------------------------
class BubbleWindow(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowTransparentForInput
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFixedSize(BUBBLE_W, BUBBLE_H)
        self._full_text = ""
        self._visible = 0
        self._typing = False
        self._duration_ms = 4200
        self._card_height = 42.0
        self._layout_done = False

        self._type_timer = QTimer(self)
        self._type_timer.setInterval(24)
        self._type_timer.timeout.connect(self._type_step)
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._begin_fade)
        self._fade = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade.setDuration(220)
        self._fade.setStartValue(1.0)
        self._fade.setEndValue(0.0)
        self._fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade.finished.connect(self._after_fade)

    def _layout(self) -> None:
        """Fit the dark-glass bubble tightly around its text."""
        metrics = QFontMetricsF(ui_font(12))
        flags = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap
        needed = metrics.boundingRect(QRectF(0, 0, BUBBLE_W - 28, 2000), flags, self._full_text).height()
        card_height = max(38.0, 20.0 + math.ceil(needed))
        self._card_height = card_height
        self.setFixedSize(BUBBLE_W, int(math.ceil(card_height + 22.0)))
        self._layout_done = True

    def show_message(self, text: str, duration_ms: int = 4800) -> None:
        self._fade.stop()
        self._type_timer.stop()
        self._hide_timer.stop()
        self.setWindowOpacity(1.0)
        self._full_text = text.strip()
        self._visible = 0
        self._duration_ms = duration_ms
        self._typing = True
        self._layout()
        self.show()
        self._type_timer.start()
        self.update()

    def prepare_demo(self, text: str) -> None:
        """Set a finished bubble without starting timers (for documentation captures)."""
        self._fade.stop()
        self._type_timer.stop()
        self._hide_timer.stop()
        self._full_text = text.strip()
        self._visible = len(self._full_text)
        self._typing = False
        self.setWindowOpacity(1.0)
        self._layout()
        self.update()

    def _type_step(self) -> None:
        if not self._typing:
            self._type_timer.stop()
            return
        self._visible = min(len(self._full_text), self._visible + 2)
        self.update()
        if self._visible >= len(self._full_text):
            self._typing = False
            self._type_timer.stop()
            self._hide_timer.start(max(1800, self._duration_ms))

    def _begin_fade(self) -> None:
        if not self.isVisible():
            return
        self._fade.stop()
        self._fade.setStartValue(self.windowOpacity())
        self._fade.start()

    def _after_fade(self) -> None:
        if self.windowOpacity() <= 0.02:
            self.hide()

    def hideEvent(self, event) -> None:  # noqa: N802
        self._type_timer.stop()
        self._hide_timer.stop()
        super().hideEvent(event)

    def place_above(self, pet_rect: QRect, available: QRect) -> None:
        x = pet_rect.center().x() - self.width() // 2
        target_tip = pet_rect.top() + SPRITE_Y - 3
        y = target_tip + 1 - self.height()
        x = max(available.left() + 6, min(x, available.right() - self.width() - 5))
        y = max(available.top() + 6, min(y, available.bottom() - self.height() - 5))
        self.move(x, y)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        width = self.width()
        card = QRectF(4, 4, width - 8, self._card_height)
        card_bottom = card.bottom()
        body = rounded_path(card, 16)
        tail = QPainterPath()
        tail.moveTo(width / 2 - 13, card_bottom - 3)
        tail.quadTo(width / 2 - 5, card_bottom + 11, width / 2, card_bottom + 17)
        tail.quadTo(width / 2 + 5, card_bottom + 11, width / 2 + 13, card_bottom - 3)
        tail.closeSubpath()
        bubble = body.united(tail)

        soft_shadow(p, card, 16, dy=3, strength=80, spread=7)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(rgba(0, 0, 0, 28))
        p.drawPath(tail.translated(0, 1.5))

        fill = QLinearGradient(0, 4, 0, card_bottom + 18)
        fill.setColorAt(0.0, rgba(18, 58, 58, 238))
        fill.setColorAt(0.55, rgba(12, 44, 46, 235))
        fill.setColorAt(1.0, rgba(8, 33, 36, 234))
        p.setBrush(fill)
        p.setPen(QPen(rgba(128, 199, 180, 145), 1.0))
        p.drawPath(bubble)

        p.setFont(ui_font(12))
        p.setPen(rgba(242, 250, 244, 248))
        shown = self._full_text[: self._visible]
        p.drawText(
            QRectF(14, 12, width - 28, self._card_height - 17),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
            shown,
        )
        p.end()


# ---------------------------------------------------------------------------
# Hover dock
# ---------------------------------------------------------------------------
class DockWindow(QWidget):
    actionTriggered = Signal(str)
    hoverChanged = Signal(bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFixedSize(DOCK_ACTUAL_W, DOCK_ACTUAL_H)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setMouseTracking(True)
        self._hovered = -1
        self._focus_active = False
        self._buttons = [
            ("chat", "聊天", "chat"),
            ("pat", "摸摸", "pat"),
            ("feed", "喂食", "feed"),
            ("focus", "专注", "focus"),
            ("more", "更多", "more"),
        ]
        self._centers = [56, 120, 184, 248, 312]

    def set_focus_active(self, active: bool) -> None:
        self._focus_active = active
        self.update()

    def _button_at(self, point: QPointF) -> int:
        point = QPointF(point.x() / UI_SCALE, point.y() / UI_SCALE)
        for index, center_x in enumerate(self._centers):
            if QRectF(center_x - 27, 12, 54, 46).contains(point):
                return index
        return -1

    def enterEvent(self, event: QEvent) -> None:  # noqa: N802
        self.hoverChanged.emit(True)
        super().enterEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        hovered = self._button_at(event.position())
        if hovered != self._hovered:
            self._hovered = hovered
            self.setCursor(Qt.CursorShape.PointingHandCursor if hovered >= 0 else Qt.CursorShape.ArrowCursor)
            self.update()
        event.accept()

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hovered = -1
        self.unsetCursor()
        self.update()
        self.hoverChanged.emit(False)
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            index = self._button_at(event.position())
            if index >= 0:
                self.actionTriggered.emit(self._buttons[index][0])
                event.accept()
                return
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.scale(UI_SCALE, UI_SCALE)

        card = QRectF(8, 4, DOCK_W - 16, 60)
        soft_shadow(p, card, 30, dy=5, strength=110, spread=10)
        fill = QLinearGradient(0, card.top(), 0, card.bottom())
        fill.setColorAt(0.0, rgba(20, 61, 61, 248))
        fill.setColorAt(0.55, rgba(13, 45, 47, 247))
        fill.setColorAt(1.0, rgba(10, 36, 39, 246))
        p.setPen(QPen(rgba(126, 205, 183, 95), 1.1))
        p.setBrush(fill)
        p.drawRoundedRect(card, 30, 30)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(rgba(255, 255, 255, 15))
        p.drawRoundedRect(QRectF(20, 8, DOCK_W - 40, 8), 4, 4)

        for index, (key, label, icon) in enumerate(self._buttons):
            cx = self._centers[index]
            hovered = index == self._hovered
            active = key == "focus" and self._focus_active

            if hovered:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(rgba(143, 227, 196, 34))
                p.drawRoundedRect(QRectF(cx - 26, 10, 52, 46), 18, 18)

            icon_color = GOLD_BRIGHT if active else (CREAM if hovered else alpha(MINT_BRIGHT, 220))
            draw_icon(p, icon, QPointF(cx, 26 if hovered else 27), 19, icon_color, filled=hovered or active)
            if active:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(GOLD)
                p.drawEllipse(QPointF(cx, 47), 1.8, 1.8)
                label_color = GOLD_BRIGHT
            else:
                label_color = CREAM if hovered else rgba(214, 232, 224, 225)
            p.setFont(ui_font(10, QFont.Weight.DemiBold if hovered else QFont.Weight.Normal))
            p.setPen(label_color)
            p.drawText(QRectF(cx - 30, 37, 60, 20), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, label)

        p.end()


# ---------------------------------------------------------------------------
# Action panel
# ---------------------------------------------------------------------------
class ActionPanel(QWidget):
    actionTriggered = Signal(str)

    # row order and vertical boxes (window-local)
    ROW_TOP = {
        "chat": 171,
        "pat": 205,
        "feed": 239,
        "focus": 273,
        "bedtime": 346,
        "sleep": 380,
        "hide": 414,
        "exit": 448,
    }
    ROW_HEIGHT = 34

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.Popup
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFixedSize(PANEL_ACTUAL_W, PANEL_ACTUAL_H)
        self.setMouseTracking(True)
        self._hovered: str | None = None
        self._bond = 68
        self._focus_active = False
        self._focus_remaining = 25 * 60
        self._sleeping = False
        self._bedtime_enabled = True
        self._bedtime_hour = 22
        self._bedtime_minute = 30
        self._close_hovered = False

        self._rows = [
            ("chat", "聊聊天", "chat"),
            ("pat", "摸摸头", "pat"),
            ("feed", "喂一颗蛋糕", "feed"),
            ("focus", "启动萤火专注", "focus"),
            ("bedtime", "睡前约定", "sleep"),
            ("sleep", "休息一下", "sleep"),
            ("hide", "隐藏到托盘", "hide"),
            ("exit", "退出桌宠", "exit"),
        ]

    def set_state(self, bond: int, focus_active: bool, focus_remaining: int, sleeping: bool,
                  bedtime_enabled: bool = True, bedtime_hour: int = 22,
                  bedtime_minute: int = 30) -> None:
        self._bond = max(0, min(100, int(bond)))
        self._focus_active = bool(focus_active)
        self._focus_remaining = max(0, int(focus_remaining))
        self._sleeping = bool(sleeping)
        self._bedtime_enabled = bool(bedtime_enabled)
        self._bedtime_hour = max(0, min(23, int(bedtime_hour)))
        self._bedtime_minute = max(0, min(59, int(bedtime_minute)))
        self.update()

    def _row_for_point(self, point: QPointF) -> str | None:
        point = QPointF(point.x() / UI_SCALE, point.y() / UI_SCALE)
        for key, _label, _icon in self._rows:
            top = self.ROW_TOP[key]
            if QRectF(22, top, 316, self.ROW_HEIGHT).contains(point):
                return key
        return None

    def _close_hit(self, point: QPointF) -> bool:
        point = QPointF(point.x() / UI_SCALE, point.y() / UI_SCALE)
        return QRectF(311, 20, 32, 32).contains(point)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        row = self._row_for_point(event.position())
        close_hovered = self._close_hit(event.position())
        if row != self._hovered or close_hovered != self._close_hovered:
            self._hovered = row
            self._close_hovered = close_hovered
            if row is not None or close_hovered:
                self.setCursor(Qt.CursorShape.PointingHandCursor)
            else:
                self.unsetCursor()
            self.update()
        event.accept()

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hovered = None
        self._close_hovered = False
        self.unsetCursor()
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            if self._close_hit(event.position()):
                self.actionTriggered.emit("close")
                event.accept()
                return
            row = self._row_for_point(event.position())
            if row is not None:
                self.actionTriggered.emit(row)
                event.accept()
                return
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.scale(UI_SCALE, UI_SCALE)

        card = QRectF(8, 8, PANEL_W - 16, PANEL_H - 18)
        soft_shadow(p, card, 28, dy=7, strength=150, spread=15)
        fill = QLinearGradient(0, card.top(), 0, card.bottom())
        fill.setColorAt(0.0, rgba(18, 55, 55, 252))
        fill.setColorAt(0.45, rgba(12, 42, 44, 251))
        fill.setColorAt(1.0, rgba(8, 31, 34, 250))
        p.setPen(QPen(rgba(107, 183, 163, 100), 1.15))
        p.setBrush(fill)
        p.drawRoundedRect(card, 28, 28)

        # soft foreground light
        p.save()
        p.setClipPath(rounded_path(card, 28))
        light = QRadialGradient(38, 42, 250)
        light.setColorAt(0.0, rgba(143, 227, 196, 35))
        light.setColorAt(0.55, rgba(143, 227, 196, 9))
        light.setColorAt(1.0, rgba(143, 227, 196, 0))
        p.setBrush(light)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRect(card)
        p.restore()

        # header
        p.setFont(ui_font(22, QFont.Weight.DemiBold))
        p.setPen(rgba(255, 249, 236, 250))
        p.drawText(QPointF(30, 46), "和流萤一起")
        p.setFont(ui_font(11))
        p.setPen(rgba(165, 198, 188, 235))
        subtitle = "嘘……她在做一个长长的梦。" if self._sleeping else "慢慢来，也是一种前进。"
        p.drawText(QPointF(31, 67), subtitle)

        # close button
        if self._close_hovered:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(rgba(255, 255, 255, 22))
            p.drawEllipse(QPointF(327, 36), 14, 14)
        draw_icon(p, "close", QPointF(327, 36), 15, rgba(196, 220, 212, 230))

        # bond card
        stat = QRectF(30, 82, PANEL_W - 60, 56)
        p.setPen(QPen(rgba(143, 227, 196, 32), 1.0))
        p.setBrush(rgba(255, 255, 255, 14))
        p.drawRoundedRect(stat, 16, 16)
        p.setFont(ui_font(11))
        p.setPen(rgba(167, 201, 190, 235))
        p.drawText(QPointF(44, 103), "萤火值")
        stage_font = ui_font(9.5)
        p.setFont(stage_font)
        p.setPen(alpha(GOLD, 180))
        p.drawText(QPointF(84, 103), f"· {bond_stage(self._bond)}")
        p.setFont(ui_font(15, QFont.Weight.DemiBold))
        p.setPen(rgba(255, 241, 184, 250))
        value_text = str(self._bond)
        value_width = QFontMetricsF(p.font()).horizontalAdvance(value_text)
        p.drawText(QPointF(stat.right() - 16 - value_width, 104), value_text)

        track = QRectF(44, 112, stat.width() - 28, 7)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(rgba(255, 255, 255, 28))
        p.drawRoundedRect(track, 3.5, 3.5)
        fill_width = max(0.0, track.width() * self._bond / 100.0)
        if fill_width > 0:
            bar_grad = QLinearGradient(track.left(), 0, track.right(), 0)
            bar_grad.setColorAt(0.0, rgba(143, 227, 196, 240))
            bar_grad.setColorAt(0.65, rgba(202, 239, 182, 245))
            bar_grad.setColorAt(1.0, rgba(244, 211, 122, 250))
            p.setBrush(bar_grad)
            p.drawRoundedRect(QRectF(track.left(), track.top(), fill_width, track.height()), 3.5, 3.5)
            if fill_width > 5:
                p.setBrush(rgba(255, 251, 224, 220))
                p.drawEllipse(QPointF(track.left() + fill_width - 2.5, track.center().y()), 2.0, 2.0)

        # section labels
        def section_label(text: str, y: float) -> None:
            p.setFont(ui_font(9.5, QFont.Weight.DemiBold, spacing=2.0))
            p.setPen(rgba(125, 168, 158, 220))
            p.drawText(QPointF(32, y), text)

        section_label("陪 伴", 161)
        section_label("小 工 具", 336)

        # divider
        p.setPen(QPen(rgba(255, 255, 255, 20), 1.0))
        p.drawLine(QPointF(31, 317), QPointF(PANEL_W - 31, 317))

        # rows
        for key, label, icon in self._rows:
            top = self.ROW_TOP[key]
            hovered = key == self._hovered

            if hovered:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(rgba(143, 227, 196, 26))
                p.drawRoundedRect(QRectF(21, top + 1, PANEL_W - 42, self.ROW_HEIGHT - 1), 12, 12)
                p.setBrush(rgba(143, 227, 196, 220))
                p.drawRoundedRect(QRectF(21, top + 9, 3, self.ROW_HEIGHT - 18), 1.5, 1.5)

            if key == "focus" and self._focus_active:
                row_label = "结束萤火专注"
                icon_color = GOLD_BRIGHT
            elif key == "sleep" and self._sleeping:
                row_label = "唤醒流萤"
                icon_color = MINT_BRIGHT if hovered else alpha(MINT, 235)
            else:
                row_label = label
                icon_color = MINT_BRIGHT if hovered else alpha(MINT, 225)
            if key == "exit":
                icon_color = ROSE if hovered else alpha(ROSE, 210)

            draw_icon(p, icon, QPointF(45, top + 17), 19, icon_color, filled=hovered)
            p.setFont(ui_font(13, QFont.Weight.DemiBold if hovered else QFont.Weight.Normal))
            p.setPen(rgba(248, 251, 246, 250) if hovered else rgba(228, 241, 234, 244))
            p.drawText(QPointF(66, top + 22), row_label)

            if key == "focus":
                right_text = format_clock(self._focus_remaining) if self._focus_active else "25:00"
                p.setFont(ui_font(10.5, QFont.Weight.DemiBold))
                p.setPen(alpha(GOLD_BRIGHT, 235) if self._focus_active else rgba(131, 171, 163, 210))
                p.drawText(QRectF(stat.right() - 74, top + 6, 88, 24), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, right_text)
            elif key == "bedtime":
                right_text = (format_bedtime(self._bedtime_hour, self._bedtime_minute)
                              if self._bedtime_enabled else "未开启")
                p.setFont(ui_font(10.5, QFont.Weight.DemiBold))
                p.setPen(alpha(GOLD_BRIGHT, 235) if self._bedtime_enabled
                          else rgba(131, 171, 163, 205))
                p.drawText(QRectF(stat.right() - 74, top + 6, 88, 24),
                           Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, right_text)

        # footer
        p.setFont(ui_font(9))
        p.setPen(rgba(120, 153, 146, 175))
        p.drawText(QRectF(30, 485, PANEL_W - 60, 20), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "粉丝向同人作品 · 非官方")
        p.end()


# ---------------------------------------------------------------------------
# Bedtime ritual settings
# ---------------------------------------------------------------------------
class BedtimeDialog(QDialog):
    """Small frameless dialog for the nightly bedtime reminder."""

    def __init__(self, enabled: bool = True, hour: int = 22, minute: int = 30,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("睡前约定 · 流萤")
        self.setWindowIcon(QApplication.windowIcon())
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setModal(True)
        self.setFixedWidth(376)
        self._say_goodnight = False
        self._drag_offset: QPoint | None = None

        self.setStyleSheet(
            """
            QFrame#bedtimeCard {
                background-color: #0B2B2E;
                border: 1px solid #497B6F;
                border-radius: 20px;
            }
            QLabel { background: transparent; color: #DCEFE7; }
            QLabel#eyebrow { color: #83C6B3; font-size: 10px; font-weight: 600; }
            QLabel#title { color: #FFF8EC; font-size: 21px; font-weight: 600; }
            QLabel#intro { color: #B7D5CA; font-size: 12px; }
            QLabel#hint { color: #89AFA4; font-size: 11px; }
            QLabel#timeLabel { color: #E7F5EE; font-size: 13px; }
            QLabel#status { font-size: 11px; }
            QCheckBox { color: #EAF7F1; font-size: 13px; spacing: 8px; }
            QCheckBox::indicator {
                width: 17px; height: 17px; border-radius: 5px;
                border: 1px solid #5F9E8E; background: #071F22;
            }
            QCheckBox::indicator:checked { background: #9CEAD4; border-color: #9CEAD4; }
            QTimeEdit {
                background-color: #072125; color: #FFF1B8;
                border: 1px solid #3F7265; border-radius: 11px;
                padding: 4px 10px; min-height: 38px;
                font-family: "Microsoft YaHei UI"; font-size: 22px; font-weight: 600;
            }
            QTimeEdit:disabled { color: #6F9288; border-color: #294A44; background-color: #0A2528; }
            QPushButton {
                border: none; border-radius: 10px; padding: 8px 12px;
                font-family: "Microsoft YaHei UI"; font-size: 12px;
            }
            QPushButton#primary { background-color: #9CEAD4; color: #082527; font-weight: 600; }
            QPushButton#primary:hover { background-color: #C7FFF1; }
            QPushButton#ghost { background-color: transparent; color: #F4D37A; border: 1px solid #72693F; }
            QPushButton#ghost:hover { background-color: rgba(244, 211, 122, 22); }
            QPushButton#quiet { background-color: transparent; color: #9DBFB5; }
            QPushButton#quiet:hover { color: #F2FBF6; background-color: rgba(255, 255, 255, 12); }
            QPushButton#closeBtn {
                background: transparent; border: none; color: #A8C6BC;
                font-size: 18px; padding: 0; border-radius: 12px;
            }
            QPushButton#closeBtn:hover { background-color: rgba(255, 255, 255, 22); color: #FFFFFF; }
            """
        )

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 16, 16, 16)
        card = QFrame()
        card.setObjectName("bedtimeCard")
        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 175))
        card.setGraphicsEffect(shadow)
        outer.addWidget(card)

        body = QVBoxLayout(card)
        body.setContentsMargins(24, 18, 24, 20)
        body.setSpacing(8)

        top = QHBoxLayout()
        eyebrow = QLabel("BEDTIME RITUAL")
        eyebrow.setObjectName("eyebrow")
        top.addWidget(eyebrow)
        top.addStretch(1)
        self.close_btn = QPushButton("×")
        self.close_btn.setObjectName("closeBtn")
        self.close_btn.setFixedSize(26, 26)
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.clicked.connect(self.reject)
        top.addWidget(self.close_btn)
        body.addLayout(top)

        title = QLabel("今晚，也要早点睡呀。")
        title.setObjectName("title")
        body.addWidget(title)
        intro = QLabel("设好时间，流萤会每晚按时进入睡眠，并轻声提醒你休息。")
        intro.setObjectName("intro")
        intro.setWordWrap(True)
        body.addWidget(intro)

        body.addSpacing(6)
        self.enable_check = QCheckBox("每晚自动进入睡眠并提醒我")
        self.enable_check.setChecked(bool(enabled))
        self.enable_check.setCursor(Qt.CursorShape.PointingHandCursor)
        body.addWidget(self.enable_check)

        time_row = QHBoxLayout()
        time_label = QLabel("提醒时间")
        time_label.setObjectName("timeLabel")
        time_row.addWidget(time_label)
        time_row.addStretch(1)
        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm")
        self.time_edit.setTime(QTime(max(0, min(23, int(hour))), max(0, min(59, int(minute)))))
        self.time_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.time_edit.setFixedWidth(148)
        self.time_edit.setFixedHeight(46)
        self.time_edit.setToolTip("点击小时或分钟直接输入数字，也可使用右侧上下箭头调整。")
        time_row.addWidget(self.time_edit)
        body.addLayout(time_row)

        self.status_label = QLabel()
        self.status_label.setObjectName("status")
        body.addWidget(self.status_label)

        note = QLabel("到点后的 4 小时内，如果刚好才打开程序，也会补发一次提醒。\n每晚只提醒一次；想提前睡，可以随时点「现在说晚安」。")
        note.setObjectName("hint")
        note.setWordWrap(True)
        body.addWidget(note)

        body.addSpacing(4)
        buttons = QHBoxLayout()
        buttons.setSpacing(6)
        self.btn_say = QPushButton("现在说晚安")
        self.btn_say.setObjectName("ghost")
        self.btn_say.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.setObjectName("quiet")
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save = QPushButton("保存约定")
        self.btn_save.setObjectName("primary")
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.setDefault(True)
        buttons.addWidget(self.btn_say)
        buttons.addStretch(1)
        buttons.addWidget(self.btn_cancel)
        buttons.addWidget(self.btn_save)
        body.addLayout(buttons)

        self.enable_check.toggled.connect(self._on_enabled_toggled)
        self.time_edit.timeChanged.connect(lambda _time: self._refresh_status())
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_save.clicked.connect(self.accept)
        self.btn_say.clicked.connect(self._accept_goodnight)

        self._on_enabled_toggled(self.enable_check.isChecked())
        self.adjustSize()

    def _on_enabled_toggled(self, enabled: bool) -> None:
        self.time_edit.setEnabled(bool(enabled))
        self._refresh_status()

    def _refresh_status(self) -> None:
        enabled = self.enable_check.isChecked()
        if not enabled:
            self.status_label.setText("○ 已关闭 · 仍可随时对她说晚安")
            self.status_label.setStyleSheet("color: #86A79E;")
            return
        hour, minute = self.time_edit.time().hour(), self.time_edit.time().minute()
        upcoming = next_bedtime(datetime.now(), True, hour, minute)
        when = "今晚" if upcoming and upcoming.date() == datetime.now().date() else "明晚"
        self.status_label.setText(
            f"● 已开启 · 下一次：{when} {format_bedtime(hour, minute)} 自动进入睡眠"
        )
        self.status_label.setStyleSheet("color: #F4D37A;")

    def _accept_goodnight(self) -> None:
        self._say_goodnight = True
        self.accept()

    def values(self) -> tuple[bool, int, int]:
        now = self.time_edit.time()
        return self.enable_check.isChecked(), now.hour(), now.minute()

    def says_goodnight(self) -> bool:
        return self._say_goodnight

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        self._drag_offset = None
        super().mouseReleaseEvent(event)


# ---------------------------------------------------------------------------
# Desktop pet
# ---------------------------------------------------------------------------
@dataclass
class Particle:
    kind: str
    x: float
    y: float
    vx: float
    vy: float
    size: float
    ttl: float
    age: float
    color: QColor
    phase: float


class PetWindow(QWidget):
    patRequested = Signal()
    rightClicked = Signal()
    hoverChanged = Signal(bool)
    moved = Signal()
    moveFinished = Signal()
    hideRequested = Signal()

    AMBIENT = [
        (18, 82, 0.40, 0.5, 0.8),
        (150, 74, 0.55, 1.7, 1.0),
        (155, 140, 0.33, 2.9, 0.7),
        (14, 138, 0.45, 4.1, 0.65),
        (132, 38, 0.42, 5.3, 0.75),
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFixedSize(PET_W, PET_H)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.ArrowCursor)

        self._frames = load_pet_frames()
        self._hit_images = {
            name: pixmap.toImage() for name, pixmap in self._frames.items()
        }
        self._base_expression = "idle"
        self._blink_on = False
        self._sleeping = False
        self._focus_active = False
        self._focus_remaining = 25 * 60

        self._press_global = QPoint()
        self._press_window = QPoint()
        self._press_hit = False
        self._dragging = False
        self._dragged = False
        self._drag_start_ts: float = 0.0
        self._wobble_until: float = 0.0
        self._look_target: QPointF | None = None
        self._allow_close = False

        self._clock = QElapsedTimer()
        self._clock.start()
        self._frozen_at: float | None = None
        self._particles: list[Particle] = []
        self._last_tick = time.monotonic()

        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(33)
        self._tick_timer.timeout.connect(self._tick)

        self._gaze_timer = QTimer(self)
        self._gaze_timer.setInterval(120)
        self._gaze_timer.timeout.connect(self._poll_gaze)

        self._blink_timer = QTimer(self)
        self._blink_timer.setSingleShot(True)
        self._blink_timer.timeout.connect(self._do_blink)

        self._expression_timer = QTimer(self)
        self._expression_timer.setSingleShot(1)
        self._expression_timer.timeout.connect(self._reset_expression)

    # -- state -------------------------------------------------------------
    def set_expression(self, name: str, hold_ms: int | None = None) -> None:
        valid = self._frames.get(name) or self._frames["idle"]
        if self._frames.get(name) is None:
            name = "idle"
        self._base_expression = name
        self._blink_on = False
        self._blink_timer.stop()
        self._expression_timer.stop()
        if hold_ms and name not in ("sleepy",):
            self._expression_timer.start(max(1200, int(hold_ms)))
        self._schedule_blink()
        self.update()

    def _reset_expression(self) -> None:
        if self._sleeping:
            self._base_expression = "sleepy"
        else:
            self._base_expression = "idle"
        self._blink_on = False
        self._schedule_blink()
        self.update()

    def set_sleeping(self, sleeping: bool) -> None:
        self._sleeping = sleeping
        self._blink_on = False
        self._blink_timer.stop()
        self._expression_timer.stop()
        self._base_expression = "sleepy" if sleeping else "idle"
        if not sleeping:
            self._schedule_blink()
        self.update()

    def set_focus(self, active: bool, remaining: int = 0) -> None:
        self._focus_active = active
        self._focus_remaining = max(0, remaining)
        self.update()

    def current_pixmap(self) -> QPixmap:
        if self._blink_on and self._base_expression not in ("sleepy",):
            return self._frames["blink"]
        if self._dragging and self._dragged:
            return self._frames.get("surprised", self._frames["idle"])
        return self._frames.get(self._base_expression, self._frames["idle"])

    def _schedule_blink(self) -> None:
        self._blink_timer.stop()
        # The supplied Q-style sticker frames do not include a matching eye-closed
        # blink frame, so keep the original expression instead of flashing another
        # pose.  A gentle float and glowing particles keep the pet alive.
        return
        if self._frozen_at is not None:
            return
        if self._sleeping or self._base_expression not in ("idle", "shy", "surprised"):
            return
        if not self.isVisible() and self._frozen_at is None:
            # The timer is restarted in showEvent once the pet appears.
            return
        self._blink_timer.start(random.randint(3200, 6400))

    def _do_blink(self) -> None:
        if self._sleeping or self._base_expression not in ("idle", "shy", "surprised"):
            return
        self._blink_on = True
        self.update()
        QTimer.singleShot(125, self._finish_blink)

    def _finish_blink(self) -> None:
        self._blink_on = False
        self.update()
        self._schedule_blink()

    # -- particles ---------------------------------------------------------
    def spawn_particles(self, kind: str, count: int = 7, origin: QPointF | None = None,
                        pre_age: float = 0.0) -> None:
        if origin is None:
            if kind == "firefly":
                origin = QPointF(PET_W / 2, SPRITE_Y + 54)
            elif kind == "star":
                origin = QPointF(PET_W / 2, SPRITE_Y + 45)
            else:
                origin = QPointF(PET_W / 2, SPRITE_Y + 35)
        for _ in range(count):
            ttl = random.uniform(1.35, 2.15)
            if kind == "heart":
                x = origin.x() + random.uniform(-30, 30)
                y = origin.y() + random.uniform(-10, 10)
                vx = random.uniform(-20, 20)
                vy = random.uniform(-42, -24)
                size = random.uniform(7.0, 13.0)
                color = random.choice([ROSE, GOLD, ROSE, MINT])
            elif kind == "star":
                x = origin.x() + random.uniform(-32, 32)
                y = origin.y() + random.uniform(-12, 10)
                vx = random.uniform(-28, 28)
                vy = random.uniform(-36, -18)
                size = random.uniform(5.0, 10.0)
                color = random.choice([GOLD, GOLD_BRIGHT, MINT_BRIGHT, GOLD])
            elif kind == "cake":
                x = origin.x() + random.uniform(-30, 30)
                y = origin.y() + random.uniform(-10, 10)
                vx = random.uniform(-24, 24)
                vy = random.uniform(-36, -18)
                size = random.uniform(5.0, 10.0)
                color = random.choice([GOLD_BRIGHT, CREAM, GOLD])
            else:
                x = origin.x() + random.uniform(-26, 26)
                y = origin.y() + random.uniform(-14, 14)
                vx = random.uniform(-18, 18)
                vy = random.uniform(-22, -8)
                size = random.uniform(14.0, 22.0)
                color = random.choice([GOLD_BRIGHT, MINT_BRIGHT, GOLD_BRIGHT])
            self._particles.append(
                Particle(kind, x, y, vx, vy, size, ttl, ttl * pre_age, color, random.uniform(0, math.tau))
            )

    def _tick(self) -> None:
        now = time.monotonic()
        dt = min(0.08, max(0.0, now - self._last_tick))
        self._last_tick = now
        for particle in self._particles:
            particle.age += dt
            particle.x += particle.vx * dt
            particle.y += particle.vy * dt
        if self._particles:
            self._particles = [p for p in self._particles if p.age < p.ttl]
        self.update()

    def _poll_gaze(self) -> None:
        if self._frozen_at is not None:
            return
        self.update_look_target(QCursor.pos())

    # -- demo / timer helpers ---------------------------------------------
    def freeze_for_demo(self, at: float | None = None) -> None:
        self.stop_timers()
        self._frozen_at = self._clock.elapsed() / 1000.0 if at is None else at

    def stop_timers(self) -> None:
        self._tick_timer.stop()
        self._blink_timer.stop()
        self._expression_timer.stop()
        self._gaze_timer.stop()
        self._blink_on = False

    # -- painting ----------------------------------------------------------
    def _current_time(self) -> float:
        if self._frozen_at is not None:
            return self._frozen_at
        return self._clock.elapsed() / 1000.0

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        t = self._current_time()
        energy = 0.35 if self._sleeping else 1.0

        # a small warm-mint halo; the Q-style sticker itself stays crisp
        center = QPointF(PET_W / 2, SPRITE_Y + SPRITE_SIZE * 0.54)
        pulse = 0.5 + 0.5 * math.sin(t * 1.35)
        glow = QRadialGradient(center, 84 + pulse * 7)
        glow.setColorAt(0.0, rgba(255, 248, 186, int(23 + 10 * pulse)))
        glow.setColorAt(0.36, rgba(160, 255, 213, int(18 + 8 * pulse)))
        glow.setColorAt(1.0, rgba(100, 230, 180, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glow)
        p.drawEllipse(center, 90 + pulse * 7, 90 + pulse * 7)

        # tiny floating lights (quiet while resting)
        for base_x, base_y, phase, speed, scale in self.AMBIENT:
            if self._sleeping:
                break
            fx = base_x + math.sin(t * 0.28 * speed + phase) * 4 + math.sin(t * 0.76 + phase * 2.2) * 2
            fy = base_y + math.cos(t * 0.23 * speed + phase) * 5 + math.sin(t * 0.57 + phase) * 2
            twinkle = 0.30 + 0.36 * (0.5 + 0.5 * math.sin(t * 1.0 + phase * 1.9))
            glow_size = 10 + 8 * scale
            p.setOpacity(twinkle * energy)
            p.drawPixmap(QRectF(fx - glow_size / 2, fy - glow_size / 2, glow_size, glow_size), glow_pixmap(), QRectF(glow_pixmap().rect()))
            p.setOpacity(min(1.0, twinkle * 1.35) * energy)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(rgba(255, 252, 210, 235))
            p.drawEllipse(QPointF(fx, fy), 1.0 + scale * 0.5, 1.0 + scale * 0.5)
        p.setOpacity(1.0)

        # sprite with a very light float / sway (plus drag wobble + cursor gaze)
        bob = (0.25 if self._sleeping else 1.0) * math.sin(t * math.tau / 3.1) * 2.0
        now_mono = time.monotonic()
        wobbling = now_mono < self._wobble_until
        if wobbling:
            decay = max(0.0, (self._wobble_until - now_mono) / 0.55)
            sway = math.sin(now_mono * math.tau * 6.5) * 5.5 * decay
            bob += math.sin(now_mono * math.tau * 4.2) * 3.0 * decay
        else:
            sway = 0.0 if self._sleeping else math.sin(t * math.tau / 4.9 + 0.8) * 0.75
        gaze = self._look_offset()
        origin = QPointF(PET_W / 2, SPRITE_Y + SPRITE_SIZE * 0.95)
        p.save()
        p.translate(origin)
        p.rotate(sway)
        p.translate(-origin)
        p.drawPixmap(SPRITE_X + int(round(gaze.x())), SPRITE_Y + int(round(bob + gaze.y())), self.current_pixmap())
        p.restore()

        # tiny focus pill
        if self._focus_active:
            pill = QRectF(6, 1, 112, 22)
            p.setPen(QPen(rgba(244, 211, 122, 110), 0.9))
            p.setBrush(rgba(8, 32, 34, 198))
            p.drawRoundedRect(pill, 11, 11)
            draw_icon(p, "focus", QPointF(18, 12), 12, GOLD_BRIGHT, filled=True)
            p.setFont(ui_font(9.5, QFont.Weight.DemiBold))
            p.setPen(alpha(GOLD_BRIGHT, 245))
            p.drawText(QPointF(28, 16), f"专注 {format_clock(self._focus_remaining)}")

        # interaction particles
        for particle in self._particles:
            progress = min(1.0, particle.age / particle.ttl)
            fade = max(0.0, 1.0 - progress)
            if fade <= 0:
                continue
            p.setOpacity(fade)
            if particle.kind == "heart":
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(alpha(particle.color, 220))
                p.drawPath(heart_path(particle.x, particle.y, particle.size))
            elif particle.kind == "star":
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(alpha(particle.color, 235))
                p.drawPath(sparkle_path(particle.x, particle.y, particle.size))
            elif particle.kind == "cake":
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(alpha(particle.color, 220))
                p.save()
                p.translate(particle.x, particle.y)
                p.rotate(math.sin(particle.phase + particle.age * 4) * 18)
                p.drawRoundedRect(QRectF(-particle.size / 2, -particle.size / 3, particle.size, particle.size * 0.66), 2, 2)
                p.restore()
            else:
                p.drawPixmap(
                    QRectF(particle.x - particle.size / 2, particle.y - particle.size / 2, particle.size, particle.size),
                    glow_pixmap(),
                    QRectF(glow_pixmap().rect()),
                )
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(rgba(255, 253, 221, 240))
                p.drawEllipse(QPointF(particle.x, particle.y), 1.5, 1.5)
        p.setOpacity(1.0)
        p.end()

    # -- input -------------------------------------------------------------
    def _hit(self, point: QPointF) -> bool:
        rect = QRectF(SPRITE_X, SPRITE_Y, SPRITE_SIZE, SPRITE_SIZE)
        if not rect.contains(point):
            return False
        image = self._hit_images.get(self._base_expression, self._hit_images["idle"])
        if image.isNull():
            return True
        x = int((point.x() - SPRITE_X) / SPRITE_SIZE * image.width())
        y = int((point.y() - SPRITE_Y) / SPRITE_SIZE * image.height())
        if x < 0 or y < 0 or x >= image.width() or y >= image.height():
            return False
        return image.pixelColor(x, y).alpha() > 20

    def enterEvent(self, event: QEvent) -> None:  # noqa: N802
        self.hoverChanged.emit(True)
        self._update_cursor(self.mapFromGlobal(QCursor.pos()))
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self.hoverChanged.emit(False)
        self.unsetCursor()
        super().leaveEvent(event)

    def _update_cursor(self, point: QPointF | None = None) -> None:
        if self._dragging:
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return
        if point is not None and self._hit(point):
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        position = event.position()
        if event.button() == Qt.MouseButton.RightButton:
            if self._hit(position):
                self.rightClicked.emit()
                event.accept()
                return
        if event.button() == Qt.MouseButton.LeftButton and self._hit(position):
            self._press_global = event.globalPosition().toPoint()
            self._press_window = self.pos()
            self._dragging = True
            self._dragged = False
            self._drag_start_ts = time.monotonic()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._dragging:
            delta = event.globalPosition().toPoint() - self._press_global
            if abs(delta.x()) + abs(delta.y()) > 4:
                self._dragged = True
            if self._dragged:
                self.move(self._press_window + delta)
                self.moved.emit()
            event.accept()
            return
        point = event.position()
        self._update_cursor(point)
        event.accept()

    def update_look_target(self, global_pos: QPoint | None) -> None:
        """Feed the cursor position for subtle eye/head attention."""
        if global_pos is None:
            self._look_target = None
            self.update()
            return
        local = self.mapFromGlobal(global_pos)
        if QRectF(SPRITE_X - 60, SPRITE_Y - 60, SPRITE_SIZE + 120, SPRITE_SIZE + 120).contains(QPointF(local)):
            self._look_target = QPointF(local)
        else:
            self._look_target = None
        self.update()

    def _look_offset(self) -> QPointF:
        """A few-pixel lean of the sprite toward the cursor (never while sleeping)."""
        if self._sleeping or self._look_target is None:
            return QPointF(0.0, 0.0)
        face = QPointF(PET_W / 2, SPRITE_Y + SPRITE_SIZE * 0.32)
        delta = self._look_target - face
        distance = math.hypot(delta.x(), delta.y())
        if distance < 24:
            return QPointF(0.0, 0.0)
        strength = min(1.0, (distance - 24) / 240.0) * 3.2
        return QPointF(delta.x() / distance * strength, delta.y() / distance * strength * 0.6)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self._dragging:
            was_dragged = self._dragged
            held_for = time.monotonic() - self._drag_start_ts
            self._dragging = False
            self._dragged = False
            if was_dragged:
                # 被拎起来又放下：晃一下，再切换成晕乎乎的表情。
                self._wobble_until = time.monotonic() + 0.55
                if held_for >= 0.9:
                    self.set_expression("dizzy", hold_ms=1600)
                self.moveFinished.emit()
                self.setCursor(Qt.CursorShape.OpenHandCursor if self._hit(event.position()) else Qt.CursorShape.ArrowCursor)
            else:
                self.patRequested.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event) -> None:  # noqa: N802
        # Right-click is handled on press so the custom panel can be anchored.
        event.accept()

    def closeEvent(self, event) -> None:  # noqa: N802
        if self._allow_close:
            event.accept()
            return
        event.ignore()
        self.hideRequested.emit()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if not self._tick_timer.isActive():
            self._last_tick = time.monotonic()
            self._tick_timer.start()
        if not self._gaze_timer.isActive():
            self._gaze_timer.start()
        self._schedule_blink()

    def hideEvent(self, event) -> None:  # noqa: N802
        self.stop_timers()
        self._gaze_timer.stop()
        super().hideEvent(event)


# ---------------------------------------------------------------------------
# Tiny helper used by the screenshot script (also documents the interaction copy)
# ---------------------------------------------------------------------------
def apply_demo_pose(pet: PetWindow, expression: str = "idle", focus_remaining: int | None = None,
                    hearts: int = 0, freeze_at: float = 0.5) -> None:
    pet.freeze_for_demo(freeze_at)
    pet.set_sleeping(expression == "sleepy")
    if expression != "sleepy":
        pet.set_expression(expression)
    if focus_remaining is not None:
        pet.set_focus(True, focus_remaining)
    if hearts:
        random.seed(2314)
        pet.spawn_particles("heart", hearts, pre_age=0.32)
    pet.stop_timers()
    pet.update()
