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

    def crash_write(self, after_anchor):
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
        fresh = self.reopen()
        self.assertEqual(fresh.head(), before)
        self.assertEqual(self.names(fresh), old_names)
        self.assertFalse(fresh.pending.exists())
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
        self.assertEqual(self.names(self.reopen()), old_names | {"recovered"})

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
