from PySide6.QtWidgets import QDial,QLabel,QFrame,QProgressBar,QWidget
from PySide6.QtCore import Qt,QRectF,QPointF,QPoint,QTimer
from PySide6.QtGui import QPainter,QColor,QPen,QFont,QPainterPath,QPixmap,QRadialGradient,QLinearGradient,QImage,QImageReader
from math import sin,cos,radians
from time import monotonic
from ui.appearance import normalize,glow_color,shades,mix,wallpaper_path,theme_name,theme_accent
from ui.spider import paint_background_webs,paint_record_web
from ui.motion import audio_levels

class AnimatedBackdrop(QWidget):
    """One low-resolution, moving aurora behind every translucent card."""
    def __init__(self):
        super().__init__()
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.last_frame=monotonic()
        self.backdrop_settings=normalize({})
        self.animation=QTimer(self)
        self.animation.setTimerType(Qt.TimerType.CoarseTimer)
        self.animation.setInterval(50)
        self.animation.timeout.connect(self.update)
        self.animated=True
        self.phase=0.0;self.web_phase=0.0
        self._shadow_key=None
        self._shadow_layer=None
        self._wallpaper_key=None
        self._wallpaper=None

    def set_backdrop(self,settings):
        self.backdrop_settings=normalize(settings)
        self.set_animated(self.backdrop_settings["animated_gradient"])

    def set_animated(self,enabled):
        self.animated=bool(enabled)
        settings=self.backdrop_settings
        cloud_motion=self.animated and settings["cloud_count"] and settings["glow_intensity"]
        web_motion=theme_name(settings)=="spider" and settings["spider_web"] and settings["extra_motion"] and settings["spider_strength"]
        if (cloud_motion or web_motion) and self.isVisible() and not self.isMinimized():
            if not self.animation.isActive():
                self.last_frame=monotonic()
                self.animation.start()
        else:self.animation.stop()
        self.update()

    def showEvent(self,event):
        super().showEvent(event)
        self.set_animated(self.animated)

    def hideEvent(self,event):
        self.animation.stop()
        super().hideEvent(event)

    def paintEvent(self,event):
        now=monotonic()
        dt=min(.25,max(0,now-self.last_frame))
        if self.animation.isActive():
            if self.animated:self.phase+=dt*.48*self.backdrop_settings["motion_speed"]/100
            if self.backdrop_settings["extra_motion"]:self.web_phase+=dt*.85
        self.last_frame=now
        t=self.phase
        settings=self.backdrop_settings
        spider=theme_name(settings)=="spider"
        # A single small canvas for the entire dashboard, upscaled with smooth
        # interpolation: no per-card effects, capture, blur or shaders.
        w=max(1,self.width()//3)
        h=max(1,self.height()//3)
        wallpaper=self.wallpaper()
        canvas=QImage(w,h,QImage.Format.Format_ARGB32_Premultiplied if wallpaper is not None else QImage.Format.Format_RGB32)
        canvas.fill(Qt.GlobalColor.transparent if wallpaper is not None else QColor("#060d1c" if spider else "#000003"))
        p=QPainter(canvas)
        glows=(
            (.50+.64*sin(t*.80-.4),.50+.43*cos(t*.71+1.1),.51,.025,210),
            (.50+.62*cos(t*.57+.6),.50+.51*sin(t*.82-.9),.47,-.065,195),
            (.50+.62*sin(t*.64+3.0),.50+.48*cos(t*.92+2.2),.48,.075,177),
            (.50+.67*cos(t*.73+.8),.50+.62*sin(t*.59+3.2),.37,-.100,150),
        )
        for i,(x,y,radius,offset,intensity) in enumerate(glows[:settings["cloud_count"]]):
            intensity=round(intensity*settings["glow_intensity"]/100)
            if intensity<=0:continue
            radius*=settings["glow_size"]/100
            g=QRadialGradient(x*w,y*h,max(w,h)*radius)
            c=QColor(theme_accent(settings) if i%2==0 else "#193c87") if spider else glow_color(settings["accent"],offset)
            c.setAlpha(intensity);g.setColorAt(0,c)
            c.setAlpha(round(intensity*.82));g.setColorAt(.24,c)
            c.setAlpha(round(intensity*.37));g.setColorAt(.57,c)
            c.setAlpha(round(intensity*.08));g.setColorAt(.82,c)
            c.setAlpha(0);g.setColorAt(1,c)
            p.fillRect(canvas.rect(),g)
        p.end()
        painter=QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if wallpaper is not None:
            painter.fillRect(self.rect(),QColor("#000003"))
            painter.drawPixmap((self.width()-round(wallpaper.width()/wallpaper.devicePixelRatio()))//2,
                               (self.height()-round(wallpaper.height()/wallpaper.devicePixelRatio()))//2,wallpaper)
            painter.fillRect(self.rect(),QColor(0,0,0,round(settings["background_dim"]*2.55)))
        painter.drawImage(self.rect(),canvas)
        if spider and settings["spider_web"]:
            paint_background_webs(painter,self.width(),self.height(),self.web_phase,settings["spider_strength"],settings["extra_motion"])
        shadow=self.card_shadows()
        if shadow is not None:painter.drawPixmap(0,0,shadow)
        painter.end()

    def wallpaper(self):
        settings=self.backdrop_settings
        if settings["background_mode"]!="image":return None
        path=wallpaper_path(settings["background_image"])
        dpr=self.devicePixelRatioF()
        key=(str(path),self.width(),self.height(),dpr)
        if key==self._wallpaper_key:return self._wallpaper
        self._wallpaper_key=key;self._wallpaper=None
        reader=QImageReader(str(path));reader.setAutoTransform(True)
        size=reader.size()
        if not reader.canRead() or size.isEmpty():return None
        # Decode at a bounded size and cache the scaled photo until settings
        # or dimensions change; the original remains untouched.
        if max(size.width(),size.height())>3840:
            size.scale(3840,3840,Qt.AspectRatioMode.KeepAspectRatio);reader.setScaledSize(size)
        image=reader.read()
        if image.isNull():return None
        pix=QPixmap.fromImage(image).scaled(round(self.width()*dpr),round(self.height()*dpr),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,Qt.TransformationMode.SmoothTransformation)
        pix.setDevicePixelRatio(dpr);self._wallpaper=pix
        return pix

    def card_shadows(self):
        """Cache soft cast shadows; do not run filters on the moving background."""
        depth=self.backdrop_settings["card_depth"]
        if not depth:return None
        cards=[]
        for card in self.findChildren(GlassCard):
            if card.isVisible():
                pos=card.mapTo(self,QPoint(0,0))
                cards.append((pos.x(),pos.y(),card.width(),card.height(),card.radius))
        key=(self.width(),self.height(),self.devicePixelRatioF(),depth,tuple(cards))
        if key==self._shadow_key:return self._shadow_layer
        self._shadow_key=key
        if not cards:
            self._shadow_layer=None;return None
        strength=depth/100
        dpr=self.devicePixelRatioF()
        layer=QPixmap(round(self.width()*dpr),round(self.height()*dpr))
        layer.setDevicePixelRatio(dpr);layer.fill(Qt.GlobalColor.transparent)
        p=QPainter(layer);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Clip the shadows out of the transparent glass interiors, so the
        # backdrop remains visible instead of becoming black under each card.
        outside=QPainterPath();outside.addRect(QRectF(self.rect()))
        for x,y,w,h,r in cards:
            shape=QPainterPath();shape.addRoundedRect(QRectF(x,y,w,h),r,r)
            outside=outside.subtracted(shape)
        p.setClipPath(outside)
        p.setPen(Qt.PenStyle.NoPen)
        for x,y,w,h,r in cards:
            for spread,alpha in ((7,18),(5,27),(3,42),(1,54)):
                spread*=strength
                rect=QRectF(x+2*strength,y+5*strength,w,h).adjusted(-spread,-spread,spread,spread)
                brush=QColor(0,0,0,round(alpha*strength));p.setBrush(brush)
                p.drawRoundedRect(rect,r+spread,r+spread)
        p.end();self._shadow_layer=layer
        return layer


class GlassCard(QFrame):
    """A translucent surface with a tinted bevel and a dark lower edge."""
    def __init__(self,radius=25):
        super().__init__()
        self.radius=radius
        self.depth=55
        self.accent="#a46bff";self.theme="black"
        self._bevel_key=None
        self._bevel=None

    def set_depth(self,depth,accent,theme="black"):
        if (depth,accent,theme)!=(self.depth,self.accent,self.theme):
            self.depth=depth;self.accent=accent;self.theme=theme;self._bevel_key=None;self.update()

    def paintEvent(self,event):
        super().paintEvent(event)
        if not self.depth or self.width()<16 or self.height()<16:return
        dpr=self.devicePixelRatioF()
        key=(self.width(),self.height(),dpr,self.depth,self.accent,self.theme)
        if self._bevel_key!=key:
            self._bevel_key=key
            pix=QPixmap(round(self.width()*dpr),round(self.height()*dpr))
            pix.setDevicePixelRatio(dpr);pix.fill(Qt.GlobalColor.transparent)
            p=QPainter(pix);p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setBrush(Qt.BrushStyle.NoBrush)
            strength=self.depth/100
            edge=mix(self.accent,"#100b19",.30)
            second=QColor("#5287d0") if self.theme=="spider" else edge
            def tone(color,alpha):
                c=QColor(color);c.setAlpha(round(alpha*strength));return c
            # Light on upper/left edges; darker on the lower/right edges.
            # Avoid white highlights: all reflections use the selected tint.
            border_width=.75+1.4*strength
            inset=border_width/2+.6
            rect=QRectF(self.rect()).adjusted(inset,inset,-inset,-inset)
            edge_gradient=QLinearGradient(0,0,self.width()*.65,self.height())
            edge_gradient.setColorAt(0,tone(edge,220))
            edge_gradient.setColorAt(.28,tone(edge,105))
            edge_gradient.setColorAt(.55,tone(second,125) if self.theme=="spider" else tone("#17101f",140))
            edge_gradient.setColorAt(.85,tone("#000006",235))
            edge_gradient.setColorAt(1,tone(second,140))
            p.setPen(QPen(edge_gradient,border_width))
            p.drawRoundedRect(rect,self.radius-inset,self.radius-inset)
            # Keep the soft coloured reflection localized at the upper edge.
            if self.objectName() in ("card","timeCard"):
                p.save()
                shape=QPainterPath();shape.addRoundedRect(rect,self.radius-inset,self.radius-inset)
                p.setClipPath(shape)
                radius=min(360,self.width()*.85)
                light=QRadialGradient(self.width()*.17,-24,radius)
                light.setColorAt(0,tone(self.accent,58))
                light.setColorAt(.65,tone(self.accent,8))
                light.setColorAt(1,tone(self.accent,0))
                p.fillRect(rect,light)
                p.restore()
            # Secondary inset line adds glass thickness, without a white rim.
            inner_inset=inset+border_width/2+1.2
            inner=QRectF(self.rect()).adjusted(inner_inset,inner_inset,-inner_inset,-inner_inset)
            reflected=QLinearGradient(0,0,self.width()*.8,self.height())
            reflected.setColorAt(0,tone("#000006",150))
            reflected.setColorAt(.42,tone("#000006",35))
            reflected.setColorAt(.82,tone(second,68))
            reflected.setColorAt(1,tone(edge,130))
            p.setPen(QPen(reflected,1.0+strength*.45))
            p.drawRoundedRect(inner,max(1,self.radius-inner_inset),max(1,self.radius-inner_inset))
            p.end();self._bevel=pix
        painter=QPainter(self);painter.drawPixmap(0,0,self._bevel);painter.end()


def youtube_music_icon(size=32):
    """Recognizable red disc, white inner ring and triangular play mark."""
    pix=QPixmap(size*3,size*3)
    pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size*3/32,size*3/32)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#ff0033"))
    p.drawEllipse(QRectF(2,2,28,28))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor("#ffffff"),1.45))
    p.drawEllipse(QRectF(7.8,7.8,16.4,16.4))
    p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#ffffff"))
    triangle=QPainterPath(QPointF(13,11.5))
    triangle.lineTo(20.5,16);triangle.lineTo(13,20.5);triangle.closeSubpath()
    p.drawPath(triangle)
    p.end();pix.setDevicePixelRatio(3)
    return pix

