"""Service-user admission: exact configured private noswap tmpfs; no writes."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError("duplicate field")
        result[k]=v
    return result

def private_dir(p):
    if not p.is_absolute() or p.resolve(strict=True)!=p:
        raise ValueError("canonical path required")
    s=p.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.geteuid() or stat.S_IMODE(s.st_mode)!=0o700:
        raise ValueError("private owner directory required")

def read_config(p):
    private_dir(p.parent)
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.geteuid() or s.st_mode&0o077 or s.st_nlink!=1 or not 0<s.st_size<=8192:
            raise ValueError("private config required")
        raw=f.read(8193)
        t=os.fstat(f.fileno())
        q=p.lstat()
        def fingerprint(x): return (x.st_dev,x.st_ino,x.st_mode,x.st_uid,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
        if len(raw)!=s.st_size or fingerprint(s)!=fingerprint(t) or fingerprint(s)!=fingerprint(q):
            raise ValueError("config changed")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique)

def mount_ok(runtime,mountinfo):
    matches=[]
    for line in mountinfo.splitlines():
        left,sep,right=line.partition(" - ")
        a,b=left.split(),right.split()
        if not sep or len(a)<6 or len(b)<3: raise ValueError("mountinfo malformed")
        name=re.sub(r"\\([0-7]{3})",lambda m:chr(int(m[1],8)),a[4])
        if name==runtime:
            matches.append((b[0],set(b[2].split(","))))
    return len(matches)==1 and matches[0][0]=="tmpfs" and "noswap" in matches[0][1]

def check(config,runtime):
    if sys.platform!="linux" or os.geteuid() in (0,65534):
        raise ValueError("non-root Linux service account required")
    cfg=Path(config)
    p=Path(runtime)
    if str(cfg)!=config or str(p)!=runtime or not cfg.is_absolute():
        raise ValueError("canonical input required")
    private_dir(p)
    data=read_config(cfg)
    if type(data) is not dict or data.get("runtime")!=runtime:
        raise ValueError("configured runtime differs")
    if not mount_ok(runtime,Path("/proc/self/mountinfo").read_text()):
        raise ValueError("exact noswap tmpfs required")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("config")
    p.add_argument("runtime")
    a=p.parse_args()
    try: check(a.config,a.runtime)
    except (OSError,ValueError,TypeError,RuntimeError):
        print("CTXVYR runtime admission refused.",file=sys.stderr)
        return 2
    print("CTXVYR private configured noswap runtime admitted; no release authorization.")
    return 0

if __name__=="__main__":raise SystemExit(main())
