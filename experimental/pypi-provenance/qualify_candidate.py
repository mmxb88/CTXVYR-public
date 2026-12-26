"""Exercise exact installed post2 candidate with synthetic journals, not real data."""
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from aco.journal import Journal

def require(condition, label):
    if not condition:
        raise RuntimeError(label)

def rpc(method, ident=None, params=None):
    msg = {"jsonrpc": "2.0", "method": method}
    if ident is not None:
        msg["id"] = ident
    if params is not None:
        msg["params"] = params
    return msg

def run_case(root, cli, label, kind, expires):
    root.mkdir(mode=0o700)
    def event(ident, key, value, event_kind, expiry):
        return dict(id=ident, key=key, kind=event_kind, version=1,
                    at="2026-01-01T00:00:00.000000Z", source="synthetic-fixture",
                    value=value, supersedes=None, expires=expiry, evidence=[])
    journal = root / "journal"
    with Journal(journal, "freemcp-demo") as j:
        require(j.commit("fixture-1", [
            event("c1", "region", "Quebec", "constraint", None),
            event("c2", "lease", "synthetic", kind, expires)]) == 2, "fixture cursor")
    db = next(journal.glob("*.sqlite3"))
    before = hashlib.sha256(db.read_bytes()).hexdigest()
    config = root / "session.json"
    config.write_bytes(subprocess.check_output([str(cli), "config", "--root", str(journal),
        "--project", "freemcp-demo", "--source-epoch", "synthetic-epoch-1",
        "--as-of", "2026-01-03T00:00:00.000000Z"], timeout=10))
    requests = [rpc("initialize", 1, {"capabilities": {}, "clientInfo": {"name": "ctxvyr-post2-qualification", "version": "1"}, "protocolVersion": "2025-06-18"}),
                rpc("notifications/initialized"), rpc("tools/list", 2, {})]
    for ident, name in enumerate(("describe", "lookup", "audit", "inspect"), 3):
        args = {"keys": ["region", "lease", "missing"]} if name == "lookup" else {}
        requests.append(rpc("tools/call", ident, {"name": name, "arguments": args}))
    run = subprocess.run([str(cli), "mcp", "--config", str(config)], input="".join(json.dumps(x)+"\n" for x in requests),
                         text=True, capture_output=True, timeout=20)
    require(run.returncode == 0 and not run.stderr, "process clean exit")
    response = [json.loads(s) for s in run.stdout.splitlines()]
    require([r.get("id") for r in response] == list(range(1, 7)), "response IDs")
    require(all(r.get("jsonrpc") == "2.0" and "error" not in r for r in response), "RPC envelope")
    result = [r["result"] for r in response]
    require(result[0]["protocolVersion"] == "2025-06-18", "protocol version")
    tools = result[1]["tools"]
    require(len(tools)==4 and {t["name"] for t in tools} == {"describe","lookup","audit","inspect"}, "tool inventory")
    require(all(t["annotations"]["readOnlyHint"] is True and t["annotations"]["destructiveHint"] is False and t["annotations"]["openWorldHint"] is False for t in tools), "annotations")
    negative = label == "expired-critical"
    require([r["isError"] for r in result[2:]] == [False, False, False, negative], "tool success or expected refusal")
    values = [json.loads(r["content"][0]["text"]) for r in result[2:]]
    require(all(v.get("action_authorized") is False for v in values[:3]), "action boundary")
    require(values[0]["cursor"] == 2 and values[0]["checkpoint"] == "fixture-1", "journal identity")
    require({s["key"]:s["status"] for s in values[1]["statuses"]} == {"region":"available","lease":"expired" if expires else "available","missing":"missing"}, "lookup status")
    require({e["key"]:e["value"] for e in values[1]["entries"]} == ({"region":"Quebec"} if expires else {"region":"Quebec","lease":"synthetic"}), "lookup values")
    if negative:
        require(values[3].get("error") == "cognitive_read_refused", "critical refusal")
        require(any(x.get("reason")=="critical_unavailable" for x in values[2]["issues"]), "audit reports critical")
    else:
        require(values[3].get("action_authorized") is False, "inspect advisory boundary")
    require(before == hashlib.sha256(db.read_bytes()).hexdigest(), "database modified")
    print(json.dumps({"case":label,"protocol":"2025-06-18","tools_listed":4,"successful_calls":3 if negative else 4,
                      "expected_refusals":int(negative),"journal_unchanged":True,"action_authorized":False},sort_keys=True))

def main():
    require(importlib.metadata.version("ctxvyr") == "0.1.0a6.post2", "candidate version")
    cli = Path(sys.prefix)/"bin"/"ctxvyr"
    with tempfile.TemporaryDirectory(prefix="ctxvyr-post2-") as d:
        root = Path(d)
        run_case(root/"healthy", cli, "healthy", "constraint", None)
        run_case(root/"critical", cli, "expired-critical", "constraint", "2026-01-02T00:00:00.000000Z")
        run_case(root/"optional", cli, "expired-optional", "hypothesis", "2026-01-02T00:00:00.000000Z")
    print("12 tool calls: 11 successful, 1 expected refusal. Local stdio only.")

if __name__ == "__main__":
    main()
