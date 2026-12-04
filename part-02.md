---
title: "Who Runs Cumulus, and Where a Dead Switch Hurts"
slug: cumulus-5376220-part-02-who-runs-cumulus
topic: network-hardware
part: 2
status: draft
---

# Part 2 — Who Runs Cumulus, and Where a Dead Switch Hurts

![Who runs Cumulus](images/part2-userbase.jpg)

*Cumulus lives where the switch is a server: cloud fabrics, enterprise leaf-spine,
colocation, edge POPs. The install base is defined less by a customer count than
by a deployment style — few people, many switches, heavy automation, and often no
console server within driving distance.*

## The shape of the customer

NVIDIA bought Cumulus Networks in 2020 and folded it into the networking
software line that also includes the Spectrum ASIC family. The product's market
is not "every switch". It is the segment that decided a switch should be
operated like a Linux server: buy merchant silicon in a whitebox chassis, install
a Debian-based NOS, configure it with an API and a CLI that speaks declarative
intent, and manage thousands of them with the same tooling as the compute fleet.

That decision produces a recognisable customer profile:

- **Cloud and hosting providers** running leaf-spine fabrics where every rack
  has two leaves and every leaf is expendable *in principle*, because the
  fabric has another path.
- **Enterprises** that adopted EVPN for their data centre because the
  alternative was a proprietary chassis with a proprietary licence.
- **Financial, media and research environments** with large east-west traffic
  and a strong preference for Linux-native operations.
- **Edge and colocation deployments** — POPs, cell sites, cages, retail and
  industrial sites — where the switch is small, the site is unmanned, and the
  nearest qualified pair of hands is a contract.

The last group is where this bug changes character. In a lab, `grub>` is an
inconvenience. In a cage in another city, it is a truck roll.

## The numbers that matter

A customer count would be misleading, because the risk is not per customer. It
is per *device* and per *automation run*. Three quantities describe the exposure
better:

1. **Switches per fabric.** A pod is regularly 32 to 128 leaves. A single
   `boot-next` campaign during an upgrade touches all of them.
2. **Sites without console access.** This is the number most organisations
   cannot produce. Out-of-band console servers are frequently attached to
   core and spine gear and skipped on access leaves, precisely because leaves
   are considered disposable.
3. **Monitoring coverage.** node-exporter is not an exotic add-on in this
   market; it is the default way to get interface, CPU and filesystem metrics
   into Prometheus. A Cumulus deployment without it is the exception.

Put those together and the trigger condition is the default state of a modern
Cumulus fleet: an automated image operation, a monitoring agent, and no one
watching the bootloader.

## Why the same bug is not the same outage everywhere

**Tier-1 cloud.** The switch is one of many paths. A dead leaf removes
redundancy and capacity; the fabric reconverges; customers may never notice.
The cost is a replacement dispatch and a capacity dip, not an outage.

**Enterprise data centre.** Two leaves per rack, MLAG or EVPN multihoming. Losing
one is survivable if the other is healthy and the servers have two NICs. Losing
one during a maintenance window, when the other is also being upgraded, is not.

**Colocation or edge POP.** Often a single switch, or a pair that terminates
every tenant and every uplink. There is no alternate path. The site is down
until someone with a laptop and a serial cable arrives.

**A single-switch branch.** The switch *is* the site. No console. No spare. The
bug converts a routine upgrade into a multi-day closure.

NVIDIA's release note describes the defect, not the deployment. The deployment
decides whether #5376220 is a bad afternoon or a business interruption.

## The uncomfortable part of the profile

The same automation that makes Cumulus attractive is what makes this bug
dangerous. A hand-run upgrade touches one switch, and a human notices when it
does not come back. A pipeline touches two hundred in a maintenance window, and
the pipeline reports success for all of them — because `boot-next` *did*
succeed. The failure is stored in a file that nothing checks until the reboot.

The customer who benefits most from Cumulus's operating model — many devices,
few operators, heavy automation — is also the customer with the largest number
of race attempts and the thinnest physical presence. That is not a coincidence
of this bug. It is the shape of the market.

## What this means for the rest of the series

The next part stops talking about customers and looks at the jobs a single leaf
performs. The question is not "how many switches do you run" but "what stops
when this one does" — and whether any of those jobs has a path that does not go
through the switch that is sitting at `grub>`.

**Next: Part 3 — every job a dead switch takes with it: gateway, tenant
isolation, route reflection, storage and the management path you would use to
fix it.**