"""Small benign wire contract checks for the local fictional stdio process."""
import json, os, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
META='io.modelcontextprotocol/protocolVersion'
def req(i,m,p): return dict(jsonrpc='2.0', id=i, method=m, params=p)
def notice(m): return dict(jsonrpc='2.0', method=m)
def launch(msgs, extra=()):
    with TemporaryDirectory() as td:
        p=Path(td)
        for n in ['home','tmp','cwd']: (p/n).mkdir()
        env=dict(PATH='/usr/bin:/bin',LANG='C.UTF-8',HOME=str(p/'home'),TMPDIR=str(p/'tmp'))
        cp=subprocess.run([sys.argv[1],'mcp',*extra],cwd=p/'cwd',env=env,input=''.join(json.dumps(m)+'\n' for m in msgs),text=True,capture_output=True,timeout=12)
        assert not list((p/'home').iterdir()) and not list((p/'tmp').iterdir())
        return cp.returncode,[json.loads(line) for line in cp.stdout.splitlines()]
v26={'_meta':{META:'2026-07-28'}}
status,r=launch([req(1,'server/discover',v26),req(2,'tools/list',v26),
    req(3,'tools/list',{'_meta':{META:'1900-01-01'}}),req(4,'tools/list',{}),
    req(5,'example/not-a-method',v26)])
assert status==0 and len(r)==5
assert '2026-07-28' in r[0]['result']['supportedVersions']
assert r[1]['result']['cacheScope']=='private' and r[1]['result']['ttlMs']==0
assert [x['error']['code'] for x in r[2:]]==[-32022,-32022,-32601]
assert '2026-07-28' in r[2]['error']['data']['supported']
assert '2025-11-25' in r[2]['error']['data']['supported']
print('Modern wire: discovery; private cache TTL=0; unsupported and absent version refusals; unknown method refusal: PASS')
status,r=launch([req(1,'initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'wire','version':'1'}}),notice('notifications/initialized'),req(2,'tools/list',{})])
assert status==0 and len(r)==2 and r[0]['result']['protocolVersion']=='2025-06-18'
assert {t['name'] for t in r[1]['result']['tools']}=={'audit','describe','inspect','lookup'}
print('Legacy wire 2025-06-18: explicit negotiation and 4 tools listed: PASS')
rc,r=launch([],['--config','missing-fixture.json'])
assert rc!=0 and not r
print(f'Missing explicit configuration: fail closed (process exit {rc}), no protocol output: PASS')
