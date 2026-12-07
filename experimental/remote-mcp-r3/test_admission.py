import asyncio
import threading
import unittest
from admission import Admission,Busy

class AdmissionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.gate=Admission(2)
        self.release=threading.Event()
        self.started=[threading.Event(),threading.Event()]
        self.tasks=[]

    def work(self,i):
        self.started[i].set()
        if not self.release.wait(4):raise RuntimeError('fixture deadline')
        return i

    async def launch(self,i):
        t=asyncio.create_task(self.gate.run(self.work,i))
        self.tasks.append(t)
        self.assertTrue(await asyncio.to_thread(self.started[i].wait,2))
        return t

    async def asyncTearDown(self):
        self.release.set()
        await asyncio.gather(*self.tasks,return_exceptions=True)
        await self.gate.close()
        self.assertFalse(self.gate.active)

    async def test_overload_no_queue(self):
        a=await self.launch(0);b=await self.launch(1)
        for _ in range(100):
            with self.assertRaises(Busy):
                await self.gate.run(lambda: self.fail('unexpected work'))
        self.assertEqual(self.gate.peak,2)
        self.release.set()
        self.assertEqual(await asyncio.gather(a,b),[0,1])
        self.assertEqual(await self.gate.run(lambda: 42),42)

    async def test_cancelled_caller_retains_slot(self):
        a=await self.launch(0);b=await self.launch(1)
        a.cancel()
        with self.assertRaises(asyncio.CancelledError):await a
        self.assertEqual(len(self.gate.active),2)
        with self.assertRaises(Busy):await self.gate.run(lambda: None)
        self.release.set()
        self.assertEqual(await b,1)
        await self.gate.close()
        self.assertFalse(self.gate.active)

    async def test_close_drains_and_refuses(self):
        a=await self.launch(0)
        close=asyncio.create_task(self.gate.close())
        self.tasks.append(close)
        await asyncio.sleep(0)
        self.assertTrue(self.gate.closing)
        self.assertFalse(close.done())
        with self.assertRaises(Busy):await self.gate.run(lambda: None)
        self.release.set()
        await close
        self.assertEqual(await a,0)

    async def test_cancelled_close_preserves_worker(self):
        a=await self.launch(0)
        close=asyncio.create_task(self.gate.close())
        await asyncio.sleep(0)
        close.cancel()
        with self.assertRaises(asyncio.CancelledError):await close
        self.assertEqual(len(self.gate.active),1)
        self.release.set()
        self.assertEqual(await a,0)
        await self.gate.close()

    async def test_worker_failure_releases(self):
        def fail():raise ValueError('fixture')
        with self.assertRaisesRegex(ValueError,'fixture'):
            await self.gate.run(fail)
        self.assertEqual(await self.gate.run(lambda: 7),7)

if __name__=='__main__':unittest.main(verbosity=2)
