"""Single-process staging HTTPS boundary and bounded admission. No trusted proxy headers."""
import asyncio
import math
import time
from starlette.responses import JSONResponse

class Window:
    def __init__(self,limit,*,seconds=60,capacity=1024,clock=time.monotonic):
        if any(type(v) is not int or v<=0 for v in (limit,seconds,capacity)):
            raise ValueError("invalid admission limit")
        self.limit,self.seconds,self.capacity,self.clock=limit,seconds,capacity,clock
        self.epoch=None
        self.counts={}
    def allow(self,key):
        epoch=math.floor(self.clock()/self.seconds)
        if epoch!=self.epoch:
            self.epoch=epoch
            self.counts.clear()
        count=self.counts.get(key,0)
        if count>=self.limit or (key not in self.counts and len(self.counts)>=self.capacity):
            return False
        self.counts[key]=count+1
        return True

async def reject(scope,receive,send,status,error,headers=None):
    return await JSONResponse({"error":error},status_code=status,headers=headers or {})(scope,receive,send)

class Edge:
    def __init__(self,app,host,*,global_limit=120,seconds=60,body_limit=16384,body_timeout=5,paths=None,methods=None,query_paths=()):
        self.app=app
        self.query_paths=frozenset(query_paths)
        self.paths=frozenset(paths if paths is not None else ('/mcp/','/.well-known/oauth-protected-resource/mcp/','/.well-known/oauth-protected-resource'))
        self.methods=frozenset(methods if methods is not None else ('GET','POST','DELETE'))
        self.hosts={host.encode("ascii"),(host+":443").encode("ascii")}
        self.limit=Window(global_limit,seconds=seconds,capacity=1)
        self.body_limit,self.body_timeout=body_limit,body_timeout

    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            return await self.app(scope,receive,send)
        secure=scope.get("scheme")=="https"
        async def secured(message):
            if message["type"]=="http.response.start":
                blocked={b"cache-control",b"x-content-type-options",b"strict-transport-security",b"referrer-policy"}
                headers=[(k,v) for k,v in message.get("headers",[]) if k.lower() not in blocked]
                headers.extend([(b"cache-control",b"no-store"),(b"x-content-type-options",b"nosniff"),(b"referrer-policy",b"no-referrer")])
                if secure:headers.append((b"strict-transport-security",b"max-age=31536000"))
                message=dict(message,headers=headers)
            await send(message)
        async def fail(status,error,headers=None):
            return await reject(scope,receive,secured,status,error,headers)
        if not secure:return await fail(400,"https_required")
        if not self.limit.allow("global"):return await fail(429,"rate_limited",{"Retry-After":str(self.limit.seconds)})
        headers=scope.get("headers",[])
        if sum(len(k)+len(v) for k,v in headers)>16384:return await fail(431,"headers_too_large")
        hosts=[v for k,v in headers if k.lower()==b"host"]
        if len(hosts)!=1 or hosts[0] not in self.hosts:return await fail(421,"host_not_admitted")
        origins=[v for k,v in headers if k.lower()==b"origin"]
        if len(origins)>1 or (origins and origins[0]!=b"https://"+hosts[0].removesuffix(b":443")):
            return await fail(403,"origin_not_admitted")
        if scope.get("path") not in self.paths:
            return await fail(404,"not_found")
        if scope.get("query_string") and (scope.get("path") not in self.query_paths or scope.get("method")!="GET" or len(scope["query_string"])>4096):return await fail(400,"query_not_admitted")
        if scope.get("method") not in self.methods:
            return await fail(405,"method_not_admitted",{"Allow":", ".join(sorted(self.methods))})
        if any(k.lower()==b"content-encoding" and v.lower()!=b"identity" for k,v in headers):
            return await fail(415,"encoding_not_admitted")
        lengths=[v for k,v in headers if k.lower()==b"content-length"]
        if len(lengths)>1 or (lengths and (not lengths[0].isdigit() or len(lengths[0])>10)):
            return await fail(400,"invalid_length")
        if lengths and int(lengths[0])>self.body_limit:return await fail(413,"body_too_large")
        data=bytearray()
        try:
            async with asyncio.timeout(self.body_timeout):
                while True:
                    m=await receive()
                    if m["type"]=="http.disconnect":return
                    if m["type"]!="http.request":return await fail(400,"invalid_request")
                    chunk=m.get("body",b"")
                    if len(data)+len(chunk)>self.body_limit:return await fail(413,"body_too_large")
                    data.extend(chunk)
                    if not m.get("more_body",False):break
        except TimeoutError:return await fail(408,"body_timeout")
        if lengths and len(data)!=int(lengths[0]):return await fail(400,"invalid_length")
        delivered=False
        async def replay():
            nonlocal delivered
            if not delivered:
                delivered=True
                return {"type":"http.request","body":bytes(data),"more_body":False}
            return await receive()
        await self.app(scope,replay,secured)
