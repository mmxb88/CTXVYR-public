import io
import os
import secrets
import unittest

import windows_session_supervisor as s
import windows_framed_pipe as pipe
import windows_identity as identity


class Bootstrap(unittest.TestCase):
    def test_exact_record(self):
        key=b'x'*32
        self.assertEqual(s.read_bootstrap(io.BytesIO(s.BOOT+key)),key)

    def test_bad_records(self):
        for value in (b'',s.BOOT+b'x'*31,s.BOOT+b'x'*33,b'x'*len(s.BOOT)+b'x'*32):
            with self.subTest(length=len(value)),self.assertRaises(ValueError):
                s.read_bootstrap(io.BytesIO(value))


@unittest.skipUnless(os.name=='nt','native Windows required')
class Supervisor(unittest.TestCase):
    def test_real_probe(self):
        result=s.run_probe()
        for field in ('fixed_probe_passed','client_pid_matches','worker_acknowledged_server_pid','ephemeral_key_via_stdin'):
            self.assertTrue(result[field])
        self.assertEqual(result['child_exit_code'],0)
        self.assertFalse(result['job_object_integrated'])
        self.assertFalse(result['engine_integrated'])

    def test_worker_rejects_wrong_server_pid(self):
        key=secrets.token_bytes(32)
        with pipe.server(identity.current_user_sid(),key,timeout=3) as (name,auth):
            child=s.start_worker(name,os.getpid()+1)
            try:
                child.stdin.write(s.BOOT+key)
                child.stdin.close()
                ch=auth()
                self.assertEqual(child.wait(timeout=5),66)
                with self.assertRaises((OSError,TimeoutError)):
                    ch.receive()
                self.assertTrue(ch.closed)
            finally:
                s.cleanup(child)

    def test_supervisor_rejects_wrong_client_pid(self):
        key=secrets.token_bytes(32)
        with pipe.server(identity.current_user_sid(),key,timeout=3) as (name,auth):
            child=s.start_worker(name,os.getpid())
            try:
                child.stdin.write(s.BOOT+key)
                child.stdin.close()
                ch=auth()
                with self.assertRaisesRegex(ValueError,'identifier mismatch'):
                    s.peer_pid(ch,child.pid+1,True)
                s.peer_pid(ch,child.pid,True)
                ch.close()
                self.assertEqual(child.wait(timeout=5),66)
            finally:
                s.cleanup(child)

    def test_bad_bootstrap_child_exit(self):
        key=secrets.token_bytes(32)
        with pipe.server(identity.current_user_sid(),key,timeout=.2) as (name,auth):
            child=s.start_worker(name,os.getpid())
            try:
                child.stdin.write(s.BOOT+b'x'*31)
                child.stdin.close()
                self.assertEqual(child.wait(timeout=5),66)
                with self.assertRaises(TimeoutError):
                    auth()
            finally:
                s.cleanup(child)

    def test_cleanup_live_worker(self):
        # Worker waits for EOF on bootstrap stdin; cleanup closes stdin and
        # terminates only that newly launched worker if still running.
        key=secrets.token_bytes(32)
        with pipe.server(identity.current_user_sid(),key,timeout=.2) as (name,auth):
            child=s.start_worker(name,os.getpid())
            self.assertIsNone(child.poll())
            s.cleanup(child)
            self.assertIsNotNone(child.poll())


if __name__=='__main__':
    unittest.main()
