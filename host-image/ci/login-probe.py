"""Drive a real SSH login shell on the throwaway KVM guest, without a remote command."""
import os
import re
import select
import subprocess
import sys
import time

mode, port, *extra = sys.argv[1:]
assert port.isdigit() and 0 < int(port) < 65536
assert mode in ("defer", "existing", "quiet", "strix-cancel") and not extra
options = ["-i", "key", "-o", "UserKnownHostsFile=known_hosts"]
ssh = ["ssh", "-F", "/dev/null", "-tt", "-p", port, "-o", "IdentitiesOnly=yes",
       "-o", "StrictHostKeyChecking=yes", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
       *options, "core@127.0.0.1"]
proc = subprocess.Popen(ssh, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        env={**os.environ, "TERM": "dumb"})
log = bytearray()
prompt = b"Tailscale setup (input hidden): "


def wait(text, seconds=45):
    deadline = time.monotonic() + seconds
    while text not in log:
        timeout = deadline - time.monotonic()
        if timeout <= 0 or not select.select([proc.stdout], [], [], timeout)[0]:
            raise TimeoutError(f"Timed out waiting for {text!r}")
        data = os.read(proc.stdout.fileno(), 8192)
        if not data:
            raise RuntimeError(f"SSH ended before {text!r}")
        log.extend(data)
        if mode == "existing" and b"Setup is pending." in log:
            raise RuntimeError("The host did not finish initializing its conversations")


def send(line):
    proc.stdin.write(line.encode() + b"\n")
    proc.stdin.flush()


try:
    if mode == "strix-cancel":
        wait(b"Type 'ERASE STRIX_SYSTEM' to install Strix on /dev/nvme", 90)
        send("ERASE STRIX_DATA")
        wait(b"Cancelled before writing.")
    elif mode == "defer":
        wait(prompt)
        send("skip")
        wait(b"Deferred.", 95)
    elif mode == "existing":
        wait(b"Managed Tailscale SSH is on.")
        wait(b"Strix offers an exit.")
        wait(b"ssh core@100.")
        wait(b"Ready. Run codex-box for host management", 75)
    # The login helper can still own the tty after its final message.
    # Wait for the unprivileged Bash prompt before sending shell input.
    wait(b"$ ")
    # Never accept the command's terminal echo as a successful shell.
    send("printf 'SHELL-%s\\n' READY; exit")
    wait(b"SHELL-READY")
    assert proc.wait(timeout=12) == 0
    assert log.count(prompt) == (1 if mode == "defer" else 0)
    assert b"to install Fedora CoreOS" not in log
    if mode == "quiet":
        assert b"Starting Tailscale" not in log
        assert b"Approve the Codex" not in log and b"Private login detected." not in log
        assert b"Setup is pending." not in log and b"Ready. Run codex-box" not in log
    print(f"PASS ordinary SSH login, {mode}")
except Exception:
    # Never log login URLs, even in a throwaway test.
    tail = log.decode(errors="replace")[-1350:]
    print(re.sub(r"https?://\S+", "<url>", tail), file=sys.stderr)
    raise
finally:
    if proc.poll() is None:
        proc.kill()
        proc.wait()
