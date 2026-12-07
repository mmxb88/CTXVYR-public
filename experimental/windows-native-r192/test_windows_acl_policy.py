import ctypes as c
from ctypes import wintypes as w
import os
import pathlib
import tempfile
import unittest

import windows_acl_probe as probe
import windows_acl_policy as policy

OWNER='S-1-5-21-123-456-789-1001'
OTHER='S-1-5-21-123-456-789-1002'


@unittest.skipUnless(os.name=='nt','native Windows required')
class Policy(unittest.TestCase):
    def evaluate(self,dacl,owner=OWNER):
        return policy.evaluate({'security_snapshot_passed':True,'owner_sid':owner,
            'dacl_present':True,'dacl_protected':True,'dacl_defaulted':False,
            'security_descriptor_sddl':'O:'+owner+dacl},OWNER)

    def test_restrictive(self):
        r=self.evaluate('D:P(A;;FA;;;'+OWNER+')(A;;FA;;;SY)(A;;FR;;;WD)')
        self.assertTrue(r['restricted_dacl_snapshot_passed'])
        self.assertEqual(r['ace_count'],3)
        self.assertFalse(r['effective_access_verified'])
        self.assertFalse(r['trusted_principal_verified'])

    def test_everyone_write(self):
        with self.assertRaises(ValueError):
            self.evaluate('D:P(A;;FA;;;'+OWNER+')(A;;FW;;;WD)')

    def test_authenticated_write(self):
        with self.assertRaises(ValueError):
            self.evaluate('D:P(A;;FA;;;'+OWNER+')(A;;GW;;;AU)')

    def test_other_account_delete(self):
        with self.assertRaises(ValueError):
            self.evaluate('D:P(A;;FA;;;'+OWNER+')(A;;SD;;;'+OTHER+')')

    def test_users_write_dacl(self):
        with self.assertRaises(ValueError):
            self.evaluate('D:P(A;;FA;;;'+OWNER+')(A;;WD;;;BU)')

    def test_unprotected(self):
        with self.assertRaises(ValueError):
            self.evaluate('D:(A;;FA;;;'+OWNER+')')

    def test_inherited(self):
        with self.assertRaises(ValueError):
            self.evaluate('D:P(A;ID;FA;;;'+OWNER+')')

    def test_deny_refused(self):
        with self.assertRaises(ValueError):
            self.evaluate('D:P(D;;FW;;;WD)(A;;FA;;;'+OWNER+')')

    def test_no_owner_ace(self):
        with self.assertRaises(ValueError):
            self.evaluate('D:P(A;;FA;;;SY)')

    def test_owner_mismatch(self):
        with self.assertRaises(ValueError):
            self.evaluate('D:P(A;;FA;;;'+OWNER+')',OTHER)

    def test_broad_owner_refused(self):
        with self.assertRaises(ValueError):
            policy.evaluate({},'S-1-1-0')

    def test_empty_dacl(self):
        with self.assertRaises(ValueError):
            self.evaluate('D:P')

    def test_actual_file(self):
        # Only the disposable fixture's DACL is modified.
        with tempfile.TemporaryDirectory(prefix='r192policy-',dir=os.environ.get('RUNNER_TEMP')) as tmp:
            path=pathlib.Path(tmp).resolve()/'sample.txt'
            path.write_bytes(b'fixture')
            owner=probe.inspect_file(str(path))['owner_sid']
            a,k=probe.security_api()
            convert=a.ConvertStringSecurityDescriptorToSecurityDescriptorW
            convert.argtypes=[w.LPCWSTR,w.DWORD,c.POINTER(c.c_void_p),c.POINTER(w.DWORD)]
            convert.restype=w.BOOL
            set_sd=a.SetFileSecurityW
            set_sd.argtypes=[w.LPCWSTR,w.DWORD,c.c_void_p]
            set_sd.restype=w.BOOL
            if not policy.OWNER_PATTERN.fullmatch(owner):
                # Read process-user SID and set only this disposable fixture's
                # owner via native APIs; never enable any additional privilege.
                k.GetCurrentProcess.argtypes=[]
                k.GetCurrentProcess.restype=w.HANDLE
                k.CloseHandle.argtypes=[w.HANDLE]
                k.CloseHandle.restype=w.BOOL
                a.OpenProcessToken.argtypes=[w.HANDLE,w.DWORD,c.POINTER(w.HANDLE)]
                a.OpenProcessToken.restype=w.BOOL
                a.GetTokenInformation.argtypes=[w.HANDLE,w.DWORD,w.LPVOID,w.DWORD,c.POINTER(w.DWORD)]
                a.GetTokenInformation.restype=w.BOOL
                token=w.HANDLE()
                self.assertTrue(a.OpenProcessToken(k.GetCurrentProcess(),8,c.byref(token)))
                try:
                    length=w.DWORD()
                    a.GetTokenInformation(token,1,None,0,c.byref(length))
                    self.assertGreater(length.value,0)
                    buf=c.create_string_buffer(length.value)
                    self.assertTrue(a.GetTokenInformation(token,1,buf,length.value,c.byref(length)))
                    sid=c.cast(buf,c.POINTER(c.c_void_p))[0]
                    text=c.c_void_p()
                    self.assertTrue(a.ConvertSidToStringSidW(sid,c.byref(text)))
                    try:
                        owner=c.wstring_at(text)
                    finally:
                        k.LocalFree(text)
                finally:
                    k.CloseHandle(token)
                self.assertRegex(owner,policy.OWNER_PATTERN)
                sd=c.c_void_p()
                self.assertTrue(convert('O:'+owner,1,c.byref(sd),None))
                try:
                    self.assertTrue(set_sd(str(path),1,sd),c.get_last_error())
                finally:
                    k.LocalFree(sd)
                self.assertEqual(probe.inspect_file(str(path))['owner_sid'],owner)
            self.assertRegex(owner,policy.OWNER_PATTERN)
            def change(ace):
                sd=c.c_void_p()
                self.assertTrue(convert('D:P(A;;FA;;;'+owner+')(A;;FA;;;SY)'+ace,1,c.byref(sd),None))
                try:
                    self.assertTrue(set_sd(str(path),0x80000004,sd))
                finally:
                    k.LocalFree(sd)
            change('(A;;FR;;;WD)')
            self.assertTrue(policy.inspect_file(str(path),owner)['restricted_dacl_snapshot_passed'])
            change('(A;;FW;;;WD)')
            with self.assertRaisesRegex(ValueError,'untrusted trustee'):
                policy.inspect_file(str(path),owner)


if __name__=='__main__':
    unittest.main()
