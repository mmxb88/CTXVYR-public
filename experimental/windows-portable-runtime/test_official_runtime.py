"""Run with the official full Windows runtime archive, never with the host launcher."""
import ctypes
from ctypes import wintypes as w
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import time
import tkinter as tk
import _tkinter
import _sqlite3
import _ctypes
import _hashlib
import unittest

RUNTIME=Path(sys.executable).resolve().parent
KIT=Path(sys.argv.pop(1)).resolve()
sys.path.insert(0,str(KIT))
import launch

def beneath(path,root):
    return Path(path).resolve().is_relative_to(root)

class Portable(unittest.TestCase):
    def test_interpreter_and_import_origins(self):
        self.assertEqual(Path(sys.base_prefix).resolve(),RUNTIME)
        self.assertEqual(Path(sys.prefix).resolve(),RUNTIME)
        self.assertEqual(sys.version_info[:3],(3,13,17))
        self.assertTrue(sys.flags.isolated)
        for mod in (tk,_tkinter,sqlite3,_sqlite3,_ctypes,_hashlib):
            self.assertTrue(beneath(mod.__file__,RUNTIME),mod.__file__)
        for p in sys.path:
            self.assertTrue(beneath(p,RUNTIME) or Path(p).resolve()==KIT,p)
        self.assertNotIn('PYTHONHOME',os.environ)
        self.assertNotIn('PYTHONPATH',os.environ)
        print('LOCAL_ORIGINS interpreter and six modules verified',flush=True)

    def test_native_tk_libraries(self):
        root=tk.Tk();root.withdraw()
        try:
            for path in (root.tk.eval('info library'),root.tk.eval('set tk_library')):
                self.assertTrue(beneath(path,RUNTIME),path)
            k=ctypes.WinDLL('kernel32',use_last_error=True)
            k.GetModuleHandleW.argtypes=[w.LPCWSTR];k.GetModuleHandleW.restype=w.HMODULE
            k.GetModuleFileNameW.argtypes=[w.HMODULE,w.LPWSTR,w.DWORD];k.GetModuleFileNameW.restype=w.DWORD
            for name in ('python313.dll','tcl86t.dll','tk86t.dll','sqlite3.dll'):
                handle=k.GetModuleHandleW(name)
                self.assertTrue(handle,name)
                buf=ctypes.create_unicode_buffer(32768)
                self.assertTrue(k.GetModuleFileNameW(handle,buf,len(buf)),name)
                self.assertTrue(beneath(buf.value,RUNTIME),buf.value)
            print('LOCAL_DLLS Python Tcl Tk SQLite verified',flush=True)
        finally:root.destroy()

    def test_three_real_modes(self):
        root=tk.Tk();root.withdraw()
        try:
            app=launch.build_app(root,'fr')
            for mode in ('lookup','verify-correct','verify-incorrect'):
                app.buttons[mode].invoke()
                end=time.monotonic()+45
                while app.busy and time.monotonic()<end:
                    root.update();time.sleep(.02)
                self.assertFalse(app.busy)
                self.assertIsNotNone(app.last_result)
                self.assertEqual(app.last_result['result']['status'],'rejected' if mode=='verify-incorrect' else 'accepted')
                self.assertTrue(app.last_result['result']['journal_unchanged'])
                self.assertFalse(app.last_result['result']['action_authorized'])
                print('PORTABLE_REAL',mode,flush=True)
        finally:root.destroy()

    def test_inventory(self):
        report=json.loads((RUNTIME.parent/'runtime-inventory.json').read_text(encoding='utf-8'))
        actual={p.relative_to(RUNTIME).as_posix() for p in RUNTIME.rglob('*') if p.is_file()}
        self.assertEqual(actual,{x['name'] for x in report['files']})
        for entry in report['files']:
            p=RUNTIME/entry['name']
            self.assertEqual(p.stat().st_size,entry['bytes'])
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),entry['sha256'])
        self.assertTrue((RUNTIME/'LICENSE.txt').is_file())
        print('LOCAL_INVENTORY all staged runtime bytes unchanged',flush=True)

if __name__=='__main__':unittest.main(verbosity=2)
