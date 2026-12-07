"""Authenticated loopback-only synthetic Streamable HTTP bridge.

No user journal, credentials, arbitrary paths, or public deployment.
"""
import asyncio
from contextlib import asynccontextmanager
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from aco.journal import Journal
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.routing import Mount
import uvicorn
import auth_gate as auth

VERSION='0.1.0a6.post1'
SDK='1.30.0'
PROJECT='ctxvyr-remote-synthetic'
FIXTURES={'alice':('ctxvyr-fixture-alice','Quebec'),'bob':('ctxvyr-fixture-bob','Tokyo')}
AT='2026-01-01T00:00:00.000000Z'
AS_OF='2026-01-03T00:00:00.000000Z'
DESCRIPTIONS={
    'describe':'Describe the fixed synthetic advisory session.',
    'lookup':'Retrieve exact knowledge keys from the synthetic journal.',
    'audit':'Audit explicit rules and contradictions; not truth.',
    'inspect':'Combine stability and logic diagnostics; not authorization.',
}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def fixture(root,expired=False,subject='alice'):
    project,region=FIXTURES[subject]
    journal=root/'journal'
    def entry(i,key,value,expires=None):
        return dict(id=i,key=key,kind='constraint',version=1,at=AT,
                    source='synthetic-fixture',value=value,supersedes=None,
                    expires=expires,evidence=[])
    with Journal(journal,project) as j:
        if j.commit('fixture-1',[entry('c1','region',region),
                 entry('c2','lease','synthetic','2026-01-02T00:00:00.000000Z' if expired else None)])!=2:
            raise ValueError('fixture admission failed')
    config=root/'session.json'
    config.write_text(json.dumps(dict(schema='aco-local-v1',root=str(journal),
        project=project,source_epoch='synthetic-epoch-1',as_of=AS_OF)),encoding='utf-8')
    return config,next(journal.glob('*.sqlite3'))

def validate(name,args):
    if name not in DESCRIPTIONS or type(args) is not dict:
        raise ValueError('unsupported tool')
    if name=='lookup':
        if set(args)!={'keys'}: raise ValueError('invalid arguments')
        keys=args['keys']
        if type(keys) is not list or not 1<=len(keys)<=32 or any(
            type(k) is not str or not 1<=len(k)<=128 or not k.strip() for k in keys):
            raise ValueError('invalid keys')
    elif args:
        raise ValueError('unexpected arguments')

def invoke(name,args,expired=False,subject='alice'):
    project,_=FIXTURES[subject]
    validate(name,args)
    with tempfile.TemporaryDirectory(prefix='ctxvyr-remote-fixture-') as tmp:
        root=Path(tmp).resolve()
        config,db=fixture(root,expired,subject)
        before=sha(db)
        cli=Path(sys.prefix)/'bin'/'ctxvyr'
        def message(method,id=None,params=None):
            m={'jsonrpc':'2.0','method':method}
            if id is not None:m['id']=id
            if params is not None:m['params']=params
            return m
        messages=[
            message('initialize',1,dict(protocolVersion='2025-06-18',capabilities={},
                clientInfo=dict(name='ctxvyr-loopback-bridge',version='1'))),
            message('notifications/initialized'),
            message('tools/call',2,dict(name=name,arguments=args))]
        wire=''.join(json.dumps(m,separators=(',',':'))+'\n' for m in messages)
        result=subprocess.run([str(cli),'mcp','--config',str(config)],input=wire,
             text=True,capture_output=True,cwd=root,timeout=8,check=True,
             env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
        if sha(db)!=before or len(result.stdout)>131072:
            raise ValueError('journal changed or response limit')
        rows=[json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        responses={m.get('id'):m for m in rows}
        if set(responses)!={1,2} or len(rows)!=2 or 'result' not in responses[1]:
            raise ValueError('unexpected original protocol result')
        raw=responses[2]['result']
        if raw.get('isError') is not False:
            return types.CallToolResult(content=[types.TextContent(type='text',text='Original engine refused the read.')],isError=True)
        if len(raw['content'])!=1 or raw['content'][0]['type']!='text':
            raise ValueError('unexpected original content')
        value=json.loads(raw['content'][0]['text'])
        if value.get('project')!=project or value.get('action_authorized') is not False:
            raise ValueError('unexpected project or authorization')
        return types.CallToolResult(content=[types.TextContent(type='text',text=raw['content'][0]['text'])],
                                    isError=False)

def build_app(verifier):
    if sys.platform!='linux' or importlib.metadata.version('ctxvyr')!=VERSION or importlib.metadata.version('mcp')!=SDK:
        raise RuntimeError('exact Linux qualification environment required')
    server=Server('CTXVYR-synthetic',version='remote-r2')
    limit=asyncio.Semaphore(2)
    active=set()
    @server.list_tools()
    async def tools():
        return [types.Tool(name=n,description=d,inputSchema={
            'type':'object','additionalProperties':False,
            'properties':{'keys':{'type':'array','minItems':1,'maxItems':32,
                                   'items':{'type':'string','minLength':1,'maxLength':128}}} if n=='lookup' else {},
            'required':['keys'] if n=='lookup' else []},
            annotations=types.ToolAnnotations(readOnlyHint=True,destructiveHint=False,openWorldHint=False))
            for n,d in DESCRIPTIONS.items()]
    @server.call_tool()
    async def call(name,args):
        try:
            validate(name,args)
            subject=auth.principal.get()
            if subject not in FIXTURES or limit.locked():
                raise ValueError('read admission refused')
            await limit.acquire()
            try:
                task=asyncio.create_task(asyncio.to_thread(invoke,name,args,False,subject))
            except BaseException:
                limit.release()
                raise
            active.add(task)
            def finished(done):
                active.discard(done)
                limit.release()
                if not done.cancelled(): done.exception()
            task.add_done_callback(finished)
            return await asyncio.shield(task)
        except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError):
            return types.CallToolResult(content=[types.TextContent(type='text',text='Synthetic read refused.')],isError=True)
    manager=StreamableHTTPSessionManager(app=server,stateless=True,json_response=True,
        max_request_body_size=16384,security_settings=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,allowed_hosts=['127.0.0.1:*'],
            allowed_origins=['http://127.0.0.1:*']))
    @asynccontextmanager
    async def lifespan(app):
        async with manager.run():
            yield
    return Starlette(routes=[Mount('/mcp',app=auth.Gate(manager.handle_request,verifier))],lifespan=lifespan)

if __name__=='__main__':
    uvicorn.run(build_app(auth.Verifier.from_file(Path(sys.argv[1]))),host='127.0.0.1',port=8765,limit_concurrency=16,access_log=False)
