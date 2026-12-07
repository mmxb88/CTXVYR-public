import json
from pathlib import Path
import sys
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import patch

import gui_windows_demo as g

ROOT=Path(__file__).resolve().parent
DEMO=ROOT/'demo.zip'
ARCHIVE=ROOT/'R192.zip'

class GUI(unittest.TestCase):
    def setUp(self):
        self.root=tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.app=g.App(self.root,'fr')
        self.app.paths[0].set(str(DEMO))
        self.app.paths[1].set(str(ARCHIVE))

    def finish(self):
        deadline=time.monotonic()+45
        while self.app.busy and time.monotonic()<deadline:
            self.root.update()
            time.sleep(.02)
        self.assertFalse(self.app.busy,'GUI timed out')

    def click(self,mode):
        self.app.buttons[mode].invoke()
        self.assertTrue(self.app.busy)
        self.assertEqual(str(self.app.buttons[mode]['state']),'disabled')
        self.app.close()
        self.assertTrue(self.root.winfo_exists())
        self.finish()
        self.assertEqual(str(self.app.buttons[mode]['state']),'normal')

    def test_real_lookup(self):
        self.click('lookup')
        self.assertEqual(self.app.last_result,g.expected('lookup'))
        self.assertIn('RÉUSSI',self.app.status.get())
        print('GUI_REAL lookup accepted',flush=True)

    def test_real_correct(self):
        self.click('verify-correct')
        self.assertEqual(self.app.last_result,g.expected('verify-correct'))
        print('GUI_REAL verify-correct accepted',flush=True)

    def test_real_incorrect(self):
        self.click('verify-incorrect')
        self.assertEqual(self.app.last_result,g.expected('verify-incorrect'))
        self.assertIn('refusée',self.app.status.get())
        print('GUI_REAL verify-incorrect expected refusal',flush=True)

    def test_modified_archive_refused_before_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad=Path(tmp).resolve()/'bad.zip'
            b=bytearray(DEMO.read_bytes());b[-1]^=1;bad.write_bytes(b)
            self.app.paths[0].set(str(bad))
            with patch.object(g.subprocess,'run',side_effect=AssertionError('unexpected launch')) as run:
                self.click('lookup')
                run.assert_not_called()
            self.assertIsNone(self.app.last_result)
            self.assertIn('ÉCHEC',self.app.status.get())

    def test_missing_selection(self):
        self.app.paths[1].set('')
        self.app.buttons['lookup'].invoke()
        self.assertFalse(self.app.busy)
        self.assertEqual(self.app.status.get(),g.TEXT['fr']['idle'])

class Contract(unittest.TestCase):
    def test_output_rejects_boolean_substitution(self):
        value=g.expected('lookup')
        value['result']['action_authorized']=0
        with self.assertRaises(ValueError):
            g.validate_output(json.dumps(value).encode(),'lookup')

    def test_output_rejects_wrong_mode(self):
        with self.assertRaises(ValueError):
            g.validate_output(json.dumps(g.expected('verify-correct')).encode(),'lookup')

    def test_bilingual_labels(self):
        self.assertEqual(set(g.TEXT['en']),set(g.TEXT['fr']))
        root=tk.Tk()
        try:
            root.withdraw()
            app=g.App(root,'en')
            self.assertEqual(app.buttons['lookup']['text'],'Retrieve context')
        finally: root.destroy()

if __name__=='__main__':
    unittest.main(verbosity=2)
