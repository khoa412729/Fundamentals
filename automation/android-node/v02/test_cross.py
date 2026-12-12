import json, tempfile
from pathlib import Path
from admission import admit,instant
with tempfile.TemporaryDirectory() as tmp:
    ticket=json.loads(Path("fixture-ticket.json").read_text())
    receipt=admit("ab"*32,ticket,"ANDROID-REQ-"+"1"*32,Path(tmp)/"fixture.sqlite",instant("2026-12-12T06:10:00.000Z"))
    assert admit("ab"*32,ticket,"ANDROID-REQ-"+"1"*32,Path(tmp)/"fixture.sqlite",instant("2026-12-12T06:10:01.000Z"))==receipt
    Path("fixture-receipt.json").write_text(json.dumps(receipt),encoding="utf-8")
print("PYTHON_SIGNED_FIXTURE_READY")
