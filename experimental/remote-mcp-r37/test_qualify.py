from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path.cwd()))
from test_proposal_http import Tests as Fixture,S,token
from qualify import check

class QualifyTests(unittest.TestCase):
    setUp=Fixture.setUp
    start=Fixture.start
    stop=Fixture.stop
    def test_all_tools_and_isolation(self):
        before=self.v.head()
        self.start()
        try:
            r=check(self.http,S,token("a",scope="ctxvyr:read ctxvyr:propose"),token("b"))
            self.assertEqual(r["distinct_tools_exercised"],12)
            self.assertEqual(r["successful_tools_account_b"],11)
            self.assertTrue(r["cross_account_refusal"])
            self.assertFalse(r["authorization_code_login_observed"])
            self.assertFalse(r["production_ready"])
            self.assertEqual(before,self.v.head())
        finally:self.stop()
    def test_identical_token_refused(self):
        with self.assertRaises(ValueError):check(None,S,"same","same")
if __name__=="__main__":unittest.main(verbosity=2,defaultTest="QualifyTests")
