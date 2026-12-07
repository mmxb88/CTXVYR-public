"""R8 real engine journal creation; trusted local filesystem, staging only."""
from pathlib import Path
import re
import sqlite3
import uuid
from aco.journal import Journal
from catalog import Catalog, Conflict, Refused, private, slug

class JournalCatalog(Catalog):
    def create(self, account, name):
        slug(name)
        with self.transaction() as db:
            self.active(db,account)
            if db.execute("SELECT count(*) FROM projects WHERE owner=?",(account,)).fetchone()[0]>=100:
                raise Conflict("project quota")
            if db.execute("SELECT 1 FROM projects WHERE owner=? AND slug=?",(account,name)).fetchone():
                raise Conflict("project unavailable")
            ident=uuid.uuid4().hex
            directory=self.root/ident
            directory.mkdir(mode=0o700)
            # If initialization or catalog commit fails, leave an inaccessible orphan
            # for operator recovery; never delete on ambiguous commit outcome.
            with Journal(directory,ident):
                pass
            self.journal(ident)
            db.execute("INSERT INTO projects VALUES (?,?,?,1,0)",(ident,account,name))
            return {"id":ident,"slug":name,"version":1}

    def journal(self, ident):
        if type(ident) is not str or not re.fullmatch(r"[a-f0-9]{32}",ident):
            raise ValueError("invalid journal identifier")
        directory=private(self.root/ident,True)
        files=list(directory.glob("*.sqlite3"))
        if len(files)!=1:
            raise ValueError("unexpected journal inventory")
        return ident,directory,private(files[0])

    def select(self, account, name):
        slug(name)
        with self.transaction() as db:
            self.active(db,account)
            row=db.execute("SELECT id FROM projects WHERE owner=? AND slug=? AND deleted=0",(account,name)).fetchone()
            if row is None: raise Refused("project unavailable")
            return self.journal(row["id"])
