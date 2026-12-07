"""Offline encrypted SQLite snapshot. Operator-only; service MUST be stopped."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import tempfile
import shutil
from contextlib import closing
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from catalog import private, root_path

MAGIC=b"CTXVYR-BACKUP-1\n"
MAX=32*1024*1024
PATH=re.compile(r"(?:catalog\.sqlite3|[a-f0-9]{32}/[A-Za-z0-9_.-]+\.sqlite3)\Z")

def keycheck(key):
    if type(key) is not bytes or len(key)!=32: raise ValueError("external 256-bit key required")

def inventory(root):
    root_path(root)
    result=[]
    for p in root.iterdir():
        if p.name=="catalog.sqlite3":
            result.append(private(p))
        elif re.fullmatch(r"[a-f0-9]{32}",p.name):
            private(p,True)
            files=list(p.iterdir())
            if len(files)!=1 or not PATH.fullmatch(str(files[0].relative_to(root))):
                raise ValueError("unexpected journal or sidecar; offline checkpoint required")
            result.append(private(files[0]))
        else: raise ValueError("unexpected storage inventory")
    if root/"catalog.sqlite3" not in result: raise ValueError("catalog missing")
    return sorted(result)

def validate(root):
    files=inventory(root)
    for p in files:
        with closing(sqlite3.connect(p.as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
            if db.execute("PRAGMA quick_check").fetchall()!=[("ok",)]: raise ValueError("SQLite integrity refused")
    with closing(sqlite3.connect((root/"catalog.sqlite3").as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
        if db.execute("PRAGMA foreign_key_check").fetchall(): raise ValueError("catalog references invalid")
        expected={r[0] for r in db.execute("SELECT id FROM projects")}
    actual={p.parent.name for p in files if p.parent!=root}
    if actual!=expected: raise ValueError("catalog and journal inventory mismatch")
    return files

def seal(root,key):
    keycheck(key)
    files=validate(root)
    records={}
    total=0
    for p in files:
        total+=p.stat().st_size
        if total>MAX: raise ValueError("snapshot too large")
        with p.open("rb") as stream: data=stream.read(MAX+1)
        if len(data)>MAX or total-len(data)<0: raise ValueError("snapshot size changed")
        records[str(p.relative_to(root))]={"sha256":hashlib.sha256(data).hexdigest(),"data":base64.b64encode(data).decode("ascii")}
    payload=json.dumps(records,separators=(",",":"),sort_keys=True).encode()
    if len(payload)>MAX: raise ValueError("encoded snapshot too large")
    nonce=secrets.token_bytes(12)
    return MAGIC+nonce+AESGCM(key).encrypt(nonce,payload,MAGIC)

def restore(blob,key,destination):
    keycheck(key)
    if type(blob) is not bytes or len(blob)>MAX+len(MAGIC)+28 or not blob.startswith(MAGIC) or len(blob)<len(MAGIC)+28:
        raise ValueError("invalid snapshot")
    if not destination.is_absolute() or destination.parent.resolve()!=destination.parent or os.path.lexists(destination):
        raise ValueError("new canonical destination required")
    private(destination.parent,True)
    offset=len(MAGIC)
    payload=AESGCM(key).decrypt(blob[offset:offset+12],blob[offset+12:],MAGIC)
    records=json.loads(payload)
    if type(records) is not dict or not 1<=len(records)<=100001: raise ValueError("invalid manifest")
    stage=Path(tempfile.mkdtemp(prefix=".restore-",dir=destination.parent))
    try:
        for name,entry in records.items():
            if not PATH.fullmatch(name) or type(entry) is not dict or set(entry)!={"data","sha256"}:
                raise ValueError("invalid archive path or record")
            data=base64.b64decode(entry["data"],validate=True)
            if hashlib.sha256(data).hexdigest()!=entry["sha256"]: raise ValueError("hash mismatch")
            p=stage/name
            if p.parent!=stage: p.parent.mkdir(mode=0o700,exist_ok=True)
            fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,"wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
        validate(stage)
        # Trusted exclusive operator: do not restore concurrently into this parent.
        if os.path.lexists(destination): raise ValueError("destination exists")
        stage.rename(destination)
    finally:
        if stage.exists(): shutil.rmtree(stage)
