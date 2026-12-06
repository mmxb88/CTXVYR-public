"""Prepare the unchanged R192 kit from a pinned SDK wheel cache or PyPI."""
import argparse, hashlib, os, re, shutil, subprocess, sys
from pathlib import Path

MANIFEST='ceb05efcf94d87d51ac0accc7f11da81b596befca2b2ad55968cd4a92d1ef1e4'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def inventory(root):
    out={}
    for p in root.rglob('*'):
        if p.is_symlink() or not (p.is_file() or p.is_dir()):raise ValueError('unsafe file')
        if p.is_file():out[p.relative_to(root).as_posix()]=sha(p)
    return out

def manifest(root):
    p=root/'SHA256SUMS.txt'
    if p.is_symlink() or sha(p)!=MANIFEST:raise ValueError('manifest pin mismatch')
    expected={}
    for line in p.read_text().splitlines():
        digest,name=line.split('  ',1); rel=Path(name)
        if not re.fullmatch('[0-9a-f]{64}',digest) or rel.is_absolute() or '..' in rel.parts or str(rel)!=name or name in expected:raise ValueError('invalid manifest')
        expected[name]=digest
    if len(expected)!=114 or sum(n.startswith('sdk-wheels/') for n in expected)!=29:raise ValueError('unexpected inventory')
    return expected

def prepare(source, target, cache=None):
    source=Path(source);target=Path(target)
    if source.is_symlink() or not source.is_dir():raise ValueError('invalid source')
    if target.resolve()!=target.absolute() or target.exists() or target.is_symlink():raise ValueError('fresh canonical target required')
    expected=manifest(source);base={n:h for n,h in expected.items() if not n.startswith('sdk-wheels/')}
    sdk={n.removeprefix('sdk-wheels/'):h for n,h in expected.items() if n.startswith('sdk-wheels/')}
    if inventory(source)!=base|{'SHA256SUMS.txt':MANIFEST}:raise ValueError('incomplete kit mismatch')
    if cache is not None and inventory(Path(cache))!=sdk:raise ValueError('SDK cache mismatch')
    if cache is None and (os.geteuid()==0 or sys.platform!='linux' or sys.version_info[:2]!=(3,13) or os.uname().machine!='x86_64'):raise ValueError('download requires unprivileged Linux x86-64 Python 3.13')
    target.mkdir(mode=0o700,exist_ok=False);target.chmod(0o700)
    for n in [*base,'SHA256SUMS.txt']:
        dst=target/n;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/n,dst)
    wheels=target/'sdk-wheels';wheels.mkdir()
    if cache is not None:
        for n in sdk:shutil.copyfile(Path(cache)/n,wheels/n)
    else:
        env={'PATH':'/usr/bin:/bin','LANG':'C','PIP_CONFIG_FILE':os.devnull,'PIP_DISABLE_PIP_VERSION_CHECK':'1'}
        subprocess.run([sys.executable,'-I','-B','-m','pip','--isolated','download','--index-url','https://pypi.org/simple','--no-deps','--only-binary=:all:','--require-hashes','--no-cache-dir','--dest',str(wheels),'-r',str(target/'sdk-requirements.lock')],env=env,check=True,timeout=300)
    if inventory(target)!=expected|{'SHA256SUMS.txt':MANIFEST}:raise ValueError('restored kit mismatch')
    return len(expected)

def main():
    p=argparse.ArgumentParser();p.add_argument('target',type=Path);a=p.add_mutually_exclusive_group(required=True);a.add_argument('--cache',type=Path);a.add_argument('--download',action='store_true');a=p.parse_args()
    try:print('Verified original R192 kit files:',prepare(Path(__file__).resolve().parent/'kit',a.target,a.cache))
    except (OSError,ValueError,subprocess.SubprocessError):print('Preparation refused; discard incomplete target manually.',file=sys.stderr);return 2
    return 0
if __name__=='__main__':sys.exit(main())
