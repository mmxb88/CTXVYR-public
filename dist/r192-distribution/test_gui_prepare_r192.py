import json
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import Mock

import gui_prepare_r192 as g


def valid_report():
    return json.dumps(dict(completed=list(g.STAGES), preparation_verified=True,
                           installation_verified=False, verified_files=114, failed_stage=None))


class Logic(unittest.TestCase):
    def test_cache(self):
        args = g.command('/a.zip', '/new', 'cache', '/cache', Path('/trusted/helper.py'))
        self.assertEqual(args[-2:], ['--cache', '/cache'])

    def test_download(self):
        self.assertEqual(g.command('/a.zip', '/new', 'download', '', Path('/helper'))[-1], '--download')

    def test_relative(self):
        with self.assertRaises(ValueError):
            g.command('a.zip', '/new', 'download', '', Path('/helper'))

    def test_success(self):
        self.assertTrue(g.outcome(0, valid_report())['ready'])

    def test_failure_exit(self):
        self.assertFalse(g.outcome(2, valid_report())['ready'])

    def test_bad_report(self):
        self.assertFalse(g.outcome(0, 'invalid')['ready'])

    def test_partial_report(self):
        report = json.loads(valid_report()); report['completed'].pop()
        self.assertFalse(g.outcome(0, json.dumps(report))['ready'])

    def test_wrong_count(self):
        report = json.loads(valid_report()); report['verified_files'] = 113
        self.assertFalse(g.outcome(0, json.dumps(report))['ready'])


class Widgets(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk(); self.root.withdraw()
        self.runner = Mock(return_value=g.outcome(0, valid_report()))
        self.confirm = Mock(return_value=False)
        self.app = g.App(self.root, self.runner, self.confirm)
        self.app.archive.set('/a.zip'); self.app.workspace.set('/new'); self.app.cache.set('/cache')

    def tearDown(self):
        self.root.destroy()

    def test_download_declined(self):
        self.app.mode.set('download'); self.app.launch()
        self.confirm.assert_called_once(); self.runner.assert_not_called()
        self.assertFalse(self.app.busy)

    def test_cache_widget_flow(self):
        self.app.start.invoke()
        deadline = time.monotonic() + 3
        while self.app.busy and time.monotonic() < deadline:
            self.root.update(); time.sleep(.01)
        self.assertFalse(self.app.busy)
        self.runner.assert_called_once()
        self.assertIn('installation NOT performed', self.app.status.get())
        self.assertIn('final_inventory', self.app.report.get('1.0', 'end'))

    def test_invalid_path(self):
        self.app.archive.set('relative'); self.app.start.invoke()
        self.runner.assert_not_called(); self.assertFalse(self.app.busy)

    def test_close_while_busy(self):
        self.app.busy = True; self.app.close()
        self.assertTrue(self.root.winfo_exists())
        self.assertIn('running', self.app.status.get())


if __name__ == '__main__':
    unittest.main()
