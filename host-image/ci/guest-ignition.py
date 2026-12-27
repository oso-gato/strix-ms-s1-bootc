"""Render Strix Ignition for a single disposable QEMU guest."""
import base64
import hashlib
import sys
import subprocess
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "coreos"))
assert sys.argv[1:] == ["strix"]
key = Path("key.pub").read_text().strip()
script = Path(__file__).resolve().parents[2] / "coreos/strix.py"
subprocess.run([sys.executable, "-B", script, "--public-key", "key.pub", "--output", "native.ign"], check=True)
data = Path("native.ign").read_bytes()
guest = json.loads(data)
assert guest["passwd"]["users"] == [{"name": "core", "sshAuthorizedKeys": [" ".join(key.split()[:2])]}]
assert set(guest["storage"]) == {"files"}
checks = []
for item in guest["storage"]["files"]:
    content = base64.b64decode(item["contents"]["source"].split(",", 1)[1], validate=True)
    checks.append(f'{hashlib.sha256(content).hexdigest()}  {item["path"]}\n')
Path("native-files.sha256").write_text("".join(checks))
Path("native.ign").write_bytes(data)
print(f'Generated native.ign {hashlib.sha256(data).hexdigest()}, {len(checks)} files')
