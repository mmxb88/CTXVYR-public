import contextlib
import io
import json
import unittest
from unittest.mock import patch

import windows_probe_r192 as w


class WindowsProbeTests(unittest.TestCase):
    def target(self, **changes):
        args = dict(system='Windows', machine='AMD64', version=(3, 13, 5), bits=64, implementation='CPython', pip='available')
        args.update(changes)
        return w.inspect_target(**args)

    def test_target(self):
        self.assertTrue(self.target()['target_probe_passed'])

    def test_x86_alias(self):
        self.assertTrue(self.target(machine='x86_64')['target_probe_passed'])

    def test_linux(self):
        self.assertFalse(self.target(system='Linux')['target_probe_passed'])

    def test_macos(self):
        self.assertFalse(self.target(system='Darwin')['target_probe_passed'])

    def test_arm(self):
        self.assertFalse(self.target(machine='ARM64')['target_probe_passed'])

    def test_32bit(self):
        self.assertFalse(self.target(bits=32)['target_probe_passed'])

    def test_old_python(self):
        self.assertFalse(self.target(version=(3, 12, 10))['target_probe_passed'])

    def test_non_cpython(self):
        self.assertFalse(self.target(implementation='PyPy')['target_probe_passed'])

    def test_pip_failure(self):
        self.assertFalse(self.target(pip='failed')['target_probe_passed'])

    def test_no_overclaim(self):
        r = self.target()
        for key in ('dependency_lock_qualified', 'native_windows_qualified', 'installation_verified', 'linux_isolation_equivalent_verified'):
            self.assertIs(r[key], False)

    def test_cli_refusal(self):
        with patch.object(w, 'probe', return_value=self.target(system='Linux')), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(w.main([]), 3)
        self.assertFalse(json.loads(out.getvalue())['target_probe_passed'])

    def test_cli_success_is_probe_only(self):
        with patch.object(w, 'probe', return_value=self.target()), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(w.main([]), 0)
        self.assertFalse(json.loads(out.getvalue())['native_windows_qualified'])


if __name__ == '__main__':
    unittest.main()
