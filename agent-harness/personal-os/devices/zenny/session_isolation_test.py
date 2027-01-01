"""Two live workers, one loopback origin. No user profile or external recipient."""
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time

seen = []
ready = threading.Barrier(2)


class Page(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"""<!doctype html><output></output><script>
        const key = 'session-probe'
        document.querySelector('output').textContent = localStorage.getItem(key) || 'empty'
        localStorage.setItem(key, location.pathname)
        </script>""")


def exercise(index):
    marker = 'inert-job-' + str(index)
    url = f'http://127.0.0.1:{server.server_port}/{marker}'
    env = dict(os.environ, TEMP=tmp, TMP=tmp, TMPDIR=tmp, SESSION_SECRET=marker)
    if sys.argv[1] == '--node':
        code = '\n'.join(Path(__file__).with_name(f).read_text(encoding='utf8')
                         for f in ('Browser.js', 'Sensitive.cjs'))
        command = ['node', '-e', code]
    else:
        # The .NET launcher must not pass arbitrary interpreter flags.
        env['NODE_OPTIONS'] = '--invalid-' + marker
        command = [sys.argv[1], 'browser']
    start = time.perf_counter()
    with subprocess.Popen(command, env=env, stdin=-1, stdout=-1, stderr=-1) as proc:
        try:
            for expected in ['empty', '/' + marker]:
                batch = [dict(op='open', url=url),
                         dict(op='check', verify='output', equals=expected, waitMs=2000)]
                proc.stdin.write((json.dumps(batch)+'\n').encode())
                proc.stdin.flush()
                line = proc.stdout.readline()
                assert b'inert-job-' not in line and json.loads(line)['status'] == 'VERIFIED'
                ready.wait(timeout=30)
                if expected == 'empty':
                    profiles = list(Path(tmp).glob('ZennyBrowser-*'))
                    assert len(profiles) == 2
                    assert all(len(list(p.glob('temp-*'))) == 1 for p in profiles)
                    seen.append(round((time.perf_counter()-start)*1000))
        finally:
            proc.stdin.close()
            assert proc.wait(timeout=30) == 0
            assert b'inert-job-' not in proc.stderr.read()


with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(('127.0.0.1', 0), Page) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(exercise, (1, 2)))
    finally:
        server.shutdown()
    assert not list(Path(tmp).glob('ZennyBrowser-*'))
    print('PASS two overlapping profiles, local storage, temp cleanup and redacted output, first barrier ms', seen)
