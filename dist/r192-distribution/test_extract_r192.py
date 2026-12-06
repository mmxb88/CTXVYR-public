import hashlib
import io
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import extract_r192 as e


class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.archive = self.root / 'archive.zip'
        self.target = self.root / 'output'

    def fixture(self, members):
        with zipfile.ZipFile(self.archive, 'w') as z:
            for name, data in members:
                z.writestr(name, data)
        raw = self.archive.read_bytes()
        return patch.multiple(e, SIZE=len(raw), SHA256=hashlib.sha256(raw).hexdigest())

    def refuse(self, members):
        with self.fixture(members), self.assertRaises(ValueError):
            e.extract(self.archive, self.target)
        self.assertFalse(self.target.exists())

    def test_valid(self):
        with self.fixture([('kit/', b''), ('kit/file.txt', b'hello')]):
            report = e.extract(self.archive, self.target)
        self.assertEqual((self.target / 'kit/file.txt').read_bytes(), b'hello')
        self.assertEqual((self.target / 'kit/file.txt').stat().st_mode & 0o777, 0o600)
        self.assertFalse(report['installation_verified'])

    def test_traversal(self):
        self.refuse([('../escape', b'bad')])
        self.assertFalse((self.root / 'escape').exists())

    def test_absolute(self):
        self.refuse([('/etc/example', b'bad')])

    def test_backslash(self):
        self.refuse([('kit\\escape', b'bad')])

    def test_symlink(self):
        info = zipfile.ZipInfo('link')
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        self.refuse([(info, b'../escape')])

    def test_duplicate(self):
        with self.assertWarns(UserWarning):
            self.refuse([('file', b'one'), ('file', b'two')])

    def test_collision(self):
        self.refuse([('file', b'one'), ('file/child', b'two')])

    def test_expansion_limit(self):
        with patch.object(e, 'MAX_BYTES', 2):
            self.refuse([('file', b'abc')])

    def test_member_limit(self):
        with patch.object(e, 'MAX_MEMBERS', 1):
            self.refuse([('one', b'a'), ('two', b'b')])

    def test_digest_mismatch(self):
        with self.fixture([('file', b'a')]), patch.object(e, 'SHA256', '0' * 64):
            with self.assertRaises(ValueError):
                e.extract(self.archive, self.target)
        self.assertFalse(self.target.exists())

    def test_existing_destination(self):
        self.target.mkdir()
        (self.target / 'keep').write_text('unchanged')
        with self.fixture([('file', b'a')]), self.assertRaises(ValueError):
            e.extract(self.archive, self.target)
        self.assertEqual((self.target / 'keep').read_text(), 'unchanged')

    def test_symlink_archive(self):
        with self.fixture([('file', b'a')]):
            link = self.root / 'link.zip'
            link.symlink_to(self.archive)
            with self.assertRaises(OSError):
                e.extract(link, self.target)
        self.assertFalse(self.target.exists())


if __name__ == '__main__':
    unittest.main()
