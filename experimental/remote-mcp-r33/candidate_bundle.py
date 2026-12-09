"""R64 review-only candidate source ZIP, immutable inputs and strict inventory."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import zipfile

APP_COMMIT="447ab7131d6e62ecb3f82638a2cbf6bb3d8c239e"
PLAN_COMMIT="3178039fb767fe3a4fe7a6a08df2b32e35bc5c8f"
LOCK_COMMIT="dcd06732ac3cee4173ca60fbacc80e2cbe028e27"
FILES="""admission.py anchored_vault.py answer_gate.py approval.py approval_client.py backup.py billing_service.py browser_oauth.py catalog.py context_worker.py edge.py entitlement.py external_oauth.py ingest.py journal_catalog.py loop_worker.py planner.py progress_worker.py proposal_worker.py provider_probe.py resource_plan.py review-core.mjs review.css review.html review.js review_assets.py self_service.py session_policy.py staging.py tool_contract.py unified_worker.py vault.py payment_integrity.py billing.py billing_reconcile.py bridge.py""".split()
SOURCES={**{"app/"+f:APP_COMMIT for f in FILES},"service_plan.py":PLAN_COMMIT,"requirements-linux-cp312.lock":LOCK_COMMIT}
MAX=2*1024*1024
MANIFEST="manifest.json"

def sha(data):return hashlib.sha256(data).hexdigest()

def read(root,name):
    path=root/name
    if path.is_symlink() or path.resolve()!=path or not path.is_file():raise ValueError("noncanonical input")
    if path.stat().st_size>MAX:raise ValueError("oversized input")
    return path.read_bytes()

def inventory(root):
    if root.resolve()!=root or not root.is_dir():raise ValueError("canonical input root required")
    actual=set()
    for path in root.rglob("*"):
        if path.is_symlink():raise ValueError("symlink input refused")
        if path.is_dir():
            if path.relative_to(root).as_posix()!="app":raise ValueError("unexpected directory")
        elif path.is_file():actual.add(path.relative_to(root).as_posix())
        else:raise ValueError("unexpected filesystem entry")
    if actual!=set(SOURCES):raise ValueError("unexpected source inventory")
    return {name:read(root,name) for name in sorted(SOURCES)}

def receipt(files):
    return {"schema":"ctxvyr-source-candidate-v1","public_deployment_authorized":False,
        "qualification":"R62 Linux HTTPS and R63 service plan; not installed",
        "files":{name:{"source_commit":SOURCES[name],"sha256":sha(data),"bytes":len(data)}
                 for name,data in sorted(files.items())}}

def create(root,out):
    files=inventory(root)
    files[MANIFEST]=(json.dumps(receipt(files),sort_keys=True,separators=(",",":"))+"\n").encode()
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,"w",compression=zipfile.ZIP_STORED) as archive:
        for name,data in sorted(files.items()):
            entry=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
            entry.create_system=3
            entry.external_attr=(stat.S_IFREG|0o644)<<16
            archive.writestr(entry,data)
    raw=buffer.getvalue()
    if len(raw)>MAX:raise ValueError("bundle size cap")
    with out.open("xb") as target:target.write(raw)
    return sha(raw)

def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate manifest key")
        d[k]=v
    return d

def verify(path,expected):
    if not re.fullmatch("[0-9a-f]{64}",expected):raise ValueError("independent SHA-256 required")
    if path.stat().st_size>MAX:raise ValueError("oversized archive")
    raw=path.read_bytes()
    if sha(raw)!=expected:raise ValueError("archive digest mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries=archive.infolist()
        if len(entries)!=len(SOURCES)+1 or {e.filename for e in entries}!=set(SOURCES)|{MANIFEST}:
            raise ValueError("unexpected ZIP inventory")
        if any(e.compress_type!=zipfile.ZIP_STORED or e.file_size>MAX or
               stat.S_IFMT(e.external_attr>>16)!=stat.S_IFREG for e in entries):
            raise ValueError("unexpected ZIP entry")
        files={name:archive.read(name) for name in SOURCES}
        data=json.loads(archive.read(MANIFEST),object_pairs_hook=unique)
        if data!=receipt(files):raise ValueError("manifest mismatch")
    return {"status":"VERIFIED_SOURCE_CANDIDATE","sha256":expected,"files":len(files),
        "installed":False,"public_deployment_authorized":False}

def unpack(path,expected,out):
    # Use the same immutable bytes for verification and extraction, not a second file read.
    if path.stat().st_size>MAX:raise ValueError("oversized archive")
    raw=path.read_bytes()
    if sha(raw)!=expected:raise ValueError("archive digest mismatch")
    if not out.is_absolute() or out.parent.resolve()!=out.parent:
        raise ValueError("canonical absolute destination required")
    # Verify a private copy before creating the destination; never use extractall.
    import tempfile
    import os
    import shutil
    with tempfile.TemporaryDirectory() as temp:
        copy=Path(temp)/"bundle.zip"
        copy.write_bytes(raw)
        result=verify(copy,expected)
    out.mkdir(mode=0o700)
    try:
        (out/"app").mkdir(mode=0o700)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            for name in sorted(set(SOURCES)|{MANIFEST}):
                with (out/name).open("xb") as target:
                    os.fchmod(target.fileno(),0o600)
                    target.write(archive.read(name))
        return result | {"unpacked":True,"destination":str(out)}
    except BaseException:
        shutil.rmtree(out)
        raise

def main():
    p=argparse.ArgumentParser()
    s=p.add_subparsers(dest="command",required=True)
    a=s.add_parser("create");a.add_argument("root",type=Path);a.add_argument("output",type=Path)
    a=s.add_parser("verify");a.add_argument("archive",type=Path);a.add_argument("sha256")
    u=s.add_parser("unpack");u.add_argument("archive",type=Path);u.add_argument("sha256");u.add_argument("destination",type=Path)
    args=p.parse_args()
    if args.command=="create":print(create(args.root,args.output))
    elif args.command=="verify":print(json.dumps(verify(args.archive,args.sha256),sort_keys=True))
    else:print(json.dumps(unpack(args.archive,args.sha256,args.destination),sort_keys=True))

if __name__=="__main__":main()
