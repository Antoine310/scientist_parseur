"""Private subprocess entry point for the trusted, pinned local server."""
import ctypes as c
import errno
import os
import socket
import sys


class Comparison(c.Structure):
    _fields_ = [("arg", c.c_uint), ("op", c.c_int), ("value", c.c_uint64), ("other", c.c_uint64)]


def restrict_network() -> None:
    lib = c.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [c.c_uint32]
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
    lib.seccomp_rule_add_array.argtypes = [c.c_void_p, c.c_uint32, c.c_int, c.c_uint, c.POINTER(Comparison)]
    lib.seccomp_load.argtypes = lib.seccomp_release.argtypes = [c.c_void_p]
    ctx = lib.seccomp_init(0x7fff0000)  # allow local computation
    if not ctx:
        raise RuntimeError("no filter")
    try:
        # Only AF_UNIX sockets, and no outbound connect. The controller initiates each request.
        other = Comparison(0, 1, socket.AF_UNIX, 0)  # SCMP_CMP_NE
        for name in (b"socket", b"socketpair", b"connect", b"io_uring_setup"):
            nr = lib.seccomp_syscall_resolve_name(name)
            test = name.startswith(b"socket")
            if nr < 0 or lib.seccomp_rule_add_array(ctx, 0x50000 | errno.EPERM, nr,
                                                   int(test), c.byref(other) if test else None):
                raise RuntimeError("network rule")
        if lib.seccomp_load(ctx):
            raise RuntimeError("network filter")
    finally:
        lib.seccomp_release(ctx)
    for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX):
        try:
            with socket.socket(family) as sock:
                if family == socket.AF_UNIX:
                    sock.connect("nonexistent.sock")
        except PermissionError as exc:
            if exc.errno == errno.EPERM:
                continue
        raise RuntimeError("network restriction not confirmed")


if __name__ == "__main__":
    restrict_network()
    server, weights = sys.argv[1:]
    os.execv(server, [server, "--model", weights, "--alias", "rq3-local", "--host", "pilot.sock",
                      "--threads", "2", "--threads-http", "1", "--parallel", "1", "-c", "8192",
                      "--n-gpu-layers", "0", "--offline", "--no-warmup", "--no-mmproj", "--no-webui",
                      "--no-ui-mcp-proxy", "--no-agent", "--no-slots", "--no-cache-prompt",
                      "--no-context-shift", "--no-cache-idle-slots"])
