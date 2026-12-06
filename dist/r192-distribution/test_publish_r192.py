import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import publish_r192 as p

ARCHIVE = Path(__file__).resolve().parent / p.NAME


class Test(unittest.TestCase):
    def test_exact(self):
        p.verify(ARCHIVE)

    def test_bad_hash(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / p.NAME
            f.write_bytes(b'x' * p.SIZE)
            with self.assertRaises(ValueError):
                p.verify(f)

    def test_existing_release(self):
        with patch.object(p, 'gh', return_value=json.dumps([{'tag_name': p.TAG}])) as gh:
            with self.assertRaises(ValueError):
                p.stage(ARCHIVE)
            self.assertEqual(gh.call_count, 1)

    def test_existing_tag(self):
        with patch.object(p, 'gh', side_effect=['[]', json.dumps([{'ref': 'refs/tags/' + p.TAG}])]) as gh:
            with self.assertRaises(ValueError):
                p.stage(ARCHIVE)
            self.assertEqual(gh.call_count, 2)

    def test_stage_then_verify(self):
        with patch.object(p, 'gh', side_effect=['[]', '[]', 'created']) as gh, patch.object(p, 'verify_remote', return_value='draft') as remote:
            self.assertEqual(p.stage(ARCHIVE), 'draft')
            self.assertIn('--draft', gh.call_args.args)
            remote.assert_called_once_with(True)

    def test_wrong_target(self):
        with patch.object(p, 'gh', return_value=json.dumps({'tagName':p.TAG,'isDraft':True,'isPrerelease':True,'targetCommitish':'wrong'})) as gh:
            with self.assertRaises(ValueError):
                p.publish(ARCHIVE)
            self.assertEqual(gh.call_count, 1)

    def test_publish_after_verification_only(self):
        with patch.object(p,'verify_remote', side_effect=ValueError('wrong remote hash')), patch.object(p,'gh') as gh:
            with self.assertRaises(ValueError):
                p.publish(ARCHIVE)
            gh.assert_not_called()

    def test_publish_then_readback(self):
        with patch.object(p,'verify_remote', side_effect=['draft','public']) as remote, patch.object(p,'gh') as gh:
            self.assertEqual(p.publish(ARCHIVE), 'public')
            self.assertIn('--draft=false', gh.call_args.args)
            self.assertEqual([x.args for x in remote.call_args_list], [(True,), (False,)])


if __name__ == '__main__':
    unittest.main(verbosity=2)
