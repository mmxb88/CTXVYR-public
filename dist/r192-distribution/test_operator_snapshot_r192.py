"""Actual ownership and permission checks using a synthetic 114-file kit."""
import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_handoff_r192 as v


@unittest.skipUnless(os.name == 'posix' and os.geteuid() == 0, 'requires isolated root-owned test environment')
class OperatorSnapshot(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='r192-fixture-', dir='/root')
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name)
        self.kit = self.parent / 'kit'
        self.kit.mkdir(mode=0o700)
        (self.kit / 'sdk-wheels').mkdir(mode=0o700)
        names = [f'sdk-wheels/w{i}' for i in range(29)] + [f'f{i}' for i in range(85)]
        lines = []
        for name in names:
            data = name.encode()
            path = self.kit / name
            path.write_bytes(data)
            path.chmod(0o600)
            lines.append(f'{hashlib.sha256(data).hexdigest()}  {name}\n')
        raw = ''.join(lines).encode()
        manifest = self.kit / 'SHA256SUMS.txt'
        manifest.write_bytes(raw)
        manifest.chmod(0o600)
        pin = patch.object(v, 'PIN', hashlib.sha256(raw).hexdigest())
        pin.start()
        self.addCleanup(pin.stop)

    def test_positive_snapshot(self):
        result = v.verify(self.kit, operator=True)
        self.assertTrue(result['integrity_verified'])
        self.assertTrue(result['operator_ownership_checked'])
        self.assertEqual(result['verified_files'], 114)
        self.assertFalse(result['installation_verified'])
        self.assertFalse(result['isolation_verified'])
        self.assertTrue(result['operator_review_required'])

    def test_writable_ancestor(self):
        self.parent.chmod(0o770)
        with self.assertRaises(ValueError):
            v.verify(self.kit, operator=True)

    def test_writable_subdirectory(self):
        (self.kit / 'sdk-wheels').chmod(0o707)
        with self.assertRaises(ValueError):
            v.verify(self.kit, operator=True)

    def test_writable_file(self):
        (self.kit / 'f0').chmod(0o660)
        with self.assertRaises(ValueError):
            v.verify(self.kit, operator=True)

    def test_nonroot_file(self):
        os.chown(self.kit / 'f0', 65534, 65534)
        with self.assertRaises(ValueError):
            v.verify(self.kit, operator=True)

    def test_nonroot_ancestor(self):
        os.chown(self.parent, 65534, 65534)
        with self.assertRaises(ValueError):
            v.verify(self.kit, operator=True)

    def test_manifest_permissions(self):
        (self.kit / 'SHA256SUMS.txt').chmod(0o666)
        with self.assertRaises(ValueError):
            v.verify(self.kit, operator=True)


if __name__ == '__main__':
    unittest.main()
