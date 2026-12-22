"""Prepare public-only assets and dependency notices for one-file builds."""
from pathlib import Path
import shutil, sys
root=Path(__file__).resolve().parents[1]
build=root/"build"/"public-release"
assets=build/"assets"
(assets/"icons").mkdir(parents=True,exist_ok=True)
(assets/"wallpapers").mkdir(parents=True,exist_ok=True)
for name in ("dashboard.ico","dashboard.png"):
    shutil.copyfile(root/"assets"/"icons"/name,assets/"icons"/name)
shutil.copyfile(root/"assets"/"wallpapers"/"teia-original.webp",assets/"wallpapers"/"teia-original.webp")
notice=build/"third-party"
notice.mkdir(parents=True,exist_ok=True)
site=root/".venv"/"Lib"/"site-packages"
prefixes=("pyside6_essentials","shiboken6","comtypes","pycaw","psutil","winrt_","typing_extensions","setuptools","pyinstaller-")
for d in site.glob("*.dist-info"):
    if not d.name.lower().startswith(prefixes): continue
    for f in d.rglob("*"):
        if f.is_file() and (f.name=="METADATA" or "licenses" in f.relative_to(d).parts or f.name.lower().startswith(("license","copying","notice"))):
            dest=notice/d.name/f.relative_to(d)
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(f,dest)
license_file=Path(sys.base_prefix)/"LICENSE.txt"
if license_file.is_file():shutil.copyfile(license_file,notice/"Python-LICENSE.txt")
print("Public assets prepared.")
