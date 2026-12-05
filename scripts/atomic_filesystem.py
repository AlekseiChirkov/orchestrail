"""Native no-replace filesystem operations for durable evidence publication."""
import ctypes
import errno
import fcntl
import os
import secrets
import stat
import sys


def _native_function(name, *argtypes, restype=ctypes.c_int):
    function = getattr(ctypes.CDLL(None, use_errno=True), name, None)
    if function is None:
        raise OSError(errno.ENOTSUP, 'required atomic filesystem operation unavailable')
    function.argtypes = argtypes
    function.restype = restype
    return function


def _check_result(result):
    if result != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))


def _require_protected_directory(directory):
    info = os.fstat(directory)
    if info.st_uid != os.geteuid() or info.st_mode & 0o022:
        raise PermissionError(errno.EACCES, 'publication directory must be owner-controlled')
    # Darwin clones inherit ACLs from their destination directory.
    acl_get = _native_function('acl_get_fd_np', ctypes.c_int, ctypes.c_int, restype=ctypes.c_void_p)
    acl_free = _native_function('acl_free', ctypes.c_void_p)
    acl = acl_get(directory, 0x100)  # ACL_TYPE_EXTENDED
    if acl:
        acl_free(acl)
        raise PermissionError(errno.EACCES, 'publication directory has an extended ACL')
    if ctypes.get_errno() != errno.ENOENT:
        _check_result(-1)


def open_publication_file(directory, prefix):
    """Return an unnamed writable file on the publication filesystem."""
    if sys.platform == 'darwin':
        _require_protected_directory(directory)
        # Unlink the empty file before accepting any bytes. The open descriptor
        # remains available for cloning and a crash can leave only an empty file.
        for _ in range(16):
            name = f'.{prefix}-{secrets.token_hex(16)}.tmp'
            try:
                descriptor = os.open(name, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                     0o600, dir_fd=directory)
            except FileExistsError:
                continue
            try:
                os.unlink(name, dir_fd=directory)
                if os.fstat(descriptor).st_nlink != 0:
                    raise OSError(errno.EIO, 'publication staging file still has a name')
                return descriptor
            except BaseException:
                os.close(descriptor)
                raise
        raise FileExistsError(errno.EEXIST, 'publication staging name unavailable')

    unnamed = getattr(os, 'O_TMPFILE', 0)
    if not unnamed:
        raise OSError(errno.ENOTSUP, 'anonymous publication unavailable')
    return os.open('.', unnamed | os.O_RDWR | os.O_CLOEXEC, 0o600, dir_fd=directory)


def install_publication_file(descriptor, directory, name):
    """Install the open source at an absent destination in one kernel operation."""
    if sys.platform == 'darwin':
        _require_protected_directory(directory)
        clone = _native_function('fclonefileat', ctypes.c_int, ctypes.c_int,
                                 ctypes.c_char_p, ctypes.c_uint)
        _check_result(clone(descriptor, directory, os.fsencode(name), 0))
        # The clone has its own inode, which also needs to be durable before
        # the caller syncs its directory or issues a receipt.
        installed = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        try:
            info = os.fstat(installed)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                    or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
                raise OSError(errno.EIO, 'installed publication file changed')
            os.fsync(installed)
        finally:
            os.close(installed)
        return

    link = _native_function('linkat', ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                            ctypes.c_char_p, ctypes.c_int)
    _check_result(link(descriptor, b'', directory, os.fsencode(name), 0x1000))  # AT_EMPTY_PATH


def directory_path(directory):
    """Find the physical path of an open directory descriptor."""
    if sys.platform == 'darwin':
        value = fcntl.fcntl(directory, fcntl.F_GETPATH, bytes(1024))  # Darwin PATH_MAX
        path = os.fsdecode(value.split(b'\0', 1)[0])
        return os.path.realpath(path) if os.path.isabs(path) else path
    return os.readlink('/proc/self/fd/' + str(directory))


def rename_no_replace(source, destination):
    """Rename absolute paths atomically, refusing existing destinations."""
    source, destination = os.fsencode(source), os.fsencode(destination)
    if sys.platform == 'darwin':
        rename = _native_function('renamex_np', ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint)
        _check_result(rename(source, destination, 0x00000004))  # RENAME_EXCL
    else:
        rename = _native_function('renameat2', ctypes.c_int, ctypes.c_char_p,
                                  ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
        _check_result(rename(-100, source, -100, destination, 1))  # AT_FDCWD, RENAME_NOREPLACE
