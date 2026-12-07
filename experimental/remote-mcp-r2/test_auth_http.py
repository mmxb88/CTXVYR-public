import asyncio
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
import auth_gate as a

URL=a.AUDIENCE
def token(key,**changes):
    now=int(time.time())
    claims=dict(iss=a.ISSUER,aud=URL,sub='alice',iat=now-1,nbf=now-1,exp=now+120,
                jti='fixture-valid',client_id=a.CLIENT,scope=a.SCOPE)
    claims.update(changes)
    return jwt.encode(claims,key,algorithm='EdDSA',headers={'typ':'at+jwt'})

class AuthHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key=Ed25519PrivateKey.generate()
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        pub=Path(cls.tmp.name)/'public.pem'
        pub.write_bytes(cls.key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
        cls.p=subprocess.Popen([sys.executable,'-B','bridge.py',str(pub)])
        cls.addClassCleanup(cls.stop)
        for _ in range(100):
            if cls.p.poll() is not None:raise RuntimeError('server exited')
            try:
                httpx.get(URL,timeout=.2,trust_env=False)
                return
            except httpx.RequestError:time.sleep(.1)
        raise RuntimeError('server not ready')
    @classmethod
    def stop(cls):
        cls.p.terminate()
        try:cls.p.wait(timeout=10)
        except subprocess.TimeoutExpired:cls.p.kill();cls.p.wait()
    def post(self,t=None,headers=None):
        h={'Accept':'application/json, text/event-stream'}
        if t is not None:h['Authorization']='Bearer '+t
        if headers:h.update(headers)
        return httpx.post(URL,headers=h,json={'jsonrpc':'2.0','id':1,'method':'initialize','params':{
            'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'test','version':'1'}}},trust_env=False)
    def test_missing_token(self):
        self.assertEqual(self.post().status_code,401)
    def test_forged_signature(self):
        self.assertEqual(self.post(token(Ed25519PrivateKey.generate())).status_code,401)
    def test_wrong_audience(self):
        self.assertEqual(self.post(token(self.key,aud='https://other.invalid')).status_code,401)
    def test_wrong_issuer(self):
        self.assertEqual(self.post(token(self.key,iss='https://other.invalid')).status_code,401)
    def test_expired(self):
        now=int(time.time())
        self.assertEqual(self.post(token(self.key,iat=now-90,nbf=now-90,exp=now-1)).status_code,401)
    def test_future(self):
        now=int(time.time())
        self.assertEqual(self.post(token(self.key,iat=now+60,nbf=now+60,exp=now+120)).status_code,401)
    def test_scope(self):
        self.assertEqual(self.post(token(self.key,scope='other:read')).status_code,403)
    def test_unknown_subject(self):
        self.assertEqual(self.post(token(self.key,sub='eve')).status_code,401)
    def test_wrong_client(self):
        self.assertEqual(self.post(token(self.key,client_id='other')).status_code,401)
    def test_revoked_fixture(self):
        self.assertEqual(self.post(token(self.key,jti='revoked-fixture')).status_code,401)
    def test_lifetime(self):
        self.assertEqual(self.post(token(self.key,exp=int(time.time())+600)).status_code,401)
    def test_host(self):
        self.assertGreaterEqual(self.post(token(self.key),{'Host':'untrusted.example'}).status_code,400)
    def test_concurrent_identity_and_tools(self):
        async def read(subject,region):
            async with httpx.AsyncClient(headers={'Authorization':'Bearer '+token(self.key,sub=subject)},trust_env=False) as client:
                async with streamable_http_client(URL,http_client=client) as (r,w,_):
                    async with ClientSession(r,w) as session:
                        await session.initialize()
                        tools=await session.list_tools()
                        self.assertEqual({t.name for t in tools.tools},{'describe','lookup','audit','inspect'})
                        for name in ('describe','lookup','audit','inspect'):
                            result=await session.call_tool(name,{'keys':['region']} if name=='lookup' else {})
                            self.assertFalse(result.isError,(subject,name,result))
                            value=json.loads(result.content[0].text)
                            self.assertEqual(value['project'],'ctxvyr-fixture-'+subject)
                            self.assertIs(value['action_authorized'],False)
                            if name=='lookup':self.assertEqual(value['entries'][0]['value'],region)
                        result=await session.call_tool('lookup',{'keys':['region'],'project':'ctxvyr-fixture-'+('bob' if subject=='alice' else 'alice')})
                        self.assertTrue(result.isError)
                        print('ISOLATED_REAL_TOOLS',subject,flush=True)
        async def both():
            await asyncio.gather(read('alice','Quebec'),read('bob','Tokyo'))
        asyncio.run(both())
if __name__=='__main__':unittest.main(verbosity=2)
