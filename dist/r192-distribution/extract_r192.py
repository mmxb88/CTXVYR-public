"""Extract only the hash-pinned public R192 archive into a fresh private directory."""
import argparse
import hashlib
import io
import json
import os
import stat
import sys
import zipfile
from pathlib import Path

SIZE = 372858
SHA256 = '4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6'
MAX_MEMBERS = 512
MAX_BYTES = 32 * 1024 * 1024


def verified_bytes(path):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError('archive must be a regular file')
        data = stream.read(SIZE + 1)
    if len(data) != SIZE or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('archive size or digest mismatch')
    return data


def plan(archive):
    infos = archive.infolist()
    if not infos or len(infos) > MAX_MEMBERS:
        raise ValueError('invalid member count')
    entries = {}
    total = 0
    for info in infos:
        name = info.orig_filename
        parts = tuple(name.removesuffix('/').split('/'))
        if (not name or name.startswith('/') or '\\' in name or ':' in name
                or any(ord(c) < 32 or ord(c) == 127 for c in name)
                or any(p in ('', '.', '..') for p in parts)):
            raise ValueError('unsafe member path')
        kind = stat.S_IFMT(info.external_attr >> 16)
        directory = info.is_dir()
        if kind not in (0, stat.S_IFDIR if directory else stat.S_IFREG):
            raise ValueError('unsupported member type')
        if info.flag_bits & 1 or (directory and info.file_size):
            raise ValueError('encrypted or invalid directory member')
        if parts in entries:
            raise ValueError('duplicate member')
        entries[parts] = info
        total += info.file_size
        if total > MAX_BYTES:
            raise ValueError('expanded size limit exceeded')
    for parts in entries:
        for i in range(1, len(parts)):
            prefix = entries.get(parts[:i])
            if prefix is not None and not prefix.is_dir():
                raise ValueError('file/directory collision')
    return entries


def extract(path, target):
    data = verified_bytes(path)
    target = Path(target)
    if (not target.is_absolute() or target != target.resolve()
            or target.exists() or target.is_symlink() or not target.parent.is_dir()):
        raise ValueError('fresh canonical absolute destination required')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        entries = plan(archive)
        # The parent must be trusted and not concurrently modified.
        target.mkdir(mode=0o700, exist_ok=False)
        for parts, info in entries.items():
            dest = target.joinpath(*parts)
            if info.is_dir():
                dest.mkdir(mode=0o700, parents=True, exist_ok=True)
                continue
            dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with archive.open(info) as stream:
                payload = stream.read(info.file_size + 1)
            if len(payload) != info.file_size:
                raise ValueError('expanded member size mismatch')
            fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, 'wb') as stream:
                stream.write(payload)
    return {'archive_verified': True, 'members': len(entries),
            'extraction_completed': True, 'installation_verified': False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args(argv)
    if sys.platform != 'linux' or os.geteuid() == 0:
        print('Unprivileged Linux required', file=sys.stderr)
        return 3
    try:
        report = extract(args.archive, args.destination)
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
        print(f'Extraction refused or incomplete: {exc}; inspect destination before reuse.', file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
