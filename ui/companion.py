from math import sin, pi
from time import monotonic

from PySide6.QtCore import Qt, QPoint, QTimer
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

from ui.mascot import draw_spider
from ui.appearance import theme_name


class Companion(QWidget):
    """Use the panel's existing motion clock and repaint only the silk and spider."""
    def __init__(self, panel):
        super().__init__(panel)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.panel = panel
        self.phase = self.until = self.drop = 0
        self.last = monotonic()
        self.state = "idle"
        self.frame_timer = QTimer(self)
        self.frame_timer.setInterval(33)
        self.frame_timer.timeout.connect(self.tick)
        self.hide()

    def hideEvent(self, event):
        self.frame_timer.stop()
        super().hideEvent(event)

    def alert(self):
        if self.isVisible() and not self.panel.dnd:
            self.until = monotonic() + 4
            self.tick()

    def tick(self):
        panel = self.panel
        now = monotonic()
        dt = min(.15, now - self.last)
        self.last = now
        cfg = panel.backdrop_settings
        if (theme_name(cfg) != "spider" or not cfg["extra_motion"]
                or not cfg["spider_mascot"] or not panel.isVisible() or panel.isMinimized()):
            self.frame_timer.stop()
            self.hide()
            self.until = 0
            return
        if panel.dnd:
            self.until = 0
        self.state = "sleep" if panel.dnd else "alert" if now < self.until else "idle"
        card = panel.music_card
        if self.state != "idle" and panel.cards[5].isVisible():
            card = panel.cards[5]
        if not card.isVisible():
            card = panel.time_card
        origin = card.mapTo(panel, QPoint())
        self.drop = 0
        if self.state == "idle":
            self.phase = (self.phase + dt) % 32
            t = self.phase
            y = origin.y() + card.height() + 5
            u = min(1, max(0, (t-2)/11)) - min(1, max(0, (t-19)/11))
            x = origin.x() + u*u*(3-2*u)*card.width()
            if 2 < t < 13 or 19 < t < 30:
                self.state = "walk"
                y += sin(now*11)*1.5
            elif 13 <= t <= 19:
                self.state = "climb"
                x += 5
                self.drop = round(max(0, min(95, panel.height()-y-30))*sin(pi*(t-13)/6)**2)
        else:
            x = origin.x() + card.width()*.68
            y = origin.y() + 5
            self.drop = 24
        margin = 32
        x = max(margin, min(panel.width()-margin, round(x)))
        y = max(margin, min(panel.height()-self.drop-margin, round(y)))
        self.setGeometry(x-margin, y-margin, 2*margin, self.drop+2*margin)
        if self.isHidden():
            self.show()
            self.raise_()
        if not self.frame_timer.isActive():
            self.frame_timer.start()
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            if self.drop:
                p.setPen(QColor(205,228,255,170))
                p.drawLine(32,32,32,32+self.drop)
            p.translate(32, 32+self.drop)
            p.scale(1.4, 1.4)
            if self.state == "walk":
                p.rotate(90 if self.phase < 13 else -90)
            draw_spider(p, monotonic(), self.state)
