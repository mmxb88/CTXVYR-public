import os
import secrets
import unittest
import windows_job_supervisor as s
import windows_session_supervisor as session
import windows_framed_pipe as pipe
import windows_identity as identity


@unittest.skipUnless(os.name=='nt','native Windows required')
class NativeSupervisor(unittest.TestCase):
    def test_complete_job_session(self):
        result=s.run_probe()
        self.assertTrue(result['fixed_probe_passed'])
        self.assertTrue(result['job_membership_before_resume'])
        self.assertEqual(result['explicit_inherited_handle_count'],2)
        self.assertEqual(result['active_process_limit'],1)
        self.assertEqual(result['job_memory_bytes'],256*1024*1024)
        self.assertTrue(result['kill_on_close'])
        self.assertFalse(result['sandbox_verified'])
        self.assertFalse(result['engine_integrated'])

    def test_invalid_bootstrap(self):
        with pipe.server(identity.current_user_sid(),secrets.token_bytes(32),timeout=.2) as (name,auth):
            with s.launch(name,os.getpid(),session.BOOT+b'x'*31) as (worker,pid):
                self.assertEqual(worker.wait(5),66)
                with self.assertRaises(TimeoutError):
                    auth()

    def test_wrong_server_pid(self):
        key=secrets.token_bytes(32)
        with pipe.server(identity.current_user_sid(),key,timeout=3) as (name,auth):
            with s.launch(name,os.getpid()+1,session.BOOT+key) as (worker,pid):
                channel=auth()
                self.assertEqual(worker.wait(5),66)
                with self.assertRaises((OSError,TimeoutError)):
                    channel.receive()

    def test_kill_live_worker(self):
        key=secrets.token_bytes(32)
        with pipe.server(identity.current_user_sid(),key,timeout=5) as (name,auth):
            with s.launch(name,os.getpid(),session.BOOT+key) as (worker,pid):
                channel=auth()
                session.peer_pid(channel,pid,True)
                with self.assertRaises(TimeoutError):
                    worker.wait(.1)
                worker.close_job()
                worker.wait(5)
                with self.assertRaises((OSError,TimeoutError)):
                    channel.receive()

    def test_invalid_launch_arguments(self):
        with self.assertRaises(ValueError):
            with s.launch('remote',os.getpid(),b'x'): pass
        with pipe.server(identity.current_user_sid(),secrets.token_bytes(32),timeout=.2) as (name,auth):
            with self.assertRaises(ValueError):
                with s.launch(name,os.getpid(),b'x'*129): pass


if __name__=='__main__':
    unittest.main()
