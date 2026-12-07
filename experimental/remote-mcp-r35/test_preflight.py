"""Local preflight integration: real encrypted vault and synthetic TLS/config files."""
import json
import os
from pathlib import Path
import sys
import unittest
from datetime import datetime,timezone,timedelta
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from preflight import inspect
SOURCE=Path.cwd().resolve()
sys.path.insert(0,str(SOURCE))
from test_proposal_http import Tests as Fixture

class PreflightTests(unittest.TestCase):
    setUp=Fixture.setUp
    def private(self,name,data):
        p=self.root/name
        p.write_bytes(data);p.chmod(0o600);return p
    def config(self,name,data):
        return self.private(name,json.dumps(data).encode())
    def tls(self,host):
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        subject=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,host)])
        now=datetime.now(timezone.utc)
        cert=(x509.CertificateBuilder().subject_name(subject).issuer_name(subject).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=1)).not_valid_after(now+timedelta(hours=1)).add_extension(x509.SubjectAlternativeName([x509.DNSName(host)]),critical=False).sign(key,hashes.SHA256()))
        return (self.private(host+".crt",cert.public_bytes(serialization.Encoding.PEM)),self.private(host+".key",key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())))
    def inputs(self):
        c=self.config("mcp.json",{"issuer":"https://tenant.example.com/","resource":"https://ctxvyr.example.com/mcp/","vault":str(self.v.directory),"runtime":str(self.v.runtime),"key_dir":str(self.v.keys),"anchor_dir":str(self.v.anchor_dir),"initial_key_id":"first","approved_clients":["approved"]})
        a=self.config("approval.json",{"resource":"https://approve.example.com/approval/","approved_clients":["review-ui"]})
        b=self.config("browser.json",{"client_id":"review-ui","authorization_endpoint":"https://tenant.example.com/authorize","token_endpoint":"https://tenant.example.com/oauth/token","resource_parameter":"resource"})
        k=self.private("stripe-key",b"sk_test_syntheticOnly")
        s=self.private("stripe-secret",b"whsec_syntheticSecret123456")
        bill=self.config("billing.json",{"origin":"https://billing.example.com/","price":"price_sandbox","key_file":str(k),"secret_file":str(s)})
        pairs=[self.tls(h) for h in ["ctxvyr.example.com","approve.example.com","billing.example.com"]]
        return [SOURCE,c,a,b,bill,pairs,[8765,8766,8767]]
    def test_valid_configuration_is_read_only(self):
        args=self.inputs();before=self.v.head()
        r=inspect(*args)
        self.assertTrue(r["local_configuration_verified"])
        self.assertEqual(r["sandbox_price_configured"],"price_sandbox")
        self.assertFalse(r["access_gate_configuration_verified"])
        for field in ("external_oauth_verified","stripe_sandbox_verified","public_https_verified","production_ready"):self.assertFalse(r[field])
        self.assertEqual(before,self.v.head())
    def test_conflicting_configuration_refused(self):
        args=self.inputs();before=self.v.head()
        with self.assertRaises(ValueError):inspect(*args[:-1],[8765,8765,8767])
        with self.assertRaises(ValueError):inspect(*args[:-2],[args[-2][1],args[-2][0],args[-2][2]],args[-1])
        p=args[4];d=json.loads(p.read_text());d["origin"]="https://approve.example.com/";p.write_text(json.dumps(d))
        with self.assertRaises(ValueError):inspect(*args)
        self.assertEqual(before,self.v.head())
if __name__=="__main__":unittest.main(verbosity=2,defaultTest="PreflightTests")
