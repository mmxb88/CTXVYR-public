import hashlib
from pathlib import Path
import tempfile
import unittest
from prepare import prepare,verify,manifest,SOURCE,LOCK
class PrepareTests(unittest.TestCase):
    def test_verified_atomic_distribution(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            raw={"staging.py":b"candidate","requirements.lock":b"lock"}
            m={"sha256":{k:hashlib.sha256(v).hexdigest() for k,v in raw.items()},"source_prefix":"experimental/remote-mcp-r33/","lock_path":"experimental/remote-mcp-r3/requirements-linux-cp312.lock"}
            calls=[]
            def fetch(url):
                calls.append(url)
                return raw["requirements.lock" if LOCK in url else "staging.py"]
            dest=root/"candidate"
            self.assertEqual(prepare(dest,m,retrieve=fetch),2)
            self.assertEqual(verify(dest,m),2)
            self.assertTrue(any(SOURCE in u for u in calls))
            with self.assertRaises(ValueError):prepare(dest,m,retrieve=fetch)
            (dest/"staging.py").write_bytes(b"tamper")
            with self.assertRaises(ValueError):verify(dest,m)
            with self.assertRaises(ValueError):prepare(root/"failed",m,retrieve=lambda _:b"tampered")
            self.assertFalse((root/"failed").exists())
            self.assertEqual(list(root.iterdir()),[dest])
    def test_pinned_manifest(self):
        m=manifest(Path(__file__).with_name("manifest.json"))
        self.assertEqual(m["source_commit"],SOURCE);self.assertFalse(m["production_ready"])
if __name__=="__main__":unittest.main(verbosity=2)
