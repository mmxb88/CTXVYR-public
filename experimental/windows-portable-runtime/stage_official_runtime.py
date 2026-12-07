"""Read official full runtime inventory and stage the exact verified ZIP.

No installer execution, registry changes, source edits or redistribution.
"""
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile
import stat

URL='https://www.python.org/ftp/python/3.13.17/python-3.13.17-amd64.zip'
MANIFEST='dda9bc720d8d1aaa612f6ae5b8b7da925b86dd8f8b20ef0560e3550ca8d003db'
DIGEST='b26ca4b4ee51e157836049934d2b8eabd55939be296f3130254251b6df96ec2f'

def sha(data):return hashlib.sha256(data).hexdigest()

def main():
    release,archive,root,report=map(Path,sys.argv[1:])
    manifest=release.read_bytes()
    if sha(manifest)!=MANIFEST:raise ValueError('release manifest mismatch')
    rows=[x for x in json.loads(manifest)['versions'] if x.get('id')=='pythoncore-3.13-64']
    if len(rows)!=1 or rows[0]['url']!=URL or rows[0]['hash']['sha256']!=DIGEST or rows[0]['sort-version']!='3.13.17':
        raise ValueError('unexpected release entry')
    if archive.stat().st_size>150*1024*1024 or sha(archive.read_bytes())!=DIGEST:raise ValueError('archive mismatch')
    root.mkdir()
    seen=set()
    with zipfile.ZipFile(archive) as z:
        infos=z.infolist()
        if len(infos)>20000 or sum(i.file_size for i in infos)>350*1024*1024:raise ValueError('archive bounds')
        for i in infos:
            name=i.filename.rstrip('/')
            parts=name.split('/')
            if not name or any(not p or p in ('.','..') or ':' in p or '\\' in p or p.endswith(('.', ' ')) for p in parts):
                raise ValueError('unsupported member path')
            if name.casefold() in seen:raise ValueError('duplicate member')
            seen.add(name.casefold())
            mode=stat.S_IFMT(i.external_attr>>16)
            if mode not in (0,stat.S_IFREG,stat.S_IFDIR) or i.flag_bits&1:raise ValueError('unsupported member')
            dest=root.joinpath(*parts)
            if i.is_dir():dest.mkdir(parents=True,exist_ok=True)
            else:
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('xb') as f:f.write(z.read(i))
    if not (root/'python.exe').is_file() or not (root/'LICENSE.txt').is_file():
        raise ValueError('expected full runtime root absent')
    files=[]
    for p in sorted(root.rglob('*')):
        if p.is_symlink() or p.is_junction():raise ValueError('unexpected link')
        if p.is_file():files.append({'name':p.relative_to(root).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
    notices=[f for f in files if re.search(r'(^|/)(licen[cs]e[^/]*|copying[^/]*|notice[^/]*|copyright[^/]*)$',f['name'],re.I)]
    result={'archive_sha256':DIGEST,'manifest_sha256':MANIFEST,'archive_bytes':archive.stat().st_size,
            'files':files,'count':len(files),'bytes':sum(f['bytes'] for f in files),'notices':notices}
    report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('OFFICIAL_RUNTIME',json.dumps({k:v for k,v in result.items() if k not in ('files','notices')}),flush=True)
    print('NOTICE_COUNT',len(notices),flush=True)
    for f in notices:print('NOTICE',json.dumps(f,separators=(',',':')),flush=True)
    for n in ('python.exe','python313.dll','vcruntime140.dll','vcruntime140_1.dll','DLLs/tcl86t.dll','DLLs/tk86t.dll','DLLs/sqlite3.dll'):
        for f in files:
            if f['name']==n:print('BINARY',json.dumps(f,separators=(',',':')),flush=True)

if __name__=='__main__':main()
