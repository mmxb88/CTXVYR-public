"""Experimental fixed-worker supervisor with explicit native handle inheritance.

Trusted interpreter and source directory required. No sandbox or engine dispatch.
Run in a dedicated supervisor process without concurrent inheritable-handle launches.
"""
import ctypes as c
from ctypes import wintypes as w
from contextlib import ExitStack, contextmanager
import os
import secrets
import subprocess
import sys

import windows_job_object as job
import windows_session_supervisor as session
import windows_framed_pipe as pipe
import windows_identity as identity
import windows_named_pipe as native


class StartupEx(c.Structure):
    _fields_=[('startup',job.Startup),('attributes',c.c_void_p)]


def api():
    k=job.api()
    ptr=c.c_void_p
    specs={
        'CreatePipe':([c.POINTER(w.HANDLE),c.POINTER(w.HANDLE),c.POINTER(native.SecurityAttributes),w.DWORD],w.BOOL),
        'SetHandleInformation':([w.HANDLE,w.DWORD,w.DWORD],w.BOOL),
        'CreateFileW':([w.LPCWSTR,w.DWORD,w.DWORD,c.POINTER(native.SecurityAttributes),w.DWORD,w.DWORD,w.HANDLE],w.HANDLE),
        'InitializeProcThreadAttributeList':([ptr,w.DWORD,w.DWORD,c.POINTER(c.c_size_t)],w.BOOL),
        'UpdateProcThreadAttribute':([ptr,w.DWORD,c.c_size_t,ptr,c.c_size_t,ptr,ptr],w.BOOL),
        'DeleteProcThreadAttributeList':([ptr],None),
        'CreateProcessW':([w.LPCWSTR,w.LPWSTR,ptr,ptr,w.BOOL,w.DWORD,ptr,w.LPCWSTR,c.POINTER(StartupEx),c.POINTER(job.ProcessInfo)],w.BOOL),
        'WriteFile':([w.HANDLE,ptr,w.DWORD,c.POINTER(w.DWORD),ptr],w.BOOL),
    }
    for name,(args,result) in specs.items():
        fn=getattr(k,name)
        fn.argtypes,fn.restype=args,result
    return k


@contextmanager
def launch(name,parent_pid,record):
    """Fixed child only; record bounded so pre-resume pipe write cannot fill buffer."""
    if not native.NAME.fullmatch(name) or type(parent_pid) is not int or not 0<parent_pid<=0xffffffff:
        raise ValueError('invalid fixed bootstrap target')
    if type(record) is not bytes or not 0<len(record)<=128:
        raise ValueError('bounded bootstrap record required')
    k=api()
    with ExitStack() as resources:
        jh=k.CreateJobObjectW(None,None)
        job.require(jh)
        worker=None
        pi=job.ProcessInfo()
        try:
            info=job.limits(1,256)
            job.require(k.SetInformationJobObject(jh,9,c.byref(info),c.sizeof(info)))
            sa=native.SecurityAttributes(c.sizeof(native.SecurityAttributes),None,True)
            read,write=w.HANDLE(),w.HANDLE()
            with ExitStack() as startup_resources:
                job.require(k.CreatePipe(c.byref(read),c.byref(write),c.byref(sa),4096))
                startup_resources.callback(k.CloseHandle,read)
                startup_resources.callback(k.CloseHandle,write)
                job.require(k.SetHandleInformation(write,1,0))
                nul=k.CreateFileW('NUL',0x40000000,3,c.byref(sa),3,0,None)
                if nul in (None,c.c_void_p(-1).value):
                    raise c.WinError(c.get_last_error())
                startup_resources.callback(k.CloseHandle,nul)
                size=c.c_size_t()
                ok=k.InitializeProcThreadAttributeList(None,1,0,c.byref(size))
                if ok or c.get_last_error()!=122 or not 0<size.value<=65536:
                    raise ValueError('unexpected attribute list size')
                attributes=c.create_string_buffer(size.value)
                job.require(k.InitializeProcThreadAttributeList(attributes,1,0,c.byref(size)))
                startup_resources.callback(k.DeleteProcThreadAttributeList,attributes)
                allowed=(w.HANDLE*2)(read.value,nul)
                # PROC_THREAD_ATTRIBUTE_HANDLE_LIST
                job.require(k.UpdateProcThreadAttribute(attributes,0,0x20002,allowed,c.sizeof(allowed),None,None))
                sx=StartupEx()
                sx.startup.cb=c.sizeof(sx)
                sx.startup.flags=0x100
                sx.startup.stdin=read
                sx.startup.stdout=sx.startup.stderr=nul
                sx.attributes=c.addressof(attributes)
                command=c.create_unicode_buffer(subprocess.list2cmdline(
                    [sys.executable,'-I','-B','-c',session.ENTRY,str(session.ROOT),name,str(parent_pid)]))
                # CREATE_SUSPENDED | EXTENDED_STARTUPINFO_PRESENT | CREATE_NO_WINDOW
                job.require(k.CreateProcessW(sys.executable,command,None,None,True,0x08080004,
                    None,str(session.ROOT),c.byref(sx),c.byref(pi)))
                worker=job.Worker(k,jh,pi.process)
                job.require(k.AssignProcessToJobObject(jh,pi.process))
                inside=w.BOOL()
                job.require(k.IsProcessInJob(pi.process,jh,c.byref(inside)))
                if not inside.value:
                    raise ValueError('worker not admitted to job')
                count=w.DWORD()
                job.require(k.WriteFile(write,record,len(record),c.byref(count),None))
                if count.value!=len(record):
                    raise OSError('incomplete bootstrap delivery')
            # Parent ends of stdin and NUL are closed before resuming.
            if k.ResumeThread(pi.thread)!=1:
                raise OSError('unexpected suspended worker state')
            yield worker,int(pi.pid)
        finally:
            try:
                if worker:
                    # If assignment failed, job close alone cannot stop the child.
                    if worker.job and k.WaitForSingleObject(pi.process,0)==258:
                        inside=w.BOOL()
                        if not k.IsProcessInJob(pi.process,jh,c.byref(inside)) or not inside.value:
                            job.require(k.TerminateProcess(pi.process,71))
                    worker.close_job()
                    worker.wait(5)
                else:
                    job.require(k.CloseHandle(jh))
            finally:
                if pi.thread:
                    k.CloseHandle(pi.thread)
                if pi.process:
                    k.CloseHandle(pi.process)


def run_probe():
    owner=identity.current_user_sid()
    key=secrets.token_bytes(32)
    with pipe.server(owner,key,timeout=5) as (name,auth):
        with launch(name,os.getpid(),session.BOOT+key) as (worker,pid):
            channel=auth()
            session.peer_pid(channel,pid,True)
            channel.send(session.REQUEST)
            if channel.receive()!=session.RESPONSE:
                raise ValueError('unexpected probe response')
            session.peer_pid(channel,pid,True)
            limits=worker.read_limits()
            channel.send(b'close')
            if worker.wait(5)!=0:
                raise ValueError('worker exit failure')
            return {'fixed_probe_passed':True,'job_membership_before_resume':True,
                    'explicit_inherited_handle_count':2,'ephemeral_key_via_stdin':True,
                    'active_process_limit':limits['active_process_limit'],
                    'job_memory_bytes':limits['job_memory_bytes'],
                    'kill_on_close':limits['kill_on_close'],
                    'sandbox_verified':False,'engine_integrated':False}
