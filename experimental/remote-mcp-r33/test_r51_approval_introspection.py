"""R51 synthetic checks; genuine Keycloak qualification is separate."""
import time
import json
from pathlib import Path
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import patch
from urllib.parse import parse_qs

import httpx
import jwt
from approval import ApprovalSettings, approval_clients, load_approval
from external_oauth import Settings, Verifier, Refused, introspection_active
from test_r50_provider import ISS, API, JWKS, INTROSPECT, KEY, PUBLIC

RESOURCE = "https://approve.example.invalid/approval/"
MCP = Settings(ISS, API, JWKS, "oidc", INTROSPECT,
               "mcp-verifier", Path("/var/lib/ctxvyr/mcp-secret"))

def approval(**overrides):
    opts = MCP.provider_options() | {
        "introspection_client": RESOURCE,
        "introspection_secret_file": Path("/var/lib/ctxvyr/approval-secret")
    } | overrides
    return ApprovalSettings(ISS, RESOURCE, **opts)

class R51Configuration(TestCase):
    def test_separate_credentials(self):
        self.assertEqual(approval_clients(MCP, approval(), ["mcp-client"],
                                         ["browser-client"]), {"browser-client"})
        for changes in (
            {"introspection_client": "mcp-verifier"},
            {"introspection_client": "approval-verifier"},
            {"introspection_secret_file": MCP.introspection_secret_file},
            {"approved_jwks": ISS + "/other"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                approval_clients(MCP, approval(**changes), ["mcp-client"],
                                 ["browser-client"])
        with self.assertRaises(ValueError):
            approval_clients(MCP, approval(), ["mcp-client"], [RESOURCE])
        with self.assertRaises(ValueError):
            approval(introspection_client="https://wrong.example.invalid/approval/")

    def test_private_configuration_separate_values(self):
        config = {"resource": RESOURCE, "approved_clients": ["browser-client"],
                  "introspection_client": RESOURCE,
                  "introspection_secret_file": "/var/lib/ctxvyr/approval-secret"}
        def load(data, mcp_secret, approval_secret):
            with patch("approval.read_private", return_value=json.dumps(data).encode()), \
                 patch("vault.read_private", side_effect=[mcp_secret, approval_secret]):
                return load_approval(Path("/var/lib/ctxvyr/approval.json"), MCP, ["mcp-client"])
        first = b"synthetic-mcp-secret"
        second = b"synthetic-approval-secret"
        settings, clients = load(config, first, second)
        self.assertEqual(settings.introspection_client, RESOURCE)
        self.assertEqual(clients, {"browser-client"})
        for bad in (first, first + b"\n", b"short"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                load(config, first, bad)
        for key in ("introspection_client", "introspection_secret_file"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                load({k:v for k,v in config.items() if k != key}, first, second)

class R51Introspection(IsolatedAsyncioTestCase):
    async def test_exact_uri_sent_in_form_not_raw_basic(self):
        calls = []
        async def handler(request):
            calls.append(request)
            self.assertEqual(str(request.url), INTROSPECT)
            self.assertNotIn("authorization", request.headers)
            self.assertEqual(parse_qs(request.content.decode("ascii")), {
                "token": ["synthetic-token"],
                "token_type_hint": ["access_token"],
                "client_id": [RESOURCE],
                "client_secret": ["synthetic-secret-only"],
            })
            return httpx.Response(200, json={"active": True, "sub": "alpha",
                                            "client_id": "browser-client"})
        real_client = httpx.AsyncClient
        def client(**kwargs):
            self.assertFalse(kwargs["follow_redirects"])
            self.assertFalse(kwargs["trust_env"])
            self.assertTrue(kwargs["verify"])
            return real_client(transport=httpx.MockTransport(handler), **kwargs)
        with patch("vault.read_private", return_value=b"synthetic-secret-only"), \
             patch("external_oauth.httpx.AsyncClient", side_effect=client):
            self.assertTrue(await introspection_active(approval(), "synthetic-token",
                             {"sub":"alpha", "client_id":"browser-client"}))
        self.assertEqual(len(calls), 1)

    async def test_exact_signed_audience_and_per_use_activity(self):
        calls = []
        async def loader(settings):
            return {"keys": [PUBLIC]}
        async def active(settings, token, claims):
            calls.append(claims["aud"])
            return len(calls) == 1
        verifier = Verifier(approval(), loader=loader,
                            required_scope="ctxvyr:approve",
                            strict_audience=True, active_check=active)
        def token(aud):
            now = int(time.time())
            return jwt.encode({"iss": ISS, "aud": aud, "sub": "alpha",
                               "client_id": "browser-client", "iat": now,
                               "exp": now+60, "scope": "ctxvyr:approve",
                               "jti": "r51-synthetic"}, KEY, algorithm="RS256",
                              headers={"typ":"at+jwt", "kid":"r50"})
        for aud in (API, [RESOURCE, API], [RESOURCE, "mcp-verifier"]):
            with self.assertRaises(Refused):
                await verifier.verify(token(aud))
        self.assertEqual(calls, [])
        signed = token(RESOURCE)
        await verifier.verify(signed)
        with self.assertRaises(Refused):
            await verifier.verify(signed)
        self.assertEqual(calls, [RESOURCE, RESOURCE])
