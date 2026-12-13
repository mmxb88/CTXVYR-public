"""Official MCP SDK client interoperability, isolated synthetic journal only."""
import asyncio
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from aco.journal import Journal
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

def require(v, label):
    if not v:
        raise RuntimeError(label)

async def check(root, cli, expired):
    journal = root / "journal"
    def event(ident, key, value, expires=None):
        return dict(id=ident, key=key, kind="constraint", version=1,
                    at="2026-01-01T00:00:00.000000Z", source="synthetic-sdk",
                    value=value, supersedes=None, expires=expires, evidence=[])
    with Journal(journal, "sdk-demo") as j:
        require(j.commit("fixture-1", [event("c1","region","Quebec"),
            event("c2","lease","synthetic","2026-01-02T00:00:00.000000Z" if expired else None)]) == 2, "cursor")
    db = next(journal.glob("*.sqlite3"))
    before = hashlib.sha256(db.read_bytes()).hexdigest()
    config = root / "session.json"
    config.write_bytes(subprocess.check_output([str(cli),"config","--root",str(journal),
        "--project","sdk-demo","--source-epoch","synthetic-epoch-1",
        "--as-of","2026-01-03T00:00:00.000000Z"],timeout=10))
    with (root/"stderr.log").open("w") as err:
        async with stdio_client(StdioServerParameters(command=str(cli), args=["mcp","--config",str(config)], cwd=str(root)),errlog=err) as streams:
            async with ClientSession(*streams) as session:
                init = await session.initialize()
                require(init.protocolVersion == "2025-06-18","protocol negotiation")
                tools = (await session.list_tools()).tools
                require(len(tools)==4 and {t.name for t in tools}=={"describe","lookup","audit","inspect"},"inventory")
                for t in tools:
                    require(t.annotations.readOnlyHint is True and t.annotations.destructiveHint is False and t.annotations.openWorldHint is False,"annotations")
                count = 0
                for name in ("describe","lookup","audit","inspect"):
                    args = {"keys":["region","lease","missing"]} if name=="lookup" else {}
                    r = await session.call_tool(name,args)
                    negative = expired and name=="inspect"
                    require(bool(r.isError)==negative,"call result "+name)
                    require(len(r.content)==1 and r.content[0].type=="text","content")
                    v = json.loads(r.content[0].text)
                    if negative:
                        require(v.get("error")=="cognitive_read_refused","expected refusal")
                    else:
                        count += 1
                        require(v.get("action_authorized") is False,"action boundary")
                        if name=="lookup":
                            require({s["key"]:s["status"] for s in v["statuses"]}=={"region":"available","lease":"expired" if expired else "available","missing":"missing"},"lookup status")
                            require({e["key"]:e["value"] for e in v["entries"]}==({"region":"Quebec"} if expired else {"region":"Quebec","lease":"synthetic"}),"lookup values")
                        if name=="audit" and expired:
                            require(any(i.get("reason")=="critical_unavailable" for i in v["issues"]),"critical audit")
    require(hashlib.sha256(db.read_bytes()).hexdigest()==before,"journal changed")
    print(json.dumps({"case":"expired-critical" if expired else "healthy","protocol":init.protocolVersion,"tools":4,"successful_calls":count,"expected_refusals":int(expired),"journal_unchanged":True},sort_keys=True))

async def main():
    require(importlib.metadata.version("ctxvyr")=="0.1.0a6.post2","candidate version")
    require(importlib.metadata.version("mcp")=="1.30.0","SDK version")
    cli=Path(sys.prefix)/"bin"/"ctxvyr"
    with tempfile.TemporaryDirectory(prefix="ctxvyr-sdk-") as d:
        for name,expired in (("healthy",False),("critical",True)):
            root=Path(d)/name
            root.mkdir(mode=0o700)
            await asyncio.wait_for(check(root,cli,expired),timeout=30)
    print("Official SDK 1.30.0: 8 calls, 7 successes, 1 expected refusal. Local stdio only.")

if __name__=="__main__":
    asyncio.run(main())
