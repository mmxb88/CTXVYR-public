import os
import pathlib
import secrets
import subprocess
import sys
import threading
import time
import unittest
from queue import Queue

import windows_identity as identity
import windows_framed_pipe as p
import windows_ipc_frame as f


@unittest.skipUnless(os.name=='nt','native Windows required')
class NativeFrames(unittest.TestCase):
    def setUp(self):
        self.owner=identity.current_user_sid()
        self.key=secrets.token_bytes(32)

    def start(self,name,task,key=None):
        q=Queue()
        def run():
            try:
                with p.client(name,self.owner,key or self.key,timeout=3) as ch:
                    q.put(task(ch))
            except Exception as exc:
                q.put(exc)
        t=threading.Thread(target=run,daemon=True)
        t.start()
        return t,q

    def finish(self,t,q):
        t.join(5)
        self.assertFalse(t.is_alive())
        return q.get_nowait()

    def test_subprocess_roundtrip(self):
        script="""import sys,windows_framed_pipe as p,windows_identity as i
key=bytes.fromhex(sys.stdin.readline().strip())
with p.client(sys.argv[1],i.current_user_sid(),key,timeout=5) as ch:
 for value in (b'',b'x'*4096,b'end'):
  ch.send(value)
  assert ch.receive()==value[::-1]
"""
        with p.server(self.owner,self.key,timeout=5) as (name,auth):
            child=subprocess.Popen([sys.executable,'-E','-s','-B','-c',script,name],
                cwd=pathlib.Path(__file__).resolve().parent,stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,text=True)
            try:
                child.stdin.write(self.key.hex()+'\n')
                child.stdin.close()
                ch=auth()
                for value in (b'',b'x'*4096,b'end'):
                    self.assertEqual(ch.receive(),value)
                    ch.send(value[::-1])
                self.assertEqual(child.wait(5),0)
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait(5)

    def raw(self,ch,data):
        p.write_message(ch.k,ch.handle,data,time.monotonic()+3)

    def assert_peer_closed(self,ch):
        self.assertTrue(ch.closed)
        self.assertTrue(ch.codec.closed)
        with self.assertRaises(ValueError):
            ch.send(b'never')

    def test_tampering(self):
        def task(ch):
            data=bytearray(ch.codec.encode(b'hello'))
            data[-1]^=1
            self.raw(ch,bytes(data))
            with self.assertRaises((OSError,TimeoutError)): ch.receive()
        with p.server(self.owner,self.key,timeout=3) as (name,auth):
            t,q=self.start(name,task)
            ch=auth()
            with self.assertRaisesRegex(f.FrameError,'authentication'):
                ch.receive()
            self.assert_peer_closed(ch)
            self.assertIsNone(self.finish(t,q))

    def test_replay(self):
        def task(ch):
            data=ch.codec.encode(b'one')
            self.raw(ch,data)
            self.assertEqual(ch.receive(),b'ok')
            self.raw(ch,data)
            with self.assertRaises((OSError,TimeoutError)): ch.receive()
        with p.server(self.owner,self.key,timeout=3) as (name,auth):
            t,q=self.start(name,task)
            ch=auth()
            self.assertEqual(ch.receive(),b'one')
            ch.send(b'ok')
            with self.assertRaisesRegex(f.FrameError,'sequence'):
                ch.receive()
            self.assert_peer_closed(ch)
            self.assertIsNone(self.finish(t,q))

    def test_oversized(self):
        def task(ch):
            self.raw(ch,b'x'*4200)
            with self.assertRaises((OSError,TimeoutError)): ch.receive()
        with p.server(self.owner,self.key,timeout=3) as (name,auth):
            t,q=self.start(name,task)
            ch=auth()
            with self.assertRaisesRegex(f.FrameError,'oversized'):
                ch.receive()
            self.assert_peer_closed(ch)
            self.assertIsNone(self.finish(t,q))

    def test_wrong_key(self):
        with p.server(self.owner,self.key,timeout=3) as (name,auth):
            t,q=self.start(name,lambda ch: self.fail('wrong key admitted'),secrets.token_bytes(32))
            with self.assertRaises((ValueError,OSError,TimeoutError)):
                auth()
            self.assertIsInstance(self.finish(t,q),ValueError)

    def test_peer_disconnect(self):
        with p.server(self.owner,self.key,timeout=3) as (name,auth):
            t,q=self.start(name,lambda ch: None)
            ch=auth()
            self.assertIsNone(self.finish(t,q))
            with self.assertRaises((OSError,TimeoutError)):
                ch.receive()
            self.assert_peer_closed(ch)

    def test_receive_timeout(self):
        release=threading.Event()
        def task(ch):
            release.wait(5)
        with p.server(self.owner,self.key,timeout=1) as (name,auth):
            t,q=self.start(name,task)
            ch=auth()
            try:
                with self.assertRaises(TimeoutError):
                    ch.receive()
                self.assert_peer_closed(ch)
            finally:
                release.set()
            self.assertIsNone(self.finish(t,q))


if __name__=='__main__':
    unittest.main()
