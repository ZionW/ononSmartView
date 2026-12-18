"""Package successful Rhino 7/8/9 builds as universal Yak installers only."""
from pathlib import Path
import hashlib
import shutil
import subprocess
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parent.parent
VERSION = ET.parse(ROOT/'ononSmartView.csproj').getroot().findtext('PropertyGroup/Version')
OUT = ROOT/'dist/releases'/f'v{VERSION}-yak-only'
OUT.mkdir(parents=True, exist_ok=True)
YAK = Path('/Applications/Rhino 9.app/Contents/Resources/bin/yak')
if not YAK.exists():
    YAK = Path('/Applications/Rhino 8.app/Contents/Resources/bin/yak')
if not YAK.exists():
    raise SystemExit('Install Rhino with Yak CLI before packaging.')

for major, tf in [(7,'net48'),(8,'net8.0'),(9,'net10.0')]:
    dll = ROOT/'bin/Release'/tf/'ononSmartView.dll'
    if not dll.exists():
        raise SystemExit(f'Missing build: {dll}')
    stage = OUT/f'stage-rhino{major}'
    stage.mkdir(exist_ok=True)
    for p in stage.glob('*.yak'):
        p.unlink()
    shutil.copy2(dll, stage/'ononSmartView.rhp')
    shutil.copy2(ROOT/'ui/ononSmartView.rui', stage/'ononSmartView.rui')
    deps = dll.with_suffix('.deps.json')
    if major != 7 and deps.exists():
        shutil.copy2(deps, stage/deps.name)
    manifest = f'name: ononsmartview\nversion: {VERSION}\nauthors:\n  - ZionW\ndescription: Experimental Rhino {major} viewport navigation for macOS and Windows. Runtime verification pending.\nurl: https://github.com/ZionW/ononSmartView\n'
    (stage/'manifest.yml').write_text(manifest)
    subprocess.run([str(YAK),'build','--platform','any'],cwd=stage,check=True)
    packages = list(stage.glob('*-any.yak'))
    if len(packages) != 1:
        raise SystemExit(f'Expected one universal Yak in {stage}')
    output = OUT/packages[0].name
    shutil.copy2(packages[0],output)
    with zipfile.ZipFile(output) as z:
        if z.testzip() is not None:
            raise SystemExit(f'Corrupt archive: {output}')
        if any(Path(n).name.lower() in ['rhinocommon.dll','rhino.ui.dll','eto.dll'] for n in z.namelist()):
            raise SystemExit(f'SDK assembly leaked into {output}')
    print(output.name, 'sha256='+hashlib.sha256(output.read_bytes()).hexdigest())
