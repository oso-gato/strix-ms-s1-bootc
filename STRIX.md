# Strix · Minisforum MS-S1 MAX

This USB installer is only for **Strix**, the bare-metal AMD Strix Halo
machine. Boot from one ordinary wired connection. Leave the second socket
free. This image is built from Fedora CoreOS Stable and delivered with
bootc. The separate Hostinger installer has no role on this machine.

> **Candidate status** · Installation requires a signed `main` release.
> Test archives cannot pass the workstation's release checks. Never write
> the public master or a lab artifact to a real drive. Back up both NVMe
> drives separately before installation.

**Choose how to handle the second SSD before creating the USB.** The
default leaves the 4 TB disk offline. To retain an existing four-volume
Strix installation, review [disks and recovery](STRIX-STORAGE.md) and
add `--reuse-data`. A three-volume or blank drive needs a separate decision.

The [two-drive rehearsal](host-image/VALIDATION.md#strix-recovery-on-two-drives)
covers booting from USB, installation, restart on NVMe and recovery of
Linux guests and Podman volumes. Physical Strix hardware remains unverified.

## Check the machine before resetting it

From your Mac or Linux workstation, use your existing trusted SSH alias
or login. The current account name might differ from `core`. The Mac needs
Python 3.9+, OpenSSH, curl and read access to the private inventory via
GitHub CLI. Replace `OWNER/REPOSITORY` with that inventory's name.

```sh
python3 -B coreos/inspect_strix.py --ssh core@STRIX_ADDRESS --inventory OWNER/REPOSITORY
```

This reads port speeds, drivers, bond membership and mounted disk information
through one SSH connection. It checks the registered SSDs and public keys
locally. It requires a known SSH host key. No root access is required.
See [disk inspection](STRIX-STORAGE.md#check-the-running-host) if it stops.
For just the port report, use the following command.

```sh
ssh -T core@STRIX_ADDRESS 'bash -s' < coreos/inspect-ports
```

Test a single cable in each socket in turn at the local console. The report
includes extra adapters. Firmware-disabled devices or a missing driver can
hide a port. To check just the private records without contacting Strix,
use `python3 -B coreos/strix_usb.py --inventory OWNER/REPOSITORY --check --reuse-data`.

## One command on the Mac

Once the signed release exists, use the trusted Strix checkout for
that release. You need Python 3.9 or later, OpenSSH, curl, GitHub CLI
(`gh`) and Sigstore Cosign 3. Sign into GitHub CLI on the Mac with read
access to the release artifacts and the private inventory. No Podman,
Distrobox, virtualization or root shell is needed to generate the ISO.

Substitute your private inventory's `OWNER/REPOSITORY`. Insert one
expendable 4–128 GB removable USB stick and disconnect other external
drives. This example assumes the existing data disk passed inspection
and you have verified the backups. Omit `--reuse-data` for an isolated
install that leaves the secondary drive offline. The program asks before
writing anything to a device.

```sh
python3 -B coreos/strix_usb.py --inventory OWNER/REPOSITORY --flash --reuse-data
```

1. Select a public key matching the fingerprint in your SSH client.
   Supplying `--public-key ~/.ssh/id_ed25519.pub` skips this choice if it
   appears in both trusted lists. No SSH private key is read.
2. Check the displayed **external USB** model, capacity and identifier.
   The exact confirmation erases the stick. Mac administrator authorization
   may be required. The writer checks the device again, writes the full
   image, reads it back, compares SHA-256 and ejects it.
3. Use Strix's **one-time UEFI boot menu** to start that stick. Use wired
   DHCP. On the console, check the system serial and public key, then type
   `ERASE` followed by a space and the **system NVMe serial**. The installer
   writes the 2 TB drive and reboots. Remove the stick during restart.
4. Sign in to the installed host over SSH. The first interactive login
   guides the Tailscale and Codex approvals below.

### Options

- **Inventory check** · Replace `--flash` with `--check` to validate the
  disk records and count matching public SSH keys. Add `--lacp` to check
  the two recorded ports. This works before a signed release exists. It
  reads no devices, prints no serials or keys, and creates no ISO.
  The live installer checks the actual NVMe again before writing.
- **Trusted reuse** · `--reuse-data` requires the exact four-partition
  Strix XFS layout. It checks identity, partitions and filesystems again
  at boot, then uses the existing home, container storage, VM state and
  logs. Programs from that drive may start. Back up and review it first.
- **ISO only** · Omit `--flash` to generate `~/Downloads/strix.iso` and
  `strix.iso.sha256` on macOS or Linux. Use `--output /path/to/new.iso`
  to choose a new location on a private filesystem. Existing files are
  preserved. Verify with `cd ~/Downloads && shasum -a 256 -c strix.iso.sha256`.
  Write the ISO in raw disk-image mode with a trusted USB writer.
  Copying it as a file will not produce bootable media.
- **Bonded switch** · Only if both wired switch ports already form an
  802.3ad group and the recorded interface names still match, add `--lacp`.
  Three NetworkManager profiles set up the recorded ports and `bond0`,
  with DHCP and layer 3+4 hashing, on the live and installed systems.
  A stale inventory or unconfigured switch can break connectivity. Plain
  Ethernet DHCP is the default.
- **Headless installation** · A normal interactive SSH login on the live
  system also presents the erase prompt. Verify the live SSH fingerprint
  before trusting it. Use `ssh -o HostKeyAlias=strix-installer core@LIVE_IP`
  to keep the temporary host key separate from the installed one. Use
  the local console if you cannot independently verify the key.
- **Recovery with a saved release** · Use `--release /path/to/extracted`
  with the three signed USB release files from the same build. For a
  local, trusted hardware record use `--record /path/to/strix.md` and
  `--public-key /path/to/operator.pub` instead of `--inventory`. In this
  mode the operator is responsible for the inventory and public key.
  Signature verification still applies. Keep signed media for recovery
  before GitHub's artifact retention period ends.

The signed RAW and USB archives expire after 60 days. If a release upload
was interrupted or expired and the installed packages are unchanged, the
repository owner can run **Strix CoreOS image and recovery USB** on
`main` with **renew_media** selected. This explicitly publishes a fresh
matched system image and recovery media after the complete boot trial.
It can stage an update for installed Strix hosts. Normal runs skip
publication when inputs are unchanged.

## What happens automatically

The [build](host-image/ci/usb-media) starts with the Fedora-verified live
ISO. It embeds a compressed copy of the custom system disk, retains the
hybrid boot layout and records the blank Ignition area. The workflow
tests a personal copy in a UEFI VM and signs the release metadata only
after the matching OS manifest is published. The blank master contains
no operator, private configuration or test key.

The [workstation command](coreos/strix_usb.py) downloads the newest
`strix-coreos-usb` artifact from a successful Strix release job on `main`.
The client verifies the completed
Strix job, GitHub archive digest, Sigstore identity, source revision, OS
profile, image checksum and Strix payload. It reads the hardware
record `environments/strix.md` and public key list `identity/OWNER.keys`
at one private revision without cloning the repository. The
authorized key must still be present on GitHub. Keep the inventory
accurate. The parser requires separate system and data entries.

```text
- storage: system 2 TB WD_BLACK SN850X, serial `SYSTEM_EXAMPLE` (system); data 4 TB WD_BLACK SN850X, serial `DATA_EXAMPLE` (data)
```

The command writes the new live Ignition into the reserved area. It
contains a separate **installed** Ignition, the selected public key,
one-way drive identifiers, the verified disk digest, and optional wired
profiles. The USB contains no raw drive serial, local password, Wi-Fi
passphrase, GitHub credential, Tailscale key or Codex credential.
Treat the personalized ISO as private and protect the stick from changes.
The local checksum detects accidental changes. Rebuild if control of
the media is lost. A modified live ISO is outside Fedora's signature
on the original download.

The [live installer](coreos/strix-install) can install with no Internet
connection. It copies the embedded RAW into private memory-backed live
storage, checks the disk and Ignition hashes, rejects the registered
data drive and requires exactly one matching whole NVMe namespace.
The target must be idle and writable, 1.9–2.1 TB, with 512-byte logical
sectors and no nested block-device users. Both confirmation paths
recheck the device under one lock. No unattended destructive retry is
possible. A wrong confirmation stops before any write.

**Every partition on the approved system disk is erased.** The installer
never partitions or formats the data SSD. Only `--reuse-data` instructs
the installed OS to mount the data SSD read/write. The initial disk has
a single deployment. A rollback cannot recover erased data. Keep the
stick and verified backups.

## After installation

| Layer | Contents |
|---|---|
| Fedora CoreOS Stable | Podman, NetworkManager, SSH, enforcing SELinux and signed kernel modules for AMD GPU, XDNA, RTL8127A, MT7925, KVM, NVMe and USB4 |
| Strix hardware | Matching Fedora MediaTek firmware, NetworkManager Wi-Fi, wireless-regdb, wpa_supplicant and BlueZ. [Base and firmware comparison](host-image/docs/STRIX-BASE.md) |
| Strix VMs | Cockpit Virtual Machines, QEMU/KVM, system libvirt, guest networking and storage, virsh, virt-install, UEFI and software TPM |
| Strix OS | Native Tailscale and loopback Cockpit with System, Files, Podman, Networking, SELinux and OSTree |
| Installed Ignition | `core`, one SSH public key, `strix` hostname, native services and rootless agent setup |
| Applications | Host `codex-box` in rootless Distrobox on Podman. Fedora Dev runs a separate nested `codex-box`. Compute runtimes stay in workloads |

The [recorded hardware](https://github.com/oso-gato/strix-ms-s1-bootc/blob/24831158ae369bcf06456dffa63a6a715415a573/HARDWARE.md)
identifies the target. The [image check](host-image/strix/rootfs/usr/bin/strix-check)
checks firmware and module support. Wi-Fi credentials can be entered
on the installed host with `sudo nmcli --ask device wifi connect "SSID"`.
Keep a wired connection for initial sign-in. Internet access is required
to build the agent and complete the account approvals.

## Sign in once

Find the wired DHCP address and verify the SSH host fingerprint at
Strix's console. Connect with `ssh core@STRIX_LAN_IP`. On a normal
interactive login, press Enter for the Tailscale browser link or paste a
one-time auth key at the hidden prompt. Type `skip` to defer. The native
daemon is already in this image. The next prompt offers Codex device
authorization. Approve the code in your browser. If needed, enable device
code authorization in ChatGPT security settings.

The host creates or restores `main` for operations and `reviews` for
validation. A disconnected login resumes on the next normal connection or
with `host-setup`. Confirm private SSH over Tailscale before relying on it.
For Cockpit, set a local password
with `sudo passwd core` and forward the loopback port over SSH. Do not
expose 9090 on the LAN or internet. On the Mac, keep this tunnel open
and use `http://127.0.0.1:9090` in the local browser. Confirm the SSH host
key before signing in. If managed SSH disallows forwarding, use the
verified LAN SSH connection for this tunnel.

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:9090:127.0.0.1:9090 core@TAILSCALE_IP
```

In a separate SSH session on Strix, check the installed system.

```sh
sudo bootc status
getenforce
strix-check
codex-box sessions
```

`strix-check` is read-only. Run it on the actual machine to check driver
bindings, device nodes, Bluetooth, virtualization and services. A VM can
only pass `strix-check --image`. Check the UEFI settings for SVM, IOMMU
and integrated devices if a physical check fails. Test both network links
and run representative GPU and NPU workloads before accepting the hardware.

## Ethernet

The two rear RJ45 sockets are the only built-in wired ports. The
[hardware record](https://github.com/oso-gato/strix-ms-s1-bootc/blob/24831158ae369bcf06456dffa63a6a715415a573/HARDWARE.md)
identifies two Realtek RTL8127A controllers. Each can negotiate 1, 2.5, 5
or 10 Gb/s with a compatible switch and cable. See the kernel's
[RTL8127 support](https://github.com/torvalds/linux/blob/a79543c10b2022bbe6bc557a4c2f945f3b959e9e/drivers/net/ethernet/realtek/r8169_main.c#L6637-L6644).
Both ports work independently by default. **Start with one cable and DHCP.**
A standard 1 or 2.5 GbE switch port works. Leave its LACP setting off.

On this candidate, run `sudo strix-network status` for detected adapters,
negotiated speeds, any active bond and the mode staged for next boot.
Use one command at the local console. The [helper](coreos/strix-network)
selects exactly two RTL8127 ports driven by r8169 and leaves unrelated
profiles alone. It refuses an ambiguous pair or edited Strix files.

| Next boot | Command | Switch setup before reboot |
|---|---|---|
| Ordinary Ethernet | `sudo strix-network off` | Remove the LACP group. Leave one cable on the port printed by the command |
| Two-port bond | `sudo strix-network on` | Put both switch ports into one dynamic 802.3ad LACP group and attach both cables |

Staging makes no live changes. Restart from the console once the switch
matches. Check status again. Off uses the sole linked port if one is up,
otherwise the first port in name order, and leaves the second profile
inactive. A fresh install without `--lacp` lets NetworkManager use either
socket. External profiles can still activate. For explicit selection,
`sudo strix-network dhcp PORT1 PORT2` selects PORT1. A single TCP flow
normally uses one link even with bonding.

## Tailscale

The default is a member of your tailnet. OpenSSH uses the selected SSH key
over the private address. Confirm `ssh core@TAILSCALE_IP`. The tailnet
policy must permit your device to reach TCP 22. No subnet advertisement,
Wi-Fi preference, routing-table timer, exit node or Tailscale SSH is
configured at enrollment. The separate guest NAT network belongs to libvirt.

| Optional change | Enable | Disable |
|---|---|---|
| Offer internet egress | `sudo strix-tailnet exit on` | `sudo strix-tailnet exit off` |
| Use Tailscale SSH authentication | `sudo strix-tailnet ssh on` | `sudo strix-tailnet ssh off` |

Use `sudo strix-tailnet status` to see local settings. An exit node
requires kernel forwarding. The helper enables a small service for that
purpose and asks Tailscale to advertise the two default routes. It refuses
to combine this with existing subnet advertisements or another exit node.
Approve the exit in the Tailscale admin console unless an auto-approver
already covers it. Permit the desired clients internet access in the
tailnet policy and select Strix on each participating client. Disabling
withdraws the advertisement immediately. Reboot for ordinary forwarding
defaults because libvirt and Podman may still need forwarding. See
[Tailscale exit nodes](https://tailscale.com/kb/1103/exit-nodes).

Tailscale SSH replaces OpenSSH authentication **on the tailnet address**
and can disconnect a session. Configure a narrow [SSH policy](https://tailscale.com/kb/1193/tailscale-ssh)
for the intended identity and the local `core` account first. That account
has administrator access. Keep a local console or verified LAN session
open and test another connection. Never accept an unexpected host key
change without verifying its source. Ordinary LAN OpenSSH stays separate.
No Tailscale API key or tailnet policy is stored on the USB.

## Virtual machines

On Strix, Cockpit calls libvirt, which starts QEMU with KVM acceleration.
Libvirt manages VM definitions, virtual networks and storage pools. QEMU
supplies the guest's virtual devices. KVM lets QEMU run guest instructions
directly on the AMD CPU using SVM. Software CPU emulation also works but is
slower. Keep all three for this host.

| Item | When you need it |
|---|---|
| `virsh` | Manage an existing VM or inspect libvirt from a shell. Also used in recovery checks |
| `virt-install` | Create a guest from installation media. Used by Cockpit during creation |
| OVMF | UEFI firmware for UEFI guests. A legacy BIOS guest can boot without it |
| `swtpm` | File-backed virtual TPM 2.0 for guests that need a TPM, including standard Windows 11 installations |
| Libvirt NAT | Give guests outbound access through Strix. An offline VM can have no network interface |

Enable SVM in UEFI and retain IOMMU for the hardware that needs it.
Use the **Virtual Machines** page in Cockpit with administrative access
or use the system connection from a shell.

```sh
sudo virsh -c qemu:///system version --daemon
sudo virsh -c qemu:///system list --all
sudo virsh -c qemu:///system net-list --all
sudo virsh -c qemu:///system pool-list --all
```

Use `/var/lib/libvirt/images` for persistent system VM disks with
`--reuse-data`. Verify the [mounts](STRIX-STORAGE.md#verify-before-resuming-workloads)
before creating a VM. The older [Strix package list](https://github.com/oso-gato/strix-ms-s1-bootc/blob/24831158ae369bcf06456dffa63a6a715415a573/Containerfile)
included host USB attachment, USB redirection and VirGL for accelerated
guest graphics. They are outside the current server VM profile. The GPU
stays available to the host. Guest networking uses private NAT by default.
The VM storage driver manages file-backed guest disks without the separate
Cockpit Storage plugin, which manages host disks.

**Guests with a virtual TPM** · Keep the original state under
`/var/lib/libvirt/swtpm`, the matching domain UUID, UEFI variables and
any keys used to encrypt the TPM state. Back up the guest's recovery
keys separately. Removing or replacing a TPM can lock out encrypted data.

**What has been tested** · A [full Fedora guest disk](host-image/VALIDATION.md#virtual-machines)
booted twice with nested KVM, UEFI, TPM 2.0, enforcing SELinux and DHCP on
the private NAT network. Two other Linux VMs recovered their disks across
host reinstalls. Check SVM in firmware before using KVM on Strix. A Windows
guest or Secure Boot policy needs its own validation on the machine.

## Use the same Dev workflow on either machine

In the host SSH shell use Git from `codex-box`. Clone once only.

```sh
codex-box run git clone --branch main https://github.com/oso-gato/fedora-dev.git "$HOME/fedora-dev" &&
  cd "$HOME/fedora-dev" &&
  ./run.sh smoke &&
  ./run.sh login --device-auth &&
  ./run.sh
```

Dev signs in separately. Its own Distrobox runs inside the Dev Podman
container. Only the [validation mailbox](CHECKS.md) crosses into host
automation. Each host answers requests for its local Dev container.
The shared design does not synchronize credentials, conversations, work
trees or job queues between the two computers.

## Updates and rollback

CI checks Fedora Stable and signed package inputs daily. The immutable
profile selects `ghcr.io/oso-gato/strix-coreos:stable`.
`fedora-strix-image.timer` checks and stages verified updates. The operator
chooses when to reboot. The agent refresh is separate and restores
[registered sessions](SESSIONS.md). A routine OS switch does not replay
Ignition or rewrite an existing home.

```sh
sudo /usr/libexec/fedora-strix-image check
sudo journalctl -u fedora-strix-image.service -n 30 --no-pager
sudo bootc status
```

Use `sudo /usr/libexec/fedora-strix-image update` for manual staging.
To pause future staging create `/var/lib/fedora-strix-image.hold` as root.
Review any pending deployment separately. When a known-good previous
deployment exists, `sudo bootc rollback` and an intentional reboot
select it. For a failed boot use the previous boot menu entry. Neither
operation rolls back personal data under `/var`.
