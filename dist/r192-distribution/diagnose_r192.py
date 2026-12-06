"""Read-only R192 prerequisite diagnostics; no installation or network requests."""
import argparse
import json
import os
import platform
import subprocess
import sys
from pathlib import Path


def probe(args):
    try:
        result = subprocess.run([sys.executable, '-I', '-B', *args],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=10, check=False)
        return 'available' if result.returncode == 0 else 'failed'
    except subprocess.TimeoutExpired:
        return 'timeout'
    except OSError:
        return 'unavailable'


def kernel_hint(path):
    try:
        value = Path(path).read_text(encoding='ascii').strip()
        if not value.isascii() or not value.isdecimal() or len(value) > 20:
            return 'unknown'
        return 'enabled_hint' if int(value) > 0 else 'disabled_hint'
    except (OSError, UnicodeError):
        return 'unknown'


def diagnose():
    basic = {'linux': sys.platform == 'linux',
             'x86_64': platform.machine() == 'x86_64',
             'python_3_13': sys.version_info[:2] == (3, 13),
             'unprivileged': hasattr(os, 'geteuid') and os.geteuid() != 0}
    pip = probe(['-m', 'pip', '--isolated', '--disable-pip-version-check', '--version'])
    tkinter = probe(['-c', 'import tkinter; tkinter.Tcl()'])
    hints = {'user_namespace_count': kernel_hint('/proc/sys/user/max_user_namespaces'),
             'unprivileged_userns_clone': kernel_hint('/proc/sys/kernel/unprivileged_userns_clone')}
    ready = all(basic.values()) and pip == 'available'
    return {'basic': basic, 'pip': pip, 'tkinter_tcl': tkinter,
            'display_hint': bool(os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')),
            'namespace_hints': hints, 'preparation_prerequisites_met': ready,
            'gui_verified': False, 'isolation_verified': False, 'installation_verified': False}


def main(argv=None):
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    report = diagnose()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report['preparation_prerequisites_met'] else 3


if __name__ == '__main__':
    sys.exit(main())
