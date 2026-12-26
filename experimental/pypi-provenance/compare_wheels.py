"""Compare historical wheel runtime files without extracting or executing them."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

LEGACY = '1d3e5e25c25a0b5031128c28c07360a5c1830de90b258a4d9d76407e9330bce7'
PYPI = '4f84853330eb22b9a3e2c32c8350913d33f2c9b5e7c84243da76a3765924d24a'
LIMIT = 32 * 1024 * 1024


def inventory(path, expected):
    with Path(path).open('rb') as f:
        raw = f.read(LIMIT + 1)
    if len(raw) > LIMIT or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('archive identity refused')
    import io
    with ZipFile(io.BytesIO(raw)) as z:
        entries = z.infolist()
        if len(entries) > 1000 or sum(e.file_size for e in entries) > LIMIT:
            raise ValueError('archive bounds refused')
        names = [e.filename for e in entries]
        if len(names) != len(set(names)):
            raise ValueError('duplicate archive members')
        files = {e.filename: hashlib.sha256(z.read(e)).hexdigest()
                 for e in entries if not e.is_dir() and e.filename.endswith('.py')}
        if not files:
            raise ValueError('no Python sources')
        return files


def compare(a, b):
    common = a.keys() & b.keys()
    return {'identical': sorted(k for k in common if a[k] == b[k]),
            'changed': sorted(k for k in common if a[k] != b[k]),
            'legacy_only': sorted(a.keys() - b.keys()),
            'pypi_only': sorted(b.keys() - a.keys()),
            'runtime_python_sources_identical': a == b,
            'original_build_provenance_established': False,
            'reproducible_build_established': False}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('legacy', type=Path)
    p.add_argument('pypi', type=Path)
    args = p.parse_args()
    try:
        result = compare(inventory(args.legacy, LEGACY), inventory(args.pypi, PYPI))
        print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, ValueError, RuntimeError, __import__('zipfile').BadZipFile):
        print(json.dumps({'status': 'refused'}))
        return 2
    return 0 if result['runtime_python_sources_identical'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
