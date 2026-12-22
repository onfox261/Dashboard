from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QCheckBox,QLabel,
    QPushButton,QMenu,QFileIconProvider,QSlider,QListWidget,QListWidgetItem,QAbstractItemView,QInputDialog,QMessageBox,QTabWidget,QApplication,QComboBox,QSpinBox)
from PySide6.QtCore import Qt,QFileInfo,QTimer
from PySide6.QtGui import QPainter,QColor,QPen,QPolygonF
from PySide6.QtCore import QPointF
from modules import audio, startup, shortcuts, runtime
from ui.shortcuts import ShortcutPage
from ui.appearance import AppearancePage,BackgroundPage,VisualPage,from_config,dashboard_style,shades,normalize,theme_name,theme_accent,THEME_ACCENTS
import json,os
from pathlib import Path

from modules.paths import state_root
ROOT=state_root()
TITLES=["Desempenho","Rede","Música","Mixer de áudio","Dispositivos","WhatsApp"]
STYLE="""QDialog,QMenu {background:#141619;color:white;} QMenu::item {padding:10px 18px}
QMenu::item:selected,QListWidget::item:selected {background:#523778;}
QListWidget {background:#202225;border:0;border-radius:10px;}
QListWidget::item {padding:6px;}
QPushButton {padding:9px 15px;} QCheckBox {padding:5px;}"""

