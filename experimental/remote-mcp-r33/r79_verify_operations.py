"""R79 independent offline verifier for the exact qualified R78 operations ZIP."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import stat
import zipfile

DIGEST="ba1a40f19520e96e1d06c90c75f8c2da0675b659dc72d02059a9b2be6adc6808"
ENGINE="2b08c41a231201f5d748d1b9eac4264e4cd8c381b75940e9a2f96d4328e22a98"
FILES=frozenset(("README.md","R76-LOCAL-OPERATOR-GATE.md","R65-WSL2-HANDOFF.md",
    "service_plan.py","r73_host_readiness.py","r77_provider_backup.py",
    "evidence/R70-R71-QUALIFIED-HANDOFF.md","evidence/R72-PERSISTENT-PROVIDER.md",
    "evidence/R77-ENCRYPTED-PROVIDER-BACKUP.md"))
MAX=512*1024

def sha(raw):return hashlib.sha256(raw).hexdigest()
def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError("duplicate manifest key")
        result[key]=value
    return result

def checked(path):
    with path.open("rb") as f:raw=f.read(MAX+1)
    if len(raw)>MAX or sha(raw)!=DIGEST:raise ValueError("R78 independent digest mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist()
        if len(entries)!=len(FILES)+1 or set(z.namelist())!=FILES|{"manifest.json"}:
            raise ValueError("unexpected archive inventory")
        if any(e.compress_type!=zipfile.ZIP_STORED or e.file_size>MAX or
               stat.S_IFMT(e.external_attr>>16)!=stat.S_IFREG for e in entries):
            raise ValueError("unexpected archive entry")
        files={name:z.read(name) for name in FILES|{"manifest.json"}}
    m=json.loads(files["manifest.json"],object_pairs_hook=unique)
    if (set(m)!={"schema","installed","public_deployment_authorized","source_candidate_sha256","files"}
        or m["schema"]!="ctxvyr-operations-candidate-v1" or m["installed"] is not False
        or m["public_deployment_authorized"] is not False or m["source_candidate_sha256"]!=ENGINE
        or set(m["files"])!=FILES):
        raise ValueError("unexpected manifest")
    for name in FILES:
        item=m["files"][name]
        if item["bytes"]!=len(files[name]) or item["sha256"]!=sha(files[name]):
            raise ValueError("manifest file mismatch")
    return files

def unpack(files,out):
    if not out.is_absolute() or out.parent.resolve()!=out.parent:
        raise ValueError("canonical absolute destination required")
    out.mkdir(mode=0o700)
    try:
        (out/"evidence").mkdir(mode=0o700)
        for name,raw in sorted(files.items()):
            with (out/name).open("xb") as f:
                os.fchmod(f.fileno(),0o600)
                f.write(raw)
    except BaseException:
        shutil.rmtree(out)
        raise

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser()
    p.add_argument("archive",type=Path)
    p.add_argument("--unpack",type=Path)
    a=p.parse_args()
    files=checked(a.archive)
    if a.unpack is not None:unpack(files,a.unpack)
    print(json.dumps({"status":"VERIFIED_OPERATIONS_KIT","sha256":DIGEST,
        "files":len(FILES),"unpacked":a.unpack is not None,"installed":False,
        "public_deployment_authorized":False},sort_keys=True))

if __name__=="__main__":main()
