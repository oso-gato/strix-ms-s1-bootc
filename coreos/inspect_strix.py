#!/usr/bin/env python3
"""Check the running Strix machine via SSH, or read lsblk JSON on stdin."""
import argparse
import json
import re
import subprocess
import sys

import strix_usb
from plan import require

LIMIT = 2**21
FIELDS = "NAME,PATH,SERIAL,TYPE,RM,RO,SIZE,LOG-SEC,PTTYPE,PARTN,PARTLABEL,FSTYPE,LABEL,UUID,START,MOUNTPOINTS,FSAVAIL"


def collect(host):
    if host is None:
        require(not sys.stdin.isatty(), "Supply --ssh or pipe the documented lsblk command to this tool.")
        return sys.stdin.buffer.read(LIMIT + 1)
    require(re.fullmatch(r"(?:[A-Za-z0-9_][A-Za-z0-9_.-]{0,31}@)?[A-Za-z0-9][A-Za-z0-9_.-]{0,252}", host),
            "Use an existing trusted SSH alias or user@hostname.")
    # Send only the read-only port probe. Show its redacted report on
    # stderr and keep the disk JSON entirely inside the local reader.
    cmd = ["ssh", "-T", "-a", "-x", "-S", "none", "-o", "ClearAllForwardings=yes",
           "-o", "StrictHostKeyChecking=yes", "-o", "UpdateHostKeys=no",
           "-o", "PermitLocalCommand=no", "-o", "ConnectTimeout=15",
           host, f"bash -se >&2 && exec lsblk -bJ -o {FIELDS}"]
    with (strix_usb.HERE / "inspect-ports").open("rb") as script, \
            subprocess.Popen(cmd, stdin=script, stdout=subprocess.PIPE) as process:
        raw = process.stdout.read(LIMIT + 1)
        if len(raw) > LIMIT:
            process.kill()
            raise ValueError("Oversized disk report.")
        require(process.wait() == 0, "Check SSH access, the trusted host key and the Ethernet report.")
        return raw


def review(topology, ids):
    def walk(devs):
        for dev in devs:
            yield dev
            yield from walk(dev.get("children", []))

    disks = topology["blockdevices"]
    nodes = list(walk(disks))
    roles = {}
    for role, lower, upper in (("system", 1900, 2100), ("data", 3980, 4020)):
        matches = [d for d in disks if d["type"] == "disk"
                   and re.fullmatch(r"/dev/nvme\d+n\d+", d["path"])
                   and re.fullmatch(r"[A-Za-z0-9_.-]{6,20}", d.get("serial") or "")
                   and strix_usb.drive_id(d["serial"]) == ids[role]]
        require(len(matches) == 1, f"Expected exactly one registered {role} NVMe.")
        dev = roles[role] = matches[0]
        require(lower * 10**9 <= dev["size"] <= upper * 10**9 and dev["log-sec"] == 512
                and dev["ro"] is False and dev["rm"] is False,
                f"Review {role} disk capacity, logical sector size and access.")
        print(f"Registered {role} drive · {dev['size']/10**12:.2f} TB · "
              f"{len(dev.get('children', []))} top-level partitions")
    system, data = roles["system"], roles["data"]
    active = {m for d in walk([system]) for m in d["mountpoints"] if m}
    require(active & {"/", "/sysroot"}, "The system drive is not the running OS. Check it locally.")
    require(all(d["type"] == "part" and not d.get("children") for d in system["children"]),
            "Review nested storage on the system disk.")
    parts = data.get("children", [])
    if len(parts) == 3 and {d.get("partlabel") for d in parts} == {
            "noir-home", "noir-containers", "noir-log"}:
        raise ValueError("Earlier three-volume layout detected. Preserve it and plan a copy and restore.")
    require(data["pttype"] == "gpt" and len(parts) == 4 and {d["partn"] for d in parts} == {1, 2, 3, 4},
            "Expected the later four-partition GPT layout on the 4 TB drive.")
    plan = json.loads(strix_usb.strix_data.plan(ids["data"]))
    for want in plan["parts"]:
        n = want["n"]
        part = next(p for p in parts if p["partn"] == n)
        gap = data["size"] - part["start"] * 512 - part["size"]
        require(part["type"] == "part" and part["path"] == data["path"] + f"p{n}"
                and not part.get("children") and part["ro"] is False and part["fstype"] == "xfs"
                and all(part[key] == want[key] for key in ("start", "partlabel", "label", "uuid"))
                and sum(node.get("uuid") == want["uuid"] for node in nodes) == 1
                and (part["size"] == want["size"] if want["size"] else part["size"] > 0 and 0 < gap <= 4194304),
                f"Check data partition {n}. Layout, size or filesystem identity differs.")
        target = want["target"]
        require(target in part["mountpoints"] and target not in active
                and sum(target in (node.get("mountpoints") or []) for node in nodes) == 1,
                f"{target} is not exclusively on the expected data partition. Check for OS-disk data.")
        free = part.get("fsavail")
        available = f"  {free/2**30:.1f} GiB free" if type(free) == int and 0 <= free <= part["size"] else ""
        print(f"  {n}  {want['partlabel']:17} {part['size']/2**30:7.1f} GiB  {target}{available}")
        if n == 3:
            mounts = set(part["mountpoints"])
            definitions = "/etc/libvirt" in mounts or {"/etc/libvirt/qemu", "/etc/libvirt/storage"} <= mounts
            if not definitions:
                print("  Warning · No libvirt definition mounts reported here. Export guest XML before a reset.")
    print("The running system reports the expected four XFS mounts. Check backups and VM definitions.")
    print("This does not verify ownership, filesystem health, contents or which disk the firmware boots.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", required=True, metavar="OWNER/REPOSITORY")
    parser.add_argument("--ssh", metavar="USER@STRIX", help="Check ports and disks over one trusted SSH connection")
    args = parser.parse_args()
    raw = collect(args.ssh)
    require(0 < len(raw) <= LIMIT, "Missing or oversized disk report.")
    topology = json.loads(raw)
    args.record = args.public_key = None
    args.lacp = False
    ids, _, _ = strix_usb.operator(args, check=True)
    review(topology, ids)


if __name__ == "__main__":
    try:
        main()
    except (json.JSONDecodeError, UnicodeError, TypeError, KeyError, AttributeError,
            RecursionError, OverflowError, OSError, subprocess.SubprocessError):
        sys.exit("No assessment. Check the documented lsblk fields and access to the private inventory.")
    except ValueError as exc:
        sys.exit(f"Stop before any reset. {exc}")