class Options:
    def install_options(self,grid):
        self.grid=grid
        self.cards=[grid.itemAtPosition(i%2,i//2).widget() for i in range(6)]
        self.left=QVBoxLayout();self.right=QVBoxLayout()
        for box in (self.left,self.right):box.setSpacing(13)
        self.left.addWidget(self.time_card)
        self.right.addWidget(self.tools)
        self.icons=QFileIconProvider()
        self.history=[]
        self.apply_layout()

    def apply_layout(self):
        order=self.config.get("widgets",list(range(6)))
        if sorted(order)!=list(range(6)):order=list(range(6))
        hidden=self.config.get("hidden",[])
        for card in self.cards:
            self.grid.removeWidget(card)
            self.left.removeWidget(card);self.right.removeWidget(card)
        if self.left.parent() is None:
            self.grid.addLayout(self.left,0,0,2,1)
            self.grid.addLayout(self.right,0,2,2,1)
        for col in range(3):
            ids=order[2*col:2*col+2]
            active=[i for i in ids if i not in hidden]
            for i in ids:self.cards[i].setVisible(i in active)
            for r,i in enumerate(active):
                if col==0:self.left.addWidget(self.cards[i],3 if i==1 else 2)
                elif col==2:self.right.insertWidget(r,self.cards[i],1)
                else:self.grid.addWidget(self.cards[i],r,col,2 if len(active)==1 else 1,1)
            self.grid.setColumnStretch(col,(3,self.config.get("center_width",7),4)[col] if active else (0 if col==1 else 2))

    def apply_appearance(self,settings):
        settings=normalize(settings);theme=theme_name(settings);accent=theme_accent(settings)
        self.set_backdrop(settings)
        self.art.configure(settings["cover_style"],accent,settings["vinyl_motion"],settings["rhythm_halo"],settings["extra_motion"],theme=="spider" and settings["spider_music"],settings["spider_strength"])
        self.wave.configure(settings["visualizer"],accent,settings["wave_sensitivity"],theme=="spider" and settings["spider_music"],settings["spider_strength"])
        if settings["visualizer"]=="off":self.wave.playing(False)
        self.master.mode=settings["master_style"];self.master.motion=settings["extra_motion"];self.master.update()
        if not settings["extra_motion"]:self.master.phase=0.
        tints={"cpu":"#67b9ff","ram":"#e95c72","disk":"#bdc9df","gpu":"#6598ef"} if theme=="spider" else {"cpu":"#29caff","ram":"#9788ff","disk":"#ca80ff","gpu":"#ffbf69"}
        for name,(_,gauge) in self.metrics.items():
            gauge.mode=settings["hardware_style"];gauge.motion=settings["extra_motion"];gauge.tint=QColor(tints[name])
            if not gauge.motion:gauge.phase=0.;gauge.shown=float(gauge.value())
            gauge.update()
        self.bt_orbit.theme=theme;self.bt_orbit.setVisible(settings["bt_orbit"])
        if settings["bt_orbit"] and self.bt_orbit.connected is not None:self.bt_status.hide()
        elif not settings["bt_orbit"]:self.bt_status.show()
        if not settings["extra_motion"]:self.bt_orbit.phase=0.
        self.bt_orbit.update();self.sync_motion()
        for _,chart in self.net_series:chart.mode=settings["traffic_style"];chart.update()
        key=(theme,accent,settings["glass_opacity"],settings["card_depth"])
        if getattr(self,"_appearance_style_key",None)!=key:
            self._appearance_style_key=key
            self.setStyleSheet(dashboard_style(settings))
            from ui.studio import GlassCard
            for card in self.findChildren(GlassCard):card.set_depth(settings["card_depth"],accent,theme)
            _,highlight,_=shades(accent)
            for idx in (0,1,3,4):
                hue="#96bcff" if idx==4 or (theme=="spider" and idx==1) else highlight
                self.cards[idx].mark.setStyleSheet(f"font-family:Segoe MDL2 Assets;background:rgba(112,132,180,32);color:{hue};font-size:19px;border-radius:10px")
            self.master.accent=accent;self.master.update()
            self.wave.accent=accent;self.wave.update()
            _,light,_=shades(accent)
            for (number,chart),color in zip(self.net_series,(light,"#81b6ff" if theme=="spider" else "#ffc86b")):
                number.setStyleSheet(f"color:{color};font-size:19px;font-weight:600")
                chart.color=QColor(color);chart.update()

    def refresh_shortcuts(self):
        self.shortcut_dock.set_entries(shortcuts.from_config(self.config),self.config.get("show_shortcuts",True))

    def customize(self,tab=0):
        from PySide6.QtWidgets import QWidget
        d=QDialog(self);d.setWindowTitle("Configurações do painel")
        d.setStyleSheet(STYLE+"""
QDialog {background:#17131e;}
QTabWidget::pane {border:1px solid #393041;border-radius:12px;background:#1d1825;}
QTabBar::tab {background:#251f2e;color:#aaa3b4;padding:11px 20px;border-top-left-radius:9px;border-top-right-radius:9px;}
QTabBar::tab:selected {background:#422d60;color:#ffffff;}
QSlider::groove:horizontal {height:6px;background:#3a3445;border-radius:3px;}
QSlider::sub-page:horizontal {height:6px;background:#a987eb;border-radius:3px;}
QSlider::handle:horizontal {background:#f7efff;border:1px solid #d8c4ff;width:16px;margin:-6px 0;border-radius:8px;}
QPushButton {background:#31283f;border:1px solid #493d5c;border-radius:9px;padding:9px 15px;}
QPushButton:hover {background:#4a365f;}
QCheckBox::indicator,QListWidget::indicator {width:17px;height:17px;border:1px solid #88799d;border-radius:4px;background:#211b2b;}
QCheckBox::indicator:checked,QListWidget::indicator:checked {background:#9d77dd;border:2px solid #e8dcff;}
QCheckBox::indicator:hover,QListWidget::indicator:hover {border-color:#e0c8ff;}""")
        d.setMinimumWidth(740)
        outer=QVBoxLayout(d);outer.setContentsMargins(16,16,16,16);outer.setSpacing(12)
        tabs=QTabWidget();tabs.setObjectName("settingsTabs");outer.addWidget(tabs,1)
        original=from_config(self.config)
        appearance=AppearancePage(original)
        tabs.addTab(appearance,"Aparência")
        layout_page=QWidget();v=QVBoxLayout(layout_page)
        note=QLabel("Arraste para reordenar. Desmarque para ocultar.");v.addWidget(note)
        lists=[]
        order=self.config.get("widgets",list(range(6)))
        if not isinstance(order,list) or sorted(order)!=list(range(6)):order=list(range(6))
        for title,slots in [("Laterais · esquerda e direita",[0,1,4,5]),("Centro",[2,3])]:
            v.addWidget(QLabel(title))
            box=QListWidget();box.setFixedHeight(38*len(slots)+8);box.setMinimumWidth(385)
            box.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
            for slot in slots:
                i=order[slot];item=QListWidgetItem(TITLES[i],box)
                item.setData(Qt.ItemDataRole.UserRole,i)
                item.setCheckState(Qt.CheckState.Unchecked if i in self.config.get("hidden",[]) else Qt.CheckState.Checked)
            v.addWidget(box);lists.append((box,slots))
        v.addWidget(QLabel("Largura do centro"))
        width=QSlider(Qt.Orientation.Horizontal);width.setRange(5,9);width.setValue(self.config.get("center_width",7));v.addWidget(width)
        autostart=QCheckBox("Abrir automaticamente com o Windows")
        autostart.setChecked(startup.enabled())
        reset_layout=QPushButton("Restaurar layout")
        def reset_cards():
            for box,slots in lists:
                box.clear()
                for i in slots:
                    item=QListWidgetItem(TITLES[i],box);item.setData(Qt.ItemDataRole.UserRole,i);item.setCheckState(Qt.CheckState.Checked)
            width.setValue(7)
        reset_layout.clicked.connect(reset_cards);v.addWidget(reset_layout);v.addStretch()
        tabs.addTab(layout_page,"Layout e sistema")
        shortcut_page=ShortcutPage(shortcuts.from_config(self.config),self.installed_shortcuts,self.config.get("show_shortcuts",True))
        tabs.addTab(shortcut_page,"Atalhos")
        background=BackgroundPage(original)
        tabs.addTab(background,"Fundo")
        visual=VisualPage(original)
        tabs.addTab(visual,"Visuais")
        def appearance_values():
            return dict(appearance.values(),**background.values(),**visual.values())
        colors=dict(THEME_ACCENTS)
        stored=self.config.get("theme_accents",{})
        if isinstance(stored,dict):
            for key in colors:
                color=QColor(str(stored.get(key,"")))
                if color.isValid():colors[key]=color.name()
        active_theme=[theme_name(original)];colors[active_theme[0]]=original["accent"]
        def change_background(_):
            new_theme=theme_name(background.values())
            if new_theme!=active_theme[0]:
                colors[active_theme[0]]=appearance.values()["accent"];active_theme[0]=new_theme
                appearance.select_color(colors[new_theme])
            visual.sync_theme("silk" if background.values()["background_mode"]=="silk" else new_theme);self.apply_appearance(appearance_values())
        appearance.changed.connect(lambda _:self.apply_appearance(appearance_values()))
        background.changed.connect(change_background)
        visual.theme_changed.connect(background.select_theme)
        visual.changed.connect(lambda _:self.apply_appearance(appearance_values()))
        system_page=QWidget();system=QVBoxLayout(system_page);system.setContentsMargins(12,12,12,12)
        system.addWidget(QLabel("Monitor de abertura"))
        monitor=QComboBox();monitor.addItem("Secundário automático","auto");monitor.addItem("Monitor principal","primary")
        for screen in QApplication.screens():
            if screen.name():
                rect=screen.geometry()
                monitor.addItem(f"{screen.name()} · {rect.width()} × {rect.height()}",screen.name())
        selected=monitor.findData(self.config.get("display","auto"));monitor.setCurrentIndex(max(0,selected))
        system.addWidget(monitor)
        fullscreen=QCheckBox("Abrir em tela cheia");fullscreen.setChecked(self.config.get("fullscreen",True));system.addWidget(fullscreen)
        system.addWidget(QLabel("Resolução de referência no modo janela"))
        dimensions=QHBoxLayout()
        initial_width,initial_height=runtime.window_size(self.config)
        win_width=QSpinBox();win_width.setRange(1000,3840);win_width.setValue(initial_width);dimensions.addWidget(win_width)
        dimensions.addWidget(QLabel("×"))
        win_height=QSpinBox();win_height.setRange(640,2160);win_height.setValue(initial_height);dimensions.addWidget(win_height)
        system.addLayout(dimensions)
        system.addWidget(QLabel("Intervalo base de atualização (ms)"))
        interval=QSpinBox();interval.setRange(500,5000);interval.setSingleStep(250)
        interval.setValue(runtime.refresh_ms(self.config,1000));system.addWidget(interval)
        system.addWidget(autostart)
        info=QLabel("Essas opções de monitor, resolução e atualização entram em vigor ao reabrir o painel.")
        info.setWordWrap(True);system.addWidget(info);system.addStretch()
        tabs.addTab(system_page,"Sistema")
        integrations=QWidget();iv=QVBoxLayout(integrations);iv.setContentsMargins(12,12,12,12)
        iv.addWidget(QLabel("Serviço de música"))
        media_provider=QComboBox();media_provider.setObjectName("mediaProvider")
        for text,value in [("Automático","auto"),("Spotify","spotify"),("YouTube Music","youtube"),("Navegador","browser")]:
            media_provider.addItem(text,value)
        media_provider.setCurrentIndex(max(0,media_provider.findData(self.config.get("media_provider","auto"))))
        iv.addWidget(media_provider)
        iv.addWidget(QLabel("Dispositivos conectados"))
        show_bt=QCheckBox("Mostrar dispositivos Bluetooth");show_bt.setObjectName("devicesBluetooth")
        show_bt.setChecked(self.config.get("devices_show_bluetooth",True));iv.addWidget(show_bt)
        show_usb=QCheckBox("Mostrar periféricos USB");show_usb.setObjectName("devicesUSB")
        show_usb.setChecked(self.config.get("devices_show_usb",True));iv.addWidget(show_usb)
        show_paired=QCheckBox("Mostrar Bluetooth pareados e desconectados");show_paired.setObjectName("devicesPaired")
        show_paired.setChecked(self.config.get("devices_show_paired",False));show_paired.setEnabled(show_bt.isChecked())
        show_bt.toggled.connect(show_paired.setEnabled);iv.addWidget(show_paired)
        hint=QLabel("Desmarque cartões em Layout e sistema para ocultar funções do painel.")
        hint.setWordWrap(True);iv.addWidget(hint);iv.addStretch()
        tabs.addTab(integrations,"Integrações")
        tabs.setCurrentIndex(max(0,min(tabs.count()-1,int(tab))))
        error=QLabel("");error.setStyleSheet("color:#ff9ea7");error.setWordWrap(True);error.hide();outer.addWidget(error)
        row=QHBoxLayout()
        def fail(message):
            error.setText(message);error.show()
        def save():
            items=list(range(6));hidden=[]
            for box,slots in lists:
                for j,slot in enumerate(slots):
                    entry=box.item(j);i=entry.data(Qt.ItemDataRole.UserRole)
                    items[slot]=i
                    if entry.checkState()!=Qt.CheckState.Checked:hidden.append(i)
            if len(hidden)==6:
                tabs.setCurrentWidget(layout_page);fail("Selecione pelo menos um cartão.");return
            options=appearance_values();colors[theme_name(options)]=options["accent"]
            updated=dict(self.config,widgets=items,hidden=hidden,center_width=width.value(),
                         appearance=options,theme_accents=colors,animated_gradient=options["animated_gradient"],
                         autostart=autostart.isChecked(),shortcuts=shortcut_page.values(),
                         show_shortcuts=shortcut_page.visible.isChecked(),display=monitor.currentData(),
                         fullscreen=fullscreen.isChecked(),reference_width=win_width.value(),
                         reference_height=win_height.value(),refresh_interval_ms=interval.value(),
                         wa_visibility=self.wa_mode,media_provider=media_provider.currentData(),
                         devices_show_bluetooth=show_bt.isChecked(),devices_show_usb=show_usb.isChecked(),
                         devices_show_paired=show_paired.isChecked())
            # Dark theme is now represented by Appearance; these legacy keys
            # are migrated only on an explicit Save.
            updated.pop("theme",None);updated.pop("notifications_private",None)
            previous_startup=startup.enabled()
            changed_startup=False
            try:
                if autostart.isChecked()!=previous_startup:
                    startup.set_enabled(autostart.isChecked());changed_startup=True
                file=ROOT/"config.json"
                tmp=file.with_suffix(".tmp")
                tmp.write_text(json.dumps(updated,ensure_ascii=False,indent=2),encoding="utf8")
                tmp.replace(file)
            except OSError as exc:
                if changed_startup:
                    try:startup.set_enabled(previous_startup)
                    except OSError:pass
                fail("Não foi possível salvar: "+str(exc)[:110]);return
            self.config=updated
            self.apply_appearance(options);self.apply_layout();self.refresh_shortcuts()
            self.render_devices();self.refresh_devices()
            if self.media_data is not None:self.render_media(self.media_data)
            d.accept()
        cancel=QPushButton("Cancelar");cancel.setObjectName("cancelSettings");cancel.clicked.connect(d.reject)
        save_button=QPushButton("Salvar");save_button.setObjectName("saveSettings");save_button.setStyleSheet("background:#7650bd;color:white;font-weight:600");save_button.clicked.connect(save)
        row.addStretch();row.addWidget(cancel);row.addWidget(save_button);outer.addLayout(row)
        if d.exec()!=QDialog.DialogCode.Accepted:
            self.apply_appearance(original)

    def show_outputs(self,devices):
        menu=QMenu(self);menu.setStyleSheet(STYLE)
        for ident,name,current in devices:
            a=menu.addAction(name);a.setCheckable(True);a.setChecked(current);a.setData(ident)
        menu.addSeparator()
        settings=menu.addAction("Ajustes do Windows")
        choice=menu.exec(self.out_button.mapToGlobal(self.out_button.rect().bottomLeft()))
        if choice==settings:os.startfile("ms-settings:sound")
        elif choice:self.submit("audio_switch",audio.choose_output,choice.data())

    def channel_icon(self,layout,session):
        from ui.dashboard import speaker_icon
        path=session.get("exe")
        ico=self.icons.icon(QFileInfo(path)) if path and os.path.isfile(path) else speaker_icon(False)
        if ico.isNull():ico=speaker_icon(False)
        w=QLabel();w.setFixedSize(24,24);w.setAlignment(Qt.AlignmentFlag.AlignCenter);w.setPixmap(ico.pixmap(21,21))
        layout.addWidget(w,0,Qt.AlignmentFlag.AlignHCenter)

    def show_profiles(self):
        menu=QMenu(self);menu.setStyleSheet(STYLE)
        profiles=self.config.get("audio_profiles",{})
        save=menu.addAction("Salvar volumes atuais…");save.setEnabled(bool(self.last_audio))
        if profiles:menu.addSeparator()
        actions={}
        for name in sorted(profiles):
            a=menu.addAction("Aplicar · "+name);actions[a]=("apply",name)
        if profiles:
            remove=menu.addMenu("Excluir perfil")
            for name in sorted(profiles):
                a=remove.addAction(name);actions[a]=("delete",name)
        choice=menu.exec(self.profile_button.mapToGlobal(self.profile_button.rect().bottomLeft()))
        if choice==save and self.last_audio:
            name,ok=QInputDialog.getText(self,"Novo perfil","Nome (ex.: Jogos, Música)")
            name=name.strip()[:50]
            if not ok or not name:return
            if name in profiles and QMessageBox.question(self,"Substituir perfil?","Sobrescrever "+name+"?")!=QMessageBox.StandardButton.Yes:return
            profiles[name]=audio.capture_profile(self.last_audio)
        elif choice in actions:
            op,name=actions[choice]
            if op=="apply":
                self.submit("audio_profile",audio.apply_profile,profiles[name]);return
            if QMessageBox.question(self,"Excluir perfil?","Excluir "+name+"?")!=QMessageBox.StandardButton.Yes:return
            del profiles[name]
        else:return
        self.config["audio_profiles"]=profiles
        try:
            file=ROOT/"config.json";tmp=file.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.config,ensure_ascii=False,indent=2),encoding="utf8");tmp.replace(file)
        except OSError:QMessageBox.warning(self,"Perfis","Não foi possível salvar.")
    def show_history(self):
        d=QDialog(self);d.setWindowTitle("Desempenho • últimas 60 leituras");d.setStyleSheet(STYLE)
        v=QVBoxLayout(d)
        for index,title,color in [(0,"CPU","#62d9ff"),(1,"RAM","#b29aff"),(2,"GPU","#ffbe6a")]:
            values=[sample[index] for sample in self.history]
            valid=[n for n in values if n is not None]
            caption=f"{title}   ·   pico {max(valid):.0f}%" if valid else title+"   ·   indisponível"
            v.addWidget(QLabel(caption))
            canvas=QLabel()
            from PySide6.QtGui import QPixmap
            pix=QPixmap(480,82);pix.fill(QColor("#202328"))
            p=QPainter(pix);p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(QPen(QColor(color),2))
            for i,num in enumerate(values):
                if num is None:continue
                x=478-(len(values)-1-i)*8
                p.drawLine(QPointF(x,80),QPointF(x,80-num*.78))
            p.end();canvas.setPixmap(pix);v.addWidget(canvas)
        b=QPushButton("Fechar");b.clicked.connect(d.accept);v.addWidget(b);d.exec()
