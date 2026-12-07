"""Read-only verification of a prepared R192 kit before operator handoff."""
import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

PIN = 'ceb05efcf94d87d51ac0accc7f11da81b596befca2b2ad55968cd4a92d1ef1e4'
MAX_FILE = 64 * 1024 * 1024


def read_file(path, operator=False, keep=False):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > MAX_FILE:
            raise ValueError('unsafe file')
        if operator and (before.st_uid != 0 or before.st_mode & 0o022):
            raise ValueError('operator file ownership or permissions')
        digest = hashlib.sha256()
        chunks = []
        count = 0
        while block := stream.read(65536):
            count += len(block)
            if count > MAX_FILE:
                raise ValueError('file size limit')
            digest.update(block)
            if keep:
                chunks.append(block)
        after = os.fstat(stream.fileno())
        if (count != before.st_size or
                (before.st_size, before.st_mtime_ns, before.st_ctime_ns) !=
                (after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
            raise ValueError('file changed during read')
    return digest.hexdigest(), b''.join(chunks)


def check_dir(path, operator):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError('unsafe directory')
    if operator and (info.st_uid != 0 or info.st_mode & 0o022):
        raise ValueError('operator directory ownership or permissions')


def verify(root, operator=False):
    root = Path(root)
    if not root.is_absolute() or root != root.resolve():
        raise ValueError('canonical absolute kit path required')
    check_dir(root, operator)
    if operator:
        for parent in root.parents:
            check_dir(parent, True)
    digest, raw = read_file(root / 'SHA256SUMS.txt', operator, keep=True)
    if digest != PIN:
        raise ValueError('manifest pin mismatch')
    expected = {}
    for line in raw.decode('utf-8').splitlines():
        value, name = line.split('  ', 1)
        parts = name.split('/')
        if (not re.fullmatch('[0-9a-f]{64}', value) or
                any(p in ('', '.', '..') for p in parts) or '\\' in name or
                name == 'SHA256SUMS.txt' or name in expected):
            raise ValueError('invalid manifest')
        expected[name] = value
    if len(expected) != 114 or sum(n.startswith('sdk-wheels/') for n in expected) != 29:
        raise ValueError('unexpected manifest inventory')
    expected['SHA256SUMS.txt'] = PIN
    seen = set()

    def raise_walk(error):
        raise error

    for directory, dirs, files in os.walk(root, followlinks=False, onerror=raise_walk):
        folder = Path(directory)
        for name in dirs:
            check_dir(folder / name, operator)
        for name in files:
            path = folder / name
            key = path.relative_to(root).as_posix()
            if key not in expected or read_file(path, operator)[0] != expected[key]:
                raise ValueError('unexpected or modified file')
            seen.add(key)
    if seen != set(expected):
        raise ValueError('missing file')
    return {'verified_files': 114, 'manifest_sha256': PIN, 'integrity_verified': True,
            'operator_ownership_checked': operator, 'operator_review_required': True,
            'isolation_verified': False, 'installation_verified': False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kit', type=Path)
    parser.add_argument('--operator-snapshot', action='store_true')
    args = parser.parse_args(argv)
    if sys.platform != 'linux':
        return 3
    try:
        report = verify(args.kit, args.operator_snapshot)
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({'integrity_verified': False, 'error_type': type(exc).__name__,
                          'installation_verified': False}))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
