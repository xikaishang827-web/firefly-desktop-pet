"""Compose the documentation screenshots.

The pet / bubble / dock / panel pixels in these images are rendered by the real
custom-painted widgets. Only the night-lake wallpaper and the taskbar are staged
decoration for the desktop presentation.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image
from PySide6.QtCore import QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import QApplication

import pet_core as core
from pet_ui import (
    ActionPanel,
    BedtimeDialog,
    BubbleWindow,
    DockWindow,
    DOCK_Y_OFFSET,
    PET_H,
    PET_W,
    SPRITE_Y,
    PetWindow,
    apply_demo_pose,
    alpha,
    rgba,
    sparkle_path,
    ui_font,
)

W, H = 1440, 900
S = 2
FINAL_SCALE = 1.5   # matches the 150% display scaling of the reference desktop
TASKBAR_Y = 858
OUT = ROOT / "screenshots"
RAW = OUT / "_raw"
OUT.mkdir(exist_ok=True)
RAW.mkdir(exist_ok=True)


def soft_ellipse(p: QPainter, cx: float, cy: float, rx: float, ry: float,
                 color: tuple[int, int, int], a: int, edge_a: int = 0) -> None:
    p.save()
    p.translate(cx, cy)
    p.scale(rx, ry)
    gradient = QRadialGradient(0, 0, 1)
    gradient.setColorAt(0.0, QColor(color[0], color[1], color[2], a))
    gradient.setColorAt(0.55, QColor(color[0], color[1], color[2], int(a * 0.35)))
    gradient.setColorAt(1.0, QColor(color[0], color[1], color[2], edge_a))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(gradient)
    p.drawEllipse(QPointF(0, 0), 1, 1)
    p.restore()


def star_field(p: QPainter, rng: random.Random) -> None:
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(310):
        x = rng.uniform(0, W)
        y = rng.uniform(0, 720)
        r = rng.choice([0.55, 0.7, 0.85, 1.0, 1.15, 1.35, 1.7])
        a = rng.randint(30, 205)
        p.setBrush(QColor(232, 248, 243, a))
        p.drawEllipse(QPointF(x, y), r, r)
    # a soft, diagonal star river
    for i in range(38):
        t = i / 37
        x = 110 + t * 920 + rng.uniform(-34, 34)
        y = 640 - t * 570 + rng.uniform(-26, 26)
        a = rng.randint(25, 75)
        p.setBrush(QColor(205, 238, 238, a))
        p.drawEllipse(QPointF(x, y), rng.uniform(0.4, 1.15), rng.uniform(0.4, 1.15))
    for _ in range(17):
        x = rng.uniform(40, 1400)
        y = rng.uniform(30, 650)
        p.setBrush(QColor(232, 249, 238, rng.randint(120, 215)))
        p.drawPath(sparkle_path(x, y, rng.uniform(2.0, 4.7)))
    p.restore()


def crescent_moon(p: QPainter) -> None:
    soft_ellipse(p, 286, 176, 178, 178, (191, 239, 222), 38)
    soft_ellipse(p, 286, 176, 91, 91, (255, 242, 201), 80)
    orbit = QPainterPath()
    orbit.addEllipse(QPointF(286, 175), 64, 64)
    cut = QPainterPath()
    cut.addEllipse(QPointF(311, 154), 63, 63)
    moon = orbit.subtracted(cut)
    fill = QLinearGradient(230, 100, 330, 244)
    fill.setColorAt(0.0, QColor(255, 250, 231, 255))
    fill.setColorAt(0.55, QColor(250, 233, 188, 255))
    fill.setColorAt(1.0, QColor(211, 185, 128, 255))
    p.setPen(QPen(rgba(255, 247, 214, 150), 1.0))
    p.setBrush(fill)
    p.drawPath(moon)


def ridge(p: QPainter, points: list[tuple[float, float]], top_color: QColor, bottom_color: QColor,
          fill_bottom: float = H) -> None:
    path = QPainterPath()
    path.moveTo(-20, fill_bottom)
    path.lineTo(-20, points[0][1])
    for x, y in points:
        path.lineTo(x, y)
    path.lineTo(W + 20, fill_bottom)
    path.closeSubpath()
    gradient = QLinearGradient(0, 560, 0, 900)
    gradient.setColorAt(0.0, top_color)
    gradient.setColorAt(1.0, bottom_color)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(gradient)
    p.drawPath(path)
    rim = QPainterPath()
    rim.moveTo(points[0][0], points[0][1])
    for x, y in points[1:]:
        rim.lineTo(x, y)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(rgba(159, 229, 211, 35), 1.0))
    p.drawPath(rim)


def draw_wallpaper(p: QPainter) -> None:
    rng = random.Random(2314)
    p.save()
    p.setPen(Qt.PenStyle.NoPen)

    sky = QLinearGradient(0, 0, 0, 900)
    sky.setColorAt(0.0, QColor("#06151E"))
    sky.setColorAt(0.35, QColor("#0A2029"))
    sky.setColorAt(0.70, QColor("#0D2C30"))
    sky.setColorAt(1.0, QColor("#06171B"))
    p.fillRect(QRectF(0, 0, W, H), sky)

    # atmospheric colour behind the mountains
    soft_ellipse(p, 980, 270, 560, 360, (62, 142, 135), 30)
    soft_ellipse(p, 180, 610, 490, 260, (41, 96, 109), 55)
    soft_ellipse(p, 610, 600, 410, 160, (122, 110, 156), 22)

    # nebula-like clouds
    for cx, cy, rx, ry, color, a in [
        (270, 330, 290, 180, (88, 127, 177), 18),
        (500, 460, 260, 170, (128, 98, 157), 13),
        (790, 305, 280, 150, (67, 146, 160), 14),
        (1180, 520, 250, 180, (52, 111, 125), 14),
    ]:
        soft_ellipse(p, cx, cy, rx, ry, color, a)

    star_field(p, rng)
    # faint cloud bands across the lower sky
    for cx, cy, rx, ry, a in [(260, 660, 290, 27, 26), (560, 630, 330, 20, 20), (990, 650, 350, 25, 18)]:
        soft_ellipse(p, cx, cy, rx, ry, (174, 219, 212), a)

    crescent_moon(p)

    # ridge layers (their bases are hidden by the lake)
    horizon = 706
    far_points = [
        (0, 652), (86, 626), (168, 643), (274, 605), (368, 641), (455, 611), (548, 646),
        (652, 601), (740, 636), (842, 593), (932, 635), (1032, 610), (1130, 648), (1232, 615),
        (1330, 638), (1440, 608),
    ]
    mid_points = [
        (0, 684), (118, 654), (220, 677), (334, 644), (430, 678), (544, 653), (660, 684),
        (780, 643), (880, 680), (1008, 650), (1126, 681), (1248, 647), (1368, 677), (1440, 663),
    ]
    near_points = [
        (0, 715), (144, 699), (332, 719), (520, 686), (694, 716), (850, 692), (1018, 718),
        (1196, 690), (1344, 715), (1440, 697),
    ]
    ridge(p, far_points, QColor("#173F42"), QColor("#0B2429"))
    ridge(p, mid_points, QColor("#113235"), QColor("#081D21"))
    ridge(p, near_points, QColor("#0A2427"), QColor("#06171A"))

    # lake
    lake = QLinearGradient(0, horizon, 0, H)
    lake.setColorAt(0.0, QColor("#0A2A2C"))
    lake.setColorAt(0.45, QColor("#082124"))
    lake.setColorAt(1.0, QColor("#041215"))
    p.fillRect(QRectF(0, horizon, W, H - horizon), lake)

    # mirrored silhouette tones inside the lake
    p.save()
    p.setClipRect(QRectF(0, horizon, W, H - horizon))
    p.setOpacity(0.17)
    p.translate(0, horizon * 2)
    p.scale(1, -1)
    ridge(p, mid_points, QColor("#06191C"), QColor("#06171A"), fill_bottom=horizon + 160)
    p.restore()

    # moon reflection: a broken column of light
    p.save()
    p.setClipRect(QRectF(0, horizon, W, H - horizon))
    for i in range(22):
        y = horizon + 10 + i * 7.5
        width = 28 + i * 8.4
        a = max(2, int(50 - i * 1.8))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(rgba(255, 242, 200, a))
        p.drawEllipse(QRectF(286 - width / 2 + math.sin(i * 1.3) * 8, y, width, 4.0))
    p.restore()

    # quiet shimmer lines
    p.save()
    for _ in range(85):
        y = rng.uniform(horizon + 10, 842)
        x = rng.uniform(0, W)
        length = rng.uniform(10, 90)
        a = rng.randint(8, 28)
        p.setPen(QPen(QColor(172, 228, 214, a), 0.8))
        p.drawLine(QPointF(x, y), QPointF(x + length, y))
    p.restore()

    # horizon mist
    for cx, cy, rx, ry, a in [(0, horizon + 2, 480, 35, 28), (420, horizon + 3, 380, 24, 25), (1040, horizon + 1, 420, 28, 22)]:
        soft_ellipse(p, cx, cy, rx, ry, (136, 214, 192), a)

    # foreground fireflies on the lake side
    for _ in range(22):
        x = rng.uniform(70, 1060)
        y = rng.uniform(580, 835)
        size = rng.uniform(12, 28)
        soft_ellipse(p, x, y, size, size, (240, 246, 156), 62)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(rgba(255, 253, 219, 205))
        p.drawEllipse(QPointF(x, y), 1.3, 1.3)

    # foreground reed silhouettes at the lower left
    p.save()
    reeds = QPainterPath()
    for base_x, top_x, top_y, sway in [
        (34, 64, 733, 20), (68, 48, 755, 18), (96, 137, 700, 24), (126, 100, 768, 18),
        (152, 175, 730, 25), (182, 158, 796, 16), (22, -1, 777, 20),
    ]:
        path = QPainterPath()
        path.moveTo(base_x, 858)
        path.cubicTo(base_x + sway, 812, top_x - sway, top_y + 50, top_x, top_y)
        p.setPen(QPen(QColor(4, 19, 21, 230), 2.2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        reeds.moveTo(top_x, top_y + 28)
        reeds.quadTo(top_x - 12, top_y + 10, top_x - 20, top_y + 12)
        reeds.quadTo(top_x - 8, top_y + 24, top_x, top_y + 28)
        reeds.moveTo(top_x, top_y + 26)
        reeds.quadTo(top_x + 12, top_y + 8, top_x + 21, top_y + 10)
        reeds.quadTo(top_x + 9, top_y + 22, top_x, top_y + 26)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(4, 19, 21, 230))
    p.drawPath(reeds)
    p.restore()

    # vignette
    vignette = QRadialGradient(W * 0.48, H * 0.47, 930)
    vignette.setColorAt(0.0, rgba(0, 0, 0, 0))
    vignette.setColorAt(0.62, rgba(0, 0, 0, 12))
    vignette.setColorAt(1.0, rgba(0, 0, 0, 135))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(vignette)
    p.drawRect(QRectF(0, 0, W, H))
    p.restore()


def draw_taskbar_icon(p: QPainter, kind: str, cx: float, cy: float, pet_pixmap: QPixmap) -> None:
    p.save()
    if kind == "start":
        colors = [QColor("#7BC8FF"), QColor("#6AB9FF"), QColor("#5FB0FA"), QColor("#4C9DEB")]
        size, gap = 8.1, 1.9
        origin_x, origin_y = cx - (2 * size + gap) / 2, cy - (2 * size + gap) / 2
        p.setPen(Qt.PenStyle.NoPen)
        for index, color in enumerate(colors):
            p.setBrush(color)
            p.drawRoundedRect(QRectF(origin_x + (index % 2) * (size + gap), origin_y + (index // 2) * (size + gap), size, size), 1.4, 1.4)
    elif kind == "search":
        p.setPen(QPen(rgba(230, 247, 240, 235), 1.9))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(cx - 2, cy - 2), 6.2, 6.2)
        p.drawLine(QPointF(cx + 2.8, cy + 2.8), QPointF(cx + 8.7, cy + 8.7))
    elif kind == "folder":
        path = QPainterPath()
        path.moveTo(cx - 11, cy - 7)
        path.lineTo(cx - 3, cy - 7)
        path.lineTo(cx, cy - 4)
        path.lineTo(cx + 11, cy - 4)
        path.quadTo(cx + 12.5, cy - 3.5, cx + 12.5, cy - 2)
        path.lineTo(cx + 11, cy + 8)
        path.quadTo(cx + 10.5, cy + 10, cx + 8, cy + 10)
        path.lineTo(cx - 9, cy + 10)
        path.quadTo(cx - 11, cy + 10, cx - 11.5, cy + 8)
        path.lineTo(cx - 12.5, cy - 4)
        path.quadTo(cx - 12.5, cy - 7, cx - 11, cy - 7)
        grad = QLinearGradient(0, cy - 8, 0, cy + 10)
        grad.setColorAt(0.0, QColor("#FFE29A"))
        grad.setColorAt(1.0, QColor("#D59B38"))
        p.setPen(QPen(rgba(255, 244, 190, 120), 0.8))
        p.setBrush(grad)
        p.drawPath(path)
        p.setPen(QPen(rgba(133, 88, 22, 110), 0.9))
        p.drawLine(QPointF(cx - 11, cy - 3.5), QPointF(cx + 11.5, cy - 3.5))
    elif kind == "browser":
        grad = QRadialGradient(cx - 4, cy - 5, 16)
        grad.setColorAt(0.0, QColor("#6DE6D0"))
        grad.setColorAt(0.42, QColor("#2E9EF1"))
        grad.setColorAt(1.0, QColor("#1A4EAA"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawEllipse(QPointF(cx, cy), 11.4, 11.4)
        p.setPen(QPen(rgba(235, 255, 250, 230), 2.2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(cx - 7.4, cy - 8.0, 15.0, 15.0), 200 * 16, 205 * 16)
        p.setPen(QPen(rgba(172, 248, 231, 155), 1.2))
        p.drawArc(QRectF(cx - 2.2, cy - 2.4, 5.2, 5.2), 150 * 16, 220 * 16)
    elif kind == "notes":
        p.setPen(QPen(rgba(255, 250, 229, 150), 1.0))
        p.setBrush(rgba(250, 239, 200, 240))
        p.drawRoundedRect(QRectF(cx - 9.5, cy - 11, 19, 22), 3.2, 3.2)
        p.setPen(QPen(rgba(119, 92, 45, 130), 1.1))
        for i in range(3):
            p.drawLine(QPointF(cx - 5, cy - 4 + i * 4.3), QPointF(cx + 5, cy - 4 + i * 4.3))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(rgba(142, 227, 194, 235))
        p.drawRoundedRect(QRectF(cx + 3.4, cy - 11.5, 4.8, 7.2), 1.2, 1.2)
    elif kind == "pet":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(rgba(255, 255, 255, 18))
        p.drawRoundedRect(QRectF(cx - 20, cy - 18, 40, 34), 8, 8)
        p.drawPixmap(QRectF(cx - 15, cy - 16, 30, 30), pet_pixmap, QRectF(pet_pixmap.rect()))
    p.restore()


def draw_taskbar(p: QPainter, pet_pixmap: QPixmap, clock_text: str = "23:14") -> None:
    p.save()
    bar = QLinearGradient(0, TASKBAR_Y, 0, H)
    bar.setColorAt(0.0, rgba(5, 21, 24, 218))
    bar.setColorAt(1.0, rgba(2, 13, 16, 242))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(bar)
    p.drawRect(QRectF(0, TASKBAR_Y, W, H - TASKBAR_Y))
    p.setPen(QPen(rgba(155, 224, 207, 26), 0.8))
    p.drawLine(QPointF(0, TASKBAR_Y + 0.5), QPointF(W, TASKBAR_Y + 0.5))

    # weather
    p.setPen(QPen(Qt.PenStyle.NoPen))
    p.setBrush(rgba(244, 211, 122, 220))
    p.drawEllipse(QPointF(30, 878), 5.2, 5.2)
    p.setBrush(rgba(240, 248, 242, 225))
    p.drawEllipse(QPointF(32, 882), 6.0, 4.0)
    p.setFont(ui_font(10))
    p.setPen(rgba(224, 241, 233, 220))
    p.drawText(QPointF(46, 882), "18°C  多云")

    # centre app buttons
    centers = [600, 648, 696, 744, 792, 840]
    kinds = ["start", "search", "folder", "browser", "notes", "pet"]
    for cx, kind in zip(centers, kinds):
        draw_taskbar_icon(p, kind, cx, 878, pet_pixmap)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(rgba(156, 234, 212, 235))
    p.drawRoundedRect(QRectF(792 - 7, 892.5, 14, 2.6), 1.3, 1.3)

    # system tray
    tray_pen = QPen(rgba(223, 242, 234, 205), 1.5)
    tray_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(tray_pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    # wifi arcs
    for radius in (3.6, 6.6, 9.6):
        p.drawArc(QRectF(1234 - radius, 880 - radius, radius * 2, radius * 2), 52 * 16, 76 * 16)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(rgba(223, 242, 234, 210))
    p.drawEllipse(QPointF(1234, 881), 1.2, 1.2)
    # volume
    p.setPen(tray_pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawLine(QPointF(1261, 874), QPointF(1264, 874))
    p.drawLine(QPointF(1261, 882), QPointF(1264, 882))
    p.drawLine(QPointF(1261, 874), QPointF(1261, 882))
    p.drawLine(QPointF(1264, 874), QPointF(1267, 871))
    p.drawLine(QPointF(1264, 882), QPointF(1267, 885))
    p.drawLine(QPointF(1267, 871), QPointF(1267, 885))
    # battery
    p.setPen(QPen(rgba(223, 242, 234, 205), 1.3))
    p.drawRoundedRect(QRectF(1293, 873.5, 19, 9), 2, 2)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(rgba(223, 242, 234, 205))
    p.drawRect(QRectF(1313, 876.5, 2.6, 3.5))
    p.drawRoundedRect(QRectF(1295.7, 876.2, 13, 3.6), 1, 1)
    # separator and clock
    p.setPen(QPen(rgba(255, 255, 255, 24), 0.8))
    p.drawLine(QPointF(1340, 867), QPointF(1340, 891))
    p.setPen(rgba(238, 248, 243, 235))
    p.setFont(ui_font(10.5, QFont.Weight.DemiBold))
    p.drawText(QRectF(1352, 859, 66, 22), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, clock_text)
    p.setFont(ui_font(9))
    p.setPen(rgba(190, 214, 207, 210))
    p.drawText(QRectF(1344, 877, 74, 18), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "2026/12/14")

    p.restore()


def render_widget(p: QPainter, widget, x: float, y: float) -> None:
    p.save()
    p.translate(x, y)
    widget.render(p, QPoint(0, 0))
    p.restore()


class PixmapOverlay:
    """Places a grabbed dialog pixmap on the staged desktop scene.

    QDialog.render() does not reliably paint its children into a scaled
    painter, while grab() captures the real polished dialog (with its shadow
    and native QTimeEdit).  This tiny adapter lets that pixmap use the same
    layout path as the other widgets.
    """

    def __init__(self, pixmap: QPixmap, width: int, height: int) -> None:
        self.pixmap = pixmap
        self.width = width
        self.height = height

    def render(self, p: QPainter, _offset: QPoint) -> None:
        p.drawPixmap(QRectF(0, 0, self.width, self.height), self.pixmap,
                     QRectF(self.pixmap.rect()))


def render_scene(name: str, widgets: list[tuple[object, float, float]], pet_pixmap: QPixmap,
                 clock_text: str = "23:14") -> None:
    image = QImage(W * S, H * S, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor("#07171D"))
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    p.scale(S, S)
    draw_wallpaper(p)
    draw_taskbar(p, pet_pixmap, clock_text)
    for widget, x, y in widgets:
        render_widget(p, widget, x, y)
    p.end()

    raw = RAW / f"{name}_raw.png"
    image.save(str(raw))
    final_size = (int(W * FINAL_SCALE), int(H * FINAL_SCALE))
    im = Image.open(raw).convert("RGB").resize(final_size, Image.Resampling.LANCZOS)
    im.save(OUT / f"{name}.png", optimize=True)
    print("saved", OUT / f"{name}.png", im.size)


def main() -> None:
    app = QApplication([])
    app.setFont(ui_font(12))
    pet_pixmap = QPixmap(str(ROOT / "assets" / "firefly_icon_512.png"))
    if pet_pixmap.isNull():
        pet_pixmap = QPixmap(str(ROOT / "assets" / "firefly.ico"))

    # ---- scene 1: quiet desktop companion --------------------------------
    pet1 = PetWindow()
    apply_demo_pose(pet1, "idle", freeze_at=0.42)
    bubble = BubbleWindow()
    greeting = "开拓者，今天也一起去看萤火虫吧。我会一直在这里，陪你慢慢走。"
    bubble.prepare_demo(greeting)
    pet_x, pet_y = 1140, 600
    bubble_x = pet_x + PET_W // 2 - bubble.width() // 2
    bubble_y = pet_y + SPRITE_Y - 3 + 1 - bubble.height()
    dock = DockWindow()
    dock_x = pet_x + (PET_W - dock.width()) // 2
    dock_y = pet_y + DOCK_Y_OFFSET

    render_scene(
        "01_桌面陪伴",
        [
            (bubble, bubble_x, bubble_y),
            (pet1, pet_x, pet_y),
            (dock, dock_x, dock_y),
        ],
        pet_pixmap,
    )

    # ---- scene 2: interaction panel + focus mode --------------------------
    pet2 = PetWindow()
    apply_demo_pose(pet2, "cheer", focus_remaining=24 * 60 + 53, hearts=7, freeze_at=0.68)
    panel = ActionPanel()
    panel.set_state(76, True, 24 * 60 + 53, False, True, 22, 30)
    panel._hovered = "pat"
    scene2_pet_x, scene2_pet_y = 1140, 600
    panel_x = scene2_pet_x - panel.width() - 16
    panel_y = 400

    render_scene(
        "02_互动面板",
        [
            (panel, panel_x, panel_y),
            (pet2, scene2_pet_x, scene2_pet_y),
        ],
        pet_pixmap,
    )

    # ---- scene 3: bedtime schedule and goodnight ritual ----------------
    pet3 = PetWindow()
    apply_demo_pose(pet3, "sleepy", freeze_at=0.55)
    random.seed(731)
    pet3.spawn_particles("star", 8, pre_age=0.34)
    pet3.update()
    goodnight = "22:30 啦。把今天的事交给星星吧。晚安，开拓者，做个好梦。"
    bubble3 = BubbleWindow()
    bubble3.prepare_demo(goodnight)
    pet3_x, pet3_y = 1180, 600
    bubble3_x = pet3_x + PET_W // 2 - bubble3.width() // 2
    bubble3_y = pet3_y + SPRITE_Y - 3 + 1 - bubble3.height()
    dialog = BedtimeDialog(True, 22, 30)
    dialog.status_label.setText("● 已开启 · 下一次：今晚 22:30 自动进入睡眠")
    dialog.show()
    app.processEvents()
    dialog_overlay = PixmapOverlay(dialog.grab(), dialog.width(), dialog.height())
    dialog_x, dialog_y = 700, 250

    render_scene(
        "03_睡前约定",
        [
            (dialog_overlay, dialog_x, dialog_y),
            (bubble3, bubble3_x, bubble3_y),
            (pet3, pet3_x, pet3_y),
        ],
        pet_pixmap,
        clock_text="22:10",
    )
    dialog.close()
    app.quit()


if __name__ == "__main__":
    main()
