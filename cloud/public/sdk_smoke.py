"""Exercise public V2 with the installed official Python MCP SDK.

Uses fixed fictional data, a truthful application User-Agent, no model calls,
and no retries. Requires mcp and httpx (validated with mcp 1.29.0).
"""
import argparse
import datetime
import importlib.metadata
import json
from pathlib import Path
import sys
import anyio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from mcp.shared.exceptions import McpError

URL='https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2/mcp'
UA='CTXVYR-SDK-Smoke/1.0 (+https://github.com/mmxb88/CTXVYR-public)'

def require(condition,message):
    if not condition: raise RuntimeError(message)

async def run(report):
    async with streamablehttp_client(URL, headers={'User-Agent':UA}, timeout=25, sse_read_timeout=25) as (read,write,_):
        async with ClientSession(read,write) as session:
            result=await session.initialize()
            report['protocol_version']=result.protocolVersion
            report['checks'].append('SDK initialization')
            tools=(await session.list_tools()).tools
            names={'build_project_context','compare_project_claims','review_project_tasks','detect_action_loops','audit_project_state'}
            require({t.name for t in tools}==names and len(tools)==5,'Unexpected SDK catalog')
            report['checks'].append('SDK five-tool catalog')
            snapshot={'project':'SDK Fixture','objective':'Review','tasks':[{'id':'build','status':'pending','depends_on':[]}],
                'attempts':[{'task':'build','action':'review'}],
                'claims':[{'scope':'release','subject':'Fixture','predicate':'color','value':'blue','source':'caller'}]}
            inputs={'build_project_context':{'project':'SDK Fixture','objective':'Review','constraints':['No paid action'],
                'notes':[],'model':'custom','usd_per_million':1,'max_tokens':1000,'max_usd':1}}
            for name,keys in [('compare_project_claims',['project','claims']),('review_project_tasks',['project','objective','tasks']),
                    ('detect_action_loops',['project','objective','tasks','attempts']),('audit_project_state',list(snapshot))]:
                inputs[name]={k:snapshot[k] for k in keys}
            for name,args in inputs.items():
                result=await session.call_tool(name,args)
                require(not result.isError and isinstance(result.structuredContent,dict),'SDK tool failed: '+name)
                data=result.structuredContent
                require(json.loads(result.content[0].text)==data,'Text/structured mismatch')
                if name=='build_project_context':
                    require('No paid action' in data['prompt'] and data['input_tokens']<=1000,'Budget mismatch')
                else:
                    require(data['action_authorized'] is False and data['evidence_verified'] is False and data['snapshot_only'] is True,'Scope mismatch')
                if name!='build_project_context':
                    summary=data['summary']
                    require(summary['scope']=='caller_snapshot' and summary['action_authorized'] is False and summary['evidence_verified'] is False,'Summary scope mismatch')
                    require(len(summary['review_items'])<=8 and summary['omitted_review_items']>=0,'Summary bounds mismatch')
                    for item in summary['review_items']:
                        target=data
                        for key in item['path'].lstrip('/').split('/'):
                            target=target[int(key)] if isinstance(target,list) else target[key]
                        require(isinstance(target,dict),'Summary pointer mismatch')
                report['checks'].append('SDK '+name)
                print('PASS SDK',name,flush=True)
            bad={'project':'SDK Fixture','objective':'Review','tasks':[
                {'id':'a','status':'pending','depends_on':[]},{'id':'a','status':'pending','depends_on':[]}]}
            try:
                await session.call_tool('review_project_tasks',bad)
            except McpError as exc:
                require(exc.error.code==-32602 and exc.error.data=={'tool':'review_project_tasks','path':'/tasks/1/id','reason':'duplicate_task_id'},'SDK lost corrective feedback')
            else:
                raise RuntimeError('SDK accepted duplicate task IDs')
            report['checks'].append('SDK receives precise field error')
            try:
                await session.call_tool('build_project_context',{**inputs['build_project_context'],'max_tokens':0})
            except McpError as exc:
                require(exc.error.code==-32602 and exc.error.data=={'tool':'build_project_context','path':'/max_tokens','reason':'out_of_range'},'SDK lost planner field feedback')
            else:
                raise RuntimeError('SDK accepted invalid token ceiling')
            report['checks'].append('SDK receives planner budget field error')
            bad['tasks']=[{'id':'a','status':'complete','depends_on':[]}]
            result=await session.call_tool('review_project_tasks',bad)
            require(result.isError and result.structuredContent['error']=='completion_evidence_required','SDK lost semantic refusal')
            report['checks'].append('SDK receives completion refusal')

async def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    report={'started_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'endpoint':URL,'user_agent':UA,
        'mcp_version':importlib.metadata.version('mcp'),'httpx_version':importlib.metadata.version('httpx'),
        'checks':[],'retries':0,'data':'fictional'}
    try:
        await run(report)
        report['status']='passed'
    except Exception as exc:
        def details(error):
            children=getattr(error,'exceptions',None)
            return [item for child in children for item in details(child)] if children else [str(error)]
        report.update(status='failed',error=str(exc),error_details=details(exc))
    report.update(passed=len(report['checks']),finished_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))
    return 0 if report['status']=='passed' else 1

if __name__=='__main__':
    sys.exit(anyio.run(main))
