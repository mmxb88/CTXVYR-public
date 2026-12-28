"""Build an unpublished CTXVYR candidate from the exact public post4 wheel."""
from pathlib import Path
import argparse
import hashlib
import zipfile
import email

BASE_SHA = '61fbaa770d322762c55c674aa82cf656640e6b488ba830c87785dc29b9a1aeb4'
BASE_VERSION = '0.1.0a6.post4'
VERSION = '0.1.0a6.post5'

def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('unexpected pinned source')
    return source.replace(old, new)

def patch(source):
    source = replace_once(source, "'version': '0.1.0a6.post4'", "'version': '0.1.0a6.post5'")
    source = replace_once(source, "    return {'type':'object','properties':props, 'required':list(props)}", """    descriptions = {
        'schema': 'Versioned result contract identifier.',
        'project': 'Host-selected project; not a caller-supplied namespace.',
        'checkpoint': 'Pinned journal checkpoint, not proof of external truth.',
        'cursor': 'Nonnegative journal cursor at this snapshot.',
        'as_of': 'Host-selected UTC review instant.',
        'action_authorized': 'Always false: advisory diagnostics never authorize actions.',
        'resume_token': 'Pinned recovery identifier; not an access credential.',
        'truth_verified': 'False: no external fact verification is asserted.',
        'entries': 'Available journal entries with provenance; not necessarily complete.',
        'statuses': 'Per-key availability: available, missing, expired or unsupported.',
        'status': 'Diagnostic signal, not approval or certification.',
        'logic': 'Nested bounded logical review.',
        'stability': 'Nested context, progress and loop diagnostics.',
    }
    props = deepcopy(props)
    for field, schema in props.items():
        schema['description'] = descriptions[field]
    if name == 'lookup':
        props['statuses']['items'] = {
            'type': 'object', 'required': ['key', 'status'],
            'properties': {'key': {'type': 'string'}, 'status': {
                'enum': ['available', 'missing', 'expired', 'unsupported']}},
        }
    if name in ('audit', 'inspect'):
        props['status']['enum'] = ['no_detected_issue', 'review_required']
    return {'type':'object','properties':props, 'required':list(props)}""")
    source = replace_once(source, "additionalProperties=False),\n            outputSchema", "additionalProperties=False,\n                             examples=[{'keys': ['example', 'unknown']}] if name == 'lookup' else [{}]),\n            outputSchema")
    changes = {
        'Describe the pinned advisory cognitive session.':
            'Start here to identify the host-pinned project, checkpoint, cursor, review instant and recovery identifier. Call with {}. Returns advisory session metadata, never truth or action authority. Unexpected arguments are rejected.',
        'Retrieve exact knowledge keys and current evidence.':
            'Retrieve exact, nonblank journal keys in the host-pinned snapshot; use after describe. Example: {"keys":["example","unknown"]}. Returns entries and per-key available, missing, expired or unsupported statuses. Missing evidence is not falsehood. Strict trust may refuse the entire lookup.',
        'Audit explicit rules and contradictions; not truth.':
            'Review explicit rules and contradictions in the pinned journal when an agent needs to check consistency. Call with {}. Returns a diagnostic status, rules and issues; no_detected_issue is not proof of truth. Unavailable in strict trust mode.',
        'Combine stability and logic diagnostics; not authorization.':
            'Inspect broader project continuity before handoff or recovery: bounded stability, progress, loops and logic diagnostics. Call with {}. Review_required means inspect reasons; neither status authorizes action. Unavailable in strict trust mode.',
        "Exact nonblank journal keys, for example example in the synthetic session.":
            "Exact case-sensitive journal keys; no search query, file path or namespace selection. Empty list is accepted. Example: example.",
    }
    for old, new in changes.items():
        source = replace_once(source, old, new)
    source = replace_once(source, "items=dict(type='string', minLength=1),", "items=dict(type='string', minLength=1, pattern=r'\\S'),")
    source = replace_once(source, "maxItems=retrieval.keys, description=", "minItems=0, maxItems=retrieval.keys, description=")
    return source

def prepare(wheel, target):
    if hashlib.sha256(wheel.read_bytes()).hexdigest() != BASE_SHA:
        raise ValueError('base wheel digest mismatch')
    target.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(wheel) as archive:
        names = [n for n in archive.namelist() if n.startswith('aco/') and n.endswith('.py')]
        if len(names) != 46 or len(set(names)) != 46 or any(n.count('/') != 1 for n in names):
            raise ValueError('unexpected package layout')
        (target / 'aco').mkdir()
        for name in names:
            data = archive.read(name)
            if name == 'aco/mcp_stdio.py':
                data = patch(data.decode('utf-8')).encode('utf-8')
            (target / name).write_bytes(data)
        prefix = f'ctxvyr-{BASE_VERSION}.dist-info/'
        (target / 'LICENSE').write_bytes(archive.read(prefix + 'licenses/LICENSE'))
        metadata = email.message_from_bytes(archive.read(prefix + 'METADATA'))
        (target / 'README.md').write_text(metadata.get_payload(), encoding='utf-8')
    (target / 'pyproject.toml').write_text(f'''[build-system]
requires = ["setuptools>=77", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "ctxvyr"
version = "{VERSION}"
description = "Experimental local cognitive journal and advisory context tools"
readme = "README.md"
requires-python = ">=3.10"
license = "MIT"
license-files = ["LICENSE"]
authors = [{{name = "Maher Daoud Brikci"}}]
dependencies = []

[project.urls]
Repository = "https://github.com/mmxb88/CTXVYR-public"

[project.scripts]
ctxvyr = "aco.cli:main"

[tool.setuptools]
packages = ["aco"]
''', encoding='utf-8')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('wheel', type=Path)
    parser.add_argument('target', type=Path)
    args = parser.parse_args()
    prepare(args.wheel, args.target)
