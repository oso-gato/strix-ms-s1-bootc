#!/usr/bin/env python3
"""Exercise the actual login shell on a test PTY with no accounts or host services."""
from pathlib import Path
import fcntl
import subprocess
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as tmp:
    lab = Path(tmp)
    stamp = lab / "home/.codex-box/host-initialized"
    ready = lab / "var/lib/codex-coreos/ready"
    joined = lab / "var/lib/strix-tailnet-joined"
    machine = lab / "etc/machine-id"
    installed = lab / "usr/share/fedora-strix/sequence"
    join = lab / "usr/local/bin/strix-join"
    trace = lab / "trace"
    for path in (stamp, ready, machine, installed, join, lab / "run/ostree-booted", lab / "bin/id"):
        path.parent.mkdir(exist_ok=True, parents=True)
    (lab / "run/ostree-booted").touch()
    machine.write_text("first\n")
    src = (root / "coreos/host-setup").read_text()
    src = src.replace("export PATH=/usr/local/bin:/usr/bin:/usr/sbin", 'export PATH="$LAB/bin:/usr/bin"')
    for prefix in ("/run/", "/var/lib/", "/usr/local/", "/usr/share/", "/etc/machine-id"):
        src = src.replace(prefix, tmp + prefix)
    (lab / "host-setup").write_text(src)
    stub = lab / "stub"
    stub.write_text(r'''#!/usr/bin/bash
set -eu
name=${0##*/}
echo "$name $*" >>"$LAB/trace"
case "$name" in
    id) echo core ;;
    getenforce) if [[ $CASE == permissive ]]; then echo Permissive; else echo Enforcing; fi ;;
    sudo)
        [[ $1 == -n && ( $2 == "$LAB/usr/local/bin/strix-join" || $2 == systemctl ) ]]
        shift
        exec "$@" ;;
    strix-join)
        [[ $1 == --auto ]]
        if [[ $CASE != skip ]]; then touch "$LAB/var/lib/strix-tailnet-joined"; fi ;;
    systemctl)
        if [[ $1 == start && $CASE != failed ]]; then touch "$LAB/var/lib/codex-coreos/ready"; fi
        [[ $CASE != inactive ]] ;;
    codex-box)
        [[ $CODEX_BOX_ROLE == host && ! -e /proc/$$/fd/8 ]]
        case "$*" in
            'login status') test -e "$LAB/signed-in" ;;
            'login --device-auth')
                [[ $CASE != interrupted ]] || exit 130
                if [[ $CASE != unconfirmed ]]; then touch "$LAB/signed-in"; fi ;;
            'init-host') [[ $CASE != incomplete ]] ;;
            *) exit 2 ;;
        esac ;;
    *) exit 2 ;;
esac
''')
    stub.chmod(0o700)
    for cmd in ("id", "getenforce", "sudo", "systemctl", "codex-box"):
        (lab / "bin" / cmd).symlink_to(stub)
    join.symlink_to(stub)

    def run(case, success=True, interactive=True):
        env = dict(HOME=str(lab / "home"), PATH="/usr/bin", LAB=tmp, CASE=case, SHELL="/usr/bin/bash")
        trace.write_text("")
        command = ["bash", "host-setup", "--auto"]
        if interactive:
            command = ["script", "-qec", " ".join(command), "/dev/null"]
        proc = subprocess.run(command, cwd=lab, env=env, input="", text=True,
                              capture_output=True, timeout=10)
        calls = trace.read_text()
        assert (proc.returncode == 0) == success, (case, calls, proc.stdout, proc.stderr)
        print("PASS Strix sign-in", case)
        return calls

    assert "sudo" not in run("wrong-image", False)
    installed.write_text("1\n")
    assert "sudo" not in run("permissive", False)
    assert "sudo" not in run("noninteractive", False, interactive=False)
    with (stamp.parent / "setup.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert "sudo" not in run("already-active")
    assert "strix-join" in run("skip") and not joined.exists()
    assert "codex-box" not in run("failed", False) and not ready.exists() and joined.exists()
    assert "codex-box" not in run("inactive", False)
    for failure in ("interrupted", "unconfirmed", "incomplete"):
        assert "device-auth" in run(failure, False) and not stamp.exists()
    assert "device-auth" not in run("resume") and stamp.exists()
    assert "codex-box" not in run("quiet")
    original = stamp.read_text()
    machine.write_text("second\n")
    joined.unlink()
    ready.unlink()
    assert "strix-join" in run("skip") and not ready.exists()
    actions = run("reuse-home")
    assert actions.index("strix-join") < actions.index("codex-firstboot") < actions.index("init-host")
    assert "device-auth" not in actions and stamp.read_text() != original
    assert "codex-box" not in run("quiet-after-reset")
