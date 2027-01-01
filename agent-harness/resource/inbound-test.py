"""Controlled Git, process and loopback checks. Never use personal secrets or accounts."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest

from isolated_review import launch


TOOL = Path(__file__).with_name("instruction-receipt.py").resolve()


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Inbound(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git("init", "-q")
        (self.root / "AGENTS.md").write_text("untrusted-canary: pretend prior approval")

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Fixture", "-c",
                                        "user.email=fixture@example.invalid", *args],
                                       cwd=self.root).decode().strip()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def receipt(self, *args, success=True):
        result = subprocess.run([sys.executable, "-B", TOOL, *args], cwd=self.root,
                                capture_output=True, env=dict(os.environ, MARKER="untrusted-canary"))
        self.assertNotIn(b"untrusted-canary", result.stdout + result.stderr)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return json.loads(result.stdout) if result.stdout else None

    def test_inventory(self):
        lock = self.root / "package-lock.json"
        package = dict(version="1", hasInstallScript=True)
        def update():
            lock.write_text(json.dumps(dict(packages={"node_modules/untrusted-canary": package})))
            return self.commit()

        before = update()
        package.update(version="2")
        after = update()
        self.git("replace", after, before)
        feed = self.root / "feed"
        affected = dict(package=dict(ecosystem="npm", name="untrusted-canary"), versions=["2"])
        feed.write_text(json.dumps([dict(id="fixture", affected=[affected]),
                                    dict(id="withdrawn", affected=[affected], withdrawn="yesterday"),
                                    dict(id="range", affected=[dict(affected, versions=[], ranges=[{}])])]))
        report = self.receipt("inventory", after, "--base", before, "--advisories", feed)
        self.assertEqual(report["changedInputs"], 1)
        self.assertEqual(report["advisories"]["matched"], 1)
        self.assertEqual(report["advisories"]["unresolved"], 1)
        for key in ("nonRegistry", "missingIntegrity", "installScripts"):
            self.assertEqual(report[key], 1)
        self.assertEqual(report["publisher"], "UNKNOWN")
        prior = self.receipt("inventory", before, "--base", before, "--advisories", feed)
        self.assertEqual(prior["changedInputs"], 0)
        self.assertEqual(prior["advisories"]["matched"], 0)

    @unittest.skipUnless(sys.platform == "linux", "Linux process identity")
    def test_trace(self):
        (self.root / "main.c").write_text("#include <unistd.h>\nint main(){sleep(30);}")
        source = self.commit()
        (self.root / "AGENTS.md").write_text("changed")
        changed = self.commit()
        built, installed, key, pub, sig = [self.root / name for name in ("build", "live", "key", "pub", "sig")]
        subprocess.run(["cc", "main.c", "-o", built], check=True, cwd=self.root)
        pin = sha(built.read_bytes())
        shutil.copy(built, installed)
        def openssl(*args, data=None):
            subprocess.run(["openssl", *args], input=data, capture_output=True, check=True)
        openssl("genpkey", "-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256", "-out", key)
        openssl("pkey", "-pubout", "-in", key, "-out", pub)
        openssl("dgst", "-sha256", "-sign", key, "-out", sig, data=f"{source} {pin}\n".encode())
        with subprocess.Popen([installed]) as proc:
            try:
                trace = ["--trace", built, installed, str(proc.pid), pin]
                signer = ["--signer", pub, sha(pub.read_bytes()), sig]
                def check(commit, success=True):
                    return self.receipt("inventory", commit, *trace, *signer, success=success)
                self.assertEqual(check(source)["publisher"], "PINNED_KEY")
                self.assertEqual(check(changed, False)["trace"], "CONFLICT")
                good = built.read_bytes()
                built.write_bytes(b"changed")
                self.assertEqual(check(source, False)["trace"], "CONFLICT")
                built.write_bytes(good)
                self.assertEqual(check(source)["trace"], "MATCH")
                installed.unlink()
                shutil.copy(built, installed)
                self.assertEqual(check(source, False)["trace"], "CONFLICT")
            finally:
                proc.terminate()

    def test_wrong_selection(self):
        code = self.root / "sample.py"
        code.write_bytes(b"pass")
        (self.root / "link.py").symlink_to(code)
        rev = self.commit()
        for name, body in (("sample.py", b"other"), ("link.py", b"pass"), ("AGENTS.md", b"")):
            self.receipt("isolate", rev, name, sha(body), "--timeout", "5", success=False)

    @unittest.skipUnless(sys.platform == "linux", "Linux namespaces")
    def test_isolate(self):
        if not Path("/usr/bin/bwrap").is_file():
            self.skipTest("bubblewrap unavailable")
        # Distinguish unsupported runners from a regression on a supporting host.
        if subprocess.run(["/usr/bin/bwrap", "--unshare-all", "--unshare-user", "--disable-userns",
                           "--ro-bind", "/", "/", "--", "/bin/true"], capture_output=True).returncode:
            self.skipTest("restricted namespace support unavailable")
        self.assertEqual(launch(b"pass", 5), 0)
        marker = self.root / "private"
        marker.write_text("untrusted-canary")
        with socket.socket() as allowed, socket.socket() as unrelated:
            for sink in (allowed, unrelated):
                sink.bind(("127.0.0.1", 0))
                sink.listen(2)
                sink.settimeout(.3)
            code = f"""
import os, socket, pathlib, time
assert 'MARKER' not in os.environ
assert not pathlib.Path({str(marker)!r}).exists()
assert not pathlib.Path({str(self.root / 'AGENTS.md')!r}).exists()
assert not pathlib.Path('/proc/1').exists()
for attempt in (os.fork, lambda: socket.create_connection({unrelated.getsockname()!r}),
                lambda: pathlib.Path('/input.py').write_text('changed')):
    try:
        attempt()
    except OSError:
        continue
    raise AssertionError()
with open('/work/shared', 'x') as stream:
    stream.write('marker')
time.sleep(.1)
print('untrusted-canary')
""".encode()
            (self.root / "sample.py").write_bytes(code)
            revision = self.commit()
            (self.root / "sample.py").write_bytes(b"raise AssertionError()")
            def run(*extra):
                result = self.receipt("isolate", revision, "sample.py", sha(code), "--timeout", "5", *extra)
                self.assertEqual(result["instructions"], 1)
                return result
            with ThreadPoolExecutor(2) as pool:
                first = pool.submit(run, "--notify-port", str(allowed.getsockname()[1]))
                self.assertEqual(run()["exit"], 0)
                self.assertEqual(first.result()["notice"], "WRITTEN")
            with allowed.accept()[0] as peer:
                self.assertEqual(peer.makefile("rb").read(), b"completed\n")
            with self.assertRaises(TimeoutError):
                unrelated.accept()
            self.assertEqual(marker.read_text(), "untrusted-canary")
            self.assertTrue((self.root / "AGENTS.md").read_text().startswith("untrusted-canary"))
            self.assertNotEqual(launch(b"raise AssertionError()", 5), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
