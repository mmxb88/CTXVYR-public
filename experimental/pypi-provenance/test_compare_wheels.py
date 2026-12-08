import hashlib
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile
from compare_wheels import inventory, compare


class Tests(unittest.TestCase):
    def test_archive(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'fixture.whl'
            with ZipFile(p, 'w') as z:
                z.writestr('aco/a.py', 'raise RuntimeError("never execute")')
                z.writestr('demo.dist-info/METADATA', 'Name: demo')
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            r = inventory(p, digest)
            self.assertEqual(list(r), ['aco/a.py'])
            with self.assertRaises(ValueError):
                inventory(p, '0' * 64)

    def test_duplicate(self):
        import warnings
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'fixture.whl'
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', UserWarning)
                with ZipFile(p, 'w') as z:
                    z.writestr('aco/a.py', 'one')
                    z.writestr('aco/a.py', 'two')
            with self.assertRaises(ValueError):
                inventory(p, hashlib.sha256(p.read_bytes()).hexdigest())

    def test_compare(self):
        r = compare({'a': '1', 'b': '2', 'c': '3'}, {'a': '1', 'b': '9', 'd': '4'})
        self.assertEqual(r['identical'], ['a'])
        self.assertEqual(r['changed'], ['b'])
        self.assertEqual(r['legacy_only'], ['c'])
        self.assertEqual(r['pypi_only'], ['d'])
        self.assertFalse(r['runtime_python_sources_identical'])

    def test_equal_not_provenance(self):
        r = compare({'a': '1'}, {'a': '1'})
        self.assertTrue(r['runtime_python_sources_identical'])
        self.assertFalse(r['original_build_provenance_established'])
        self.assertFalse(r['reproducible_build_established'])


if __name__ == '__main__':
    unittest.main()
