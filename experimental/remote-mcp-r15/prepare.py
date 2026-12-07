"""Fetch exact public R14 sources and verify against the reviewed SHA-256 manifest.
No dependency installation or service startup is performed by this script.
"""
import argparse
import hashlib
import json
from pathlib import Path
import os
import re
import shutil
import tempfile
import urllib.request

HERE=Path(__file__).resolve().parent
BASE="https://raw.githubusercontent.com/mmxb88/CTXVYR-public/"
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("redirect refused")
def sha(data):return hashlib.sha256(data).hexdigest()
def get(url):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    with opener.open(url,timeout=15) as r:
        data=r.read(1024*1024+1)
    if len(data)>1024*1024:raise ValueError("file too large")
    return data
def materialize(destination,*,fetch=get):
    m=json.loads((HERE/"manifest.json").read_text())
    if not destination.is_absolute() or destination.parent.resolve()!=destination.parent or os.path.lexists(destination):
        raise ValueError("new canonical destination required")
    for commit in (m["source_commit"],m["lock_commit"]):
        if not re.fullmatch("[0-9a-f]{40}",commit):raise ValueError("invalid commit")
    if m["source_directory"]!="experimental/remote-mcp-r14" or m["lock_path"]!="experimental/remote-mcp-r3/requirements-linux-cp312.lock":
        raise ValueError("unexpected source")
    temp=Path(tempfile.mkdtemp(prefix=".ctxvyr-source-",dir=destination.parent))
    try:
        for name,digest in m["files"].items():
            if not re.fullmatch(r"[a-z_]+\.py|requirements\.lock",name) or not re.fullmatch("[0-9a-f]{64}",digest):raise ValueError("invalid manifest")
            rel=(m["lock_commit"]+"/"+m["lock_path"] if name=="requirements.lock" else m["source_commit"]+"/"+m["source_directory"]+"/"+name)
            data=fetch(BASE+rel)
            if sha(data)!=digest:raise ValueError("source hash mismatch")
            p=temp/name
            with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as stream:stream.write(data)
        if os.path.lexists(destination):raise FileExistsError("destination exists")
        temp.rename(destination)
    finally:
        if temp.exists():shutil.rmtree(temp)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("destination",type=Path)
    materialize(p.parse_args().destination)
    print("Verified source and dependency lock only; no runtime qualification.")
