"""Appearance preferences, color helpers and the live design settings tab."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor,QImageReader,QPixmap,QIcon,QPainter,QLinearGradient
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QSlider,
                              QPushButton,QCheckBox,QColorDialog,QComboBox,QFileDialog,QMessageBox,QFormLayout,QScrollArea,QButtonGroup,QFrame,QLayout)
from PySide6.QtCore import QSize

ASSET_ROOT=__import__("pathlib").Path(__file__).resolve().parents[1]
BUILTIN_WALLPAPER="assets/wallpapers/spider-man.webp"
BACKGROUND_DEFAULTS={"background_mode":"aurora","background_image":BUILTIN_WALLPAPER,"background_dim":66}
VISUAL_DEFAULTS={"cover_style":"vinyl","visualizer":"bars","traffic_style":"line","vinyl_motion":True,
                 "wave_sensitivity":55,"master_style":"liquid","hardware_style":"instrument",
                 "rhythm_halo":True,"bt_orbit":True,"extra_motion":True,
                 "spider_web":True,"spider_mascot":True,"spider_music":True,"spider_strength":75}

DEFAULT_APPEARANCE={
    **BACKGROUND_DEFAULTS,
    **VISUAL_DEFAULTS,
    "accent":"#a46bff",
    "cloud_count":2,
    "glow_intensity":52,
    "glow_size":82,
    "motion_speed":85,
    "glass_opacity":34,
    "card_depth":55,
    "animated_gradient":True,
}
RANGES={
    "cloud_count":(0,4),"glow_intensity":(0,100),"glow_size":(40,130),
    "motion_speed":(20,160),"glass_opacity":(0,100),"card_depth":(0,100),"background_dim":(0,95),"wave_sensitivity":(0,100),"spider_strength":(0,100),
}

def normalize(values):
    values=values if isinstance(values,dict) else {}
    result=dict(DEFAULT_APPEARANCE)
    try:
        color=QColor(str(values.get("accent",result["accent"])))
        if color.isValid():result["accent"]=color.name()
    except (TypeError,ValueError):pass
    for key,(lo,hi) in RANGES.items():
        try:result[key]=max(lo,min(hi,int(values.get(key,result[key]))))
        except (TypeError,ValueError,OverflowError):pass
    result["animated_gradient"]=bool(values.get("animated_gradient",True))
    for key,allowed in (("cover_style",("vinyl","square")),("visualizer",("bars","wave","off")),("traffic_style",("line","bars")),("master_style",("liquid","classic")),("hardware_style",("instrument","classic"))):
        if values.get(key) in allowed:result[key]=values[key]
    for key in ("vinyl_motion","rhythm_halo","bt_orbit","extra_motion","spider_web","spider_mascot","spider_music"):
        result[key]=bool(values.get(key,True))
    result["background_mode"]=values.get("background_mode") if values.get("background_mode") in ("aurora","image","silk") else "aurora"
    image=values.get("background_image",BUILTIN_WALLPAPER)
    if isinstance(image,str) and 0<len(image)<=4096:result["background_image"]=image
    return result

def from_config(config):
    raw=config.get("appearance",{})
    raw=dict(raw) if isinstance(raw,dict) else {}
    raw.setdefault("animated_gradient",config.get("animated_gradient",True))
    return normalize(raw)

def mix(a,b,amount):
    a,b=QColor(a),QColor(b)
    return QColor(*(round(x+(y-x)*amount) for x,y in zip(a.getRgb()[:3],b.getRgb()[:3])))

def shades(accent):
    accent=QColor(accent)
    # Keep text and foreground controls readable even for a very dark custom hue.
    light=mix(accent,"#ffffff",.42)
    main=mix(accent,"#ffffff",.16)
    dark=mix(accent,"#101018",.44)
    return main.name(),light.name(),dark.name()

def theme_name(settings):
    if settings.get("background_mode")=="silk":return "spider"
    if settings.get("background_mode")!="image":return "black"
    return "spider" if settings.get("background_image")==BUILTIN_WALLPAPER else "custom"

def theme_accent(settings):
    color=QColor(settings["accent"])
    if theme_name(settings)=="spider" and color.valueF()<.66:
        return mix(color,"#ec475b",.60).name()
    return color.name()

THEME_ACCENTS={"black":"#a46bff","spider":"#da3e53","custom":"#a46bff"}

def glow_color(accent,offset):
    c=QColor(accent)
    hue=c.hsvHueF()
    if hue<0 or c.hsvSaturationF()<.08:
        return QColor.fromHsvF(0,0,max(.30,c.valueF()))
    return QColor.fromHsvF((hue+offset)%1,min(1,max(.54,c.hsvSaturationF()+.12)),max(.58,c.valueF()))

def dashboard_style(settings):
    settings=normalize(settings)
    spider=theme_name(settings)=="spider"
    accent=theme_accent(settings)
    main,light,dark=shades(accent)
    fraction=settings["glass_opacity"]/100
    a=round((1-(1-fraction)**1.65 if spider else fraction)*255)
    # Dark tinted glass instead of a white film across the cards.
    top=mix(accent,"#10182b" if spider else "#07050d",.88)
    tr,tg,tb=top.getRgb()[:3]
    rim=mix(accent,"#15223a" if spider else "#121018",.42)
    rr,rg,rb=rim.getRgb()[:3]
    rim_alpha=round(28+settings["card_depth"]*.28)
    play=mix(main,"#130c24",.32).name()
    play_hover=mix(main,"#130c24",.20).name()
    # The subtle tinted border is independent of the tint opacity.
    header_alpha=round(a*(.94 if spider else (.48+.52*fraction**3)))
    secondary="#b0ceff" if spider else light
    surface="24,36,60" if spider else "46,34,68"
    base=(8,13,25) if spider else (8,6,14)
    mr,mg,mb=base
    calendar="#b7c8e2" if spider else "#d4c4e8"
    track=f"qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {main},stop:1 #ffc3cb)" if spider else light
    return f"""
