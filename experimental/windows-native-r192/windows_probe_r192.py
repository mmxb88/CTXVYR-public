"""Read-only Windows x64 compatibility probe for future CTXVYR qualification."""
import argparse
import importlib.util
import json
import os
import platform
import subprocess
import sys


def pip_probe():
    try:
        r = subprocess.run([sys.executable, '-I', '-B', '-m', 'pip', '--isolated', '--disable-pip-version-check', '--version'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10, check=False)
        return 'available' if r.returncode == 0 else 'failed'
    except (OSError, subprocess.TimeoutExpired):
        return 'unavailable'


def inspect_target(system, machine, version, bits, implementation, pip):
    checks = {'native_windows': system == 'Windows',
              'x86_64': machine.casefold() in ('amd64', 'x86_64'),
              'python_3_13': tuple(version[:2]) == (3, 13),
              'python_64_bit': bits == 64,
              'cpython': implementation == 'CPython',
              'pip_available': pip == 'available'}
    ready = all(checks.values())
    return {'checks': checks, 'pip': pip, 'target_probe_passed': ready,
            'dependency_lock_qualified': False, 'native_windows_qualified': False,
            'installation_verified': False, 'linux_isolation_equivalent_verified': False,
            'next_step': 'windows_specific_wheel_inventory' if ready else 'resolve_target_prerequisites'}


def probe():
    report = inspect_target(platform.system(), platform.machine(), sys.version_info,
                            64 if sys.maxsize > 2**32 else 32, platform.python_implementation(), pip_probe())
    report['tkinter_module_present'] = importlib.util.find_spec('tkinter') is not None
    report['wsl_hint'] = sys.platform.startswith('linux') and 'microsoft' in platform.release().casefold()
    report['python_version'] = platform.python_version()
    return report


def main(argv=None):
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    report = probe()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report['target_probe_passed'] else 3


if __name__ == '__main__':
    sys.exit(main())
