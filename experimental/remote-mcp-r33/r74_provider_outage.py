"""Disposable R74 provider outage probe. Credentials remain in private fixture files."""
from r71_systemd_probe import *
from urllib.parse import urlencode

def new_token(root):
    verifier=secrets.token_urlsafe(48);state=secrets.token_urlsafe(32)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    dest=provider_login(root,AUTH+"?"+urlencode({"client_id":MCP_CLIENT,"redirect_uri":MCP_REDIRECT,
        "response_type":"code","scope":"ctxvyr:read","state":state,"resource":MCP_RESOURCE,
        "code_challenge":challenge,"code_challenge_method":"S256"}),"alice",MCP_REDIRECT)
    q=parse_qs(dest.query)
    require(q.get("state")==[state] and q.get("iss")==[ISS] and len(q.get("code",[]))==1,"R74 PKCE callback")
    with httpx.Client(verify=ssl.create_default_context(cafile=str(root/"cert.pem")),trust_env=False,timeout=10) as p:
        r=p.post(TOKEN,data={"grant_type":"authorization_code","client_id":MCP_CLIENT,"redirect_uri":MCP_REDIRECT,
            "code":q["code"][0],"code_verifier":verifier,"resource":MCP_RESOURCE})
        require(r.status_code==200 and "refresh_token" not in r.json(),"R74 provider token")
        return r.json()["access_token"]

def mcp_read(root,token,expected):
    with httpx.Client(base_url="https://127.0.0.1:8765",verify=ssl.create_default_context(cafile=str(root/"mcp-cert.pem")),
            trust_env=False,timeout=15,headers={"Host":"mcp.example.invalid"}) as client:
        r=client.post("/mcp/",headers={"Authorization":"Bearer "+token,"Accept":"application/json, text/event-stream",
            "MCP-Protocol-Version":"2025-11-25"},json={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
            "name":"build_context","arguments":{"project":"work","budget_bytes":4096}}})
        require(r.status_code==expected,"R74 MCP HTTP "+str(expected))
        if expected==200:
            result=r.json()["result"]
            require(result.get("isError") is False,"R74 read admitted")
            report=result["structuredContent"];payload=json.loads(report["context_json"])
            require(payload["checkpoint"]=="r71-systemd" and payload["cursor"]==1,"R74 exact checkpoint")
        else:
            require(r.json()=={"error":"invalid_token"} and r.headers.get("Cache-Control")=="no-store",
                "R74 no context in refused response")

def run(root,phase):
    file=root/"outage-token"
    if phase=="before":
        token=new_token(root)
        mcp_read(root,token,200)
        with file.open("x") as out:out.write(token)
        file.chmod(0o600)
    elif phase=="offline":
        token=file.read_text()
        mcp_read(root,token,401)
        with httpx.Client(base_url="https://approve.example.invalid:8766",
                verify=ssl.create_default_context(cafile=str(root/"approval-cert.pem")),
                trust_env=False,timeout=15,headers={"Host":"approve.example.invalid"}) as client:
            r=client.post("/review/login",headers={"Origin":"https://approve.example.invalid"})
            require(r.status_code==503 and r.json()=={"error":"browser_request_refused"},
                "R74 approval login unavailable without provider")
    elif phase=="recovered":
        mcp_read(root,new_token(root),200)
        file.unlink()
    else:raise ValueError("unknown phase")

if __name__=="__main__":
    os.umask(0o077)
    try:run(Path(sys.argv[2]),sys.argv[1])
    except Exception as exc:
        if type(exc) is ValueError and len(exc.args)==1 and str(exc.args[0]).startswith("R74 "):
            print("Failed: "+str(exc.args[0]),file=sys.stderr)
        sys.exit("R74 fixture refused: "+type(exc).__name__)
