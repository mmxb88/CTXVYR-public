"""Operator-provisioned synthetic catalog; no public writes or real accounts."""
from contextlib import closing
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import uuid
from aco.journal import Journal

AT='2026-01-01T00:00:00.000000Z'
AS_OF='2026-01-03T00:00:00.000000Z'
def private(path, directory):
    s=path.lstat()
    if s.st_uid!=os.getuid() or s.st_mode & 0o077 or not (
        stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode) and s.st_nlink==1):
        raise ValueError('private storage required')
    return path

def validate_root(root):
    if not root.is_absolute() or root.resolve()!=root:
        raise ValueError('canonical storage root required')
    return private(root,True)

def provision(root):
    os.umask(0o077)
    root.mkdir(mode=0o700)
    validate_root(root)
    with closing(sqlite3.connect(root/'catalog.sqlite3')) as db:
        db.execute('CREATE TABLE projects (subject TEXT NOT NULL, slug TEXT NOT NULL, journal_id TEXT NOT NULL UNIQUE, enabled INTEGER NOT NULL CHECK(enabled IN (0,1)), PRIMARY KEY(subject,slug))')
        for subject,slug,region in [('alice','work','Quebec'),('alice','research','Paris'),('bob','work','Tokyo')]:
            ident=uuid.uuid4().hex
            path=root/ident
            with Journal(path,ident) as journal:
                cursor=journal.commit('fixture-1',[dict(id='c1',key='region',kind='constraint',version=1,
                    at=AT,source='synthetic-operator-fixture',value=region,supersedes=None,expires=None,evidence=[])])
                if cursor!=1:raise ValueError('fixture commit refused')
            db.execute('INSERT INTO projects VALUES (?,?,?,1)',(subject,slug,ident))
        db.commit()
    private(root/'catalog.sqlite3',False)

class Store:
    def __init__(self,root):
        self.root=validate_root(root)
        private(root/'catalog.sqlite3',False)
    def connection(self):
        return sqlite3.connect(private(self.root/'catalog.sqlite3',False).as_uri()+'?mode=ro',uri=True,timeout=2)
    def list(self,subject):
        with closing(self.connection()) as db:
            return [r[0] for r in db.execute('SELECT slug FROM projects WHERE subject=? AND enabled=1 ORDER BY slug',(subject,))]
    def select(self,subject,slug):
        if type(slug) is not str or not re.fullmatch(r'[a-z][a-z0-9-]{0,31}',slug):
            raise ValueError('invalid project')
        with closing(self.connection()) as db:
            row=db.execute('SELECT journal_id FROM projects WHERE subject=? AND slug=? AND enabled=1',(subject,slug)).fetchone()
        if not row or not re.fullmatch(r'[a-f0-9]{32}',row[0]):
            raise ValueError('project unavailable')
        ident=row[0]
        directory=private(self.root/ident,True)
        files=list(directory.glob('*.sqlite3'))
        if len(files)!=1:raise ValueError('unexpected journal inventory')
        return ident,directory,private(files[0],False)

if __name__=='__main__':
    if len(sys.argv)!=3 or sys.argv[1]!='provision-synthetic':
        raise SystemExit('usage: store.py provision-synthetic /absolute/new/root')
    provision(Path(sys.argv[2]))
