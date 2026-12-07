"""R6 external OAuth resource-server candidate; no fixture identities or login secrets."""
import asyncio
from dataclasses import dataclass
import hashlib
import json
import re
import time
from urllib.parse import urlsplit
import httpx
import jwt
from starlette.responses import JSONResponse

SCOPE = "ctxvyr:read"
MANAGE = "ctxvyr:manage"
MAX_TOKEN = 8192
MAX_JWKS = 65536

class Refused(Exception):
    pass

class InsufficientScope(Refused):
    pass

def https_url(value):
    if not isinstance(value, str) or not value.isascii() or not re.fullmatch(r"https://[A-Za-z0-9.-]+(?:/[A-Za-z0-9._~/-]*)?", value):
        raise ValueError("canonical HTTPS URL required")
    p = urlsplit(value)
    if not p.hostname or "." not in p.hostname or p.netloc != p.hostname or any(x in (".", "..") for x in p.path.split("/")):
        raise ValueError("invalid endpoint")
    return p

@dataclass(frozen=True)
class Settings:
    issuer: str
    resource: str
    def __post_init__(self):
        if https_url(self.issuer).path != "/" or https_url(self.resource).path != "/mcp/":
            raise ValueError("issuer root and canonical MCP resource required")
    @property
    def metadata(self):
        return self.resource.removesuffix("/mcp/") + "/.well-known/oauth-protected-resource/mcp/"
    @property
    def jwks_uri(self):
        return self.issuer + ".well-known/jwks.json"
    def document(self):
        return {"resource": self.resource, "authorization_servers": [self.issuer],
                "scopes_supported": [SCOPE], "bearer_methods_supported": ["header"]}

@dataclass(frozen=True)
class Identity:
    account: str
    client_id: str
    scopes: frozenset[str]

def parse_keys(document):
    if type(document) is not dict or type(document.get("keys")) is not list or not 1 <= len(document["keys"]) <= 32:
        raise ValueError("invalid JWKS")
    keys = {}
    seen = set()
    for item in document["keys"]:
        if type(item) is not dict:
            raise ValueError("invalid JWK")
        kid = item.get("kid")
        if not isinstance(kid, str) or not 1 <= len(kid) <= 128 or kid in seen:
            raise ValueError("invalid or duplicate kid")
        seen.add(kid)
        if item.get("kty") != "RSA" or item.get("use", "sig") != "sig" or item.get("alg", "RS256") != "RS256":
            continue
        if "key_ops" in item and item["key_ops"] != ["verify"]:
            continue
        if any(k in item for k in ("d", "p", "q", "dp", "dq", "qi", "oth")):
            raise ValueError("private JWK refused")
        key = jwt.PyJWK.from_dict(item, algorithm="RS256").key
        if not 2048 <= key.key_size <= 4096:
            raise ValueError("RSA key size refused")
        keys[kid] = key
    if not keys:
        raise ValueError("no usable verification keys")
    return keys

async def fetch_jwks(settings):
    # Operator-configured HTTPS origin only; no token-controlled URL, redirects or proxy environment.
    async with httpx.AsyncClient(timeout=httpx.Timeout(5.0), follow_redirects=False, trust_env=False) as client:
        async with asyncio.timeout(8):
            async with client.stream("GET", settings.jwks_uri, headers={"Accept": "application/json", "Accept-Encoding": "identity"}) as response:
                response.raise_for_status()
                if response.headers.get("content-encoding", "identity") != "identity":
                    raise ValueError("encoded JWKS refused")
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    if len(body) + len(chunk) > MAX_JWKS:
                        raise ValueError("JWKS too large")
                    body.extend(chunk)
    return json.loads(body)

