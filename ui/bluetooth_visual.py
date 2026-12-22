"""Compact native Bluetooth dashboard: real device count, state and battery."""
from math import sin
from PySide6.QtCore import Qt,QRectF,QPointF
from PySide6.QtGui import QPainter,QPen,QColor,QFont,QPainterPath,QLinearGradient
from PySide6.QtWidgets import QWidget,QLabel,QFrame,QHBoxLayout,QSizePolicy

BLUE="#90bbff";DIM="#7d879a"
def device_kind(name):
    value=name.casefold()
    if any(k in value for k in ("mouse","trackpad")):return "mouse"
    if any(k in value for k in ("controller","gamepad","controle","dualsense","dualshock","joystick","xbox")):return "gamepad"
    if any(k in value for k in ("headset","headphone","fone","buds","airpods","jbl","speaker","audio")):return "audio"
    if any(k in value for k in ("keyboard","teclado")):return "keyboard"
    if any(k in value for k in ("phone","iphone","galaxy","celular")):return "phone"
    return "bluetooth"
def line(p,x1,y1,x2,y2):p.drawLine(QPointF(x1,y1),QPointF(x2,y2))
def glyph(p,kind,x,y,size,color):
    p.save();p.translate(x,y);p.scale(size/24,size/24)
    p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QColor(color),1.65,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
    if kind=="mouse":
        p.drawRoundedRect(QRectF(6,2.8,12,18.4),6,6);line(p,6,10,18,10);line(p,12,4,12,10)
    elif kind=="gamepad":
        shape=QPainterPath(QPointF(7.2,7));shape.lineTo(16.8,7);shape.cubicTo(20,7,21.6,13.5,21,17);shape.cubicTo(20.4,19,18.1,18,15.8,15.8);shape.lineTo(8.2,15.8);shape.cubicTo(5.9,18,3.6,19,3,17);shape.cubicTo(2.4,13.5,4,7,7.2,7);p.drawPath(shape)
        line(p,6,11.5,10,11.5);line(p,8,9.5,8,13.5);p.drawEllipse(QPointF(16,11.5),.8,.8);p.drawEllipse(QPointF(18.5,13),.8,.8)
    elif kind=="audio":
        p.drawArc(QRectF(4,3,16,17),0,180*16)
        p.drawRoundedRect(QRectF(3,12,5,7),2,2);p.drawRoundedRect(QRectF(16,12,5,7),2,2)
    elif kind=="keyboard":
        p.drawRoundedRect(QRectF(2,6,20,12),2,2)
        for j in (9,12):
            for i in (5,9,13,17):line(p,i,j,i+1,j)
        line(p,8,15,16,15)
    elif kind=="phone":
        p.drawRoundedRect(QRectF(6,2,12,20),2,2);line(p,10,18,14,18)
    elif kind=="camera":
        p.drawRoundedRect(QRectF(3,6,18,13),3,3);p.drawEllipse(QPointF(12,12.5),4,4);line(p,7,4,10,4)
    elif kind=="storage":
        p.drawRoundedRect(QRectF(4,4,16,16),3,3);line(p,7,15,17,15);p.drawEllipse(QPointF(16,17.5),.6,.6)
    elif kind=="usb":
        line(p,12,20,12,4);line(p,12,4,9,7);line(p,12,4,15,7)
        line(p,12,15,6,10);line(p,12,12,18,8)
        p.drawEllipse(QPointF(6,10),1.5,1.5);p.drawRect(QRectF(16.5,6.5,3,3))
    else:
        line(p,12,2.5,12,21.5);line(p,12,2.5,17,7.5);line(p,17,7.5,6,17.5)
        line(p,6,6.5,17,16.5);line(p,17,16.5,12,21.5)
    p.restore()

