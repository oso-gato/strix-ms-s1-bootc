# Strix validation

The [Strix image workflow](../.github/workflows/images.yml) and the
[operator tools](../coreos/strix_usb.py) belong to `oso-gato/strix-ms-s1-bootc`.
The [test record](docs/strix-enrollment-20261227.json) links the revisions,
job logs and selected checks. These are isolated test builds. No production
signature was issued and no physical computer was reset.

## Strix recovery on two drives

The [UEFI USB run](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52157118223/job/161281251278) booted from a personalized copy of the live
image. The test controller, SSH keys, VPN identities and disk serials were
disposable. Only the workstation copy used a lab signature. The shipping
tool refused that signature.

- A wrong serial stopped installation. The accepted plan wrote the
  virtual 2 TB system disk. After removal of the USB the system booted
  with SELinux enforcing. Without `--reuse-data`, the allocation map
  and marker regions on the 4 TB data disk stayed unchanged.
- The explicit reuse test rejected blank storage, an invalid retained
  home and a disk with the right filesystems but the wrong serial.
  The running installation passed the [read-only disk inspection](../coreos/inspect_strix.py).
- Two fresh system disks used the same four XFS volumes. The first user's
  old key failed after reset. The selected key worked. A rootless Podman
  volume survived under home and a system volume survived on the separate
  containers partition. The two VMs read their saved disks after restart.