class Verifier:
    def __init__(self, settings, *, loader=fetch_jwks, required_scope=SCOPE, strict_audience=False):
        self.settings, self.loader = settings, loader
        self.required_scope,self.strict_audience=required_scope,strict_audience
        self.keys = {}
        self.until = 0.0
        self.next_fetch = 0.0
        self.lock = asyncio.Lock()

    async def key(self, kid):
        async with self.lock:
            now = time.monotonic()
            if now < self.until and kid in self.keys:
                return self.keys[kid]
            if now < self.next_fetch:
                raise Refused("key unavailable")
            self.next_fetch = now + 30
            try:
                self.keys = parse_keys(await self.loader(self.settings))
                self.until = time.monotonic() + 300
            except Exception:
                self.keys, self.until = {}, 0.0
                raise Refused("key unavailable") from None
            if kid not in self.keys:
                raise Refused("key unavailable")
            return self.keys[kid]

    async def verify(self, token):
        if not isinstance(token, str) or len(token) > MAX_TOKEN or not re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", token):
            raise Refused("invalid token")
        try:
            header = jwt.get_unverified_header(token)
            kid = header.get("kid")
            if header.get("alg") != "RS256" or header.get("typ") not in ("at+jwt", "application/at+jwt") or not isinstance(kid, str) or not 1 <= len(kid) <= 128 or any(k in header for k in ("jku", "jwk", "x5u", "crit")):
                raise Refused("invalid token header")
            claims = jwt.decode(token, await self.key(kid), algorithms=["RS256"],
                audience=self.settings.resource, issuer=self.settings.issuer, leeway=5,
                options={"require": ["iss", "aud", "sub", "exp", "iat", "jti", "client_id", "scope"], "strict_aud": self.strict_audience})
            for name in ("sub", "client_id", "jti"):
                if type(claims[name]) is not str or not 1 <= len(claims[name]) <= 512 or not claims[name].strip():
                    raise Refused("invalid identity")
            if any(type(claims[k]) is not int for k in ("iat", "exp")) or not 0 < claims["exp"] - claims["iat"] <= 900:
                raise Refused("invalid lifetime")
            if claims["sub"] == claims["client_id"] or claims["sub"].endswith("@clients") or claims.get("gty") == "client-credentials":
                raise Refused("service identities not admitted")
            if type(claims["scope"]) is not str:
                raise Refused("invalid scope")
            if self.required_scope not in claims["scope"].split():
                raise InsufficientScope("insufficient scope")
            account = hashlib.sha256(json.dumps([claims["iss"], claims["sub"]], ensure_ascii=True, separators=(",", ":")).encode("ascii")).hexdigest()
            return Identity(account, claims["client_id"], frozenset(claims["scope"].split()))
        except (jwt.PyJWTError, ValueError, TypeError, KeyError, OverflowError):
            raise Refused("invalid token") from None

class Gate:
    """Pass verified identity in per-request ASGI state, never a caller-supplied identity."""
    def __init__(self, app, verifier):
        self.app, self.verifier = app, verifier
    async def __call__(self, scope, receive, send):
        headers = [v for k, v in scope.get("headers", []) if k.lower() == b"authorization"]
        try:
            if scope.get("type") != "http" or len(headers) != 1 or not headers[0].startswith(b"Bearer "):
                raise Refused("missing token")
            identity = await self.verifier.verify(headers[0][7:].decode("ascii"))
        except (Refused, UnicodeError) as exc:
            insufficient=isinstance(exc,InsufficientScope)
            error="insufficient_scope" if insufficient else "invalid_token"
            challenge=f'Bearer error="{error}", resource_metadata="{self.verifier.settings.metadata}", scope="{self.verifier.required_scope}"'
            return await JSONResponse({"error":error},status_code=403 if insufficient else 401,headers={
                "WWW-Authenticate":challenge,"Cache-Control":"no-store"})(scope,receive,send)
        safe_scope = dict(scope)
        safe_scope["state"] = dict(scope.get("state", {}), ctxvyr_identity=identity)
        return await self.app(safe_scope, receive, send)

def metadata_response(settings):
    return JSONResponse(settings.document(), headers={"Cache-Control": "no-store"})
