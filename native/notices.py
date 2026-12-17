"""Collect license files from the local runtime into the application bundle."""
from pathlib import Path
from shutil import copyfile
from importlib.metadata import distribution
import sysconfig

target=Path('build/app/Contents/Resources/Notices')
target.mkdir(exist_ok=True,parents=True)
for package in ['numpy','Pillow','opencv-python-headless','onnxruntime','protobuf','coloredlogs','humanfriendly']:
    dist=distribution(package)
    for i,entry in enumerate(dist.files or ()):
        if entry.name.upper().startswith(('LICENSE','THIRDPARTYNOTICES')):
            src=Path(dist.locate_file(entry))
            if src.is_file():
                copyfile(src,target/f'{package}-{dist.version}-{src.stem}.txt')
license_path=Path(sysconfig.get_path('stdlib'))/'LICENSE.txt'
if license_path.exists():copyfile(license_path,target/'Python-LICENSE.txt')
