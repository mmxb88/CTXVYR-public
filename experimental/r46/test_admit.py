import base64
import hashlib
import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path
from admit import FILES, PACKAGE, VERSION, inspect_bundle


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.meta = {"version": VERSION, "integrity": "sha512-" + base64.b64encode(bytes(64)).decode(), "resolved": "https://registry.npmjs.org/example.tgz"}
        self.write("package.json", {"dependencies": {PACKAGE: VERSION}})
        self.lock = {"lockfileVersion": 3, "packages": {"": {"dependencies": {PACKAGE: VERSION}}, "node_modules/" + PACKAGE: self.meta}}
        self.write("package-lock.json", self.lock)
        self.write("upstream.json", {"version": VERSION, "dist.integrity": self.meta["integrity"], "dist.tarball": self.meta["resolved"]})
        for name in ("node-version.txt", "npm-version.txt", "provenance.txt"):
            (self.root / name).write_text("synthetic")
        self.archive()
        self.seal()

    def write(self, name, obj):
        (self.root / name).write_text(json.dumps(obj))

    def seal(self):
        (self.root / "SHA256SUMS.txt").write_text("".join(hashlib.sha256((self.root / f).read_bytes()).hexdigest() + "  " + f + "\n" for f in sorted(FILES)))

    def archive(self, name="npm-cache/_cacache/test", link=False):
        with tarfile.open(self.root / "npm-cache.tar.gz", "w:gz") as t:
            m = tarfile.TarInfo(name)
            if link:
                m.type, m.linkname = tarfile.SYMTYPE, "/etc/passwd"
                t.addfile(m)
            else:
                m.size = 1
                t.addfile(m, io.BytesIO(b"x"))

    def reject(self):
        with self.assertRaises(ValueError):
            inspect_bundle(self.root)

    def test_valid(self):
        self.assertEqual(inspect_bundle(self.root)["status"], "STRUCTURE_VERIFIED")

    def test_tamper(self):
        (self.root / "provenance.txt").write_text("changed")
        self.reject()

    def test_extra(self):
        (self.root / "extra").touch()
        self.reject()

    def test_duplicate_manifest(self):
        p = self.root / "SHA256SUMS.txt"
        p.write_text(p.read_text() * 2)
        self.reject()

    def test_wrong_version(self):
        self.meta["version"] = "1.0.9"
        self.write("package-lock.json", self.lock)
        self.seal()
        self.reject()

    def test_untrusted_registry(self):
        self.lock["packages"]["node_modules/other"] = dict(self.meta, resolved="https://example.com/file.tgz")
        self.write("package-lock.json", self.lock)
        self.seal()
        self.reject()

    def test_invalid_sri(self):
        self.lock["packages"]["node_modules/other"] = dict(self.meta, integrity="sha512-YQ==")
        self.write("package-lock.json", self.lock)
        self.seal()
        self.reject()

    def test_archive_escape(self):
        self.archive("npm-cache/../outside")
        self.seal()
        self.reject()

    def test_archive_symlink(self):
        self.archive(link=True)
        self.seal()
        self.reject()

    def test_missing_cache(self):
        self.archive("npm-cache/other")
        self.seal()
        self.reject()

    def test_duplicate_json(self):
        (self.root / "package.json").write_text('{"dependencies":{},"dependencies":{}}')
        self.seal()
        self.reject()

    def test_project_scripts(self):
        self.write("package.json", {"dependencies": {PACKAGE: VERSION}, "scripts": {"install": "bad"}})
        self.seal()
        self.reject()


if __name__ == "__main__":
    unittest.main()