class BluetoothSummary(QWidget):
    """Compact status strip replaces the old decorative orbit."""
    def __init__(self):
        super().__init__();self.setFixedHeight(47)
        self.connected=None;self.paired=0;self.accent=BLUE;self.phase=0.;self.theme="black"
        self.setAccessibleName("Resumo dos dispositivos conectados")
    def set_devices(self,connected,paired):
        self.connected=connected;self.paired=paired
        self.setToolTip(f"{connected} conectados de {paired} detectados" if connected is not None else "Aguardando dados de dispositivos");self.update()
    def frame(self,phase):
        self.phase=phase
        if self.isVisible() and self.connected:self.update()
    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w=self.width()
        color=QColor("#92caff" if self.theme=="spider" else "#acafff")
        font=QFont("Segoe UI")
        font.setPixelSize(13)
        font.setWeight(QFont.Weight.DemiBold)
        p.setFont(font)
        p.setPen(QColor("#d0daea"))
        if self.connected is None:
            p.drawText(self.rect(),Qt.AlignmentFlag.AlignVCenter,"Verificando dispositivos…")
            p.end()
            return
        center=QPointF(9,14)
        glow=QColor(color)
        glow.setAlpha(round(37+15*sin(self.phase*2.5)))
        p.setPen(Qt.PenStyle.NoPen)
        if self.connected:
            p.setBrush(glow)
            p.drawEllipse(center,8,8)
        p.setBrush(color if self.connected else QColor(DIM))
        p.drawEllipse(center,4,4)
        word="conectado" if self.connected==1 else "conectados"
        label=f"{self.connected} {word}"
        p.setPen(QColor("#edf3ff"))
        p.drawText(QRectF(24,0,w-24,28),Qt.AlignmentFlag.AlignVCenter,label)
        right="no total" if w>=208 else "total"
        p.setPen(QColor("#b5bfd3"))
        if w>162:
            p.drawText(QRectF(0,0,w-1,28),Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,f"{self.paired} {right}")
        # A segment for each known device. Large inventories use one proportional bar.
        n=self.paired if 0<self.paired<=min(16,w//12) else 1
        step=(w+4)/n
        p.setPen(Qt.PenStyle.NoPen)
        g=QLinearGradient(0,0,w,0)
        g.setColorAt(0,color)
        g.setColorAt(1,QColor("#739be8"))
        for i in range(n):
            rect=QRectF(i*step,33,step-4,4)
            p.setBrush(QColor(147,165,193,48))
            p.drawRoundedRect(rect,2,2)
            if i<self.connected:
                if n==1 and self.paired>1:rect.setWidth(w*self.connected/self.paired)
                p.setBrush(g)
                p.drawRoundedRect(rect,2,2)
        p.end()

class Battery(QWidget):
    def __init__(self,level):
        super().__init__()
        self.level=level
        self.setFixedSize(68,26)
        self.setToolTip(f"Bateria informada pelo dispositivo — {level}%")
        self.setAccessibleName(f"Bateria {level}%")

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c=QColor("#fda18c" if self.level<=15 else "#ffce80" if self.level<=30 else "#8edcc8")
        p.setPen(QPen(c,1.3))
        p.drawRoundedRect(QRectF(42,7.5,21,11),3,3)
        line(p,65.5,11,65.5,15)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        if self.level:
            p.drawRoundedRect(QRectF(44.5,10,16*self.level/100,6),1.3,1.3)
        font=QFont("Segoe UI")
        font.setPixelSize(13)
        font.setWeight(QFont.Weight.DemiBold)
        p.setFont(font)
        p.setPen(c)
        p.drawText(QRectF(0,0,37,26),Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,f"{self.level}%")
        p.end()

class DeviceIcon(QWidget):
    def __init__(self,kind,connected):
        super().__init__();self.kind=kind;self.connected=connected;self.setFixedSize(30,30)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(111,163,239,54) if self.connected else QColor(120,132,156,30),1))
        p.setBrush(QColor(69,112,181,45) if self.connected else QColor(90,99,116,22))
        p.drawRoundedRect(QRectF(.5,.5,29,29),8,8);glyph(p,self.kind,5,5,20,BLUE if self.connected else DIM);p.end()

class DeviceName(QLabel):
    def __init__(self,name):
        super().__init__();self.setTextFormat(Qt.TextFormat.PlainText);self.full_name=name;self.setAccessibleName(name);self.setToolTip(name)
        self.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        self.setStyleSheet("font-size:14px;font-weight:600;color:#e6edf9");self.setText(name)
    def resizeEvent(self,event):
        self.setText(self.fontMetrics().elidedText(self.full_name,Qt.TextElideMode.ElideRight,max(1,self.width())))
        super().resizeEvent(event)

class BluetoothDeviceRow(QFrame):
    def __init__(self,device):
        super().__init__();name=str(device["name"]);active=bool(device["connected"]);battery=device.get("battery")
        self.setObjectName("btDevice");self.setFixedHeight(37)
        if active:self.setProperty("connected",True)
        self.setStyleSheet("QFrame#btDevice{background:rgba(15,20,32,92);border:1px solid rgba(125,151,191,18);border-radius:10px}QFrame#btDevice[connected=true]{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 rgba(54,86,133,78),stop:1 rgba(17,30,53,122));border:1px solid rgba(118,170,240,47)}")
        row=QHBoxLayout(self);row.setContentsMargins(4,2,10,2);row.setSpacing(9)
        kind=device.get("kind") or device_kind(name)
        transport=device.get("transport","Bluetooth")
        if kind=="bluetooth" and transport=="USB":kind="usb"
        row.addWidget(DeviceIcon(kind,active))
        title=DeviceName(name)
        if not active:title.setStyleSheet("font-size:14px;font-weight:500;color:#bdc7d8")
        row.addWidget(title,1)
        state=transport if active else "Pareado"
        if isinstance(battery,(int,float)) and 0<=battery<=100:
            row.addWidget(Battery(round(battery)))
        else:
            badge=QLabel(state)
            badge.setStyleSheet("font-size:12px;font-weight:500;color:"+("#abd1ff" if active else "#9da9bf"))
            row.addWidget(badge)
        status=name+" — "+state+(f" — bateria {battery}%" if battery is not None else "")
        self.setToolTip(status)
        self.setAccessibleName(status)
        title.setToolTip(status)
