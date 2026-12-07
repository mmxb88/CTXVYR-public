import os
import pathlib
import secrets
import subprocess
import sys
import threading
import unittest
from queue import Queue

import windows_identity as identity
import windows_mutual_pipe as m


class Transcript(unittest.TestCase):
    def test_role_session_binding(self):
        key=b'k'*32
        n=r'\\.\pipe\ctxvyr-r192-'+('a'*32)
        a,b=b'a'*32,b'b'*32
        original=m.proof(key,b'S',n,a,b)
        for other in (m.proof(key,b'C',n,a,b),m.proof(key,b'A',n,a,b),
                      m.proof(key,b'S',n,b,a),m.proof(key,b'S',n,a,b'c'*32),
                      m.proof(key,b'S',n[:-1]+'b',a,b),m.proof(b'x'*32,b'S',n,a,b)):
            with self.assertRaises(ValueError):
                m.check(original,other)


@unittest.skipUnless(os.name=='nt','native Windows required')
class Mutual(unittest.TestCase):
    def setUp(self):
        self.owner=identity.current_user_sid()
        self.key=secrets.token_bytes(32)

    def start_client(self,name,key):
        q=Queue()
        def task():
            try:
                q.put(m.client(name,self.owner,key,timeout=3))
            except Exception as exc:
                q.put(exc)
        t=threading.Thread(target=task,daemon=True)
        t.start()
        return t,q

    def finish(self,t,q):
        t.join(5)
        self.assertFalse(t.is_alive())
        return q.get_nowait()

    def test_valid_mutual_proof(self):
        with m.server(self.owner,self.key,timeout=3) as (name,auth):
            t,q=self.start_client(name,self.key)
            s=auth()
            r=self.finish(t,q)
            self.assertIsInstance(r,dict,r)
            self.assertTrue(s['client_sid_matches'])
            self.assertTrue(s['client_key_proof_verified'])
            self.assertTrue(r['server_key_proof_verified'])
            self.assertTrue(r['server_ack_verified'])
            self.assertFalse(r['server_token_sid_verified'])
            with self.assertRaisesRegex(ValueError,'single'):
                auth()

    def test_wrong_key(self):
        with m.server(self.owner,self.key,timeout=2) as (name,auth):
            t,q=self.start_client(name,secrets.token_bytes(32))
            with self.assertRaises((ValueError,OSError,TimeoutError)):
                auth()
            r=self.finish(t,q)
            self.assertIsInstance(r,ValueError,r)
            self.assertIn('peer proof rejected',str(r))

    def test_wrong_client_proof(self):
        # Same account and correct server challenge, but intentionally corrupt
        # only the client proof; no key or proof is logged.
        original=m.proof
        def corrupt(key,role,name,cn,sn):
            result=original(key,role,name,cn,sn)
            if role==b'C' and threading.current_thread() is not threading.main_thread():
                return bytes([result[0]^1])+result[1:]
            return result
        m.proof=corrupt
        try:
            with m.server(self.owner,self.key,timeout=2) as (name,auth):
                t,q=self.start_client(name,self.key)
                with self.assertRaisesRegex(ValueError,'peer proof'):
                    auth()
            self.assertIsInstance(self.finish(t,q),Exception)
        finally:
            m.proof=original

    def test_subprocess(self):
        script="""import sys,windows_mutual_pipe as m,windows_identity as i
key=bytes.fromhex(sys.stdin.readline().strip())
result=m.client(sys.argv[1],i.current_user_sid(),key,timeout=5)
raise SystemExit(0 if result['server_ack_verified'] else 1)
"""
        with m.server(self.owner,self.key,timeout=5) as (name,auth):
            p=subprocess.Popen([sys.executable,'-E','-s','-B','-c',script,name],
                cwd=pathlib.Path(__file__).resolve().parent,stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,text=True)
            try:
                p.stdin.write(self.key.hex()+'\n')
                p.stdin.flush()
                p.stdin.close()
                self.assertTrue(auth()['client_key_proof_verified'])
                self.assertEqual(p.wait(5),0)
            finally:
                if p.poll() is None:
                    p.kill()
                    p.wait(5)

    def test_no_client(self):
        with m.server(self.owner,self.key,timeout=.1) as (_,auth):
            with self.assertRaises(TimeoutError):
                auth()


if __name__=='__main__':
    unittest.main()
