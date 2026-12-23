"""Collect license texts for review from the actual Windows build environment."""
from pathlib import Path
import importlib.metadata as md
import sys, shutil

root=Path(sys.argv[1])/'_internal'/'Legal'
root.mkdir(parents=True,exist_ok=True)
for src in ['LICENSE','docs/PRIVACY.md','README.md']:
    shutil.copyfile(src,root/Path(src).name)
texts=['''Branchport | Third-party software notices
Project maintainer on GitHub: Subhan-Haider
Branchport is distributed under Apache License 2.0. No separate EULA is added.
Copyright notices belong to the respective contributors and are reproduced below.
Git for Windows is installed separately with your permission.

Qt, PySide6 and Shiboken are dynamically loaded. This build uses the open-source Qt distribution. The corresponding source releases are available from
https://download.qt.io/archive/qt/6.11/6.11.2/
https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v6.11.2
The separate Qt libraries can be replaced with compatible builds. See the included LGPL and GPL texts.
Python includes additional software notices in its license. SQLite is in the public domain. See https://sqlite.org/copyright.html.
Project and support links
https://github.com/Subhan-Haider/Branchport
https://github.com/Subhan-Haider/Branchport/issues
''']
def add(title,path):
    texts.append(title+'\n'+Path(path).read_text(encoding='utf-8-sig',errors='replace'))
add('Python '+sys.version.split()[0],Path(sys.base_prefix)/'LICENSE.txt')
add('Inter',Path('src/fonts/OFL.txt'))
for path in sorted(Path('docs').glob('*.txt')):
    if 'LICENCE' in path.name or 'GPL-' in path.name:
        add(path.name,path)
for name in ['PySide6','PySide6_Essentials','shiboken6','PyInstaller','openpyxl','et-xmlfile','defusedxml',
             'semver','PyNaCl','cffi','pycparser','winrt-runtime','winrt-Windows.Networking.Connectivity',
             'winrt-Windows.UI.Notifications','winrt-Windows.Data.Xml.Dom']:
    dist=md.distribution(name)
    texts.append(name+' '+dist.version)
    for f in dist.files or ():
        if f.name.lower().startswith(('license','copying','notice')) and 'commercial' not in f.name.lower():
            add(f.name,dist.locate_file(f))
(root/'THIRD-PARTY.txt').write_text('\n\n'.join(texts),encoding='utf8')
