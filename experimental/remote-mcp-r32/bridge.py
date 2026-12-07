"""R8 authenticated loopback/staging MCP bridge; not a production deployment."""
import contextvars
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.routing import Mount, Route
from starlette.responses import JSONResponse
from external_oauth import Gate, metadata_response
from catalog import Refused, Conflict
from journal_catalog import JournalCatalog
from admission import Admission, Busy
from edge import Edge, Window
from tool_contract import DESCRIPTIONS, definitions, output_schema
from jsonschema import Draft202012Validator
from cryptography.exceptions import InvalidTag

VERSION="0.1.0a6.post1"
SDK="1.30.0"
principal=contextvars.ContextVar("r8_principal",default=None)
volatile=contextvars.ContextVar("volatile",default=False)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def validate(name,args):
    if name not in DESCRIPTIONS or type(args) is not dict:
        raise ValueError('unsupported tool')
    if name=='list_projects':
        if args:raise ValueError('unexpected arguments')
        return
    if set(args)!=({'project','keys'} if name=='lookup' else {'project','budget_bytes'} if name in ('build_context','resume_project') else {'project','keys','candidate_json'} if name=='verify_answer' else {'project','keys','costs','budget'} if name=='plan_resources' else {'project','manifest_json'} if name=='propose_ingest' else {'project'}):
        raise ValueError('invalid arguments')
    if type(args['project']) is not str or not 1<=len(args['project'])<=32:
        raise ValueError('invalid project')
    if name=='propose_ingest':
        raw=args['manifest_json']
        if type(raw) is not str or not 1<=len(raw.encode('utf-8'))<=8192:raise ValueError('invalid manifest')
    if name=='plan_resources':
        from resource_plan import prepare
        prepare(args)
    if name in ('build_context','resume_project'):
        budget=args['budget_bytes']
        if type(budget) is not int or not 1<=budget<=16384:raise ValueError('invalid context budget')
    if name in ('lookup','verify_answer'):
        keys=args['keys']
        if type(keys) is not list or not 1<=len(keys)<=32 or any(
            type(k) is not str or not 1<=len(k)<=128 or not k.strip() for k in keys):
            raise ValueError('invalid keys')
    if name=='verify_answer':
        candidate=args['candidate_json']
        if len(keys)>16 or len(set(keys))!=len(keys) or type(candidate) is not str or not 1<=len(candidate.encode('utf-8'))<=8192:
            raise ValueError('invalid candidate or scope')

def structured(name,value):
    if not Draft202012Validator(output_schema(name)).is_valid(value):
        raise ValueError("original engine output contract refused")
    text=json.dumps(value,ensure_ascii=True,allow_nan=False,separators=(",",":"))
    return types.CallToolResult(content=[types.TextContent(type="text",text=text)],structuredContent=value,isError=False)

