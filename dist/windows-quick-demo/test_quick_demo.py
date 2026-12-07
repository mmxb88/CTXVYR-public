import pathlib,sys,time,tkinter as tk,unittest, tempfile, shutil
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import launch

class QuickDemo(unittest.TestCase):
    def test_preflight(self):
        self.assertIs(launch.preflight(),tk)
    def test_modified_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            for name in launch.PINNED: shutil.copyfile(launch.ROOT/name,root/name)
            with (root/'Windows-Demo.zip').open('ab') as f:f.write(b'x')
            with self.assertRaisesRegex(ValueError,'Integrity check failed'):
                launch.preflight(root)
    def test_modified_gui(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            for name in launch.PINNED: shutil.copyfile(launch.ROOT/name,root/name)
            with (root/'gui_windows_demo.py').open('ab') as f:f.write(b'# changed')
            with self.assertRaisesRegex(ValueError,'Integrity check failed'):
                launch.preflight(root)
    def test_real_prefilled_gui(self):
        root=tk.Tk();root.withdraw()
        try:
            app=launch.build_app(root,'fr')
            self.assertEqual(app.paths[0].get(),str(launch.ROOT/'Windows-Demo.zip'))
            self.assertEqual(app.paths[1].get(),str(launch.ROOT/'R192.zip'))
            for mode in ('lookup','verify-correct','verify-incorrect'):
                app.buttons[mode].invoke()
                deadline=time.monotonic()+45
                while app.busy and time.monotonic()<deadline:
                    root.update();time.sleep(.02)
                self.assertFalse(app.busy)
                self.assertIsNotNone(app.last_result)
                self.assertEqual(app.last_result['result']['status'],'rejected' if mode=='verify-incorrect' else 'accepted')
                self.assertTrue(app.last_result['result']['journal_unchanged'])
                self.assertFalse(app.last_result['result']['action_authorized'])
                print('QUICK_REAL',mode,flush=True)
        finally:root.destroy()
    def test_english_prefilled(self):
        root=tk.Tk();root.withdraw()
        try:
            app=launch.build_app(root,'en')
            self.assertIn('Archives verified',app.status.get())
            self.assertEqual(app.buttons['lookup']['text'],'Retrieve context')
        finally:root.destroy()

if __name__=='__main__':unittest.main(verbosity=2)
