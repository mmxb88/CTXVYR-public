import os
from pathlib import Path
import tempfile
import unittest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
from aco.journal import Journal
from anchored_vault import AnchoredVault, atomic
from backup import restore
from bridge import invoke
from catalog import Refused

A="a"*64
B="b"*64
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.runtime=Path(os.environ["CTXVYR_TEST_RUNTIME"])
        self.vdir=self.root/"vault";self.vdir.mkdir(mode=0o700)
        self.keys=self.root/"keys";self.keys.mkdir(mode=0o700)
        self.anchor=self.root/"anchor";self.anchor.mkdir(mode=0o700)
        for name in ("first","second"):
            p=self.keys/(name+".key");p.write_bytes(AESGCM.generate_key(bit_length=256));p.chmod(0o600)
        self.v=self.open()
        self.v.initialize()
        with self.v.session(write=True) as cat:
            cat.register(A);cat.register(B)
            for account,value in ((A,"Quebec"),(B,"Tokyo")):
                p=cat.create(account,"work")
                ident,path,_=cat.journal(p["id"])
                with Journal(path,ident) as j:
                    j.commit("test-1",[dict(id="c1",key="region",kind="constraint",version=1,at="2026-01-01T00:00:00.000000Z",source="synthetic-test",value=value,supersedes=None,expires=None,evidence=[])])
    def open(self,cls=AnchoredVault):
        return cls(self.vdir,self.runtime,self.keys,self.anchor,"first")
    def lookup(self,v,account,value):
        r=invoke("lookup",{"project":"work","keys":["region"]},v,account)
        self.assertFalse(r.isError)
        self.assertEqual(r.structuredContent["entries"][0]["value"],value)
    def test_rotation(self):
        old=self.v.snapshot.read_bytes();head=self.v.head()
        self.v.rotate("second")
        self.assertEqual(self.v.head()["generation"],head["generation"]+1)
        self.assertEqual(self.v.head()["key_id"],"second")
        self.assertNotEqual(self.v.snapshot.read_bytes(),old)
        (self.keys/"first.key").unlink()
        self.lookup(self.open(),A,"Quebec");self.lookup(self.open(),B,"Tokyo")
        with self.assertRaises(ValueError):self.v.rotate("second")
    def test_rollback_refused(self):
        old=self.v.snapshot.read_bytes()
        with self.v.session(write=True) as cat:cat.disable(A)
        head=self.v.anchor.read_bytes()
        atomic(self.v.snapshot,old)
        with self.assertRaises(ValueError):self.open().list(A)
        self.assertEqual(self.v.anchor.read_bytes(),head)
    def test_aborted_and_pending_before_commit(self):
        head=self.v.anchor.read_bytes();blob=self.v.snapshot.read_bytes()
        with self.assertRaises(RuntimeError):
            with self.v.session(write=True) as cat:
                cat.disable(A);raise RuntimeError("abort")
        atomic(self.v.pending,b"uncommitted")
        self.lookup(self.open(),A,"Quebec")
        self.assertEqual(self.v.anchor.read_bytes(),head)
        self.assertEqual(self.v.snapshot.read_bytes(),blob)
        self.assertFalse(self.v.pending.exists())
    def test_actual_abrupt_exit_after_anchor(self):
        class CrashVault(AnchoredVault):
            def promote(self):os._exit(73)
        pid=os.fork()
        if pid==0:
            try:
                with self.open(CrashVault).session(write=True) as cat:cat.disable(A)
            except BaseException:os._exit(74)
            os._exit(75)
        _,status=os.waitpid(pid,0)
        self.assertEqual(os.waitstatus_to_exitcode(status),73)
        self.assertTrue(self.v.pending.exists())
        recovered=self.open()
        with self.assertRaises(Refused):recovered.list(A)
        self.lookup(recovered,B,"Tokyo")
        self.assertFalse(recovered.pending.exists())
        # SIGKILL/_exit can leave volatile directories; operator cleanup is separate.
        for p in self.runtime.iterdir():
            if p.name.startswith("ctxvyr-"):
                import shutil
                shutil.rmtree(p)
    def test_missing_anchor_and_missing_key(self):
        head=self.v.anchor.read_bytes();self.v.anchor.unlink()
        with self.assertRaises(FileNotFoundError):self.open().list(A)
        with self.assertRaises(FileExistsError):self.open().initialize()
        atomic(self.v.anchor,head)
        (self.keys/"first.key").unlink()
        with self.assertRaises(FileNotFoundError):self.open().list(A)
    def test_bad_key_and_tamper(self):
        p=self.keys/"first.key";p.write_bytes(AESGCM.generate_key(bit_length=256))
        with self.assertRaises(InvalidTag):self.v.list(A)
        blob=self.v.snapshot.read_bytes()
        atomic(self.v.snapshot,blob[:-1]+bytes([blob[-1]^1]))
        with self.assertRaises(ValueError):self.v.list(A)

if __name__=="__main__":unittest.main(verbosity=2)
