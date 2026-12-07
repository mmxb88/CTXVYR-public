"""Actual HTTP transport against original engine, synthetic only."""
import asyncio
import json
import subprocess
import sys
import time
import unittest
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from bridge import invoke

URL='http://127.0.0.1:8765/mcp/'
class HTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p=subprocess.Popen([sys.executable,'-B','bridge.py'])
        cls.addClassCleanup(cls.stop)
        for _ in range(100):
            if cls.p.poll() is not None: raise RuntimeError('server exited')
            try:
                httpx.get(URL,timeout=.2,trust_env=False)
                return
            except httpx.RequestError:time.sleep(.1)
        raise RuntimeError('server did not start')
    @classmethod
    def stop(cls):
        cls.p.terminate()
        try:cls.p.wait(timeout=10)
        except subprocess.TimeoutExpired:cls.p.kill();cls.p.wait()
    def test_client_and_tools(self):
        async def check():
            async with streamablehttp_client(URL) as (read,write,_):
                async with ClientSession(read,write) as session:
                    init=await session.initialize()
                    print('MCP_PROTOCOL',init.protocolVersion,flush=True)
                    listed=await session.list_tools()
                    self.assertEqual({t.name for t in listed.tools},{'describe','lookup','audit','inspect'})
                    for tool in listed.tools:
                        self.assertTrue(tool.annotations.readOnlyHint)
                        self.assertFalse(tool.annotations.destructiveHint)
                    for name in ('describe','lookup','audit','inspect'):
                        result=await session.call_tool(name,{'keys':['region','missing']} if name=='lookup' else {})
                        self.assertFalse(result.isError,(name,result))
                        value=json.loads(result.content[0].text)
                        self.assertEqual(value['project'],'ctxvyr-remote-synthetic')
                        self.assertIs(value['action_authorized'],False)
                        if name=='lookup':
                            self.assertEqual({x['key']:x['status'] for x in value['statuses']},{'region':'available','missing':'missing'})
                            self.assertEqual(value['entries'][0]['value'],'Quebec')
                        print('REAL_HTTP_TOOL',name,flush=True)
                    for name,args in [('write',{}),('lookup',{'keys':[]}),('lookup',{'keys':['region'],'root':'/tmp'}),('describe',{'project':'other'})]:
                        result=await session.call_tool(name,args)
                        self.assertTrue(result.isError,(name,result))
                    print('HTTP_REFUSALS 4',flush=True)
        asyncio.run(check())
    def test_expired_critical_original(self):
        self.assertTrue(invoke('inspect',{},expired=True).isError)
    def test_bad_host(self):
        r=httpx.post(URL,headers={'Host':'untrusted.example','Accept':'application/json, text/event-stream'},
                     json={'jsonrpc':'2.0','id':1,'method':'tools/list'},trust_env=False)
        self.assertGreaterEqual(r.status_code,400)
    def test_body_limit(self):
        r=httpx.post(URL,headers={'Accept':'application/json, text/event-stream','Content-Type':'application/json'},
                     content=b'x'*20000,trust_env=False)
        self.assertEqual(r.status_code,413)
if __name__=='__main__':unittest.main(verbosity=2)
