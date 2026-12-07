"""Bounded read-only original engine progress projection."""
import json
import resource
import sys
from pathlib import Path
MAX_OUTPUT=32768
def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(4,4))
    resource.setrlimit(resource.RLIMIT_AS,(256*1024*1024,256*1024*1024))
    from aco.progress import project_progress
    from aco.journal import Journal
    path,project,at=sys.argv[1:]
    with Journal.open_readonly(Path(path),project) as journal:
        result=project_progress(journal,as_of=at)
    data=json.dumps(result,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
    if not 1<=len(data)<=MAX_OUTPUT:raise ValueError("output limit")
    sys.stdout.buffer.write(data)
if __name__=="__main__":
    try:main()
    except Exception:sys.exit(1)
