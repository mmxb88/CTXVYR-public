"""Generate candidate lock from exact observed versions and official PyPI digests."""
import hashlib,json,pathlib,sys,urllib.request
from pip._vendor.packaging.utils import parse_wheel_filename,canonicalize_name
from pip._vendor.packaging.tags import sys_tags
root=pathlib.Path('wheels')
versions=dict((canonicalize_name(n),v) for n,v in
              (s.strip().split('==') for s in pathlib.Path('versions.txt').read_text().splitlines() if s.strip()))
assert len(versions)==30
tags=set(sys_tags());found={}
for path in sorted(root.glob('*.whl')):
    name,version,_,wheel_tags=parse_wheel_filename(path.name)
    assert name in versions and str(version)==versions[name] and name not in found and tags&wheel_tags
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    url=f'https://pypi.org/pypi/{name}/{version}/json'
    with urllib.request.urlopen(url,timeout=15) as response:
        assert response.geturl()==url
        info=json.load(response)
    matches=[f for f in info['urls'] if f['filename']==path.name and not f['yanked']]
    assert len(matches)==1 and matches[0]['digests']['sha256']==digest and matches[0]['size']==path.stat().st_size
    if name=='ctxvyr':assert digest=='4f84853330eb22b9a3e2c32c8350913d33f2c9b5e7c84243da76a3765924d24a'
    found[name]=(str(version),digest,path.name)
assert set(found)==set(versions)
lines=[f'{n}=={v} --hash=sha256:{d}' for n,(v,d,_) in sorted(found.items())]
pathlib.Path('requirements-linux-cp312.lock').write_text('\n'.join(lines)+'\n',encoding='ascii')
for line in lines:print('LOCK '+line,flush=True)
print('LOCK_COMPLETE',len(lines),flush=True)
