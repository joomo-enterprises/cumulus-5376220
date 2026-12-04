---
title: "One Train, No Fixed Version"
slug: cumulus-5376220-part-08-one-train-no-fixed-version
topic: network-hardware
part: 8
status: draft
---

# Part 8 — One Train, No Fixed Version

![One train, no fixed version](images/part8-versions.jpg)

*The corpus records #5376220 against 5.18.x with an empty fixed column. A live
check of the 5.18 release notes on 4 December 2026 finds no row for the issue at
all — no fix, no fixed version and no changelog line. Absence is not a repair.*

## The matrix

| Release | Listed as affected | Fixed | Note |
|---|---|---|---|
| 5.18.0 | yes (5.18.x) | — | first release of the train |
| 5.18.1 | yes (5.18.x) | — | |
| 5.18.2 | yes (5.18.x) | — | |
| 5.18.3 | yes (5.18.x) | — | newest 5.18 release |
| 5.19.0 | not listed | — | a different train; see below |

The affected range is a single minor line, which is unusual in this corpus. The
sibling Cumulus issues span nine trains; this one is confined to 5.18. That
should make it easy to leave — and it does, if a later train is genuinely free
of it.

## The row that is not there

The corpus records the issue under the open-issues table for 5.18.x. On
**4 December 2026** the public 5.18 release-notes page was retrieved and searched.
The 5.18.3 open-issues table contains 5441211, 5432451, 5432384, 5429056,
5420177, 5420109, 4547463/4705370, 4495231 and 3861745. It does not contain
**5376220**, and neither does the 5.19 release-notes page.

There are three possible explanations, and the public record does not choose
between them:

1. **The issue was fixed silently** in a later 5.18 build, and the row was
   removed without a corresponding fixed-column entry or changelog line.
2. **The row was withdrawn or re-scoped** — moved to an internal tracker, merged
   into another issue, or dropped when the release notes were regenerated.
3. **The note was edited for a reason unrelated to the defect**, and the bug is
   still present in 5.18.3.

An operator cannot distinguish these from outside. What can be said with
certainty is narrower and more useful: **there is no published fixed version, no
fixed-column entry, no advisory and no changelog line naming 5376220.** A row
disappearing from an open-issues table is not a fix notice, and it is not
evidence that a switch is safe to upgrade into.

## Why a missing row is worse than an open one

An open row tells you what you are running. A missing row tells you nothing, and
it creates two failure modes:

- **False comfort.** An operator who checks the notes before an upgrade sees no
  issue and concludes the range is clean.
- **Lost evidence.** The trigger pair — `boot-next` plus an inventory read — is
  documented nowhere else. When the row goes, the only public description of the
  race goes with it.

If you are auditing a fleet, record the date you checked and the page you
checked. "Not listed on 2026-12-04" is a fact. "Fixed" is not.

## Version sprawl inside one release

Cumulus has two upgrade mechanisms, and they produce two different notions of
"version":

- **Image install** writes a full image into a partition and updates
  `/etc/image-release`. This is the base image.
- **Package upgrade** updates packages on the running system and updates
  `/etc/os-release` and `/etc/lsb-release`, but **not** `/etc/image-release`.

The documentation is explicit: install 5.17, then package-upgrade to 5.18, and
`/etc/image-release` still reports 5.17. That matters here because the boot
configuration belongs to the installed image and its bootloader, not to the
package set. A switch that reports 5.18.3 in `nv show version` may be running a
5.17 base image with 5.18 packages — and the question "is this switch exposed to
a 5.18 boot bug" does not have the answer the version string suggests.

## How to tell what you are actually running

```sh
nv show version
nv show system image
cat /etc/image-release
cat /etc/lsb-release
```

`nv show system image` is the important one: it lists both slots, their
releases, their build ids and the disk each occupies, plus the pending boot
target. Compare the *installed image* release, not only the package version.

Then check the two things the release notes never mention:

```sh
grub-script-check /boot/grub/grub.cfg && echo "grub.cfg parses"
sha256sum /boot/grub/grub.cfg
systemctl status prometheus-node-exporter --no-pager
```

The first tells you whether the current file is valid. The second gives you a
value to compare against a baseline. The third tells you whether the reader in
the trigger pair is running at all.

## The patch that isn't

`grub.cfg` generation, the NVUE action pipeline and GRUB integration are closed.
There is no repository to watch, no commit to diff and no build to reproduce.
The honest artefact for this series is a **`MITIGATION/`** bundle: a safe
`boot-next` procedure, a config verifier, a baseline/checksum tool, an
inventory-read serialisation note, a console recovery runbook and a fleet audit.

## What would change the picture

- a fixed-column entry naming 5376220 in any 5.18.x or later release;
- a changelog line describing the atomic write or the locking fix;
- a vendor statement that the row was withdrawn because the defect was repaired.

None exists in the public record reviewed on 4 December 2026. Until one does,
the operational position is: **treat 5.18.x as affected, verify before every
reboot, and do not read a missing row as a fix.**

**Next: Part 9 — from a successful command to a dead switch: the failure chain,
the window, and why the alert you get is the wrong one.**