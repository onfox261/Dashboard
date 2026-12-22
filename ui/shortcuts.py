"""Compact app dock and a configurable list of local/web destinations."""
from PySide6.QtCore import Qt,QFileInfo,QSize,QRectF,QPointF
from PySide6.QtGui import QColor,QIcon,QPixmap,QImage,QPainter,QPen,QPainterPath,QLinearGradient
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QToolButton,QScrollArea,
    QPushButton,QFileIconProvider,QListWidget,QListWidgetItem,QAbstractItemView,QLabel,
    QComboBox,QCheckBox,QInputDialog,QFileDialog,QDialog,QLineEdit,QMessageBox,QSizePolicy)
from modules import shortcuts
from ui.studio import GlassCard,youtube_music_icon,whatsapp_icon,spotify_icon

def painted_icon(key):
    if key=="youtube_music":return QIcon(youtube_music_icon(32))
    if key=="whatsapp":return QIcon(whatsapp_icon(32))
    if key=="spotify":return QIcon(spotify_icon(32))
    pix=QPixmap(96,96);pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.scale(3,3)
    p.setPen(Qt.PenStyle.NoPen)
    if key=="instagram":
        g=QLinearGradient(0,32,32,0)
        for n,c in [(0,"#ffd365"),(.32,"#fa6a3b"),(.59,"#dd3286"),(1,"#6846e6")]:g.setColorAt(n,QColor(c))
        p.setBrush(g);p.drawRoundedRect(QRectF(2,2,28,28),7,7)
        p.setPen(QPen(QColor("white"),2.1));p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(8,8,16,16),4.6,4.6);p.drawEllipse(QRectF(12,12,8,8))
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("white"));p.drawEllipse(QPointF(21,11),1.3,1.3)
    elif key=="discord":
        p.setBrush(QColor("#5865f2"));p.drawRoundedRect(QRectF(2,2,28,28),8,8)
        p.setBrush(QColor("white"))
        body=QPainterPath(QPointF(9,10));body.cubicTo(13,8,19,8,23,10)
        body.cubicTo(26,13,27,17,26,21);body.lineTo(21,23);body.lineTo(19,20)
        body.cubicTo(17,21,15,21,13,20);body.lineTo(11,23);body.lineTo(6,21)
        body.cubicTo(5,17,6,13,9,10);body.closeSubpath();p.drawPath(body)
        p.setBrush(QColor("#5865f2"));p.drawEllipse(QPointF(12,16),1.7,2.0);p.drawEllipse(QPointF(20,16),1.7,2.0)
    elif key=="steam":
        g=QLinearGradient(0,0,32,32);g.setColorAt(0,QColor("#152136"));g.setColorAt(1,QColor("#267ab8"))
        p.setBrush(g);p.drawEllipse(QRectF(2,2,28,28))
        p.setPen(QPen(QColor("white"),2.5,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush);p.drawEllipse(QRectF(17,7,10,10));p.drawLine(QPointF(18.5,16),QPointF(11,22))
        p.drawLine(QPointF(2.8,19),QPointF(11,22));p.drawEllipse(QRectF(7.5,19,7,7))
    else:
        p.setBrush(QColor("#34284e"));p.drawRoundedRect(QRectF(2,2,28,28),7,7)
        p.setPen(QPen(QColor("#d9c7ff"),1.7));p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QRectF(7,7,18,18));p.drawEllipse(QRectF(12,7,8,18))
        p.drawLine(QPointF(7,16),QPointF(25,16))
    p.end();pix.setDevicePixelRatio(3)
    return QIcon(pix)

def native_icon(path):
    """Ask the Windows shell for the associated icon, including .lnk files."""
    import ctypes as c
    from ctypes import wintypes as w
    class Info(c.Structure):
        _fields_=[("hIcon",w.HICON),("iIcon",c.c_int),("dwAttributes",w.DWORD),
                  ("szDisplayName",w.WCHAR*260),("szTypeName",w.WCHAR*80)]
    info=Info()
    try:
        get=c.windll.shell32.SHGetFileInfoW
        get.argtypes=[w.LPCWSTR,w.DWORD,c.POINTER(Info),w.UINT,w.UINT]
        get.restype=c.c_size_t
        if not get(path,0,c.byref(info),c.sizeof(info),0x100) or not info.hIcon:return QIcon()
        image=QImage.fromHICON(info.hIcon)
        return QIcon(QPixmap.fromImage(image)) if not image.isNull() else QIcon()
    except (OSError,ValueError,TypeError,AttributeError):return QIcon()
    finally:
        if info.hIcon:
            destroy=c.windll.user32.DestroyIcon
            destroy.argtypes=[w.HICON];destroy.restype=w.BOOL
            destroy(info.hIcon)

