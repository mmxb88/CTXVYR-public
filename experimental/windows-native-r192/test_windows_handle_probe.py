import os
import pathlib
import subprocess
import tempfile
import unittest

import windows_handle_probe as p


@unittest.skipUnless(os.name == 'nt', 'native Windows required')
class NativeSnapshot(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='r192native-', dir=os.environ.get('RUNNER_TEMP'))
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name).resolve()
        self.file = self.root / 'sample.txt'
        self.file.write_bytes(b'synthetic')

    def inspect(self, path, directory=False):
        return p.inspect(str(self.root), str(path), directory=directory)

    def test_file(self):
        a = self.inspect(self.file)
        b = self.inspect(self.file)
        self.assertTrue(a['handle_snapshot_passed'])
        self.assertEqual(a['filesystem'], 'NTFS')
        self.assertEqual(a['file_index'], b['file_index'])
        self.assertEqual(a['volume_serial'], b['volume_serial'])
        self.assertEqual(a['link_count'], 1)
        self.assertFalse(a['filesystem_trust_verified'])
        self.assertFalse(a['owner_acl_verified'])
        self.assertFalse(a['race_free_open_verified'])

    def test_directory(self):
        sub = self.root / 'nested'
        sub.mkdir()
        self.assertTrue(self.inspect(sub, directory=True)['directory'])

    def test_wrong_type(self):
        with self.assertRaises(ValueError):
            self.inspect(self.file, directory=True)

    def test_hardlink(self):
        alias = self.root / 'alias.txt'
        os.link(self.file, alias)
        for item in (alias, self.file):
            with self.subTest(item=item), self.assertRaises(ValueError):
                self.inspect(item)

    def test_missing(self):
        with self.assertRaises(OSError):
            self.inspect(self.root / 'missing.txt')

    def test_outside(self):
        with self.assertRaises(ValueError):
            self.inspect(self.root.parent / 'outside.txt')

    def test_junction_and_intermediate(self):
        target = self.root / 'real'
        target.mkdir()
        (target / 'data.txt').write_bytes(b'synthetic')
        junction = self.root / 'junction'
        r = subprocess.run(['cmd.exe', '/d', '/c', 'mklink', '/J', str(junction), str(target)],
                           capture_output=True, text=True, timeout=15)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.addCleanup(os.rmdir, junction)
        for item, isdir in [(junction, True), (junction / 'data.txt', False)]:
            with self.subTest(item=item), self.assertRaises(ValueError):
                self.inspect(item, directory=isdir)


if __name__ == '__main__':
    unittest.main()
