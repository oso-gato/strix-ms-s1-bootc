# Maintaining the Strix image

This directory builds the MS-S1 MAX system image. The operator uses the
[Strix guide](../STRIX.md) and [disk checks](../STRIX-STORAGE.md).
[Validation](VALIDATION.md) separates virtual tests from the checks that
still need physical hardware.

## What runs where

| Location | Responsibility |
|---|---|
| [Fedora CoreOS Stable](ci/import-fcos) | Signed x86-64 base, kernel, Podman, NetworkManager, SELinux, Ignition and bootc |
| [Image build](strix/Containerfile) | Native Tailscale, loopback Cockpit, hardware support and system virtualization |
| [Live USB](ci/usb-media) | Carry the verified OS disk and reserve space for the local installation instructions |
| [Workstation](../coreos/strix_usb.py) | Check the release, select a public key, match the registered disks and embed both Ignition files privately |
| [Installed host](../coreos/host-setup) | Join Tailscale and initialize or recover the rootless operator and validation sessions |
| [Applications](../SESSIONS.md) | Keep Codex and Dev tools in their own containers. Persist user state under home |

The [hardware recipe](strix/install-hardware) uses the CoreOS kernel
modules. It installs missing Fedora packages in CI and checks matching
radio firmware, NetworkManager and TLS versions. The [base comparison](docs/STRIX-BASE.md)
explains those choices. The installed host needs no package layering.

## VM stack

Cockpit Virtual Machines and the `virsh` command talk to the same
[libvirt system connection](https://libvirt.org/uri.html).
Libvirt starts [QEMU](https://www.qemu.org/docs/master/system/introduction.html),
which presents the virtual machine and devices. KVM supplies CPU acceleration
when SVM is enabled on the AMD processor. An ordinary Linux UEFI guest
uses OVMF. Add a virtual TPM only for guests that need one. A VM's
[private NAT network](https://libvirt.org/formatnetwork.html#nat-based-network)
can provide outgoing access whether or not Strix offers a Tailscale exit.

Fedora's `cockpit-machines` dependency chain installs the QEMU driver,
libvirt services, guest creation tools and `swtpm`. The recipe adds
`edk2-ovmf` explicitly. Removing a tool from the command list cannot
remove a package required by those dependencies. The default profile
excludes general USB redirection and accelerated guest graphics.
Review the [guest recovery requirements](../STRIX.md#virtual-machines)
before resetting the system SSD.

## Release boundary

The [workflow](../.github/workflows/images.yml) tests pull requests on
disposable machines. Only `main` in `oso-gato/strix-ms-s1-bootc` can publish
a production build. The [publisher](ci/publish) verifies the tested OCI
archive digest, the target platform and the Strix sequence before copying
the image. A new package must be publicly readable before promotion.
The installed [updater](strix/rootfs/usr/libexec/fedora-strix-image)
checks the workflow signature, Strix profile and increasing sequence before
staging a new digest from `ghcr.io/oso-gato/strix-coreos:stable`.
It leaves reboots to the operator.

A pull request or trial run cannot produce installable, signed recovery
media. The OS publisher, hardware recipe and live installer do not use
the Hostinger release or its credentials.

## Local checks

From the root of a Linux checkout with Bash, Python, ShellCheck, jq,
GnuPG, util-linux and bubblewrap, run the following without root. Fixtures simulate
the hardware, sign-in, switch and registry. The CI boot jobs exercise
real services in isolated virtual machines.

```sh
host-image/tests/run
python3 -B tests/strix-usb.py
python3 -B tests/usb-macos.py
python3 -B tests/inspection.py
tests/packages.sh
```
