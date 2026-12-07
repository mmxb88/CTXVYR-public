"""Experimental retained-handle contract for a dedicated NTFS lock file.

Caller must independently trust ancestors above the configured root and keep
the filesystem quiescent. No product integration, data writes, or effective
access/race-free traversal claims. All handles are closed on context exit.
"""
import ctypes as c
from ctypes import wintypes as w
from contextlib import ExitStack, contextmanager
import ntpath

import windows_handle_probe as handles
import windows_acl_probe as acl
import windows_acl_policy as policy
import windows_identity as identity
from windows_file_lock import LockBusy, Overlapped
from windows_path_policy import components, child_path, attribute_gate


def open_checked(k, path, stack, directory, access, volume=None):
    h=k.CreateFileW(path,access,3,None,3,0x02200000,None)
    if h in (None,c.c_void_p(-1).value):
        raise c.WinError(c.get_last_error())
    stack.callback(k.CloseHandle,h)
    info=handles.Info()
    if k.GetFileType(h)!=1:
        raise ValueError('not a disk file')
    if not k.GetFileInformationByHandle(h,c.byref(info)):
        raise c.WinError(c.get_last_error())
    if attribute_gate(info.attributes)['directory']!=directory:
        raise ValueError('unexpected object type')
    if not directory and info.links!=1:
        raise ValueError('single-link file required')
    fs=c.create_unicode_buffer(64)
    serial=w.DWORD()
    if not k.GetVolumeInformationByHandleW(h,None,0,c.byref(serial),None,None,fs,len(fs)):
        raise c.WinError(c.get_last_error())
    if fs.value!='NTFS' or serial.value!=info.volume or (volume is not None and serial.value!=volume):
        raise ValueError('unexpected filesystem or volume')
    final=c.create_unicode_buffer(32768)
    n=k.GetFinalPathNameByHandleW(h,final,len(final),0)
    if not n or n>=len(final) or final.value!='\\\\?\\'+path:
        raise ValueError('unexpected final path')
    return h,int(info.volume),(int(info.index_high)<<32)|int(info.index_low)


def lock_api(k):
    for name,args in (
        ('LockFileEx',[w.HANDLE,w.DWORD,w.DWORD,w.DWORD,w.DWORD,c.POINTER(Overlapped)]),
        ('UnlockFileEx',[w.HANDLE,w.DWORD,w.DWORD,w.DWORD,c.POINTER(Overlapped)]),
    ):
        fn=getattr(k,name)
        fn.argtypes,fn.restype=args,w.BOOL


@contextmanager
def guarded_lock(root, candidate, expected_owner):
    drive, root_parts=components(root)
    if not root_parts:
        raise ValueError('dedicated root below drive root required')
    target=child_path(root,candidate)
    _,parts=components(target)
    identity.verify_current_owner(expected_owner)
    k=handles.api()
    lock_api(k)
    if k.GetDriveTypeW(drive)!=3:
        raise ValueError('fixed drive required')
    with ExitStack() as stack:
        _,volume,_=open_checked(k,drive,stack,True,0x80)
        prefix=drive
        checked=[]
        for i,part in enumerate(parts):
            prefix=ntpath.join(prefix,part)
            last=i==len(parts)-1
            within=i>=len(root_parts)-1
            access=0xc0020080 if last else (0x20080 if within else 0x80)
            handle,_,index=open_checked(k,prefix,stack,not last,access,volume)
            if within:
                policy.evaluate(acl.read_security(handle),expected_owner)
                checked.append(handle)
        ov=Overlapped()
        if not k.LockFileEx(handle,3,0,1,0,c.byref(ov)):
            error=c.get_last_error()
            if error==33:
                raise LockBusy('lock already held')
            raise c.WinError(error)
        try:
            # Recheck the SAME handles after obtaining the lock. These are
            # snapshots; ACLs can still change later and are not frozen.
            identity.verify_current_owner(expected_owner)
            for item in checked:
                policy.evaluate(acl.read_security(item),expected_owner)
            yield {'combined_snapshot_passed':True,'process_token_user_matches':True,
                   'exclusive_range_lock_held':True,'protected_objects_checked':len(checked),
                   'prefixes_inspected':len(parts)+1,'volume_serial':volume,
                   'file_index':index,'external_ancestors_acl_verified':False,
                   'effective_access_verified':False,'filesystem_trust_verified':False,
                   'race_free_open_verified':False,'installation_verified':False}
        finally:
            if not k.UnlockFileEx(handle,0,1,0,c.byref(ov)):
                raise c.WinError(c.get_last_error())
