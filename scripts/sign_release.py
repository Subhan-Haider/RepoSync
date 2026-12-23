"""Generate detached Ed25519 signatures in the release job only."""
import os,sys,json,hashlib,base64,datetime
from pathlib import Path
from nacl.signing import SigningKey
from semver import Version
sys.path.insert(0,'src')
from release_key import PUBLIC_KEY

root=Path('dist')
key=SigningKey(base64.b64decode(os.environ.pop('BRANCHPORT_SIGNING_KEY'),validate=True))
if bytes(key.verify_key)!=base64.b64decode(PUBLIC_KEY):
    raise SystemExit('Release key mismatch')
version=str(Version.parse(Path('VERSION').read_text().strip()))
notes=Path('CHANGELOG.md').read_text(encoding='utf8').split('## '+version+' ',1)[1].split('\n## ',1)[0].strip()
(root/'notes.md').write_text(notes,encoding='utf8')
installer=root/'Branchport-Setup.exe'
data=installer.read_bytes()
manifest=dict(product='Subhan-Haider/Branchport',version=version,platform='win-x64',minimum_build=17763,
              size=len(data),sha256=hashlib.sha256(data).hexdigest(),notes=notes,
              date=datetime.date.today().isoformat(),file=installer.name)
metadata=root/'update.json'
metadata.write_text(json.dumps(manifest,ensure_ascii=False),encoding='utf8')
packages=[installer,root/'Branchport-Linux-x86_64.tar.gz',root/'Branchport-macOS-arm64.zip']
del data
checksums=[]
for path in [metadata,*packages]:
    (root/(path.name+'.sig')).write_bytes(key.sign(path.read_bytes()).signature)
    key.verify_key.verify(path.read_bytes(),(root/(path.name+'.sig')).read_bytes())
    if path in packages:
        checksums.append(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name)
(root/'SHA256SUMS.txt').write_text('\n'.join(checksums)+'\n',encoding='ascii')
