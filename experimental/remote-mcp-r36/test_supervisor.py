"""Exercise real child processes, TLS, common gate and coordinated shutdown."""
import socket
import unittest
from test_preflight import PreflightTests as Fixture
from supervisor import Supervisor,exclusive,available

def ports():
    sockets=[socket.socket() for _ in range(3)]
    try:
        for s in sockets:s.bind(("127.0.0.1",0))
        return [s.getsockname()[1] for s in sockets]
    finally:
        for s in sockets:s.close()

class SupervisorTests(unittest.TestCase):
    setUp=Fixture.setUp
    private=Fixture.private
    config=Fixture.config
    tls=Fixture.tls
    inputs=Fixture.inputs
    def supervisor(self):
        args=self.inputs();args[-1]=ports()
        return Supervisor(*args,[pair[0] for pair in args[-2]])
    def test_real_three_service_start_and_shutdown(self):
        s=self.supervisor();before=self.v.head()
        with s.running():
            self.assertEqual(len(s.children),3)
            for i in range(3):s.healthy(i)
            self.assertEqual(s.command(0)[s.command(0).index("--sandbox-price")+1],"price_sandbox")
            self.assertEqual(s.command(1)[s.command(1).index("--sandbox-price")+1],"price_sandbox")
            with self.assertRaises(BlockingIOError):
                with exclusive(s.directory):pass
            s.children[1].terminate();s.children[1].wait(timeout=10)
            with self.assertRaises(RuntimeError):s.monitor()
        self.assertTrue(all(c.poll() is not None for c in s.children))
        available(s.ports)
        self.assertEqual(self.v.head(),before)
    def test_busy_port_refuses_before_launch(self):
        s=self.supervisor()
        with socket.socket() as occupied:
            occupied.bind(("127.0.0.1",s.ports[1]));occupied.listen()
            with self.assertRaises(OSError):
                with s.running():pass
        self.assertEqual(s.children,[])
        available(s.ports)
if __name__=="__main__":unittest.main(verbosity=2,defaultTest="SupervisorTests")
