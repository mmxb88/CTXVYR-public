"""Read-only Win32 handle snapshot; not an authorization or race-proof open."""
import ctypes as c
from ctypes import wintypes as w
from contextlib import ExitStack
import ntpath
import os

from windows_path_policy import components, child_path, attribute_gate


class Info(c.Structure):
    _fields_ = [('attributes', w.DWORD), ('created', w.FILETIME),
                ('accessed', w.FILETIME), ('written', w.FILETIME),
                ('volume', w.DWORD), ('size_high', w.DWORD),
                ('size_low', w.DWORD), ('links', w.DWORD),
                ('index_high', w.DWORD), ('index_low', w.DWORD)]


def api():
    if os.name != 'nt':
        raise OSError('native Windows required')
    k = c.WinDLL('kernel32', use_last_error=True)
    specs = {
        'CreateFileW': ([w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE], w.HANDLE),
        'CloseHandle': ([w.HANDLE], w.BOOL),
        'GetFileType': ([w.HANDLE], w.DWORD),
        'GetDriveTypeW': ([w.LPCWSTR], w.UINT),
        'GetFileInformationByHandle': ([w.HANDLE, c.POINTER(Info)], w.BOOL),
        'GetFinalPathNameByHandleW': ([w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD], w.DWORD),
        'GetVolumeInformationByHandleW': ([w.HANDLE, w.LPWSTR, w.DWORD, c.POINTER(w.DWORD), c.POINTER(w.DWORD), c.POINTER(w.DWORD), w.LPWSTR, w.DWORD], w.BOOL),
    }
    for name, (args, result) in specs.items():
        fn = getattr(k, name)
        fn.argtypes, fn.restype = args, result
    return k


def snapshot(k, path, stack, directory, volume=None):
    # FILE_READ_ATTRIBUTES, share read/write (not delete), OPEN_EXISTING,
    # BACKUP_SEMANTICS | OPEN_REPARSE_POINT. No creation, writes or privilege change.
    handle = k.CreateFileW(path, 0x80, 3, None, 3, 0x02200000, None)
    if handle in (None, c.c_void_p(-1).value):
        raise c.WinError(c.get_last_error())
    stack.callback(k.CloseHandle, handle)
    info = Info()
    if k.GetFileType(handle) != 1:
        raise ValueError('not a disk file')
    if not k.GetFileInformationByHandle(handle, c.byref(info)):
        raise c.WinError(c.get_last_error())
    gate = attribute_gate(info.attributes)
    if gate['directory'] != directory:
        raise ValueError('unexpected object type')
    if not directory and info.links != 1:
        raise ValueError('file must have exactly one hard link')
    fs = c.create_unicode_buffer(64)
    serial = w.DWORD()
    if not k.GetVolumeInformationByHandleW(handle, None, 0, c.byref(serial), None, None, fs, len(fs)):
        raise c.WinError(c.get_last_error())
    if fs.value != 'NTFS' or serial.value != info.volume or (volume is not None and info.volume != volume):
        raise ValueError('unexpected filesystem or volume')
    final = c.create_unicode_buffer(32768)
    n = k.GetFinalPathNameByHandleW(handle, final, len(final), 0)
    if not n or n >= len(final):
        raise OSError('final path unavailable')
    if final.value != '\\\\?\\' + path:
        raise ValueError('final path differs from requested spelling')
    return {'attributes': int(info.attributes), 'directory': directory,
            'volume_serial': int(info.volume), 'file_index': (int(info.index_high) << 32) | int(info.index_low),
            'link_count': int(info.links), 'filesystem': fs.value}


def inspect(root, candidate, *, directory=False):
    """Check path prefixes on a quiescent filesystem; all handles close on return."""
    target = child_path(root, candidate)
    drive, parts = components(target)
    k = api()
    if k.GetDriveTypeW(drive) != 3:
        raise ValueError('local fixed drive required')
    with ExitStack() as stack:
        first = snapshot(k, drive, stack, True)
        prefix = drive
        result = first
        for i, part in enumerate(parts):
            prefix = ntpath.join(prefix, part)
            result = snapshot(k, prefix, stack, i < len(parts)-1 or directory, first['volume_serial'])
        return {**result, 'prefixes_inspected': len(parts)+1,
                'handle_snapshot_passed': True, 'filesystem_trust_verified': False,
                'owner_acl_verified': False, 'race_free_open_verified': False,
                'installation_verified': False}
