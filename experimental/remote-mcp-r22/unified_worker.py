"""Read one original journal snapshot, project three advisory views, fail atomically."""
import json
import resource
import sys
from pathlib import Path

LIMITS=dict(max_attempts=10,max_stagnant=3,max_cycle_period=4,max_receipts=128)
MAX_OUTPUT=65536

class Snapshot:
    def __init__(self,state,at):
        self.state=state
        self.at=at
    def recover(self,*,as_of):
        if as_of!=self.at:raise ValueError("snapshot time mismatch")
        return self.state

def assemble(journal,at,budget):
    from aco.context import build_context
    from aco.progress import project_progress
    from aco.anti_loop import diagnose_loops
    state=journal.recover(as_of=at)
    snap=Snapshot(state,at)
    payload=build_context(snap,as_of=at,budget_bytes=budget)
    if type(payload) is not bytes or not 1<=len(payload)<=budget:raise ValueError("context cap")
    progress=project_progress(snap,as_of=at)
    loops=diagnose_loops(snap,as_of=at,**LIMITS)
    context=json.loads(payload)
    for view in (context,progress,loops):
        if any(view[k]!=state[k] for k in ("project","checkpoint","cursor")) or view["as_of"]!=at:raise ValueError("snapshot mismatch")
    if {r["key"]:r["effective"] for r in progress["tasks"]}!={r["task"]:r["effective"] for r in loops["items"]}:raise ValueError("progress mismatch")
    if loops["action_authorized"] is not False:raise ValueError("unexpected authorization")
    return dict(schema="ctxvyr-unified-v1",project=state["project"],checkpoint=state["checkpoint"],cursor=state["cursor"],as_of=at,action_authorized=False,context=dict(project=state["project"],action_authorized=False,budget_bytes=budget,payload_bytes=len(payload),context_json=payload.decode("ascii")),progress=dict(progress,action_authorized=False),loops=loops)

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(4,4))
    resource.setrlimit(resource.RLIMIT_AS,(256*1024*1024,256*1024*1024))
    from aco.journal import Journal
    path,project,at,budget=sys.argv[1:]
    with Journal.open_readonly(Path(path),project) as journal:
        report=assemble(journal,at,int(budget))
    data=json.dumps(report,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
    if not 1<=len(data)<=MAX_OUTPUT:raise ValueError("report cap")
    sys.stdout.buffer.write(data)
if __name__=="__main__":
    try:main()
    except Exception:sys.exit(1)
