"""Exercise actual strict MCP evidence admission with ephemeral test keys."""
import hashlib
import hmac
import importlib.metadata
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
from aco.journal import Journal, canonical, digest

def require(ok,label):
    if not ok: raise RuntimeError(label)

def main():
    require(importlib.metadata.version("ctxvyr")=="0.1.0a6.post2","version")
    os.umask(0o077)
    cli=str(Path(sys.prefix)/"bin"/"ctxvyr")
    project,epoch="hmac-demo","synthetic-epoch"
    at="2026-01-01T00:00:00.000000Z"
    issued="2026-01-02T00:00:00.000000Z"
    secret=secrets.token_bytes(32)
    proof=dict(id="e1",key="evidence:test",kind="evidence",version=1,at=at,
               source="synthetic-source",value=dict(content="synthetic evidence",sha256=digest("synthetic evidence")),
               supersedes=None,expires=None,evidence=[])
    child=dict(proof,id="e2",key="evidence:child",evidence=["e1"])
    def att(p):
        msg=canonical(["aco-source-attestation-v1",project,epoch,"key1",issued,p]).encode("ascii")
        return dict(evidence_id=p["id"],key_id="key1",issued_at=issued,mac=hmac.digest(secret,msg,"sha256").hex())
    valid=att(proof)
    child_att=att(child)
    bad=dict(valid,mac=("0" if valid["mac"][0]!="0" else "1")+valid["mac"][1:])
    key=dict(key_id="key1",source="synthetic-source",secret_hex=secret.hex(),
             valid_from=at,valid_until="2099-01-01T00:00:00.000000Z",revoked=False)
    with tempfile.TemporaryDirectory(prefix="ctxvyr-hmac-") as tmp:
        root=Path(tmp)
        journal=root/"journal"
        with Journal(journal,project) as j:
            require(j.commit("fixture-1",[proof,child])==2,"fixture")
        db=next(journal.glob("*.sqlite3"))
        before=hashlib.sha256(db.read_bytes()).hexdigest()
        config=root/"session.json"
        config.write_bytes(subprocess.check_output([cli,"config","--root",str(journal),"--project",project,
          "--source-epoch",epoch,"--as-of","2026-01-03T00:00:00.000000Z"],timeout=10))
        state=root/"state"
        state.mkdir(mode=0o700)
        policy=root/"policy.json"
        def put(revision,attestations,revoked=False):
            p=root/"replacement"
            p.write_text(json.dumps(dict(schema="aco-private-trust-v1",project=project,
                source_epoch=epoch,revision=revision,keys=[dict(key,revoked=revoked)],
                attestations=attestations)),encoding="utf-8")
            p.replace(policy)
        args=["--config",str(config),"--trust-policy",str(policy),"--trust-state",str(state)]
        def run(cmd,wire=""):
            return subprocess.run([cli,*cmd],input=wire,text=True,capture_output=True,timeout=15)
        def lookup(keys,allowed,revision):
            req=[dict(jsonrpc="2.0",id=1,method="initialize",params=dict(protocolVersion="2025-06-18",capabilities={},clientInfo=dict(name="hmac-check",version="1"))),
                 dict(jsonrpc="2.0",method="notifications/initialized"),
                 dict(jsonrpc="2.0",id=2,method="tools/call",params=dict(name="lookup",arguments=dict(keys=keys)))]
            r=run(["mcp","--strict",*args],"".join(json.dumps(x)+"\n" for x in req))
            require(r.returncode==0 and not r.stderr,"process")
            replies=[json.loads(s) for s in r.stdout.splitlines()]
            require([x["id"] for x in replies]==[1,2],"response ids")
            result=replies[1]["result"]
            require(result["isError"] is not allowed,"admission outcome")
            v=json.loads(result["content"][0]["text"])
            if allowed:
                require(v["action_authorized"] is False and v["trust_review"]["truth_verified"] is False,"authority boundary")
                require(v["trust_review"]["policy_revision"]==revision,"revision")
                expected=set(keys)
                if "evidence:child" in expected: expected.add("evidence:test")
                require({e["key"] for e in v["entries"]}==expected,"authenticated evidence closure")
            else:
                require(v=={"error":"cognitive_read_refused"},"no partial disclosure")
            require(secret.hex() not in r.stdout and secret.hex() not in r.stderr,"secret disclosure")
        put("r1",[valid,child_att])
        r=run(["trust-init",*args])
        require(r.returncode==0 and not r.stdout,"provision")
        lookup(["evidence:test"],True,"r1")
        lookup(["evidence:test","evidence:child"],True,"r1")
        lookup(["evidence:child"],True,"r1")
        put("r2",[bad,child_att])
        lookup(["evidence:test"],False,"r2")
        lookup(["evidence:test","evidence:child"],False,"r2")
        lookup(["evidence:child"],False,"r2")
        put("r3",[])
        lookup(["evidence:test"],False,"r3")
        put("r4",[valid,child_att],True)
        lookup(["evidence:test"],False,"r4")
        put("r5",[valid,child_att],False)
        r=run(["mcp","--strict",*args])
        require(r.returncode==2 and not r.stdout,"revocation reversal refused")
        require(hashlib.sha256(db.read_bytes()).hexdigest()==before,"journal modified")
        print(json.dumps(dict(valid_hmac_admissions=3,expected_lookup_refusals=5,
            revocation_reversal_refused=True,journal_unchanged=True,secret_disclosure=False,
            synthetic_keys_only=True,truth_verified=False,action_authorized=False),sort_keys=True))

if __name__=="__main__":main()
