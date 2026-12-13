"""Strict mode qualification of the installed candidate; synthetic host policy only."""
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from aco.journal import Journal

def require(ok,label):
    if not ok: raise RuntimeError(label)

def main():
    require(importlib.metadata.version("ctxvyr")=="0.1.0a6.post2","version")
    os.umask(0o077)
    cli = str(Path(sys.prefix)/"bin"/"ctxvyr")
    with tempfile.TemporaryDirectory(prefix="ctxvyr-strict-") as tmp:
        root = Path(tmp)
        journal = root/"journal"
        with Journal(journal,"strict-demo") as j:
            require(j.commit("fixture-1",[dict(id="c1",key="region",kind="constraint",version=1,
                at="2026-01-01T00:00:00.000000Z",source="synthetic",value="Quebec",
                supersedes=None,expires=None,evidence=[])])==1,"fixture")
        db=next(journal.glob("*.sqlite3"))
        initial=hashlib.sha256(db.read_bytes()).hexdigest()
        config=root/"session.json"
        config.write_bytes(subprocess.check_output([cli,"config","--root",str(journal),
          "--project","strict-demo","--source-epoch","synthetic-epoch",
          "--as-of","2026-01-03T00:00:00.000000Z"],timeout=10))
        policy=root/"policy.json"
        state=root/"state"
        state.mkdir(mode=0o700)
        base=dict(schema="aco-private-trust-v1",project="strict-demo",
                  source_epoch="synthetic-epoch",revision="r1",keys=[],attestations=[])
        def set_policy(rev):
            p=root/"replacement"
            p.write_text(json.dumps(dict(base,revision=rev)),encoding="utf-8")
            p.replace(policy)
        set_policy("r1")
        args=["--config",str(config),"--trust-policy",str(policy),"--trust-state",str(state)]
        def run(cmd,wire=""):
            return subprocess.run([cli,*cmd],input=wire,text=True,capture_output=True,timeout=15)
        def refuse(r,label):
            require(r.returncode==2 and not r.stdout,label)
        def init():
            return run(["trust-init",*args])
        def serve(messages):
            return run(["mcp","--strict",*args],"".join(json.dumps(m)+"\n" for m in messages))
        def msg(method,i=None,params=None):
            d=dict(jsonrpc="2.0",method=method)
            if i is not None:d["id"]=i
            if params is not None:d["params"]=params
            return d
        start=[msg("initialize",1,dict(protocolVersion="2025-06-18",capabilities={},
              clientInfo=dict(name="strict-check",version="1"))),msg("notifications/initialized"),
              msg("tools/list",2,{})]
        refuse(serve(start),"unprovisioned state")
        require(not (state/"state.json").exists(),"implicit provisioning")
        r=init()
        require(r.returncode==0 and not r.stdout,"explicit provision")
        refuse(init(),"repeat provisioning")
        calls=[msg("tools/call",3,dict(name="describe",arguments={})),
               msg("tools/call",4,dict(name="lookup",arguments={"keys":["region"]})),
               msg("tools/call",5,dict(name="lookup",arguments={"keys":["missing"]})),
               msg("tools/call",6,dict(name="audit",arguments={})),
               msg("tools/call",7,dict(name="inspect",arguments={}))]
        r=serve(start+calls)
        require(r.returncode==0 and not r.stderr,"session exit")
        replies=[json.loads(s) for s in r.stdout.splitlines()]
        require([r["id"] for r in replies]==list(range(1,8)),"response ids")
        require(replies[0]["result"]["protocolVersion"]=="2025-06-18","protocol")
        require({t["name"] for t in replies[1]["result"]["tools"]}=={"describe","lookup"},"strict inventory")
        for i in (2,3):
            result=replies[i]["result"]
            require(result["isError"] is False,"allowed tool")
            v=json.loads(result["content"][0]["text"])
            require(v["action_authorized"] is False,"action boundary")
            if i==3:
                require(v["entries"][0]["value"]=="Quebec" and v["trust_review"]["policy_revision"]=="r1","trusted lookup")
        result=replies[4]["result"]
        require(result["isError"] is True and json.loads(result["content"][0]["text"])=={"error":"cognitive_read_refused"},"missing key refusal")
        require(all(r["error"]["code"]==-32602 for r in replies[5:]),"hidden tools refused")
        set_policy("r2")
        r=serve(start)
        require(r.returncode==0 and json.loads((state/"state.json").read_text())["revision"]=="r2","revision advance")
        set_policy("r1")
        refuse(serve(start),"rollback")
        set_policy("r2")
        policy.chmod(0o644)
        refuse(serve(start),"public policy permissions")
        policy.chmod(0o600)
        require(hashlib.sha256(db.read_bytes()).hexdigest()==initial,"journal modified")
        print(json.dumps(dict(strict_tools=2,allowed_calls=2,expected_call_refusals=3,
          expected_startup_or_provision_refusals=4,revision_advance=True,journal_unchanged=True,
          policy_scope="synthetic empty-key host policy",cryptographic_evidence_authentication_tested=False,
          hardware_rollback_protection_tested=False),sort_keys=True))

if __name__=="__main__":main()
