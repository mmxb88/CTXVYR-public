"""Read-only check of the exact private runtime mount; never authorizes release."""
import argparse
import json
import os
import re
import stat
from pathlib import Path


def decode_mount_path(value):
    return re.sub(r'\\([0-7]{3})', lambda m: chr(int(m[1], 8)), value)


def mount_gate(path, mountinfo, swaps):
    matches = []
    for line in mountinfo.splitlines():
        left, sep, right = line.partition(' - ')
        a, b = left.split(), right.split()
        if sep and len(a) >= 6 and len(b) >= 3 and decode_mount_path(a[4]) == path:
            matches.append((b[0], set((a[5] + ',' + b[2]).split(','))))
    swap_lines = swaps.splitlines()
    swap_known = bool(swap_lines and swap_lines[0].split()[:2] == ['Filename', 'Type'])
    no_swap = swap_known and not any(line.strip() for line in swap_lines[1:])
    exact_tmpfs = len(matches) == 1 and matches[0][0] == 'tmpfs'
    explicit_noswap = exact_tmpfs and 'noswap' in matches[0][1]
    return {'exact_tmpfs': exact_tmpfs, 'explicit_noswap': explicit_noswap,
            'no_active_swap': no_swap, 'swap_status_known': swap_known,
            'mount_gate_passed': bool(explicit_noswap)}


def probe(path):
    result = {'schema': 'ctxvyr-r41-runtime-probe-v1', 'private_directory': False,
              'exact_tmpfs': False, 'explicit_noswap': False, 'no_active_swap': False,
              'swap_status_known': False, 'mount_gate_passed': False,
              'local_runtime_gate_passed': False, 'persistence_qualified': False,
              'production_ready': False}
    try:
        p = Path(path)
        if not p.is_absolute() or str(p) != path or p.resolve(strict=True) != p:
            return result
        info = p.lstat()
        result['private_directory'] = (stat.S_ISDIR(info.st_mode) and
            info.st_uid == os.geteuid() and stat.S_IMODE(info.st_mode) == 0o700)
        result.update(mount_gate(path, Path('/proc/self/mountinfo').read_text(),
                                 Path('/proc/swaps').read_text()))
        result['local_runtime_gate_passed'] = result['private_directory'] and result['mount_gate_passed']
    except (OSError, RuntimeError, UnicodeError, ValueError):
        pass
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('runtime')
    args = parser.parse_args()
    receipt = probe(args.runtime)
    print(json.dumps(receipt, indent=2, sort_keys=True))
    raise SystemExit(0 if receipt['local_runtime_gate_passed'] else 2)
