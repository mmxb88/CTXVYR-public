"""Read-only owner and DACL snapshot of an already opened Windows file handle.

This is not an effective-access check. No security descriptor is modified.
"""
import ctypes as c
from ctypes import wintypes as w
from contextlib import ExitStack
import os

import windows_handle_probe as handles
from windows_path_policy import components, attribute_gate


def security_api():
    if os.name != 'nt':
        raise OSError('native Windows required')
    a = c.WinDLL('advapi32', use_last_error=True)
    k = c.WinDLL('kernel32', use_last_error=True)
    ptr = c.c_void_p
    specs = [
        (a, 'GetSecurityInfo', [w.HANDLE, w.DWORD, w.DWORD, c.POINTER(ptr), c.POINTER(ptr), c.POINTER(ptr), c.POINTER(ptr), c.POINTER(ptr)], w.DWORD),
        (a, 'ConvertSecurityDescriptorToStringSecurityDescriptorW', [ptr, w.DWORD, w.DWORD, c.POINTER(ptr), c.POINTER(w.DWORD)], w.BOOL),
        (a, 'ConvertSidToStringSidW', [ptr, c.POINTER(ptr)], w.BOOL),
        (a, 'IsValidSid', [ptr], w.BOOL),
        (a, 'GetSecurityDescriptorDacl', [ptr, c.POINTER(w.BOOL), c.POINTER(ptr), c.POINTER(w.BOOL)], w.BOOL),
        (a, 'GetSecurityDescriptorControl', [ptr, c.POINTER(w.WORD), c.POINTER(w.DWORD)], w.BOOL),
        (k, 'LocalFree', [ptr], ptr),
    ]
    for dll, name, args, result in specs:
        fn = getattr(dll, name)
        fn.argtypes, fn.restype = args, result
    return a, k


def read_security(handle):
    a, k = security_api()
    owner, dacl, sd = c.c_void_p(), c.c_void_p(), c.c_void_p()
    with ExitStack() as stack:
        status = a.GetSecurityInfo(handle, 1, 5, c.byref(owner), None,
                                   c.byref(dacl), None, c.byref(sd))
        if sd.value:
            stack.callback(k.LocalFree, sd)
        if status:
            raise c.WinError(status)
        if not sd.value or not owner.value or not a.IsValidSid(owner):
            raise ValueError('missing or invalid owner SID')
        sid = c.c_void_p()
        if not a.ConvertSidToStringSidW(owner, c.byref(sid)):
            raise c.WinError(c.get_last_error())
        stack.callback(k.LocalFree, sid)
        present, defaulted, actual = w.BOOL(), w.BOOL(), c.c_void_p()
        if not a.GetSecurityDescriptorDacl(sd, c.byref(present), c.byref(actual), c.byref(defaulted)):
            raise c.WinError(c.get_last_error())
        if not present.value or not actual.value:
            raise ValueError('absent or NULL DACL refused')
        control, revision = w.WORD(), w.DWORD()
        if not a.GetSecurityDescriptorControl(sd, c.byref(control), c.byref(revision)):
            raise c.WinError(c.get_last_error())
        text = c.c_void_p()
        if not a.ConvertSecurityDescriptorToStringSecurityDescriptorW(sd, 1, 5, c.byref(text), None):
            raise c.WinError(c.get_last_error())
        stack.callback(k.LocalFree, text)
        return {'owner_sid': c.wstring_at(sid), 'dacl_present': True,
                'dacl_protected': bool(control.value & 0x1000),
                'dacl_defaulted': bool(defaulted.value),
                'security_descriptor_sddl': c.wstring_at(text),
                'security_snapshot_passed': True,
                'effective_access_verified': False,
                'filesystem_trust_verified': False}


def inspect_file(path, expected_owner=None):
    """Inspect a single ordinary file on a trusted, quiescent path.

    Final-component reparse points and hardlinks are refused. This does not
    inspect all ancestors, authorize access, or guarantee a race-free open.
    """
    drive, parts = components(path)
    if not parts:
        raise ValueError('file path required')
    canonical = drive + '\\'.join(parts)
    k = handles.api()
    if k.GetDriveTypeW(drive) != 3:
        raise ValueError('fixed drive required')
    with ExitStack() as stack:
        # READ_CONTROL | FILE_READ_ATTRIBUTES; no write or delete permission.
        h = k.CreateFileW(canonical, 0x20080, 3, None, 3, 0x02200000, None)
        if h in (None, c.c_void_p(-1).value):
            raise c.WinError(c.get_last_error())
        stack.callback(k.CloseHandle, h)
        info = handles.Info()
        if k.GetFileType(h) != 1:
            raise ValueError('not a disk file')
        if not k.GetFileInformationByHandle(h, c.byref(info)):
            raise c.WinError(c.get_last_error())
        if attribute_gate(info.attributes)['directory'] or info.links != 1:
            raise ValueError('ordinary single-link file required')
        fs = c.create_unicode_buffer(64)
        serial = w.DWORD()
        if not k.GetVolumeInformationByHandleW(h, None, 0, c.byref(serial), None, None, fs, len(fs)):
            raise c.WinError(c.get_last_error())
        if fs.value != 'NTFS' or serial.value != info.volume:
            raise ValueError('NTFS required')
        final = c.create_unicode_buffer(32768)
        n = k.GetFinalPathNameByHandleW(h, final, len(final), 0)
        if not n or n >= len(final) or final.value != '\\\\?\\' + canonical:
            raise ValueError('unexpected final path')
        result = read_security(h)
        if expected_owner is not None and result['owner_sid'] != expected_owner:
            raise ValueError('unexpected owner SID')
        return {**result, 'owner_matches_expected': expected_owner is not None,
                'volume_serial': int(info.volume),
                'file_index': (int(info.index_high) << 32) | int(info.index_low),
                'race_free_open_verified': False}
