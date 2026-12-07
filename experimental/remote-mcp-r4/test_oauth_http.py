import asyncio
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
        cls.p=subprocess.Popen([sys.executable,'-B','bridge.py',str(path)])
        cls.addClassCleanup(cls.stop)
        cls.http=httpx.Client(base_url=a.ISSUER,trust_env=False,follow_redirects=False,timeout=5)
        cls.addClassCleanup(cls.http.close)
        for _ in range(100):
            if cls.p.poll() is not None:raise RuntimeError('server exited')
            try:cls.http.get('mcp/');return
            except httpx.RequestError:time.sleep(.1)
        raise RuntimeError('server not ready')
    @classmethod
    def stop(cls):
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
    def test_discovery(self):
        r=self.probe();self.assertEqual(r.status_code,401)
        self.assertIn(a.METADATA,r.headers['www-authenticate'])
        m=self.http.get(a.METADATA).json()
        self.assertEqual(m['resource'],a.RESOURCE);self.assertEqual(m['authorization_servers'],[a.ISSUER])
        d=self.http.get('.well-known/oauth-authorization-server').json()
        self.assertEqual(d['issuer'],a.ISSUER);self.assertEqual(d['code_challenge_methods_supported'],['S256'])
        self.assertEqual(d['token_endpoint'],a.ISSUER+'token')
    def test_wrong_redirect(self):
        r,_,_=self.begin(redirect_uri='https://other.invalid/callback')
        self.assertEqual(r.status_code,400)
    def test_wrong_resource(self):
        r,_,_=self.begin(resource='https://other.invalid/mcp')
        self.assertEqual(r.status_code,302);self.assertIn('error=',r.headers['location'])
    def test_pkce_and_replay(self):
        q,v,_=self.allow();code=q['code'][0]
        self.assertEqual(self.exchange(code,secrets.token_urlsafe(48)).status_code,400)
        self.assertEqual(self.exchange(code,v,resource='https://other.invalid').status_code,400)
        self.assertEqual(self.exchange(code,v,redirect_uri='https://other.invalid').status_code,400)
        self.assertEqual(self.exchange(code,v,client_secret='wrong').status_code,401)
        self.assertEqual(self.exchange(code,v).status_code,200)
        self.assertEqual(self.exchange(code,v).status_code,400)
    def test_consent_denied_and_replay(self):
        q,_,ticket=self.allow(decision='deny');self.assertEqual(q['error'],['access_denied'])
        self.assertNotIn('code',q)
        r=self.http.post('fixture-consent',headers={'x-fixture-consent':self.secret},
             data=dict(ticket=ticket,subject='alice',decision='allow'))
        self.assertEqual(r.status_code,400)
    def test_consent_requires_capability(self):
        r,_,_=self.begin()
        ticket=parse_qs(urlparse(r.headers['location']).query)['ticket'][0]
        r=self.http.post('fixture-consent',data=dict(ticket=ticket,subject='alice',decision='allow'))
        self.assertEqual(r.status_code,403)
    def test_refresh_rotation_and_revocation(self):
        t=self.issue()
        self.assertEqual(self.probe(t['access_token']).status_code,200)
        data=dict(grant_type='refresh_token',client_id=a.CLIENT,client_secret=self.secret,resource=a.RESOURCE,refresh_token=t['refresh_token'])
        r=self.http.post('token',data=data);self.assertEqual(r.status_code,200,r.text)
        new=r.json();self.assertNotEqual(new['access_token'],t['access_token'])
        self.assertEqual(self.probe(t['access_token']).status_code,401)
        self.assertEqual(self.http.post('token',data=data).status_code,400)
        self.assertEqual(self.probe(new['access_token']).status_code,200)
        r=self.http.post('revoke',data=dict(client_id=a.CLIENT,client_secret=self.secret,token=new['refresh_token'],token_type_hint='refresh_token'))
        self.assertEqual(r.status_code,200)
        self.assertEqual(self.probe(new['access_token']).status_code,401)
        data['refresh_token']=new['refresh_token'];self.assertEqual(self.http.post('token',data=data).status_code,400)
    def test_real_mcp_two_users(self):
        async def read(subject,region,access):
            async with httpx.AsyncClient(headers={'Authorization':'Bearer '+access},trust_env=False) as client:
                async with streamable_http_client(a.RESOURCE,http_client=client) as (r,w,_):
                    async with ClientSession(r,w) as s:
                        init=await s.initialize()
                        self.assertEqual({t.name for t in (await s.list_tools()).tools},{'describe','lookup','audit','inspect'})
                        for name in ('describe','lookup','audit','inspect'):
                            result=await s.call_tool(name,{'keys':['region']} if name=='lookup' else {})
                            self.assertFalse(result.isError,(name,result))
                            value=json.loads(result.content[0].text)
                            self.assertEqual(value['project'],'ctxvyr-fixture-'+subject)
                            self.assertIs(value['action_authorized'],False)
                            if name=='lookup':self.assertEqual(value['entries'][0]['value'],region)
                        result=await s.call_tool('lookup',{'keys':['region'],'project':'other'})
                        self.assertTrue(result.isError)
                        print('OAUTH_REAL_TOOLS',subject,init.protocolVersion,flush=True)
        alice=self.issue('alice');bob=self.issue('bob')
        async def both():await asyncio.gather(read('alice','Quebec',alice['access_token']),read('bob','Tokyo',bob['access_token']))
        asyncio.run(both())
if __name__=='__main__':unittest.main(verbosity=2)
