"""Bounded public MCP checks with fictional data; no retries or paid calls.

Use a descriptive application User-Agent as documented by Cloudflare for
workers.dev. This client does not impersonate a browser or disable protections.
"""
import argparse
import datetime
import json
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request

BASE = 'https://ctxvyr-mcp.maherdaoudbricki.workers.dev'
SITE = 'https://ctxvyr-engine.maherdaoudbricki.workers.dev'
USER_AGENT = 'CTXVYR-Public-Smoke/1.0 (+https://github.com/mmxb88/CTXVYR-public)'
VERSION = '2025-11-25'

class Failure(Exception):
    pass

def require(condition, message):
    if not condition:
        raise Failure(message)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class Smoke:
    def __init__(self):
        self.opener = urllib.request.build_opener(NoRedirect)
        self.checks = []
        self.requests = []
        self.next_id = 0
        self.label = 'start'

    def http(self, path, message=None, method='POST', site=False):
        headers = {'User-Agent': USER_AGENT, 'Accept': 'application/json, text/event-stream',
                   'Content-Type': 'application/json', 'MCP-Protocol-Version': VERSION}
        req = urllib.request.Request((SITE if site else BASE) + path,
            data=json.dumps(message).encode() if message is not None else None,
            headers=headers, method=method)
        start = time.monotonic()
        try:
            response = self.opener.open(req, timeout=25)
        except urllib.error.HTTPError as exc:
            response = exc
        with response:
            body = response.read(262145)
            require(len(body) <= 262144, 'Response exceeded 256 KiB')
            self.requests.append({'path': path, 'method': method, 'http_status': response.status,
                'elapsed_ms': round((time.monotonic()-start)*1000), 'cf_ray': response.headers.get('cf-ray')})
            return response.status, response.headers, body

    def rpc(self, path, method, params=None):
        self.next_id += 1
        message = {'jsonrpc': '2.0', 'id': self.next_id, 'method': method}
        if params is not None:
            message['params'] = params
        status, headers, body = self.http(path, message)
        if status != 200:
            # Fixed public fixtures only. Do not retain arbitrary error pages.
            code = ' / Cloudflare 1010' if b'1010' in body else ''
            raise Failure(f'{path}: HTTP {status}{code}; stopped without retry')
        require(headers.get_content_type() == 'application/json', 'Expected JSON content type')
        value = json.loads(body)
        require(value.get('jsonrpc') == '2.0' and value.get('id') == self.next_id, 'RPC ID mismatch')
        return value

    def passed(self, label):
        self.checks.append(label)
        print('PASS', label, flush=True)

    def run(self):
        for path in ['/mcp', '/mcp/', '/v2/mcp', '/v2/mcp/']:
            self.label = 'initialize ' + path
            result = self.rpc(path, 'initialize', {'protocolVersion': VERSION, 'capabilities': {},
                'clientInfo': {'name': 'CTXVYR-Public-Smoke', 'version': '1.0'}})['result']
            require(result['protocolVersion'] == VERSION and 'tools' in result['capabilities'], 'Initialization mismatch')
            status, _, body = self.http(path, {'jsonrpc': '2.0', 'method': 'notifications/initialized'})
            require(status == 202 and not body, 'Notification must return empty 202')
            self.passed(self.label)
            self.label = 'catalog ' + path
            tools = self.rpc(path, 'tools/list')['result']['tools']
            expected = {'build_project_context'}
            if path.startswith('/v2/'):
                expected |= {'compare_project_claims','review_project_tasks','detect_action_loops','audit_project_state'}
            require({t['name'] for t in tools} == expected and len(tools) == len(expected), 'Catalog mismatch')
            self.passed(self.label)
            self.label = 'GET 405 ' + path
            status, headers, _ = self.http(path, method='GET')
            require(status == 405 and headers.get('Allow') == 'POST', 'Missing 405 or Allow')
            self.passed(self.label)
            self.label = 'field error ' + path
            if path.startswith('/v2/'):
                name, field, reason = 'review_project_tasks', '/tasks/1/id', 'duplicate_task_id'
                args = {'project':'Fixture','objective':'Review','tasks':[
                    {'id':'a','status':'pending','depends_on':[]}, {'id':'a','status':'pending','depends_on':[]}]}
            else:
                name, field, reason = 'build_project_context', '/budget_bytes', 'out_of_range'
                args = {'project':'Fixture','objective':'Review','constraints':[],'notes':[],'budget_bytes':255}
            error = self.rpc(path, 'tools/call', {'name': name, 'arguments': args})['error']
            require(error['code'] == -32602 and error['data'] == {'tool':name,'path':field,'reason':reason}, 'Field diagnostic mismatch')
            self.passed(self.label)
        self.label = 'live context budget'
        args = {'project':'Fixture','objective':'Review','constraints':['No paid action'],
                'notes':['Caller-supplied test'],'model':'custom','usd_per_million':1,'max_tokens':1000,'max_usd':1}
        result = self.rpc('/v2/mcp','tools/call',{'name':'build_project_context','arguments':args})['result']
        data = result['structuredContent']
        require(not result['isError'] and 'No paid action' in data['prompt'] and data['input_tokens'] <= 1000, 'Context budget mismatch')
        self.passed(self.label)
        snapshot = {'project':'Fixture','objective':'Review','tasks':[{'id':'build','status':'pending','depends_on':[]}],
            'attempts':[{'task':'build','action':'review'}],
            'claims':[{'scope':'release','subject':'Fixture','predicate':'color','value':'blue','source':'caller'}]}
        for name, keys in [('compare_project_claims',['project','claims']),('review_project_tasks',['project','objective','tasks']),
                ('detect_action_loops',['project','objective','tasks','attempts']),('audit_project_state',list(snapshot))]:
            self.label = 'live ' + name
            result = self.rpc('/v2/mcp','tools/call',{'name':name,'arguments':{k:snapshot[k] for k in keys}})['result']
            data = result['structuredContent']
            require(not result['isError'] and data['action_authorized'] is False and data['evidence_verified'] is False
                    and data['snapshot_only'] is True, 'Diagnostic scope mismatch')
            self.passed(self.label)
        self.label = 'completion without proof refused'
        result = self.rpc('/v2/mcp','tools/call',{'name':'review_project_tasks','arguments':{
            'project':'Fixture','objective':'Review','tasks':[{'id':'build','status':'complete','depends_on':[]}]}})['result']
        require(result['isError'] and result['structuredContent']['error'] == 'completion_evidence_required', 'Unproven completion accepted')
        self.passed(self.label)
        for path in ['/', '/en/']:
            self.label = 'website ' + path
            status, _, body = self.http(path, method='GET', site=True)
            require(status == 200 and b'/v2/mcp</code>' in body and b'site.js?v=20261230-mcp1' in body, 'Website connection or assets mismatch')
            self.passed(self.label)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Optional JSON evidence file')
    args = parser.parse_args()
    smoke = Smoke()
    report = {'started_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'endpoint':BASE,'user_agent':USER_AGENT,'data':'fictional','retries':0}
    try:
        smoke.run()
        report['status'] = 'passed'
    except Exception as exc:
        report.update(status='failed', failed_check=smoke.label, error=str(exc))
    report.update(passed=len(smoke.checks), checks=smoke.checks, requests=smoke.requests,
                  finished_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('checks','requests')},ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1

if __name__ == '__main__':
    sys.exit(main())