- The replacement host re-enrolled Tailscale with a new identity. The
  host box and both conversation IDs survived in the old home. A real
  [Fedora Dev client](https://github.com/oso-gato/fedora-dev/blob/bf163b920bba50007b3750b99db439e7be20fa25/host-check)
  received host validation replies after recovery.

### From Dev to the host and back

A [second check](ci/check-handoff) ran after a cold boot with the actual
Codex servers, nested rootless containers and local mailboxes. An offline
responder supplied scripted model turns. The review conversation picked up
custom requests. The original Dev conversation received two failures, made
two corrections, completed a custom and a standard check, and retired both
temporary trees. This verifies message delivery and recovery. The quality
of a live model's judgment was outside the test.

Chrome authenticated to private Cockpit. System, Files, Podman, Network,
SELinux, OSTree and Virtual Machines all displayed live guest data.

## Network access

### First enrollment and reconnects

The [enrollment tests](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52157118223/job/161281251705) ran the installer prompts in a terminal
with simulated account responses. Both the browser and hidden-key paths
set the two defaults after the first successful login. Reauthentication
preserved all four on/off combinations. The tests also covered deferral,
interruption, missing state, partial settings and existing route conflicts.

The [direct disk test](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52157118223/job/161281251643) used real Tailscale processes on a
disposable network. Its control server simulated approval of the exit
routes. After enrollment and again after a cold boot, the running Strix
system had managed SSH and both exit routes enabled. It advertised no
home subnet. Ethernet bonding was off. The [two-disk test](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52157118223/job/161281251278)
also checked the defaults on a replacement OS disk with retained data.

- A separate node connected to `core` with SSH client keys, agent and
  passwords disabled. It opened a terminal, confirmed that the validation
  service was active and ran Codex in the rootless box. The test policy
  refused `root`. The client checked the saved server key after restart.
- The peer selected Strix as an exit. An IPv4 and an IPv6 connection
  reached isolated test servers through Strix. The destinations saw
  the exit's addresses. Managed SSH still worked at the same time.
- Switching off managed SSH restored ordinary OpenSSH and kept the exit
  working. Switching off the exit kept managed SSH working. Both choices
  stayed off after another cold boot, a normal login and a manual check
  with `strix-join`. Key-based SSH still worked.

The [macOS SSH test](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52141427117/job/161231111260) used Apple OpenSSH 10.5p1 on macOS
26.7.3. The [temporary test script](https://github.com/oso-gato/strix-ms-s1-bootc/blob/25a5e1d116abe96f7af5ad67256b6cbcbabaf1e6/host-image/ci/verify-apple)
ran two local Tailscale nodes on one Apple Silicon runner. It disabled
SSH client credentials, reconnected with the pinned host key, opened
a terminal and checked that the test policy refused `root`. This tested
the Mac client separately from the CoreOS VM. The operator's access
policy, exit approval, Mac, iPad and Prompt 3 remain unverified.
See [sign-in instructions](../STRIX.md#tailscale).

### Ethernet

The [network test](ci/guest-strix-net) gave NetworkManager two simulated
Ethernet ports and an isolated Linux 802.3ad switch. It ran
`strix-network-bond on` and `strix-network-bond off`. Both links joined
the bond, obtained a DHCP lease and exchanged packets. Staging the return
to independent Ethernet kept the active link working. With the switch
back in standalone mode, one port obtained a DHCP lease and passed traffic.

## Virtual machines

[Libvirt](ci/guest-strix-vm) booted and recovered two UEFI Linux guests.
One used nested KVM without a TPM. One used software CPU emulation with a
TPM 2.0 emulator. The default libvirt network was active and set to
autostart. Each VM kept its definition, UUID, NVRAM and disk contents.
The TPM-backed guest kept its TPM state.

The [direct boot](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52157118223/job/161281251643) and [USB run](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52157118223/job/161281251278) each checked two
cold starts of a full Fedora CoreOS guest under libvirt. [The probe](ci/guest-strix-tpm)
confirmed that QEMU used KVM. It checked UEFI, enforcing SELinux, TPM 2.0,
DHCP through the libvirt NAT network and saved TPM state. It required two
distinct boot IDs. The guest used two virtual CPUs, 4 GiB RAM, q35, host
CPU passthrough and the TPM CRB interface.

The guest reports results through a dedicated virtio channel. The test
verifies the complete message, with a different ID on the second boot.
It logs CPU and disk activity and allows up to twelve minutes per boot.
There is no automatic retry or fallback to software CPU emulation.

The earlier serial tests explain the channel choice. The first
[serial log](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52140909758/job/161229406942)
was empty on restart. Another [test guest](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52146070495/job/161245885621)
reached the login prompt but its probe output stopped when the console
reset. Separate serial ports [passed a direct test](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52150292187/job/161259394055).
A [slower worker](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52150292187/job/161259394038)
was still starting Linux when the second boot hit its time limit.
The final guest omits emulated ISA serial ports. The Strix host console
is unchanged. These hosted VM runs do not measure native Strix performance
or cover Secure Boot, Windows or guest disk encryption.

## Agent installation and sessions

[Offline installation checks](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52157118223/job/161281251705) covered the Fedora RPM preference,
official release metadata, failed DNS and connection attempts, rejected
certificates, invalid digests and incomplete asset lists. A separate
local check simulated an unreachable release API and validated the
official Linux x86-64 Codex 0.180.0 archive against its SHA-256 value.
Both roles passed the [terminal and session tests](../SESSIONS.md#reproduce-the-tests)
in a local Linux test environment. These used real PTYs and scripted
model responses without production credentials. The host and Dev clients
reconnected and redrew after resizing. Each Codex role passed server
replacement and queue replay. A [separate handoff test](../tests/cycle.py)
restarted both agents and the watcher with a reply pending. The original
Dev thread received the failed check and a successful second result.

## Workstation and hardware limits

[Apple Silicon running macOS 26.7.3](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52140909758/job/161229406618)
and [Linux](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52140909758/job/161229406924)
passed the USB preparation and read-only inspection tests. Media writes
were simulated. The matching public-key and disk inventory checks did
not examine the physical computer.

The workstation [inspection tool](../coreos/inspect_strix.py) was also
tested over a real loopback OpenSSH connection isolated in a network
namespace with a synthetic inventory, NICs and disks. A host-key mismatch
prevented execution. One trusted connection returned both reports. The
reader rejected a mismatched data drive and an unexpected controller.
The [command card](../Strix-Controls.html) ran offline in Chromium at
12 widths. All eight command values matched the terminal instructions.
Blocked clipboard access and disabled JavaScript left the text usable.

The [hardware check](strix/rootfs/usr/bin/strix-check) verified the
installed firmware and signed driver files. The rehearsal explicitly
required it to reject a VM as physical hardware. The live NetworkManager
and Bluetooth service tests use virtual hardware. Before deployment,
verify backups and the [physical storage layout](../STRIX-STORAGE.md).
Actual NIC negotiation, switch configuration, Wi-Fi and Bluetooth,
GPU, NPU, USB boot, firmware settings, guest workloads and personal
service logins remain hardware or account checks.

The [earlier Strix checks](docs/strix-independent-20261227.json) predate
the current network defaults. Use the first-enrollment results above to
evaluate this revision.

Historical [installer evidence](docs/strix-recovery-20261227.json)
predates the independent Strix release channel. Its downloads and
trust identities are not installation inputs for this candidate.
