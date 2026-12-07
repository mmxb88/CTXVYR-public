"""Operator-only reviewed journal import. No HTTP or MCP write route."""
import hashlib
import hmac
import json
import re
from datetime import datetime,timezone
from aco.journal import Journal,canonical,normalize,instant
from aco.progress import project_progress
from aco.anti_loop import diagnose_loops
from loop_worker import LIMITS
from vault import check_runtime,read_private

MAX_FILE=32768
SCOPE="ctxvyr:ingest"

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate member")
        out[k]=v
    return out

def fail_constant(_):
    raise ValueError("nonfinite JSON")

def identifier(v):
    if type(v) is not str or not 1<=len(v.encode("utf-8"))<=128 or not v.strip():raise ValueError("invalid identifier")
    return v

def parse(raw,expected_sha):
    if type(raw) is not bytes or not 1<=len(raw)<=MAX_FILE:raise ValueError("invalid batch size")
    if type(expected_sha) is not str or not re.fullmatch("[a-f0-9]{64}",expected_sha) or not hmac.compare_digest(hashlib.sha256(raw).hexdigest(),expected_sha):raise ValueError("unreviewed bytes")
    m=json.loads(raw,object_pairs_hook=unique,parse_constant=fail_constant)
    if type(m) is not dict or set(m)!={"schema","project_id","expected_checkpoint","expected_cursor","checkpoint","events"} or m["schema"]!="ctxvyr-ingest-v1":raise ValueError("invalid manifest")
    if type(m["project_id"]) is not str or not re.fullmatch("[a-f0-9]{32}",m["project_id"]):raise ValueError("invalid project")
    if m["expected_checkpoint"] is not None:identifier(m["expected_checkpoint"])
    if type(m["expected_cursor"]) is not int or not 0<=m["expected_cursor"]<2**63-1:raise ValueError("invalid cursor")
    identifier(m["checkpoint"])
    if m["checkpoint"]==m["expected_checkpoint"]:raise ValueError("new checkpoint required")
    if type(m["events"]) is not list or not 1<=len(m["events"])<=16:raise ValueError("invalid events")
    events=[normalize(e) for e in m["events"]]
    if len({e["id"] for e in events})!=len(events):raise ValueError("duplicate event id")
    for e in events:
        for k in ("id","key","source"):identifier(e[k])
        if e["supersedes"] is not None:identifier(e["supersedes"])
        for v in e["evidence"]:identifier(v)
        if len(canonical(e).encode("ascii"))>8192:raise ValueError("event limit")
    m["events"]=events
    return m

class Replay(Exception):
    def __init__(self,result):self.result=result

def apply_new(j,m,at,current):
    if current["checkpoint"]!=m["expected_checkpoint"] or current["cursor"]!=m["expected_cursor"]:raise ValueError("stale base")
    if {e["id"] for e in current["history"]}&{e["id"] for e in m["events"]}:raise ValueError("existing event id")
    cursor=j.commit(m["checkpoint"],m["events"])
    if cursor!=current["cursor"]+len(m["events"]):raise ValueError("unexpected cursor")
    # Validate task/attempt semantics before any persistent vault publication.
    project_progress(j,as_of=at)
    diagnose_loops(j,as_of=at,**LIMITS)
    return cursor

def ingest(vault,identity,clients,project,raw,expected_sha):
    if identity.client_id not in clients or not {"ctxvyr:read",SCOPE}<=identity.scopes:raise ValueError("ingest not admitted")
    m=parse(raw,expected_sha)
    at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    if any(instant(e["at"])>instant(at) for e in m["events"]):raise ValueError("future event")
    try:
        with vault.session(write=True) as cat:
            ident,path,_=cat.select(identity.account,project)
            if ident!=m["project_id"]:raise ValueError("project mismatch")
            with Journal(path,ident) as j:
                current=j.recover(as_of=at)
                # Retrying the currently committed exact batch does not republish the vault.
                if current["checkpoint"]==m["checkpoint"]:
                    cursor=j.commit(m["checkpoint"],m["events"])
                    if cursor!=current["cursor"]:raise ValueError("replay mismatch")
                    raise Replay(dict(project=ident,checkpoint=m["checkpoint"],cursor=cursor,replayed=True,action_authorized=False))
                cursor=apply_new(j,m,at,current)
                result=dict(project=ident,checkpoint=m["checkpoint"],cursor=cursor,replayed=False,action_authorized=False)
        return result
    except Replay as e:
        return e.result

def import_file(vault,identity,clients,project,path,expected_sha):
    # A reviewed input must be a private file in the designated volatile runtime.
    if not path.is_absolute() or path.parent.resolve()!=path.parent or vault.runtime not in path.parents:raise ValueError("volatile input required")
    check_runtime(path.parent)
    return ingest(vault,identity,clients,project,read_private(path,MAX_FILE),expected_sha)
