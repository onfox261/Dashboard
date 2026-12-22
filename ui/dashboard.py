from ui.studio import MasterDial, Sleeve, Wave, AnimatedBackdrop, GlassCard, SeekBar, youtube_music_icon, whatsapp_icon, spotify_icon, neutral_music_icon
from ui.appearance import from_config
from ui.motion import BluetoothOrbit
from ui.bluetooth_visual import BluetoothDeviceRow
from math import sin,cos,pi
from time import monotonic
from ui.shortcuts import ShortcutDock
from modules import shortcuts, runtime
from modules import wa_tabs
"""Native Qt dashboard. All displayed values are live or explicitly unavailable."""
import asyncio
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QTimer, Signal, QSize, QPointF, QRectF
from PySide6.QtGui import QPixmap, QIcon, QPainter, QPen, QColor, QPolygonF, QPainterPath, QLinearGradient
from PySide6.QtWidgets import (QApplication, QWidget, QFrame, QLabel, QPushButton,
    QSlider,QProgressBar,QScrollArea,QVBoxLayout,QHBoxLayout,QGridLayout,QSizePolicy)

from modules import audio, music, bluetooth, devices, notifications, hardware, network

from modules.paths import state_root
ROOT=state_root()

def label(text="", style=None):
    w=QLabel(text)
    w.setTextFormat(Qt.TextFormat.PlainText)
    if style: w.setObjectName(style)
    return w