QFrame#card {{background:qlineargradient(x1:0,y1:0,x2:0.4,y2:1,stop:0 rgba({tr},{tg},{tb},{a}),stop:.5 rgba({mr},{mg},{mb},{header_alpha}),stop:1 rgba(0,0,5,{a}));border:1px solid rgba({rr},{rg},{rb},{rim_alpha});border-radius:25px;}}
QFrame#timeCard {{background:qlineargradient(x1:0,y1:0,x2:0.4,y2:1,stop:0 rgba({tr},{tg},{tb},{a}),stop:1 rgba(0,0,5,{a}));border:1px solid rgba({rr},{rg},{rb},{rim_alpha});border-radius:25px;}}
QFrame#toolbar,QFrame#shortcutDock {{background:rgba(12,8,20,{a});border:1px solid rgba({rr},{rg},{rb},{rim_alpha});border-radius:21px;}}
QFrame#card QLabel#muted {{color:#c0c9dc;}}
QFrame#card QLabel#section {{color:#f5f7ff;font-weight:600;}}
QFrame#card QLabel#metric {{color:#ffffff;font-size:25px;}}
QFrame#card QLabel#chatRow {{color:#edf3ff;background:rgba({surface},195);border-left:3px solid {secondary};padding:9px;border-radius:9px;font-size:16px;font-weight:600;}}
QFrame#card QPushButton#tool {{background:rgba({surface},165);border:1px solid rgba(159,182,229,40);border-radius:11px;}}
QFrame#card QPushButton#tool:hover {{background:rgba({surface},250);border-color:{secondary};}}
QFrame#dock {{background:rgba(5,9,19,180);border:1px solid rgba(152,170,214,53);}}
QLabel#weekday {{color:{light};}}
QLabel#calendar {{color:{calendar};}}
QPushButton#playback {{background:{play};}}
QPushButton#playback:hover {{background:{play_hover};}}
QProgressBar#track::chunk {{background:{track};}}
"""

class AppearancePage(QWidget):
    changed=Signal(object)
    def __init__(self,values,parent=None):
        super().__init__(parent)
        self.settings=normalize(values)
        self.setObjectName("appearancePage")
        main=QVBoxLayout(self);main.setContentsMargins(10,12,10,8);main.setSpacing(8)
        title=QLabel("Cor do painel")
        title.setStyleSheet("font-weight:600;font-size:16px;")
        main.addWidget(title)
        palette=QHBoxLayout();palette.setSpacing(9)
        self.swatches={}
        for name,color in [("Roxo","#a46bff"),("Azul","#4d9dff"),("Turquesa","#26d9ca"),("Rosa","#eb69b2"),("Laranja","#ed994a"),("Branco","#e0e4eb")]:
            swatch=QPushButton();swatch.setFixedSize(36,36)
            swatch.setToolTip(name);swatch.setAccessibleName(name)
            swatch.clicked.connect(lambda checked=False,c=color:self.select_color(c))
            palette.addWidget(swatch);self.swatches[color]=swatch
        self.custom=QPushButton("Personalizada");self.custom.setObjectName("customColor")
        self.custom.clicked.connect(self.pick_color);palette.addWidget(self.custom,1)
        main.addLayout(palette)
        self.color_caption=QLabel();self.color_caption.setStyleSheet("color:#b8b6c4;font-size:13px")
        main.addWidget(self.color_caption)
        self.sliders={};self.numbers={}
        for key,title,suffix in [
            ("cloud_count","Quantidade de nuvens",""),
            ("glow_intensity","Intensidade da luz","%"),
            ("glow_size","Tamanho das nuvens","%"),
            ("motion_speed","Velocidade da animação","%"),
            ("glass_opacity","Opacidade dos cartões","%"),
            ("card_depth","Profundidade 3D dos cartões","%"),
        ]:
            row=QHBoxLayout();row.addWidget(QLabel(title));row.addStretch()
            number=QLabel();number.setStyleSheet("color:#d2bbfb;font-weight:600");row.addWidget(number)
            main.addLayout(row)
            lo,hi=RANGES[key];slider=QSlider(Qt.Orientation.Horizontal)
            slider.setRange(lo,hi);slider.setObjectName(key);slider.setAccessibleName(title)
            slider.setValue(self.settings[key]);number.setText(str(slider.value())+suffix)
            slider.valueChanged.connect(lambda value,k=key,n=number,s=suffix:self.change_slider(k,value,n,s))
            self.sliders[key]=slider;self.numbers[key]=number
            main.addWidget(slider)
        self.motion=QCheckBox("Animar as nuvens")
        self.motion.setObjectName("animateClouds");self.motion.setChecked(self.settings["animated_gradient"])
        self.motion.toggled.connect(self.change_motion);main.addWidget(self.motion)
        bottom=QHBoxLayout()
        help_label=QLabel("As alterações aparecem no painel em tempo real.")
        help_label.setWordWrap(True);help_label.setStyleSheet("font-size:12px;color:#b8b6c4")
        bottom.addWidget(help_label,1)
        reset=QPushButton("Restaurar aparência");reset.setObjectName("resetAppearance")
        reset.clicked.connect(self.restore_defaults);bottom.addWidget(reset)
        main.addLayout(bottom);main.addStretch()
        self.update_swatches()

    def update_swatches(self):
        for color,button in self.swatches.items():
            border="3px solid white" if color==self.settings["accent"] else "1px solid rgba(255,255,255,60)"
            button.setStyleSheet(f"background:{color};border:{border};border-radius:18px;padding:0")
        self.color_caption.setText(self.settings["accent"].upper())
        self.custom.setStyleSheet(f"border:1px solid {self.settings['accent']};padding:8px 12px;")

    def select_color(self,color):
        self.settings["accent"]=QColor(color).name()
        self.update_swatches();self.changed.emit(self.values())

    def pick_color(self):
        color=QColorDialog.getColor(QColor(self.settings["accent"]),self,"Cor do painel")
        if color.isValid():self.select_color(color.name())

    def change_slider(self,key,value,number,suffix):
        self.settings[key]=value
        number.setText(str(value)+suffix)
        self.changed.emit(self.values())

    def change_motion(self,on):
        self.settings["animated_gradient"]=bool(on)
        self.changed.emit(self.values())

    def values(self):
        return normalize(self.settings)

    def restore_defaults(self):
        self.settings=dict(DEFAULT_APPEARANCE)
        for key,slider in self.sliders.items():
            slider.blockSignals(True);slider.setValue(self.settings[key]);slider.blockSignals(False)
            self.numbers[key].setText(str(self.settings[key])+("" if key=="cloud_count" else "%"))
        self.motion.blockSignals(True);self.motion.setChecked(self.settings["animated_gradient"]);self.motion.blockSignals(False)
        self.update_swatches()
        self.changed.emit(self.values())


def wallpaper_path(value):
    from pathlib import Path
    path=Path(value)
    resolved=path if path.is_absolute() else ASSET_ROOT/path
    if value==BUILTIN_WALLPAPER and not resolved.is_file():
        return ASSET_ROOT/"assets/wallpapers/teia-original.webp"
    return resolved

class BackgroundPage(QWidget):
    changed=Signal(object)
    def __init__(self,values,parent=None):
        super().__init__(parent)
        self.setObjectName("backgroundPage")
        self.settings={key:normalize(values)[key] for key in BACKGROUND_DEFAULTS}
        layout=QVBoxLayout(self);layout.setContentsMargins(12,12,12,12);layout.setSpacing(11)
        self.preview=QLabel();self.preview.setFixedHeight(178)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setStyleSheet("background:#0b0912;border:1px solid #483858;border-radius:12px")
        layout.addWidget(self.preview)
        layout.addWidget(QLabel("Fundo do painel"))
        self.mode=QComboBox();self.mode.setObjectName("backgroundMode")
        self.mode.setStyleSheet("QComboBox{background:#30283e;color:white;border:1px solid #493d5c;padding:8px;border-radius:8px;}QComboBox QAbstractItemView{background:#30283e;color:white;selection-background-color:#523778;}")
        self.mode.addItem("Nuvens animadas","aurora")
        self.mode.addItem("Homem-Aranha","preset")
        self.mode.addItem("Imagem personalizada","custom")
        self.mode.addItem("Teia original","silk")
        layout.addWidget(self.mode)
        self.pick=QPushButton("Selecionar outra imagem…");self.pick.clicked.connect(self.pick_file);layout.addWidget(self.pick)
        row=QHBoxLayout();row.addWidget(QLabel("Escurecimento da imagem"));row.addStretch()
        self.number=QLabel(str(self.settings["background_dim"])+"%");row.addWidget(self.number);layout.addLayout(row)
        self.dim=QSlider(Qt.Orientation.Horizontal);self.dim.setRange(0,95);self.dim.setValue(self.settings["background_dim"])
        self.dim.setObjectName("backgroundDim");layout.addWidget(self.dim)
        note=QLabel("A imagem é ajustada à tela sem deformar. As nuvens e os cartões continuam configuráveis em Aparência.")
        note.setWordWrap(True);note.setStyleSheet("color:#b8b6c4;font-size:13px");layout.addWidget(note)
        reset=QPushButton("Restaurar fundo original");reset.clicked.connect(self.restore);layout.addWidget(reset)
        layout.addStretch()
        self.mode.setCurrentIndex(3 if self.settings["background_mode"]=="silk" else 0 if self.settings["background_mode"]=="aurora" else 1 if self.settings["background_image"]==BUILTIN_WALLPAPER else 2)
        self.mode.currentIndexChanged.connect(self.change_mode)
        self.dim.valueChanged.connect(self.change_dim)
        self.refresh()
    def values(self):
        return dict(self.settings)
    def refresh(self):
        self.dim.setEnabled(self.settings["background_mode"]=="image")
        self.pick.setEnabled(True)
        if self.settings["background_mode"]=="silk":
            self.preview.setPixmap(silk_preview(420,170));return
        reader=QImageReader(str(wallpaper_path(self.settings["background_image"])))
        if reader.canRead():
            size=reader.size()
            if not size.isEmpty():
                size.scale(440,172,Qt.AspectRatioMode.KeepAspectRatio);reader.setScaledSize(size)
            pix=QPixmap.fromImage(reader.read())
        else:pix=QPixmap()
        if self.settings["background_mode"]=="image" and not pix.isNull():
            self.preview.setPixmap(pix.scaled(440,172,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        else:
            self.preview.setText("Fundo preto com nuvens animadas" if self.settings["background_mode"]=="aurora" else "Imagem indisponível")
    def select_theme(self,theme):
        index=3 if theme=="silk" else 0 if theme=="black" else 1 if theme=="spider" else 2
        if self.mode.currentIndex()!=index:self.mode.setCurrentIndex(index)
    def change_mode(self,_index):
        choice=self.mode.currentData()
        if choice in ("aurora","silk"):self.settings["background_mode"]=choice
        elif choice=="preset":
            self.settings.update(background_mode="image",background_image=BUILTIN_WALLPAPER)
        else:
            if self.settings["background_image"]==BUILTIN_WALLPAPER or not wallpaper_path(self.settings["background_image"]).is_file():
                if not self.pick_file():
                    self.mode.blockSignals(True)
                    self.mode.setCurrentIndex(3 if self.settings["background_mode"]=="silk" else 0 if self.settings["background_mode"]=="aurora" else 1)
                    self.mode.blockSignals(False)
                    return
            else:self.settings["background_mode"]="image"
        self.refresh();self.changed.emit(self.values())
    def pick_file(self):
        path,_=QFileDialog.getOpenFileName(self,"Escolher fundo","","Imagens (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:return False
        reader=QImageReader(path)
        if not reader.canRead():
            QMessageBox.warning(self,"Imagem inválida","Escolha uma imagem que possa ser aberta.");return False
        self.settings.update(background_mode="image",background_image=path)
        self.mode.blockSignals(True);self.mode.setCurrentIndex(2);self.mode.blockSignals(False)
        self.refresh();self.changed.emit(self.values());return True
    def change_dim(self,value):
        self.settings["background_dim"]=value;self.number.setText(str(value)+"%")
        self.changed.emit(self.values())
    def restore(self):
        self.settings=dict(BACKGROUND_DEFAULTS)
        self.mode.blockSignals(True);self.mode.setCurrentIndex(0);self.mode.blockSignals(False)
        self.dim.blockSignals(True);self.dim.setValue(self.settings["background_dim"]);self.dim.blockSignals(False)
        self.number.setText(str(self.settings["background_dim"])+"%");self.refresh();self.changed.emit(self.values())


def silk_preview(w,h):
    from ui.spider import paint_background_webs
    pix=QPixmap(w,h);p=QPainter(pix);g=QLinearGradient(0,0,w,h)
    g.setColorAt(0,QColor("#90253f"));g.setColorAt(.5,QColor("#111426"));g.setColorAt(1,QColor("#214985"))
    p.fillRect(pix.rect(),g);p.scale(.5,.5)
    paint_background_webs(p,w*2,h*2,0,100,False);p.end()
    return pix

class VisualPage(QWidget):
    changed=Signal(object)
    theme_changed=Signal(str)
    def __init__(self,values,parent=None):
        super().__init__(parent);self.setObjectName("visualPage")
        data=normalize(values);self.settings={key:data[key] for key in VISUAL_DEFAULTS}
        layout=QVBoxLayout(self);layout.setContentsMargins(12,10,12,10);layout.setSpacing(8)
        title=QLabel("Tema do painel");title.setStyleSheet("font-weight:600;font-size:16px");layout.addWidget(title)
        themes=QHBoxLayout();themes.setSpacing(10);layout.addLayout(themes)
        self.theme_group=QButtonGroup(self);self.theme_group.setExclusive(True);self.theme_buttons={}
        for key,name in (("black","Preto"),("silk","Teia original"),("spider","Homem-Aranha")):
            b=QPushButton(name);b.setCheckable(True);b.setObjectName("theme_"+key);b.setMinimumHeight(62)
            pix=QPixmap(90,48)
            if key=="silk":pix=silk_preview(90,48)
            elif key=="spider":
                image=QPixmap(str(wallpaper_path(BUILTIN_WALLPAPER)))
                if not image.isNull():
                    image=image.scaled(90,48,Qt.AspectRatioMode.KeepAspectRatioByExpanding,Qt.TransformationMode.SmoothTransformation)
                    pix=image.copy((image.width()-90)//2,(image.height()-48)//2,90,48)
                else:pix.fill(QColor("#531525"))
            else:
                p=QPainter(pix);g=QLinearGradient(0,0,90,48)
                g.setColorAt(0,QColor("#09080f"));g.setColorAt(.62,QColor("#4d276c"));g.setColorAt(1,QColor("#0c0a16"));p.fillRect(pix.rect(),g);p.end()
            b.setIcon(QIcon(pix));b.setIconSize(QSize(90,48))
            selected="#9c75ee" if key=="black" else "#f46d7e"
            b.setStyleSheet("QPushButton{background:#221c2c;border:1px solid #43384f;border-radius:10px;padding:5px;font-weight:600;text-align:left}QPushButton:checked{background:#352638;border:2px solid "+selected+"}")
            self.theme_group.addButton(b);self.theme_buttons[key]=b;themes.addWidget(b,1)
            b.clicked.connect(lambda _,k=key:self.theme_changed.emit(k))
        self.theme_caption=QLabel();self.theme_caption.setStyleSheet("color:#b6b0c3;font-size:12px");layout.addWidget(self.theme_caption)
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setFrameShape(QFrame.Shape.NoFrame);scroll.setMinimumHeight(330)
        content=QWidget();body=QVBoxLayout(content);body.setContentsMargins(0,0,6,4);body.setSpacing(8);body.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize);scroll.setWidget(content);layout.addWidget(scroll,1)
        form=QVBoxLayout();form.setSpacing(6);body.addLayout(form)
        def add_row(parent,title,control,height=36,label_width=158):
            wrapper=QWidget();wrapper.setFixedHeight(height)
            row=QHBoxLayout(wrapper);row.setContentsMargins(0,0,0,0);row.setSpacing(10)
            name=QLabel(title);name.setFixedWidth(label_width);row.addWidget(name)
            if isinstance(control,QWidget):row.addWidget(control,1)
            else:row.addLayout(control,1)
            parent.addWidget(wrapper)
        self.combos={}
        for key,title,choices in [
            ("cover_style","Player",[("Vinil com braço","vinyl"),("Capa quadrada","square")]),
            ("visualizer","Áudio",[("Barras neon","bars"),("Ondas sonoras","wave"),("Sem visualizador","off")]),
            ("master_style","Volume geral",[("Líquido animado","liquid"),("Giratório clássico","classic")]),
            ("hardware_style","Desempenho",[("Reator, colmeia e setores","instrument"),("Anéis clássicos","classic")]),
            ("traffic_style","Rede",[("Linha luminosa","line"),("Barras","bars")]),
        ]:
            combo=QComboBox();combo.setObjectName(key);combo.setMinimumHeight(32);combo.setMinimumWidth(155)
            combo.setStyleSheet("QComboBox{background:#30283e;color:white;border:1px solid #493d5c;padding:6px;border-radius:8px;}QComboBox QAbstractItemView{background:#30283e;color:white;selection-background-color:#523778;}")
            for name,val in choices:combo.addItem(name,val)
            combo.setCurrentIndex(combo.findData(self.settings[key]))
            combo.currentIndexChanged.connect(lambda _,k=key,c=combo:self.choose(k,c.currentData()))
            self.combos[key]=combo;add_row(form,title,combo)
        self.sliders={};self.numbers={}
        def slider_row(parent,key,title):
            row=QHBoxLayout();slider=QSlider(Qt.Orientation.Horizontal)
            slider.setObjectName(key);slider.setRange(0,100);slider.setValue(self.settings[key])
            number=QLabel(str(self.settings[key])+"%")
            slider.valueChanged.connect(lambda v,k=key,n=number:(n.setText(str(v)+"%"),self.choose(k,v)))
            row.addWidget(slider,1);row.addWidget(number);add_row(parent,title,row,30)
            self.sliders[key]=slider;self.numbers[key]=number
            return slider
        self.sensitivity=slider_row(form,"wave_sensitivity","Sensibilidade do áudio")
        self.sensitivity_label=self.numbers["wave_sensitivity"]
        self.checks={}
        def check_box(parent,key,text):
            check=QCheckBox(text);check.setObjectName(key);check.setChecked(self.settings[key])
            check.toggled.connect(lambda v,k=key:self.choose(k,v));self.checks[key]=check;parent.addWidget(check)
        for key,text in [
            ("vinyl_motion","Rotação e braço do vinil"),
            ("rhythm_halo","Halo musical em torno do vinil"),
            ("bt_orbit","Resumo visual Bluetooth"),
            ("extra_motion","Animações de volume, hardware, conexões e capas"),
        ]:check_box(body,key,text)
        self.motion=self.checks["vinyl_motion"]
        self.spider_group=QFrame();self.spider_group.setStyleSheet("QFrame#spiderControls{background:rgba(109,31,46,38);border:1px solid #66323c;border-radius:10px}")
        self.spider_group.setObjectName("spiderControls");sp=QVBoxLayout(self.spider_group);sp.setContentsMargins(10,8,10,8);sp.setSpacing(4)
        label=QLabel("Efeitos de teia");label.setStyleSheet("font-weight:600;color:#f3a3ae");sp.addWidget(label)
        check_box(sp,"spider_mascot","Mascote interativo")
        check_box(sp,"spider_web","Teias luminosas nos cantos")
        check_box(sp,"spider_music","Teia no vinil e visualizador, reativa à música")
        strength_form=QVBoxLayout();sp.addLayout(strength_form);slider_row(strength_form,"spider_strength","Intensidade das teias")
        body.insertWidget(0,self.spider_group)
        note=QLabel("As visualizações reagem aos picos reais do áudio, não às bandas de frequência.");note.setWordWrap(True);note.setStyleSheet("font-size:12px;color:#b8b6c4");body.addWidget(note)
        body.addStretch()
        reset=QPushButton("Restaurar visualizações");reset.clicked.connect(self.restore);layout.addWidget(reset)
        self.sync_theme("silk" if data["background_mode"]=="silk" else theme_name(data))
    def sync_theme(self,theme):
        self.current_theme=theme
        self.theme_group.setExclusive(False)
        for key,b in self.theme_buttons.items():b.setChecked(key==theme)
        self.theme_group.setExclusive(True)
        self.spider_group.setVisible(theme in ("spider","silk"))
        self.theme_caption.setText({"silk":"Fios de seda e orvalho sobre fundo azul-marinho","black":"Fundo preto • aurora e controles personalizáveis","spider":"Vermelho e azul • animações exclusivas de teia","custom":"Imagem personalizada ativa — altere na aba Fundo"}[theme])
    def choose(self,key,value):
        self.settings[key]=value;self.changed.emit(self.values())
    def values(self):return dict(self.settings)
    def restore(self):
        self.settings=dict(VISUAL_DEFAULTS)
        for key,combo in self.combos.items():
            combo.blockSignals(True);combo.setCurrentIndex(combo.findData(self.settings[key]));combo.blockSignals(False)
        for key,check in self.checks.items():
            check.blockSignals(True);check.setChecked(self.settings[key]);check.blockSignals(False)
        for key,slider in self.sliders.items():
            slider.blockSignals(True);s=self.settings[key];slider.setValue(s);slider.blockSignals(False);self.numbers[key].setText(str(s)+"%")
        self.changed.emit(self.values())
