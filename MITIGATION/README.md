# MITIGATION — Cumulus Linux #5376220 (grub.cfg corruption)

**VENDOR FIX: NONE.** NVIDIA's release note records the issue against Cumulus
Linux **5.18.x** with no fixed version, no advisory, no CVE and no patch. The
boot chain (`nv`/NVUE action pipeline, `grub.cfg` generation, GRUB integration)
is closed source: there is no diff to apply and no build to reproduce.

**THIS BUNDLE IS: MITIGATION + OPERATIONAL CONTROL. IT IS NOT A CODE PATCH.**

## The defect in one paragraph

`nv action boot-next system image other` rewrites `/boot/grub/grub.cfg` on the
running partition while `prometheus-node-exporter` is reading the image
inventory. The two operations are not coordinated: no lock the writer takes and
the reader respects, no documented atomic replace, no post-write parse check.
The resulting file can be truncated or interleaved, the action still reports
success, and the switch stops at the `grub>` prompt at the next reboot — days
or weeks later, with no management plane and no remote path in.

## Labels used in this bundle

| Label | Meaning |
|---|---|
| **VENDOR FIX** | An upstream release that removes the defect. **None exists.** |
| **MITIGATION** | A control that removes the trigger or catches the damage. |
| **DETECTION** | A signal that the corruption has occurred. |
| **RECOVERY** | A procedure for a switch already at `grub>`. |
| **INFERRED** | Mechanism reasoning; NVIDIA documented the trigger and outcome only. |

## Order of operations

1. **Baseline every switch** — `bin/grub-cfg-baseline.sh --save` on each device.
2. **Close the race** — stop/mask the inventory reader for the window
   (`BOOT-NEXT-RUNBOOK.md`, `config/inventory-read-serialization.md`).
3. **Run the action through the wrapper** — `bin/boot-next-safe.sh --yes`.
4. **Verify before reboot** — `grub-script-check` + hash + pending slot.
5. **Reboot in a controlled window** — `config/reboot-window.md`.
6. **Audit the fleet after every campaign** — `bin/fleet-grub-audit.sh`.
7. **Recover a dead switch** — `config/console-recovery.md`.

## Files

| File | Label | Purpose |
|---|---|---|
| `README.md` | — | This file: labels, facts, order of operations |
| `BOOT-NEXT-RUNBOOK.md` | MITIGATION | The safe `boot-next` procedure, step by step |
| `VERSION-AVOIDANCE.md` | MITIGATION | 5.18.x matrix, what "no fixed version" means, leave/stay decision |
| `bin/boot-next-safe.sh` | MITIGATION | Wrapper: quiesce reader, run, verify, abort on failure |
| `bin/grub-cfg-baseline.sh` | MITIGATION | Backup + SHA-256 baseline + parse check, with `--verify` |
| `bin/fleet-grub-audit.sh` | DETECTION | Read-only audit over SSH, CSV output, non-zero on failure |
| `bin/grub-cfg-collector.sh` | MITIGATION | Textfile collector that reads the inventory under a shared lock |
| `config/inventory-read-serialization.md` | MITIGATION | How to make the reader and the writer mutually exclusive |
| `config/console-recovery.md` | RECOVERY | Serial/BMC settings, GRUB prompt recovery, ONIE reinstall |
| `config/reboot-window.md` | MITIGATION | Pre-reboot and post-reboot checklist |
| `alerts/grub-cfg-integrity.rules.yml` | DETECTION | Prometheus rules for parse, hash and unexpected change |
| `alerts/metrics.example` | DETECTION | Example textfile exposition for the collector |
| `SHA256SUMS` | — | Integrity of this bundle |

## Facts and their status

**Documented by NVIDIA:** the trigger pair (`boot-next` concurrent with a
prometheus-node-exporter image-inventory read), the corrupted file
(`/boot/grub/grub.cfg` on the running partition), the outcome (switch fails to
boot, `grub>` prompt, console required) and the affected range (5.18.x).

**Inferred (labelled as such throughout):** the torn-write mechanism, the
absence of an atomic replace, the absence of a reader-respected lock, and the
exact path by which the exporter reads the inventory. The standard explanation
for the symptom; NVIDIA published neither the syscall nor the code.

**Not claimed:** a fixed release, a workaround command from the vendor, a CVE,
or a detection that works without the collector in this bundle.

## Safety notes

- Every script here is read-only unless it says otherwise. `boot-next-safe.sh`
  changes boot state only with `--yes`; `grub-cfg-baseline.sh --save` writes
  only under `/var/lib/owlman-grub/`.
- `fleet-grub-audit.sh` never writes to a remote switch and never reboots one.
- Test the wrapper on one lab switch before a campaign. The failure mode this
  bundle guards against is deferred; a wrapper bug found in production is a
  second outage.
