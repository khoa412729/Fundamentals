"""Launch one independently reviewed Python blob on supported Linux hosts."""
import argparse
import ctypes
import errno
import hashlib
import os
import socket
import subprocess
import tempfile


def restrict_processes(stream):
    # Load a native libseccomp filter after bubblewrap finishes namespace setup.
    api = ctypes.CDLL("libseccomp.so.2")
    api.seccomp_init.restype = ctypes.c_void_p
    context = ctypes.c_void_p(api.seccomp_init(0x7fff0000))  # SCMP_ACT_ALLOW
    if not context:
        raise OSError("seccomp init")
    try:
        for name in (b"fork", b"vfork", b"clone", b"clone3", b"unshare", b"setns",
                     b"ptrace", b"io_uring_setup", b"socket", b"socketpair", b"bpf",
                     b"add_key", b"request_key", b"keyctl"):
            number = api.seccomp_syscall_resolve_name(name)
            if number == -1 or api.seccomp_rule_add(context, 0x50000 | errno.EPERM, number, 0):
                raise OSError("seccomp rule")
        if api.seccomp_export_bpf(context, stream.fileno()):
            raise OSError("seccomp export")
        stream.seek(0)
    finally:
        api.seccomp_release(context)


def launch(body, timeout):
    with tempfile.TemporaryFile() as code, tempfile.TemporaryFile() as rules:
        code.write(body)
        code.seek(0)
        restrict_processes(rules)
        args = ["/usr/bin/bwrap", "--unshare-all", "--unshare-user", "--disable-userns",
                "--new-session", "--die-with-parent", "--cap-drop", "ALL",
                "--clearenv", "--setenv", "HOME", "/work", "--hostname", "review",
                "--tmpfs", "/work", "--tmpfs", "/tmp", "--chdir", "/work",
                "--ro-bind", "/usr/lib", "/usr/lib", "--symlink", "usr/lib", "/lib",
                "--ro-bind-try", "/usr/lib64", "/usr/lib64", "--symlink", "usr/lib64", "/lib64",
                "--ro-bind", "/usr/bin/python3", "/usr/bin/python3",
                "--ro-bind-data", str(code.fileno()), "/input.py",
                "--seccomp", str(rules.fileno()), "--", "/usr/bin/python3", "-I", "-B", "-S",
                "/input.py"]
        return subprocess.run(args, pass_fds=(code.fileno(), rules.fileno()), cwd="/",
                              env={}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=timeout).returncode


def isolate(snapshot, group, blob, args):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commit")
    parser.add_argument("path")
    parser.add_argument("sha256")
    parser.add_argument("--timeout", required=True, type=int)
    parser.add_argument("--notify-port", type=int)
    options = parser.parse_args(args)
    if options.timeout <= 0 or (options.notify_port is not None and not 1 <= options.notify_port <= 65535):
        raise ValueError("invalid task")
    name = os.fsencode(options.path)
    tree = snapshot(options.commit)
    mode, kind, oid = tree[name].split()
    if (mode not in (b"100644", b"100755") or kind != b"blob" or
            group(name, mode) or not name.endswith(b".py")):
        raise ValueError("select regular Python code")
    body = blob(oid)
    if hashlib.sha256(body).hexdigest() != options.sha256:
        raise ValueError("blob mismatch")
    result = dict(commit=options.commit, sha256=options.sha256, instructions=sum(
        bool(group(path, info.split()[0])) for path, info in tree.items()))
    result["exit"] = launch(body, options.timeout)
    # Only the host owns the endpoint. Child output never crosses this boundary.
    if options.notify_port and result["exit"] == 0:
        result["notice"] = "UNCONFIRMED"
        try:
            with socket.create_connection(("127.0.0.1", options.notify_port), options.timeout) as stream:
                stream.sendall(b"completed\n")
                result["notice"] = "WRITTEN"
        except OSError:
            pass
    return result
