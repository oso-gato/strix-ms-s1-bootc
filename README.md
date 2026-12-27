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
- Use key-based SSH over Tailscale. Managed SSH and exit-node service
  are independent options. No home LAN routes are advertised.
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
| Ethernet bonding | `sudo strix-network status` | `sudo strix-network on` | `sudo strix-network off` |
| Tailscale SSH | `sudo strix-tailnet status` | `sudo strix-tailnet ssh on` | `sudo strix-tailnet ssh off` |
| Offer an exit node | `sudo strix-tailnet status` | `sudo strix-tailnet exit on` | `sudo strix-tailnet exit off` |

All three options default to off. Key-based OpenSSH already works on the
private address after enrollment. Ethernet changes take effect on restart.
Match the switch to the selected mode first.
