import os
import unittest

import windows_job_object as j


class Bounds(unittest.TestCase):
    def test_invalid_limits(self):
        for active,memory in [(0,256),(5,256),(True,256),(1,127),(1,513)]:
            with self.subTest(active=active,memory=memory),self.assertRaises(ValueError):
                j.limits(active,memory)


@unittest.skipUnless(os.name=='nt','native Windows required')
class NativeJob(unittest.TestCase):
    def test_exit_code(self):
        with j.synthetic_worker('raise SystemExit(23)') as worker:
            self.assertEqual(worker.wait(),23)

    def test_limits_readback(self):
        with j.synthetic_worker('import time; time.sleep(30)',active=2,memory_mib=256) as worker:
            self.assertEqual(worker.read_limits(),{'active_process_limit':2,
                'job_memory_bytes':256*1024*1024,'kill_on_close':True,'sandbox_verified':False})

    def test_timeout_and_kill_on_close(self):
        with j.synthetic_worker('import time; time.sleep(30)') as worker:
            with self.assertRaises(TimeoutError):
                worker.wait(.1)
            worker.close_job()
            self.assertNotEqual(worker.wait(),259)

    def test_child_process_limit(self):
        script="""import subprocess,sys
try:
 p=subprocess.run([sys.executable,'-I','-c','raise SystemExit(42)'],timeout=5)
except OSError:
 raise SystemExit(0)
raise SystemExit(1 if p.returncode==42 else 2)
"""
        with j.synthetic_worker(script,active=1) as worker:
            # Windows may terminate the attempted child before it runs,
            # or reject process creation. Never count a successful child.
            self.assertIn(worker.wait(),(0,2))

    def test_child_allowed_with_two_slots(self):
        script="""import subprocess,sys
p=subprocess.run([sys.executable,'-I','-c','raise SystemExit(42)'],timeout=5)
raise SystemExit(0 if p.returncode==42 else 1)
"""
        with j.synthetic_worker(script,active=2) as worker:
            self.assertEqual(worker.wait(),0)

    def test_exception_cleanup(self):
        with self.assertRaisesRegex(RuntimeError,'fixture'):
            with j.synthetic_worker('import time; time.sleep(30)'):
                raise RuntimeError('fixture')


if __name__=='__main__':
    unittest.main()
