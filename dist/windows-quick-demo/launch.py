"""One-folder CTXVYR Windows synthetic demonstration; no installation."""
import argparse
import hashlib
from pathlib import Path
import platform
import sys

ROOT=Path(__file__).resolve().parent
PINNED={
    'gui_windows_demo.py':(None,'0a97ec4a171f7d1f3ea3505de0a88fdd375473a26127136b9022880242eeda47'),
    'Windows-Demo.zip':(33020,'8c2e1fb2382112e3cef7b8aa705b43965ee533eb547f43886bf5aca9b2b4ad11'),
    'R192.zip':(372858,'4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6'),
}

def preflight(root=ROOT):
    if (sys.platform!='win32' or sys.version_info[:2]!=(3,13)
        or sys.maxsize<=2**32 or platform.python_implementation()!='CPython'
        or platform.machine().upper() not in ('AMD64','X86_64')):
        raise ValueError('CPython 3.13 x64 / Windows required')
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError('Launch with -I -B')
    for name,(size,digest) in PINNED.items():
        p=root/name
        if p.is_symlink() or not p.is_file():
            raise ValueError('Missing or unsupported component: '+name)
        limit=size if size is not None else 65536
        with p.open('rb') as f:
            data=f.read(limit+1)
        if len(data)>limit or (size is not None and len(data)!=size) or hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError('Integrity check failed: '+name)
    import tkinter
    return tkinter

def build_app(root,lang):
    preflight()
    sys.path.insert(0,str(ROOT))
    import gui_windows_demo as gui
    if Path(gui.__file__).resolve()!=ROOT/'gui_windows_demo.py':
        raise ValueError('Unexpected GUI module')
    app=gui.App(root,lang)
    app.paths[0].set(str(ROOT/'Windows-Demo.zip'))
    app.paths[1].set(str(ROOT/'R192.zip'))
    app.status.set('Archives verified. Choose a demonstration.' if lang=='en'
                   else 'Archives vérifiées. Choisissez une démonstration.')
    return app

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lang',choices=('fr','en'),default='fr')
    p.add_argument('--check',action='store_true',help='verify prerequisites without opening the GUI')
    args=p.parse_args()
    try:
        tk=preflight()
        if args.check:
            print('CTXVYR: prerequisites and 3 pinned components verified.')
            return 0
        root=tk.Tk()
        build_app(root,args.lang)
        root.mainloop()
        return 0
    except (ValueError,OSError,ImportError,RuntimeError) as exc:
        print('CTXVYR: '+str(exc),file=sys.stderr)
        return 2

if __name__=='__main__':
    raise SystemExit(main())
