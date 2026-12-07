import os
import pathlib
import subprocess
import sys
import unittest

import windows_identity as identity
import windows_named_pipe as pipe

CHILD="import sys; import windows_named_pipe as p; h=p.send_test_hello(sys.argv[1],bytes.fromhex(sys.argv[2]),sys.argv[3]=='1'); sys.stdin.read(1); p.pipe_api()[1].CloseHandle(h)"


@unittest.skipUnless(os.name=='nt','native Windows required')
class NativePipe(unittest.TestCase):
    def setUp(self):
        self.owner=identity.current_user_sid()

    def client(self,name,payload=pipe.HELLO,anonymous=False):
        p=subprocess.Popen([sys.executable,'-E','-s','-B','-c',CHILD,name,payload.hex(),str(int(anonymous))],
            cwd=pathlib.Path(__file__).resolve().parent,stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        self.addCleanup(self.finish,p)
        return p

    def finish(self,p):
        if p.stdin and not p.stdin.closed:
            p.stdin.close()
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(timeout=5)

    def test_same_user(self):
        with pipe.server(self.owner) as (name,h):
            p=self.client(name)
            r=pipe.authenticate(h,self.owner)
            self.assertTrue(r['client_token_user_matches'])
            self.assertFalse(r['mutual_authentication_verified'])
            self.assertFalse(r['application_payload_processed'])
            self.finish(p)
            self.assertEqual(p.returncode,0)
        self.assertEqual(identity.current_user_sid(),self.owner)

    def test_invalid_hello(self):
        with pipe.server(self.owner) as (name,h):
            self.client(name,b'wrong')
            with self.assertRaisesRegex(ValueError,'handshake'):
                pipe.authenticate(h,self.owner)

    def test_oversized_hello(self):
        with pipe.server(self.owner) as (name,h):
            self.client(name,b'x'*64)
            with self.assertRaisesRegex(ValueError,'oversized'):
                pipe.authenticate(h,self.owner)

    def test_timeout(self):
        with pipe.server(self.owner) as (_,h):
            with self.assertRaises(TimeoutError):
                pipe.authenticate(h,self.owner,timeout=.1)

    def test_duplicate_name(self):
        with pipe.server(self.owner) as (name,_):
            with self.assertRaises(OSError):
                with pipe.server(self.owner,name): self.fail('second instance')

    def test_wrong_owner(self):
        with self.assertRaises(ValueError):
            with pipe.server('S-1-1-0'): self.fail('broad principal')

    def test_remote_name(self):
        with self.assertRaises(ValueError):
            with pipe.server(self.owner,r'\\remote\pipe\ctxvyr-r192-a'): self.fail('remote name')

    def test_anonymous_client(self):
        with pipe.server(self.owner) as (name,h):
            self.client(name,anonymous=True)
            with self.assertRaises((ValueError,OSError)):
                pipe.authenticate(h,self.owner)
        self.assertEqual(identity.current_user_sid(),self.owner)


if __name__=='__main__':
    unittest.main()
