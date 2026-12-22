from pathlib import Path
import sys
from PySide6.QtCore import QTimer, QLockFile
from PySide6.QtGui import QFontDatabase, QIcon
from PySide6.QtWidgets import QApplication,QSystemTrayIcon,QMenu,QStyle
from ui.dashboard import Dashboard
from modules import runtime
from modules.paths import ASSETS, state_root

def main():
    if sys.platform=="win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PCDashboard.Desktop")
    app=QApplication(sys.argv)
    icon=QIcon(str(ASSETS/"assets/icons/dashboard.ico"))
    app.setWindowIcon(icon)
    app.setStyle("Fusion")
    for f in ("segoeui.ttf","segoeuib.ttf","segmdl2.ttf"):
        QFontDatabase.addApplicationFont(str(Path("C:/Windows/Fonts")/f))
    app.setStyleSheet((Path(__file__).parent/"ui/theme.qss").read_text(encoding="utf-8-sig"))
    root=state_root()
    (root/"data").mkdir(parents=True,exist_ok=True)
    lock=QLockFile(str(root/"data"/"dashboard.lock"))
    smoke="--smoke" in sys.argv
    if not smoke and not lock.tryLock(0):
        return 0
    panel=Dashboard()
    panel.setWindowIcon(icon)
    if not smoke and QSystemTrayIcon.isSystemTrayAvailable():
        tray=QSystemTrayIcon(icon,panel)
        tray.setToolTip("PC Dashboard")
        menu=QMenu(panel)
        menu.addAction("Mostrar painel",panel.restore_from_tray)
        menu.addAction("Minimizar",panel.hide_to_tray)
        menu.addSeparator();menu.addAction("Fechar",panel.close)
        tray.setContextMenu(menu);panel.tray=tray;panel.tray_button.show()
        tray.activated.connect(lambda reason:panel.restore_from_tray() if reason in (QSystemTrayIcon.ActivationReason.Trigger,QSystemTrayIcon.ActivationReason.DoubleClick) else None)
        tray.show()
    target=runtime.choose_screen(app,panel.config.get("display","auto"))
    panel.resize(*runtime.window_size(panel.config))
    if "--windowed" in sys.argv or smoke or not panel.config.get("fullscreen",True):
        if not smoke and target is not None:
            panel.winId();panel.windowHandle().setScreen(target)
            area=target.availableGeometry()
            panel.move(area.x()+max(0,(area.width()-panel.width())//2),area.y()+max(0,(area.height()-panel.height())//2))
        panel.show()
    else:
        panel.winId()
        panel.windowHandle().setScreen(target)
        panel.setGeometry(target.geometry())
        panel.showFullScreen()
    if "--smoke" in sys.argv:
        def finish():
            try:
                dest=runtime.smoke_destination(root)
                if not panel.grab().save(str(dest)):
                    raise OSError(f"Falha ao salvar {dest}")
            except OSError as error:
                print(error,file=sys.stderr)
                panel.close()
                app.exit(1)
                return
            panel.close()
        QTimer.singleShot(4000,finish)
    result=app.exec()
    if not smoke:lock.unlock()
    return result

if __name__=="__main__":
    raise SystemExit(main())

