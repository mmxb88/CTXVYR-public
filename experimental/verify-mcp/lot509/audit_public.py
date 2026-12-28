"""Read-only public V2 audit, synthetic inputs, no external model calls."""
import json, time, urllib.request, urllib.error
from pathlib import Path
from datetime import datetime,timezone
ENDPOINT='https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2/mcp'
HEADERS={'Content-Type':'application/json','Accept':'application/json, text/event-stream'}
rows=[]
def call(method,params,ident=None,path=ENDPOINT):
    payload={'jsonrpc':'2.0','method':method,'params':params}
    if ident is not None:payload['id']=ident
    req=urllib.request.Request(path,data=json.dumps(payload).encode(),headers=HEADERS,method='POST')
    t=time.monotonic()
    try:
        with urllib.request.urlopen(req,timeout=20) as r: code=r.status; raw=r.read(); headers=r.headers
    except urllib.error.HTTPError as r: code=r.code; raw=r.read(); headers=r.headers
    except Exception as e:
        rows.append({'method':method,'params':params,'status':None,'error':type(e).__name__});return None
    try:body=json.loads(raw) if raw else None
    except ValueError:body=None
    record={'path':path,'method':method,'params':params,'status':code,'elapsed_ms':round(1000*(time.monotonic()-t),3),'body':body,'cache':headers.get('Cache-Control')}
    rows.append(record)
    return body
p={'project':'Fictional-CTX509','objective':'Deliver a verified inventory report','constraints':['No external transmission','No invented evidence'],'notes':['Unverified supplier note'],'model':'custom','usd_per_million':1.5,'max_tokens':300,'max_usd':.001,'language':'en','count_mode':'local'}
claims=[{'scope':'inventory','subject':'crate','predicate':'count','value':'19','source':'fictional ledger A','evidence':'fixture A'},{'scope':'inventory','subject':'crate','predicate':'count','value':'20','source':'fictional ledger B','evidence':'fixture B'}]
tasks=[{'id':'collect','status':'complete','depends_on':[],'evidence':'fictional receipt A'},{'id':'review','status':'complete','depends_on':['collect']},{'id':'deliver','status':'pending','depends_on':['review']}]
attempts=[{'task':'review','action':'check ledger'},{'task':'review','action':'retry check ledger'},{'task':'review','action':'check ledger'},{'task':'review','action':'retry check ledger'}]
base={'project':'Fictional-CTX509','objective':p['objective']}
cases={'build_project_context':p,'compare_project_claims':{'project':base['project'],'claims':claims},'review_project_tasks':{**base,'tasks':tasks},'detect_action_loops':{**base,'tasks':tasks,'attempts':attempts},'audit_project_state':{**base,'claims':claims,'tasks':tasks,'attempts':attempts}}
try:
    init=call('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'CTXVYR-public-audit','version':'509'}},1)
    if not init or 'result' not in init:raise RuntimeError('initialize failed')
    call('notifications/initialized',{})
    listed=call('tools/list',{},2)
    names=[t['name'] for t in listed['result']['tools']]
    assert set(names)==set(cases),names
    for i,(name,args) in enumerate(cases.items(),3):
        call('tools/call',{'name':name,'arguments':args},i)
        if rows[-1]['status'] in (429,None):break
    else:
        call('tools/call',{'name':'build_project_context','arguments':{**p,'count_mode':'provider'}},8)
        call('tools/call',{'name':'build_project_context','arguments':{**p,'unauthorized_field':'fixture'}},9)
        call('tools/call',{'name':'review_project_tasks','arguments':{**base,'tasks':[{'id':'bad','status':'complete','depends_on':['absent']}]}},10)
except Exception as e: print(type(e).__name__,str(e)[:200])
finally:
    result={'timestamp':datetime.now(timezone.utc).isoformat(),'scope':'actual public V2; exclusively synthetic data, no real provider count','rows':rows}
    Path('PUBLIC-PROOF.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print([(x['method'],x.get('params',{}).get('name'),x['status'],x.get('elapsed_ms'),list((x.get('body') or {}).keys())) for x in rows])
