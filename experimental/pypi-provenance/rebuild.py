"""Deterministic wheel reconstruction from the verified public artifact, not original build provenance."""
import argparse
import base64
import csv
import hashlib
import io
from pathlib import Path, PurePosixPath
import stat
from zipfile import ZipFile, ZipInfo, ZIP_STORED

EXPECTED = '4f84853330eb22b9a3e2c32c8350913d33f2c9b5e7c84243da76a3765924d24a'
RECORD = 'ctxvyr-0.1.0a6.post1.dist-info/RECORD'
LIMIT = 32 * 1024 * 1024


def digest(data):
    return 'sha256=' + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip('=')


def load(raw, expected=EXPECTED):
    if len(raw) > LIMIT or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('input identity refused')
    with ZipFile(io.BytesIO(raw)) as z:
        entries = z.infolist()
        if len(entries) > 1000 or sum(e.file_size for e in entries) > LIMIT:
            raise ValueError('archive limits refused')
        files = {}
        for e in entries:
            n = e.filename
            p = PurePosixPath(n)
            if (e.is_dir() or p.is_absolute() or str(p) != n or '..' in p.parts
                    or '\\' in n or n in files or stat.S_ISLNK(e.external_attr >> 16)):
                raise ValueError('unsafe or duplicate entry')
            files[n] = z.read(e)
    seen = set()
    for row in csv.reader(io.StringIO(files[RECORD].decode('utf-8'), newline='')):
        if len(row) != 3:
            raise ValueError('invalid RECORD row')
        name, checksum, size = row
        if name in seen or name not in files:
            raise ValueError('invalid RECORD membership')
        seen.add(name)
        if name == RECORD:
            if checksum or size:
                raise ValueError('invalid self record')
        elif checksum != digest(files[name]) or size != str(len(files[name])):
            raise ValueError('invalid RECORD digest or size')
    if seen != set(files):
        raise ValueError('unrecorded member')
    return files


def rebuild(files):
    out = io.BytesIO()
    with ZipFile(out, 'w', compression=ZIP_STORED) as z:
        for name in sorted(files):
            info = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = ZIP_STORED
            z.writestr(info, files[name])
    return out.getvalue()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('source', type=Path)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    with a.source.open('rb') as f:
        files = load(f.read(LIMIT + 1))
    result = rebuild(files)
    checksum = hashlib.sha256(result).hexdigest()
    if load(result, checksum) != files:
        raise ValueError('round trip refused')
    with a.output.open('xb') as f:
        f.write(result)
    print('Verified members:', len(files))
    print('Reconstructed SHA-256:', checksum)
    print('Historical input is not original build provenance; do not publish this artifact.')


if __name__ == '__main__':
    main()
