# Package sources

Both roles build from the same [Fedora 44 Toolbox recipe](Containerfile).
Pin the multi-architecture index from `registry.fedoraproject.org/fedora-toolbox`.
Keep the same digest in Fedora Dev's outer image. A retired digest requires
an explicit update after checking the index and platform layers. Never
silently fall back to a moving tag.

Use the [Strix installer](STRIX.md). The [tools image](coreos/Tools.Containerfile)
supplies standalone Distrobox from a verified Fedora RPM. The OS uses
native Tailscale. No package installer runs on the booted host.

The [Strix image build](host-image/strix/install-cockpit) verifies Fedora's
signed CoreOS Stable manifest and keeps every installed base RPM at its
original version. New Cockpit and Tailscale packages come from signed
Fedora repositories. For the SELinux page only, the build can retrieve
the matching signed `python3-audit` build from Fedora's `updates-archive`.
If Fedora has no Tailscale provider, the pinned, signed vendor repository
is scoped to that RPM and the build removes its temporary trust. A failed
query, incompatible transaction or invalid signature blocks publication.
There is no downloaded-binary fallback for host services.

[Strix](STRIX.md) uses the same signed kernel and in-tree modules. The
[Strix build](host-image/strix/install-hardware) uses only signed Fedora
packages for the radios, Cockpit Virtual Machines, QEMU/KVM, modular
libvirt and guest firmware. The archive lookup is restricted to exact
matches for `NetworkManager-wifi`, `mt7xxx-firmware`, `gnutls-utils` and
`gnutls-dane` when absent from active repositories. They follow the
versions of NetworkManager, linux-firmware and GnuTLS already in Stable.
If an addition would replace an installed RPM, the build stops. All
kernel modules come from Fedora CoreOS. Strix does not build its own
drivers or install DKMS.

Build a fresh candidate using the newest available stable release, then
test it before switching. Use this order for each required capability.

1. Query the signed distribution repositories. This Fedora implementation enables
   only `fedora` and `updates` for this step. Red Hat repositories belong on
   RHEL only. A failed lookup or signature check stops the build.
2. If there is no native provider, use the vendor’s official signed RPM or
   repository. The [Strix build](host-image/strix/install-cockpit) pins the [vendor key](https://pkgs.tailscale.com/stable/fedora/repo.gpg),
   checks metadata and RPM signatures, and limits that repository to `tailscale`.
   Verify an upstream key rotation before updating the pin.
3. If neither RPM source provides the capability, install only the official
   executable from a verified, versioned download. The [OpenAI Codex release](https://github.com/openai/codex/releases)
   checked at `rust-v0.180.0` supplies Linux executables and no RPM. Each build
   checks for a native provider, then resolves the current stable GitHub
   release once. If an RPM appears, stop to adopt the signed vendor package.
   Otherwise pin the exact tag and archive SHA-256 from GitHub release metadata
   before downloading. If DNS or connection attempts to api.github.com
   fail after retries, or the API returns HTTP 403 or 429, the installer
   can read the project's stable tag and asset list from github.com.
   TLS errors and incomplete API responses stop the build.
   It requires an exact release URL, an unambiguous archive and matching
   displayed and machine-readable SHA-256 values. A vendor RPM, incomplete
   list, malformed API answer or checksum mismatch still stops the build.
   Verify the digest before extracting the one executable.
   Check the executable's version against the release tag and verify device
   login, remote sessions and queue support. Discard the installer’s temporary
   Codex home after the checks.
   The digest verifies integrity against GitHub metadata. Vendor
   signature verification is separate.

Inspect `/usr/local/share/codex-source` inside the box for the installed RPM
identity or the exact download URL and SHA-256. Do not use global language
package managers or downloaded installer scripts as fallbacks.
