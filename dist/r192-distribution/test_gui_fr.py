import json
import time
import tkinter as tk
import unittest
from unittest.mock import Mock

import gui_prepare_r192 as g
from test_gui_prepare_r192 import valid_report


class FrenchWidgets(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.runner = Mock(return_value=g.outcome(0, valid_report()))
        self.confirm = Mock(return_value=False)
        self.app = g.App(self.root, self.runner, self.confirm, language='fr')
        self.app.archive.set('/a.zip')
        self.app.workspace.set('/new')
        self.app.cache.set('/cache')

    def tearDown(self):
        self.root.destroy()

    def test_labels(self):
        self.assertEqual(self.app.start.cget('text'), 'Préparer le kit')
        self.assertEqual(self.root.title(), 'CTXVYR R192 — Préparation uniquement')

    def test_decline(self):
        self.app.mode.set('download')
        self.app.start.invoke()
        self.confirm.assert_called_once_with('Autorisation réseau', 'Télécharger les dépendances épinglées depuis PyPI officiel ?')
        self.runner.assert_not_called()
        self.assertIn('refusé', self.app.status.get())

    def test_success(self):
        self.app.start.invoke()
        deadline = time.monotonic() + 3
        while self.app.busy and time.monotonic() < deadline:
            self.root.update()
            time.sleep(.01)
        self.assertFalse(self.app.busy)
        self.assertIn('installation NON effectuée', self.app.status.get())
        self.assertFalse(json.loads(self.app.report.get('1.0', 'end'))['installation_verified'])

    def test_invalid(self):
        self.app.archive.set('relative')
        self.app.start.invoke()
        self.assertIn('chemins absolus', self.app.status.get())
        self.runner.assert_not_called()


if __name__ == '__main__':
    unittest.main()
