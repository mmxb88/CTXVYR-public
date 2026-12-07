"""Validate proposed journal changes on a disposable copy, never publish."""
import hashlib
import json
from pathlib import Path
import resource
import shutil
import sys
import tempfile

MAX_PROPOSAL=8192
MAX_OUTPUT=32768

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(4,4))
    resource.setrlimit(resource.RLIMIT_AS,(256*1024*1024,256*1024*1024))
    # The only additional import path is the trusted, pinned worker directory.
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from ingest import parse,apply_new
    from aco.journal import Journal,instant
    from vault import check_runtime
    path,db,project,at=sys.argv[1:]
    path,db=Path(path),Path(db)
    if db.parent!=path or db.name!=hashlib.sha256(project.encode("utf-8")).hexdigest()+".sqlite3":raise ValueError("source mismatch")
    raw=sys.stdin.buffer.read(MAX_PROPOSAL+1)
    if not 1<=len(raw)<=MAX_PROPOSAL:raise ValueError("proposal cap")
    sha=hashlib.sha256(raw).hexdigest()
    m=parse(raw,sha)
    if m["project_id"]!=project or any(instant(e["at"])>instant(at) for e in m["events"]):raise ValueError("proposal mismatch")
    # Existing restored vault session is locked; copy only the selected journal.
    # The temporary directory is outside the catalog and on its volatile mount.
    with tempfile.TemporaryDirectory(dir=check_runtime(path.parent.parent),prefix="ctxvyr-preview-") as d:
        shutil.copyfile(db,Path(d)/db.name)
        with Journal(Path(d),project) as j:
            current=j.recover(as_of=at)
            if current["checkpoint"]==m["checkpoint"]:raise ValueError("already committed")
            cursor=apply_new(j,m,at,current)
    report=dict(project=project,proposal_sha256=sha,manifest_json=raw.decode("utf-8"),expected_checkpoint=m["expected_checkpoint"],expected_cursor=m["expected_cursor"],proposed_checkpoint=m["checkpoint"],proposed_cursor=cursor,event_count=len(m["events"]),review_required=True,persisted=False,action_authorized=False,validated_at=at)
    out=json.dumps(report,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
    if len(out)>MAX_OUTPUT:raise ValueError("output cap")
    sys.stdout.buffer.write(out)
if __name__=="__main__":
    try:main()
    except Exception:sys.exit(1)
