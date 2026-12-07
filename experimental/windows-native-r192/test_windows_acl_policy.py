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
            # Hosted runners can use a group as the default owner. Set the
            # fixture owner to the process token user with PowerShell if needed.
            if not policy.OWNER_PATTERN.fullmatch(owner):
                import subprocess
                r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',
                    "$p=$env:R192_FIXTURE; $a=Get-Acl -LiteralPath $p; $a.SetOwner([System.Security.Principal.WindowsIdentity]::GetCurrent().User); Set-Acl -LiteralPath $p -AclObject $a"],
                    env={**os.environ,'R192_FIXTURE':str(path)},capture_output=True,text=True,timeout=15)
                self.assertEqual(r.returncode,0,r.stderr)
                owner=probe.inspect_file(str(path))['owner_sid']
            self.assertRegex(owner,policy.OWNER_PATTERN)
            a,k=probe.security_api()
            convert=a.ConvertStringSecurityDescriptorToSecurityDescriptorW
            convert.argtypes=[w.LPCWSTR,w.DWORD,c.POINTER(c.c_void_p),c.POINTER(w.DWORD)]
            convert.restype=w.BOOL
            set_sd=a.SetFileSecurityW
            set_sd.argtypes=[w.LPCWSTR,w.DWORD,c.c_void_p]
            set_sd.restype=w.BOOL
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
