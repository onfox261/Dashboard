"""Teste de tela por Qt, sem abrir janela."""
def snapshot():
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication.instance() or QGuiApplication([])
    primary = app.primaryScreen()
    return [{"name": s.name(), "width": s.geometry().width(),
             "height": s.geometry().height(), "primary": s == primary}
            for s in app.screens()]
