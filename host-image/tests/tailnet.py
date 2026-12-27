"""Exercise Strix policy switches without contacting a network or touching host settings."""
import json
from pathlib import Path
import subprocess
import tempfile

source = Path(__file__).resolve().parents[2]
program = (source/"coreos/strix-tailnet").read_text()
with tempfile.TemporaryDirectory() as tmp:
    lab = Path(tmp)
    for p in ("sequence", "booted"):
        (lab/p).write_text("1")
    for old, new in (("PATH=/usr/bin:", 'PATH="$LAB":/usr/bin:'), ("$EUID == 0","1 == 1"),
                     ("/usr/share/fedora-strix/sequence",str(lab/"sequence")),
                     ("/run/ostree-booted",str(lab/"booted")), ("/run/ostree-live",str(lab/"live")),
                     ("/run/strix-tailnet.lock",str(lab/"lock"))):
        program=program.replace(old,new)
    stub=lab/"stub"
    stub.write_text(r'''#!/usr/bin/env bash
set -eu
cd "$LAB"
echo "${0##*/} $*" >> events
case "${0##*/} $1" in
    'getenforce '*) echo Enforcing ;;
    'tailscale status') echo '{"BackendState":"Running","Self":{"ID":"local-test"}}' ;;
    'tailscale debug') [[ "$*" == "debug prefs" ]]; cat prefs ;;
    'tailscale set')
        [[ $# == 2 && $FAIL != set ]]
        case $2 in
            --ssh=*) jq --argjson on "${2#*=}" '.RunSSH=$on' prefs > next ;;
            --advertise-exit-node=true) jq '.AdvertiseRoutes=["0.0.0.0/0","::/0"]' prefs > next ;;
            --advertise-exit-node=false) jq '.AdvertiseRoutes=[]' prefs > next ;;
            *) exit 4 ;;
        esac
        mv next prefs ;;
    'systemctl is-enabled') [[ -f enabled ]] ;;
    'systemctl enable') [[ $FAIL != systemctl ]]; touch enabled ;;
    'systemctl disable') rm -f enabled ;;
    'sysctl -n') [[ $FAIL != sysctl ]]; [[ -e enabled ]]; echo 1 ;;
    *) exit 3 ;;
esac
'''.replace('${0##*/} $1','${0##*/} ${1-}'))
    stub.chmod(0o700)
    for cmd in ("tailscale", "getenforce", "systemctl", "sysctl"):
        (lab/cmd).symlink_to(stub)
    enabled=lab/"enabled"
    prefs=lab/"prefs"
    def reset(**extras):
        prefs.write_text(json.dumps(dict({"RunSSH":False, "AdvertiseRoutes":None,
                                          "Secret":"test-never-printed"}, **extras)))
    def run(*args, ok=True, fail=""):
        (lab/"events").write_bytes(b"")
        r=subprocess.run(["bash","-c",program,"test",*args], capture_output=True,text=True,
                         env={"LAB":tmp,"FAIL":fail},timeout=10)
        assert (r.returncode==0)==ok, (args,r)
        assert "test-never-printed" not in r.stdout+r.stderr
        log=(lab/"events").read_text()
        assert "--advertise-routes" not in log and "--accept-risk" not in log and "sysctl -w" not in log
        print("PASS Strix tailnet"," ".join(args),fail, "applied" if ok else "refused")
        return log
    reset()
    assert "tailscale set" not in run("status")
    assert "tailscale set" not in run("exit",ok=False)
    assert "tailscale set" not in run("router","on",ok=False)
    for fail in ("systemctl","sysctl","set"):
        run("exit","on",ok=False,fail=fail)
        assert not enabled.exists()
    assert "systemctl" not in run("ssh","on")
    run("exit","on")
    run("exit","on")
    assert enabled.exists() and json.loads(prefs.read_text())["RunSSH"]
    run("exit","on",ok=False,fail="set")
    assert enabled.exists()
    run("exit","off")
    assert not enabled.exists() and json.loads(prefs.read_text())["RunSSH"]
    assert "systemctl" not in run("ssh","off")
    for other in ({"ExitNodeID":"another"}, {"ExitNodeIP":"100.78.1.2"},
                  {"AutoExitNode":"any"}, {"AdvertiseRoutes":["192.0.2.0/24"]}):
        reset(**other)
        assert "tailscale set" not in run("exit","on",ok=False)
        assert not enabled.exists()
    (lab/"live").touch()
    assert "tailscale" not in run("exit","on",ok=False)
    (lab/"live").unlink()
    (lab/"sequence").unlink()
    assert "tailscale" not in run("ssh","on",ok=False)
