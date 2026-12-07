"""Orchestrate R192 preparation only; never install or start services."""
import argparse
import json
import os
import stat
import sys
from pathlib import Path


def canonical(path):
    path = Path(path)
    if not path.is_absolute() or path != path.resolve():
        raise ValueError('canonical absolute path required')
    return path


def workspace_path(path):
    path = canonical(path)
    parent = path.parent.stat()
    if (path.exists() or path.is_symlink() or not stat.S_ISDIR(parent.st_mode)
            or parent.st_uid != os.geteuid() or parent.st_mode & 0o022):
        raise ValueError('fresh workspace under a private trusted parent required')
    return path


def run(archive, workspace, cache, *, diagnose, verify, extract, prepare, manifest,
        inventory, manifest_sha):
    report = {'mode': 'cache' if cache is not None else 'download',
              'completed': [], 'preparation_verified': False,
              'installation_verified': False, 'failed_stage': None}
    stage = 'diagnostics'
    try:
        if not diagnose()['preparation_prerequisites_met']:
            report['failed_stage'] = stage
            return 3, report
        report['completed'].append(stage)
        stage = 'paths'
        workspace = workspace_path(workspace)
        archive = canonical(archive)
        if cache is not None:
            cache = canonical(cache)
            if not cache.is_dir():
                raise ValueError('cache directory required')
        report['completed'].append(stage)
        stage = 'archive_verification'
        verify(archive)
        report['completed'].append(stage)
        stage = 'extraction'
        workspace.mkdir(mode=0o700, exist_ok=False)
        extracted = workspace / 'extracted'
        result = extract(archive, extracted)
        if not result.get('archive_verified') or not result.get('extraction_completed'):
            raise ValueError('extraction not verified')
        report['completed'].append(stage)
        stage = 'layout'
        candidates = list(extracted.rglob('prepare.py'))
        if len(candidates) != 1:
            raise ValueError('ambiguous preparation layout')
        source = candidates[0].parent / 'kit'
        if not source.is_dir() or source.is_symlink():
            raise ValueError('missing kit')
        report['completed'].append(stage)
        stage = 'dependency_preparation'
        target = workspace / 'kit'
        if prepare(source, target, cache) != 114:
            raise ValueError('unexpected preparation count')
        report['completed'].append(stage)
        stage = 'final_inventory'
        expected = manifest(target)
        if len(expected) != 114 or inventory(target) != expected | {'SHA256SUMS.txt': manifest_sha}:
            raise ValueError('final inventory mismatch')
        report['completed'].append(stage)
        report['preparation_verified'] = True
        report['verified_files'] = 114
        return 0, report
    except Exception as exc:
        report['failed_stage'] = stage
        report['error_type'] = type(exc).__name__
        return 2, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('workspace', type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--download', action='store_true')
    mode.add_argument('--cache', type=Path)
    args = parser.parse_args(argv)
    if sys.platform != 'linux' or os.geteuid() == 0:
        print('Unprivileged Linux required', file=sys.stderr)
        return 3
    import diagnose_r192
    import extract_r192
    import prepare
    # The trusted repository helper is used, not the extracted executable.
    code, report = run(args.archive, args.workspace, args.cache,
                       diagnose=diagnose_r192.diagnose, verify=extract_r192.verified_bytes,
                       extract=extract_r192.extract, prepare=prepare.prepare,
                       manifest=prepare.manifest, inventory=prepare.inventory,
                       manifest_sha=prepare.MANIFEST)
    # Dependency tooling may print to stdout; the final JSON report goes to stderr.
    print(json.dumps(report, sort_keys=True), file=sys.stderr)
    return code


if __name__ == '__main__':
    sys.exit(main())