class Icons:
    def __init__(self,installed):
        self.installed=installed
        self.provider=QFileIconProvider()
        self.cache={}
    def icon(self,entry):
        kind,target=shortcuts.resolve(entry,self.installed)
        key=(entry["kind"],entry["target"],kind,target)
        if key in self.cache:return self.cache[key]
        icon=QIcon()
        if kind=="file" and target:
            icon=native_icon(target)
            if icon.isNull() and entry["kind"]!="preset":icon=self.provider.icon(QFileInfo(target))
        if icon.isNull():
            icon=painted_icon(entry["target"] if entry["kind"]=="preset" else "web")
        self.cache[key]=icon
        return icon

class ShortcutDock(GlassCard):
    def __init__(self,installed,edit_callback):
        super().__init__(radius=23)
        self.setObjectName("shortcutDock")
        self.installed=installed;self.icons=Icons(installed)
        self.entries=[];self.edit_callback=edit_callback
        self.setFixedHeight(64)
        row=QHBoxLayout(self);row.setContentsMargins(8,5,8,5);row.setSpacing(7)
        self.scroll=QScrollArea();self.scroll.setWidgetResizable(True)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.content=QWidget();self.contents=QHBoxLayout(self.content)
        self.contents.setContentsMargins(0,0,0,0);self.contents.setSpacing(4)
        self.scroll.setWidget(self.content);row.addWidget(self.scroll,1)
        edit=QToolButton();edit.setText("+");edit.setFixedSize(38,38)
        edit.setAccessibleName("Configurar atalhos");edit.setToolTip("Adicionar e organizar atalhos")
        edit.setCursor(Qt.CursorShape.PointingHandCursor);edit.clicked.connect(lambda:edit_callback())
        edit.setStyleSheet("QToolButton{background:rgba(255,255,255,24);border-radius:12px;font-size:25px;}QToolButton:hover{background:rgba(255,255,255,49);}")
        row.addWidget(edit)
    def set_entries(self,entries,visible=True):
        self.entries=shortcuts.normalize(entries)
        while self.contents.count():
            item=self.contents.takeAt(0)
            if item.widget():
                widget=item.widget();widget.hide();widget.setParent(None);widget.deleteLater()
        self.contents.addStretch()
        for entry in self.entries:
            btn=QToolButton();btn.setObjectName("quickApp")
            btn.setFixedSize(74,45)
            btn.setIcon(self.icons.icon(entry));btn.setIconSize(QSize(26,26))
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setText(entry["name"]);btn.setToolTip(entry["name"]);btn.setAccessibleName("Abrir "+entry["name"])
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet("QToolButton{background:transparent;border:0;border-radius:10px;font-size:11px;padding:1px;}QToolButton:hover{background:rgba(255,255,255,26);}QToolButton:pressed{background:rgba(255,255,255,44);}")
            btn.setText(btn.fontMetrics().elidedText(entry["name"],Qt.TextElideMode.ElideRight,70))
            btn.clicked.connect(lambda checked=False,e=entry:self.open(e))
            self.contents.addWidget(btn)
        self.contents.addStretch()
        self.content.setMinimumWidth(len(self.entries)*78+4 if self.entries else 70)
        self.setFixedWidth(max(192,min(1060,len(self.entries)*78+70)))
        self.setVisible(bool(visible))
        self.update()
    def open(self,entry):
        try:shortcuts.launch(entry,self.installed)
        except (OSError,ValueError) as exc:
            QMessageBox.warning(self,"Atalho indisponível",f'Não foi possível abrir {entry["name"]}.\n{exc}')

