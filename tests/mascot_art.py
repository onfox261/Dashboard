"""Render the spider in isolation: verify its bounds, animation and preview."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QImage, QPainter

from ui.mascot import draw_spider


STATES = ("idle", "walk", "climb", "sleep", "alert")
LABELS = ("Repouso", "Caminhada", "Subida", "Sono", "Alerta")
SIZE = 128
SCALE = 2
# Companion draws with scale 1.4 and a 32 px margin around the center.
MAX_EXTENT = 32 / 1.4


def render(phase, state):
    frame = QImage(SIZE, SIZE, QImage.Format.Format_RGBA8888)
    frame.fill(Qt.GlobalColor.transparent)
    with QPainter(frame) as p:
        p.translate(SIZE / 2, SIZE / 2)
        p.scale(SCALE, SCALE)
        draw_spider(p, phase, state)
    return frame


def check_frame(frame, state, phase):
    data = bytes(frame.constBits())
    stride = frame.bytesPerLine()
    visible = []
    for y in range(frame.height()):
        for x in range(frame.width()):
            if data[y * stride + 4 * x + 3] > 8:
                visible.append((x, y))
    assert len(visible) >= 60, (state, phase, "missing/empty spider")
    # A pixel's center, rather than its outer edge, is compared to the margin.
    reach = max(max(abs(x + .5 - SIZE / 2), abs(y + .5 - SIZE / 2))
                for x, y in visible) / SCALE
    assert reach <= MAX_EXTENT, (state, phase, "clipped by widget", reach)
    return data, reach


def preview(path):
    w, h = 790, 430
    card_w, card_h = 150, 116
    image = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor("#0b0c13"))
    with QPainter(image) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QColor("#d5d9e8"))
        p.setFont(QFont("Segoe UI", 12))
        p.drawText(14, 24, "PC Dashboard | Mascote - 3x")
        for i, (state, label) in enumerate(zip(STATES, LABELS)):
            x = 10 + i * 155
            p.setPen(QColor("#c7cbd9"))
            p.setFont(QFont("Segoe UI", 10))
            p.drawText(QRectF(x, 35, card_w, 24), Qt.AlignmentFlag.AlignCenter, label)
            for j, t in enumerate((0.35, 0.95, 1.55)):
                y = 62 + j * 121
                p.setPen(QColor("#2d2f40"))
                p.setBrush(QColor("#111421"))
                p.drawRoundedRect(QRectF(x, y, card_w, card_h), 10, 10)
                p.save()
                p.translate(x + card_w / 2, y + card_h / 2)
                p.scale(3, 3)
                draw_spider(p, t, state)
                p.restore()
    path.parent.mkdir(parents=True, exist_ok=True)
    assert image.save(str(path)), path


def main():
    app = QGuiApplication.instance() or QGuiApplication([])
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/segoeui.ttf")
    reach = 0.0
    signatures = {}
    for state in STATES:
        frames = set()
        for i in range(32):
            phase = i / 17
            data, extent = check_frame(render(phase, state), state, phase)
            reach = max(reach, extent)
            frames.add(data)
        signatures[state] = frames
        if state != "sleep":
            assert len(frames) >= 3, (state, "animation is frozen")
        print(f"PASS {state}: {len(frames)} distinct frames")
    for i, state in enumerate(STATES):
        for other in STATES[i + 1:]:
            assert signatures[state] != signatures[other], (state, other, "identical states")
    path = Path("logs/mascot-preview.png")
    preview(path)
    print(f"PASS mascot bounds: {reach:.2f}px; preview: {path}")


if __name__ == "__main__":
    main()
