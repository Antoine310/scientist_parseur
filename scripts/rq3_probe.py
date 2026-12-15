"""Fixed Linux receipt probe. No model, plugins or external commands."""
import ctypes as c
import errno
from hashlib import sha256
import os
import socket
import sys


def restrict() -> None:
    lib = c.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [c.c_uint32]
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
    lib.seccomp_rule_add.argtypes = [c.c_void_p, c.c_uint32, c.c_int, c.c_uint]
    lib.seccomp_load.argtypes = [c.c_void_p]
    lib.seccomp_release.argtypes = [c.c_void_p]
    deny = 0x00050000 | errno.EPERM  # SCMP_ACT_ERRNO
    allow = 0x7fff0000  # SCMP_ACT_ALLOW
    ctx = lib.seccomp_init(deny)
    if not ctx:
        raise RuntimeError("no filter")
    try:
        for name in (b"read", b"write", b"close", b"exit", b"exit_group", b"rt_sigreturn",
                     b"brk", b"mmap", b"munmap", b"mremap", b"madvise", b"futex"):
            nr = lib.seccomp_syscall_resolve_name(name)
            if nr < 0 or lib.seccomp_rule_add(ctx, allow, nr, 0):
                raise RuntimeError("filter rule")
        if lib.seccomp_load(ctx):
            raise RuntimeError("filter load")
    finally:
        lib.seccomp_release(ctx)


def check_denial(operation) -> None:
    try:
        operation()
    except PermissionError as exc:
        if exc.errno == errno.EPERM:
            return
    raise RuntimeError("isolation not confirmed")


if __name__ == "__main__":
    restrict()
    check_denial(lambda: os.open("canary", os.O_RDONLY))
    check_denial(socket.socket)
    payload = sys.stdin.buffer.read(65537)
    if not 0 < len(payload) <= 65536:
        os._exit(2)
    os.write(1, sha256(payload).hexdigest().encode("ascii"))
    os._exit(0)