class ShortcutPage(QWidget):
    def __init__(self,entries,installed,visible,parent=None):
        super().__init__(parent)
        self.setObjectName("shortcutPage")
        self.installed=installed;self.icons=Icons(installed)
        layout=QVBoxLayout(self);layout.setContentsMargins(10,12,10,8);layout.setSpacing(9)
        self.visible=QCheckBox("Mostrar barra de atalhos")
        self.visible.setChecked(visible);layout.addWidget(self.visible)
        layout.addWidget(QLabel("Arraste os aplicativos para alterar a ordem."))
        self.list=QListWidget();self.list.setObjectName("shortcutList")
        self.list.setIconSize(QSize(26,26));self.list.setMinimumHeight(235)
        self.list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        layout.addWidget(self.list,1)
        self.set_entries(entries)
        tools=QHBoxLayout()
        for text,fn in [("↑",lambda:self.move(-1)),("↓",lambda:self.move(1)),("Renomear",self.rename),("Remover",self.remove)]:
            b=QPushButton(text);b.clicked.connect(fn);tools.addWidget(b)
        layout.addLayout(tools)
        presets=QHBoxLayout();self.combo=QComboBox()
        self.combo.setStyleSheet("QComboBox{background:#30283e;color:white;border:1px solid #493d5c;padding:8px;border-radius:8px;}QComboBox QAbstractItemView{background:#30283e;color:white;selection-background-color:#523778;}")
        for key,(name,_,_) in shortcuts.PRESETS.items():
            e=shortcuts.preset(key);self.combo.addItem(self.icons.icon(e),name,key)
        presets.addWidget(self.combo,1)
        add=QPushButton("Adicionar");add.clicked.connect(lambda:self.add_entry(shortcuts.preset(self.combo.currentData())));presets.addWidget(add)
        layout.addLayout(presets)
        row=QHBoxLayout()
        for text,func in [("Apps instalados",self.pick_installed),("Arquivo",self.pick_file),("Link web",self.pick_url)]:
            b=QPushButton(text);b.clicked.connect(func);row.addWidget(b)
        layout.addLayout(row)
        restore=QPushButton("Restaurar atalhos padrão");restore.clicked.connect(lambda:self.set_entries(shortcuts.defaults()));layout.addWidget(restore)

    def add_entry(self,entry,select=True):
        if self.list.count()>=shortcuts.MAX_SHORTCUTS:
            QMessageBox.information(self,"Atalhos","Limite de 32 atalhos.");return
        if any(self.list.item(i).data(Qt.ItemDataRole.UserRole)==entry for i in range(self.list.count())):
            return
        item=QListWidgetItem(self.icons.icon(entry),entry["name"])
        item.setData(Qt.ItemDataRole.UserRole,dict(entry))
        kind,target=shortcuts.resolve(entry,self.installed)
        item.setToolTip(str(target or "Aplicativo não encontrado"))
        item.setSizeHint(QSize(0,36));self.list.addItem(item)
        if select:self.list.setCurrentItem(item)

    def set_entries(self,items):
        self.list.clear()
        for entry in shortcuts.normalize(items):self.add_entry(entry,False)
    def values(self):
        return shortcuts.normalize([self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())])
    def move(self,delta):
        i=self.list.currentRow();new=i+delta
        if i>=0 and 0<=new<self.list.count():
            item=self.list.takeItem(i);self.list.insertItem(new,item);self.list.setCurrentRow(new)
    def remove(self):
        i=self.list.currentRow()
        if i>=0:self.list.takeItem(i)
    def rename(self):
        item=self.list.currentItem()
        if item is None:return
        entry=dict(item.data(Qt.ItemDataRole.UserRole))
        name,ok=QInputDialog.getText(self,"Renomear atalho","Nome",text=entry["name"])
        if ok and name.strip():
            entry["name"]=name.strip()[:48];item.setText(entry["name"]);item.setData(Qt.ItemDataRole.UserRole,entry)
    def pick_file(self):
        path,_=QFileDialog.getOpenFileName(self,"Escolher aplicativo ou atalho","","Aplicativos e atalhos (*.exe *.lnk *.url)")
        if path and shortcuts.valid_file(path):
            from pathlib import Path
            self.add_entry({"kind":"file","target":path,"name":Path(path).stem})
    def pick_url(self):
        url,ok=QInputDialog.getText(self,"Link web","Endereço (https://...)")
        if not ok:return
        url=url.strip()
        if not shortcuts.valid_url(url):
            QMessageBox.warning(self,"Endereço inválido","Use um endereço http:// ou https://.");return
        from urllib.parse import urlsplit
        name,ok=QInputDialog.getText(self,"Nome do atalho","Nome",text=urlsplit(url).hostname)
        if ok and name.strip():self.add_entry({"kind":"url","target":url,"name":name.strip()[:48]})
    def pick_installed(self):
        dialog=QDialog(self);dialog.setWindowTitle("Aplicativos do menu Iniciar");dialog.resize(460,480)
        v=QVBoxLayout(dialog)
        search=QLineEdit();search.setPlaceholderText("Pesquisar aplicativo");v.addWidget(search)
        items=QListWidget();items.setIconSize(QSize(24,24));v.addWidget(items,1)
        for entry in self.installed:
            item=QListWidgetItem(self.icons.icon(entry),entry["name"])
            item.setData(Qt.ItemDataRole.UserRole,entry);items.addItem(item)
        def filter_items(text):
            for i in range(items.count()):
                item=items.item(i);item.setHidden(text.casefold() not in item.text().casefold())
        search.textChanged.connect(filter_items)
        add=QPushButton("Adicionar aplicativo");add.clicked.connect(lambda:dialog.accept() if items.currentItem() and not items.currentItem().isHidden() else None)
        items.itemDoubleClicked.connect(lambda _:dialog.accept());v.addWidget(add)
        if dialog.exec()==QDialog.DialogCode.Accepted and items.currentItem():
            self.add_entry(items.currentItem().data(Qt.ItemDataRole.UserRole))
