"""R7 account and project metadata catalog. Trusted local filesystem only."""
from contextlib import closing, contextmanager
import os
from pathlib import Path
import re
import sqlite3
import stat
import uuid

class Refused(Exception): pass
class Conflict(Exception): pass

def account_id(value):
    if type(value) is not str or not re.fullmatch(r"[a-f0-9]{64}", value):
        raise ValueError("invalid account")
    return value

def slug(value):
    if type(value) is not str or not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", value):
        raise ValueError("invalid project")
    return value

def revision(value):
    if type(value) is not int or not 1 <= value < 2**63-1:
        raise ValueError("invalid revision")
    return value

def private(path, directory=False):
    s = path.lstat()
    if s.st_uid != os.getuid() or s.st_mode & 0o077 or not (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode) and s.st_nlink == 1):
        raise ValueError("private storage required")
    return path

def root_path(root):
    if not root.is_absolute() or root.resolve() != root:
        raise ValueError("canonical root required")
    return private(root, True)

SCHEMA = """
CREATE TABLE accounts(id TEXT PRIMARY KEY, enabled INTEGER NOT NULL CHECK(enabled IN (0,1)));
CREATE TABLE projects(
    id TEXT PRIMARY KEY,
    owner TEXT NOT NULL REFERENCES accounts(id),
    slug TEXT NOT NULL,
    version INTEGER NOT NULL CHECK(version > 0),
    deleted INTEGER NOT NULL CHECK(deleted IN (0,1)),
    UNIQUE(owner, slug)
);
"""

class Catalog:
    @classmethod
    def initialize(cls, root):
        if not root.is_absolute() or root.parent.resolve() != root.parent:
            raise ValueError("canonical root required")
        root.mkdir(mode=0o700)
        path = root_path(root) / "catalog.sqlite3"
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        with closing(sqlite3.connect(path)) as db:
            db.executescript(SCHEMA)
        return cls(root)

    def __init__(self, root):
        self.root = root_path(root)
        self.path = private(self.root / "catalog.sqlite3")

    @contextmanager
    def transaction(self):
        root_path(self.root)
        with closing(sqlite3.connect(private(self.path).as_uri()+"?mode=rw", uri=True, timeout=2)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                db.execute("BEGIN IMMEDIATE")
                yield db

    @staticmethod
    def active(db, account):
        if not db.execute("SELECT 1 FROM accounts WHERE id=? AND enabled=1",(account_id(account),)).fetchone():
            raise Refused("account unavailable")

    def register(self, account):
        account_id(account)
        with self.transaction() as db:
            row = db.execute("SELECT enabled FROM accounts WHERE id=?",(account,)).fetchone()
            if row is None:
                if db.execute("SELECT count(*) FROM accounts").fetchone()[0] >= 1000:
                    raise Conflict("account quota")
                db.execute("INSERT INTO accounts VALUES (?,1)",(account,))
            self.active(db,account)
        return {"registered":True}

    def disable(self, account):
        # Operator only, never a public HTTP route. Disabled identities cannot re-register.
        with self.transaction() as db:
            db.execute("UPDATE accounts SET enabled=0 WHERE id=?",(account_id(account),))

    def list(self, account):
        with self.transaction() as db:
            self.active(db,account)
            return [dict(r) for r in db.execute("SELECT id,slug,version FROM projects WHERE owner=? AND deleted=0 ORDER BY slug",(account,))]

    def create(self, account, name):
        slug(name)
        with self.transaction() as db:
            self.active(db,account)
            if db.execute("SELECT count(*) FROM projects WHERE owner=?",(account,)).fetchone()[0] >= 100:
                raise Conflict("project quota")
            ident = uuid.uuid4().hex
            try:
                db.execute("INSERT INTO projects VALUES (?,?,?,1,0)",(ident,account,name))
            except sqlite3.IntegrityError:
                raise Conflict("project unavailable") from None
            return {"id":ident,"slug":name,"version":1}

    def change(self, account, name, expected, new_name=None):
        slug(name); revision(expected)
        if new_name is not None: slug(new_name)
        with self.transaction() as db:
            self.active(db,account)
            row = db.execute("SELECT id,version FROM projects WHERE owner=? AND slug=? AND deleted=0",(account,name)).fetchone()
            if row is None: raise Refused("project unavailable")
            if row["version"] != expected: raise Conflict("stale revision")
            try:
                if new_name is None:
                    db.execute("UPDATE projects SET deleted=1,version=version+1 WHERE id=?",(row["id"],))
                    return {"deleted":True,"version":expected+1}
                db.execute("UPDATE projects SET slug=?,version=version+1 WHERE id=?",(new_name,row["id"]))
            except sqlite3.IntegrityError:
                raise Conflict("project unavailable") from None
            return {"id":row["id"],"slug":new_name,"version":expected+1}
