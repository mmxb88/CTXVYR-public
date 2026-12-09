"""R12 local rollback detection against an independently retained trusted anchor.
The anchor is authoritative. It is NOT a remote monotonic counter or an HSM.
"""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from backup import seal, restore
from catalog import root_path, private
from journal_catalog import JournalCatalog
from vault import Vault, read_private, read_key, check_runtime, LIMIT

def key_id(value):
    if type(value) is not str or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,31}",value):
        raise ValueError("invalid key id")
    return value

def sync_dir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)

def atomic(path,data):
    fd,name=tempfile.mkstemp(prefix=".pending-",dir=path.parent)
    p=Path(name)
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(data);stream.flush();os.fsync(stream.fileno())
        os.replace(p,path)
        sync_dir(path.parent)
    finally:
        if p.exists(): p.unlink()

def sha(blob): return hashlib.sha256(blob).hexdigest()

class AnchoredVault(Vault):
    def __init__(self,directory,runtime,key_dir,anchor_dir,initial_key_id):
        self.keys=root_path(key_dir)
        self.anchor_dir=root_path(anchor_dir)
        self.initial=key_id(initial_key_id)
        super().__init__(directory,runtime,self.keys/(self.initial+".key"))
        roots=[self.directory,self.runtime,self.keys,self.anchor_dir]
        if any(a==b or a in b.parents or b in a.parents for i,a in enumerate(roots) for b in roots[i+1:]):
            raise ValueError("four distinct non-nested roots required")
        self.anchor=self.anchor_dir/"head.json"
        self.pending=self.directory/"next.enc"
        # Stable per-vault namespace; do not scan or remove other runtime workspaces.
        self.workspace_path=self.runtime/("ctxvyr-vault-"+sha(os.fsencode(self.directory)))

    @contextlib.contextmanager
    def workspace(self):
        # Caller holds the persistent vault lock for the entire operation.
        check_runtime(self.runtime)
        if os.path.lexists(self.workspace_path):
            private(self.workspace_path, True)
            if self.workspace_path.is_mount():
                raise ValueError("unexpected workspace mount")
            shutil.rmtree(self.workspace_path)
        self.workspace_path.mkdir(mode=0o700)
        try:
            yield self.workspace_path/"state"
        finally:
            private(self.workspace_path, True)
            shutil.rmtree(self.workspace_path)

    def key(self,ident):
        return read_key(self.keys/(key_id(ident)+".key"))

    def head(self):
        def unique(pairs):
            out={}
            for key,value in pairs:
                if key in out:
                    raise ValueError("duplicate anchor member")
                out[key]=value
            return out
        record=json.loads(read_private(self.anchor,4096),object_pairs_hook=unique)
        if type(record) is not dict or set(record)!={"generation","key_id","sha256"}:
            raise ValueError("invalid anchor")
        if type(record["generation"]) is not int or not 1<=record["generation"]<2**63-1:
            raise ValueError("invalid generation")
        key_id(record["key_id"])
        if type(record["sha256"]) is not str or not re.fullmatch(r"[a-f0-9]{64}",record["sha256"]):
            raise ValueError("invalid digest")
        return record

    def matches(self,path,digest):
        try: blob=read_private(path,LIMIT)
        except FileNotFoundError: return None
        return blob if sha(blob)==digest else None

    def promote(self):
        os.replace(self.pending,self.snapshot)
        sync_dir(self.directory)

    def recover(self):
        head=self.head()
        current=self.matches(self.snapshot,head["sha256"])
        if current is not None:
            # Pending from a transaction that did not commit its anchor.
            if os.path.lexists(self.pending):
                read_private(self.pending,LIMIT)
                self.pending.unlink();sync_dir(self.directory)
            return head,current
        candidate=self.matches(self.pending,head["sha256"])
        if candidate is None:
            raise ValueError("committed ciphertext absent or rolled back")
        self.promote()
        return head,candidate

    def publish(self,blob,ident,generation):
        if generation>=2**63-1: raise ValueError("generation exhausted")
        atomic(self.pending,blob)
        # Commit point: authoritative anchor published only after durable ciphertext.
        record={"generation":generation,"key_id":ident,"sha256":sha(blob)}
        atomic(self.anchor,(json.dumps(record,sort_keys=True,separators=(",",":"))+"\n").encode())
        self.promote()

    def initialize(self):
        with self.lock():
            if any(os.path.lexists(p) for p in (self.anchor,self.pending,self.snapshot)):
                raise FileExistsError("existing state; do not silently initialize")
            with self.workspace() as root:
                JournalCatalog.initialize(root)
                self.publish(seal(root,self.key(self.initial)),self.initial,1)

    @contextlib.contextmanager
    def session(self,*,write=False):
        with self.lock():
            with self.workspace() as root:
                head,blob=self.recover()
                key=self.key(head["key_id"])
                restore(blob,key,root)
                yield JournalCatalog(root)
                if write:
                    self.publish(seal(root,key),head["key_id"],head["generation"]+1)

    def rotate(self,new_id):
        new_id=key_id(new_id)
        with self.lock():
            with self.workspace() as root:
                head,blob=self.recover()
                old=self.key(head["key_id"])
                new=self.key(new_id)
                if new_id==head["key_id"] or old==new:
                    raise ValueError("distinct new key required")
                restore(blob,old,root)
                self.publish(seal(root,new),new_id,head["generation"]+1)
