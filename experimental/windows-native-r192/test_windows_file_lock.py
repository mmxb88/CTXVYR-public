import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

import windows_file_lock as lock

CHILD = """
import sys
from windows_file_lock import exclusive_lock, LockBusy
try:
    with exclusive_lock(sys.argv[1]):
        print('acquired',flush=True)
        if len(sys.argv)>2:
            sys.stdin.read(1)
except LockBusy:
    print('busy',flush=True)
    sys.exit(17)
"""


@unittest.skipUnless(os.name=='nt','native Windows required')
class NativeLock(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(prefix='r192lock-',dir=os.environ.get('RUNNER_TEMP'))
        self.addCleanup(temp.cleanup)
        self.root=pathlib.Path(temp.name).resolve()
        self.path=self.root/'lock.txt'
        self.path.write_bytes(b'')

    def child(self,path):
        return subprocess.run([sys.executable,'-E','-s','-B','-c',CHILD,str(path)],
                              cwd=pathlib.Path(__file__).resolve().parent,
                              capture_output=True,text=True,timeout=15)

    def test_acquire_release_empty(self):
        with lock.exclusive_lock(str(self.path)) as result:
            self.assertTrue(result['exclusive_range_lock_held'])
            self.assertFalse(result['filesystem_trust_verified'])
            self.assertFalse(result['posix_flock_equivalent'])
        self.assertEqual(self.path.read_bytes(),b'')
        self.assertEqual(self.child(self.path).returncode,0)

    def test_two_process_exclusion(self):
        with lock.exclusive_lock(str(self.path)):
            other=self.child(self.path)
            self.assertEqual(other.returncode,17,other.stderr)
            self.assertEqual(other.stdout.strip(),'busy')
        self.assertEqual(self.child(self.path).returncode,0)

    def test_release_after_exception(self):
        with self.assertRaisesRegex(RuntimeError,'fixture'):
            with lock.exclusive_lock(str(self.path)):
                raise RuntimeError('fixture')
        self.assertEqual(self.child(self.path).returncode,0)

    def test_independent_file(self):
        other=self.root/'other.txt'
        other.write_bytes(b'')
        with lock.exclusive_lock(str(self.path)):
            self.assertEqual(self.child(other).returncode,0)

    def test_missing_not_created(self):
        path=self.root/'missing.txt'
        with self.assertRaises(OSError):
            with lock.exclusive_lock(str(path)):
                self.fail('missing file admitted')
        self.assertFalse(path.exists())

    def test_hardlink_refused(self):
        alias=self.root/'alias.txt'
        os.link(self.path,alias)
        with self.assertRaises(ValueError):
            with lock.exclusive_lock(str(alias)):
                self.fail('hardlink admitted')

    def test_directory_refused(self):
        with self.assertRaises((ValueError,OSError)):
            with lock.exclusive_lock(str(self.root)):
                self.fail('directory admitted')

    def test_process_death_releases(self):
        # Child announces only after it has acquired the real OS lock.
        # Use a temporary file instead of blocking indefinitely on pipe reads.
        signal=self.root/'ready.txt'
        script=CHILD.replace("print('acquired',flush=True)",
            "open(sys.argv[2],'w').close()").replace("sys.stdin.read(1)","sys.stdin.read(1)")
        proc=subprocess.Popen([sys.executable,'-E','-s','-B','-c',script,str(self.path),str(signal)],
                              cwd=pathlib.Path(__file__).resolve().parent,
                              stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            deadline=time.monotonic()+10
            while not signal.exists():
                self.assertIsNone(proc.poll(),'child failed before acquiring')
                self.assertLess(time.monotonic(),deadline,'child readiness timeout')
                time.sleep(0.02)
            with self.assertRaises(lock.LockBusy):
                with lock.exclusive_lock(str(self.path)):
                    self.fail('second lock admitted')
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=10)
            proc.stdin.close()
        # Windows may release locks asynchronously after abrupt termination.
        deadline=time.monotonic()+5
        while True:
            try:
                with lock.exclusive_lock(str(self.path)):
                    break
            except lock.LockBusy:
                self.assertLess(time.monotonic(),deadline,'lock not released')
                time.sleep(0.05)


if __name__=='__main__':
    unittest.main()