def invoke(name,args,store,subject,sandbox_price=None):
    # Vault sessions keep decrypted files available only for the duration of a read.
    from vault import Vault
    if isinstance(store,Vault):
        marker=volatile.set(True)
        try:
            with store.session() as catalog:
                if sandbox_price is not None:
                    from entitlement import require
                    require(catalog,subject,sandbox_price)
                result=invoke(name,args,catalog,subject)
                if sandbox_price is not None:require(catalog,subject,sandbox_price)
                return result
        finally:
            volatile.reset(marker)
    validate(name,args)
    if name=='list_projects':
        value={'projects':[row['slug'] for row in store.list(subject)],'action_authorized':False}
        return structured(name,value)
    if name=='verify_answer':
        from answer_gate import compare
        # One vault session, fresh authorized original lookup; no returned source values.
        original=invoke('lookup',{'project':args['project'],'keys':args['keys']},store,subject)
        if original.isError or original.structuredContent is None:
            raise ValueError('original lookup refused')
        report=original.structuredContent
        project,_,_=store.select(subject,args['project'])
        accepted=compare(report,project,args['keys'],args['candidate_json'])
        return structured(name,{'project':project,'action_authorized':False,'accepted':accepted,'as_of':report['as_of'],'cursor':report['cursor'],'checked_keys':len(args['keys'])})
    project,journal,db=store.select(subject,args['project'])
    args={k:v for k,v in args.items() if k!='project'}
    if name=='propose_ingest':
        if not volatile.get() or not isinstance(store,JournalCatalog):raise ValueError('volatile vault required')
        from proposal_worker import MAX_OUTPUT
        raw=args['manifest_json'].encode('utf-8')
        before=sha(db)
        at=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        worker=Path(__file__).resolve().with_name('proposal_worker.py')
        result=subprocess.run([sys.executable,'-I',str(worker),str(journal),str(db),project,at],input=raw,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=8,check=True,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
        if sha(db)!=before or not 1<=len(result.stdout)<=MAX_OUTPUT:
            raise ValueError('journal changed or proposal exceeded cap')
        report=json.loads(result.stdout)
        if report['project']!=project or report['validated_at']!=at or report['manifest_json']!=args['manifest_json'] or report['proposal_sha256']!=hashlib.sha256(raw).hexdigest():
            raise ValueError('unexpected proposal report')
        return structured(name,report)
    if name=='plan_resources':
        from resource_plan import calculate
        # The project is owner-checked; this pure planner does not read values or call models.
        return structured(name,dict(calculate(args),project=project,action_authorized=False,cost_basis='caller_supplied_unverified',execution_performed=False))
    if name=='resume_project':
        from unified_worker import MAX_OUTPUT
        budget=args['budget_bytes']
        before=sha(db)
        at=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        worker=Path(__file__).resolve().with_name('unified_worker.py')
        result=subprocess.run([sys.executable,'-I',str(worker),str(journal),project,at,str(budget)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=8,check=True,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
        if sha(db)!=before or not 1<=len(result.stdout)<=MAX_OUTPUT:
            raise ValueError('journal changed or report exceeds cap')
        report=json.loads(result.stdout)
        if report['project']!=project or report['as_of']!=at or report['context']['budget_bytes']!=budget:
            raise ValueError('unexpected unified report')
        return structured(name,report)
    if name=='project_progress':
        from progress_worker import MAX_OUTPUT
        before=sha(db)
        at=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        worker=Path(__file__).resolve().with_name('progress_worker.py')
        result=subprocess.run([sys.executable,'-I',str(worker),str(journal),project,at],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=8,check=True,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
        if sha(db)!=before or not 1<=len(result.stdout)<=MAX_OUTPUT:
            raise ValueError('journal changed or report exceeds budget')
        report=json.loads(result.stdout)
        if set(report)!={'schema','project','checkpoint','cursor','as_of','critical_ids','tasks'} or report['schema']!='aco-progress-v1' or report['project']!=project or report['as_of']!=at:
            raise ValueError('unexpected original progress report')
        return structured(name,dict(report,action_authorized=False))
    if name=='diagnose_loops':
        from loop_worker import LIMITS,MAX_OUTPUT
        before=sha(db)
        at=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        worker=Path(__file__).resolve().with_name('loop_worker.py')
        result=subprocess.run([sys.executable,'-I',str(worker),str(journal),project,at],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=8,check=True,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
        if sha(db)!=before or not 1<=len(result.stdout)<=MAX_OUTPUT:
            raise ValueError('journal changed or loop diagnostic exceeded output budget')
        report=json.loads(result.stdout)
        if report.get('schema')!='aco-anti-loop-v1' or report.get('project')!=project or report.get('as_of')!=at or report.get('limits')!=LIMITS:
            raise ValueError('unexpected original loop report')
        return structured(name,report)
    if name=='build_context':
        budget=args['budget_bytes']
        before=sha(db)
        at=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        worker=Path(__file__).resolve().with_name('context_worker.py')
        result=subprocess.run([sys.executable,'-I',str(worker),str(journal),project,at,str(budget)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=8,check=True,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
        if sha(db)!=before or not 1<=len(result.stdout)<=budget:
            raise ValueError('journal changed or context budget exceeded')
        payload=result.stdout.decode('ascii')
        context=json.loads(payload)
        if set(context)!={'schema','project','checkpoint','cursor','as_of','entries','omitted_count','unsupported_count'} or context['schema']!='aco-context-v1' or context['project']!=project or context['as_of']!=at or type(context['entries']) is not list:
            raise ValueError('invalid original context envelope')
        return structured(name,{'project':project,'action_authorized':False,'budget_bytes':budget,'payload_bytes':len(result.stdout),'context_json':payload})
    with tempfile.TemporaryDirectory(prefix='ctxvyr-remote-session-',dir=journal.parent.parent if isinstance(store,JournalCatalog) and volatile.get() else None) as tmp:
        root=Path(tmp).resolve()
        config=root/'session.json'
        config.write_text(json.dumps(dict(schema='aco-local-v1',root=str(journal),
             project=project,source_epoch='ctxvyr-epoch-1',as_of=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ'))),encoding='utf-8')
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
        return structured(name,value)


def build_app(verifier, store, approved_clients, *, loopback=False, https_edge=False, global_limit=120, account_limit=30,sandbox_price=None):
    if sandbox_price is not None:
        from anchored_vault import AnchoredVault
        from billing import ident
        ident(sandbox_price,"price_")
        if not isinstance(store,AnchoredVault) or not https_edge or loopback:raise ValueError("sandbox gate requires anchored HTTPS staging")
    if sys.platform!="linux" or importlib.metadata.version("ctxvyr")!=VERSION or importlib.metadata.version("mcp")!=SDK:
        raise RuntimeError("exact Linux qualification environment required")
    clients=frozenset(approved_clients)
    if not clients or any(type(c) is not str or not c.strip() for c in clients):
        raise ValueError("explicit client allowlist required")
    host=urlsplit(verifier.settings.resource).hostname
    allowed=["127.0.0.1:*"] if loopback else [host,host+":443"]
    origins=["http://127.0.0.1:*"] if loopback else ["https://"+host]
    server=Server("CTXVYR",version="remote-r31")
    admission=Admission(1)
    accounts=Window(account_limit,capacity=1000)
    @server.list_tools()
    async def tools():
        return definitions()
    @server.call_tool()
    async def call(name,args):
        try:
            validate(name,args)
            identity=principal.get()
            if identity is None or identity.client_id not in clients:
                raise ValueError("read admission refused")
            if name=="propose_ingest" and "ctxvyr:propose" not in identity.scopes:
                raise ValueError("proposal scope required")
            return await admission.run(invoke,name,args,store,identity.account,sandbox_price)
        except (Refused,Conflict,ValueError,KeyError,TypeError,OSError,sqlite3.Error,subprocess.SubprocessError,InvalidTag):
            return types.CallToolResult(content=[types.TextContent(type="text",text="Project read refused.")],isError=True)
    manager=StreamableHTTPSessionManager(app=server,stateless=True,json_response=True,
        max_request_body_size=16384,security_settings=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,allowed_hosts=allowed,allowed_origins=origins))
    async def admitted(scope,receive,send):
        identity=scope["state"]["ctxvyr_identity"]
        if identity.client_id not in clients:
            return await JSONResponse({"error":"client_not_admitted"},status_code=403)(scope,receive,send)
        if not accounts.allow(identity.account):
            return await JSONResponse({"error":"rate_limited"},status_code=429,headers={"Retry-After":"60"})(scope,receive,send)
        # Keep expensive vault admission off the event loop and bound worker count.
        try: await admission.run(store.list,identity.account)
        except (Busy,BlockingIOError):
            return await JSONResponse({"error":"busy"},status_code=503,headers={"Retry-After":"1"})(scope,receive,send)
        except (Refused,ValueError,OSError,sqlite3.Error,InvalidTag):
            return await JSONResponse({"error":"account_unavailable"},status_code=403)(scope,receive,send)
        context=principal.set(identity)
        try: await manager.handle_request(scope,receive,send)
        finally: principal.reset(context)
    async def metadata(request):
        return metadata_response(verifier.settings)
    @asynccontextmanager
    async def lifespan(app):
        try:
            async with manager.run(): yield
        finally: await admission.close()
    app=Starlette(routes=[Route("/.well-known/oauth-protected-resource/mcp/",metadata),
         Route("/.well-known/oauth-protected-resource",metadata),
         Mount("/mcp",app=Gate(admitted,verifier))],lifespan=lifespan)
    if https_edge:
        if loopback: raise ValueError('HTTPS edge uses the configured resource host')
        return Edge(app,host,global_limit=global_limit)
    return app
