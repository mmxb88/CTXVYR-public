"""Run the original advisory loop diagnostic in a bounded read-only subprocess."""
import json
from pathlib import Path
import resource
import sys

LIMITS=dict(max_attempts=10,max_stagnant=3,max_cycle_period=4,max_receipts=128)
MAX_OUTPUT=32768

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(4,4))
    resource.setrlimit(resource.RLIMIT_AS,(256*1024*1024,256*1024*1024))
    from aco.anti_loop import diagnose_loops
    from aco.journal import Journal
    path,project,as_of=sys.argv[1:]
    with Journal.open_readonly(Path(path),project) as journal:
        report=diagnose_loops(journal,as_of=as_of,**LIMITS)
    payload=json.dumps(report,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
    if not 1<=len(payload)<=MAX_OUTPUT:raise ValueError("output budget exceeded")
    sys.stdout.buffer.write(payload)

if __name__=="__main__":
    try:main()
    except Exception:sys.exit(1)
