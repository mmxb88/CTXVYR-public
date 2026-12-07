"""Read-only known-advisory lookup for the exact qualified Cloud lock."""
import hashlib,json,re,ssl,sys,urllib.request,urllib.error
LOCK="https://raw.githubusercontent.com/mmxb88/CTXVYR-public/dcd06732ac3cee4173ca60fbacc80e2cbe028e27/experimental/remote-mcp-r3/requirements-linux-cp312.lock"
DIGEST="fc14325cf940e57fbf0b3426f6d50811a954d37535fb092f3e93e2601aee01b3"
CAP=2*1024*1024
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("redirect refused")
def read(req):
    ctx=ssl.create_default_context();ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPSHandler(context=ctx))
    with opener.open(req,timeout=30) as r:
        if r.status!=200 or r.headers.get("Content-Encoding","identity")!="identity":raise ValueError("unexpected HTTP result")
        data=r.read(CAP+1)
    if not 1<=len(data)<=CAP:raise ValueError("response cap")
    return data
def main():
    raw=read(urllib.request.Request(LOCK,headers={"Accept-Encoding":"identity"}))
    if hashlib.sha256(raw).hexdigest()!=DIGEST:raise ValueError("lock digest mismatch")
    packages={}
    for line in raw.decode("ascii").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):continue
        m=re.fullmatch(r"([A-Za-z0-9_-]+)==([A-Za-z0-9.+-]+) --hash=sha256:[a-f0-9]{64}",line)
        if not m:raise ValueError("unexpected lock format")
        n,v=m.groups()
        if n.lower() in packages:raise ValueError("duplicate package")
        packages[n.lower()]=v
    if len(packages)!=30:raise ValueError("unexpected inventory")
    queries=[{"package":{"ecosystem":"PyPI","name":n},"version":v} for n,v in packages.items()]
    req=urllib.request.Request("https://api.osv.dev/v1/querybatch",data=json.dumps({"queries":queries}).encode(),headers={"Content-Type":"application/json","Accept-Encoding":"identity"})
    d=json.loads(read(req))
    rows=d.get("results")
    if type(rows) is not list or len(rows)!=len(queries):raise ValueError("incomplete result")
    hits=[]
    for (name,version),row in zip(packages.items(),rows):
        if type(row) is not dict or set(row)-{"vulns","next_page_token"} or row.get("next_page_token"):raise ValueError("unverified or paginated result")
        vulns=row.get("vulns",[])
        if type(vulns) is not list or any(type(x) is not dict or type(x.get("id")) is not str for x in vulns):raise ValueError("invalid advisory list")
        ids=sorted(set(x["id"] for x in vulns))
        if ids:hits.append({"package":name,"version":version,"advisories":ids})
    print(json.dumps({"schema":"ctxvyr-cloud-osv-v1","status":"review_required" if hits else "no_known_matches_at_query_time","packages_checked":len(packages),"lock_sha256":DIGEST,"matches":hits,"production_ready":False},sort_keys=True))
    return 1 if hits else 0
if __name__=="__main__":
    try:sys.exit(main())
    except Exception as e:
        print(json.dumps({"status":"inconclusive","error_type":type(e).__name__,"production_ready":False},sort_keys=True))
        sys.exit(2)
