import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import prepare_assistant_r192 as a


class AssistantTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.archive = self.root / 'r192.zip'
        self.archive.touch()
        self.workspace = self.root / 'new'
        self.expected = {str(i): 'hash' for i in range(114)}
        self.diagnose = Mock(return_value={'preparation_prerequisites_met': True})
        self.verify = Mock()
        self.extract = Mock(side_effect=self.make_layout)
        self.prepare = Mock(return_value=114)
        self.manifest = Mock(return_value=self.expected)
        self.inventory = Mock(return_value=self.expected | {'SHA256SUMS.txt': 'pin'})

    def make_layout(self, archive, target):
        target.mkdir()
        (target / 'prepare.py').touch()
        (target / 'kit').mkdir()
        return {'archive_verified': True, 'extraction_completed': True}

    def execute(self, cache=None):
        return a.run(self.archive, self.workspace, cache, diagnose=self.diagnose,
                     verify=self.verify, extract=self.extract, prepare=self.prepare,
                     manifest=self.manifest, inventory=self.inventory, manifest_sha='pin')

    def test_download(self):
        code, report = self.execute()
        self.assertEqual(code, 0)
        self.assertTrue(report['preparation_verified'])
        self.assertFalse(report['installation_verified'])
        self.prepare.assert_called_once_with(self.workspace / 'extracted/kit', self.workspace / 'kit', None)

    def test_cache(self):
        cache = self.root / 'cache'
        cache.mkdir()
        code, report = self.execute(cache)
        self.assertEqual(code, 0)
        self.assertEqual(report['mode'], 'cache')
        self.prepare.assert_called_once_with(self.workspace / 'extracted/kit', self.workspace / 'kit', cache)

    def test_prerequisites(self):
        self.diagnose.return_value = {'preparation_prerequisites_met': False}
        code, report = self.execute()
        self.assertEqual((code, report['failed_stage']), (3, 'diagnostics'))
        self.verify.assert_not_called()
        self.assertFalse(self.workspace.exists())

    def test_bad_archive(self):
        self.verify.side_effect = ValueError
        code, report = self.execute()
        self.assertEqual((code, report['failed_stage']), (2, 'archive_verification'))
        self.extract.assert_not_called()
        self.assertFalse(self.workspace.exists())

    def test_existing_workspace(self):
        self.workspace.mkdir()
        marker = self.workspace / 'keep'
        marker.touch()
        code, report = self.execute()
        self.assertEqual((code, report['failed_stage']), (2, 'paths'))
        self.assertTrue(marker.exists())
        self.verify.assert_not_called()

    def test_unsafe_parent(self):
        self.root.chmod(0o777)
        try:
            code, report = self.execute()
            self.assertEqual((code, report['failed_stage']), (2, 'paths'))
            self.verify.assert_not_called()
        finally:
            self.root.chmod(0o700)

    def test_failed_extraction(self):
        self.extract.side_effect = OSError
        code, report = self.execute()
        self.assertEqual((code, report['failed_stage']), (2, 'extraction'))
        self.prepare.assert_not_called()

    def test_ambiguous_layout(self):
        def ambiguous(archive, target):
            result = self.make_layout(archive, target)
            (target / 'kit/prepare.py').touch()
            return result
        self.extract.side_effect = ambiguous
        code, report = self.execute()
        self.assertEqual((code, report['failed_stage']), (2, 'layout'))
        self.prepare.assert_not_called()

    def test_preparation_failure(self):
        self.prepare.side_effect = ValueError
        code, report = self.execute()
        self.assertEqual((code, report['failed_stage']), (2, 'dependency_preparation'))
        self.manifest.assert_not_called()

    def test_wrong_count(self):
        self.prepare.return_value = 113
        code, report = self.execute()
        self.assertEqual((code, report['failed_stage']), (2, 'dependency_preparation'))
        self.inventory.assert_not_called()

    def test_final_mismatch(self):
        self.inventory.return_value = {}
        code, report = self.execute()
        self.assertEqual((code, report['failed_stage']), (2, 'final_inventory'))
        self.assertFalse(report['preparation_verified'])

    def test_root_cli_refused(self):
        with patch.object(a.sys, 'platform', 'linux'), patch.object(a.os, 'geteuid', return_value=0):
            self.assertEqual(a.main([str(self.archive), str(self.workspace), '--download']), 3)
        self.assertFalse(self.workspace.exists())


if __name__ == '__main__':
    unittest.main()
