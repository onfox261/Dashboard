from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ui.appearance import silk_preview
import zipfile, json, os, sys, email
from io import BytesIO
from PySide6.QtCore import QBuffer,QIODevice

root=Path.cwd()
dist=root/"dist"/"PC Dashboard"
target=root.parent/"outputs"/"PC-Dashboard_0.8.2_Windows-x64.zip"
app=QApplication([])
pix=silk_preview(1920,1080)
buf=QBuffer()
buf.open(QIODevice.WriteOnly)
assert pix.save(buf,"WEBP",90)
wallpaper=bytes(buf.data())
config={
 "display":"auto", "reference_width":1366, "reference_height":768,
 "fullscreen":True, "refresh_interval_ms":1000,"autostart":False,
 "widgets":[0,1,2,3,4,5],"hidden":[],"center_width":8,
 "appearance":{"background_mode":"aurora","accent":"#a46bff",
               "extra_motion":True,"spider_mascot":True,"spider_web":True},
 "show_shortcuts":True,"wa_visibility":"sender"
}
readme="""PC DASHBOARD 0.8.2 - WINDOWS 64 BITS

1. Extraia a pasta inteira do ZIP em Documentos ou em outra pasta em que voce possa gravar.
2. Abra PC Dashboard.exe. Nao mova ou apague a pasta _internal.
3. O painel procura automaticamente a segunda tela. Nas configuracoes, escolha seu monitor e modo janela/tela cheia.
4. Opcionalmente execute Criar atalho.bat para criar o atalho na Area de Trabalho.

O programa inclui as bibliotecas de execucao. Nao e necessario instalar Python.
Nao precisa de administrador. O aplicativo nao e assinado digitalmente; o Windows pode avisar sobre aplicativos de origem desconhecida.
Confira a origem do arquivo e a integridade antes de abrir.

WHATSAPP WEB
Apos a primeira abertura, a pasta data/WhatsApp-Painel sera criada.
No Edge ou Chrome, abra edge://extensions ou chrome://extensions,
ative o modo desenvolvedor e selecione Carregar sem compactacao.
Selecione a pasta data/WhatsApp-Painel dentro da pasta que voce extraiu.
Abra o WhatsApp Web normalmente com sua propria conta. A extensao envia apenas nomes
de conversas nao lidas para o servidor local do painel. A chave e gerada individualmente.
A disponibilidade das notificacoes depende do navegador e do Windows.

O pacote inicia com preferencias padrao. Atalhos pessoais, chaves, conversas, logs
e dados de quem criou o pacote nao foram incluidos. O tema com imagem usa uma
arte de teias original nesta distribuicao e o usuario pode escolher outra imagem.

O aplicativo depende dos recursos que Windows, drivers e dispositivos disponibilizam.
Licencas e metadados de dependencias estao em third-party/.
"""
bat=r'''@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -Command "$desktop=[Environment]::GetFolderPath('DesktopDirectory'); $exe=(Resolve-Path -LiteralPath 'PC Dashboard.exe').Path; $w=New-Object -ComObject WScript.Shell; $link=$w.CreateShortcut((Join-Path $desktop 'PC Dashboard.lnk')); $link.TargetPath=$exe; $link.WorkingDirectory=(Split-Path -Parent $exe); $link.IconLocation=$exe+',0'; $link.Save()"
if errorlevel 1 (echo Erro ao criar o atalho. & pause & exit /b 1)
echo Atalho criado.
'''
prefix="PC Dashboard/"
with zipfile.ZipFile(target,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in sorted(dist.rglob("*")):
  if not p.is_file():continue
  rel=p.relative_to(dist).as_posix()
  if not (rel.startswith("_internal/") or rel=="PC Dashboard.exe"):continue
  if rel=="_internal/assets/wallpapers/spider-man.webp":
   z.writestr(prefix+rel,wallpaper)
  else:z.write(p,prefix+rel)
 z.writestr(prefix+"config.json",json.dumps(config,indent=2))
 z.writestr(prefix+"LEIA-ME.txt",readme.encode("utf-8-sig"))
 z.writestr(prefix+"Criar atalho.bat",bat.replace("\n","\r\n").encode("ascii"))
 # Include the metadata and available copyright/license files for bundled dependencies.
 site=root/".venv"/"Lib"/"site-packages"
 names=("pyside6_essentials","shiboken6","comtypes","pycaw","psutil","winrt_","typing_extensions","setuptools","pyinstaller-")
 for p in site.glob("*.dist-info"):
  if not p.name.lower().startswith(names):continue
  for f in p.rglob("*"):
   if f.is_file() and (f.name=="METADATA" or "licenses" in f.relative_to(p).parts or f.name.lower().startswith(("license","copying","notice"))):
    z.write(f,prefix+"third-party/"+p.name+"/"+f.relative_to(p).as_posix())
 python_license=Path(sys.base_prefix)/"LICENSE.txt"
 if python_license.is_file():z.write(python_license,prefix+"third-party/Python-LICENSE.txt")
with zipfile.ZipFile(target) as z:
 assert z.testzip() is None
 assert prefix+"PC Dashboard.exe" in z.namelist()
 assert all(not name.startswith(prefix+folder+"/") for name in z.namelist() for folder in ("data","logs",".venv"))
 assert b"Rafa" not in z.read(prefix+"config.json")
 assert b"__LOCAL_KEY__" in z.read(prefix+"_internal/extension/worker.js")
 verify=root.parent/"work"/"share082"
 z.extractall(verify)
 print(f"Package {target.name}: {target.stat().st_size/1024**2:.1f} MiB; {len(z.namelist())} entries")

