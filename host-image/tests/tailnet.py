"""Exercise Strix policy switches without contacting a network or touching host settings."""
import json
import os
import select
import time
from pathlib import Path
import subprocess
import tempfile

source = Path(__file__).resolve().parents[2]
program = (source/"coreos/strix-tailnet").read_text()
join = (source/"coreos/strix-join").read_text()
with tempfile.TemporaryDirectory() as tmp:
    lab = Path(tmp)
    for p in ("sequence", "booted"):
        (lab/p).write_text("1")
    for old, new in (("PATH=/usr/bin:", 'PATH="$LAB":/usr/bin:'), ("$EUID == 0","1 == 1"),
                     ("/usr/share/fedora-strix/sequence",str(lab/"sequence")),
                     ("/run/ostree-booted",str(lab/"booted")), ("/run/ostree-live",str(lab/"live")),
                     ("/run/strix-tailnet.lock",str(lab/"lock")), ("/run/strix-join.lock",str(lab/"join-lock")),
                     ("/var/lib/strix-tailnet-joined",str(lab/"joined")),
                     ("/var/lib/tailscale/tailscaled.state",str(lab/"saved")),
                     ("/usr/bin/tailscale",str(lab/"tailscale")), ("/usr/bin/strix-tailnet",str(lab/"strix-tailnet"))):
        program=program.replace(old,new)
        join=join.replace(old,new)
    for name,body in (("strix-tailnet",program),("strix-join",join)):
        (lab/name).write_text(body)
        (lab/name).chmod(0o700)
    stub=lab/"stub"
    stub.write_text(r'''#!/usr/bin/env bash
set -eu
cd "$LAB"
echo "${0##*/} $*" >> events
case "${0##*/} ${1-}" in
    'getenforce '*) echo Enforcing ;;
    'tailscale wait') test -e online ;;
    'tailscale up')
        [[ $FAIL != login && ! -e online ]]
        [[ $* == "up --accept-dns=false --timeout=5m"* ]]
        [[ ! -v key && ! -v TS_AUTHKEY && ! -v TS_AUTH_KEY ]]
        if [[ "$*" == *--auth-key* ]]; then
            [[ "${!#}" == --auth-key=file:/dev/stdin && $(cat) == tskey-auth-fixture ]]
        fi
        touch online
        if [[ $FAIL != state ]]; then echo yes >saved; fi ;;
    'tailscale status') echo '{"BackendState":"Running","Self":{"ID":"local-test"},"TailscaleIPs":["100.64.0.7"]}' ;;
    'tailscale debug') [[ "$*" == "debug prefs" ]]; cat prefs ;;
    'tailscale set')
        [[ $FAIL != set ]]
        if [[ $# == 3 ]]; then
            [[ $* == 'set --advertise-exit-node=true --ssh=true' && -f enabled && -e online ]]
            jq --arg fail "$FAIL" '.RunSSH=($fail!="ssh") |
                .AdvertiseRoutes=(if $fail=="v6" then ["0.0.0.0/0"] else ["0.0.0.0/0","::/0"] end)' prefs >next
        else
            [[ $# == 2 ]]
            case $2 in
                --ssh=*) jq --argjson on "${2#*=}" '.RunSSH=$on' prefs > next ;;
                --advertise-exit-node=true) jq '.AdvertiseRoutes=["0.0.0.0/0","::/0"]' prefs > next ;;
                --advertise-exit-node=false) jq '.AdvertiseRoutes=[]' prefs > next ;;
                *) exit 4 ;;
            esac
        fi
        mv next prefs ;;
    'systemctl start') [[ $2 == tailscaled.service ]] ;;
    'systemctl is-enabled') [[ -f enabled ]] ;;
    'systemctl enable') [[ $FAIL != systemctl ]]; touch enabled ;;
    'systemctl disable') rm -f enabled ;;
    'sysctl -n') [[ $FAIL != sysctl ]]; [[ -e enabled ]]; echo 1 ;;
    *) exit 3 ;;
esac
''')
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
    # Exercise the complete first-join PTY, including the real defaults
    # helper. Only tailscaled, systemd, sysctl and the disk are simulated.
    joined, online = lab/"joined", lab/"online"
    def fresh():
        for path in (joined,online,enabled,lab/"saved"):
            path.unlink(missing_ok=True)
        reset()

    def login(answer=None, *, auto=True, ok=True, fail=""):
        trace=lab/"events"
        trace.write_bytes(b"")
        env=dict(PATH="/usr/bin",SHELL="/usr/bin/bash",LAB=tmp,FAIL=fail,
                 TS_AUTHKEY="must-be-unset",TS_AUTH_KEY="must-be-unset")
        with subprocess.Popen(["script","-qec","./strix-join"+(" --auto" if auto else ""),"/dev/null"],
                              cwd=lab,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT) as child:
            output=b""
            try:
                if answer is not None:
                    end=time.monotonic()+8
                    while b"Tailscale setup (input hidden): " not in output:
                        assert select.select([child.stdout],[],[],max(0,end-time.monotonic()))[0],output
                        msg=os.read(child.stdout.fileno(),8192)
                        assert msg,output
                        output+=msg
                    child.stdin.write(answer.encode()+b"\n")
                    child.stdin.flush()
                output+=child.communicate(timeout=8)[0]
            finally:
                if child.poll() is None:
                    child.kill()
        history=trace.read_text()
        assert (child.returncode==0)==ok,(fail,output,history)
        for secret in ("tskey-auth-fixture","test-never-printed","must-be-unset"):
            assert secret not in history and secret.encode() not in output
        assert "--accept-risk" not in history and "--advertise-routes" not in history
        return history, output

    for answer in ("", "tskey-auth-fixture"):
        fresh()
        events, output = login(answer)
        assert ("--auth-key=file:/dev/stdin" in events)==bool(answer)
        assert events.count("tailscale set --advertise-exit-node=true --ssh=true")==1
        assert events.index("tailscale up")<events.index("systemctl enable")<events.index("tailscale set")
        assert enabled.exists() and joined.exists() and b"ssh core@100.64.0.7" in output
        assert "tailscale" not in login()[0]
    print("PASS browser and hidden-key enrollment set both roles once and printed no credentials")

    for ssh,exit_node in ((True,True),(False,True),(True,False),(False,False)):
        for role,value in (("exit",exit_node),("ssh",ssh)):
            run(role,"on" if value else "off")
        assert "tailscale set" not in login(auto=False)[0]
        online.unlink()
        events, _ = login("", auto=False)
        assert f"--ssh={str(ssh).lower()} --advertise-exit-node={str(exit_node).lower()}" in events
        assert "tailscale set" not in events and "systemctl enable" not in events
        assert enabled.exists()==exit_node and json.loads(prefs.read_text())["RunSSH"]==ssh
        skipped=run("--enroll")
        assert "tailscale" not in skipped and "systemctl" not in skipped
    print("PASS reauthentication retained all four combinations of SSH and exit settings")

    for answer,fail in (("skip",""),("stray input",""),("","login"),("","state"),("","systemctl"),
                        ("","sysctl"),("","set"),("","ssh"),("","v6")):
        fresh()
        events,_=login(answer,ok=answer=="skip",fail=fail)
        assert not joined.exists()
        if fail in ("","login","state"):
            assert "tailscale set" not in events and not enabled.exists()
        else:
            assert "tailscale up" not in login()[0] and joined.exists()
    fresh()
    reset(AdvertiseRoutes=["192.0.2.0/24"])
    assert "tailscale set" not in login("",ok=False)[0] and not joined.exists()
    print("PASS skip, interrupted sign-in, missing state, partial preference and route-conflict handling")

    (lab/"live").touch()
    assert "tailscale" not in run("exit","on",ok=False)
    (lab/"live").unlink()
    (lab/"sequence").unlink()
    assert "tailscale" not in run("ssh","on",ok=False)
