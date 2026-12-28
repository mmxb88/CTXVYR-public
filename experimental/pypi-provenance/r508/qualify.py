"""Reproduce local stdio contracts and compare with the exact released baseline."""
import argparse
import asyncio
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile
import jsonschema

def run(wheel, version):
    env = dict(os.environ, PYTHONPATH=str(wheel.resolve()))
    modern = version == '2026-07-28'
    meta = {'_meta': {'io.modelcontextprotocol/protocolVersion': version}} if modern else {}
    msgs = ([dict(jsonrpc='2.0', id=1, method='server/discover', params=meta)]
            if modern else [dict(jsonrpc='2.0', id=1, method='initialize', params=dict(protocolVersion=version, clientInfo=dict(name='qualification',version='1'),capabilities={})),dict(jsonrpc='2.0',method='notifications/initialized')])
    msgs.append(dict(jsonrpc='2.0',id=2,method='tools/list',params=meta))
    cases = [('describe',{}),('lookup',{'keys':['example','unknown']}),('audit',{}),('inspect',{}),
             ('lookup',{'keys':[' ']}),('describe',{'project':'bad'}),('lookup',{'keys':[]}),
             ('lookup',{'keys':['example']*33}),('lookup',{'keys':[1]}),
             ('lookup',{'keys':['example'],'path':'/not-read'}),('audit',{'rules':[]}),
             ('inspect',{'as_of':'2026-12-28'}),('nonexistent',{}),
             ('lookup',{'keys':['\t\n']}),('lookup',{'keys':['Example']})]
    for i,(name,args) in enumerate(cases,3):
        msgs.append(dict(jsonrpc='2.0',id=i,method='tools/call',params=dict(name=name,arguments=args,**meta)))
    p = subprocess.run([sys.executable,'-m','aco.cli','mcp'],env=env,input=''.join(json.dumps(m)+'\n' for m in msgs),capture_output=True,text=True,timeout=20)
    assert p.returncode == 0 and not p.stderr, p.stderr
    rows = {r['id']:r for r in map(json.loads,p.stdout.splitlines())}
    assert len(rows) == 17
    return rows

def normalized(o):
    if isinstance(o,dict):
        if 'resume_token' in o:
            token=o['resume_token']; assert len(token)==64 and all(x in '0123456789abcdef' for x in token)
            o={**o,'resume_token':'<ephemeral-session-token>'}
        return {k: normalized(v) for k,v in o.items() if not (k=='version' and v in ['0.1.0a6.post4','0.1.0a6.post5'])}
    if isinstance(o,list): return [normalized(v) for v in o]
    if isinstance(o,str) and o.startswith('{') and '"resume_token"' in o:
        return normalized(json.loads(o))
    return o

def main(base,candidate):
    checks=0; report={}
    for version in ('2025-06-18','2025-11-25','2026-07-28'):
        b,c=run(base,version),run(candidate,version)
        assert normalized(b[1]) == normalized(c[1]);checks+=1
        tools={x['name']:x for x in c[2]['result']['tools']}
        assert set(tools)=={'describe','lookup','audit','inspect'};checks+=1
        for t in tools.values():
            for key in ('inputSchema','outputSchema'):
                jsonschema.Draft202012Validator.check_schema(t[key]);checks+=1
            for ex in t['inputSchema']['examples']:
                jsonschema.validate(ex,t['inputSchema']);checks+=1
            assert t['annotations']=={'readOnlyHint':True,'destructiveHint':False,'idempotentHint':True,'openWorldHint':False};checks+=1
        for rows in (b,c):
            assert rows[3]['result']['structuredContent']['resume_token']==rows[6]['result']['structuredContent']['resume_token'];checks+=1
        for i in range(3,18):
            assert normalized(b[i])==normalized(c[i]), (version,i); checks+=1
        for i,name in [(3,'describe'),(4,'lookup'),(5,'audit'),(6,'inspect'),(9,'lookup'),(17,'lookup')]:
            out=c[i]['result']['structuredContent']
            jsonschema.validate(out,tools[name]['outputSchema']);checks+=1
            assert out['action_authorized'] is False;checks+=1
        for i in [7,8,10,11,12,13,14,15,16]:
            assert c[i]['error']['code']==-32602;checks+=1
        for bad in [{'keys':[' ']},{'keys':['\t\n']},{'keys':[1]},{'keys':['a']*33},{'keys':['a'],'path':'bad'},{}]:
            assert not jsonschema.Draft202012Validator(tools['lookup']['inputSchema']).is_valid(bad);checks+=1
        report[version]={'responses':len(c),'metadata_tools':list(tools),'actual_output_examples':{name:c[i]['result']['structuredContent'] for i,name in [(3,'describe'),(4,'lookup'),(5,'audit'),(6,'inspect')]},'error_examples':{str(i):c[i]['error'] for i in [7,8,10,11,12,13,14,15,16]}}
    with zipfile.ZipFile(base) as b,zipfile.ZipFile(candidate) as c:
        entries=[n for n in b.namelist() if n.startswith('aco/') and n.endswith('.py')]
        assert len(entries)==46
        for n in entries:
            assert (b.read(n)!=c.read(n)) == (n=='aco/mcp_stdio.py');checks+=1
        assert not any(line.startswith('Requires-Dist:') for line in c.read(next(n for n in c.namelist() if n.endswith('/METADATA'))).decode().splitlines());checks+=1
    print(json.dumps({'checks':checks,'base_sha256':hashlib.sha256(base.read_bytes()).hexdigest(),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'python':sys.version.split()[0],'jsonschema':importlib.metadata.version('jsonschema'),'protocols':report},indent=2,sort_keys=True))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('candidate',type=Path);a=p.parse_args();main(a.base,a.candidate)
