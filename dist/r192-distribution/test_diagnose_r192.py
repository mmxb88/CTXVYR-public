import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import diagnose_r192 as d


class DiagnosticTests(unittest.TestCase):
    def test_probe_success(self):
        with patch.object(d.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)) as run:
            self.assertEqual(d.probe(['-m', 'pip', '--version']), 'available')
            self.assertEqual(run.call_args.args[0][1:3], ['-I', '-B'])
            self.assertEqual(run.call_args.kwargs['timeout'], 10)

    def test_probe_failure(self):
        with patch.object(d.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1)):
            self.assertEqual(d.probe([]), 'failed')

    def test_probe_timeout(self):
        with patch.object(d.subprocess, 'run', side_effect=subprocess.TimeoutExpired([], 10)):
            self.assertEqual(d.probe([]), 'timeout')

    def test_probe_oserror(self):
        with patch.object(d.subprocess, 'run', side_effect=OSError):
            self.assertEqual(d.probe([]), 'unavailable')

    def test_kernel_values(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'hint'
            for value, expected in [('0', 'disabled_hint'), ('2', 'enabled_hint'), ('oops', 'unknown'), ('9' * 21, 'unknown'), ('١', 'unknown')]:
                with self.subTest(value=value):
                    path.write_text(value, encoding='utf-8')
                    self.assertEqual(d.kernel_hint(path), expected)
            self.assertEqual(d.kernel_hint(path.with_name('missing')), 'unknown')

    def report(self, pip='available', tk='available', uid=1000):
        with patch.object(d.sys, 'platform', 'linux'), patch.object(d.sys, 'version_info', (3, 13, 5)), patch.object(d.platform, 'machine', return_value='x86_64'), patch.object(d.os, 'geteuid', return_value=uid, create=True), patch.object(d, 'probe', side_effect=[pip, tk]), patch.object(d, 'kernel_hint', return_value='unknown'):
            return d.diagnose()

    def test_ready(self):
        report = self.report()
        self.assertTrue(report['preparation_prerequisites_met'])
        for key in ('gui_verified', 'isolation_verified', 'installation_verified'):
            self.assertFalse(report[key])

    def test_missing_pip(self):
        self.assertFalse(self.report(pip='failed')['preparation_prerequisites_met'])

    def test_tk_optional_for_preparation(self):
        self.assertTrue(self.report(tk='failed')['preparation_prerequisites_met'])

    def test_root_refused(self):
        self.assertFalse(self.report(uid=0)['preparation_prerequisites_met'])

    def test_exit_and_json(self):
        for ready, expected in [(True, 0), (False, 3)]:
            with patch.object(d, 'diagnose', return_value={'preparation_prerequisites_met': ready}), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(d.main([]), expected)
            self.assertEqual(json.loads(out.getvalue())['preparation_prerequisites_met'], ready)


if __name__ == '__main__':
    unittest.main()
