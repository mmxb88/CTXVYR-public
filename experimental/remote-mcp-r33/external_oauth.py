"""R6 external OAuth resource-server candidate; no fixture identities or login secrets."""
import asyncio
from dataclasses import dataclass
import hashlib
import json
import re
import ssl
import time
from urllib.parse import urlsplit
from pathlib import Path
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
    approved_jwks: str | None = None
    discovery: str = "oauth"
    introspection: str | None = None
    introspection_client: str | None = None
    introspection_secret_file: Path | None = None
    provider_ca_file: Path | None = None

    def __post_init__(self):
        self.validate_provider()
        if https_url(self.resource).path != "/mcp/":
            raise ValueError("canonical MCP resource required")

    def validate_provider(self):
        issuer = https_url(self.issuer)
        if self.provider_ca_file is not None and (not isinstance(self.provider_ca_file, Path) or not self.provider_ca_file.is_absolute()):
            raise ValueError("invalid provider CA path")
        if "//" in issuer.path or not issuer.path:
            raise ValueError("noncanonical issuer")
        if self.discovery not in ("oauth", "oidc"):
            raise ValueError("unsupported metadata profile")
        if self.approved_jwks is None and (issuer.path != "/" or self.discovery != "oauth" or self.introspection is not None):
            raise ValueError("explicit JWKS pin required")
        for value in (self.approved_jwks, self.introspection):
            if value is not None:
                endpoint = https_url(value)
                if endpoint.netloc != issuer.netloc or endpoint.path in ("", "/") or "//" in endpoint.path:
                    raise ValueError("provider endpoint must match the pinned HTTPS origin")
        if self.introspection is not None:
            if type(self.introspection_client) is not str or not (re.fullmatch(r"[A-Za-z0-9._-]{1,128}", self.introspection_client) or (self.introspection_client == self.resource and len(self.resource) <= 512)):
                raise ValueError("invalid introspection client")
            if self.introspection_client == self.resource:
                https_url(self.introspection_client)
            elif ":" in self.introspection_client:
                raise ValueError("invalid introspection client")
            if not isinstance(self.introspection_secret_file, Path) or not self.introspection_secret_file.is_absolute():
                raise ValueError("private introspection secret file required")
        elif self.introspection_client is not None or self.introspection_secret_file is not None:
            raise ValueError("incomplete introspection configuration")

    @property
    def discovery_uri(self):
        if self.discovery == "oidc":
            return self.issuer.rstrip("/") + "/.well-known/openid-configuration"
        p = https_url(self.issuer)
        return f"https://{p.netloc}/.well-known/oauth-authorization-server{p.path.rstrip('/')}"

    def provider_options(self):
        return dict(approved_jwks=self.approved_jwks, discovery=self.discovery,
                    introspection=self.introspection, introspection_client=self.introspection_client,
                    introspection_secret_file=self.introspection_secret_file, provider_ca_file=self.provider_ca_file)
    @property
    def metadata(self):
        return self.resource.removesuffix("/mcp/") + "/.well-known/oauth-protected-resource/mcp/"
    @property
    def jwks_uri(self):
        return self.approved_jwks or (self.issuer + ".well-known/jwks.json")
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

def provider_tls(settings):
    if settings.provider_ca_file is None:
        return True
    from vault import read_private
    return ssl.create_default_context(cadata=read_private(settings.provider_ca_file, 65536).decode("ascii"))

async def fetch_jwks(settings):
    # Operator-configured HTTPS origin only; no token-controlled URL, redirects or proxy environment.
    async with httpx.AsyncClient(timeout=httpx.Timeout(5.0), follow_redirects=False, trust_env=False, verify=provider_tls(settings)) as client:
        if settings.approved_jwks is not None:
            from provider_probe import assess, document
            assess(settings, await document(client, settings.discovery_uri))
            return await document(client, settings.jwks_uri)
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

def introspection_secret(settings):
    from vault import read_private
    secret = read_private(settings.introspection_secret_file, 1024).decode("ascii").strip()
    if not re.fullmatch(r"[A-Za-z0-9._~-]{16,512}", secret):
        raise ValueError("invalid introspection secret")
    return secret

async def introspection_active(settings, token, claims):
    # Called only after offline verification; no bearer or reply cache.
    from provider_probe import invalid_constant, unique, MAX
    secret = introspection_secret(settings)
    form = {"token": token, "token_type_hint": "access_token"}
    auth = (settings.introspection_client, secret)
    if settings.introspection_client == settings.resource:
        # A URI client ID contains a colon; never concatenate it into raw HTTP Basic.
        # This candidate uses client_secret_post with the pinned TLS endpoint only.
        form.update(client_id=settings.introspection_client, client_secret=secret)
        auth = None
    async with httpx.AsyncClient(timeout=5, follow_redirects=False, trust_env=False, verify=provider_tls(settings)) as client:
        async with asyncio.timeout(8):
            async with client.stream(
                "POST", settings.introspection, auth=auth,
                data=form,
                headers={"Accept":"application/json","Accept-Encoding":"identity"},
            ) as response:
                response.raise_for_status()
                if response.headers.get("content-encoding", "identity") != "identity":
                    raise ValueError("encoded introspection")
                if response.headers.get("content-type","").split(";")[0].strip().lower() != "application/json":
                    raise ValueError("JSON introspection required")
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    if len(body) + len(chunk) > MAX:
                        raise ValueError("introspection too large")
                    body.extend(chunk)
    result = json.loads(body, object_pairs_hook=unique, parse_constant=invalid_constant)
    return (type(result) is dict and result.get("active") is True
            and result.get("sub") == claims["sub"] and result.get("client_id") == claims["client_id"]
            and all(k not in result or result[k] == claims[k] for k in ("iss", "jti")))

class Verifier:
    def __init__(self, settings, *, loader=fetch_jwks, required_scope=SCOPE, strict_audience=False, active_check=introspection_active):
        self.settings, self.loader, self.active_check = settings, loader, active_check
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
            if self.settings.introspection is not None:
                try:
                    if await self.active_check(self.settings, token, claims) is not True:
                        raise Refused("inactive token")
                except Exception:
                    raise Refused("token activity not confirmed") from None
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
