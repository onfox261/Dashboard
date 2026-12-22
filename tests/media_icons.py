from tests.test_mixer_ui import QApplication,Dashboard,QFontDatabase
from pathlib import Path
app=QApplication([])
for f in ['segoeui','segoeuib','segmdl2']:QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+f+'.ttf')
app.setStyleSheet(Path('ui/theme.qss').read_text(encoding='utf-8-sig'))
calls=[]
class Panel(Dashboard):
    def submit(self,key,fn,*args):calls.append(args)
    def timer(self,*args):pass
p=Panel();p.resize(1366,768);p.show()
s=dict(app='music.youtube.com',title='Teste',artist='Teste',status='PLAYING',position=45,duration=160)
for state,tip in [('PLAYING','Pausar'),('PAUSED','Reproduzir')]:
    s['status']=state
    p.render_media(dict(sessions=[s]))
    app.processEvents()
    assert p.media_buttons[1].toolTip()==tip
    assert p.media_buttons[1].height()==54
    for b,act in zip(p.media_buttons,['previous','toggle','next']):
        b.click()
        assert calls[-1]==(s['app'],act)
    assert p.width()==1366 and p.height()==768
p.close()
print('PASS')
