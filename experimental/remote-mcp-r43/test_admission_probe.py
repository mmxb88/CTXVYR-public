import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import admission_probe as m


class Tests(unittest.TestCase):
    def test_all_missing(self):
        r = m.assess(None, None, None)
        self.assertEqual(len(r['blockers']), 6)
        self.assertFalse(r['production_ready'])

    def test_strict_boolean(self):
        self.assertFalse(m.assess({'linux': 1}, {}, {})['checks']['linux'])

    def test_runtime_not_partial(self):
        self.assertFalse(m.assess({}, {'local_runtime_gate_passed': True}, {})['checks']['exact_private_noswap_runtime'])

    def test_all_local_never_release(self):
        h = dict.fromkeys(('linux', 'cpython_312', 'systemd_pid1', 'cloudflared_on_path'), True)
        r = dict.fromkeys(('private_directory', 'exact_tmpfs', 'explicit_noswap', 'local_runtime_gate_passed'), True)
        result = m.assess(h, r, {'running': True, 'enabled': True})
        self.assertTrue(result['local_observations_complete'])
        self.assertFalse(result['deployment_authorized'])
        self.assertFalse(result['persistence_qualified'])

    def test_tampered_source_never_executed(self):
        with tempfile.TemporaryDirectory() as d, patch.object(m.subprocess, 'run') as run:
            root = Path(d)
            path = root / m.PINS['host'][0]
            path.parent.mkdir()
            path.write_text('raise RuntimeError()')
            self.assertIsNone(m.run_probe(root, 'host', []))
            run.assert_not_called()

    def test_real_subprocess_and_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for exit_code in (0, 2):
                data = ("print('{\"schema\":\"fixture\",\"production_ready\":false}'); raise SystemExit(%d)" % exit_code).encode()
                (root / 'fixture.py').write_bytes(data)
                with patch.dict(m.PINS, {'host': ('fixture.py', m.git_blob(data), 'fixture')}):
                    result = m.run_probe(root, 'host', [])
                    self.assertEqual(result is not None, exit_code == 0)

    def test_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            data = b'pass'
            (root / 'fixture.py').write_bytes(data)
            with patch.dict(m.PINS, {'host': ('fixture.py', m.git_blob(data), 'fixture')}), patch.object(m.subprocess, 'run', side_effect=subprocess.TimeoutExpired('probe', 15)):
                self.assertIsNone(m.run_probe(root, 'host', []))


if __name__ == '__main__':
    unittest.main()
