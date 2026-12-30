"""Package a Windows x64 desktop build as a standalone RepoSync MSI."""
import argparse
from pathlib import Path
import re
import subprocess
import uuid
import xml.etree.ElementTree as ET

parser = argparse.ArgumentParser()
parser.add_argument('app', type=Path)
parser.add_argument('wix', type=Path)
args = parser.parse_args()
app = args.app.resolve()
version = (app / '_internal' / 'VERSION').read_text().strip()
executable = 'RepoSync.exe' if (app / 'RepoSync.exe').is_file() else 'Branchport.exe'
if not re.fullmatch(r'\d+\.\d+\.\d+', version) or not (app / executable).is_file():
    raise SystemExit('Supply a packaged Windows app with a numeric release version.')

upgrade = uuid.UUID('9e1dde28-e719-4bbe-baad-01c348dc1c31')
out = Path('dist').resolve()
work = Path('build/msi').resolve()
work.mkdir(parents=True, exist_ok=True)
out.mkdir(exist_ok=True)

root = ET.Element('Wix', xmlns='http://schemas.microsoft.com/wix/2006/wi')
product = ET.SubElement(root, 'Product', Id='*', Name='RepoSync', Manufacturer='S. Tech Studio',
                        Language='1033', Version=version, UpgradeCode=str(upgrade))
ET.SubElement(product, 'Package', InstallerVersion='500', Compressed='yes',
              InstallScope='perMachine', Platform='x64')
ET.SubElement(product, 'MajorUpgrade', DowngradeErrorMessage='A newer RepoSync version is already installed.',
              Schedule='afterInstallInitialize')
ET.SubElement(product, 'MediaTemplate', EmbedCab='yes')
condition = ET.SubElement(product, 'Condition', Message='Windows 10 or later with x64 support is required.')
condition.text = 'Installed OR (VersionNT64 AND WindowsBuild >= 10240)'
ET.SubElement(product, 'Icon', Id='RepoSync.ico', SourceFile=str(Path('assets/Branchport.ico').resolve()))
ET.SubElement(product, 'Property', Id='ARPPRODUCTICON', Value='RepoSync.ico')
ET.SubElement(product, 'Property', Id='ARPHELPLINK', Value='https://github.com/Subhan-Haider/RepoSync/issues')
target = ET.SubElement(product, 'Directory', Id='TARGETDIR', Name='SourceDir')
programs = ET.SubElement(target, 'Directory', Id='ProgramFiles64Folder')
install = ET.SubElement(programs, 'Directory', Id='INSTALLFOLDER', Name='RepoSync')
ET.SubElement(target, 'Directory', Id='ProgramMenuFolder')
feature = ET.SubElement(product, 'Feature', Id='Desktop', Title='RepoSync', Level='1')
dirs = {Path('.'): install}

def identifier(kind, path):
    return kind + uuid.uuid5(upgrade, path.as_posix().lower()).hex

def directory(path):
    if path not in dirs:
        dirs[path] = ET.SubElement(directory(path.parent), 'Directory', Id=identifier('D', path), Name=path.name)
    return dirs[path]

for file in sorted(app.rglob('*')):
    if not file.is_file():
        continue
    path = file.relative_to(app)
    if path.parts[0] not in ('_internal', executable):
        continue
    comp = identifier('C', path)
    component = ET.SubElement(directory(path.parent), 'Component', Id=comp,
                              Guid=str(uuid.uuid5(upgrade, path.as_posix().lower())), Win64='yes')
    installed = ET.SubElement(component, 'File', Id=identifier('F', path), Source=str(file), KeyPath='yes')
    if path == Path(executable):
        ET.SubElement(installed, 'Shortcut', Id='RepoSyncShortcut', Directory='ProgramMenuFolder',
                      Name='RepoSync', WorkingDirectory='INSTALLFOLDER', Advertise='yes')
    ET.SubElement(feature, 'ComponentRef', Id=comp)
ET.indent(root)
source = work / 'RepoSync.wxs'
ET.ElementTree(root).write(source, encoding='utf-8', xml_declaration=True)
obj = work / 'RepoSync.wixobj'
msi = out / f'RepoSync-{version}-x64.msi'
subprocess.run([str(args.wix.resolve() / 'candle.exe'), '-nologo', '-arch', 'x64', '-out', str(obj), str(source)], check=True)
subprocess.run([str(args.wix.resolve() / 'light.exe'), '-nologo', '-reusecab', '-out', str(msi), str(obj)], check=True)
print(msi)
