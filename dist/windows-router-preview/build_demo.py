"""Build a reproducible demo from locally staged, SHA-verified sources."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

root=Path(sys.argv[1])
out=Path(sys.argv[2])
receipt=json.loads((root/'windows-integrated-router-evidence.json').read_text(encoding='utf-8'))
assert receipt['test_commit']=='493d87c5c11f70c6ea6407b3f6fa1e88fb0b07fc'
files={}
for name,digest in receipt['sha256'].items():
    assert Path(name).name==name and name.endswith('.py')
    data=(root/name).read_bytes()
    assert hashlib.sha256(data).hexdigest()==digest
    files[name]=data
assert len(files)==14
for name in ('LICENSE','README.md','demo_windows.py','windows-integrated-router-evidence.json'):
    files[name]=(root/name).read_bytes()
manifest=''.join(hashlib.sha256(files[n]).hexdigest()+'  '+n+'\n' for n in sorted(files))
files['SHA256SUMS.txt']=manifest.encode('ascii')
with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,data in sorted(files.items()):
        info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
        info.create_system=3
        info.external_attr=0o100644<<16
        info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,data,compresslevel=9)
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None and sorted(z.namelist())==sorted(files)
    for name,data in files.items():
        assert z.read(name)==data
print('PACKAGE_BUILD',json.dumps({'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),
      'bytes':out.stat().st_size,'members':len(files),'original_sources':14,
      'manifest_sha256':hashlib.sha256(files['SHA256SUMS.txt']).hexdigest()}),flush=True)
