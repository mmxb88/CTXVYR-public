"""Research-only relocation of a trusted CPython runner installation.

Not an official redistributable or installer. No site-packages or launcher.
Do not publish the copied runtime before provenance and notice review.
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys

def build(source,target):
    if target.exists():
        raise ValueError('fresh destination required')
    target.mkdir()
    for name in ('python.exe','pythonw.exe','python3.dll','python313.dll','vcruntime140.dll','LICENSE.txt'):
        p=source/name
        if not p.is_file() or p.is_symlink():
            raise ValueError('missing runtime component: '+name)
        shutil.copy2(p,target/name)
    for name in ('vcruntime140_1.dll','NEWS.txt'):
        if (source/name).is_file():
            shutil.copy2(source/name,target/name)
    for name in ('Lib','DLLs','tcl'):
        if not (source/name).is_dir():
            raise ValueError('missing runtime directory: '+name)
        shutil.copytree(source/name,target/name,ignore=shutil.ignore_patterns(
            'site-packages','__pycache__','*.pyc','*.pyo'))
    files=[]
    for p in sorted(target.rglob('*')):
        if p.is_symlink() or p.is_junction():
            raise ValueError('unexpected link')
        if p.is_file():
            files.append({'name':p.relative_to(target).as_posix(),
                          'bytes':p.stat().st_size,
                          'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    return files

if __name__=='__main__':
    source=Path(sys.base_prefix).resolve()
    if sys.platform!='win32' or sys.version_info[:2]!=(3,13) or sys.maxsize<=2**32:
        raise SystemExit('native Windows x64 Python 3.13 required')
    target=Path(sys.argv[1]).resolve()
    files=build(source,target)
    report={'files':files,'count':len(files),'bytes':sum(x['bytes'] for x in files),
            'version':sys.version,'source':'preinstalled CI CPython; not independently authenticated for redistribution'}
    Path(sys.argv[2]).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('RUNTIME_INVENTORY',json.dumps({k:v for k,v in report.items() if k!='files'}),flush=True)
