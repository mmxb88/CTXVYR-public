"""Startup configuration checks; no network or production credentials."""
import json
from pathlib import Path
from unittest import TestCase, main
from unittest.mock import patch
from staging import load
from test_r50_provider import ISS, API, JWKS, INTROSPECT

class StagingTests(TestCase):
    def config(self):
        return dict(issuer=ISS,resource=API,vault="/var/lib/ctxvyr/vault",
            runtime="/run/ctxvyr",key_dir="/var/lib/ctxvyr/keys",
            anchor_dir="/var/lib/ctxvyr/anchor",initial_key_id="first",
            approved_clients=["mcp-client"],oauth_provider=dict(
            approved_jwks=JWKS,discovery="oidc",introspection=INTROSPECT,
            introspection_client="mcp-verifier",
            introspection_secret_file="/var/lib/ctxvyr/mcp-secret"))
    def load_config(self, config, secret=b"synthetic-mcp-secret"):
        with patch("staging.read_private",return_value=json.dumps(config).encode()), \
             patch("vault.read_private",return_value=secret), \
             patch("staging.AnchoredVault") as vault:
            try:
                return load(Path("/var/lib/ctxvyr/config.json"))
            except Exception:
                vault.assert_not_called()
                raise
    def test_private_secret_validated_before_storage_admission(self):
        settings, _, clients=self.load_config(self.config())
        self.assertEqual(settings.introspection_client,"mcp-verifier")
        self.assertEqual(clients,["mcp-client"])
        for secret in (b"",b"short",b"invalid secret with spaces"):
            with self.subTest(secret=secret),self.assertRaises(ValueError):
                self.load_config(self.config(),secret)
    def test_duplicate_or_introspection_client_refused(self):
        for clients in (["mcp-client","mcp-client"],["mcp-verifier"]):
            with self.subTest(clients=clients),self.assertRaises(ValueError):
                self.load_config(self.config()|{"approved_clients":clients})
    def test_legacy_profile_retained(self):
        c=self.config()
        del c["oauth_provider"]
        c["issuer"]="https://legacy.example.invalid/"
        settings, _, clients=self.load_config(c,b"")
        self.assertIsNone(settings.introspection)
        self.assertEqual(clients,["mcp-client"])
    def test_path_issuer_requires_provider_pins(self):
        c=self.config()
        del c["oauth_provider"]
        with self.assertRaises(ValueError):
            self.load_config(c)
if __name__=="__main__":
    main(verbosity=2)