def spotify_icon(size=32):
    """The green Spotify music-service mark at the same scale as YouTube Music."""
    pix=QPixmap(size*3,size*3);pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix);p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size*3/32,size*3/32)
    p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#1ed760"))
    p.drawEllipse(QRectF(2,2,28,28))
    p.setBrush(Qt.BrushStyle.NoBrush)
    for y,span,width in ((11,18,2.8),(16,15,2.25),(20,12,1.8)):
        p.setPen(QPen(QColor("#101514"),width,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        path=QPainterPath(QPointF(7+(18-span)/2,y))
        path.quadTo(16,y-3.6,7+(18+span)/2,y+2.3);p.drawPath(path)
    p.end();pix.setDevicePixelRatio(3)
    return pix


def neutral_music_icon(size=32):
    pix=QPixmap(size*3,size*3);pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix);p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size*3/32,size*3/32)
    p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#34284e"));p.drawRoundedRect(QRectF(2,2,28,28),8,8)
    p.setPen(QPen(QColor("#e1ceff"),2,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
    p.drawLine(QPointF(13,22),QPointF(13,9));p.drawLine(QPointF(13,9),QPointF(24,6));p.drawLine(QPointF(24,6),QPointF(24,19))
    p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#e1ceff"))
    p.drawEllipse(QRectF(7,19,7,5));p.drawEllipse(QRectF(18,16,7,5))
    p.end();pix.setDevicePixelRatio(3)
    return pix


def whatsapp_icon(size=32):
    """Green chat bubble with the familiar white telephone silhouette."""
    pix=QPixmap(size*3,size*3);pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix);p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size*3/32,size*3/32)
    p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#25D366"))
    bubble=QPainterPath();bubble.moveTo(5.4,24.7)
    bubble.lineTo(3.3,29.3);bubble.lineTo(10.1,27.3)
    bubble.cubicTo(12.0,28.2,13.9,28.6,16.1,28.6)
    bubble.cubicTo(23.4,28.6,29.2,22.9,29.2,15.9)
    bubble.cubicTo(29.2,8.5,23.5,2.8,16.1,2.8)
    bubble.cubicTo(8.7,2.8,2.8,8.5,2.8,15.9)
    bubble.cubicTo(2.8,19.2,3.6,22.0,5.4,24.7)
    bubble.closeSubpath();p.drawPath(bubble)
    p.setPen(QPen(QColor("white"),1.25));p.setBrush(Qt.BrushStyle.NoBrush)
    outline=QPainterPath();outline.moveTo(7.2,24)
    outline.lineTo(5.9,26.6);outline.lineTo(10.2,25.3)
    outline.cubicTo(12.1,26.3,14.0,26.7,16.1,26.7)
    outline.cubicTo(22.2,26.7,27.2,21.8,27.2,15.9)
    outline.cubicTo(27.2,9.7,22.2,4.8,16.1,4.8)
    outline.cubicTo(9.9,4.8,4.8,9.7,4.8,15.9)
    outline.cubicTo(4.8,19.0,5.8,21.6,7.2,24);p.drawPath(outline)
    p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("white"))
    phone=QPainterPath();phone.moveTo(11.2,9.2)
    phone.cubicTo(10.0,9.0,8.8,10.4,8.8,12.0)
    phone.cubicTo(8.8,16.5,14.3,22.2,19.3,22.8)
    phone.cubicTo(21.0,22.9,22.7,21.7,22.8,20.1)
    phone.cubicTo(22.9,19.7,22.4,19.3,21.8,19.0)
    phone.lineTo(18.6,17.5);phone.cubicTo(18.1,17.2,17.7,17.4,17.4,17.8)
    phone.lineTo(16.4,19);phone.cubicTo(14.3,18.1,12.4,16.3,11.7,14.4)
    phone.lineTo(13.0,13.2);phone.cubicTo(13.3,13,13.4,12.6,13.2,12.1)
    phone.lineTo(12.1,9.7);phone.cubicTo(11.9,9.3,11.6,9.2,11.2,9.2)
    phone.closeSubpath();p.drawPath(phone);p.end();pix.setDevicePixelRatio(3)
    return pix


