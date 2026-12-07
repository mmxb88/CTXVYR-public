import contextlib
import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_handoff_r192 as v


class HandoffTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / 'kit'
        self.root.mkdir()
        (self.root / 'sdk-wheels').mkdir()
        self.names = [f'sdk-wheels/w{i}' for i in range(29)] + [f'f{i}' for i in range(85)]
        self.lines = []
        for name in self.names:
            data = name.encode()
            (self.root / name).write_bytes(data)
            self.lines.append(f'{hashlib.sha256(data).hexdigest()}  {name}')
        self.pin = self.write_manifest(self.lines)
        mock = patch.object(v, 'PIN', self.pin)
        mock.start()
        self.addCleanup(mock.stop)

    def write_manifest(self, lines):
        raw = ('\n'.join(lines) + '\n').encode()
        (self.root / 'SHA256SUMS.txt').write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()

    def test_exact(self):
        report = v.verify(self.root)
        self.assertEqual(report['verified_files'], 114)
        self.assertTrue(report['integrity_verified'])
        self.assertFalse(report['installation_verified'])
        self.assertTrue(report['operator_review_required'])

    def test_modified(self):
        (self.root / 'f0').write_text('wrong')
        with self.assertRaises(ValueError): v.verify(self.root)

    def test_missing(self):
        (self.root / 'f0').unlink()
        with self.assertRaises(ValueError): v.verify(self.root)

    def test_extra(self):
        (self.root / 'extra').touch()
        with self.assertRaises(ValueError): v.verify(self.root)

    def test_symlink_file(self):
        (self.root / 'f0').unlink()
        (self.root / 'f0').symlink_to('f1')
        with self.assertRaises(OSError): v.verify(self.root)

    def test_symlink_dir(self):
        (self.root / 'alias').symlink_to('sdk-wheels')
        with self.assertRaises(ValueError): v.verify(self.root)

    def test_hardlink(self):
        os.link(self.root / 'f0', self.root.parent / 'external')
        with self.assertRaises(ValueError): v.verify(self.root)

    def test_fifo(self):
        (self.root / 'f0').unlink()
        os.mkfifo(self.root / 'f0')
        with self.assertRaises(ValueError): v.verify(self.root)

    def test_manifest_tamper(self):
        self.write_manifest(self.lines[:-1])
        with self.assertRaises(ValueError): v.verify(self.root)

    def test_manifest_traversal(self):
        lines = self.lines.copy()
        lines[-1] = lines[-1].split('  ')[0] + '  ../escape'
        with patch.object(v, 'PIN', self.write_manifest(lines)), self.assertRaises(ValueError):
            v.verify(self.root)

    def test_operator_snapshot_refusal(self):
        self.root.chmod(0o777)
        with self.assertRaises(ValueError): v.verify(self.root, operator=True)

    def test_cli_reports_failure(self):
        (self.root / 'f0').unlink()
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(v.main([str(self.root)]), 2)
        self.assertFalse(json.loads(out.getvalue())['integrity_verified'])


if __name__ == '__main__':
    unittest.main()
