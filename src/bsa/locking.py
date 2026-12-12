"""Process-owned locks for private local run directories."""

import os
import stat
from contextlib import contextmanager

from bsa.snapshot import nonsymlink_path

if os.name == "nt":
    import ctypes
    import errno
    import msvcrt
    import time
    from ctypes import wintypes

    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _create = _kernel.CreateFileW
    _create.argtypes = (
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    )
    _create.restype = wintypes.HANDLE
    _get_information = _kernel.GetFileInformationByHandleEx
    _get_information.argtypes = (
        wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD,
    )
    _get_information.restype = wintypes.BOOL
    _close = _kernel.CloseHandle
    _close.argtypes = (wintypes.HANDLE,)
    _close.restype = wintypes.BOOL

    def _open_lock(path):
        # Open the reparse point itself. Deny delete sharing while the handle is held.
        read_write = 0xC0000000
        share_read_write = 0x3
        open_always = 4
        open_reparse_point = 0x00200000
        handle = _create(str(path), read_write, share_read_write, None,
                         open_always, open_reparse_point, None)
        if handle == wintypes.HANDLE(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            attributes = (wintypes.DWORD * 2)()
            file_attribute_tag_info = 9
            if not _get_information(
                handle, file_attribute_tag_info, attributes, ctypes.sizeof(attributes),
            ):
                raise ctypes.WinError(ctypes.get_last_error())
            if attributes[0] & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise OSError("Lock path is a reparse point")
            return msvcrt.open_osfhandle(handle, os.O_RDWR | os.O_BINARY)
        except BaseException:
            _close(handle)
            raise

    def _acquire(descriptor):
        # Lock one byte at offset zero, including on an empty lock file.
        deadline = time.monotonic() + 30
        while True:
            try:
                msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
                return
            except OSError as error:
                if error.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                    raise
                if time.monotonic() >= deadline:
                    raise TimeoutError("Timed out acquiring the run lock") from error
                time.sleep(0.05)

else:
    import fcntl

    def _open_lock(path):
        return os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)

    def _acquire(descriptor):
        fcntl.flock(descriptor, fcntl.LOCK_EX)


@contextmanager
def run_lock(path):
    path = nonsymlink_path(path)
    descriptor = _open_lock(path)
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not os.path.samestat(
            info, path.lstat(),
        ):
            raise OSError("Lock path must be a regular, unshared file")
        _acquire(descriptor)
        yield
    finally:
        os.close(descriptor)
