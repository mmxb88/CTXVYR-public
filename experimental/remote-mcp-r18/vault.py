"""R10 encrypted persistent snapshots with short-lived, non-swappable tmpfs workspaces.

Single trusted Linux operator, bounded small datasets. Not SQLCipher or an HSM.
"""
import contextlib
import fcntl
import os
from pathlib import Path
import re
import stat
import tempfile
from backup import seal, restore, MAX, MAGIC
from catalog import private, root_path
from journal_catalog import JournalCatalog

LIMIT=MAX+len(MAGIC)+28

def unescape_mount(value):
    return re.sub(r"\\([0-7]{3})",lambda m:chr(int(m.group(1),8)),value)

def check_runtime(path):
    root_path(path)
    mounts=[]
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        left,right=line.split(" - ",1)
        fields=left.split()
        mount=Path(unescape_mount(fields[4]))
        if path==mount or mount in path.parents:
            mounts.append((len(mount.parts),mount,right.split()[0],set(fields[5].split(","))|set(right.split()[2].split(","))))
    if not mounts: raise ValueError("runtime mount unavailable")
    _,_,kind,options=max(mounts,key=lambda x:x[0])
    if kind!="tmpfs": raise ValueError("runtime must use tmpfs")
    if "noswap" not in options and len(Path("/proc/swaps").read_text().splitlines())!=1:
        raise ValueError("runtime swap protection required")
    return path

def read_private(path,limit):
    if not path.is_absolute() or path.parent.resolve()!=path.parent:
        raise ValueError("canonical file required")
    private(path.parent,True)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as stream:
        s=os.fstat(stream.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077 or s.st_nlink!=1 or s.st_size>limit:
            raise ValueError("private bounded file required")
        data=stream.read(limit+1)
        if len(data)>limit: raise ValueError("file too large")
        return data

def read_key(path):
    key=read_private(path,32)
    if len(key)!=32: raise ValueError("exact 256-bit key required")
    return key

class Vault:
    def __init__(self,directory,runtime,key_file):
        self.directory=root_path(directory)
        self.runtime=check_runtime(runtime)
        self.key_file=key_file
        if directory==runtime or directory in runtime.parents or runtime in directory.parents:
            raise ValueError("separate persistent and volatile roots required")
        if key_file==directory or directory in key_file.parents or runtime in key_file.parents:
            raise ValueError("key must be outside the vault and runtime")
        self.snapshot=directory/"state.enc"

    @contextlib.contextmanager
    def lock(self):
        fd=os.open(self.directory/"vault.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
        try:
            s=os.fstat(fd)
            if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077 or s.st_nlink!=1:
                raise ValueError("invalid lock")
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            yield
        finally: os.close(fd)

    def persist(self,blob):
        fd,name=tempfile.mkstemp(prefix=".cipher-",dir=self.directory)
        path=Path(name)
        try:
            with os.fdopen(fd,"wb") as stream:
                stream.write(blob); stream.flush(); os.fsync(stream.fileno())
            os.replace(path,self.snapshot)
            dfd=os.open(self.directory,os.O_RDONLY|os.O_DIRECTORY)
            try: os.fsync(dfd)
            finally: os.close(dfd)
        finally:
            if path.exists(): path.unlink()

    def initialize(self):
        with self.lock():
            if os.path.lexists(self.snapshot): raise FileExistsError("vault exists")
            key=read_key(self.key_file)
            with tempfile.TemporaryDirectory(dir=check_runtime(self.runtime),prefix="ctxvyr-") as d:
                root=Path(d)/"state"
                JournalCatalog.initialize(root)
                self.persist(seal(root,key))

    @contextlib.contextmanager
    def session(self,*,write=False):
        with self.lock():
            key=read_key(self.key_file)
            blob=read_private(self.snapshot,LIMIT)
            with tempfile.TemporaryDirectory(dir=check_runtime(self.runtime),prefix="ctxvyr-") as d:
                root=Path(d)/"state"
                restore(blob,key,root)
                yield JournalCatalog(root)
                if write:
                    self.persist(seal(root,key))

    def list(self,account):
        with self.session() as catalog: return catalog.list(account)
