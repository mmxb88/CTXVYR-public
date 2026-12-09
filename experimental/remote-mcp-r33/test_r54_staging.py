"""Startup configuration checks; no network or production credentials."""
import json
from pathlib import Path
from unittest import TestCase, IsolatedAsyncioTestCase, main
from unittest.mock import patch, MagicMock, AsyncMock
from staging import load, verify_server_certificate, preflight
from test_r50_provider import ISS, API, JWKS, INTROSPECT, S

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
class CertificateTests(TestCase):
    def test_real_certificate_key_hostname_and_expiry(self):
        import ssl
        import tempfile
        from datetime import datetime, timezone, timedelta
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.x509.oid import NameOID
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            cert_path=root/"cert.pem"
            key_path=root/"key.pem"
            key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
            other=rsa.generate_private_key(public_exponent=65537,key_size=2048)
            name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"mcp.example.invalid")])
            now=datetime.now(timezone.utc)
            def cert(host,expiry):
                leaf=(x509.CertificateBuilder().subject_name(name).issuer_name(name)
                      .public_key(key.public_key()).serial_number(x509.random_serial_number())
                      .not_valid_before(now-timedelta(days=2)).not_valid_after(expiry)
                      .add_extension(x509.SubjectAlternativeName([x509.DNSName(host)]),critical=False)
                      .sign(key,hashes.SHA256()))
                cert_path.write_bytes(leaf.public_bytes(serialization.Encoding.PEM))
                cert_path.chmod(0o600)
            def private_key(k):
                key_path.write_bytes(k.private_bytes(serialization.Encoding.PEM,
                    serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
                key_path.chmod(0o600)
            cert("mcp.example.invalid",now+timedelta(days=1))
            private_key(key)
            verify_server_certificate(cert_path,key_path,API)
            private_key(other)
            with self.assertRaises(ssl.SSLError):
                verify_server_certificate(cert_path,key_path,API)
            private_key(key)
            for host,expiry in (("other.example.invalid",now+timedelta(days=1)),
                                ("mcp.example.invalid",now-timedelta(days=1))):
                cert(host,expiry)
                with self.assertRaises(ValueError):
                    verify_server_certificate(cert_path,key_path,API)

class PreflightTests(IsolatedAsyncioTestCase):
    async def test_preflight_is_not_service_admission(self):
        vault=MagicMock()
        with patch("staging.verify_server_certificate") as cert, \
             patch("provider_probe.probe",new_callable=AsyncMock) as probe, \
             patch("staging.uvicorn.run") as serve:
            probe.return_value={"issuer_verified":True,"pkce_s256_advertised":True,
                                "usable_rs256_keys":1}
            result=await preflight(S,vault,["mcp-client"],Path("/cert"),Path("/key"))
            self.assertEqual(result["status"],"PREFLIGHT_ONLY")
            self.assertTrue(result["vault_opened"])
            for name in ("service_started","public_deployment_authorized","live_login_verified",
                         "revocation_verified","stripe_verified","approval_configuration_checked"):
                self.assertIs(result[name],False)
            cert.assert_called_once()
            vault.session.assert_called_once_with()
            probe.assert_awaited_once_with(S)
            serve.assert_not_called()
    async def test_incomplete_approval_and_failed_metadata_refused(self):
        vault=MagicMock()
        with patch("staging.verify_server_certificate"), \
             patch("provider_probe.probe",new_callable=AsyncMock) as probe:
            with self.assertRaises(ValueError):
                await preflight(S,vault,["mcp-client"],Path("/cert"),Path("/key"),
                                approval_path=Path("/approval"))
            vault.session.assert_not_called()
            probe.assert_not_awaited()
            probe.return_value={"issuer_verified":True,"pkce_s256_advertised":True,
                                "usable_rs256_keys":0}
            with self.assertRaises(ValueError):
                await preflight(S,vault,["mcp-client"],Path("/cert"),Path("/key"))

if __name__=="__main__":
    main(verbosity=2)
