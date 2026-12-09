"""R53: process interruption around the durable vault commit point (Linux)."""
import multiprocessing
import os
import unittest
from unittest.mock import patch

import anchored_vault
from anchored_vault import AnchoredVault, atomic
from test_proposal_http import Tests as Fixture


class RecoveryTests(unittest.TestCase):
    setUp = Fixture.setUp

    def reopen(self):
        return AnchoredVault(self.v.directory, self.v.runtime, self.v.keys,
                             self.v.anchor_dir, self.v.initial)

    def names(self, vault):
        with vault.session() as catalog:
            return {project["slug"] for project in catalog.list(self.a)}

    def crash_write(self, after_anchor, rotate=False):
        # Separate process, actual abrupt exit, no Python unwinding or cleanup.
        original_atomic = anchored_vault.atomic
        def child():
            def interrupt(path, data):
                if path == self.v.anchor:
                    if after_anchor:
                        original_atomic(path, data)
                    os._exit(73)
                original_atomic(path, data)
            with patch("anchored_vault.atomic", side_effect=interrupt):
                if rotate:
                    self.v.rotate("second")
                else:
                    with self.v.session(write=True) as catalog:
                        catalog.create(self.a, "recovered")
            os._exit(74)
        process = multiprocessing.get_context("fork").Process(target=child)
        process.start()
        try:
            process.join(15)
            self.assertFalse(process.is_alive(), "crash simulation timed out")
            self.assertEqual(process.exitcode, 73)
        finally:
            if process.is_alive():
                process.kill()
                process.join(5)
            process.close()

    def test_interrupted_before_anchor_preserves_old_state(self):
        before = self.v.head()
        old_names = self.names(self.v)
        self.crash_write(False)
        self.assertTrue(self.v.pending.exists())
        self.assertTrue(self.v.workspace_path.exists())
        fresh = self.reopen()
        self.assertEqual(fresh.head(), before)
        self.assertEqual(self.names(fresh), old_names)
        self.assertFalse(fresh.pending.exists())
        self.assertFalse(fresh.workspace_path.exists())
        self.assertEqual(fresh.head(), before)

    def test_interrupted_after_anchor_recovers_committed_state(self):
        before = self.v.head()
        old_names = self.names(self.v)
        self.crash_write(True)
        fresh = self.reopen()
        self.assertEqual(fresh.head()["generation"], before["generation"] + 1)
        self.assertTrue(fresh.pending.exists())
        self.assertEqual(self.names(fresh), old_names | {"recovered"})
        self.assertFalse(fresh.pending.exists())
        self.assertFalse(fresh.workspace_path.exists())
        self.assertEqual(self.names(self.reopen()), old_names | {"recovered"})

    def test_cleanup_is_scoped_and_refuses_symlink(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory(dir=self.v.runtime, prefix="other-vault-") as d:
            other = Path(d)
            marker = other / "keep"
            marker.write_text("synthetic unrelated data")
            self.crash_write(False)
            self.names(self.reopen())
            self.assertFalse(self.v.workspace_path.exists())
            self.assertEqual(marker.read_text(), "synthetic unrelated data")
            self.v.workspace_path.symlink_to(other, target_is_directory=True)
            try:
                with self.assertRaises(ValueError):
                    self.names(self.reopen())
                self.assertEqual(marker.read_text(), "synthetic unrelated data")
            finally:
                self.v.workspace_path.unlink()

    def test_interrupted_key_rotation(self):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        new_key = self.v.keys / "second.key"
        new_key.write_bytes(AESGCM.generate_key(bit_length=256))
        new_key.chmod(0o600)
        before = self.v.head()
        names = self.names(self.v)
        self.crash_write(False, rotate=True)
        fresh = self.reopen()
        self.assertEqual(self.names(fresh), names)
        self.assertEqual(fresh.head(), before)
        self.crash_write(True, rotate=True)
        fresh = self.reopen()
        self.assertEqual(fresh.head()["key_id"], "second")
        self.assertEqual(fresh.head()["generation"], before["generation"] + 1)
        self.assertEqual(self.names(fresh), names)
        self.assertFalse(fresh.pending.exists())
        self.assertFalse(fresh.workspace_path.exists())

    def test_duplicate_anchor_member_refused(self):
        before = self.v.anchor.read_bytes()
        malformed = before.strip()[:-1] + b',"generation":1}'
        atomic(self.v.anchor, malformed)
        try:
            with self.assertRaises(ValueError):
                self.names(self.reopen())
            self.assertEqual(self.v.anchor.read_bytes(), malformed)
            self.assertFalse(self.v.workspace_path.exists())
        finally:
            atomic(self.v.anchor, before)

    def test_rolled_back_ciphertext_fails_closed(self):
        old = self.v.snapshot.read_bytes()
        with self.v.session(write=True) as catalog:
            catalog.create(self.a, "recovered")
        committed = self.v.head()
        atomic(self.v.snapshot, old)
        fresh = self.reopen()
        with self.assertRaises(ValueError):
            self.names(fresh)
        self.assertEqual(fresh.head(), committed)
        with self.assertRaises(FileExistsError):
            fresh.initialize()
        self.assertEqual(fresh.snapshot.read_bytes(), old)

if __name__ == "__main__":
    unittest.main(verbosity=2, defaultTest="RecoveryTests")
