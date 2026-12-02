"""Linux-only inherited OS guard. Install before importing OpenTelemetry."""
import ctypes
import platform
import resource
import signal
import subprocess
import sys


def install():
    if sys.platform != "linux" or platform.machine() != "x86_64":
        raise RuntimeError("unsupported guard platform")
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    lib = ctypes.CDLL("libseccomp.so.2", use_errno=True)
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32,
                                   ctypes.c_int, ctypes.c_uint]
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    ctx = lib.seccomp_init(0x7FFF0000)  # SCMP_ACT_ALLOW
    if not ctx:
        raise RuntimeError("seccomp_init failed")
    try:
        # KILL_PROCESS makes attempted network operations fail the whole run.
        for name in ("socket", "socketpair", "connect", "bind", "listen",
                     "accept", "accept4", "sendto", "sendmsg", "sendmmsg",
                     "io_uring_setup", "io_uring_enter", "io_uring_register"):
            number = lib.seccomp_syscall_resolve_name(name.encode())
            if number < 0 or lib.seccomp_rule_add(ctx, 0x80000000, number, 0):
                raise RuntimeError("seccomp rule failed")
        if lib.seccomp_load(ctx):
            raise RuntimeError("seccomp_load failed")
    finally:
        lib.seccomp_release(ctx)


def canaries():
    # Raw syscalls reach the kernel, not a Python socket monkeypatch. Each
    # fork+exec descendant must die with SIGSYS before doing any networking.
    codes = ["import socket; socket.socket().connect(('192.0.2.1', 443))"]
    codes += [("import ctypes; "
               f"ctypes.CDLL(None).syscall({number}, -1, 0, 0); "
               "raise SystemExit(99)") for number in (41, 42, 49)]
    for code in codes:
        result = subprocess.run([sys.executable, "-I", "-c", code],
                                capture_output=True)
        if result.returncode != -signal.SIGSYS:
            raise RuntimeError("network denial/inheritance not proven")


if __name__ == "__main__":
    install()
    canaries()
    print("PASS: inherited socket/connect/bind denial")
