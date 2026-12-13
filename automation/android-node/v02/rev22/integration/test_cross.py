import json,tempfile
from pathlib import Path
from admission import admit,instant
with tempfile.TemporaryDirectory() as tmp:
    ticket=json.loads(Path("ticket.json").read_text())
    pin=Path("pin.txt").read_text().strip()
    now=instant("2026-12-12T06:09:01.000Z")
    receipt=admit("ab"*32,ticket,"ANDROID-REQ-"+"1"*32,Path(tmp)/"test.sqlite",now,pin)
    assert admit("ab"*32,ticket,"ANDROID-REQ-"+"1"*32,Path(tmp)/"test.sqlite",now,pin)==receipt
    Path("python-receipt.json").write_text(json.dumps(receipt),encoding="utf-8")
print("PYTHON_SIGNED_INTEGRATION_FIXTURE_READY")
