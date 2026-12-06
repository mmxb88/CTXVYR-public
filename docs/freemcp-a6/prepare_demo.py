"""Prepare only a fresh, synthetic CTXVYR 0.1.0a6.post1 journal."""
import hashlib
import importlib
import importlib.metadata
import json
import subprocess
import sys
from pathlib import Path

d = importlib.metadata.distribution("ctxvyr")
if d.version != "0.1.0a6.post1":
    raise SystemExit("Wrong CTXVYR distribution version")
ep = next(e for e in d.entry_points if e.group == "console_scripts" and e.name == "ctxvyr")
journal = importlib.import_module(ep.module.split(".")[0] + ".journal")
root = (Path.cwd() / "synthetic-journal").resolve()
config = Path.cwd() / "session.json"
if root.exists() or root.is_symlink() or config.exists() or config.is_symlink():
    raise SystemExit("Use a fresh workspace; existing files will not be replaced")
project = "freemcp-demo"
at = "2026-01-01T00:00:00.000000Z"
as_of = "2026-01-03T00:00:00.000000Z"

def constraint(ident, key, value, expires=None):
    return dict(id=ident, key=key, kind="constraint", version=1, at=at,
                source="synthetic-fixture", value=value, supersedes=None,
                expires=expires, evidence=[])

events = [constraint("c1", "region", "Quebec"),
          constraint("c2", "lease", "synthetic", "2026-01-02T00:00:00.000000Z")]
with journal.Journal(root, project) as j:
    cursor = j.commit("fixture-1", events)
assert cursor == 2
db = next(root.glob("*.sqlite3"))
before = hashlib.sha256(db.read_bytes()).hexdigest()
cli = Path(sys.prefix) / "bin" / "ctxvyr"
out = subprocess.check_output([str(cli), "config", "--root", str(root),
    "--project", project, "--source-epoch", "synthetic-epoch-1",
    "--as-of", as_of], timeout=10)
with config.open("xb") as f:
    f.write(out)
print(json.dumps({"config": json.loads(out), "database": str(db), "sha256": before}, indent=2))
