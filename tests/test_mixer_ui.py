"""UI regression: simulated snapshots, no changes to Windows audio."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFontDatabase
from ui.dashboard import Dashboard

def main():
    app=QApplication([])
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/segoeui.ttf")
    calls=[]
    class TestPanel(Dashboard):
        def submit(self,key,fn,*args):
            calls.append((key,args))
        def timer(self,*args):
            pass
    panel=TestPanel()
    sample={"available":True,"device":"Test","master":24,"muted":False,
        "sessions":[{"id":"steam","name":"steam.exe","volume":100,"muted":False}]}
    panel.render_audio(sample)
    assert panel.master.value()==24 and panel.audio_rows["steam"][1].value()==100
    assert not panel.master_mute.icon().isNull()
    panel.master_mute.click()
    panel.audio_rows["steam"][3].click()
    assert ("audio_action:master:mute",("master","mute",True)) in calls
    assert ("audio_action:steam:mute",("steam","mute",True)) in calls
    sample["muted"]=True
    sample["sessions"][0]["muted"]=True
    panel.render_audio(sample)
    assert panel.master.value()==0 and panel.master_val.text()=="0%"
    assert panel.audio_rows["steam"][1].value()==0 and panel.audio_rows["steam"][2].text()=="0%"
    assert panel.master_mute.property("muted")==True and panel.audio_rows["steam"][3].property("muted")==True
    panel.master_mute.click()
    panel.audio_rows["steam"][3].click()
    assert ("audio_action:master:mute",("master","mute",False)) in calls
    assert ("audio_action:steam:mute",("steam","mute",False)) in calls
    sample["muted"]=False
    sample["sessions"][0]["muted"]=False
    panel.render_audio(sample)
    assert panel.master.value()==24 and panel.audio_rows["steam"][1].value()==100
    assert panel.master_mute.property("muted")==False
    panel.close()
    print("PASS: mute/unmute icons, effective 0% and saved volume restoration")
if __name__=="__main__":
    main()
