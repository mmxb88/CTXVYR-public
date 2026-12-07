"""One-shot local named-pipe identity probe. No application payload or commands."""
import ctypes as c
from ctypes import wintypes as w
from contextlib import contextmanager, ExitStack
import os
import re
import time
import uuid

import windows_identity as identity
import windows_handle_probe as handles

HELLO=b'CTXVYR-R192-HELLO'
NAME=re.compile(r'\\\\\.\\pipe\\ctxvyr-r192-[0-9a-f]{32}',re.ASCII)


class SecurityAttributes(c.Structure):
    _fields_=[('length',w.DWORD),('descriptor',c.c_void_p),('inherit',w.BOOL)]


def pipe_api():
    a,k=identity.token_api()
    ptr=c.c_void_p
    for dll,name,args,result in (
        (a,'ConvertStringSecurityDescriptorToSecurityDescriptorW',[w.LPCWSTR,w.DWORD,c.POINTER(ptr),c.POINTER(w.DWORD)],w.BOOL),
        (k,'CreateNamedPipeW',[w.LPCWSTR,w.DWORD,w.DWORD,w.DWORD,w.DWORD,w.DWORD,w.DWORD,c.POINTER(SecurityAttributes)],w.HANDLE),
        (k,'ConnectNamedPipe',[w.HANDLE,ptr],w.BOOL),
        (k,'ReadFile',[w.HANDLE,ptr,w.DWORD,c.POINTER(w.DWORD),ptr],w.BOOL),
        (k,'WriteFile',[w.HANDLE,ptr,w.DWORD,c.POINTER(w.DWORD),ptr],w.BOOL),
        (a,'ImpersonateNamedPipeClient',[w.HANDLE],w.BOOL),
        (a,'RevertToSelf',[],w.BOOL),
    ):
        fn=getattr(dll,name)
        fn.argtypes,fn.restype=args,result
    return a,k


def token_sid(a,k,token):
    size=w.DWORD()
    ok=a.GetTokenInformation(token,1,None,0,c.byref(size))
    if ok or c.get_last_error()!=122 or not 12<=size.value<=65536:
        raise ValueError('invalid token buffer size')
    buf=c.create_string_buffer(size.value)
    if not a.GetTokenInformation(token,1,buf,len(buf),c.byref(size)):
        raise c.WinError(c.get_last_error())
    addr=c.addressof(buf)
    sid=c.cast(buf,c.POINTER(c.c_void_p))[0]
    if not sid or size.value>len(buf) or not addr<=sid<=addr+size.value-8:
        raise ValueError('SID outside token buffer')
    header=c.string_at(sid,8)
    if header[0]!=1 or sid+8+4*header[1]>addr+size.value or not a.IsValidSid(sid):
        raise ValueError('invalid SID')
    text=c.c_void_p()
    if not a.ConvertSidToStringSidW(sid,c.byref(text)):
        raise c.WinError(c.get_last_error())
    try:
        return c.wstring_at(text)
    finally:
        k.LocalFree(text)


def peer_sid(a,k,handle):
    identity.refuse_thread_token(a,k)
    if not a.ImpersonateNamedPipeClient(handle):
        raise c.WinError(c.get_last_error())
    try:
        token=w.HANDLE()
        if not a.OpenThreadToken(k.GetCurrentThread(),8,True,c.byref(token)):
            raise c.WinError(c.get_last_error())
        try:
            return token_sid(a,k,token)
        finally:
            k.CloseHandle(token)
    finally:
        # Fail-stop rather than let execution continue under a client identity.
        if not a.RevertToSelf():
            os._exit(70)


@contextmanager
def server(expected_owner,name=None):
    identity.verify_current_owner(expected_owner)
    name=name or r'\\.\pipe\ctxvyr-r192-'+uuid.uuid4().hex
    if not NAME.fullmatch(name):
        raise ValueError('local generated pipe name required')
    a,k=pipe_api()
    sd=c.c_void_p()
    with ExitStack() as stack:
        sddl='D:P(A;;GA;;;'+expected_owner+')(A;;GA;;;SY)'
        if not a.ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl,1,c.byref(sd),None):
            raise c.WinError(c.get_last_error())
        stack.callback(k.LocalFree,sd)
        sa=SecurityAttributes(c.sizeof(SecurityAttributes),sd,False)
        # Inbound, first instance only; message mode, nonblocking, remote reject.
        handle=k.CreateNamedPipeW(name,0x80001,15,1,0,256,1000,c.byref(sa))
        if handle in (None,c.c_void_p(-1).value):
            raise c.WinError(c.get_last_error())
        stack.callback(k.CloseHandle,handle)
        yield name,handle


def authenticate(handle,expected_owner,timeout=3):
    """Read only the fixed handshake then bind its actual client token SID."""
    if not 0<timeout<=10:
        raise ValueError('bounded timeout required')
    identity.verify_current_owner(expected_owner)
    a,k=pipe_api()
    deadline=time.monotonic()+timeout
    while True:
        if k.ConnectNamedPipe(handle,None):
            break
        error=c.get_last_error()
        if error==535: # ERROR_PIPE_CONNECTED
            break
        if error!=536: # ERROR_PIPE_LISTENING
            raise c.WinError(error)
        if time.monotonic()>=deadline:
            raise TimeoutError('connection timeout')
        time.sleep(.01)
    data=c.create_string_buffer(len(HELLO)+1)
    read=w.DWORD()
    while True:
        if k.ReadFile(handle,data,len(data),c.byref(read),None):
            break
        error=c.get_last_error()
        if error==234: # ERROR_MORE_DATA
            raise ValueError('oversized handshake')
        if error!=232: # ERROR_NO_DATA
            raise c.WinError(error)
        if time.monotonic()>=deadline:
            raise TimeoutError('handshake timeout')
        time.sleep(.01)
    if data.raw[:read.value]!=HELLO:
        raise ValueError('invalid handshake')
    if peer_sid(a,k,handle)!=expected_owner:
        raise ValueError('client SID mismatch')
    identity.verify_current_owner(expected_owner)
    return {'client_token_user_matches':True,'fixed_handshake_verified':True,
            'remote_reject_flag_configured':True,'remote_connection_tested':False,
            'mutual_authentication_verified':False,'application_identity_verified':False,
            'application_payload_processed':False}


def send_test_hello(name,payload=HELLO,anonymous=False):
    """Fixture client: no remote names, only a bounded test message."""
    if not NAME.fullmatch(name) or len(payload)>256:
        raise ValueError('invalid test message')
    a,k=pipe_api()
    file_api=handles.api()
    # FILE_WRITE_DATA only; explicit SQOS, identification or anonymous.
    flags=0x100000 | (0 if anonymous else 0x10000)
    h=file_api.CreateFileW(name,2,0,None,3,flags,None)
    if h in (None,c.c_void_p(-1).value):
        raise c.WinError(c.get_last_error())
    try:
        written=w.DWORD()
        if not k.WriteFile(h,payload,len(payload),c.byref(written),None) or written.value!=len(payload):
            raise OSError('test write failed')
        # Keep client alive until caller releases the test fixture.
        return h
    except BaseException:
        k.CloseHandle(h)
        raise
