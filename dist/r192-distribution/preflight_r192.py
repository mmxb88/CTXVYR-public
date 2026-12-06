"""Verify the exact public R192 ZIP and report local preparation prerequisites."""
import argparse
import hashlib
import json
import os
import platform
import sys
from pathlib import Path

SIZE = 372858
SHA256 = '4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6'


def inspect_archive(path):
    with Path(path).open('rb') as stream:
        data = stream.read(SIZE + 1)
    if len(data) != SIZE or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('R192 archive size or SHA-256 mismatch')
    return {'bytes': SIZE, 'sha256': SHA256, 'verified': True}


def prerequisites():
    return {
        'linux': sys.platform == 'linux',
        'x86_64': platform.machine() == 'x86_64',
        'python_3_13': sys.version_info[:2] == (3, 13),
        'unprivileged': hasattr(os, 'geteuid') and os.geteuid() != 0,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args(argv)
    try:
        archive = inspect_archive(args.archive)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    checks = prerequisites()
    ready = all(checks.values())
    print(json.dumps({'archive': archive, 'prerequisites': checks,
                      'basic_preparation_prerequisites_met': ready,
                      'installation_verified': False}, indent=2))
    return 0 if ready else 3


if __name__ == '__main__':
    sys.exit(main())
