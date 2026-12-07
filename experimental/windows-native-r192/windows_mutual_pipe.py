"""Experimental mutual proof of possession over one local named pipe.

A separately provisioned random session key is required. No application
payload, key distribution mechanism, encryption, or same-user sandbox.
"""
import ctypes as c
from ctypes import wintypes as w
from contextlib import contextmanager, ExitStack
import hashlib
import hmac
import secrets
import time
import uuid

import windows_named_pipe as native
import windows_identity as identity
import windows_handle_probe as handles

DOMAIN=b'CTXVYR-R192-MUTUAL-V1\x00'


def validate(name,key,timeout):
    if not isinstance(name,str) or not native.NAME.fullmatch(name):
        raise ValueError('local pipe name required')
    if type(key) is not bytes or len(key)!=32:
        raise ValueError('32-byte independently provisioned key required')
    if type(timeout) not in (int,float) or not 0<timeout<=10:
        raise ValueError('bounded timeout required')


def proof(key,role,name,client_nonce,server_nonce):
    if role not in (b'S',b'C',b'A') or len(client_nonce)!=32 or len(server_nonce)!=32:
        raise ValueError('invalid transcript')
    return hmac.digest(key,DOMAIN+role+b'\x00'+name.encode('ascii')+b'\x00'+client_nonce+server_nonce,'sha256')


def check(actual,expected):
    if not hmac.compare_digest(actual,expected):
        raise ValueError('peer proof rejected')


def pause(deadline):
    if time.monotonic()>=deadline:
        raise TimeoutError('handshake deadline')
    time.sleep(.005)


def read_message(k,h,length,deadline):
    buf=c.create_string_buffer(length+1)
    count=w.DWORD()
    while True:
        if time.monotonic()>=deadline:
            raise TimeoutError('read deadline')
        if k.ReadFile(h,buf,len(buf),c.byref(count),None):
            if count.value!=length:
                raise ValueError('unexpected message length')
            return buf.raw[:length]
        error=c.get_last_error()
        if error==234:
            raise ValueError('oversized message')
        if error!=232:
            raise c.WinError(error)
        pause(deadline)


def write_message(k,h,data,deadline):
    if time.monotonic()>=deadline:
        raise TimeoutError('write deadline')
    count=w.DWORD()
    if not k.WriteFile(h,data,len(data),c.byref(count),None):
        raise c.WinError(c.get_last_error())
    if count.value!=len(data):
        raise OSError('incomplete message')


@contextmanager
def server(owner,key,name=None,timeout=5):
    identity.verify_current_owner(owner)
    name=name or r'\\.\pipe\ctxvyr-r192-'+uuid.uuid4().hex
    validate(name,key,timeout)
    a,k=native.pipe_api()
    sd=c.c_void_p()
    with ExitStack() as stack:
        sddl='D:P(A;;GA;;;'+owner+')(A;;GA;;;SY)'
        if not a.ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl,1,c.byref(sd),None):
            raise c.WinError(c.get_last_error())
        stack.callback(k.LocalFree,sd)
        sa=native.SecurityAttributes(c.sizeof(native.SecurityAttributes),sd,False)
        # Duplex, first-instance, local-only, nonblocking message pipe.
        h=k.CreateNamedPipeW(name,0x80003,15,1,512,512,1000,c.byref(sa))
        if h in (None,c.c_void_p(-1).value):
            raise c.WinError(c.get_last_error())
        stack.callback(k.CloseHandle,h)
        used=False
        def authenticate():
            nonlocal used
            if used:
                raise ValueError('single handshake only')
            used=True
            identity.verify_current_owner(owner)
            end=time.monotonic()+timeout
            while True:
                if k.ConnectNamedPipe(h,None):
                    break
                error=c.get_last_error()
                if error==535:
                    break
                if error!=536:
                    raise c.WinError(error)
                pause(end)
            cn=read_message(k,h,32,end)
            if native.peer_sid(a,k,h)!=owner:
                raise ValueError('client SID mismatch')
            sn=secrets.token_bytes(32)
            write_message(k,h,sn+proof(key,b'S',name,cn,sn),end)
            response=read_message(k,h,32,end)
            if native.peer_sid(a,k,h)!=owner:
                raise ValueError('client SID mismatch')
            check(response,proof(key,b'C',name,cn,sn))
            identity.verify_current_owner(owner)
            write_message(k,h,proof(key,b'A',name,cn,sn),end)
            return {'client_sid_matches':True,'client_key_proof_verified':True,
                    'application_payload_processed':False,'remote_connection_tested':False}
        yield name,authenticate


def client(name,owner,key,timeout=5):
    validate(name,key,timeout)
    identity.verify_current_owner(owner)
    a,k=native.pipe_api()
    f=handles.api()
    k.SetNamedPipeHandleState.argtypes=[w.HANDLE,c.POINTER(w.DWORD),c.c_void_p,c.c_void_p]
    k.SetNamedPipeHandleState.restype=w.BOOL
    end=time.monotonic()+timeout
    while True:
        # Read/write data, write attributes; identification-level SQOS.
        h=f.CreateFileW(name,0x103,0,None,3,0x110000,None)
        if h not in (None,c.c_void_p(-1).value):
            break
        error=c.get_last_error()
        if error not in (2,231):
            raise c.WinError(error)
        pause(end)
    try:
        mode=w.DWORD(3)
        if not k.SetNamedPipeHandleState(h,c.byref(mode),None,None):
            raise c.WinError(c.get_last_error())
        cn=secrets.token_bytes(32)
        write_message(k,h,cn,end)
        reply=read_message(k,h,64,end)
        sn,tag=reply[:32],reply[32:]
        check(tag,proof(key,b'S',name,cn,sn))
        write_message(k,h,proof(key,b'C',name,cn,sn),end)
        check(read_message(k,h,32,end),proof(key,b'A',name,cn,sn))
        return {'server_key_proof_verified':True,'server_ack_verified':True,
                'server_token_sid_verified':False,'application_payload_processed':False}
    finally:
        k.CloseHandle(h)
