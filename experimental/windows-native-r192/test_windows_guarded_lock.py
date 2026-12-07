import ctypes as c
from ctypes import wintypes as w
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

import windows_acl_probe as acl
import windows_identity as identity
import windows_guarded_lock as guard
from windows_file_lock import LockBusy


@unittest.skipUnless(os.name=='nt','native Windows required')
class GuardedLock(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix='r192guard-',dir=os.environ.get('RUNNER_TEMP'))
        self.addCleanup(tmp.cleanup)
        self.root=pathlib.Path(tmp.name).resolve()/'root'
        self.root.mkdir()
        self.sub=self.root/'nested'
        self.sub.mkdir()
        self.path=self.sub/'lock.txt'
        self.path.write_bytes(b'')
        self.owner=identity.current_user_sid()
        for path in (self.root,self.sub,self.path):
            self.set_acl(path)

    def set_acl(self,path,extra=''):
        a,k=acl.security_api()
        convert=a.ConvertStringSecurityDescriptorToSecurityDescriptorW
        convert.argtypes=[w.LPCWSTR,w.DWORD,c.POINTER(c.c_void_p),c.POINTER(w.DWORD)]
        convert.restype=w.BOOL
        set_sd=a.SetFileSecurityW
        set_sd.argtypes=[w.LPCWSTR,w.DWORD,c.c_void_p]
        set_sd.restype=w.BOOL
        sd=c.c_void_p()
        sddl='O:'+self.owner+'D:P(A;;FA;;;'+self.owner+')(A;;FA;;;SY)'+extra
        self.assertTrue(convert(sddl,1,c.byref(sd),None),c.get_last_error())
        try:
            self.assertTrue(set_sd(str(path),0x80000005,sd),c.get_last_error())
        finally:
            k.LocalFree(sd)

    def lock(self, path=None, owner=None):
        return guard.guarded_lock(str(self.root),str(path or self.path),owner or self.owner)

    def test_positive(self):
        with self.lock() as r:
            self.assertTrue(r['combined_snapshot_passed'])
            self.assertEqual(r['protected_objects_checked'],3)
            self.assertTrue(r['exclusive_range_lock_held'])
            for key in ('external_ancestors_acl_verified','effective_access_verified',
                        'filesystem_trust_verified','race_free_open_verified'):
                self.assertFalse(r[key])
        self.assertEqual(self.path.read_bytes(),b'')

    def test_root_write(self):
        self.set_acl(self.root,'(A;;FW;;;WD)')
        with self.assertRaisesRegex(ValueError,'untrusted trustee'):
            with self.lock(): self.fail('unsafe root admitted')

    def test_parent_delete_child(self):
        self.set_acl(self.sub,'(A;;0x40;;;WD)')
        with self.assertRaisesRegex(ValueError,'untrusted trustee'):
            with self.lock(): self.fail('unsafe parent admitted')

    def test_file_write(self):
        self.set_acl(self.path,'(A;;FW;;;WD)')
        with self.assertRaisesRegex(ValueError,'untrusted trustee'):
            with self.lock(): self.fail('unsafe file admitted')

    def test_wrong_identity(self):
        other=self.owner.rsplit('-',1)[0]+'-'+('999999' if not self.owner.endswith('-999999') else '999998')
        with self.assertRaisesRegex(ValueError,'differs'):
            with self.lock(owner=other): self.fail('wrong owner admitted')

    def test_hardlink(self):
        alias=self.sub/'alias.txt'
        os.link(self.path,alias)
        with self.assertRaisesRegex(ValueError,'single-link'):
            with self.lock(alias): self.fail('hardlink admitted')

    def test_junction(self):
        junction=self.root/'junction'
        r=subprocess.run(['cmd.exe','/d','/c','mklink','/J',str(junction),str(self.sub)],
                         capture_output=True,text=True,timeout=15)
        self.assertEqual(r.returncode,0,r.stderr)
        self.addCleanup(os.rmdir,junction)
        with self.assertRaises(ValueError):
            with self.lock(junction/'lock.txt'): self.fail('junction admitted')

    def test_process_contention(self):
        script="import sys; from windows_file_lock import exclusive_lock,LockBusy\ntry:\n with exclusive_lock(sys.argv[1]): pass\nexcept LockBusy: sys.exit(17)"
        def run():
            return subprocess.run([sys.executable,'-E','-s','-B','-c',script,str(self.path)],
                cwd=pathlib.Path(__file__).resolve().parent,capture_output=True,text=True,timeout=15)
        with self.lock():
            r=run()
            self.assertEqual(r.returncode,17,r.stderr)
        r=run()
        self.assertEqual(r.returncode,0,r.stderr)

    def test_release_after_exception(self):
        with self.assertRaisesRegex(RuntimeError,'fixture'):
            with self.lock():
                raise RuntimeError('fixture')
        with self.lock() as r:
            self.assertTrue(r['exclusive_range_lock_held'])


if __name__=='__main__':
    unittest.main()