class Gauge(QProgressBar):
    def __init__(self,color,kind="cpu"):
        super().__init__()
        self.tint=QColor(color);self.valid=False;self.kind=kind
        self.motion=True;self.mode="instrument";self.shown=0.;self.phase=0.
        self.setRange(0,100)
        self.setTextVisible(False)
        self.setStyleSheet("min-height:56px;max-height:56px;background:transparent")
        self.setFixedSize(56,56)
    def set_metric(self,value):
        previous=self.valid
        self.valid=value is not None
        self.setValue(0 if value is None else round(value))
        if not previous or not self.motion or not self.valid:self.shown=float(self.value())
        self.update()
    def frame(self,phase):
        if not self.isVisible() or not self.valid:return
        self.phase=phase
        delta=self.value()-self.shown
        self.shown=float(self.value()) if abs(delta)<.3 else self.shown+delta*.24
        if abs(delta)>.01 or (self.mode=="instrument" and self.kind=="cpu" and self.value()>0):self.update()
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r=QRectF(6,6,44,44);v=self.shown if self.valid else 0.
        track=QColor(190,181,210,40)
        if self.mode=="instrument" and self.kind=="ram":
            # Memory cells use proportional fill, never pretend to report individual modules.
            p.setPen(Qt.PenStyle.NoPen)
            for i in range(16):
                a=i*2*pi/16-pi/2;center=QPointF(28+22*cos(a),28+22*sin(a))
                cell=QPolygonF([center+QPointF(3.6*cos(k*pi/3),3.6*sin(k*pi/3)) for k in range(6)])
                col=QColor(self.tint if i<round(v*16/100) else track)
                p.setBrush(col);p.drawPolygon(cell)
        elif self.mode=="instrument" and self.kind=="disk":
            for i in range(24):
                p.setPen(QPen(self.tint if i<round(v*24/100) else track,5,Qt.PenStyle.SolidLine,Qt.PenCapStyle.FlatCap))
                p.drawArc(r,(90-i*15)*16,-11*16)
        else:
            p.setPen(QPen(track,5,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap));p.drawEllipse(r)
            if self.valid and v>0:
                glow=QColor(self.tint);glow.setAlpha(45)
                p.setPen(QPen(glow,9,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
                p.drawArc(r,90*16,-round(v*57.6))
                p.setPen(QPen(self.tint,5,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap));p.drawArc(r,90*16,-round(v*57.6))
                if self.mode=="instrument" and self.kind=="cpu":
                    tint=QColor(self.tint);tint.setAlpha(125)
                    p.setPen(QPen(tint,1.4,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
                    angle=round((self.phase*(25+v*.4))%360)
                    for offset in (0,120,240):
                        p.drawArc(QRectF(11,11,34,34),(angle+offset)*16,25*16)
        f=QFont("Segoe UI");f.setPixelSize(13);f.setBold(True);p.setFont(f);p.setPen(QColor("#f1edf9"))
        p.drawText(QRectF(self.rect()),Qt.AlignmentFlag.AlignCenter,f"{self.value()}%" if self.valid else "-")
        p.end()

class Traffic(QWidget):
    def __init__(self,color):
        super().__init__()
        self.samples=[];self.mode="line";self.color=QColor(color)
        self.setMinimumHeight(36)
    def push(self,value):
        self.samples=(self.samples+[value])[-30:]
        self.update()
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        step=self.width()/30;peak=max([1]+self.samples)
        if self.mode=="line":
            w,h=self.width(),self.height()
            for y in (h*.25,h*.50,h*.75,h-2):
                p.setPen(QPen(QColor(185,174,211,23),1));p.drawLine(QPointF(0,y),QPointF(w,y))
            if self.samples:
                points=[QPointF((30-len(self.samples)+i)*w/29,h-3-(h-8)*v/peak) for i,v in enumerate(self.samples)]
                path=QPainterPath(points[0])
                for pos in points[1:]:path.lineTo(pos)
                area=QPainterPath(path);area.lineTo(points[-1].x(),h);area.lineTo(points[0].x(),h);area.closeSubpath()
                fill=QLinearGradient(0,0,0,h)
                tint=QColor(self.color);tint.setAlpha(75);fill.setColorAt(0,tint);tint.setAlpha(0);fill.setColorAt(1,tint)
                p.fillPath(area,fill)
                glow=QColor(self.color);glow.setAlpha(40)
                p.setPen(QPen(glow,6,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap));p.drawPath(path)
                p.setPen(QPen(self.color,1.7,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap));p.drawPath(path)
                p.setPen(Qt.PenStyle.NoPen);p.setBrush(self.color);p.drawEllipse(points[-1],2.6,2.6)
        else:
            p.setPen(Qt.PenStyle.NoPen)
            for i,val in enumerate([None]*(30-len(self.samples))+self.samples):
                height=4+(self.height()-5)*(val or 0)/peak
                p.setBrush(self.color if val else QColor("#343739"))
                p.drawRoundedRect(QRectF(i*step,self.height()-height,step-2,height),2,2)
        p.end()

def card(title):
    frame=GlassCard(); frame.setObjectName("card")
    v=QVBoxLayout(frame); v.setContentsMargins(18,15,18,15); v.setSpacing(8)
    index={"Desempenho":0,"Rede":1,"Música":2,"Mixer de áudio":3,"Dispositivos":4,"WhatsApp":5}[title]
    frame.setObjectName("card")
    frame.setProperty("music",index==2)
    header=QHBoxLayout()
    mark=label(list(map(chr,[0xE9D9,0xE968,0xE8D6,0xE9E9,0xE772,0xE8BD]))[index])
    mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
    mark.setFixedSize(32,32)
    color=["#bca0ff","#bca0ff","#ff999f","#bfaaff","#87baff","#bca0ff"][index]
    mark.setStyleSheet(f"font-family:Segoe MDL2 Assets;background:rgba(255,255,255,24);color:{color};font-size:18px;border-radius:10px")
    if index==2:
        mark.setStyleSheet("background:transparent;")
        mark.setPixmap(neutral_music_icon())
        mark.setAccessibleName("Música")
    elif index==5:
        mark.setStyleSheet("background:transparent;")
        mark.setPixmap(whatsapp_icon())
        mark.setAccessibleName("WhatsApp")
    frame.mark=mark;header.addWidget(mark);header.addSpacing(4);frame.heading=label(title,"section");header.addWidget(frame.heading);header.addStretch()
    v.addLayout(header)
    return frame,v

from PySide6.QtGui import QFont

GLYPHS={"Perfis de áudio":0xe8ab,"Minimizar para bandeja":0xe921,"Personalizar":0xe713,"Histórico":0xe9d9,"Silenciar microfone":0xe720,"Ativar microfone":0xec54,"Janela":0xe740,"Tela cheia":0xe740,"Restaurar janela":0xe73f,"Fechar":0xe711,
        "Anterior":0xe892,"Próxima":0xe893,"Reproduzir":0xe768,"Pausar":0xe769,
        "Mostrar mensagens":0xe7b3,"Ocultar mensagens":0xed1a,"Não perturbe":0xe708,
        "Reativar notificações":0xea8f,"Limpar painel":0xe74d,"Permitir":0xe72e,
        "WhatsApp Web":0xe8bd,"Ajustes":0xe713,"Gerenciar dispositivos":0xe713,
        "Configurações de rede":0xe713,"Dispositivos de saída":0xe767}

def action_icon(b,text):
    if b.accessibleName()==text:return
    central=text in ("Reproduzir","Pausar")
    side=text in ("Anterior","Próxima")
    size=54 if central else 44 if side else 36
    b.setFixedSize(size,size)
    b.setAccessibleName(text);b.setToolTip(text)
    if text=="WhatsApp Web":
        b.setIcon(QIcon(whatsapp_icon(24)));b.setIconSize(QSize(24,24));return
    pix=QPixmap(72,72);pix.fill(Qt.GlobalColor.transparent)
    painter=QPainter(pix)
    font=QFont("Segoe MDL2 Assets");font.setPixelSize(58)
    painter.setFont(font)
    painter.setPen(QColor("#ffffff" if central else "#d0adff" if text=="WhatsApp Web" else "#e4ebff"))
    painter.drawText(pix.rect(),Qt.AlignmentFlag.AlignCenter,chr(GLYPHS[text]))
    painter.end()
    b.setIcon(QIcon(pix));b.setIconSize(QSize(30,30) if central else QSize(24,24))

def button(text,fn,accent=False):
    b=QPushButton();b.setCursor(Qt.CursorShape.PointingHandCursor);b.clicked.connect(fn)
    if text:
        action_icon(b,text)
        b.setObjectName("playback" if accent else "skip" if text in ("Anterior","Próxima") else "tool")
    return b

def speaker_icon(muted):
    # Draw at 2x resolution for a sharp icon on both displays.
    pix=QPixmap(48,48)
    pix.fill(Qt.GlobalColor.transparent)
    painter=QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(2,2)
    color=QColor("#ff8892" if muted else "#dce8fb")
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(color)
    painter.drawPolygon(QPolygonF([QPointF(x,y) for x,y in
        [(3,9),(7,9),(12,5),(12,19),(7,15),(3,15)]]))
    pen=QPen(color,1.7,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    if muted:
        painter.drawLine(QPointF(15,9),QPointF(21,15))
        painter.drawLine(QPointF(21,9),QPointF(15,15))
    else:
        painter.drawArc(QRectF(9,7,10,10),-52*16,104*16)
        painter.drawArc(QRectF(6,3,17,18),-52*16,104*16)
    painter.end()
    pix.setDevicePixelRatio(2)
    return QIcon(pix)

def mute_button(fn):
    b=button("",fn)
    b.setObjectName("muteButton")
    b.setFixedSize(36,34)
    b.setIconSize(QSize(23,23))
    set_mute_icon(b,False)
    return b

def set_mute_icon(b,muted):
    if b.property("muted") != muted:
        b.setIcon(speaker_icon(muted))
        b.setProperty("muted",muted)
        text="Restaurar volume" if muted else "Silenciar"
        b.setToolTip(text)
        b.setAccessibleName(text)
        b.style().unpolish(b)
        b.style().polish(b)

def clear(layout):
    while layout.count():
        item=layout.takeAt(0)
        if item.widget(): item.widget().deleteLater()
        elif item.layout(): clear(item.layout())

def scroll_area():
    s=QScrollArea(); s.setWidgetResizable(True);s.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    w=QWidget(); v=QVBoxLayout(w);v.setContentsMargins(0,0,4,0);v.setSpacing(6)
    v.setAlignment(Qt.AlignmentFlag.AlignTop);s.setWidget(w)
    return s,v

def run_task(fn,*args):
    result=fn(*args)
    if asyncio.iscoroutine(result):
        async def bounded(): return await asyncio.wait_for(result,timeout=20)
        return asyncio.run(bounded())
    return result

class Events(QObject):
    result=Signal(str,object,object)

from ui.options import Options
class Dashboard(Options,AnimatedBackdrop):
    def __init__(self):
        super().__init__()
        self.setObjectName("vision");self.setWindowTitle("PC Dashboard 0.9.1")
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.pool=ThreadPoolExecutor(max_workers=5,thread_name_prefix="dashboard")
        self.audio_pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix="audio")
        self.events=Events();self.events.result.connect(self.update_result)
        self.pending=set();self.queued_audio={};self.timers=[];self.closing=False;self.last_audio=None;self.tray=None
        self.media_identity=None;self.media_id=None;self.media_data=None;self.cover_key=None;self.audio_rows={};self.private=True
        self.cover_generation=0
        self.cover_timer=QTimer(self)
        self.cover_timer.setSingleShot(True)
        self.cover_timer.timeout.connect(self.request_cover)
        self.cover_image=b""
        self.previous_image=b""
        self.cover_attempt=0
        self.tab_count=None;self.wa_count=None;self.wa_access=None;self.hidden_notifications=set();self.last_notifications=[];self.dnd=False
        self.permission_operation=None
        self.permission_timer=QTimer(self);self.permission_timer.setInterval(150)
        self.permission_timer.timeout.connect(self.check_notification_permission)
        try:self.config=json.loads((ROOT/"config.json").read_text(encoding="utf-8-sig"))
        except Exception:self.config={}
        self.config=runtime.normalize_layout(self.config)
        self.wa_mode=self.config.get("wa_visibility","sender" if self.config.get("notifications_private",True) else "full")
        self.private=self.wa_mode!="full"
        self.bridge=None
        self.chats=None
        self.dismissed_chats=set()
        try:
            from modules.bridge import Bridge
            self.bridge=Bridge()
        except (OSError,ValueError):pass
        self.bt_groups=None;self.usb_devices=None;self.device_errors=set()
        self.installed_shortcuts=shortcuts.discover()
        self.build()
        self.motion_timer=QTimer(self);self.motion_timer.setInterval(80);self.motion_timer.timeout.connect(self.motion_frame)
        from ui.companion import Companion
        self.mascot=Companion(self)
        self.motion_start=monotonic()
        self.apply_appearance(from_config(self.config))
        self.timer(runtime.refresh_ms(self.config,1200),self.poll_chats)
        self.tick()
        self.timer(1000,self.tick)
        for name,fn,ms in [("audio_mic",audio.microphone,3500),("hardware",hardware.snapshot,2000),("network",network.snapshot,1000),
                           ("audio",audio.snapshot,1200),("music",music.snapshot,650),
                           ]:
            self.timer(runtime.refresh_ms(self.config,ms),lambda n=name,f=fn:self.submit(n,f))
            self.submit(name,fn)
        self.timer(runtime.refresh_ms(self.config,12000),self.refresh_devices)
        self.refresh_devices()
        self.timer(runtime.refresh_ms(self.config,4000),lambda:self.submit("wa_tabs",wa_tabs.count) if self.chats is None else None);self.submit("wa_tabs",wa_tabs.count)
        self.timer(runtime.refresh_ms(self.config,1500),self.refresh_notifications);self.refresh_notifications()

    def sync_motion(self):
        if not hasattr(self,"motion_timer"):return
        if hasattr(self,"mascot"):self.mascot.tick()
        enabled=self.backdrop_settings.get("extra_motion",True)
        if enabled and self.isVisible() and not self.isMinimized():
            if not self.motion_timer.isActive():self.motion_timer.start()
        else:self.motion_timer.stop()
    def showEvent(self,event):
        super().showEvent(event);self.sync_motion()
        if hasattr(self,"wave") and self.art.on and self.wave.mode!="off" and not self.music_card.isHidden():self.wave.playing(True)
    def hideEvent(self,event):
        if hasattr(self,"wave"):self.wave.playing(False)
        if hasattr(self,"motion_timer"):self.motion_timer.stop()
        super().hideEvent(event)
    def motion_frame(self):
        if not self.isVisible() or self.isMinimized():self.sync_motion();return
        phase=monotonic()-self.motion_start
        for _,gauge in self.metrics.values():gauge.frame(phase)
        self.master.frame(phase)
        self.bt_orbit.frame(phase)

    def timer(self,ms,fn):
        timer=QTimer(self);timer.timeout.connect(fn);timer.start(ms);self.timers.append(timer)

    def submit(self,key,fn,*args):
        if self.closing or key in self.pending:return
        self.pending.add(key)
        pool=self.audio_pool if key.startswith("audio") else self.pool
        future=pool.submit(run_task,fn,*args)
        def done(f):
            if self.closing:return
            try:self.events.result.emit(key,f.result(),None)
            except Exception as e:self.events.result.emit(key,None,str(e))
        future.add_done_callback(done)

    def build(self):
        root=QVBoxLayout(self);root.setContentsMargins(18,14,18,14);root.setSpacing(12)
        head=QHBoxLayout()
        self.time_card=GlassCard();self.time_card.setObjectName("timeCard")
        self.time_card.setMinimumHeight(143)
        cal=QVBoxLayout(self.time_card);cal.setSpacing(1);cal.setContentsMargins(8,10,8,10)
        self.day=label("","weekday");self.clock=label("","clock");self.date=label("","calendar")
        for field in (self.day,self.clock,self.date):
            field.setAlignment(Qt.AlignmentFlag.AlignCenter);cal.addWidget(field)
        self.tools=GlassCard(radius=21);self.tools.setObjectName("toolbar")
        self.tools.setLayout(head);head.setContentsMargins(12,5,12,5);head.setSpacing(14)
        head.addStretch()
        self.mic_muted=None
        self.mic=button("Silenciar microfone",lambda:self.submit("audio_mic_set",audio.microphone,not self.mic_muted))
        self.mic.setEnabled(False);head.addWidget(self.mic)
        settings_button=button("Personalizar",self.customize)
        settings_button.setToolTip("Configurações • aparência, layout e sistema")
        settings_button.setAccessibleName("Configurações")
        head.addWidget(settings_button)
        self.tray_button=button("Minimizar para bandeja",self.hide_to_tray);self.tray_button.hide();head.addWidget(self.tray_button)
        self.full_button=button("Janela",self.toggle_fullscreen);head.addWidget(self.full_button);head.addWidget(button("Fechar",self.close))
        head.addStretch()
        grid=QGridLayout();grid.setSpacing(13)
        grid.setColumnStretch(0,3);grid.setColumnStretch(1,7);grid.setColumnStretch(2, 4)
        grid.setRowStretch(0,5);grid.setRowStretch(1,6)
        f,v=card("Desempenho");self.metrics={}
        metrics=QHBoxLayout();metrics.setSpacing(1)
        for key,title,color in [("cpu","CPU","#29caff"),("ram","RAM","#9788ff"),("disk","Disco","#ca80ff"),("gpu","GPU","#ffbf69")]:
            row=QVBoxLayout();row.setSpacing(4)
            bar=Gauge(color,key);val=label("—","smallValue")
            val.hide();val.setParent(f)
            for widget in (bar,label(title,"muted")):row.addWidget(widget,0,Qt.AlignmentFlag.AlignHCenter)
            metrics.addLayout(row)
            self.metrics[key]=(val,bar)
        v.addLayout(metrics)
        self.metrics["gpu"][1].setToolTip("Uso do mecanismo mais ocupado da GPU")
        v.itemAt(0).layout().addWidget(button("Histórico",self.show_history))
        self.temperature=label("","muted");self.temperature.hide()
        self.uptime=label("—","muted");line=QHBoxLayout();line.addWidget(self.temperature);line.addStretch();line.addWidget(self.uptime);v.addLayout(line)
        v.addStretch()
        grid.addWidget(f,0,0)
        f,v=card("Rede")
        self.adapter=None
        self.connection=label("Detectando conexão","muted");v.addWidget(self.connection)
        self.net_series=[]
        for title,color in [("↓  Download","#bd9cff"),("↑  Upload","#ffc86b")]:
            v.addSpacing(5)
            r=QHBoxLayout();r.addWidget(label(title,"muted"));r.addStretch()
            number=label("—");number.setStyleSheet(f"color:{color};font-size:19px;font-weight:600")
            r.addWidget(number);v.addLayout(r)
            chart=Traffic(color);v.addWidget(chart,1);self.net_series.append((number,chart))
        v.addWidget(label("Últimos 30 s   ·   tráfego local","muted"))
        v.itemAt(0).layout().addWidget(button("Configurações de rede",lambda:os.startfile("ms-settings:network-status")))
        grid.addWidget(f,1,0)
        f,v=card("Música");self.music_card=f
        media=QHBoxLayout();self.art=Sleeve(chr(0xE8D6));self.art.setFixedSize(192,192)
        self.art.setStyleSheet("background:transparent;border:0;")
        self.art.activated.connect(lambda:self.media_control("toggle"))
        media.addWidget(self.art);media.setSpacing(18)
        details=QVBoxLayout();self.song=label("Nenhuma música detectada","metric");self.song.setWordWrap(True)
        self.artist=label("Abra o Spotify ou YouTube Music","muted");self.artist.setWordWrap(True)
        details.addWidget(self.song);details.addWidget(self.artist)
        details.setSpacing(4)
        self.wave=Wave();self.wave.setFixedHeight(44)
        self.wave.levels_changed.connect(self.art.set_levels)
        details.addWidget(self.wave)
        self.progress=SeekBar();self.progress.seek.connect(self.media_seek);details.addWidget(self.progress)
        self.progress.setObjectName("track");self.duration=label("—   /   —","muted");details.addWidget(self.duration)
        dock=QFrame();dock.setObjectName("dock");dock.setFixedSize(210,64)
        controls=QHBoxLayout(dock);controls.setContentsMargins(5,5,5,5);controls.setSpacing(12);controls.addStretch();self.media_buttons=[]
        for caption,action in [("Anterior","previous"),("Reproduzir","toggle"),("Próxima","next")]:
            b=button(caption,lambda _,a=action:self.media_control(a),action=="toggle");b.setEnabled(False)
            self.media_buttons.append(b);controls.addWidget(b)
        controls.addStretch();details.addWidget(dock,0,Qt.AlignmentFlag.AlignHCenter);media.addLayout(details,1);v.addLayout(media)
        self.media_status=label("Aguardando sessão de mídia","muted");self.media_status.setWordWrap(True);details.addWidget(self.media_status);self.media_status.hide()
        grid.addWidget(f,0,1)
        f,v=card("Mixer de áudio")
        self.output=label("Saída padrão: —","muted");self.output.setWordWrap(True);v.addWidget(self.output)
        mixer=QHBoxLayout();mixer.setSpacing(15)
        row=QVBoxLayout();row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.master=MasterDial();self.master.setRange(0,100);self.master.setEnabled(False)
        self.master.sliderReleased.connect(lambda:self.audio_control("master","volume",self.master.value()));self.master.actionTriggered.connect(lambda _:QTimer.singleShot(0,lambda:self.audio_control("master","volume",self.master.value()) if not self.master.isSliderDown() else None))
        row.addWidget(self.master);self.master_val=label("—");self.master_val.hide()
        self.master_mute=mute_button(lambda:self.audio_control("master","mute",not self.master_muted))
        self.master_muted=False;self.master_mute.setEnabled(False);mainline=QHBoxLayout();mainline.addStretch();mainline.addWidget(label("Geral","muted"));mainline.addWidget(self.master_mute);mainline.addStretch()
        row.addLayout(mainline);mixer.addLayout(row)
        self.master.valueChanged.connect(lambda n:self.master_val.setText(f"{n}%"))
        self.audio_status=label("Buscando sessões de áudio...","muted");self.audio_status.setWordWrap(True);v.addWidget(self.audio_status)
        s=QScrollArea();s.setWidgetResizable(True);s.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        channels=QWidget();self.audio_list=QHBoxLayout(channels);self.audio_list.setContentsMargins(0,0,0,0)
        self.audio_list.setSpacing(5);s.setWidget(channels);mixer.addWidget(s,1);v.addLayout(mixer,1)
        self.out_button=button("Dispositivos de saída",lambda:self.submit("audio_outputs",audio.outputs))
        self.profile_button=button("Perfis de áudio",self.show_profiles)
        v.itemAt(0).layout().addWidget(self.profile_button)
        v.itemAt(0).layout().addWidget(self.out_button)
        grid.addWidget(f,1,1)
        f,v=card("Dispositivos");self.bt_status=label("Buscando dispositivos...","muted");self.bt_status.setWordWrap(True);v.addWidget(self.bt_status)
        self.bt_orbit=BluetoothOrbit();v.addWidget(self.bt_orbit)
        self.bt_status.hide();self.bt_snapshot=None
        s,self.bt_list=scroll_area();self.bt_list.setSpacing(3);v.addWidget(s,1)
        v.itemAt(0).layout().addWidget(button("Gerenciar dispositivos",lambda:os.startfile("ms-settings:connecteddevices")))
        grid.addWidget(f,0,2)
        f,v=card("WhatsApp")
        self.notif_status=label("Verificando acesso...","muted");self.notif_status.setWordWrap(True);v.addWidget(self.notif_status)
        s,self.notif_list=scroll_area();v.addWidget(s,1)
        controls=QHBoxLayout();self.privacy=button("Mostrar mensagens" if self.private else "Ocultar mensagens",self.toggle_privacy)
        self.dnd_button=button("Não perturbe",self.toggle_dnd)
        self.privacy.setToolTip("Privacidade do WhatsApp");controls.addWidget(self.privacy);controls.addWidget(self.dnd_button);controls.addStretch()
        controls.addWidget(button("Limpar painel",self.clear_notifications))
        self.notif_permission=button("Permitir",self.request_notifications);controls.addWidget(self.notif_permission)
        links=controls
        web=button("WhatsApp Web",lambda:os.startfile("https://web.whatsapp.com/"))
        web.setStyleSheet("color:#c9a6ff;background:#35254b;border:1px solid #594478")
        links.addWidget(web);links.addWidget(button("Ajustes",lambda:os.startfile("ms-settings:privacy-notifications")));v.addLayout(links);grid.addWidget(f,1,2)
        self.install_options(grid)
        root.addLayout(grid,1)
        self.shortcut_dock=ShortcutDock(self.installed_shortcuts,lambda:self.customize(2))
        root.addWidget(self.shortcut_dock,0,Qt.AlignmentFlag.AlignHCenter)
        self.refresh_shortcuts()
        self.status=label("Atualização local • sem serviços externos","muted");self.status.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred);self.status.hide()

    def tick(self):
        n=datetime.now()
        days=("Segunda-feira","Terça-feira","Quarta-feira","Quinta-feira","Sexta-feira","Sábado","Domingo")
        months="janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
        self.day.setText(days[n.weekday()].upper())
        self.clock.setText(n.strftime("%H:%M:%S"))
        self.date.setText(f"{n.day} de {months[n.month-1]} de {n.year}")

    def refresh_notifications(self):
        if self.permission_operation is None:
            self.submit("notifications",notifications.snapshot,False,self.private,self.wa_mode=="sender")

    def request_notifications(self):
        if self.permission_operation is not None:
            return
        try:
            # WinRT requires the request to begin on the UI thread.
            self.permission_operation=notifications.begin_permission()
            self.notif_permission.setEnabled(False)
            self.notif_status.setText("Aguardando autorização do Windows...")
            self.permission_timer.start()
        except Exception as e:
            self.notif_status.setText("Não foi possível solicitar acesso: "+str(e)[:100])

    def check_notification_permission(self):
        op=self.permission_operation
        if op is None:return
        try:
            if op.status.name=="STARTED":return
            status=op.get_results().name
            self.notif_status.setText("Acesso concedido" if status=="ALLOWED" else "Acesso não concedido. Consulte Ajustes.")
        except Exception as e:
            self.notif_status.setText("Falha ao autorizar: "+str(e)[:100])
        self.permission_timer.stop()
        self.permission_operation=None
        self.notif_permission.setEnabled(True)
        self.refresh_notifications()

    def toggle_privacy(self):
        from PySide6.QtWidgets import QMenu
        menu=QMenu(self)
        menu.setStyleSheet("QMenu{background:#202325;color:white;padding:5px}QMenu::item{padding:9px 18px}QMenu::item:selected{background:#513777}")
        for mode,title in [("hidden","Ocultar nomes e mensagens"),("sender","Só remetente ou grupo"),("full","Remetente e mensagem")]:
            a=menu.addAction(title);a.setData(mode);a.setCheckable(True);a.setChecked(mode==self.wa_mode)
        choice=menu.exec(self.privacy.mapToGlobal(self.privacy.rect().topLeft()))
        if not choice:return
        self.wa_mode=choice.data()
        self.private=self.wa_mode!="full"
        self.last_notifications=[]
        self.render_notifications()
        self.refresh_notifications()
        self.config["wa_visibility"]=self.wa_mode
        try:(ROOT/"config.json").write_text(json.dumps(self.config,indent=2),encoding="utf-8")
        except OSError:pass

    def toggle_dnd(self):
        self.dnd=not self.dnd
        self.mascot.tick()
        action_icon(self.dnd_button,"Reativar notificações" if self.dnd else "Não perturbe")
        self.render_notifications()

    def poll_chats(self):
        names=self.bridge.read() if self.bridge and self.wa_mode!="hidden" else None
        if names!=self.chats:
            if names and self.chats is not None and set(names).difference(self.chats):self.mascot.alert()
            self.chats=names
            if names is not None:self.dismissed_chats.intersection_update(names)
            self.render_notifications()

    def clear_notifications(self):
        self.dismissed_chats.update(self.chats or ())
        self.hidden_notifications.update(n["id"] for n in self.last_notifications)
        self.last_notifications=[]
        self.render_notifications()

    def render_notifications(self):
        clear(self.notif_list)
        visible=self.last_notifications
        info=f"{len(visible)} no painel"
        unread=self.tab_count if self.tab_count is not None else self.wa_count
        if unread is None:info="Aba não detectada  ·  "+info
        self.notif_status.setText(info if not self.dnd else "Alertas ocultos")
        if self.dnd:return
        names=[n for n in (self.chats or ()) if n not in self.dismissed_chats] if self.wa_mode!="hidden" else []
        if self.chats is not None and self.wa_mode!="hidden":
            self.notif_status.setText(f"WhatsApp Web conectado · {len(names)} conversas no painel")
        elif not self.bridge:
            self.notif_status.setText("Conexão local indisponível · feche outros painéis")
        for name in names:
            row=label(name)
            row.setWordWrap(True)
            row.setObjectName("chatRow")
            self.notif_list.addWidget(row)
        if names and self.wa_mode=="sender":return
        if unread is not None and unread>0 and not names and self.chats is None:
            badge=label(str(unread)+"  ·  Não lidas")
            badge.setObjectName("chatRow")
            self.notif_list.addWidget(badge)
        if self.chats is not None and self.wa_mode=="sender":
            text="Sem conversas não lidas visíveis." if not visible else ""
        elif self.wa_access!="ALLOWED":
            text="Prévia bloqueada pelo Windows. Verifique as permissões." if unread is not None else "Abra o WhatsApp Web em uma janela separada. O acesso aos alertas do Windows está bloqueado."
        elif not visible:
            text="A aba só informa a quantidade. Para ver nomes, aguarde uma notificação do navegador." if unread else "Deixe o WhatsApp Web como aba selecionada numa janela separada."
        else:text=""
        if text:
            note=label(text,"muted");note.setWordWrap(True);self.notif_list.addWidget(note)
        for n in reversed(visible):
            text="Nova mensagem"
            if self.wa_mode=="sender":text=n["title"] or "Remetente indisponível"
            if self.wa_mode=="full":text=(n["title"]+chr(10)+n["body"]).strip()
            w=label(text or "Nova mensagem");w.setWordWrap(True)
            w.setObjectName("chatRow")
            self.notif_list.addWidget(w)

    def media_control(self,action):
        if self.media_id:self.submit("media_action",music.control,self.media_id,action)

    def media_seek(self,fraction):
        if self.media_id and self.progress.seekable:
            self.submit("media_action",music.control,self.media_id,"seek",fraction)

    def audio_control(self,target,op,value):
        key=f"audio_action:{target}:{op}"
        if key in self.pending:
            self.queued_audio[key]=(target,op,value)
        else:self.submit(key,audio.control,target,op,value)

    def hide_to_tray(self):
        if self.tray:self.hide();self.wave.playing(False)

    def restore_from_tray(self):
        if self.isFullScreen():self.showFullScreen()
        else:self.show()
        self.raise_()


    def changeEvent(self,event):
        from PySide6.QtCore import QEvent
        super().changeEvent(event)
        if event.type()==QEvent.Type.WindowStateChange and hasattr(self,"full_button"):
            action_icon(self.full_button,"Restaurar janela" if self.isFullScreen() else "Tela cheia")

    def toggle_fullscreen(self):
        if self.isFullScreen():self.showNormal()
        else:self.showFullScreen()

    def update_result(self,key,data,error):
        self.pending.discard(key)
        if key in self.queued_audio:
            args=self.queued_audio.pop(key)
            self.submit(key,audio.control,*args)
            return
        if key.startswith("cover:"):
            if key==f"cover:{self.cover_generation}" and self.cover_key:
                self.accept_cover(data if not error else None)
            return
        if error:
            if key=="audio_outputs":self.show_outputs([]);return
            if key=="audio_mic":
                self.mic.setEnabled(False);self.mic.setToolTip("Microfone indisponível");return
            msg="Sem acesso nesta sessão" if "2147024891" in error else "Indisponível: "+error[:90]
            if key=="audio":
                self.last_audio=None
                self.audio_status.show();self.audio_status.setText(msg);self.master.setEnabled(False);self.master_mute.setEnabled(False);clear(self.audio_list);self.audio_rows={}
            elif key=="music":
                self.art.set_playing(False);self.wave.playing(False);self.progress.set_seekable(False);self.media_status.show();self.media_status.setText(msg);self.media_id=None;self.set_media_identity(None)
                for b in self.media_buttons:b.setEnabled(False)
            elif key in ("bluetooth","usb_devices"):
                self.device_errors.add(key)
                if key=="bluetooth":self.bt_groups=None
                else:self.usb_devices=None
                self.render_devices()
            elif key=="notifications":self.notif_status.setText(msg)
            self.status.setToolTip(msg)
            if key.startswith("audio_action") or key in ("media_action","audio_switch","audio_mic_set","audio_profile"):
                self.status.setText(msg);self.status.show();QTimer.singleShot(4000,self.status.hide)
            return
        if key=="audio_outputs":self.show_outputs(data);return
        if key=="audio_switch":
            if not data:
                self.status.setText("Não foi possível confirmar a troca de saída");self.status.show();QTimer.singleShot(4000,self.status.hide)
            self.submit("audio",audio.snapshot);return
        if key in ("audio_mic","audio_mic_set"):
            self.mic_muted=data;self.mic.setEnabled(True)
            action_icon(self.mic,"Ativar microfone" if data else "Silenciar microfone")
            self.mic.setToolTip("Ativar microfone" if data else "Silenciar microfone")
            self.mic.setStyleSheet("background:#632e39" if data else "")
            return
        if key=="hardware":
            g=data.get("gpu")
            self.history=(self.history+[(data["cpu_percent"],data["ram_percent"],g)])[-60:]
            for k,v in [("cpu",data["cpu_percent"]),("ram",data["ram_percent"]),("disk",data["disks"][0]["percent"] if data["disks"] else None),("gpu",g)]:
                lbl,bar=self.metrics[k];lbl.setText(f"{v:.0f}%" if v is not None else "—");bar.set_metric(v)
            self.uptime.setText(f"Ativo: {data['uptime_seconds']//3600} h")
            temp=data.get("temperature") or {}
            self.temperature.setText("  ·  ".join(f"{k.upper()} {v:.0f}°" for k,v in temp.items()))
            self.temperature.setVisible(bool(temp))
            if data.get("ram_total"):
                self.metrics["ram"][1].setToolTip(f"{data['ram_available']/1024**3:.1f} GB disponíveis de {data['ram_total']/1024**3:.1f} GB")
        elif key=="network":
            adapter=data["adapter"]
            if self.adapter!=adapter:
                for _,chart in self.net_series:chart.samples=[];chart.update()
                self.adapter=adapter
            self.connection.setText(adapter or "Sem conexão ativa")
            self.connection.setToolTip(f"Velocidade do link local: {data.get('speed',0)} Mbps")
            for (number,chart),field in zip(self.net_series,("download_bytes_sec","upload_bytes_sec")):
                value=data.get(field)
                number.setText(network.rate(value))
                if value is not None:chart.push(value)
        elif key=="audio":self.render_audio(data)
        elif key=="music":self.render_media(data)
        elif key in ("bluetooth","usb_devices"):
            self.device_errors.discard(key)
            if key=="bluetooth":self.bt_groups=data
            else:self.usb_devices=data
            self.render_devices()
        elif key=="wa_tabs":
            if self.tab_count!=data:
                if self.chats is None and self.tab_count is not None and data and data>self.tab_count:self.mascot.alert()
                self.tab_count=data
                self.render_notifications()
        elif key=="notifications":
            if self.permission_operation is not None or data.get("private")!=self.private or data.get("sender_only",False)!=(self.wa_mode=="sender"):
                return
            old=(self.wa_count,self.wa_access,self.last_notifications)
            self.wa_count=data["web_count"];self.wa_access=data["access"]
            if old[1]=="ALLOWED" and self.chats is None and self.tab_count is None and self.wa_count and old[0] is not None and self.wa_count>old[0]:
                self.mascot.alert()
            self.notif_permission.setVisible(self.wa_access!="ALLOWED")
            self.hidden_notifications.intersection_update(n["id"] for n in data["items"])
            by_id={n["id"]:n for n in self.last_notifications}
            by_id.update({n["id"]:n for n in data["items"] if n["id"] not in self.hidden_notifications})
            self.last_notifications=list(by_id.values())[-50:] if self.wa_access=="ALLOWED" else []
            if old!=(self.wa_count,self.wa_access,self.last_notifications) or not self.notif_list.count():
                self.render_notifications()
        elif key.startswith("audio_action") or key=="audio_profile":
            self.submit("audio",audio.snapshot)
        elif key=="media_action":self.submit("music",music.snapshot)

    def render_audio(self,data):
        if not data["available"]:
            self.last_audio=None
            self.audio_status.setText("Sem saída de áudio");return
        self.last_audio=data
        self.output.setText(data["device"]);self.master.setEnabled(True);self.master_mute.setEnabled(True)
        if not self.master.isSliderDown() and not any(k.startswith("audio_action:master:") for k in self.pending):self.master.setValue(0 if data["muted"] else data["master"])
        self.master_val.setText(f"{self.master.value()}%")
        self.master_muted=data["muted"];set_mute_icon(self.master_mute,self.master_muted)
        sessions=data["sessions"];ids={s["id"] for s in sessions}
        for ident in list(self.audio_rows):
            if ident not in ids:
                row,*_=self.audio_rows.pop(ident);row.deleteLater()
        for s in sessions:
            ident=s["id"]
            if ident not in self.audio_rows:
                row=QWidget();row.setMinimumWidth(85);h=QVBoxLayout(row);h.setContentsMargins(0,0,0,0)
                name=label({"msedge.exe":"Edge","steam.exe":"Steam","chrome.exe":"Chrome"}.get(s["name"].lower(),s["name"].removesuffix(".exe")));name.setFixedWidth(85);name.setAlignment(Qt.AlignmentFlag.AlignCenter);name.setText(name.fontMetrics().elidedText(name.text(),Qt.TextElideMode.ElideRight,83));name.setToolTip(s["name"])
                slider=QSlider(Qt.Orientation.Vertical);slider.setRange(0,100);num=label("—")
                tint=["#ff856b","#ffcb56","#c39aff","#54c6ff","#b199ff"][len(self.audio_rows)%5]
                slider.setStyleSheet("QSlider::add-page:vertical{background:"+tint+";border-radius:6px;}")
                slider.setFixedWidth(32);slider.setMinimumHeight(76);slider.setAccessibleName(s["name"])
                mute=mute_button(lambda _,i=ident:self.audio_control(i,"mute",not self.audio_rows[i][4]))
                slider.sliderReleased.connect(lambda i=ident,sl=slider:self.audio_control(i,"volume",sl.value()));slider.actionTriggered.connect(lambda _,i=ident,sl=slider:QTimer.singleShot(0,lambda:self.audio_control(i,"volume",sl.value()) if not sl.isSliderDown() else None))
                slider.valueChanged.connect(lambda n,l=num:l.setText(f"{n}%"))
                center=Qt.AlignmentFlag.AlignHCenter
                self.channel_icon(h,s)
                h.addWidget(name,0,center);h.addWidget(slider,1,center);h.addWidget(num,0,center);h.addWidget(mute,0,center)
                self.audio_list.addWidget(row);self.audio_rows[ident]=[row,slider,num,mute,False]
            row,slider,num,mute,_=self.audio_rows[ident]
            if not slider.isSliderDown() and not any(k.startswith(f"audio_action:{ident}:") for k in self.pending):slider.setValue(0 if s["muted"] else s["volume"])
            num.setText(f"{slider.value()}%");set_mute_icon(mute,s["muted"])
            self.audio_rows[ident][4]=s["muted"]
        self.audio_status.setVisible(not sessions);self.audio_status.setText("Nenhum aplicativo com áudio")

    def refresh_devices(self):
        if self.config.get("devices_show_bluetooth",True):
            self.submit("bluetooth",bluetooth.snapshot)
        if self.config.get("devices_show_usb",True):
            self.submit("usb_devices",devices.snapshot)

    def render_devices(self):
        show_bt=self.config.get("devices_show_bluetooth",True)
        show_usb=self.config.get("devices_show_usb",True)
        show_paired=self.config.get("devices_show_paired",False)
        rows=devices.merge_devices(self.bt_groups or [],self.usb_devices or [],
                                  show_bluetooth=show_bt,show_usb=show_usb,show_paired=show_paired)
        connected=sum(bool(d["connected"]) for d in rows)
        enabled=[k for k,v in (("bluetooth",show_bt),("usb_devices",show_usb)) if v]
        unavailable=bool(set(enabled)&self.device_errors)
        waiting=(show_bt and self.bt_groups is None and "bluetooth" not in self.device_errors) or (show_usb and self.usb_devices is None and "usb_devices" not in self.device_errors)
        self.bt_status.setText("Algumas conexões indisponíveis" if unavailable else
                              "Buscando dispositivos..." if waiting else
                              f"{connected} conectados · {len(rows)} detectados")
        self.bt_orbit.set_devices(None if waiting and not rows else connected,len(rows))
        self.bt_status.setVisible(unavailable or not self.backdrop_settings.get("bt_orbit",True))
        signature=(rows,waiting,unavailable,tuple(enabled))
        if signature!=self.bt_snapshot:
            self.bt_snapshot=signature;clear(self.bt_list)
            for d in rows:self.bt_list.addWidget(BluetoothDeviceRow(d))
            if not rows:
                note=label("Dados indisponíveis" if unavailable else "Buscando dispositivos..." if waiting else "Nenhum dispositivo conectado" if enabled else "Ative uma fonte nas configurações","muted")
                note.setWordWrap(True);self.bt_list.addWidget(note)

    def set_media_identity(self,source):
        # Real service marks are independent of installed Windows shortcut icons.
        source=source if source in ("youtube","spotify","browser") else None
        if self.media_identity==source:return
        self.media_identity=source
        title={"youtube":"YouTube Music","spotify":"Spotify","browser":"Mídia do navegador"}.get(source,"Música")
        icon={"youtube":youtube_music_icon,"spotify":spotify_icon}.get(source,neutral_music_icon)
        self.music_card.heading.setText(title)
        self.music_card.heading.setToolTip("O Windows não informou o serviço desta sessão do navegador." if source=="browser" else title)
        self.music_card.mark.setPixmap(icon())
        self.music_card.mark.setAccessibleName(title)

    def render_media(self,data):
        self.media_data=data
        provider=self.config.get("media_provider","auto")
        s=music.select_session(data.get("sessions",[]),self.media_id,provider)
        if not s:
            self.set_media_identity(None)
            self.art.set_playing(False);self.wave.playing(False);self.media_status.hide();action_icon(self.media_buttons[1],"Reproduzir");self.media_id=None;self.song.setText("Sem mídia detectada");self.artist.setText("Abra uma música para começar")
            self.change_cover(None);self.progress.set_seekable(False);self.progress.setValue(0);self.duration.setText("—")
            for b in self.media_buttons:b.setEnabled(False)
            return
        source=music.session_source(s)
        self.set_media_identity(source)
        self.media_id=s["app"];self.song.setText(s["title"] or "Sem título");self.artist.setText(s["artist"])
        self.progress.set_seekable(s.get("seekable",False));self.progress.setRange(0,max(1,int(s["duration"])));self.progress.setValue(int(s["position"]))
        def fmt(sec):return f"{int(sec)//60}:{int(sec)%60:02}"
        self.duration.setText(fmt(s["position"])+" / "+fmt(s["duration"])+"  ·  "+music.status_pt(s.get("status")))
        self.art.set_playing(s["status"]=="PLAYING")
        self.wave.playing(s["status"]=="PLAYING" and self.wave.isVisible() and self.wave.mode!="off")
        action_icon(self.media_buttons[1],"Pausar" if s["status"]=="PLAYING" else "Reproduzir")
        for b in self.media_buttons:b.setEnabled(True)
        self.media_status.hide()
        self.change_cover((s["app"],s["title"],s["artist"],s.get("album") or ""))

    def change_cover(self,track):
        if track==self.cover_key:return
        self.cover_timer.stop()
        self.cover_generation+=1
        self.cover_key=track
        self.cover_attempt=0
        if self.cover_image:self.previous_image=self.cover_image
        self.cover_image=b""
        self.art.setText(chr(0xE8D6))
        if track:self.request_cover()

    def request_cover(self):
        if self.closing or not self.cover_key:return
        self.cover_attempt+=1
        self.submit(f"cover:{self.cover_generation}",music.cover,self.cover_key)

    def accept_cover(self,data):
        # Windows sometimes publishes the new title before replacing the thumbnail.
        if data and data!=self.cover_image and (data!=self.previous_image or self.cover_attempt>=3):
            pix=QPixmap()
            if pix.loadFromData(data):
                self.cover_image=data
                self.art.setPixmap(pix)
        waits=(300,600,1100,2200,4000)
        if self.cover_attempt<=len(waits):
            self.cover_timer.start(waits[self.cover_attempt-1])
        elif not self.cover_image or self.cover_image==self.previous_image:
            self.cover_timer.start(10000)

    def closeEvent(self,event):
        self.animation.stop();self.art.anim.stop();self.motion_timer.stop()
        if self.tray:self.tray.hide()
        self.wave.meter.stop.set();self.wave.clock.stop()
        self.cover_timer.stop()
        self.closing=True
        if self.bridge:self.bridge.close()
        for t in self.timers:t.stop()
        self.pool.shutdown(wait=False,cancel_futures=True);self.audio_pool.shutdown(wait=False,cancel_futures=True)
        super().closeEvent(event)

