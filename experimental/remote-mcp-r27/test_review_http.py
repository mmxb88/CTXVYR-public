import unittest
from test_approval_http import ApprovalTests as Fixture
from test_proposal_http import Tests as MCP
from review_assets import ASSETS,CSP
class ReviewTests(unittest.TestCase):
    setUp=Fixture.setUp
    start=Fixture.start
    stop=Fixture.stop
    event=Fixture.event
    manifest=Fixture.manifest
    body=Fixture.body
    post=Fixture.post
    def test_review_assets_and_security_headers(self):
        self.start()
        try:
            for path,(_,media) in ASSETS.items():
                r=self.http.get(path)
                self.assertEqual(r.status_code,200)
                self.assertTrue(r.headers["content-type"].startswith(media))
                self.assertEqual(r.headers["content-security-policy"],CSP)
                self.assertEqual(r.headers["x-frame-options"],"DENY")
                self.assertEqual(r.headers["cache-control"],"no-store")
                self.assertEqual(r.headers["x-content-type-options"],"nosniff")
                self.assertNotIn("set-cookie",r.headers)
            self.assertEqual(self.http.get("/review/?token=example").status_code,400)
            self.assertEqual(self.http.get("/review/unknown").status_code,404)
            self.assertEqual(self.http.get("/review/",headers={"Origin":"https://wrong.example.com"}).status_code,403)
            self.assertEqual(self.http.post("/review/",json={}).status_code,405)
            self.assertEqual(self.http.post("/approval/",json={}).status_code,401)
        finally:self.stop()
        MCP.start(self)
        try:self.assertEqual(self.http.get("/review/").status_code,404)
        finally:self.stop()
    def test_review_does_not_write(self):
        before=self.v.snapshot.read_bytes();head=self.v.head()
        self.start()
        try:
            for path in ASSETS:self.assertEqual(self.http.get(path).status_code,200)
            self.assertEqual(self.v.snapshot.read_bytes(),before);self.assertEqual(self.v.head(),head)
        finally:self.stop()
if __name__=="__main__":unittest.main(verbosity=2,defaultTest="ReviewTests")
