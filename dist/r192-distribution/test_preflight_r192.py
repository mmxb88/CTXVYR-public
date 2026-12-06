import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import preflight_r192 as p


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'fixture.zip'
        self.path.write_bytes(b'fixture')
        for key, value in [('SIZE', 7), ('SHA256', hashlib.sha256(b'fixture').hexdigest())]:
            mock = patch.object(p, key, value)
            mock.start()
            self.addCleanup(mock.stop)

    def test_exact(self):
        self.assertTrue(p.inspect_archive(self.path)['verified'])

    def test_changed(self):
        self.path.write_bytes(b'fIxture')
        with self.assertRaises(ValueError):
            p.inspect_archive(self.path)

    def test_short(self):
        self.path.write_bytes(b'fix')
        with self.assertRaises(ValueError):
            p.inspect_archive(self.path)

    def test_extra(self):
        self.path.write_bytes(b'fixture!')
        with self.assertRaises(ValueError):
            p.inspect_archive(self.path)

    def test_missing(self):
        with self.assertRaises(OSError):
            p.inspect_archive(self.path.with_name('missing'))

    def test_ready(self):
        with patch.object(p, 'prerequisites', return_value={'test': True}), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(p.main([str(self.path)]), 0)
        self.assertFalse(json.loads(out.getvalue())['installation_verified'])

    def test_not_ready(self):
        with patch.object(p, 'prerequisites', return_value={'test': False}), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(p.main([str(self.path)]), 3)

    def test_invalid_exit(self):
        self.path.write_bytes(b'wrong')
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(p.main([str(self.path)]), 2)


if __name__ == '__main__':
    unittest.main()
