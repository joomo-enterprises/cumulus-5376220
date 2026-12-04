# Version avoidance — the 5.18 matrix and the empty fixed column

**Label: MITIGATION / VERSION AVOIDANCE.** There is no fixed release to
upgrade to. This file records what is known, what is not, and how to decide.

## The matrix

| Cumulus release | Listed as affected | Fixed in | Evidence |
|---|---|---|---|
| 5.18.0 | yes (5.18.x) | — | corpus record: release note row |
| 5.18.1 | yes (5.18.x) | — | same range statement |
| 5.18.2 | yes (5.18.x) | — | same range statement |
| 5.18.3 | yes (5.18.x) | — | newest 5.18 release known to this series |
| 5.19.0 | not listed | — | a different train; **not evidence of a fix** |

The only public statement is the range **5.18.x** with no fixed-version entry.
A later release not carrying the row is not a repaired release; see
"Absence is not a repair" below.

## What "no fixed version" means operationally

- There is no target build whose release notes say "5376220 fixed".
- There is no advisory, no CVE and no changelog line describing a lock or an
  atomic replace.
- An upgrade can still be the right move — leaving the affected train — but it
  is a **risk transfer**, not a patch. The new train must be tested with the
  inventory reader running, in a lab, before a fleet campaign.

## Absence is not a repair

The corpus records the issue under the 5.18.x open-issues table. A later check
of the public 5.18 release notes found the row no longer present, while no
fixed-column entry, advisory or changelog line appeared. Three explanations are
consistent with that:

1. fixed silently in a later 5.18 build, row removed without a fix note;
2. withdrawn or re-scoped into an internal tracker;
3. regenerated notes dropped the row while the defect remains.

An operator cannot distinguish them from outside. Record the date and page you
checked; "not listed on <date>" is a fact, "fixed" is an inference.

## How to tell what you are actually running

Cumulus has two upgrade mechanisms and two version strings:

- **Image install** writes a full image into a partition and updates
  `/etc/image-release` — the base image.
- **Package upgrade** updates `/etc/os-release` and `/etc/lsb-release` but
  **not** `/etc/image-release`.

A switch reporting 5.18.3 in `nv show version` may be running a 5.17 base image
with 5.18 packages. The boot configuration belongs to the installed image and
its bootloader, so the base image is the version that matters here.

```sh
nv show version
nv show system image
cat /etc/image-release
cat /etc/lsb-release
```

## Decision table

| Situation | Action |
|---|---|
| 5.18.x, console access, monitoring reader | Stay; run the safe `boot-next` runbook and baseline every switch. |
| 5.18.x, no console access | Treat as the highest priority: add console or leave the train. A failed boot here is an RMA. |
| 5.18.x, fleet-wide automation | Serialise the action (wrapper or stopped exporter) before the next campaign; audit after it. |
| Planning to leave 5.18.x | Lab-test the target with node-exporter running; check `nv show system image`, `grub-script-check`, and a reboot. |
| Target train's notes omit the row | Not a fix signal. Test or keep the controls. |

## Upgrade paths that are not simple upgrades

Some Cumulus upgrades are reinstalls. The corpus records that moving from 5.9.x
to 5.19 requires an **ONIE install** plus offline configuration translation
with NVUE. An ONIE install rewrites partitions and the bootloader; it is a
supported path, and it is also the path where an interrupted write leaves no
bootable entry. Schedule it as a rebuild, not a reboot.

## What would change this file

- a fixed-column entry naming 5376220 in any 5.18.x or later release;
- a changelog line describing the atomic write or the locking fix;
- a vendor statement that the row was withdrawn because the defect was
  repaired.

Until one exists: **treat 5.18.x as affected, verify before every reboot, and
do not read a missing row as a fix.**
