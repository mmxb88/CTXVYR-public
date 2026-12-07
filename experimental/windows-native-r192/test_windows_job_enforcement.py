"""Real resource enforcement tests; trusted synthetic workers only."""
import ctypes as c
from ctypes import wintypes as w
import os
import pathlib
import tempfile
import time
import unittest

import windows_job_object as j


MEMORY_SCRIPT = """try:
    data=bytearray(160*1024*1024)
    for offset in range(0,len(data),4096):
        data[offset]=1
except MemoryError:
    raise SystemExit(73)
raise SystemExit(42)
"""


@unittest.skipUnless(os.name=='nt','native Windows required')
class ResourceEnforcement(unittest.TestCase):
    def test_memory_positive_control(self):
        with j.synthetic_worker(MEMORY_SCRIPT,memory_mib=256) as worker:
            self.assertEqual(worker.wait(10),42)
            print('MEMORY_CONTROL 160 MiB committed and touched; 256 MiB cap; exit 42',flush=True)

    def test_memory_cap_rejects_allocation(self):
        with j.synthetic_worker(MEMORY_SCRIPT,memory_mib=128) as worker:
            self.assertEqual(worker.wait(10),73)
            print('MEMORY_LIMIT 160 MiB request; 128 MiB cap; MemoryError exit 73',flush=True)

    def test_live_descendant_termination(self):
        with tempfile.TemporaryDirectory(prefix='r192jobtree-',dir=os.environ.get('RUNNER_TEMP')) as tmp:
            marker=pathlib.Path(tmp)/'child.pid'
            child_code='import time; time.sleep(30)'
            script=f"""import subprocess,sys,pathlib,time
p=subprocess.Popen([sys.executable,'-I','-B','-c',{child_code!r}])
pathlib.Path({str(marker)!r}).write_text(str(p.pid),encoding='ascii')
time.sleep(30)
"""
            with j.synthetic_worker(script,active=2) as worker:
                k=worker.k
                k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD]
                k.OpenProcess.restype=w.HANDLE
                k.GetProcessId.argtypes=[w.HANDLE]
                k.GetProcessId.restype=w.DWORD
                deadline=time.monotonic()+5
                pid=0
                while time.monotonic()<deadline:
                    if marker.exists():
                        value=marker.read_text(encoding='ascii').strip()
                        if value.isdigit():
                            pid=int(value)
                            break
                    time.sleep(.02)
                self.assertGreater(pid,0)
                self.assertNotEqual(pid,k.GetProcessId(worker.process))
                # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION only.
                child=k.OpenProcess(0x101000,False,pid)
                j.require(child)
                try:
                    belongs=w.BOOL()
                    j.require(k.IsProcessInJob(child,worker.job,c.byref(belongs)))
                    self.assertTrue(belongs.value)
                    self.assertEqual(k.WaitForSingleObject(child,0),258)
                    self.assertEqual(k.WaitForSingleObject(worker.process,0),258)
                    print('DESCENDANT member of same job and alive before close',flush=True)
                    worker.close_job()
                    self.assertEqual(k.WaitForSingleObject(child,5000),0)
                    self.assertEqual(k.WaitForSingleObject(worker.process,5000),0)
                    print('DESCENDANT both retained process handles signaled after close',flush=True)
                finally:
                    k.CloseHandle(child)


if __name__=='__main__':
    unittest.main()
