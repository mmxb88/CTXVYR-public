import os
from pathlib import Path
import tempfile
import unittest
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from aco.journal import Journal
from vault import Vault, check_runtime
from bridge import invoke
from catalog import Refused

A="a"*64
B="b"*64
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.runtime=Path(os.environ["CTXVYR_TEST_RUNTIME"])
        self.vdir=self.root/"vault"; self.vdir.mkdir(mode=0o700)
        self.kdir=self.root/"key"; self.kdir.mkdir(mode=0o700)
        self.key=self.kdir/"key.bin"
        self.key.write_bytes(AESGCM.generate_key(bit_length=256));self.key.chmod(0o600)
        self.v=Vault(self.vdir,self.runtime,self.key)
        self.v.initialize()
    def seed(self):
        with self.v.session(write=True) as cat:
            cat.register(A);cat.register(B)
            for owner,value in ((A,"Quebec"),(B,"Tokyo")):
                p=cat.create(owner,"work")
                ident,path,_=cat.journal(p["id"])
                with Journal(path,ident) as j:
                    j.commit("test-1",[dict(id="c1",key="region",kind="constraint",version=1,at="2026-01-01T00:00:00.000000Z",source="synthetic-test",value=value,supersedes=None,expires=None,evidence=[])])
    def test_real_engine_and_ciphertext_only(self):
        self.seed()
        before=self.v.snapshot.read_bytes()
        for owner,expected in ((A,"Quebec"),(B,"Tokyo")):
            result=invoke("lookup",{"project":"work","keys":["region"]},self.v,owner)
            self.assertFalse(result.isError)
            self.assertEqual(result.structuredContent["entries"][0]["value"],expected)
        self.assertEqual(self.v.snapshot.read_bytes(),before)
        self.assertEqual({p.name for p in self.vdir.iterdir()},{"state.enc","vault.lock"})
        self.assertNotIn(b"SQLite format 3",before)
        self.assertNotIn(b"Quebec",before)
        self.assertEqual(list(self.runtime.iterdir()),[])
    def test_reopen_revocation_and_aborted_write(self):
        self.seed()
        before=self.v.snapshot.read_bytes()
        with self.assertRaises(RuntimeError):
            with self.v.session(write=True) as cat:
                cat.disable(A)
                raise RuntimeError("abort")
        self.assertEqual(self.v.snapshot.read_bytes(),before)
        self.assertEqual(len(self.v.list(A)),1)
        with self.v.session(write=True) as cat: cat.disable(A)
        reopened=Vault(self.vdir,self.runtime,self.key)
        with self.assertRaises(Refused):reopened.list(A)
        self.assertEqual(len(reopened.list(B)),1)
        self.assertEqual(list(self.runtime.iterdir()),[])
    def test_exclusive_lock(self):
        with self.v.session():
            with self.assertRaises(BlockingIOError):
                with Vault(self.vdir,self.runtime,self.key).session(): pass
    def test_key_and_tampering(self):
        self.seed()
        original=self.key.read_bytes()
        self.key.chmod(0o644)
        with self.assertRaises(ValueError):self.v.list(A)
        self.key.chmod(0o600)
        self.key.write_bytes(AESGCM.generate_key(bit_length=256))
        with self.assertRaises(InvalidTag):self.v.list(A)
        self.key.write_bytes(original)
        blob=self.v.snapshot.read_bytes()
        self.v.snapshot.write_bytes(blob[:-1]+bytes([blob[-1]^1]))
        with self.assertRaises(InvalidTag):self.v.list(A)
        self.assertEqual(list(self.runtime.iterdir()),[])
    def test_disk_workspace_refused(self):
        with self.assertRaises(ValueError):check_runtime(self.vdir)

if __name__=="__main__":unittest.main(verbosity=2)
