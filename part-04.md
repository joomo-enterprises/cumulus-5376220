---
title: "Why Whitebox Wins Until It Won't Boot"
slug: cumulus-5376220-part-04-why-whitebox-wins-until-it-wont-boot
topic: network-hardware
part: 4
status: draft
---

# Part 4 — Why Whitebox Wins Until It Won't Boot

![Why whitebox wins until it won't boot](images/part4-alternatives.jpg)

*Cumulus wins on cost, Linux operations and automation. EOS, NX-OS and Junos win
on accountability; SONiC wins on openness and loses on integration. All of them
can boot, which is the one feature this comparison is really about.*

## What Cumulus is actually selling

Three things, and none of them is a CLI:

**Economics.** Merchant silicon in a whitebox chassis costs less than a
vendor-branded box with the same capacity, and it decouples the hardware refresh
from the software licence. A fabric can be bought in competitive batches.

**One operating model.** The switch runs Debian. Configuration is declarative
(`nv set`, `nv config apply`), the routing suite is FRR, and the automation
surface is the same one the compute fleet already uses: SSH, Ansible, Terraform,
Git, Prometheus.

**Image-based upgrades.** Two partitions, a staged image, and a single action to
select the other slot at the next boot. That is a good design, and it is
precisely the design #5376220 breaks.

## The alternatives, honestly

| Platform | Wins | Trades |
|---|---|---|
| **Cumulus Linux** | cost, Linux ops, FRR, NVUE, whitebox choice | a closed ASIC SDK, a closed boot layer, and this bug |
| **Arista EOS** | one vendor for hardware and software, deep telemetry, mature boot and rollback tooling | Arista hardware only; higher unit cost |
| **Cisco NX-OS** | incumbent integration, TAC accountability, ACI if you want it | cost, licensing, a proprietary operating model |
| **Juniper Junos** | routing depth, commit/rollback semantics, decades at scale | cost; not a whitebox play |
| **SONiC** | open source, merchant silicon, community velocity | you own the integration, the boot chain and the upgrade testing |

Two of those rows are about *who fixes it at 03:00*. That is not a soft factor.
When a Cumulus switch stops at `grub>`, the vendor's answer is a release note and
a TAC case; there is no code for you to read and no patch for you to apply.
Arista and Cisco sell the opposite: a single throat to choke, and a support
contract that includes the bootloader.

SONiC deserves its own line because it is the closest philosophical competitor.
It is also, in this specific respect, worse: the boot chain is yours to
integrate and yours to test. A community NOS does not remove the class of bug;
it moves the responsibility for catching it into your CI.

## The alternative nobody puts in the comparison table

A **console server**.

It costs a few hundred dollars per site, it is boring, and it converts every
failure in this series from a dispatch into a ten-minute fix. An operator with
serial access can interrupt GRUB, boot the other partition, or repair the config
from the GRUB shell. An operator without it has a truck roll.

The honest comparison is therefore not "Cumulus versus EOS". It is:

- Cumulus + console coverage + pre-reboot verification: a defensible whitebox
  fabric with an operational control for a known boot defect.
- Cumulus without console coverage: a fabric with a small probability, per
  upgrade run, of converting a switch into an RMA.

EOS and NX-OS do not make `grub.cfg` corruption impossible. They make it
somebody else's documented problem, with a support path and a field engineer.

## What whitebox genuinely gets right

It would be dishonest to end this part as a rejection. The model works, and it
works at scale:

- **Capacity per dollar.** The same ASIC generation reaches the market in
  several chassis, and competition applies to the box rather than the licence.
- **Operational uniformity.** A switch that speaks the same automation language
  as a server does not need a separate team, a separate change process or a
  separate monitoring stack.
- **Upgrade velocity.** Image-based upgrades with two slots are faster and more
  repeatable than the rolling daemon-by-daemon upgrades of older NOSes.
- **No lock-in to a fabric architecture.** EVPN is EVPN; the configuration is
  portable in a way that ACI or a proprietary fabric is not.

The trade is concentrated in one place: the parts NVIDIA does not publish.
`switchd` is a binary. The SDK is a binary. The boot plumbing that turns an NVUE
action into a `grub.cfg` is not something an operator can read, test or patch.
When it is correct, nobody notices. When it is wrong, the customer owns the
consequences and the vendor owns the release note.

## The question this part leaves open

If the economics and the operating model are genuinely better, the correct
response to #5376220 is not "go back to EOS". It is "buy the console server,
verify the file, and treat the bootloader as a production dependency". That is
an operational answer to a design defect, and it is the only answer available
while the design defect is closed source.

**Next: Part 5 — inside the boot chain: ONIE, GRUB, two image slots and the NVUE
action pipeline that rewrites the one file nothing verifies.**