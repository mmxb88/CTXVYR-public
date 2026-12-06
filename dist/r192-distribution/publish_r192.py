"""Publish the exact R192 candidate using a trusted, authenticated GitHub CLI.
Default action is offline verification. Stage and publish are separate explicit actions.
"""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

REPO = 'mmxb88/CTXVYR-public'
TAG = 'r192-linux-preview'
TARGET = 'f6ea54e403621f42a03cdad40a66383e8b8bb2e4'
NAME = 'CTXVYR-R192-distribution-preview.zip'
SIZE = 372858
SHA256 = '4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6'
NOTES = ('Experimental Linux x86-64 / CPython 3.13 preview. '
         'Original R192 offline qualification: 204 checks; lightweight preparation: 7 local tests. '
         'Live PyPI dependency acquisition, production security, native Windows and macOS are not qualified.\n\n'
         f'Asset: {NAME}\nSHA-256: {SHA256}\n'
         'Scope: https://github.com/mmxb88/CTXVYR-public/blob/main/docs/r192-release-notes.md\n')


def verify(path):
    p = Path(path)
    if p.is_symlink() or not p.is_file() or p.name != NAME or p.stat().st_size != SIZE:
        raise ValueError('archive name, type or size mismatch')
    if hashlib.sha256(p.read_bytes()).hexdigest() != SHA256:
        raise ValueError('archive SHA-256 mismatch')


def gh(*args):
    p = subprocess.run(['gh', *args], capture_output=True, text=True, timeout=120)
    if p.returncode:
        raise RuntimeError('GitHub CLI failed: ' + p.stderr.strip())
    return p.stdout


def check_no_release():
    # gh api lists draft releases when the authenticated account can see them.
    rows = json.loads(gh('api', f'repos/{REPO}/releases?per_page=100'))
    if not isinstance(rows, list) or len(rows) >= 100:
        raise ValueError('release inventory incomplete; inspect manually')
    if any(r.get('tag_name') == TAG for r in rows):
        raise ValueError('release already exists; do not overwrite')
    tags = json.loads(gh('api', f'repos/{REPO}/git/matching-refs/tags/{TAG}'))
    if not isinstance(tags, list) or any(t.get('ref') == 'refs/tags/' + TAG for t in tags):
        raise ValueError('tag already exists or tag response invalid')


def read_release(draft):
    r = json.loads(gh('release', 'view', TAG, '--repo', REPO, '--json',
                      'tagName,isDraft,isPrerelease,targetCommitish,assets,url'))
    if (r.get('tagName') != TAG or r.get('isDraft') is not draft or
            r.get('isPrerelease') is not True or r.get('targetCommitish') != TARGET):
        raise ValueError('release identity or status mismatch')
    assets = r.get('assets')
    if not isinstance(assets, list) or len(assets) != 1:
        raise ValueError('expected exactly one release asset')
    if assets[0].get('name') != NAME or assets[0].get('size') != SIZE:
        raise ValueError('unexpected release asset')
    return r


def verify_remote(draft):
    r = read_release(draft)
    with tempfile.TemporaryDirectory() as d:
        gh('release', 'download', TAG, '--repo', REPO, '--pattern', NAME, '--dir', d)
        verify(Path(d) / NAME)
    return r['url']


def stage(path):
    verify(path)
    check_no_release()
    gh('release', 'create', TAG, str(Path(path).resolve()), '--repo', REPO,
       '--draft', '--prerelease', '--target', TARGET,
       '--title', 'CTXVYR R192 Linux preview', '--notes', NOTES)
    return verify_remote(True)


def publish(path):
    verify(path)
    verify_remote(True)
    gh('release', 'edit', TAG, '--repo', REPO, '--draft=false', '--prerelease')
    return verify_remote(False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive', type=Path)
    p.add_argument('--action', choices=('check', 'stage', 'publish'), default='check')
    a = p.parse_args()
    verify(a.archive)
    if a.action == 'check':
        print('Local archive verified; no network calls.')
    else:
        print(('Draft verified: ' + stage(a.archive)) if a.action == 'stage' else
              ('Public prerelease verified: ' + publish(a.archive)))


if __name__ == '__main__':
    main()
