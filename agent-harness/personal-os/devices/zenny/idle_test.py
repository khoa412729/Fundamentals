"""Use a disposable IDLE editor and verify both path and actual editor text."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    exe = sys.argv[1]
    python = str(Path(sys.executable).resolve())
    subprocess.run([python, "-I", "-S", "-B", "-c", "import tkinter, idlelib"], check=True)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder).resolve() / "Đọc văn bản 01.txt"
        original = "Dòng thứ nhất\r\nSecond line without final newline".encode()
        digest = hashlib.sha256(original).hexdigest()
        path.write_bytes(original)

        def run():
            result = subprocess.run([exe, "desktop", "idle", python, str(path), digest],
                                    stdout=subprocess.PIPE, timeout=40)
            return result.returncode, json.loads(result.stdout)

        code, row = run()
        assert code == 0 and row["status"] == "VERIFIED", row
        evidence = row["evidence"]
        assert evidence["desktop"].startswith("Zenny-") and evidence["pid"] > 0, row
        assert evidence["app"] == "IDLE" and evidence["editorTextEqual"] is True, row
        assert path.read_bytes() == original
        print(row, flush=True)
        path.write_bytes(original + b"changed")
        code, row = run()
        assert code != 0 and row["status"] == "FAILED" and row["error"] == "InvalidDataException", row
        assert path.read_bytes() == original + b"changed"


if __name__ == "__main__":
    main()
