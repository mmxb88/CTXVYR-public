"""Bounded provenance audit for 46 approved public Python modules and the final wheel."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import ast
import csv
import sys

BASE='4f84853330eb22b9a3e2c32c8350913d33f2c9b5e7c84243da76a3765924d24a'
R108='6ce644dacc5795524057473fe1a64cf5d2d8f6e6b4c4f6eb9c19ca3154a06696'
R109='61fbaa770d322762c55c674aa82cf656640e6b488ba830c87785dc29b9a1aeb4'
p,q,r=map(Path,sys.argv[1:4])
digest=lambda x: sha256(x).hexdigest()
def modules(z): return {n:z.read(n) for n in z.namelist() if n.startswith('aco/') and n.endswith('.py')}
with ZipFile(p) as zp, ZipFile(q) as zq, ZipFile(r) as zr:
    assert [digest(x.read_bytes()) for x in (p,q,r)]==[BASE,R108,R109]
    a,b,c=map(modules,(zp,zq,zr))
    assert set(a)==set(b)==set(c) and len(a)==46
    assert [n for n in sorted(a) if a[n]!=b[n]]==['aco/cli.py']
    assert [n for n in sorted(a) if b[n]!=c[n]]==['aco/mcp_stdio.py']
    changed={'aco/cli.py':'approved R108 synthetic bootstrap','aco/mcp_stdio.py':'approved R109 stdio contract'}
    assert {n for n in c if a[n]!=c[n]}==set(changed)
    allowed=set(c)|{f'ctxvyr-0.1.0a6.post4.dist-info/{n}' for n in (
        'METADATA','WHEEL','RECORD','entry_points.txt','licenses/LICENSE','top_level.txt')}
    assert len(zr.namelist())==len(allowed) and set(zr.namelist())==allowed
    for z in (zp,zq,zr):
        license_data,=[z.read(n) for n in z.namelist() if n.endswith('/LICENSE')]
        assert license_data.strip().startswith(b'MIT License') or license_data.strip().startswith(b'The MIT License')
        if z is zp: baseline_license=license_data
        else: assert baseline_license==license_data
    writer=csv.writer(sys.stdout)
    writer.writerow(('module','public_post1_sha256','r108_sha256','r109_sha256','provenance'))
    for name in sorted(a):
        ast.parse(c[name],filename=name)
        writer.writerow((name,digest(a[name]),digest(b[name]),digest(c[name]),changed.get(name,'public PyPI post1 unchanged')))
