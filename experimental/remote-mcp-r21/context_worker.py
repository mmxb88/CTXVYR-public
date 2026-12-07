"""Bounded subprocess entrypoint for the original installed engine, read-only."""
import resource
import sys
from pathlib import Path

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(4,4))
    resource.setrlimit(resource.RLIMIT_AS,(256*1024*1024,256*1024*1024))
    from aco.context import build_context
    from aco.journal import Journal
    path,project,as_of,budget=sys.argv[1:]
    with Journal.open_readonly(Path(path),project) as journal:
        payload=build_context(journal,as_of=as_of,budget_bytes=int(budget))
    if type(payload) is not bytes or len(payload)>int(budget):
        raise ValueError("context budget exceeded")
    sys.stdout.buffer.write(payload)

if __name__=="__main__":
    try:main()
    except Exception:
        # Never expose journal values, paths, or original exception text.
        sys.exit(1)
