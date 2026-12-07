import ctypes as c
import os
import pathlib
import subprocess
import tempfile
import unittest
from ctypes import wintypes as w
from contextlib import ExitStack

import windows_acl_probe as p
import windows_handle_probe as h


@unittest.skipUnless(os.name == 'nt', 'native Windows required')
class NativeACL(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='r192acl-', dir=os.environ.get('RUNNER_TEMP'))
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name).resolve()
        self.file = self.root / 'sample.txt'
        self.file.write_bytes(b'synthetic')

    def test_owner_and_descriptor(self):
        result = p.inspect_file(str(self.file))
        self.assertRegex(result['owner_sid'], r'^S-1-\d+(?:-\d+)+$')
        self.assertTrue(result['dacl_present'])
        self.assertIn('O:', result['security_descriptor_sddl'])
        self.assertIn('D:', result['security_descriptor_sddl'])
        self.assertFalse(result['effective_access_verified'])
        self.assertFalse(result['filesystem_trust_verified'])
        self.assertFalse(result['owner_matches_expected'])

    def test_matching_owner(self):
        sid = p.inspect_file(str(self.file))['owner_sid']
        self.assertTrue(p.inspect_file(str(self.file), sid)['owner_matches_expected'])

    def test_wrong_owner(self):
        sid = p.inspect_file(str(self.file))['owner_sid']
        other = 'S-1-1-0' if sid != 'S-1-1-0' else 'S-1-5-18'
        with self.assertRaises(ValueError):
            p.inspect_file(str(self.file), other)

    def test_identity_stable(self):
        a = p.inspect_file(str(self.file))
        b = p.inspect_file(str(self.file))
        self.assertEqual((a['volume_serial'],a['file_index']), (b['volume_serial'],b['file_index']))

    def test_hardlink(self):
        alias = self.root / 'alias.txt'
        os.link(self.file, alias)
        for item in (alias, self.file):
            with self.subTest(item=item), self.assertRaises(ValueError):
                p.inspect_file(str(item))

    def test_directory(self):
        with self.assertRaises(ValueError):
            p.inspect_file(str(self.root))

    def test_missing(self):
        with self.assertRaises(OSError):
            p.inspect_file(str(self.root / 'missing.txt'))

    def test_junction(self):
        target = self.root / 'target'
        target.mkdir()
        junction = self.root / 'junction'
        r = subprocess.run(['cmd.exe','/d','/c','mklink','/J',str(junction),str(target)],
                           capture_output=True,text=True,timeout=15)
        self.assertEqual(r.returncode,0,r.stderr)
        self.addCleanup(os.rmdir,junction)
        with self.assertRaises(ValueError):
            p.inspect_file(str(junction))

    def test_null_dacl(self):
        # Deliberately insecure DACL only on this disposable test fixture.
        a, k = p.security_api()
        set_security = a.SetSecurityInfo
        set_security.argtypes = [w.HANDLE,w.DWORD,w.DWORD,c.c_void_p,c.c_void_p,c.c_void_p,c.c_void_p]
        set_security.restype = w.DWORD
        api = h.api()
        with ExitStack() as stack:
            handle = api.CreateFileW(str(self.file),0x60080,3,None,3,0x02200000,None)
            self.assertNotIn(handle,(None,c.c_void_p(-1).value))
            stack.callback(api.CloseHandle,handle)
            status = set_security(handle,1,0x80000004,None,None,None,None)
            self.assertEqual(status,0)
            with self.assertRaisesRegex(ValueError,'NULL DACL'):
                p.read_security(handle)


if __name__ == '__main__':
    unittest.main()
