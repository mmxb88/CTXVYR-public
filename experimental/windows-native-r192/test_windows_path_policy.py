import unittest
import windows_path_policy as p


class PathPolicy(unittest.TestCase):
    def test_absolute(self):
        self.assertEqual(p.components('c:\\Safe\\file.txt'), ('C:\\', ('Safe', 'file.txt')))

    def test_root(self):
        self.assertEqual(p.components('C:\\'), ('C:\\', ()))

    def test_ambiguous_paths(self):
        for path in ['C:relative', 'relative', '\\\\host\\share\\file', '\\\\?\\C:\\x', '\\\\.\\C:\\x', 'C:/x', 'C:\\a\\..\\x', 'C:\\a\\.\\x', 'C:\\a\\\\x', 'C:\\x\\', 'C:\\x. ', 'C:\\x.', 'C:\\ x', 'C:\\x:stream', 'C:\\Program Files', 'C:\\NUL .txt', 'C:\\x*', 'C:\\PROGRA~1', 'C:\\é', 'C:\\x\n']:
            with self.subTest(path=path), self.assertRaises(ValueError):
                p.components(path)

    def test_devices(self):
        for name in ['NUL', 'con.txt', 'COM1.log', 'COM0', 'LPT9', 'LPT0', 'CONIN$', 'CONOUT$', 'COM¹']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                p.components('C:\\safe\\' + name)

    def test_long(self):
        with self.assertRaises(ValueError):
            p.components('C:\\' + 'a' * 240)

    def test_child(self):
        self.assertEqual(p.child_path('C:\\safe', 'c:\\safe\\a.txt'), 'C:\\safe\\a.txt')

    def test_not_child(self):
        for path in ['C:\\safe', 'C:\\safely\\x', 'D:\\safe\\x', 'C:\\SAFE\\x']:
            with self.subTest(path=path), self.assertRaises(ValueError):
                p.child_path('C:\\safe', path)

    def test_attributes(self):
        self.assertEqual(p.attribute_gate(0x10), {'directory': True, 'filesystem_trust_verified': False})
        self.assertFalse(p.attribute_gate(0x80)['directory'])

    def test_unsafe_attributes(self):
        for value in [0, -1, 0xffffffff, 0x410, 0x40, True, None]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                p.attribute_gate(value)


if __name__ == '__main__':
    unittest.main()
