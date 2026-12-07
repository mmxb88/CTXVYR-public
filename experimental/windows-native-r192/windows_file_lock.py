"""Native nonblocking exclusive byte-range lock for an existing NTFS file.

Cooperating-process primitive only. Not a file trust decision or POSIX flock
equivalence. The caller must provide a trusted quiescent path and keep the
file identity stable. No file creation, truncation or permission modification.
"""
import ctypes as c
from ctypes import wintypes as w
from contextlib import contextmanager
import os

import windows_handle_probe as handles
from windows_path_policy import components, attribute_gate


class LockBusy(RuntimeError):
    pass


class Overlapped(c.Structure):
    _fields_ = [('internal', c.c_size_t), ('internal_high', c.c_size_t),
                ('offset', w.DWORD), ('offset_high', w.DWORD),
                ('event', w.HANDLE)]


@contextmanager
def exclusive_lock(path):
    drive, parts = components(path)
    if not parts:
        raise ValueError('existing file required')
    canonical = drive + '\\'.join(parts)
    k = handles.api()
    for name, args in (
        ('LockFileEx', [w.HANDLE,w.DWORD,w.DWORD,w.DWORD,w.DWORD,c.POINTER(Overlapped)]),
        ('UnlockFileEx', [w.HANDLE,w.DWORD,w.DWORD,w.DWORD,c.POINTER(Overlapped)]),
    ):
        fn = getattr(k,name)
        fn.argtypes, fn.restype = args,w.BOOL
    if k.GetDriveTypeW(drive)!=3:
        raise ValueError('fixed drive required')
    # GENERIC_READ | GENERIC_WRITE, sharing read/write but not deletion.
    # OPEN_EXISTING and OPEN_REPARSE_POINT. No write is issued.
    h=k.CreateFileW(canonical,0xc0000000,3,None,3,0x00200000,None)
    if h in (None,c.c_void_p(-1).value):
        raise c.WinError(c.get_last_error())
    locked=False
    ov=Overlapped()
    try:
        info=handles.Info()
        if k.GetFileType(h)!=1:
            raise ValueError('disk file required')
        if not k.GetFileInformationByHandle(h,c.byref(info)):
            raise c.WinError(c.get_last_error())
        if attribute_gate(info.attributes)['directory'] or info.links!=1:
            raise ValueError('ordinary single-link file required')
        fs=c.create_unicode_buffer(64)
        serial=w.DWORD()
        if not k.GetVolumeInformationByHandleW(h,None,0,c.byref(serial),None,None,fs,len(fs)):
            raise c.WinError(c.get_last_error())
        if fs.value!='NTFS' or serial.value!=info.volume:
            raise ValueError('NTFS required')
        final=c.create_unicode_buffer(32768)
        n=k.GetFinalPathNameByHandleW(h,final,len(final),0)
        if not n or n>=len(final) or final.value!='\\\\?\\'+canonical:
            raise ValueError('unexpected final path')
        # A fixed one-byte range at offset zero, even in an empty file.
        # LOCKFILE_EXCLUSIVE_LOCK | LOCKFILE_FAIL_IMMEDIATELY.
        if not k.LockFileEx(h,3,0,1,0,c.byref(ov)):
            error=c.get_last_error()
            if error==33:  # ERROR_LOCK_VIOLATION
                raise LockBusy('lock already held')
            raise c.WinError(error)
        locked=True
        yield {'exclusive_range_lock_held':True,'offset':0,'length':1,
               'volume_serial':int(info.volume),
               'file_index':(int(info.index_high)<<32)|int(info.index_low),
               'filesystem_trust_verified':False,'owner_acl_verified':False,
               'posix_flock_equivalent':False}
    finally:
        try:
            if locked and not k.UnlockFileEx(h,0,1,0,c.byref(ov)):
                raise c.WinError(c.get_last_error())
        finally:
            k.CloseHandle(h)
