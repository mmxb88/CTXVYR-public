"""Experimental Win32 Job Object lifecycle primitive for synthetic Python workers.

Not a sandbox: no filesystem, network, token, or privilege isolation.
"""
import ctypes as c
from ctypes import wintypes as w
from contextlib import contextmanager, ExitStack
import os
import subprocess
import sys


class BasicLimits(c.Structure):
    _fields_=[('process_time',c.c_longlong),('job_time',c.c_longlong),
              ('flags',w.DWORD),('min_ws',c.c_size_t),('max_ws',c.c_size_t),
              ('active',w.DWORD),('affinity',c.c_size_t),
              ('priority',w.DWORD),('scheduling',w.DWORD)]


class IoCounters(c.Structure):
    _fields_=[(name,c.c_ulonglong) for name in
              ('read_ops','write_ops','other_ops','read_bytes','write_bytes','other_bytes')]


class ExtendedLimits(c.Structure):
    _fields_=[('basic',BasicLimits),('io',IoCounters),
              ('process_memory',c.c_size_t),('job_memory',c.c_size_t),
              ('peak_process',c.c_size_t),('peak_job',c.c_size_t)]


class Startup(c.Structure):
    _fields_=[('cb',w.DWORD),('reserved',w.LPWSTR),('desktop',w.LPWSTR),
              ('title',w.LPWSTR),('x',w.DWORD),('y',w.DWORD),
              ('xsize',w.DWORD),('ysize',w.DWORD),('xchars',w.DWORD),
              ('ychars',w.DWORD),('fill',w.DWORD),('flags',w.DWORD),
              ('show',w.WORD),('reserved2_size',w.WORD),
              ('reserved2',c.c_void_p),('stdin',w.HANDLE),
              ('stdout',w.HANDLE),('stderr',w.HANDLE)]


class ProcessInfo(c.Structure):
    _fields_=[('process',w.HANDLE),('thread',w.HANDLE),
              ('pid',w.DWORD),('tid',w.DWORD)]


def api():
    if os.name!='nt' or c.sizeof(c.c_void_p)!=8:
        raise OSError('native Windows x64 required')
    k=c.WinDLL('kernel32',use_last_error=True)
    ptr=c.c_void_p
    specs={
        'CreateJobObjectW':([ptr,w.LPCWSTR],w.HANDLE),
        'SetInformationJobObject':([w.HANDLE,c.c_int,ptr,w.DWORD],w.BOOL),
        'QueryInformationJobObject':([w.HANDLE,c.c_int,ptr,w.DWORD,c.POINTER(w.DWORD)],w.BOOL),
        'CreateProcessW':([w.LPCWSTR,w.LPWSTR,ptr,ptr,w.BOOL,w.DWORD,ptr,w.LPCWSTR,c.POINTER(Startup),c.POINTER(ProcessInfo)],w.BOOL),
        'AssignProcessToJobObject':([w.HANDLE,w.HANDLE],w.BOOL),
        'IsProcessInJob':([w.HANDLE,w.HANDLE,c.POINTER(w.BOOL)],w.BOOL),
        'ResumeThread':([w.HANDLE],w.DWORD),
        'TerminateProcess':([w.HANDLE,w.UINT],w.BOOL),
        'WaitForSingleObject':([w.HANDLE,w.DWORD],w.DWORD),
        'GetExitCodeProcess':([w.HANDLE,c.POINTER(w.DWORD)],w.BOOL),
        'CloseHandle':([w.HANDLE],w.BOOL),
    }
    for name,(args,result) in specs.items():
        fn=getattr(k,name)
        fn.argtypes,fn.restype=args,result
    return k


def require(ok):
    if not ok:
        raise c.WinError(c.get_last_error())


def limits(active,memory_mib):
    if type(active) is not int or not 1<=active<=4:
        raise ValueError('active process limit must be 1..4')
    if type(memory_mib) is not int or not 128<=memory_mib<=512:
        raise ValueError('job memory limit must be 128..512 MiB')
    info=ExtendedLimits()
    # ACTIVE_PROCESS | JOB_MEMORY | KILL_ON_JOB_CLOSE. No breakaway flags.
    info.basic.flags=0x8|0x200|0x2000
    info.basic.active=active
    info.job_memory=memory_mib*1024*1024
    return info


class Worker:
    def __init__(self,k,job,process):
        self.k,self.job,self.process=k,job,process

    def close_job(self):
        if self.job:
            require(self.k.CloseHandle(self.job))
            self.job=None

    def wait(self,seconds=5):
        if not isinstance(seconds,(float,int)) or not 0<seconds<=15:
            raise ValueError('bounded wait required')
        result=self.k.WaitForSingleObject(self.process,int(seconds*1000))
        if result==258:
            raise TimeoutError('worker still running')
        if result!=0:
            raise c.WinError(c.get_last_error())
        code=w.DWORD()
        require(self.k.GetExitCodeProcess(self.process,c.byref(code)))
        return code.value

    def read_limits(self):
        if not self.job:
            raise ValueError('job closed')
        data=ExtendedLimits()
        require(self.k.QueryInformationJobObject(self.job,9,c.byref(data),c.sizeof(data),None))
        return {'active_process_limit':data.basic.active,'job_memory_bytes':data.job_memory,
                'kill_on_close':bool(data.basic.flags&0x2000),'sandbox_verified':False}


@contextmanager
def synthetic_worker(script,active=1,memory_mib=256):
    """Start test-only Python code suspended, assign to job, then resume."""
    info=limits(active,memory_mib)
    if not isinstance(script,str) or not script or len(script)>4096 or '\x00' in script:
        raise ValueError('bounded synthetic script required')
    k=api()
    job=k.CreateJobObjectW(None,None)
    require(job)
    worker=None
    p=ProcessInfo()
    try:
        require(k.SetInformationJobObject(job,9,c.byref(info),c.sizeof(info)))
        startup=Startup()
        startup.cb=c.sizeof(startup)
        command=c.create_unicode_buffer(subprocess.list2cmdline([sys.executable,'-I','-B','-c',script]))
        require(k.CreateProcessW(sys.executable,command,None,None,False,0x4|0x08000000,None,None,c.byref(startup),c.byref(p)))
        worker=Worker(k,job,p.process)
        try:
            require(k.AssignProcessToJobObject(job,p.process))
            inside=w.BOOL()
            require(k.IsProcessInJob(p.process,job,c.byref(inside)))
            require(inside.value)
            if k.ResumeThread(p.thread)!=1:
                raise OSError('unexpected suspended thread state')
        except BaseException:
            # Only this newly created synthetic child is terminated.
            k.TerminateProcess(p.process,71)
            k.WaitForSingleObject(p.process,5000)
            raise
        yield worker
    finally:
        try:
            if worker:
                worker.close_job()
                worker.wait(5)
            else:
                require(k.CloseHandle(job))
        finally:
            if p.thread:
                k.CloseHandle(p.thread)
            if p.process:
                k.CloseHandle(p.process)
