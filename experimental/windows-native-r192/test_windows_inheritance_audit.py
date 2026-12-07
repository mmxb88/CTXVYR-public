"""Independent native checks of the existing suspended launcher.

All extra handles and processes are synthetic fixtures. Audit at the real
CreateProcessW return, before job assignment and before ResumeThread.
"""
import ctypes as c
from ctypes import wintypes as w
import os
import secrets
import unittest
from unittest.mock import patch

import windows_job_supervisor as s
import windows_job_object as job
import windows_session_supervisor as session
import windows_framed_pipe as pipe
import windows_identity as identity
import windows_named_pipe as native


def audit_api():
    k=s.api()
    for name,args,result in (
        ('GetCurrentProcess',[],w.HANDLE),
        ('DuplicateHandle',[w.HANDLE,w.HANDLE,w.HANDLE,c.POINTER(w.HANDLE),w.DWORD,w.BOOL,w.DWORD],w.BOOL),
        ('GetHandleInformation',[w.HANDLE,c.POINTER(w.DWORD)],w.BOOL),
        ('CreateEventW',[c.POINTER(native.SecurityAttributes),w.BOOL,w.BOOL,w.LPCWSTR],w.HANDLE),
    ):
        fn=getattr(k,name)
        fn.argtypes,fn.restype=args,result
    compare=c.WinDLL('kernelbase',use_last_error=True).CompareObjectHandles
    compare.argtypes,compare.restype=[w.HANDLE,w.HANDLE],w.BOOL
    return k,compare


def duplicate(k,process,handle):
    out=w.HANDLE()
    if not k.DuplicateHandle(process,handle,k.GetCurrentProcess(),c.byref(out),0,False,2):
        return None,c.get_last_error()
    return out.value,0


@unittest.skipUnless(os.name=='nt','native Windows required')
class InheritanceAudit(unittest.TestCase):
    def test_excluded_inheritable_event(self):
        k,compare=audit_api()
        sa=native.SecurityAttributes(c.sizeof(native.SecurityAttributes),None,True)
        sentinel=k.CreateEventW(c.byref(sa),True,False,None)
        job.require(sentinel)
        self.addCleanup(k.CloseHandle,sentinel)
        flags=w.DWORD()
        job.require(k.GetHandleInformation(sentinel,c.byref(flags)))
        self.assertTrue(flags.value&1)
        original=k.CreateProcessW
        observations=[]
        # Observe the actual child handle table via DuplicateHandle. A numeric
        # handle collision is not inheritance unless the kernel object matches.
        def inspect(*args):
            result=original(*args)
            if not result:
                return result
            startup=c.cast(args[-2],c.POINTER(s.StartupEx)).contents.startup
            pi=c.cast(args[-1],c.POINTER(job.ProcessInfo)).contents
            try:
                self.assertTrue(args[5]&4)
                self.assertEqual(k.WaitForSingleObject(pi.process,0),258)
                self.assertEqual(startup.stdout,startup.stderr)
                self.assertNotEqual(startup.stdin,startup.stdout)
                for handle in (startup.stdin,startup.stdout):
                    copied,error=duplicate(k,pi.process,handle)
                    self.assertIsNotNone(copied,error)
                    try:
                        self.assertTrue(compare(handle,copied))
                    finally:
                        k.CloseHandle(copied)
                copied,error=duplicate(k,pi.process,sentinel)
                if copied is None:
                    self.assertEqual(error,6)  # ERROR_INVALID_HANDLE
                else:
                    try:
                        self.assertFalse(compare(sentinel,copied))
                    finally:
                        k.CloseHandle(copied)
                observations.append(True)
            except BaseException:
                # A test assertion before launcher receives the child must
                # not leave a suspended process behind.
                k.TerminateProcess(pi.process,71)
                k.WaitForSingleObject(pi.process,5000)
                k.CloseHandle(pi.thread)
                k.CloseHandle(pi.process)
                pi.thread=pi.process=None
                raise
            return result
        k.CreateProcessW=inspect
        with patch.object(s,'api',return_value=k):
            self.assertTrue(s.run_probe()['fixed_probe_passed'])
        self.assertEqual(observations,[True])
        print('INHERITANCE two allowed kernel objects matched; inheritable event absent',flush=True)

    def fault(self,stage):
        k,_=audit_api()
        original=k.CreateProcessW
        retained=[]
        resume_calls=[]
        def capture(*args):
            result=original(*args)
            if result:
                pi=c.cast(args[-1],c.POINTER(job.ProcessInfo)).contents
                handle,error=duplicate(k,k.GetCurrentProcess(),pi.process)
                if handle is None:
                    k.TerminateProcess(pi.process,71)
                    k.WaitForSingleObject(pi.process,5000)
                    k.CloseHandle(pi.thread)
                    k.CloseHandle(pi.process)
                    pi.thread=pi.process=None
                    raise c.WinError(error)
                retained.append(handle)
                self.addCleanup(k.CloseHandle,handle)
            return result
        k.CreateProcessW=capture
        real_resume=k.ResumeThread
        def resume(thread):
            resume_calls.append(True)
            if stage=='resume':
                c.set_last_error(5)
                return 0xffffffff
            return real_resume(thread)
        k.ResumeThread=resume
        if stage=='assign':
            def fail_assign(*args):
                c.set_last_error(5)
                return 0
            k.AssignProcessToJobObject=fail_assign
        key=secrets.token_bytes(32)
        with pipe.server(identity.current_user_sid(),key,timeout=.1) as (name,auth):
            with patch.object(s,'api',return_value=k):
                with self.assertRaises(OSError):
                    with s.launch(name,os.getpid(),session.BOOT+key):
                        self.fail('failed admission yielded a worker')
            self.assertEqual(len(retained),1)
            self.assertEqual(k.WaitForSingleObject(retained[0],0),0)
            self.assertEqual(resume_calls,[] if stage=='assign' else [True])
            with self.assertRaises(TimeoutError):
                auth()
        print('FAULT '+stage+' rejected; retained child handle signaled; no connection',flush=True)

    def test_assignment_failure_cleanup(self):
        self.fault('assign')

    def test_resume_failure_cleanup(self):
        self.fault('resume')


if __name__=='__main__':
    unittest.main()
