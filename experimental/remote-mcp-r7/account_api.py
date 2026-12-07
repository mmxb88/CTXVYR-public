"""R7 HTTP account/project metadata API. Not a public MCP deployment."""
import json
import sqlite3
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route, Mount
from external_oauth import Gate, MANAGE, SCOPE, metadata_response
from catalog import Refused, Conflict, slug

def respond(value, status=200):
    return JSONResponse(value,status_code=status,headers={"Cache-Control":"no-store"})

def unique(pairs):
    result = {}
    for k,v in pairs:
        if k in result: raise ValueError("duplicate field")
        result[k]=v
    return result

async def payload(request, fields):
    if request.headers.get("content-type","").split(";",1)[0].strip().lower()!="application/json":
        raise ValueError("JSON required")
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>4096: raise ValueError("body too large")
        raw.extend(chunk)
    value=json.loads(raw,object_pairs_hook=unique)
    if type(value) is not dict or set(value)!=fields: raise ValueError("invalid fields")
    return value

def build_app(verifier, catalog, approved_clients):
    clients=frozenset(approved_clients)
    if not clients or any(type(c) is not str or not c.strip() for c in clients):
        raise ValueError("explicit client allowlist required")

    async def management(request: Request):
        identity=request.scope["state"]["ctxvyr_identity"]
        if identity.client_id not in clients:
            return respond({"error":"client_not_admitted"},403)
        account=identity.account
        method=request.method
        if method!="GET" and MANAGE not in identity.scopes:
            return respond({"error":"insufficient_scope"},403)
        try:
            if "slug" not in request.path_params and request.url.path.endswith("/account") and method=="POST":
                await payload(request,set())
                return respond(catalog.register(account),201)
            if "slug" not in request.path_params:
                if method=="GET": return respond({"projects":catalog.list(account)})
                data=await payload(request,{"slug"})
                return respond(catalog.create(account,data["slug"]),201)
            name=request.path_params["slug"]
            if method=="PATCH":
                data=await payload(request,{"slug","version"})
                return respond(catalog.change(account,name,data["version"],slug(data["slug"])))
            data=await payload(request,{"version"})
            return respond(catalog.change(account,name,data["version"]))
        except Refused: return respond({"error":"unavailable"},404)
        except Conflict: return respond({"error":"conflict"},409)
        except (ValueError,TypeError,UnicodeError,RecursionError): return respond({"error":"invalid_request"},400)
        except (sqlite3.Error,OSError): return respond({"error":"storage_unavailable"},503)

    inner=Starlette(routes=[
        Route("/account",management,methods=["POST"]),
        Route("/projects",management,methods=["GET","POST"]),
        Route("/projects/{slug}",management,methods=["PATCH","DELETE"]),
    ])
    async def metadata(request):
        return metadata_response(verifier.settings)
    return Starlette(routes=[
        Route("/.well-known/oauth-protected-resource/mcp/",metadata,methods=["GET"]),
        Mount("/v1",app=Gate(inner,verifier)),
    ])
