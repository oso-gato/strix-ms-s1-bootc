# Strix validation

The [Strix image workflow](../.github/workflows/images.yml) and the
[operator tools](../coreos/strix_usb.py) belong to `oso-gato/strix-ms-s1-bootc`.
The [test record](docs/strix-independent-20261227.json) links the revisions,
job logs and selected checks. These are isolated test builds. No production
signature was issued and no physical computer was reset.

## Strix recovery on two drives

The [UEFI USB run](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52132031322/job/161200916237) booted from a personalized copy of the live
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

The [network test](ci/guest-strix-net) gave NetworkManager two simulated
Ethernet ports and an isolated Linux 802.3ad switch. It staged the actual
`on` and `off` commands. Both links joined the bond, obtained a DHCP lease
and exchanged packets. Staging the return to independent Ethernet kept
the active link working. With the switch back in standalone mode, one
port obtained a DHCP lease and passed traffic.

Before the change to automatic SSH and exit enrollment, the [direct disk test](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52127127828/job/161185165001)
started with no bond, exit advertisement, subnet advertisement or managed
SSH. A peer authenticated with the operator key. The test SSH policy then
accepted `core` without a key and refused `root`. Turning it off restored
the original OpenSSH key and host identity. The lab controller simulated
approval of both default routes. A second node selected Strix and reached
an isolated IPv4 destination through it. Withdrawing the exit removed
both routes. A [dual-stack run](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52132384207/job/161202038677) also authenticated to an isolated IPv6
destination. Each server saw the exit's corresponding address.
Neither connection left the disposable network.

The [combined-role test](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52131022028/job/161197672842) ran managed SSH while a separate connection
used the exit. Both roles and forwarding settings survived a cold boot.
Withdrawing the exit kept managed SSH working. Turning off managed SSH
restored ordinary key access.

## Virtual machines

[Libvirt](ci/guest-strix-vm) booted and recovered two UEFI Linux guests.
One used nested KVM without a TPM. One used software CPU emulation with a
TPM 2.0 emulator. The default libvirt network was active and set to
autostart. Each VM kept its definition, UUID, NVRAM and disk contents.
The TPM-backed guest kept its TPM state.

The [full-disk test](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52129555805/job/161192919822) booted the verified Fedora CoreOS disk twice as
a guest. [The probe](ci/guest-strix-tpm) checked the KVM and TPM devices
in QEMU, two distinct guest boot IDs, UEFI, enforcing SELinux, TPM 2.0,
a default DHCP route through libvirt and a nonempty saved TPM state.
It used two virtual CPUs, 4 GiB RAM, q35 and the CRB interface.
Earlier one-CPU tests using a direct kernel and a small initramfs stalled
in firmware with either TPM interface. The successful disk test used
the normal UEFI bootloader. Secure Boot, Windows and guest disk encryption
were outside this test.

## Agent installation and sessions

[Offline installation checks](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52133589882/job/161205904670) covered the Fedora RPM preference,
official release metadata, failed DNS and connection attempts, rejected
certificates, invalid digests and incomplete asset lists. A separate
local check simulated an unreachable release API and validated the
official Linux x86-64 Codex 0.180.0 archive against its SHA-256 value.
Both roles passed the [terminal and session tests](../SESSIONS.md#reproduce-the-tests)
in a local Linux test environment. These used real PTYs and scripted
model responses without production credentials.

## Workstation and hardware limits

[Apple Silicon running macOS 26.7.3](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52133302889/job/161211186443)
and [Linux](https://github.com/oso-gato/strix-ms-s1-bootc/actions/runs/52133302889/job/161204985013)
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

Historical [installer evidence](docs/strix-recovery-20261227.json)
predates the independent Strix release channel. Its downloads and
trust identities are not installation inputs for this candidate.
