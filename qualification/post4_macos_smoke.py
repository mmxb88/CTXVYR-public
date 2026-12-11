"""Test the released public wheel; not the Windows/Linux launch kit."""
import hashlib, json, pathlib, queue, subprocess, sys, tempfile, threading, urllib.parse, urllib.request, platform, venv

WHEEL_SHA = "61fbaa770d322762c55c674aa82cf656640e6b488ba830c87785dc29b9a1aeb4"
WHEEL_NAME = "ctxvyr-0.1.0a6.post4-py3-none-any.whl"
def read(url, max_bytes):
    with urllib.request.urlopen(url,timeout=10) as r:
        data = r.read(max_bytes+1)
    if len(data)>max_bytes:
        raise ValueError("download_too_large")
    return data

def hashed(data,expected):
    if hashlib.sha256(data).hexdigest()!=expected:
        raise ValueError("hash_mismatch")
    return data


ENTRY = """
import sys
from importlib.metadata import distribution
d = distribution('ctxvyr')
entries = [e for e in d.entry_points if e.group == 'console_scripts' and e.name == 'ctxvyr']
if d.version != '0.1.0a6.post4' or len(entries) != 1 or entries[0].value != 'aco.cli:main':
    raise SystemExit(2)
sys.argv = ['ctxvyr','mcp']
raise SystemExit(entries[0].load()())
"""

def probe(folder, executable):
    child=subprocess.Popen([str(executable),"-I","-B","-c",ENTRY],cwd=folder,
        env={"HOME":str(folder),"TMPDIR":str(folder),"PATH":"/usr/bin:/bin","LANG":"en_US.UTF-8"},
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding="utf-8")
    lines=queue.Queue()
    def consume():
        for line in child.stdout:
            lines.put(line)
    threading.Thread(target=consume,daemon=True).start()
    def send(method, params, i=None):
        req={"jsonrpc":"2.0","method":method,"params":params}
        if i is not None:
            req["id"]=i
        child.stdin.write(json.dumps(req)+"\n")
        child.stdin.flush()
        if i is None:
            return None
        for _ in range(10):
            row=json.loads(lines.get(timeout=5))
            if row.get("id")==i:
                if "result" not in row:
                    raise ValueError("protocol_error")
                return row["result"]
        raise ValueError("response_missing")
    try:
        a=send("initialize",{"protocolVersion":"2025-11-25","capabilities":{},
                             "clientInfo":{"name":"r125-distribution-smoke","version":"1"}},1)
        if a.get("protocolVersion")!="2025-11-25":
            raise ValueError("unexpected_protocol")
        send("notifications/initialized",{})
        listed=send("tools/list",{},2)
        names={t["name"] for t in listed["tools"]}
        if names!={"describe","inspect","audit","lookup"}:
            raise ValueError("tool_list_mismatch")
        for i,name in enumerate(sorted(names),3):
            args={"keys":["example","nonexistent-demo-key"]} if name=="lookup" else {}
            got=send("tools/call",{"name":name,"arguments":args},i)
            if got.get("isError",False) or got.get("structuredContent",{}).get("action_authorized") is not False:
                raise ValueError("unsafe_or_unsuccessful_tool_result")
        child.stdin.close()
        if child.wait(timeout=6)!=0:
            raise RuntimeError("launcher_failed")
        return {"calls":4,"protocol":a["protocolVersion"],"real_data":False}
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=3)


def main():
    if sys.platform!="darwin" or sys.version_info[:2]!=(3,12):
        raise RuntimeError("wanted_native_macos_cpython_312")
    metadata=json.loads(read("https://pypi.org/pypi/ctxvyr/0.1.0a6.post4/json",1_000_000))
    matches=[x for x in metadata["urls"] if x["filename"]==WHEEL_NAME and x["digests"]["sha256"]==WHEEL_SHA]
    if len(matches)!=1:
        raise ValueError("wheel_metadata_mismatch")
    u=urllib.parse.urlsplit(matches[0]["url"])
    if u.scheme!="https" or u.netloc!="files.pythonhosted.org" or u.query or u.fragment:
        raise ValueError("untrusted_wheel_url")
    contents=hashed(read(matches[0]["url"],2_000_000),WHEEL_SHA)
    with tempfile.TemporaryDirectory(prefix="ctxvyr-macos-fictional-") as scratch:
        p=pathlib.Path(scratch)
        wheel=p/WHEEL_NAME
        wheel.write_bytes(contents)
        venv.EnvBuilder(with_pip=True,clear=False).create(p/"venv")
        exe=p/"venv/bin/python"
        env={"HOME":str(p),"TMPDIR":str(p),"PATH":"/usr/bin:/bin","LANG":"en_US.UTF-8"}
        subprocess.run([str(exe),"-I","-m","pip","--isolated","install","--no-index","--no-deps",str(wheel)],
                       env=env,cwd=p,check=True,timeout=30)
        subprocess.run([str(exe),"-I","-m","pip","--isolated","check"],env=env,cwd=p,check=True,timeout=10)
        res=probe(p,exe)
    print(json.dumps(dict(res,system=platform.system(),architecture=platform.machine(),
        python=platform.python_version(),wheel_sha256=WHEEL_SHA),sort_keys=True))

if __name__=="__main__":
    main()