from PySide6.QtCore import Signal
class SeekBar(QProgressBar):
    seek=Signal(float)
    def __init__(self):
        super().__init__()
        self.seekable=False
        self.setTextVisible(False)
        self.setFixedHeight(12)
        self.set_seekable(False)
    def set_seekable(self,value):
        self.seekable=bool(value)
        self.setCursor(Qt.CursorShape.PointingHandCursor if value else Qt.CursorShape.ArrowCursor)
        self.setToolTip("Clique para mudar a posição da música" if value else "Posição informada pelo player")
    def mousePressEvent(self,e):
        if self.seekable and e.button()==Qt.MouseButton.LeftButton:
            self.seek.emit(max(0.,min(1.,e.position().x()/max(1,self.width()))))
            e.accept()
        else:super().mousePressEvent(e)

class MasterDial(QDial):
    def __init__(self):
        super().__init__()
        self.accent="#a46bff"
        self.mode="liquid";self.phase=0.;self.motion=True
        self.setFixedSize(138,138)
        self.setToolTip("Volume geral • arraste ou use a roda do mouse")
        self.setAccessibleName("Volume geral")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
    def frame(self,phase):
        self.phase=phase
        if self.mode=="liquid" and self.isEnabled() and 0<self.value()<100 and self.isVisible():self.update()
    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(69,69)
        main,light,dark=shades(self.accent)
        v=self.value()
        for i in range(51):
            a=radians(120+i*6)
            p.setPen(QPen(QColor(light if self.isEnabled() and i*2<=v and v else "#393c40"),2.3,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
            p.drawLine(QPointF(59*cos(a),59*sin(a)),QPointF(65*cos(a),65*sin(a)))
        g=QRadialGradient(-18,-22,84)
        g.setColorAt(0,mix(self.accent,"#ffffff",.65));g.setColorAt(1,QColor(main))
        p.setPen(QPen(QColor(light if self.isEnabled() else "#494b50"),1))
        liquid=self.mode=="liquid" and self.isEnabled()
        p.setBrush(QColor("#181221") if liquid else g if self.isEnabled() else QColor("#222427"))
        p.drawEllipse(QPointF(),52,52)
        if liquid:
            clip=QPainterPath();clip.addEllipse(QRectF(-51,-51,102,102))
            p.save();p.setClipPath(clip)
            # The fill follows the actual displayed Windows volume, including mute.
            if v:
                surface=52-104*v/100
                amp=3.2*min(1,v/12,(100-v)/12) if self.motion else 0
                for layer in (1,0):
                    path=QPainterPath(QPointF(-54,54))
                    for x in range(-54,55,3):
                        path.lineTo(x,surface+sin(x/17+self.phase*2.4+layer*2.3)*amp+(2 if layer else 0))
                    path.lineTo(54,54);path.closeSubpath()
                    grad=QLinearGradient(0,surface,0,52)
                    top=QColor(light if layer else main);top.setAlpha(145 if layer else 245)
                    grad.setColorAt(0,top);grad.setColorAt(1,QColor(dark))
                    p.fillPath(path,grad)
            p.restore()
        p.setPen(QColor("#f3eaff" if liquid else "#221333" if self.isEnabled() else "#96999e"))
        f=QFont("Segoe UI");f.setPixelSize(28);f.setBold(True);p.setFont(f)
        p.drawText(QRectF(-52,-52,104,104),Qt.AlignmentFlag.AlignCenter,str(v)+"%" if self.isEnabled() else "—")
        p.end()

class Sleeve(QLabel):
    """Artwork with an optional turntable, tied to the actual playback state."""
    activated=Signal()
    def __init__(self,glyph="♪"):
        super().__init__()
        self._album=None;self._label_art=None;self._fallback=glyph
        self.mode="vinyl";self.accent="#a46bff";self.motion=True
        self.on=False;self.angle=0.;self.arm=0.;self.last=monotonic()
        self.rhythm_halo=True;self.cover_motion=True;self.levels=[];self.cover_alpha=1.
        self.spider_music=False;self.spider_strength=75
        self.anim=QTimer(self);self.anim.setInterval(50);self.anim.timeout.connect(self.frame)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName("Capa da música; reproduzir ou pausar")
        self.setToolTip("Clique para reproduzir ou pausar")
    def setText(self,text):
        self._fallback=text;self._album=None;self._label_art=None;self.cover_alpha=1.;self.sync()
    def setPixmap(self,pix):
        self._album=QPixmap(pix)
        self._label_art=pix.scaled(96,96,Qt.AspectRatioMode.KeepAspectRatioByExpanding,Qt.TransformationMode.SmoothTransformation)
        self.cover_alpha=0. if self.cover_motion and self.isVisible() else 1.
        self.sync()
    def set_levels(self,levels):
        self.levels=levels
        if (self.rhythm_halo or self.spider_music) and self.isVisible():self.update()
    def configure(self,mode,accent,motion,halo=True,cover_motion=True,spider_music=False,spider_strength=75):
        self.mode=mode;self.accent=accent;self.motion=bool(motion)
        self.rhythm_halo=bool(halo);self.cover_motion=bool(cover_motion)
        self.spider_music=spider_music;self.spider_strength=spider_strength
        if not self.cover_motion:self.cover_alpha=1.
        if not self.motion:self.arm=float(self.on)
        self.sync()
    def set_playing(self,on):
        if self.on==bool(on):return
        self.on=bool(on)
        if not self.motion:self.arm=float(self.on)
        self.sync()
    def sync(self):
        if self.isVisible() and ((self.mode=="vinyl" and self.motion and (self.on or abs(self.arm-float(self.on))>.01)) or self.cover_alpha<1.):
            if not self.anim.isActive():
                self.last=monotonic();self.anim.start()
        else:self.anim.stop()
        self.update()
    def showEvent(self,e):
        super().showEvent(e);self.sync()
    def hideEvent(self,e):
        self.anim.stop();super().hideEvent(e)
    def frame(self):
        now=monotonic();dt=min(.15,max(0,now-self.last));self.last=now
        if self.mode=="vinyl" and self.motion:
            if self.on:self.angle=(self.angle+dt*70)%360
            goal=float(self.on);self.arm+=(goal-self.arm)*min(1,dt*8)
            if abs(goal-self.arm)<.015:self.arm=goal
        self.cover_alpha=min(1.,self.cover_alpha+dt*3.5)
        self.sync()
    def mousePressEvent(self,e):
        if e.button()==Qt.MouseButton.LeftButton:self.activated.emit();e.accept()
        else:super().mousePressEvent(e)
    def draw_cover(self,p,rect,radius,art):
        path=QPainterPath();path.addRoundedRect(rect,radius,radius)
        p.save();p.setClipPath(path)
        if art is not None and not art.isNull():
            pic=art.scaled(round(rect.width()),round(rect.height()),Qt.AspectRatioMode.KeepAspectRatioByExpanding,Qt.TransformationMode.SmoothTransformation)
            if self.cover_alpha<1.:
                p.fillRect(rect,QColor("#1b1326"))
                p.setOpacity(self.cover_alpha)
            p.drawPixmap(round(rect.center().x()-pic.width()/2),round(rect.center().y()-pic.height()/2),pic)
        else:
            c=QLinearGradient(rect.topLeft(),rect.bottomRight());c.setColorAt(0,mix(self.accent,"#15101f",.40));c.setColorAt(1,QColor("#151019"))
            p.fillRect(rect,c)
            font=QFont("Segoe UI Symbol");font.setPixelSize(round(rect.width()*.35));p.setFont(font);p.setPen(QColor("#cfc6df"))
            p.drawText(rect,Qt.AlignmentFlag.AlignCenter,"♫")
        p.restore()
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if self.mode=="square":
            self.draw_cover(p,QRectF(self.rect()).adjusted(2,2,-2,-2),17,self._album);p.end();return
        side=min(self.width(),self.height())
        p.translate((self.width()-side)/2,(self.height()-side)/2);p.scale(side/192,side/192)
        cx,cy,r=88,98,74
        if self.rhythm_halo and self.on and self.levels:
            # Circular history of the actual time-domain peaks.
            for i,level in enumerate(self.levels):
                a=i*6.283185/max(1,len(self.levels))-1.57
                if level<.008:continue
                col=QColor(shades(self.accent)[1]);col.setAlpha(round(100+140*level))
                p.setPen(QPen(col,2.2,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(cx+78*cos(a),cy+78*sin(a)),QPointF(cx+(79+level*12)*cos(a),cy+(79+level*12)*sin(a)))
        # Dark vinyl with a softly tinted halo and concentric recording grooves.
        halo=QRadialGradient(cx,cy,91)
        c=QColor(self.accent);c.setAlpha(75);halo.setColorAt(0,c);halo.setColorAt(.84,c);c.setAlpha(0);halo.setColorAt(1,c)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(halo);p.drawEllipse(QPointF(cx,cy),91,91)
        disc=QRadialGradient(cx-18,cy-20,110)
        disc.setColorAt(0,QColor("#343038"));disc.setColorAt(.65,QColor("#141316"));disc.setColorAt(1,QColor("#08080b"))
        p.setBrush(disc);p.setPen(QPen(QColor("#45404d"),1));p.drawEllipse(QPointF(cx,cy),r,r)
        p.save();p.translate(cx,cy);p.rotate(self.angle)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for j in range(43,74,3):
            p.setPen(QPen(QColor(120,111,139,38 if j%2 else 57),.8));p.drawEllipse(QPointF(0,0),j,j)
        for j in range(48,73,5):
            p.setPen(QPen(QColor(182,172,201,29),2))
            p.drawArc(QRectF(-j,-j,2*j,2*j),30*16,41*16)
            p.drawArc(QRectF(-j,-j,2*j,2*j),207*16,28*16)
        if self.spider_music:paint_record_web(p,self.levels if self.on else [],self.spider_strength)
        cover=QRectF(-39,-39,78,78);self.draw_cover(p,cover,39,self._label_art)
        p.setPen(QPen(QColor(255,255,255,40),1));p.setBrush(Qt.BrushStyle.NoBrush);p.drawEllipse(cover)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#15121a"));p.drawEllipse(QPointF(0,0),3,3)
        p.restore()
        # The tonearm travels over the grooves only while playing.
        pivot=QPointF(174,23);theta=.05+.71*self.arm
        tip=QPointF(pivot.x()-sin(theta)*120,pivot.y()+cos(theta)*120)
        p.setPen(QPen(QColor(0,0,0,145),9,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap));p.drawLine(pivot+QPointF(2,3),tip+QPointF(2,3))
        steel=QLinearGradient(pivot,tip);steel.setColorAt(0,QColor("#b1a9c2"));steel.setColorAt(.5,QColor("#615b6c"));steel.setColorAt(1,QColor("#91879f"))
        p.setPen(QPen(steel,5,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap));p.drawLine(pivot,tip)
        p.setPen(QPen(QColor("#38333e"),2));p.setBrush(QColor("#8a8196"));p.drawEllipse(pivot,9,9)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#443b50"));p.drawEllipse(tip,6,6)
        p.setBrush(QColor(self.accent));p.drawEllipse(tip,3,3)
        p.end()

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QMenu
from modules.peaks import Peaks

class Wave(QLabel):
    levels_changed=Signal(object)
    def __init__(self):
        super().__init__()
        self.setFixedHeight(39)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.accent="#a46bff"
        self.mode="bars";self.sensitivity=55;self.spider=False;self.spider_strength=75
        self.meter=Peaks()
        self.clock=QTimer(self)
        self.clock.timeout.connect(self.frame)
        self.setToolTip("Clique para escolher a fonte de áudio")
        self.setAccessibleName("Fonte das ondas de áudio")
    def configure(self,mode,accent,sensitivity=55,spider=False,spider_strength=75):
        self.mode=mode;self.accent=accent;self.sensitivity=sensitivity;self.spider=spider;self.spider_strength=spider_strength;self.setVisible(mode!="off");self.update()
    def levels(self,count=32):
        return audio_levels(list(self.meter.samples),count,self.sensitivity)
    def frame(self):
        self.setToolTip(self.meter.state+" • Clique para escolher a fonte")
        self.levels_changed.emit(self.levels(60));self.update()
    def playing(self,on):
        if on==self.meter.playing:return
        self.meter.playing=on
        if on:
            self.meter.start();self.clock.start(40)
        else:
            self.clock.stop();self.meter.samples.clear();self.levels_changed.emit([]);self.update()
    def mousePressEvent(self,e):
        menu=QMenu(self)
        menu.setStyleSheet("QMenu{background:#191b1d;color:white;padding:6px}QMenu::item{padding:8px 15px}QMenu::item:selected{background:#513777}")
        for name in ("",)+self.meter.names:
            action=menu.addAction(name or "Automático • navegadores")
            action.setCheckable(True);action.setChecked(self.meter.source==name)
            action.setData(name)
        action=menu.exec(e.globalPosition().toPoint())
        if action:
            self.meter.source=action.data() or ""
            self.meter.samples.clear()
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w=self.width();mid=self.height()/2
        main,light,dark=shades(self.accent)
        values=self.levels(32)
        if self.mode=="off":p.end();return
        if self.mode=="bars":
            # Recent time-domain peaks, not fabricated FFT frequency bins.
            count=32;levels=values
            step=w/count;tips=[]
            for i,v in enumerate(levels):
                height=2+(self.height()-6)*v
                x=i*step+1;y=self.height()-height-2
                tips.append(QPointF(x+max(2,step-4)/2,y))
                rect=QRectF(x,y,max(2,step-4),height)
                g=QLinearGradient(x,y,x,self.height())
                g.setColorAt(0,QColor(light));g.setColorAt(.45,QColor(main));g.setColorAt(1,QColor(dark))
                if height>4:
                    glow=QColor(main);glow.setAlpha(35)
                    p.setPen(Qt.PenStyle.NoPen);p.setBrush(glow);p.drawRoundedRect(rect.adjusted(-1,-1,1,1),3,3)
                p.setPen(Qt.PenStyle.NoPen);p.setBrush(g if v>.0001 else QColor(124,112,150,48));p.drawRoundedRect(rect,2,2)
            if self.spider and max(levels,default=0)>.01:
                # Fine connecting silk strands follow the actual peak contour.
                col=QColor("#aabcf0");col.setAlpha(round(155*self.spider_strength/100))
                p.setPen(QPen(col,1,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
                for i in range(1,len(tips)):
                    if levels[i]>.01 or levels[i-1]>.01:
                        p.drawLine(tips[i-1],tips[i])
                p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#ffd1da"))
                for i,v in enumerate(levels):
                    if v>.38:p.drawEllipse(tips[i],1.6,1.6)
            p.end();return
        if not values or max(values)<.001:
            p.setPen(QPen(QColor(dark),1))
            p.drawLine(QPointF(0,mid),QPointF(w,mid))
            p.end()
            return
        levels=values
        for layer in range(2):
            path=QPainterPath(QPointF(0,mid))
            prior=mid
            for j in range(1,32):
                idx=max(0,j-layer)
                amplitude=levels[idx]
                y=mid+(-1 if (j+layer)%2 else 1)*amplitude*(mid-3)*(1-.25*layer)
                x=w*j/31
                dx=w/62
                path.cubicTo(x-dx,prior,x-dx,y,x,y)
                prior=y
            if layer==0:
                glow=QColor(main);glow.setAlpha(22);p.setPen(QPen(glow,3.5));p.drawPath(path)
            tint=QColor("#90b9fe" if self.spider and layer else light);tint.setAlpha([225,85][layer]);p.setPen(QPen(tint,[1.55,1.0][layer]))
            p.drawPath(path)
        p.end()
