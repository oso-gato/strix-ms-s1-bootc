# Strix CoreOS

**Minisforum MS-S1 MAX · AMD Strix Halo · bare metal**

This branch is a candidate for Strix only. It builds a Fedora CoreOS
Stable image with bootc, a UEFI recovery USB, local VMs, private Cockpit
and native Tailscale. Fedora Bootstrap owns the Hostinger VPS separately.
There is no Cloud disk installer or VPS update channel here.

**No production installer is available from this branch.** Do not flash a
test artifact. Use the [Strix guide](STRIX.md) for preparation and the
[storage guide](STRIX-STORAGE.md) before reusing any data.

- Plug one Ethernet cable into either 10 GbE port on a regular DHCP
  network. Bonding is off. No special switch configuration is needed.
- The 2 TB system disk is replaceable. Preserve the four approved XFS
  volumes on a matching 4 TB disk with explicit `--reuse-data`.
- First enrollment turns on Tailscale SSH and offers Strix as an exit
  node. [Allow your identity to sign in as `core`](STRIX.md#tailscale)
  and approve the exit node in Tailscale. No home subnet is advertised.
  Keep your SSH key for initial LAN login and recovery.
- Use Cockpit Virtual Machines or libvirt. Fedora Dev and the two
  `codex-box` roles work locally on Strix.

The previous [system](https://github.com/oso-gato/strix-ms-s1-bootc/tree/24831158ae369bcf06456dffa63a6a715415a573)
remains available for reference. Its original frozen REQUIREMENTS,
HARDWARE, BUILD-SPEC and CHANGELOG records describe that generation.
Use the [image guide](host-image/README.md) for the current recipe and
[validation record](host-image/VALIDATION.md) for test results.

## Operator shortcuts

Use the [read-only checks](STRIX.md#check-the-machine-before-resetting-it)
on the previous installation. After installing this image, use these
commands from a local console. See [Ethernet](STRIX.md#ethernet) and
[Tailscale](STRIX.md#tailscale) before changing access.

For copy buttons, save the [offline command card](Strix-Controls.html)
and open the downloaded file in your browser. It copies a single command
without connecting to Strix or collecting credentials.

| Control | Inspect | Enable | Disable |
|---|---|---|---|
| Ethernet bonding | `sudo strix-network-bond status` | `sudo strix-network-bond on` | `sudo strix-network-bond off` |
| Tailscale SSH | `sudo strix-tailnet status` | `sudo strix-tailnet ssh on` | `sudo strix-tailnet ssh off` |
| Offer an exit node | `sudo strix-tailnet status` | `sudo strix-tailnet exit on` | `sudo strix-tailnet exit off` |

**Default settings** · Bonding off, managed SSH on, exit advertising on.
Reboots and later logins preserve your selections. Match the switch to
the staged bonding mode before restarting from the console.

For day-to-day access, connect Tailscale on your Mac or iPad. Open
Ghostty on the Mac or Prompt 3 on either device. Use `ssh core@strix`
with MagicDNS, or sign in to Strix's Tailscale IP as `core` on TCP 22.
Your tailnet identity authorizes the SSH session. The access policy can
require browser verification. Clients choose the exit separately.
