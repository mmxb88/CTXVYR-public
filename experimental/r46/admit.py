"""R46: inspect an R44 acquisition bundle, without extracting or executing it."""
import base64
import hashlib
import json
import re
import stat
import tarfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

FILES = {"package.json", "package-lock.json", "upstream.json", "node-version.txt",
         "npm-version.txt", "npm-cache.tar.gz", "provenance.txt"}
PACKAGE = "@modelcontextprotocol/inspector-cli"
VERSION = "1.0.8"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_json(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            require(key not in obj, "duplicate JSON key")
            obj[key] = value
        return obj
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def inspect_bundle(root):
    root = Path(root)
    require({p.name for p in root.iterdir()} == FILES | {"SHA256SUMS.txt"}, "unexpected bundle inventory")
    for p in root.iterdir():
        require(stat.S_ISREG(p.lstat().st_mode), "not a regular file")
    manifest = {}
    for line in (root / "SHA256SUMS.txt").read_text().splitlines():
        m = re.fullmatch(r"([a-f0-9]{64})  ([A-Za-z0-9._-]+)", line)
        require(m is not None, "invalid manifest line")
        digest, name = m.groups()
        require(name in FILES and name not in manifest, "unexpected or duplicate entry")
        manifest[name] = digest
    require(set(manifest) == FILES, "incomplete manifest")
    for name, digest in manifest.items():
        with (root / name).open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == digest, "checksum mismatch: " + name)
    project = read_json(root / "package.json")
    require(project.get("dependencies") == {PACKAGE: VERSION}, "unexpected direct dependencies")
    require(not project.get("scripts"), "unexpected project lifecycle scripts")
    lock = read_json(root / "package-lock.json")
    require(lock.get("lockfileVersion") == 3, "unsupported lockfile")
    packages = lock["packages"]
    require(packages[""].get("dependencies") == {PACKAGE: VERSION}, "root lock mismatch")
    pinned = packages["node_modules/" + PACKAGE]
    upstream = read_json(root / "upstream.json")
    require(pinned["version"] == upstream["version"] == VERSION, "version mismatch")
    require(pinned["integrity"] == upstream["dist.integrity"], "upstream integrity mismatch")
    require(pinned["resolved"] == upstream["dist.tarball"], "upstream URL mismatch")
    for name, meta in packages.items():
        if not name:
            continue
        require(name.startswith("node_modules/") and ".." not in PurePosixPath(name).parts, "invalid lock path")
        url = urlsplit(meta["resolved"])
        require(url.scheme == "https" and url.netloc == "registry.npmjs.org", "non-registry dependency")
        integrity = meta["integrity"]
        require(integrity.startswith("sha512-"), "unsupported SRI")
        require(len(base64.b64decode(integrity[7:], validate=True)) == 64, "invalid SRI length")
        require(not meta.get("link"), "linked dependency")
    seen = set()
    with tarfile.open(root / "npm-cache.tar.gz", "r:gz") as tar:
        for member in tar:
            path = PurePosixPath(member.name)
            require(not path.is_absolute() and path.parts and path.parts[0] == "npm-cache" and ".." not in path.parts, "unsafe archive path")
            require(member.isdir() or member.isfile(), "unsafe archive member type")
            require(path not in seen, "duplicate archive path")
            seen.add(path)
    require(any(p.parts[:2] == ("npm-cache", "_cacache") for p in seen), "cache missing")
    return {"status": "STRUCTURE_VERIFIED", "dependencies": len(packages) - 1,
            "archive_members": len(seen), "client_executed": False,
            "offline_install_verified": False}


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        sys.exit("usage: python admit.py R44-bundle-directory")
    print(json.dumps(inspect_bundle(sys.argv[1]), sort_keys=True))
