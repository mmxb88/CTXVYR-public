"""Read-only binding to the current Windows process-token user.

No account-name lookup, privilege adjustment or authentication of remote peers.
A token user match is not an ACL or effective-access decision.
"""
import ctypes as c
from ctypes import wintypes as w
from contextlib import ExitStack

import windows_acl_probe as probe
from windows_acl_policy import OWNER_PATTERN


def token_api():
    a,k=probe.security_api()
    for dll,name,args,result in (
        (k,'GetCurrentProcess',[],w.HANDLE),
        (k,'GetCurrentThread',[],w.HANDLE),
        (k,'CloseHandle',[w.HANDLE],w.BOOL),
        (a,'OpenProcessToken',[w.HANDLE,w.DWORD,c.POINTER(w.HANDLE)],w.BOOL),
        (a,'OpenThreadToken',[w.HANDLE,w.DWORD,w.BOOL,c.POINTER(w.HANDLE)],w.BOOL),
        (a,'GetTokenInformation',[w.HANDLE,w.DWORD,w.LPVOID,w.DWORD,c.POINTER(w.DWORD)],w.BOOL),
    ):
        fn=getattr(dll,name)
        fn.argtypes,fn.restype=args,result
    return a,k


def refuse_thread_token(a,k):
    token=w.HANDLE()
    if a.OpenThreadToken(k.GetCurrentThread(),8,True,c.byref(token)):
        k.CloseHandle(token)
        raise ValueError('thread impersonation token present')
    error=c.get_last_error()
    if error!=1008:  # ERROR_NO_TOKEN
        raise c.WinError(error)


def current_user_sid():
    """Return the actual process-token user SID; refuse impersonating threads."""
    a,k=token_api()
    refuse_thread_token(a,k)
    token=w.HANDLE()
    with ExitStack() as stack:
        if not a.OpenProcessToken(k.GetCurrentProcess(),8,c.byref(token)):
            raise c.WinError(c.get_last_error())
        stack.callback(k.CloseHandle,token)
        needed=w.DWORD()
        ok=a.GetTokenInformation(token,1,None,0,c.byref(needed))
        if ok or c.get_last_error()!=122 or not c.sizeof(c.c_void_p)+4<=needed.value<=65536:
            raise ValueError('unexpected TokenUser buffer size')
        buf=c.create_string_buffer(needed.value)
        if not a.GetTokenInformation(token,1,buf,len(buf),c.byref(needed)):
            raise c.WinError(c.get_last_error())
        base=c.addressof(buf)
        ptr=c.cast(buf,c.POINTER(c.c_void_p))[0]
        if not ptr or needed.value>len(buf) or not base<=ptr<=base+needed.value-8:
            raise ValueError('TokenUser SID outside buffer')
        header=c.string_at(ptr,8)
        size=8+4*header[1]
        if header[0]!=1 or ptr+size>base+needed.value or not a.IsValidSid(ptr):
            raise ValueError('invalid token user SID')
        result=c.c_void_p()
        if not a.ConvertSidToStringSidW(ptr,c.byref(result)):
            raise c.WinError(c.get_last_error())
        stack.callback(k.LocalFree,result)
        value=c.wstring_at(result)
        refuse_thread_token(a,k)
        return value


def verify_current_owner(expected_owner):
    if not isinstance(expected_owner,str) or not OWNER_PATTERN.fullmatch(expected_owner):
        raise ValueError('explicit account-like owner SID required')
    if current_user_sid()!=expected_owner:
        raise ValueError('configured owner differs from process token user')
    return {'process_token_user_matches':True,
            'thread_impersonation_detected':False,
            'account_lookup_verified':False,
            'effective_access_verified':False,
            'filesystem_trust_verified':False,
            'trusted_principal_verified':False}
