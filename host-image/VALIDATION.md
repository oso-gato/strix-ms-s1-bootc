# Strix validation

## Earlier test of the installer logic

This is historical evidence from the shared laboratory revision.
The independent Strix release uses a separate trust identity.

### Strix recovery on two drives

The [boot test](https://github.com/oso-gato/fedora-bootstrap/actions/runs/52117887842/job/161155651444) used [source 9693268](https://github.com/oso-gato/fedora-bootstrap/tree/969326843426b64fdecd4bac381f2c5b690ebb6d).
The [record](docs/strix-recovery-20261227.json) identifies the exact
image, lab ISO copies, firmware checks and Strix-only RPMs. The
[macOS](https://github.com/oso-gato/fedora-bootstrap/actions/runs/52119671040/job/161161358080) and [Linux](https://github.com/oso-gato/fedora-bootstrap/actions/runs/52114178254/job/161143834643)
clients exercised personalization and simulated writes. The same
installer files ran on Linux and Intel macOS 26.7.3. The Mac queried
its disk inventory read-only. No Apple Silicon runner picked up this
revision. This trial did not publish a signed release.

1. The live Fedora USB and the installed OS used separate Ignition files.
   On the default path, two virtual NVMe drives were present. The installer
   refused the wrong serial. After keyboard approval it wrote the 2 TB
   system drive. The virtual disk then booted without the USB. Both marker
   regions and the allocation map of the 4 TB data drive stayed unchanged.
2. A second USB selected `--reuse-data`. A blank drive and an invalid
   home failed before the erase prompt. The [fixture](ci/fixture-strix-data)
   created four XFS partitions on a disposable disk. Two fresh system
   overlays booted independently from the same installed image. Only the
   data disk held VM state and Podman volumes between them. Both logins
   accepted the new key and refused the old key on the retained home.
3. [System libvirt](ci/guest-strix-vm) booted two persistent UEFI Linux
   guests with virtual NICs on the default NAT network and file-backed
   virtio disks. One used nested KVM without a TPM. The other used QEMU
   software emulation with a TPM 2.0. The second host boot recovered both
   original definitions and UUIDs without redefining them. The lab checked
   SHA-256 for each disk, firmware variables, kernel, initramfs and the
   emulated TPM state before restarting. Each guest reached PID 1 and
   read its own seeded block on both boots.
4. [Podman](ci/guest-strix-volumes) recovered actual volume markers in
   the operator and system stores. A different synthetic NVMe with cloned
   UUIDs failed the identity check before normal startup. Its allocation
   map, including zeroed extents, was unchanged.
5. The [network test](ci/guest-strix-net) negotiated two active links with
   a virtual 802.3ad switch, obtained DHCP and exchanged packets. It then
   restarted the test links in single-port DHCP mode and repeated the
   exchange. The [radio test](ci/guest-strix-radio) loaded the drivers
   and NetworkManager Wi-Fi plugin, parsed a sample SSID and checked the
   supplicant and BlueZ on D-Bus.
6. The system-only installation also ran the agent and private-network
   tests, including the nested Dev handoff and the Cockpit browser test.
   The Virtual Machines page displayed a test system domain. The lab used
   actual Codex binaries with scripted replies and temporary credentials.
7. The [recovery lab](ci/metal-reuse) used the same home on a clean
   system deployment. Tailscale prompted again. The lab joined an isolated
   coordinator and confirmed a different node public key. The agent image
   and both saved thread IDs (`main` and `reviews`) matched the originals.
   A subsequent interactive SSH login skipped setup. This tests an
   existing local credential, without a real OpenAI sign-in.
8. An [earlier reset](https://github.com/oso-gato/fedora-bootstrap/actions/runs/52111387634/job/161134984191)
   restored both sessions, but the validation service stopped. In a
   separate PID 1 test the previous Python worker still held the mailbox
   lock after a stop signal. The updated worker stopped and released it
   on three consecutive attempts. On the recovered Fedora system the
   [Dev client](https://github.com/oso-gato/fedora-dev/blob/bf163b920bba50007b3750b99db439e7be20fa25/host-check)
   in an isolated Podman container received `Enforcing` and `true`
   from the host. Stopping the service released its lock. Starting it
   again allowed another check to return `Enforcing`.

**Test boundary** · Nested KVM guests with a software TPM stalled in UEFI
using both the [CRB](https://github.com/oso-gato/fedora-bootstrap/actions/runs/52102733474/job/161107239008)
and [TIS](https://github.com/oso-gato/fedora-bootstrap/actions/runs/52108040890/job/161124315152)
interfaces. Neither reached the Linux marker in 240 seconds. These
results leave the combination unverified on physical Strix hardware.
The lab tested KVM and software TPM separately, without Secure Boot
inside the guests. It did not restore a VM taken from real hardware.

An [earlier run](https://github.com/oso-gato/fedora-bootstrap/actions/runs/52114178254/job/161143834730)
passed mailbox recovery. Its accelerated guest entered Linux but did
not finish startup on the second boot. The browser also saw a blank
Podman frame. The current lab uses serial-only test guests with a
virtio entropy source and no legacy keyboard or mouse probes. The
browser waits for visible plugin content and can reload a blank frame
once. A missing container name still fails the test. The cause of the
earlier stalls was not isolated. These changes affect test guests and
the browser check only. The passing run needed no browser reload.

The [disk guide](../STRIX-STORAGE.md) describes the physical checks.
The lab requires `strix-check` to report missing physical devices on
the VM. Its expected failure appears in the log. The separate image
check passed. The trial used no physical Strix controller, personal
guest workload, switch, Wi-Fi access point, Bluetooth accessory,
private tailnet, USB stick or production SSD.
The earlier candidate downloads below predate this recovery work.
