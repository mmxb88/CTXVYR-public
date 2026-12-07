import ctypes as c
from ctypes import wintypes as w
import os
import unittest

import windows_identity as identity


@unittest.skipUnless(os.name=='nt','native Windows required')
class NativeIdentity(unittest.TestCase):
    def test_token_user(self):
        sid=identity.current_user_sid()
        self.assertRegex(sid,r'^S-1-\d+(?:-\d+)+$')
        self.assertEqual(sid,identity.current_user_sid())

    def test_exact_match(self):
        sid=identity.current_user_sid()
        self.assertRegex(sid,identity.OWNER_PATTERN)
        result=identity.verify_current_owner(sid)
        self.assertTrue(result['process_token_user_matches'])
        for key in ('effective_access_verified','filesystem_trust_verified',
                    'account_lookup_verified','trusted_principal_verified'):
            self.assertFalse(result[key])

    def test_other_account(self):
        sid=identity.current_user_sid()
        other=sid.rsplit('-',1)[0]+'-'+('999999' if not sid.endswith('-999999') else '999998')
        with self.assertRaisesRegex(ValueError,'differs'):
            identity.verify_current_owner(other)

    def test_broad_principal(self):
        for sid in ('S-1-1-0','S-1-5-32-544','S-1-5-18',None,''):
            with self.subTest(sid=sid),self.assertRaises(ValueError):
                identity.verify_current_owner(sid)

    def test_impersonation(self):
        a,k=identity.token_api()
        a.ImpersonateSelf.argtypes=[c.c_int]
        a.ImpersonateSelf.restype=w.BOOL
        a.RevertToSelf.argtypes=[]
        a.RevertToSelf.restype=w.BOOL
        sid=identity.current_user_sid()
        self.assertTrue(a.ImpersonateSelf(2),c.get_last_error())
        try:
            with self.assertRaisesRegex(ValueError,'impersonation'):
                identity.current_user_sid()
            with self.assertRaisesRegex(ValueError,'impersonation'):
                identity.verify_current_owner(sid)
        finally:
            self.assertTrue(a.RevertToSelf(),c.get_last_error())
        self.assertTrue(identity.verify_current_owner(sid)['process_token_user_matches'])


if __name__=='__main__':
    unittest.main()
