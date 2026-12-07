import asyncio
import sqlite3
import hashlib
from store import provision
import base64
import hashlib
import json
import secrets
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.parse import urlparse,parse_qs
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
import oauth_fixture as a

class OAuthHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup)
        cls.secret=secrets.token_urlsafe(32)
        path=Path(cls.tmp.name)/'secret';path.write_text(cls.secret,encoding='ascii');path.chmod(0o600)
        cls.secret_path=path
        cls.root=Path(cls.tmp.name)/'storage'
        provision(cls.root)
        cls.addClassCleanup(cls.stop)
        cls.start()
    @classmethod
    def start(cls):
        cls.p=subprocess.Popen([sys.executable,'-B','bridge.py',str(cls.secret_path),str(cls.root)])
        cls.http=httpx.Client(base_url=a.ISSUER,trust_env=False,follow_redirects=False,timeout=5)
        cls.addClassCleanup(cls.http.close)
        for _ in range(100):
            if cls.p.poll() is not None:raise RuntimeError('server exited')
            try:cls.http.get('mcp/');return
            except httpx.RequestError:time.sleep(.1)
        raise RuntimeError('server not ready')
    @classmethod
    def stop(cls):
        if cls.p.poll() is not None:return
        cls.p.terminate()
        try:cls.p.wait(timeout=10)
        except subprocess.TimeoutExpired:cls.p.kill();cls.p.wait()
    def begin(self,**changes):
        verifier=secrets.token_urlsafe(48);state=secrets.token_urlsafe(24)
        params=dict(client_id=a.CLIENT,redirect_uri=a.CALLBACK,response_type='code',scope=a.SCOPE,
            resource=a.RESOURCE,state=state,code_challenge_method='S256',
            code_challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('='))
        params.update(changes)
        return self.http.get('authorize',params=params),verifier,state
    def allow(self,subject='alice',decision='allow'):
        r,v,state=self.begin()
        self.assertEqual(r.status_code,302)
        url=urlparse(r.headers['location']);self.assertEqual(url.path,'/fixture-consent')
        ticket=parse_qs(url.query)['ticket'][0]
        r=self.http.post('fixture-consent',headers={'x-fixture-consent':self.secret},
                         data=dict(ticket=ticket,subject=subject,decision=decision))
        self.assertEqual(r.status_code,302)
        q=parse_qs(urlparse(r.headers['location']).query)
        self.assertEqual(q['state'],[state])
        return q,v,ticket
    def exchange(self,code,verifier,**changes):
        data=dict(grant_type='authorization_code',client_id=a.CLIENT,client_secret=self.secret,code=code,
            redirect_uri=a.CALLBACK,resource=a.RESOURCE,code_verifier=verifier)
        data.update(changes)
        return self.http.post('token',data=data)
    def issue(self,subject='alice'):
        q,v,_=self.allow(subject)
        r=self.exchange(q['code'][0],v);self.assertEqual(r.status_code,200,r.text)
        return r.json()
    def probe(self,token=None):
        h={'Accept':'application/json, text/event-stream'}
        if token:h['Authorization']='Bearer '+token
        return self.http.post('mcp/',headers=h,json=dict(jsonrpc='2.0',id=1,method='initialize',
            params=dict(protocolVersion='2025-11-25',capabilities={},clientInfo=dict(name='fixture',version='1'))))
    def read(self,subject,checks):
        access=self.issue(subject)['access_token']
        async def run():
            async with httpx.AsyncClient(headers={'Authorization':'Bearer '+access},trust_env=False) as client:
                async with streamable_http_client(a.RESOURCE,http_client=client) as (r,w,_):
                    async with ClientSession(r,w) as s:
                        await s.initialize()
                        self.assertEqual({t.name for t in (await s.list_tools()).tools},{'list_projects','describe','lookup','audit','inspect'})
                        results=[]
                        for name,args,expected in checks:
                            result=await s.call_tool(name,args)
                            if expected is None:self.assertTrue(result.isError,(name,args,result));continue
                            self.assertFalse(result.isError,(name,args,result))
                            value=json.loads(result.content[0].text)
                            self.assertIs(value['action_authorized'],False)
                            if name=='lookup':self.assertEqual(value['entries'][0]['value'],expected)
                            elif name=='list_projects':self.assertEqual(value['projects'],expected)
                            else:self.assertIn('project',value)
                            results.append(value)
                        return results
        return asyncio.run(run())
    def hashes(self):
        return {str(p.relative_to(self.root)):hashlib.sha256(p.read_bytes()).hexdigest()
                for p in self.root.rglob('*.sqlite3')}
    def test_01_persistent_and_isolated(self):
        before=self.hashes()
        self.read('alice',[('list_projects',{},['research','work']),('lookup',{'project':'work','keys':['region']},'Quebec'),
            ('lookup',{'project':'research','keys':['region']},'Paris'),
            ('describe',{'project':'work'},True),('audit',{'project':'work'},True),('inspect',{'project':'work'},True)])
        self.read('bob',[('list_projects',{},['work']),('lookup',{'project':'work','keys':['region']},'Tokyo'),
            ('lookup',{'project':'research','keys':['region']},None),('lookup',{'project':'../work','keys':['region']},None),
            ('lookup',{'project':'work','keys':['region'],'subject':'alice'},None),('write',{},None)])
        self.assertEqual(self.hashes(),before)
        print('PERSISTENT_ISOLATED_READS 3 projects',flush=True)
    def test_02_restart(self):
        before=self.hashes()
        old=self.issue('alice')['access_token']
        pid=self.p.pid
        self.stop();type(self).start()
        self.assertNotEqual(self.p.pid,pid)
        self.assertEqual(self.probe(old).status_code,401)
        self.read('alice',[('lookup',{'project':'research','keys':['region']},'Paris')])
        self.read('bob',[('lookup',{'project':'work','keys':['region']},'Tokyo')])
        self.assertEqual(self.hashes(),before)
        print('RESTART_PERSISTENCE_OK',flush=True)
    def test_03_live_acl_revocation(self):
        access=self.issue('alice')['access_token']
        async def run():
            async with httpx.AsyncClient(headers={'Authorization':'Bearer '+access},trust_env=False) as client:
                async with streamable_http_client(a.RESOURCE,http_client=client) as (r,w,_):
                    async with ClientSession(r,w) as s:
                        await s.initialize()
                        self.assertFalse((await s.call_tool('lookup',{'project':'research','keys':['region']})).isError)
                        with sqlite3.connect(self.root/'catalog.sqlite3') as db:
                            db.execute("UPDATE projects SET enabled=0 WHERE subject='alice' AND slug='research'")
                        self.assertTrue((await s.call_tool('lookup',{'project':'research','keys':['region']})).isError)
                        result=await s.call_tool('list_projects',{})
                        self.assertEqual(json.loads(result.content[0].text)['projects'],['work'])
        asyncio.run(run())
        print('LIVE_ACL_REVOCATION_OK',flush=True)
    def test_04_storage_refusal(self):
        from store import Store
        with sqlite3.connect(self.root/'catalog.sqlite3') as db:
            ident=db.execute("SELECT journal_id FROM projects WHERE subject='bob' AND slug='work'").fetchone()[0]
        p=self.root/ident
        p.chmod(0o755)
        try:self.read('bob',[('lookup',{'project':'work','keys':['region']},None)])
        finally:p.chmod(0o700)
        print('UNSAFE_STORAGE_REFUSED',flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
