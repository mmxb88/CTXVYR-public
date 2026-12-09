"""Real Keycloak qualification of resource-URI introspection, not browser admission."""
import json
import os
from pathlib import Path
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import ssl
import base64

HOST="https://issuer.example.invalid"
ISS=HOST+"/realms/ctxvyr-r54"
RESOURCE="https://approve.example.invalid/approval/"
ISSUING="r54-fixture-issuer"
UNRELATED="r54-unrelated-verifier"
BROWSER="r55-browser"
REDIRECT="https://approve.example.invalid/review/callback"
SCOPE="ctxvyr:approve"

def prepare(root):
    values={key:secrets.token_hex(32) for key in ("issuer","resource","other","alice","bob")}
    def client(name,secret,**extra):
        return dict(clientId=name,enabled=True,protocol="openid-connect",
                    publicClient=False,clientAuthenticatorType="client-secret",
                    secret=secret,standardFlowEnabled=False,directAccessGrantsEnabled=False,
                    serviceAccountsEnabled=False,fullScopeAllowed=False,
                    defaultClientScopes=[],optionalClientScopes=[]) | extra
    mapper=dict(name="exact approval audience",protocol="openid-connect",
        protocolMapper="oidc-audience-mapper",consentRequired=False,
        config={"included.client.audience":RESOURCE,"access.token.claim":"true",
                "id.token.claim":"false","introspection.token.claim":"true"})
    realm=dict(realm="ctxvyr-r54",enabled=True,sslRequired="all",accessTokenLifespan=120,
        clients=[client(RESOURCE,values["resource"]),client(UNRELATED,values["other"]),
                 client(ISSUING,values["issuer"],serviceAccountsEnabled=True,protocolMappers=[mapper])])
    claim=dict(name="signed issuing client",protocol="openid-connect",
        protocolMapper="oidc-hardcoded-claim-mapper",consentRequired=False,
        config={"claim.name":"client_id","claim.value":BROWSER,"jsonType.label":"String",
                "access.token.claim":"true","id.token.claim":"false","introspection.token.claim":"true"})
    realm["clientScopes"]=[dict(name=SCOPE,protocol="openid-connect",
        attributes={"include.in.token.scope":"true","display.on.consent.screen":"false"})]
    realm["clients"].append(client(BROWSER,"",publicClient=True,standardFlowEnabled=True,
        redirectUris=[REDIRECT],defaultClientScopes=["basic"],optionalClientScopes=[SCOPE],
        attributes={"pkce.code.challenge.method":"S256","use.refresh.tokens":"false",
                    "access.token.header.type.rfc9068":"true"},protocolMappers=[mapper,claim]))
    realm["users"]=[dict(username=name,enabled=True,emailVerified=True,firstName="Fixture",
        lastName=name,email=name+"@example.invalid",requiredActions=[],
        credentials=[dict(type="password",value=values[name],temporary=False)])
        for name in ("alice","bob")]
    (root/"realm.json").write_text(json.dumps(realm))
    (root/"credentials.json").write_text(json.dumps(values))
    for name in ("realm.json","credentials.json"):
        (root/name).chmod(0o600)

def run(root):
    values=json.loads((root/"credentials.json").read_text())
    ctx=ssl.create_default_context(cafile=str(root/"cert.pem"))
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):
            return None
    client=urllib.request.build_opener(urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=ctx),NoRedirect())
    def request(url,form=None):
        req=urllib.request.Request(url,data=None if form is None else urllib.parse.urlencode(form).encode(),
            headers={"Accept":"application/json","Content-Type":"application/x-www-form-urlencoded"})
        with client.open(req,timeout=8) as response:
            return json.loads(response.read(65537))
    def require(ok,name):
        if not ok:
            raise ValueError(name)
        print(name+": PASS",flush=True)
    for attempt in range(90):
        try:
            metadata=request(ISS+"/.well-known/openid-configuration")
            break
        except (OSError,urllib.error.URLError):
            time.sleep(2)
    else:
        raise RuntimeError("verified HTTPS provider not ready")
    require(metadata["issuer"]==ISS,"exact HTTPS issuer")
    token_url=ISS+"/protocol/openid-connect/token"
    introspect_url=token_url+"/introspect"
    require(metadata["token_endpoint"]==token_url and metadata["introspection_endpoint"]==introspect_url,
            "exact discovery endpoints")
    token=request(token_url,{"grant_type":"client_credentials","client_id":ISSUING,
                             "client_secret":values["issuer"]})["access_token"]
    def payload(part):
        return json.loads(base64.urlsafe_b64decode(part+"="*((-len(part))%4)))
    claims=payload(token.split(".")[1])
    # Verify actual signature against real JWKS, not merely decode the claims.
    import jwt
    keys=request(metadata["jwks_uri"])["keys"]
    kid=jwt.get_unverified_header(token)["kid"]
    key=jwt.algorithms.RSAAlgorithm.from_jwk(next(k for k in keys if k["kid"]==kid))
    signed=jwt.decode(token,key,algorithms=["RS256"],issuer=ISS,audience=RESOURCE)
    require(signed["aud"] in (RESOURCE,[RESOURCE]),"signed sole resource audience")
    def active(name,secret):
        try:
            return request(introspect_url,{"token":token,"token_type_hint":"access_token",
                                          "client_id":name,"client_secret":secret})
        except urllib.error.HTTPError as err:
            if err.code in (400,401,403):
                return {"active":False}
            raise
    good=active(RESOURCE,values["resource"])
    require(good.get("active") is True and good.get("sub")==signed["sub"],"resource URI client authenticated and active")
    require(active(UNRELATED,values["other"]).get("active") is False,"unrelated client refused")
    require(active(RESOURCE,secrets.token_hex(32)).get("active") is False,"wrong secret refused")
    print("R54_PROVIDER_AUDIENCE_GATE=PASS; service-account fixture only; no browser or production admission")

if __name__=="__main__":
    os.umask(0o077)
    if len(sys.argv)!=3 or sys.argv[1] not in ("prepare","run"):
        sys.exit("usage: probe.py prepare|run private-directory")
    try:
        (prepare if sys.argv[1]=="prepare" else run)(Path(sys.argv[2]))
    except Exception as exc:
        # Never print provider responses, token contents or credentials.
        sys.exit("R54 provider qualification refused: "+type(exc).__name__)
