"""R77 bounded provider backup encryption filter, qualification candidate only."""
import os
import resource
import stat
import sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC=b"CTXVYR-PG-BACKUP-v1\x00"
LIMIT=64*1024*1024
OVERHEAD=len(MAGIC)+12+16

def read_key(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as stream:
        info=os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or stat.S_IMODE(info.st_mode)!=0o600 or info.st_nlink!=1 or info.st_size!=32:
            raise ValueError("invalid independent key file")
        key=stream.read(33)
        if len(key)!=32:raise ValueError("invalid key length")
        return key

def seal(key,raw):
    if not 5<=len(raw)<=LIMIT or not raw.startswith(b"PGDMP"):
        raise ValueError("invalid bounded PostgreSQL custom dump")
    nonce=os.urandom(12)
    return MAGIC+nonce+AESGCM(key).encrypt(nonce,raw,MAGIC)

def open_backup(key,blob):
    if not OVERHEAD+5<=len(blob)<=OVERHEAD+LIMIT or not blob.startswith(MAGIC):
        raise ValueError("invalid backup envelope")
    nonce=blob[len(MAGIC):len(MAGIC)+12]
    raw=AESGCM(key).decrypt(nonce,blob[len(MAGIC)+12:],MAGIC)
    if not raw.startswith(b"PGDMP"):raise ValueError("invalid restored dump")
    return raw

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if len(sys.argv)!=3 or sys.argv[1] not in ("seal","open"):
        raise ValueError("invalid command")
    key=read_key(sys.argv[2])
    if sys.stdout.isatty():raise ValueError("binary pipeline required")
    encrypt=sys.argv[1]=="seal"
    maximum=LIMIT if encrypt else LIMIT+OVERHEAD
    raw=sys.stdin.buffer.read(maximum+1)
    if len(raw)>maximum:raise ValueError("backup bound exceeded")
    # Authenticate all bytes before releasing any decrypted output.
    result=seal(key,raw) if encrypt else open_backup(key,raw)
    sys.stdout.buffer.write(result)
    sys.stdout.buffer.flush()

if __name__=="__main__":
    try:main()
    except Exception:
        print("CTXVYR provider backup operation refused.",file=sys.stderr)
        sys.exit(1)
