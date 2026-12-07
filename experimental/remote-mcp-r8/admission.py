"""Bounded worker admission on a single asyncio event loop.

Cancellation of the caller does not release a worker slot. Shutdown drains
admitted work; no unbounded internal queue. Not a distributed rate limiter.
"""
import asyncio

class Busy(ValueError):
    pass

class Admission:
    def __init__(self,capacity=2):
        if type(capacity) is not int or not 1<=capacity<=8:
            raise ValueError('invalid capacity')
        self.capacity=capacity
        self.active=set()
        self.closing=False
        self.peak=0

    async def run(self,fn,*args):
        if self.closing or len(self.active)>=self.capacity:
            raise Busy('worker admission refused')
        # No await between capacity check and registration.
        task=asyncio.create_task(asyncio.to_thread(fn,*args))
        self.active.add(task)
        self.peak=max(self.peak,len(self.active))
        def finished(done):
            self.active.discard(done)
            if not done.cancelled():done.exception()
        task.add_done_callback(finished)
        return await asyncio.shield(task)

    async def close(self):
        self.closing=True
        # Shield owned tasks from cancellation of the shutdown waiter.
        while self.active:
            await asyncio.gather(*(asyncio.shield(t) for t in tuple(self.active)),
                                 return_exceptions=True)
