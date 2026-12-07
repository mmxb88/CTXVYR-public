"""Experimental supervisor for one fixed synthetic worker.

Trusted code directory and Python executable are prerequisites. No Job Object
integration, encryption, protection against same-account memory access, or
production key provisioning. No arbitrary command or application dispatch.
"""
import ctypes as c
from ctypes import wintypes as w
import os
from pathlib import Path
import secrets
import subprocess
import sys

import windows_framed_pipe as pipe
import windows_identity as identity

BOOT = b'CTXVYR-R192-BOOT-V1\x00'
REQUEST = b'ctxvyr:probe'
RESPONSE = b'ctxvyr:ready'
ROOT = Path(__file__).resolve().parent
# Fixed entry point, isolated interpreter, no user-supplied script.
ENTRY = "import sys;sys.path.insert(0,sys.argv.pop(1));import windows_session_supervisor as m;raise SystemExit(m.worker_main())"


def peer_pid(channel, expected, server_side):
    if type(expected) is not int or not 0 < expected <= 0xffffffff:
        raise ValueError('invalid expected process identifier')
    if channel.closed or channel.is_server != server_side:
        raise ValueError('unexpected channel role')
    k = channel.k
    fn = k.GetNamedPipeClientProcessId if server_side else k.GetNamedPipeServerProcessId
    fn.argtypes, fn.restype = [w.HANDLE,c.POINTER(w.ULONG)],w.BOOL
    pid=w.ULONG()
    if not fn(channel.handle,c.byref(pid)):
        raise c.WinError(c.get_last_error())
    if pid.value != expected:
        raise ValueError('peer process identifier mismatch')


def read_bootstrap(stream):
    # EOF required; length bounded independently of input content.
    data = stream.read(len(BOOT)+33)
    if len(data)!=len(BOOT)+32 or not data.startswith(BOOT):
        raise ValueError('invalid bootstrap')
    return data[len(BOOT):]


def worker_main():
    if len(sys.argv)!=3:
        return 64
    name, parent=sys.argv[1:]
    try:
        parent=int(parent)
        key=read_bootstrap(sys.stdin.buffer)
        owner=identity.current_user_sid()
        with pipe.client(name,owner,key,timeout=5) as ch:
            peer_pid(ch,parent,False)
            if ch.receive()!=REQUEST:
                return 65
            ch.send(RESPONSE)
            if ch.receive()!=b'close':
                return 65
        return 0
    except (ValueError,OSError,TimeoutError):
        return 66


def start_worker(name, parent_pid):
    # Key not in arguments or environment. subprocess uses explicit standard
    # handles with close_fds=True; no shell, no inherited console output.
    return subprocess.Popen(
        [sys.executable,'-I','-B','-c',ENTRY,str(ROOT),name,str(parent_pid)],
        stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
        close_fds=True,cwd=ROOT)


def cleanup(child):
    if child.stdin is not None and not child.stdin.closed:
        child.stdin.close()
    if child.poll() is None:
        child.kill()
    return child.wait(timeout=5)


def run_probe():
    owner=identity.current_user_sid()
    key=secrets.token_bytes(32)
    with pipe.server(owner,key,timeout=5) as (name,authenticate):
        child=start_worker(name,os.getpid())
        try:
            child.stdin.write(BOOT+key)
            child.stdin.close()
            channel=authenticate()
            if child.poll() is not None:
                raise ValueError('worker exited before admission')
            peer_pid(channel,child.pid,True)
            channel.send(REQUEST)
            if channel.receive()!=RESPONSE:
                raise ValueError('unexpected fixed worker response')
            peer_pid(channel,child.pid,True)
            channel.send(b'close')
            if child.wait(timeout=5)!=0:
                raise ValueError('worker exit failure')
            return {'fixed_probe_passed':True,'client_pid_matches':True,
                    'worker_acknowledged_server_pid':True,
                    'child_exit_code':0,'ephemeral_key_via_stdin':True,
                    'job_object_integrated':False,'engine_integrated':False,
                    'same_user_isolation_verified':False}
        finally:
            cleanup(child)
