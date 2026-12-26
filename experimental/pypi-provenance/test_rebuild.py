import hashlib
import unittest
from rebuild import RECORD, digest, load, rebuild


def fixture():
    src = b'print(1)\n'
    return {'aco/cli.py': src, RECORD: (f'aco/cli.py,{digest(src)},{len(src)}\n{RECORD},,\n').encode()}


def check(raw):
    return load(raw, hashlib.sha256(raw).hexdigest())


class Tests(unittest.TestCase):
    def test_deterministic(self):
        f = fixture()
        self.assertEqual(rebuild(f), rebuild(dict(reversed(list(f.items())))))
        self.assertEqual(check(rebuild(f)), f)

    def test_corrupt(self):
        f = fixture()
        f['aco/cli.py'] = b'wrong'
        with self.assertRaises(ValueError):
            check(rebuild(f))

    def test_unrecorded(self):
        f = fixture()
        f['other.py'] = b'x'
        with self.assertRaises(ValueError):
            check(rebuild(f))

    def test_traversal(self):
        f = fixture()
        f['../evil.py'] = b'x'
        with self.assertRaises(ValueError):
            check(rebuild(f))

    def test_wrong_identity(self):
        with self.assertRaises(ValueError):
            load(rebuild(fixture()), '0' * 64)


if __name__ == '__main__':
    unittest.main()
