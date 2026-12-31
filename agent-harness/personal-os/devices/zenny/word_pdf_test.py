"""Pin, conflict and schema checks without Office; add --word for an initialized desktop."""
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    exe = str(Path(sys.argv[1]).resolve())
    user = ctypes.windll.user32
    user.GetForegroundWindow.restype = ctypes.c_void_p
    before = user.GetForegroundWindow(), user.GetClipboardSequenceNumber()

    def command(*args, ok=True):
        result = subprocess.run([exe, *args], capture_output=True, timeout=110)
        row = json.loads(result.stdout)
        assert (result.returncode == 0) == ok and (row['status'] == 'VERIFIED') == ok, row
        return row

    def request(src, dst, digest, ok):
        fields = dict(source=str(src), target=str(dst), sha256=digest)
        messages = [
            dict(id=1, method='initialize', params=dict(protocolVersion='2025-06-18',
                 capabilities={}, clientInfo=dict(name='word_pdf_test', version='1'))),
            dict(method='notifications/initialized'),
            dict(id=2, method='tools/list', params={}),
            dict(id=3, method='tools/call', params=dict(name='zenny_word_pdf', arguments=fields))]
        data = ''.join(json.dumps(dict(jsonrpc='2.0', **m)) + '\n' for m in messages)
        replies = subprocess.check_output([exe, 'mcp'], input=data.encode(), timeout=110).splitlines()
        _, methods, reply = [json.loads(line)['result'] for line in replies]
        method, = [tool for tool in methods['tools'] if tool['name'] == 'zenny_word_pdf']
        assert set(method['inputSchema']['required']) == set(fields)
        assert reply['isError'] != ok
        return json.loads(reply['content'][0]['text'])

    def check(dst, row):
        data = dst.read_bytes()
        assert row['status'] == 'VERIFIED' and row['pages'] >= 1
        assert row['bytes'] == len(data) and row['sha256'] == sha(dst)
        assert data.startswith(b'%PDF-') and b'%%EOF' in data[-1024:]

    with tempfile.TemporaryDirectory(prefix='Zenny PDF ') as folder:
        directory = Path(folder).resolve()
        source = directory / 'Bài học.docx'
        target = directory / 'Phiếu.pdf'
        source.write_bytes(b'modified')
        digest = sha(source)
        stale = '0' * 64
        for path, pin in [(target, stale), (target, 'invalid'), (target.with_suffix('.txt'), digest)]:
            command('word-pdf', source, path, pin, ok=False)
            assert not path.exists()
        assert request(source, target, stale, False)['status'] == 'UNVERIFIED'
        assert not target.exists()
        target.write_bytes(b'keep')
        command('word-pdf', source, target, digest, ok=False)
        request(source, target, digest, False)
        assert target.read_bytes() == b'keep' and sha(source) == digest
        assert not list(directory.glob('.zh-*'))
        print('PASS stale pin, invalid extension and target preservation via CLI and MCP')
        if '--word' not in sys.argv:
            return
        source.unlink()
        target.unlink()
        text = directory / 'lesson.txt'
        text.write_text('Bài học\n' + 'Tiếng Việt, chữ và số 123.\n' * 145, encoding='utf-8')
        command('word', text, source)
        digest = sha(source)
        row = command('word-pdf', source, target, digest.upper())
        check(target, row)
        assert row['pages'] > 1
        other = directory / 'Bản in.PDF'
        reply = request(source, other, digest, True)
        check(other, reply)
        assert reply['pages'] == row['pages']
        assert sha(source) == digest and not list(directory.glob('.zh-*'))
        print('PASS native Word and Windows PDF page counts, pages', row['pages'],
              'foreground endpoints equal', before[0] == user.GetForegroundWindow(),
              'clipboard sequence equal', before[1] == user.GetClipboardSequenceNumber())


if __name__ == '__main__':
    main()
