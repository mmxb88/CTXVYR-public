"""R2 test-only resource-server JWT verification. Not an OAuth issuer."""
import contextvars
import json
import time
from pathlib import Path
import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from starlette.responses import JSONResponse

ISSUER='https://issuer.invalid/ctxvyr-r2'
AUDIENCE='http://127.0.0.1:8765/mcp/'
CLIENT='ctxvyr-test-client'
SCOPE='ctxvyr:read'
principal=contextvars.ContextVar('ctxvyr_principal',default=None)

class Verifier:
    def __init__(self,key):
        if not isinstance(key,Ed25519PublicKey):
            raise ValueError('Ed25519 public key required')
        self.key=key

    @classmethod
    def from_file(cls,path):
        data=path.read_bytes()
        if len(data)>4096:raise ValueError('key too large')
        return cls(serialization.load_pem_public_key(data))

    def verify(self,token):
        if type(token) is not str or not 1<=len(token)<=4096:
            raise ValueError('invalid token')
        header=jwt.get_unverified_header(token)
        if set(header)!={'alg','typ'} or header['alg']!='EdDSA' or header['typ']!='at+jwt':
            raise ValueError('invalid token header')
        claims=jwt.decode(token,self.key,algorithms=['EdDSA'],issuer=ISSUER,
            audience=AUDIENCE,options={'require':['iss','aud','sub','exp','iat','nbf','jti','client_id','scope'],
            'strict_aud':True})
        now=int(time.time())
        if any(type(claims[k]) is not int for k in ('iat','nbf','exp')):
            raise ValueError('invalid lifetime')
        if not claims['iat']<=claims['nbf']<=now<claims['exp'] or claims['exp']-claims['iat']>300:
            raise ValueError('invalid lifetime')
        if claims['sub'] not in ('alice','bob') or claims['client_id']!=CLIENT:
            raise ValueError('unknown principal/client')
        if type(claims['jti']) is not str or not 1<=len(claims['jti'])<=128:
            raise ValueError('invalid identifier')
        if claims['jti']=='revoked-fixture':
            raise ValueError('revoked fixture')
        if type(claims['scope']) is not str:raise ValueError('invalid scope')
        return claims['sub'],claims['scope'].split()

class Gate:
    def __init__(self,app,verifier):
        self.app,self.verifier=app,verifier
    async def __call__(self,scope,receive,send):
        if scope['type']!='http':
            return await JSONResponse({'error':'unsupported'},status_code=400)(scope,receive,send)
        headers=[v for k,v in scope['headers'] if k.lower()==b'authorization']
        try:
            if len(headers)!=1 or not headers[0].startswith(b'Bearer '):
                raise ValueError('invalid credentials')
            subject,scopes=self.verifier.verify(headers[0][7:].decode('ascii'))
        except (ValueError,TypeError,KeyError,jwt.PyJWTError):
            return await JSONResponse({'error':'invalid_token'},status_code=401,
                headers={'WWW-Authenticate':'Bearer error="invalid_token"'})(scope,receive,send)
        if SCOPE not in scopes:
            return await JSONResponse({'error':'insufficient_scope'},status_code=403,
                headers={'WWW-Authenticate':'Bearer error="insufficient_scope", scope="ctxvyr:read"'})(scope,receive,send)
        context=principal.set(subject)
        try:
            await self.app(scope,receive,send)
        finally:
            principal.reset(context)
