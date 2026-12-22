from pathlib import Path
import struct
from PySide6.QtCore import Qt,QRectF,QPointF,QBuffer,QIODevice
from PySide6.QtGui import QImage,QPainter,QColor,QLinearGradient,QPen

root=Path(__file__).resolve().parents[1]
out=root/"assets"/"icons"
out.mkdir(parents=True,exist_ok=True)
def render(size):
    image=QImage(size,size,QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(size/256,size/256)
        g=QLinearGradient(24,10,240,250)
        g.setColorAt(0,QColor("#32234e"));g.setColorAt(.54,QColor("#171525"));g.setColorAt(1,QColor("#0b111d"))
        p.setBrush(g)
        p.setPen(QPen(QColor("#ad8df6"),4))
        p.drawRoundedRect(QRectF(10,10,236,236),54,54)
        p.setPen(QPen(QColor("#514363"),14,Qt.SolidLine,Qt.RoundCap))
        for x in (68,128,188):
            p.drawLine(QPointF(x,56),QPointF(x,200))
        for x,y,color in ((68,144,"#ae89ff"),(128,92,"#f2e4ff"),(188,162,"#ae89ff")):
            p.setPen(QPen(QColor(color),14,Qt.SolidLine,Qt.RoundCap))
            p.drawLine(QPointF(x,y),QPointF(x,200))
            p.setPen(Qt.NoPen);p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(x-21,y-12,42,24),10,10)
    return image
sizes=(16,24,32,48,64,128,256)
payloads=[]
for n in sizes:
    buf=QBuffer();buf.open(QIODevice.WriteOnly)
    img=render(n);assert img.save(buf,"PNG")
    payloads.append(bytes(buf.data()))
    if n==256:img.save(str(out/"dashboard.png"))
ico=bytearray(struct.pack("<HHH",0,1,len(sizes)))
offset=6+16*len(sizes)
for n,data in zip(sizes,payloads):
    ico+=struct.pack("<BBBBHHII",n%256,n%256,0,0,1,32,len(data),offset)
    offset+=len(data)
ico+=b"".join(payloads)
(out/"dashboard.ico").write_bytes(ico)
