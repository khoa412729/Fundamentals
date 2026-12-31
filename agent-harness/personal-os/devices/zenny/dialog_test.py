"""Observe a real common dialog against a disposable pinned Unicode path."""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    exe = sys.argv[1]
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder).resolve() / "Tài liệu thử nghiệm 01.txt"
        data = "Đối chiếu nội dung\r\n".encode()
        path.write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()

        def run(pin, success):
            p = subprocess.run([exe, "dialog", str(path), pin], timeout=30, stdout=subprocess.PIPE)
            result = json.loads(p.stdout)
            assert (p.returncode == 0) == success, result
            if success:
                assert result["status"] == "VERIFIED" and result["desktop"].startswith("Zenny-"), result
                assert Path(result["selected"]).samefile(path)
                assert result["bytes"] == len(data) and result["sha256"] == digest
                print("dialog verified", result["foregroundEndpointsEqual"], result["clipboardSequenceEqual"])
            else:
                assert result["status"] == "FAILED", result

        run(digest.upper(), True)
        assert path.read_bytes() == data
        path.write_bytes(data + b"changed")
        run(digest, False)
        path.unlink()
        run(digest, False)


if __name__ == "__main__":
    main()
