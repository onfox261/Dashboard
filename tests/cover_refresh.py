from tests.test_mixer_ui import QApplication,Dashboard
from PySide6.QtCore import QBuffer,QIODevice
from PySide6.QtGui import QPixmap,QColor
app=QApplication([])
class Panel(Dashboard):
    def timer(self,*args):pass
    def submit(self,key,*args):
        if key.startswith("cover:"):self.last=key
def picture(color):
    pix=QPixmap(20,20);pix.fill(QColor(color))
    buf=QBuffer();buf.open(QIODevice.OpenModeFlag.WriteOnly)
    assert pix.save(buf,"PNG")
    return bytes(buf.data())
p=Panel()
red,blue=picture("red"),picture("blue")
def track(name):p.change_cover(("youtube",name,"artist","album"))
track("A");p.update_result(p.last,red,None)
assert p.cover_image==red
track("B");old=p.last
track("C");p.update_result(old,red,None)
assert not p.cover_image
p.update_result(p.last,b"",None)
assert p.cover_timer.isActive()
p.request_cover();p.update_result(p.last,red,None)
assert not p.cover_image
p.request_cover();p.update_result(p.last,blue,None)
assert p.cover_image==blue
p.update_result(old,red,None)
assert p.cover_image==blue
track("D");p.update_result(p.last,None,"timeout")
assert p.cover_timer.isActive()
p.change_cover(None);p.update_result(p.last,red,None)
assert not p.cover_image and not p.cover_timer.isActive()
p.close()
print("PASS")
