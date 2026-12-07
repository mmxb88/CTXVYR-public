"""Restrictive DACL snapshot policy for ordinary sensitive Windows files.

Not an effective-access calculation or a race-proof authorization decision.
"""
import ctypes as c
from ctypes import wintypes as w
from contextlib import ExitStack
import re
import struct

import windows_acl_probe as probe

SYSTEM = 'S-1-5-18'
# FILE_GENERIC_READ plus GENERIC_READ. No write, delete, ownership,
# DACL mutation, execute, or other unknown rights for untrusted trustees.
READ_ONLY = 0x80120089
OWNER_PATTERN = re.compile(r'S-1-5-21-(?:[0-9]+-){3}[0-9]+', re.ASCII)


class AclSize(c.Structure):
    _fields_ = [('count', w.DWORD), ('used', w.DWORD), ('free', w.DWORD)]


def parse_sddl(sddl):
    """Use native Windows parsing; accept only explicit simple allow ACEs."""
    a, k = probe.security_api()
    ptr = c.c_void_p
    specs = {
        'ConvertStringSecurityDescriptorToSecurityDescriptorW': ([w.LPCWSTR,w.DWORD,c.POINTER(ptr),c.POINTER(w.DWORD)],w.BOOL),
        'GetAclInformation': ([ptr,w.LPVOID,w.DWORD,w.DWORD],w.BOOL),
        'GetAce': ([ptr,w.DWORD,c.POINTER(ptr)],w.BOOL),
    }
    for name,(args,result) in specs.items():
        fn = getattr(a,name)
        fn.argtypes,fn.restype = args,result
    sd = ptr()
    with ExitStack() as stack:
        if not a.ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl,1,c.byref(sd),None):
            raise c.WinError(c.get_last_error())
        stack.callback(k.LocalFree,sd)
        present,defaulted,dacl = w.BOOL(),w.BOOL(),ptr()
        if not a.GetSecurityDescriptorDacl(sd,c.byref(present),c.byref(dacl),c.byref(defaulted)):
            raise c.WinError(c.get_last_error())
        control,revision = w.WORD(),w.DWORD()
        if not a.GetSecurityDescriptorControl(sd,c.byref(control),c.byref(revision)):
            raise c.WinError(c.get_last_error())
        if not present.value or not dacl.value or defaulted.value or not control.value & 0x1000:
            raise ValueError('explicit protected non-NULL DACL required')
        size = AclSize()
        if not a.GetAclInformation(dacl,c.byref(size),c.sizeof(size),2):
            raise c.WinError(c.get_last_error())
        if not 0 < size.count <= 256 or not 8 <= size.used <= 65535:
            raise ValueError('unsupported ACL size')
        aces = []
        for i in range(size.count):
            ace = ptr()
            if not a.GetAce(dacl,i,c.byref(ace)):
                raise c.WinError(c.get_last_error())
            offset = ace.value - dacl.value
            if not 8 <= offset <= size.used-8:
                raise ValueError('invalid ACE bounds')
            kind,flags,length,mask = struct.unpack('<BBHI',c.string_at(ace,8))
            if kind != 0 or flags != 0 or length < 16 or offset+length > size.used:
                raise ValueError('unsupported ACE type, flags or size')
            raw = c.string_at(ace.value+8,length-8)
            if raw[0] != 1 or len(raw) != 8+4*raw[1]:
                raise ValueError('invalid SID layout')
            sid = ptr(ace.value+8)
            if not a.IsValidSid(sid):
                raise ValueError('invalid SID')
            text = ptr()
            if not a.ConvertSidToStringSidW(sid,c.byref(text)):
                raise c.WinError(c.get_last_error())
            try:
                aces.append((c.wstring_at(text),mask))
            finally:
                k.LocalFree(text)
        return aces


def evaluate(snapshot, expected_owner):
    """Only the configured account-like SID and SYSTEM may receive write ACEs.

    Caller must establish that the configured SID is a trusted individual
    principal, not a group. This policy does not prove that identity.
    """
    if not isinstance(expected_owner,str) or not OWNER_PATTERN.fullmatch(expected_owner):
        raise ValueError('explicit account-like owner SID required')
    if snapshot.get('security_snapshot_passed') is not True or snapshot.get('owner_sid') != expected_owner:
        raise ValueError('unexpected owner')
    if snapshot.get('dacl_present') is not True or snapshot.get('dacl_protected') is not True or snapshot.get('dacl_defaulted') is not False:
        raise ValueError('protected explicit DACL required')
    aces = parse_sddl(snapshot['security_descriptor_sddl'])
    for sid,mask in aces:
        if sid not in (expected_owner,SYSTEM) and mask & ~READ_ONLY:
            raise ValueError('untrusted trustee has non-read rights')
    if not any(sid==expected_owner and mask for sid,mask in aces):
        raise ValueError('explicit owner ACE required')
    return {'restricted_dacl_snapshot_passed':True,'ace_count':len(aces),
            'effective_access_verified':False,'filesystem_trust_verified':False,
            'race_free_open_verified':False,'trusted_principal_verified':False}


def inspect_file(path, expected_owner):
    return evaluate(probe.inspect_file(path,expected_owner),expected_owner)
