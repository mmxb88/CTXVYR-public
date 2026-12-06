import tempfile,unittest,shutil,os
from pathlib import Path
from prepare import prepare,inventory
ROOT=Path(__file__).resolve().parent/'kit'
CACHE=Path(os.environ['CTXVYR_SDK_CACHE'])
class Test(unittest.TestCase):
    def test_exact(self):
        with tempfile.TemporaryDirectory() as d:
            t=Path(d)/'full';self.assertEqual(prepare(ROOT,t,CACHE),114);self.assertEqual(inventory(t),inventory(CACHE.parent))
    def test_existing(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):prepare(ROOT,Path(d),CACHE)
    def test_bad_cache(self):
        with tempfile.TemporaryDirectory() as d:
            c=Path(d)/'cache';shutil.copytree(CACHE,c);next(c.glob('*.whl')).write_bytes(b'bad');t=Path(d)/'full'
            with self.assertRaises(ValueError):prepare(ROOT,t,c)
            self.assertFalse(t.exists())
    def test_missing_cache(self):
        with tempfile.TemporaryDirectory() as d:
            c=Path(d)/'cache';c.mkdir();t=Path(d)/'full'
            with self.assertRaises(ValueError):prepare(ROOT,t,c)
            self.assertFalse(t.exists())
    def test_modified_source(self):
        with tempfile.TemporaryDirectory() as d:
            c=Path(d)/'kit';shutil.copytree(ROOT,c);(c/'install.py').write_bytes(b'bad');t=Path(d)/'full'
            with self.assertRaises(ValueError):prepare(c,t,CACHE)
            self.assertFalse(t.exists())
    def test_extra_file(self):
        with tempfile.TemporaryDirectory() as d:
            c=Path(d)/'kit';shutil.copytree(ROOT,c);(c/'extra').touch();t=Path(d)/'full'
            with self.assertRaises(ValueError):prepare(c,t,CACHE)
    def test_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            c=Path(d)/'kit';shutil.copytree(ROOT,c);(c/'alias').symlink_to(c/'install.py');t=Path(d)/'full'
            with self.assertRaises(ValueError):prepare(c,t,CACHE)
if __name__=='__main__':unittest.main(verbosity=2)
