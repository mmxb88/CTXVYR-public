from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from difflib import unified_diff
from email.parser import BytesParser

path = Path('../ctxvyr-pypi-check-0428/ctxvyr-0.1.0a6.post1-py3-none-any.whl')
assert sha256(path.read_bytes()).hexdigest() == '4f84853330eb22b9a3e2c32c8350913d33f2c9b5e7c84243da76a3765924d24a'
with ZipFile(path) as z:
    names = z.namelist()
    assert len(names) == len(set(names))
    sources = {n: z.read(n) for n in names if n.startswith("aco/") and n.endswith(".py")}
    assert len(sources) == 46 and all(len(Path(n).parts) == 2 for n in sources)
    license_data, = [z.read(n) for n in names if n.endswith("/LICENSE")]
    old_meta, = [z.read(n) for n in names if n.endswith(".dist-info/METADATA")]
    meta = BytesParser().parsebytes(old_meta)
    assert meta['Name'] == 'ctxvyr' and meta['Version'] == '0.1.0a6.post1'

path_cli = "aco/cli.py"
original = sources[path_cli].decode()
updated = original.replace("import argparse\n", "import argparse\nfrom contextlib import ExitStack\n").replace("from pathlib import Path\n","from pathlib import Path\nfrom tempfile import TemporaryDirectory\n")
updated = updated.replace('def main(argv=None):', '''def _synthetic_quickstart(root):
    """Prepare a disposable read-only session without using any real user data."""
    project = 'ctxvyr-synthetic-quickstart'
    journal_root = root / 'journal'
    with Journal(journal_root, project) as journal:
        journal.commit('synthetic-quickstart-v1', [
            dict(id='sample-1', key='example', kind='constraint', version=1,
                 at='2026-01-01T00:00:00.000000Z', source='synthetic-quickstart',
                 value='Fictional quickstart data only; configure a local journal for real use.',
                 supersedes=None, expires=None, evidence=[]),
        ])
    return journal_root, project


def main(argv=None):''')
updated = updated.replace("help='serve one existing project over local stdio'", "help='serve a configured local project or a disposable synthetic quickstart'")
updated = updated.replace("""        elif any(value is None for value in fields.values()):
            raise ValueError('all session fields required')
        instant(args.as_of)
        with Journal.open_readonly(args.root, args.project) as journal:
            session = CognitiveSession(journal, args.source_epoch, args.as_of)""","""        quickstart = (args.command == 'mcp' and args.config is None
                      and not strict and all(value is None for value in fields.values()))
        if args.config is None and not quickstart and any(value is None for value in fields.values()):
            raise ValueError('all session fields required')
        with ExitStack() as stack:
            if quickstart:
                temporary = stack.enter_context(TemporaryDirectory(prefix='ctxvyr-synthetic-'))
                args.root, args.project = _synthetic_quickstart(Path(temporary))
                args.source_epoch = 'synthetic-quickstart-v1'
                args.as_of = '2026-01-02T00:00:00.000000Z'
            instant(args.as_of)
            journal = stack.enter_context(Journal.open_readonly(args.root, args.project))
            session = CognitiveSession(journal, args.source_epoch, args.as_of)""")
assert updated != original and "quickstart = (args" in updated and "ExitStack() as stack" in updated
patch = ''.join(unified_diff(original.splitlines(keepends=True), updated.splitlines(keepends=True),
                           fromfile='a/aco/cli.py', tofile='b/aco/cli.py'))
Path("clean-start.patch").write_text(patch)
for build in ('a','b'):
    d=Path(build); d.mkdir()
    for n, data in sources.items():
        p=d/n; p.parent.mkdir(exist_ok=True)
        p.write_bytes(updated.encode() if n==path_cli else data)
    (d/'LICENSE').write_bytes(license_data)
    (d/'pyproject.toml').write_text('''[build-system]
requires = ["setuptools==84.2.1"]
build-backend = "setuptools.build_meta"

[project]
name = "ctxvyr"
version = "0.1.0a6.post3"
description = "Experimental local cognitive journal and advisory context tools"
requires-python = ">=3.10"
dependencies = []
authors = [{name = "Maher Daoud Brikci"}]
license = "MIT"
license-files = ["LICENSE"]
readme = "README.md"

[project.urls]
Repository = "https://github.com/mmxb88/CTXVYR-public"

[project.scripts]
ctxvyr = "aco.cli:main"

[tool.setuptools.packages.find]
include = ["aco"]
namespaces = false
''')
    (d/'README.md').write_text('''# CTXVYR

Local experimental stdio MCP. Without configuration, CTXVYR serves only a disposable, clearly labelled, synthetic sample. To use a real journal supply an explicit existing configuration. Strict trust is opt-in via the existing flags; invalid/partial configuration is refused, never mapped to the demo. The quickstart stores no durable project data.

mcp-name: io.github.mmxb88/ctxvyr
''')
