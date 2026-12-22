"""Original dorsal-view silk spider, drawn at a 21-pixel maximum radius."""
from math import cos, sin, pi
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QRadialGradient, QLinearGradient


def point(x, y):
    return QPointF(x, y)


def line(p, a, b, color, width):
    p.setPen(QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawLine(a, b)


def ellipse(p, x, y, rx, ry, brush):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(brush) if isinstance(brush, str) else brush)
    p.drawEllipse(point(x, y), rx, ry)


def joint(p, a, b, start, end):
    """Tapered, shaded leg segment with a cuticular ridge."""
    d = b-a
    length = max(.001, (d.x()**2+d.y()**2)**.5)
    n = point(-d.y()/length, d.x()/length)
    path = QPainterPath(a+n*start)
    path.lineTo(b+n*end)
    path.quadTo(b+d*.07, b-n*end)
    path.lineTo(a-n*start)
    path.quadTo(a-d*.04, a+n*start)
    g = QLinearGradient((a+b)*.5-n*start, (a+b)*.5+n*start)
    for at, color in [(0,"#11121b"),(.31,"#30303b"),(.48,"#91817c"),
                      (.7,"#463e43"),(1,"#171720")]:
        g.setColorAt(at,QColor(color))
    p.setPen(QPen(QColor("#18161e"), .35))
    p.setBrush(g)
    p.drawPath(path)
    # Fine highlight follows the long axis, tapering before the joint.
    line(p, a+d*.17-n*start*.26, b-d*.18-n*end*.26, "#b7a6a0", .23)


def shell(p, path, cx, cy, radius, colors):
    gradient = QRadialGradient(point(cx, cy), radius)
    for t,color in colors:
        gradient.setColorAt(t,QColor(color))
    p.setBrush(gradient)
    p.setPen(QPen(QColor("#6d656e"), .36))
    p.drawPath(path)


def draw_spider(p, phase, state):
    """Render a small, naturally proportioned spider in five existing states."""
    p.save()
    try:
        p.setRenderHint(QPainter.Antialiasing)
        sleep = state == "sleep"
        moving = state in ("walk", "climb")
        alert = state == "alert"
        beat = phase * (9 if state == "walk" else 7)
        breath = sin(phase*1.7)
        body_y = .23*cos(beat*2) if moving else .13*breath
        # Eight legs, each made of a femur, tibia and tapered tarsus.
        # Alternating groups of four stride in opposite phases.
        specs = [
            (2.4,-5.7, 6.6,-11.4, 11,-15, 10,-19),
            (3.8,-4.5, 10.2,-8.8, 16,-10.2, 18,-13.1),
            (4.2,-2.4, 12,-2.1, 16.8,1.8, 19,3.8),
            (3.3,-.4, 9.8,5.2, 13.2,11, 13.4,14.4),
        ]
        # Render far legs first, then the body on top of the attachment points.
        for side in (-1,1):
            for i,(ax,ay,kx,ky,mx,my,fx,fy) in enumerate(specs):
                t=beat+(i%2)*pi+(pi if side<0 else 0)
                stride = 1.8*sin(t) if moving else .25*breath
                lift = max(0,cos(t))*1.5 if moving else 0
                if sleep:
                    kx*=.74; mx*=.65; fx*=.57
                    ky=ky*.65+2; my=my*.59+3; fy=fy*.58+3
                elif alert and i<2:
                    kx+=.25
                    ky-=1.0
                    my-=.9+sin(phase*7)*.5
                    fy-=.65
                a=point(side*ax, ay+body_y)
                k=point(side*(kx-lift*.4), ky+stride*.35)
                m=point(side*(mx-lift*.65), my+stride*.7)
                f=point(side*(fx-lift), fy+stride)
                joint(p,a,k,1.05,.72)
                joint(p,k,m,.75,.46)
                joint(p,m,f,.46,.13)
                ellipse(p,k.x(),k.y(),.72,.65,"#65575b")
                ellipse(p,m.x(),m.y(),.43,.45,"#786a6c")
                for j in (.28,.56,.8):
                    h=k+(m-k)*j
                    line(p,h,h+point(side*.6,.5),"#75656a",.18)
        p.translate(0,body_y)
        # Narrow waist between cephalothorax and abdomen.
        ellipse(p,0,1.0,2.4,3.2,"#29212b")
        abdomen=QPainterPath(point(0,-.7))
        abdomen.cubicTo(point(5.6,-1),point(7.7,4),point(7,9))
        abdomen.cubicTo(point(6.5,14),point(2.8,16),point(0,16))
        abdomen.cubicTo(point(-3.5,16),point(-7.1,13),point(-7.1,8))
        abdomen.cubicTo(point(-7.7,3),point(-5.2,-1),point(0,-.7))
        shell(p,abdomen,-2,3.5,13,[(0,"#7e4346"),(.29,"#56282d"),(.59,"#34202b"),(.84,"#201b26"),(1,"#10101a")])
        # Subtle bilateral dark markings and warm copper flecks.
        p.setPen(Qt.NoPen)
        for side in (-1,1):
            for i in range(3):
                yy=3.2+i*3.25
                mark=QPainterPath(point(side*.65,yy))
                mark.cubicTo(point(side*2.6,yy-.9),point(side*4.4,yy+.6),point(side*4.8,yy+1.25))
                mark.cubicTo(point(side*3.2,yy+.65),point(side*2.0,yy+1.9),point(side*.65,yy+.65))
                p.setBrush(QColor(190,105,89,120-i*20));p.drawPath(mark)
        # Fine fixed stippling gives the abdomen a satin, textured finish.
        p.save()
        p.setClipPath(abdomen)
        for i in range(32):
            xx=sin(i*2.399)*5.4
            yy=2+(i*3.17)%12.8
            a=22+int(22*(.5+.5*cos(i*4.3)))
            ellipse(p,xx,yy,.14,.24,QColor(245,167,147,a))
        p.restore()
        ellipse(p,-3,2.0,1.4,.55,QColor(255,210,190,65))
        thorax=QPainterPath(point(0,-10))
        thorax.cubicTo(point(4,-10),point(5.6,-6.5),point(5,-3))
        thorax.cubicTo(point(4.2,.8),point(1.5,2.1),point(0,2.1))
        thorax.cubicTo(point(-3.2,1.8),point(-5.6,-1.8),point(-5.1,-5.5))
        thorax.cubicTo(point(-5,-8.5),point(-2.5,-10),point(0,-10))
        shell(p,thorax,-1.8,-6.8,9,[(0,"#92868b"),(.25,"#534953"),(.60,"#292731"),(1,"#16151f")])
        line(p,point(0,-6.7),point(0,-.1),"#685457",.42)
        # Tiny reflective eyes, not a human-like face.
        for side in (-1,1):
            ellipse(p,side*1.5,-8.2,.66,.69,"#100e13")
            ellipse(p,side*2.85,-7.6,.42,.46,"#100e13")
            if not sleep:
                ellipse(p,side*1.5-.13,-8.42,.24,.24,"#ffca9e" if alert else "#d5c4bd")
            joint(p,point(side*.9,-9.1),point(side*1.7,-11.5),.46,.2)
    finally:
        p.restore()
