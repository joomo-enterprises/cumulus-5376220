---
title: "Every Job a Dead Switch Takes With It"
slug: cumulus-5376220-part-03-every-job-a-dead-switch-takes
topic: network-hardware
part: 3
status: draft
---

# Part 3 — Every Job a Dead Switch Takes With It

![Every job a dead switch takes with it](images/part3-uses.jpg)

*A leaf is a first-hop router, a tenant boundary, a route-reflector client, a
storage gateway and the management path to itself. One `grub>` prompt stops all
of them at once, and none of them restarts on its own.*

## The six jobs

**1. Default gateway for servers.** In an EVPN fabric the leaf is the anycast
gateway. Every server in the rack points at a virtual address that is local to
two leaves. If one leaf is down, the servers with a single-attached NIC lose
their gateway; the dual-attached ones survive only if the peer is healthy and
the anycast state is intact. A dead leaf is not "one less switch". It is a
gateway that stopped answering ARP.

**2. Tenant isolation.** VRFs, VXLAN tunnel endpoints and ACLs are programmed by
the leaf. When the box stops at GRUB, the tunnels go with it. In a multi-tenant
environment the failure is not a partial degradation: every tenant behind that
leaf loses reachability to every other rack, and the isolation boundary that
protected them is now enforced by nothing.

**3. The underlay.** The leaf's BGP sessions carry loopbacks and point-to-point
links to the spines. Remove one leaf and the spines reconverge, which is
survivable. Remove several in the same maintenance window — which is what a
fleet-wide race produces — and the spines lose a meaningful fraction of their
next hops at once. ECMP width drops, path diversity drops, and the fabric starts
carrying traffic it was not sized for.

**4. Route reflection.** A leaf is often a route-reflector client, sometimes a
reflector for a smaller pod. A reflector that stops at `grub>` removes the path
by which every one of its clients learns every prefix. Those clients stay
"Established" with the reflector's peers only if there is a redundant reflector;
otherwise the control plane silently empties while the data plane keeps
forwarding stale entries — until the first FIB age-out.

**5. Storage and RoCE.** Lossless Ethernet, PFC and ECN are configured per port
on the leaf. A dead switch is a dead storage path. For a two-rail storage
design that is a performance event; for a single-rail design it is an outage
with a filesystem consistency question attached.

**6. The path you would use to fix it.** This is the part operators forget. The
management address, the SSH daemon and the automation agent all live on the
switch that is not booting. The out-of-band path — console server, BMC, serial
concentrator — is a separate piece of infrastructure, and it is exactly the
piece that gets omitted on cheap leaves.

## Why "the fabric has redundancy" is not an answer

Redundancy is a property of a *path*, not of a device. Three things break the
comforting version of the story:

- **Maintenance compresses redundancy.** The second leaf is often in the same
  window, because doing both at once is faster and the change plan says the
  fabric will hold.
- **Shared fate.** The race is triggered by the same automation, against the
  same monitoring agent, on every switch in the run. A fabric designed for one
  failure can receive several at once.
- **Recovery is not automatic.** A crashed leaf might come back on its own. A
  leaf at `grub>` never does. Redundancy buys time; it does not buy a fix.

## The cost model

A useful way to price this bug is to count the work that starts when the switch
does not come back:

| Task | Typical effort |
|---|---|
| Confirm it is not a power, optic or upstream fault | 15–30 minutes of remote triage |
| Find console access, or arrange it | minutes if a console server exists; hours to days if not |
| Fix or bypass `grub.cfg` at the GRUB prompt | 10–40 minutes with a console and a known-good entry |
| Or reinstall the image and restore configuration | 30–90 minutes, plus a configuration source of truth |
| Restore forwarding and verify tenants | minutes to hours depending on the fabric |
| Explain the outage | the longest task of all |

None of that includes the traffic that was dropped while the switch was down.
The technical failure is a bootloader file. The operational failure is a
dispatch, a change-review finding, and a maintenance window that turned into an
incident.

## The asymmetry that defines the series

Every other Cumulus availability bug in this corpus lets the device keep
running. `switchd` restarts; BGP flaps; zebra leaks memory; a VRF strands a
port. The switch is degraded, but it is *there*, and the control plane can be
observed while it fails.

#5376220 removes the device. There is no CLI to inspect, no log to tail, no
counter to graph, and no remote action that helps. The only interface left is
the console, and the only artefact left is a text file that GRUB could not
parse.

That is the difference the rest of this series turns on: this is not an
availability bug in a daemon. It is a bug in the layer that decides whether
there is a daemon at all.

**Next: Part 4 — why whitebox wins until it doesn't boot: Cumulus against EOS,
NX-OS, Junos and SONiC, and the unglamorous alternative that changes the
calculus.**