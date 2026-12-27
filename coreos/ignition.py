"""Build the self-contained installed configuration for Strix."""
import base64
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
LOCAL = "/var/usrlocal"
SHARE = f"{LOCAL}/share/codex-box"
SUPPORT = f"{LOCAL}/share/codex-coreos"


def config(key):
    return {
        "ignition": {"version": "3.5.0"},
        "passwd": {"users": [{"name": "core", "sshAuthorizedKeys": [key]}]},
        "storage": {"files": []},
        "systemd": {"units": [{"name": "console-login-helper-messages-gensnippet-ssh-keys.service",
                               "enabled": True}]},
    }


def add(cfg, path, data, mode=0o644):
    source = base64.b64encode(data).decode("ascii")
    cfg["storage"]["files"].append({"path": path, "mode": mode,
                                    "contents": {"source": "data:;base64," + source}})


def encode(obj):
    return (json.dumps(obj, separators=(",", ":"), sort_keys=True) + "\n").encode()


def installed(key):
    host = config(key)
    add(host, "/etc/profile.d/95-strix-login.sh", (HERE / "login.sh").read_bytes())
    add(host, "/etc/hostname", b"strix\n")
    for source, target in (
        ("codex-box", "bin/codex-box"), ("codex-box-build", "libexec/codex-box-build"),
        ("checks.py", "libexec/codex-box-checks"),
    ):
        add(host, f"{LOCAL}/{target}", (REPO / source).read_bytes(), 0o755)
    for name in ("Containerfile", "install-codex.sh", "build-tree", "sessions.py", "terminal.conf", "HOST.md"):
        add(host, f"{SHARE}/{name}", (REPO / name).read_bytes(), 0o755 if name == "build-tree" else 0o644)
    add(host, f"{SUPPORT}/Tools.Containerfile", (HERE / "Tools.Containerfile").read_bytes())
    for filename, target in (
        ("strix-join", "bin/strix-join"), ("host-setup", "bin/host-setup"),
        ("firstboot", "libexec/codex-firstboot"), ("tools", "libexec/codex-tools"),
        ("python3", "libexec/codex-coreos/python3"),
    ):
        add(host, f"{LOCAL}/{target}", (HERE / filename).read_bytes(), 0o755)
    add(host, "/etc/systemd/user/codex-box-checks.service.d/coreos.conf",
        b"[Service]\nEnvironment=PATH=/usr/local/libexec/codex-coreos:/usr/local/bin:/usr/bin\n"
        b"ExecStartPost=/usr/local/libexec/codex-tools wait-checks\nRestartSec=5s\n")
    host["systemd"]["units"].append({"name": "codex-firstboot.service", "enabled": True,
                                      "contents": (HERE / "codex-firstboot.service").read_text()})
    return host
