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
MCP_RESOURCE="https://mcp.example.invalid/mcp/"
MCP_CLIENT="r56-mcp-client"
MCP_REDIRECT="https://mcp.example.invalid/fixture-callback"

def prepare(root):
    values={key:secrets.token_hex(32) for key in ("issuer","resource","other","alice","bob","mcp")}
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
    subject=dict(name="actual authenticated subject",protocol="openid-connect",
        protocolMapper="oidc-sub-mapper",consentRequired=False,
        config={"access.token.claim":"true","introspection.token.claim":"true"})
    realm["clients"].append(client(BROWSER,"",publicClient=True,standardFlowEnabled=True,
        redirectUris=[REDIRECT],defaultClientScopes=[],optionalClientScopes=[SCOPE],
        attributes={"pkce.code.challenge.method":"S256","use.refresh.tokens":"false",
                    "access.token.header.type.rfc9068":"true"},protocolMappers=[mapper,claim,subject]))
    for scope in ("ctxvyr:read","ctxvyr:propose"):
        realm["clientScopes"].append(dict(name=scope,protocol="openid-connect",
            attributes={"include.in.token.scope":"true","display.on.consent.screen":"false"}))
    mcp_mapper=mapper | {"name":"exact MCP audience","config":mapper["config"] | {"included.client.audience":MCP_RESOURCE}}
    mcp_claim=claim | {"config":claim["config"] | {"claim.value":MCP_CLIENT}}
    realm["clients"].extend([client(MCP_RESOURCE,values["mcp"]),
        client(MCP_CLIENT,"",publicClient=True,standardFlowEnabled=True,
            redirectUris=[MCP_REDIRECT],defaultClientScopes=[],optionalClientScopes=["ctxvyr:read","ctxvyr:propose"],
            attributes={"pkce.code.challenge.method":"S256","use.refresh.tokens":"false",
                        "access.token.header.type.rfc9068":"true"},protocolMappers=[mcp_mapper,mcp_claim,subject])])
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
    # Real authorization code flow over HTTPS. Never follow redirects to the
    # unserved approval origin, or submit credentials outside the issuer.
    import httpx
    import hashlib
    from html.parser import HTMLParser
    class LoginForm(HTMLParser):
        def __init__(self):
            super().__init__()
            self.action=None
        def handle_starttag(self,tag,attrs):
            a=dict(attrs)
            if tag=="form" and a.get("id")=="kc-form-login":
                self.action=a.get("action")
    def challenge(verifier):
        return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    def code_flow(user,wrong_verifier=False):
        verifier=secrets.token_urlsafe(48)
        state=secrets.token_urlsafe(32)
        query={"client_id":BROWSER,"redirect_uri":REDIRECT,"response_type":"code",
               "scope":SCOPE,"state":state,"resource":RESOURCE,
               "code_challenge":challenge(verifier),"code_challenge_method":"S256"}
        with httpx.Client(verify=ctx,trust_env=False,follow_redirects=False,timeout=10) as browser:
            response=browser.get(metadata["authorization_endpoint"],params=query)
            require(response.status_code==200,"authorization login form")
            form=LoginForm()
            form.feed(response.text)
            action=urllib.parse.urljoin(str(response.url),form.action or "")
            require(urllib.parse.urlsplit(action).netloc=="issuer.example.invalid"
                    and urllib.parse.urlsplit(action).scheme=="https"
                    and "/login-actions/authenticate" in urllib.parse.urlsplit(action).path,
                    "same-origin login form")
            response=browser.post(action,data={"username":user,"password":values[user]})
            require(response.status_code in (302,303),"user authentication redirect")
            location=response.headers["location"]
            target=urllib.parse.urlsplit(location)
            require(target.scheme+"://"+target.netloc+target.path==REDIRECT,"exact callback")
            args=urllib.parse.parse_qs(target.query)
            require(args.get("state")==[state] and args.get("iss")==[ISS] and len(args.get("code",[]))==1,
                    "authorization code state and issuer")
            response=browser.post(token_url,data={"grant_type":"authorization_code","client_id":BROWSER,
                "code":args["code"][0],"redirect_uri":REDIRECT,
                "code_verifier":secrets.token_urlsafe(48) if wrong_verifier else verifier})
            if wrong_verifier:
                require(response.status_code==400 and response.json().get("error")=="invalid_grant",
                        "wrong PKCE verifier refused")
                return None
            require(response.status_code==200,"real PKCE exchange")
            data=response.json()
            require("refresh_token" not in data and data.get("token_type","").lower()=="bearer",
                    "no refresh credential returned")
            return data["access_token"]

    code_flow("alice",wrong_verifier=True)
    alpha=code_flow("alice")
    beta=code_flow("bob")
    def verify_user(access):
        header=jwt.get_unverified_header(access)
        require(header.get("typ") in ("at+jwt","application/at+jwt"),"access token profile")
        pk=jwt.algorithms.RSAAlgorithm.from_jwk(next(k for k in keys if k["kid"]==header["kid"]))
        required=["iss","aud","sub","iat","exp","jti","client_id","scope"]
        try:
            claims=jwt.decode(access,pk,algorithms=["RS256"],issuer=ISS,audience=RESOURCE,
                options={"strict_aud":True,"require":required})
        except jwt.MissingRequiredClaimError as exc:
            if exc.claim in required:
                print("Required claim absent: "+exc.claim,flush=True)
            raise
        require(claims["client_id"]==BROWSER and set(claims["scope"].split())=={SCOPE},
                "exact issuing client and approval scope")
        return claims
    a,b=verify_user(alpha),verify_user(beta)
    require(a["sub"]!=b["sub"],"distinct real user subjects")
    def user_active(access):
        return request(introspect_url,{"token":access,"token_type_hint":"access_token",
                       "client_id":RESOURCE,"client_secret":values["resource"]})
    for access,claims in ((alpha,a),(beta,b)):
        activity=user_active(access)
        require(activity.get("active") is True and activity.get("sub")==claims["sub"]
                and activity.get("client_id")==BROWSER,"user introspection identity")
    revoke=metadata["revocation_endpoint"]
    require(revoke==ISS+"/protocol/openid-connect/revoke","exact revocation endpoint")
    with httpx.Client(verify=ctx,trust_env=False,follow_redirects=False,timeout=10) as browser:
        response=browser.post(revoke,data={"client_id":BROWSER,"token":alpha,"token_type_hint":"access_token"})
        require(response.status_code==200,"real revocation request")
    require(user_active(alpha).get("active") is False,"revoked user token inactive")
    require(user_active(beta).get("active") is True,"other user still active")
    print("R55_USER_PKCE_GATE=PASS; real provider HTTP login flow, not CTXVYR browser approval admission")


if __name__=="__main__":
    os.umask(0o077)
    if len(sys.argv)!=3 or sys.argv[1] not in ("prepare","run"):
        sys.exit("usage: probe.py prepare|run private-directory")
    try:
        (prepare if sys.argv[1]=="prepare" else run)(Path(sys.argv[2]))
    except Exception as exc:
        # Never print provider responses, token contents or credentials.
        sys.exit("R54 provider qualification refused: "+type(exc).__name__)
