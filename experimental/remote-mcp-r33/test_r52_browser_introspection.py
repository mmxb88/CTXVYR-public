"""R52: actual HTTPS approval application, simulated OAuth provider."""
import socket
import ssl
import threading
import unittest
from urllib.parse import parse_qs
from unittest.mock import patch

import httpx
import uvicorn

from approval import ApprovalSettings, build_approval
from browser_oauth import BrowserConfig, challenge
from external_oauth import Settings
from test_browser_oauth import BrowserTests as Browser, ORIGIN
from test_approval_http import A, S, signed
from test_proposal_http import J

AUTH = S.issuer + "authorize"
TOKEN = S.issuer + "oauth/token"
JWKS = S.issuer + "jwks"
INTRO = S.issuer + "oauth/introspect"

class R52Browser(unittest.TestCase):
    setUp = Browser.setUp
    stop = Browser.stop
    event = Browser.event
    manifest = Browser.manifest
    body = Browser.body
    login = Browser.login
    callback = Browser.callback
    session = Browser.session
    submit = Browser.submit

    def start(self):
        self.expected = None
        self.calls = []
        self.state = "active"
        mcp_secret = self.root / "mcp-secret"
        approval_secret = self.root / "approval-secret"
        for path, value in ((mcp_secret, b"synthetic-mcp-secret"),
                            (approval_secret, b"synthetic-approval-secret")):
            path.write_bytes(value)
            path.chmod(0o600)
        mcp = Settings(S.issuer, S.resource, JWKS, "oidc", INTRO,
                       "mcp-verifier", mcp_secret)
        approval = ApprovalSettings(S.issuer, A.resource, JWKS, "oidc", INTRO,
                                    A.resource, approval_secret)
        config = BrowserConfig("review-ui", AUTH, TOKEN, "resource")
        def provider(req):
            url = str(req.url)
            if url == approval.discovery_uri:
                return httpx.Response(200, json={
                    "issuer": S.issuer, "authorization_endpoint": AUTH,
                    "token_endpoint": TOKEN, "jwks_uri": JWKS,
                    "introspection_endpoint": INTRO,
                    "response_types_supported": ["code"],
                    "code_challenge_methods_supported": ["S256"]})
            if url == JWKS:
                return httpx.Response(200, json={"keys": [J]})
            form = parse_qs(req.content.decode("ascii"))
            if url == TOKEN:
                self.assertEqual(form["client_id"], ["review-ui"])
                self.assertEqual(form["resource"], [A.resource])
                self.assertEqual(challenge(form["code_verifier"][0]), self.expected)
                self.issued = signed()
                return httpx.Response(200, json={"access_token": self.issued,
                    "token_type": "Bearer", "expires_in": 120})
            self.assertEqual(url, INTRO)
            self.assertEqual(form["client_id"], [A.resource])
            self.assertEqual(form["client_secret"], ["synthetic-approval-secret"])
            self.assertEqual(form["token"], [self.issued])
            self.assertNotIn("authorization", req.headers)
            self.calls.append(self.state)
            if self.state == "down":
                return httpx.Response(503)
            if self.state == "malformed":
                return httpx.Response(200, content=b'{"active":true,"active":false}',
                                      headers={"content-type":"application/json"})
            return httpx.Response(200, json={"active": self.state == "active",
                                             "sub": "a", "client_id": "review-ui"})
        transport = httpx.MockTransport(provider)
        real_client = httpx.AsyncClient
        def client(**kwargs):
            self.assertFalse(kwargs["follow_redirects"])
            self.assertFalse(kwargs["trust_env"])
            kwargs["transport"] = transport
            return real_client(**kwargs)
        mock = patch("external_oauth.httpx.AsyncClient", side_effect=client)
        mock.start()
        self.addCleanup(mock.stop)
        app = build_approval(mcp, approval, self.v, ["approved"], ["review-ui"],
                             browser=config, oauth_transport=transport)
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        sock.listen(128)
        port = sock.getsockname()[1]
        self.server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1",
            port=port, ssl_certfile=str(self.cert), ssl_keyfile=str(self.key),
            proxy_headers=False, access_log=False, log_level="warning"))
        self.thread = threading.Thread(target=self.server.run,
                                      kwargs={"sockets":[sock]}, daemon=True)
        self.thread.start()
        self.http = httpx.Client(base_url=f"https://127.0.0.1:{port}",
            verify=ssl.create_default_context(cafile=str(self.cert)),
            trust_env=False, timeout=10, headers={"Host":"approve.example.com"},
            follow_redirects=False)
        import time
        for _ in range(100):
            if self.server.started:
                return
            if not self.thread.is_alive():
                break
            time.sleep(.05)
        self.stop()
        raise RuntimeError("server not ready")

    def test_revoked_session_cannot_write(self):
        body = self.body(self.manifest([self.event("h1","claim","hypothesis","sample")]))
        self.start()
        try:
            self.callback(self.login())
            self.assertEqual(self.calls, ["active"])
            session = self.session()
            self.assertTrue(session["signed_in"])
            self.assertEqual(self.calls, ["active", "active"])
            before = self.v.head()
            self.state = "revoked"
            self.assertEqual(self.submit(body, session["csrf"]).status_code, 403)
            self.assertEqual(self.calls, ["active", "active", "revoked"])
            self.assertFalse(self.session()["signed_in"])
            self.assertEqual(self.v.head(), before)
        finally:
            self.stop()

    def test_unavailable_or_malformed_provider_cannot_write(self):
        body = self.body(self.manifest([self.event("h1","claim","hypothesis","sample")]))
        self.start()
        try:
            for state in ("down", "malformed"):
                with self.subTest(state=state):
                    self.state = "active"
                    self.callback(self.login())
                    session = self.session()
                    self.assertTrue(session["signed_in"])
                    before = self.v.head()
                    self.state = state
                    self.assertEqual(self.submit(body, session["csrf"]).status_code, 403)
                    self.assertEqual(self.calls[-1], state)
                    self.assertFalse(self.session()["signed_in"])
                    self.assertEqual(self.v.head(), before)
        finally:
            self.stop()

if __name__ == "__main__":
    unittest.main(verbosity=2, defaultTest="R52Browser")
