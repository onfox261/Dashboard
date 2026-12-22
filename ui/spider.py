"""Native silk geometry. Static strands are rasterized once at double resolution."""
from functools import lru_cache
from math import sin, cos, pi
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPen, QPainter, QPainterPath, QImage, QRadialGradient

def point(x,y,r,a):
    return QPointF(x+r*cos(a),y+r*sin(a))

def tint(color,alpha):
    c=QColor(color)
    c.setAlpha(max(0,min(255,round(alpha))))
    return c

def _pen(color,opacity,width):
    return QPen(tint(color,opacity),width,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap)

def _dew(p,pos,size,brightness):
    glow=QRadialGradient(pos,size*2.5)
    glow.setColorAt(0,tint("#bde4ff",brightness*.72))
    glow.setColorAt(1,tint("#638de5",0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(glow)
    p.drawEllipse(pos,size*2.5,size*2.5)
    p.setPen(_pen("#cfeaff",brightness*.6,.55))
    p.setBrush(tint("#7097ce",brightness*.43))
    p.drawEllipse(pos,size,size)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(tint("#effaff",brightness))
    p.drawEllipse(pos-QPointF(size*.26,size*.35),size*.44,size*.39)

def _strand(p,end,alpha):
    normal=QPointF(-end.y(),end.x())/max(1,end.manhattanLength())
    p.setPen(_pen("#7397e6",alpha*.17,3.2))
    p.drawLine(QPointF(),end)
    for sign in (-1,1):
        path=QPainterPath(QPointF())
        for j in range(1,85):
            t=j/84
            path.lineTo(end*t+normal*(sign*.92*sin(16*pi*t)))
        p.setPen(_pen("#adcbff" if sign<0 else "#f7eaee",alpha*.82,.54))
        p.drawPath(path)
    p.setPen(_pen("#f0f6ff",alpha*.65,.42))
    p.drawLine(QPointF(),end)

@lru_cache(maxsize=1)
def _silk_tile():
    image=QImage(600,600,QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    p=QPainter(image)
    p.scale(2,2)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(Qt.BrushStyle.NoBrush)
    rays=[]
    drops=[]
    try:
        for i in range(10):
            angle=i*pi/18+.027*sin(i*2.7)
            ray=point(0,0,276+19*cos(i*1.91),angle)
            rays.append(ray)
            _strand(p,ray,105 if i%3==1 else 61)
        for turn in range(1,11):
            for j in range(9):
                q=.024+(turn+j/36)*.085
                a=rays[j]*q
                b=rays[j+1]*(q+.085/36)
                knot=(a+b)*(.437+.012*sin(j*2.1+turn))
                curve=QPainterPath(a)
                curve.quadTo(knot,b)
                alpha=(94 if turn%3==0 else 69)*(1-.56*q)
                p.setPen(_pen("#d1e3ff",alpha,1.05 if turn%3==0 else .78))
                p.drawPath(curve)
                if (turn*7+j*3)%11==0 and turn>2:
                    drops.append((curve.pointAtPercent(.43),1.4+.8*sin(turn+j)**2))
                if (turn+j)%4==0:
                    p.setPen(_pen("#d7e8ff",90,1.35))
                    p.drawPoint(a)
    finally:
        p.end()
    return image,tuple(rays),tuple(drops)

def _corners(w,h):
    radius=min(w,h)*.37
    return ((2,2,radius,0,0,1.),(w-2,h-2,radius*1.05,pi,2.2,1.),
            (w-2,2,radius*.72,pi/2,4.3,.73))

def web_anchors(w,h):
    """Three silk junctions per corner, returned in panel coordinates."""
    _,rays,_=_silk_tile()
    return tuple(QPointF(x,y)+QPointF(ray.x()*cos(a)-ray.y()*sin(a),
                                       ray.x()*sin(a)+ray.y()*cos(a))*(r/300*(.024+(9+j/36)*.085))
                 for x,y,r,a,_,_ in _corners(w,h) for j in (1,4,8)
                 for ray in (rays[j],))

def corner_web(p,x,y,r,angle,phase,strength,animated):
    if strength<=0 or r<=0:return
    image,rays,drops=_silk_tile()
    p.save()
    p.setOpacity(min(1.,strength)*p.opacity())
    p.translate(x,y)
    p.rotate(angle*180/pi)
    p.scale(r/300,r/300)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.drawImage(QRectF(0,0,300,300),image)
    for k,(pos,size) in enumerate(drops):
        gleam=(.5+.5*sin(phase*2.45+k*2.27))**5 if animated else .28
        _dew(p,pos,size,110+140*gleam)
        if gleam>.46:
            p.setPen(_pen("#d8f2ff",gleam*168,.65))
            for delta in (QPointF(4,0),QPointF(0,6)):
                p.drawLine(pos-delta*gleam,pos+delta*gleam)
    if animated:
        cycle=phase*.41
        u=cycle%1
        ray=rays[1+(int(cycle)*3)%8]
        for k in range(6):
            a=max(0.,u-k*.03)
            b=max(0.,a-.03)
            fade=(1-k/6)*sin(pi*u)**.6
            p.setPen(_pen("#ed5a7c",fade*120,3.4))
            p.drawLine(ray*b,ray*a)
            p.setPen(_pen("#edf6ff",fade*245,1.12))
            p.drawLine(ray*b,ray*a)
        _dew(p,ray*u,1.7,235*sin(pi*u))
    p.restore()

def paint_background_webs(p,w,h,phase,strength,animated):
    if strength<=0:return
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    for x,y,r,a,offset,scale in _corners(w,h):
        corner_web(p,x,y,r,a,phase+offset,strength*scale/100,animated)
    p.restore()

@lru_cache(maxsize=1)
def _grooves():
    # A single unbroken four-turn spiral, kept outside the album label.
    rays=tuple(point(0,0,1,2*pi*i/16+.022*sin(i*4.3)) for i in range(16))
    path=QPainterPath(rays[0]*43)
    for j in range(64):
        a=rays[j%16]*(43+27*j/64)
        b=rays[(j+1)%16]*(43+27*(j+1)/64)
        path.quadTo((a+b)*.46,b)
    return rays,path

def paint_record_web(p,levels,strength):
    """A continuous spiral and pulses based solely on measured session peaks."""
    if strength<=0:return
    rays,path=_grooves()
    data=list(levels or ())
    p.save()
    p.setOpacity(p.opacity()*min(1.,strength/100))
    p.setBrush(Qt.BrushStyle.NoBrush)
    peak=max(data,default=0.)
    p.setPen(_pen("#ff557b",28+peak*60,2))
    p.drawPath(path)
    p.setPen(_pen("#c7deff",85+peak*110,.77))
    p.drawPath(path)
    for i,ray in enumerate(rays):
        v=data[i*len(data)//16] if data else 0.
        p.setPen(_pen("#cde6ff",65+v*135,.78+v*.8))
        p.drawLine(ray*42,ray*71)
        if i%4==1 or v>.38:
            pos=ray*(43+27*(i+16*((i*3)%4))/64)
            _dew(p,pos,.92+v,152+v*100)
    p.restore()
