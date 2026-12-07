import base64
import json
import os
from pathlib import Path
import unittest
import uuid
from test_supervisor import SupervisorTests as Fixture
from tunnel_config import build,generate

class TunnelTests(unittest.TestCase):
    setUp=Fixture.setUp
    private=Fixture.private
    config=Fixture.config
    tls=Fixture.tls
    inputs=Fixture.inputs
    supervisor=Fixture.supervisor
    def creds(self,tunnel):
        return self.private("tunnel.json",json.dumps({"TunnelID":tunnel,"AccountTag":"a"*32,"TunnelSecret":base64.b64encode(b"x"*32).decode()}).encode())
    def test_real_origin_checks_and_private_output(self):
        s=self.supervisor();t=str(uuid.uuid4());c=self.creds(t);out=self.root/"cloudflared.yml"
        with self.assertRaises(OSError):generate(s,t,c,out)
        self.assertFalse(out.exists())
        with s.running():
            result=generate(s,t,c,out)
            self.assertTrue(result["local_https_verified"]);self.assertFalse(result["tunnel_started"]);self.assertFalse(result["public_https_verified"])
            d=json.loads(out.read_text());self.assertEqual(d["tunnel"],t)
            self.assertEqual(d["ingress"][-1],{"service":"http_status:404"})
            for i,r in enumerate(d["ingress"][:-1]):
                self.assertEqual(r["hostname"],s.hosts[i]);self.assertEqual(r["service"],"https://127.0.0.1:"+str(s.ports[i]))
                o=r["originRequest"];self.assertFalse(o["noTLSVerify"]);self.assertEqual(o["originServerName"],s.hosts[i]);self.assertEqual(o["httpHostHeader"],s.hosts[i]);self.assertEqual(o["caPool"],str(s.cas[i]))
            self.assertEqual(out.stat().st_mode&0o777,0o600)
            self.assertNotIn("TunnelSecret",out.read_text())
            before=out.read_bytes()
            with self.assertRaises(FileExistsError):generate(s,t,c,out)
            self.assertEqual(before,out.read_bytes())
    def test_invalid_credentials_and_routes(self):
        s=self.supervisor();s.setup();t=str(uuid.uuid4());c=self.creds(t)
        for hosts,ports in [(s.hosts,[8765,8765,8767]),(["*.example.com",*s.hosts[1:]],s.ports),([s.hosts[0]]*3,s.ports)]:
            with self.assertRaises(ValueError):build(t,c,hosts,ports,s.cas)
        with self.assertRaises(ValueError):build(str(uuid.uuid4()),c,s.hosts,s.ports,s.cas)
        c.chmod(0o644)
        with self.assertRaises(ValueError):build(t,c,s.hosts,s.ports,s.cas)
if __name__=="__main__":unittest.main(verbosity=2,defaultTest="TunnelTests")
