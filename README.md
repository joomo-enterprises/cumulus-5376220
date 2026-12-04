# Cumulus Linux #5376220 — the switch that stops at `grub>`

Ten-part OwlMan disclosure series on a bootloader-configuration race in Cumulus
Linux 5.18.x that leaves a healthy switch unbootable, with no fix and no remote
recovery path.

- **Impact:** 5.55 — rank 20 of 26; blast radius 10/10; product coverage C=0;
  uncovered 5.55; category **AVAIL**.
- **Defect:** NVIDIA Cumulus Linux issue **#5376220**. Running
  `nv action boot-next system image other` while `prometheus-node-exporter`
  reads the image inventory corrupts `/boot/grub/grub.cfg` on the running
  partition. The switch fails to boot, stops at the `grub>` prompt and needs a
  console.
- **Affected:** **5.18.x**.
- **Fixed:** **none published.** No fixed version, no fixed-column entry, no
  advisory, no CVE. A later check of the public release notes found the row
  absent without a fix note — treated in the series as "absence is not a
  repair", not as a fix.
- **Patch status:** closed source. There is **no OwlMan code patch, no vendor
  diff and no build**. The bundle is the sequencing, verification, detection
  and recovery layer.

Series prefix **`cumulus-5376220-part-`**. Topic is `network-hardware`
(`6b05f6dcdb3012c767d50e6d`), which also hosts the Arista EOS, Cumulus
#5376246, Cumulus #5376361 and Cisco IOS XR series, so the download item
carries the full product-and-issue prefix.

## The series

| Part | Headline | Slug |
|---|---|---|
| 1 | A Switch That Won't Come Back | `cumulus-5376220-part-01-a-switch-that-wont-come-back` |
| 2 | Who Runs Cumulus, and Where a Dead Switch Hurts | `cumulus-5376220-part-02-who-runs-cumulus` |
| 3 | Every Job a Dead Switch Takes With It | `cumulus-5376220-part-03-every-job-a-dead-switch-takes` |
| 4 | Why Whitebox Wins Until It Won't Boot | `cumulus-5376220-part-04-why-whitebox-wins-until-it-wont-boot` |
| 5 | Inside the Boot Chain: ONIE, GRUB, and Two Slots | `cumulus-5376220-part-05-inside-the-boot-chain` |
| 6 | The Smaller Boot Failures First | `cumulus-5376220-part-06-the-smaller-boot-failures-first` |
| 7 | The First and Most Fundamental Flaw: #5376220 | `cumulus-5376220-part-07-the-first-and-most-fundamental-flaw` |
| 8 | One Train, No Fixed Version | `cumulus-5376220-part-08-one-train-no-fixed-version` |
| 9 | From a Successful Command to a Dead Switch | `cumulus-5376220-part-09-from-a-command-to-a-dead-switch` |
| 10 | The Way Out: Quiesce, Run, Verify, Reboot | `cumulus-5376220-part-10-the-way-out` |

### Part 1 — A Switch That Won't Come Back

A routine image command, a monitoring read, one uncoordinated file. The switch
reboots days later and stops at `grub>`: no forwarding, no management, no
telemetry, and the fix is on a serial console.

### Part 2 — Who Runs Cumulus, and Where a Dead Switch Hurts

Cloud fabrics, enterprise leaf-spine, colocation and edge POPs: few operators,
many switches, heavy automation and often no console server within driving
distance. The deployment decides whether this is a bad afternoon or a business
interruption.

### Part 3 — Every Job a Dead Switch Takes With It

Gateway, tenant isolation, underlay, route reflection, storage, and the
management path you would use to fix it — one `grub>` prompt stops all six at
once, and none restarts on its own.

### Part 4 — Why Whitebox Wins Until It Won't Boot

Cumulus wins on cost, Linux operations and automation. EOS, NX-OS and Junos win
on accountability; SONiC wins on openness and loses on integration. The
alternative nobody puts in the table is a console server.

### Part 5 — Inside the Boot Chain: ONIE, GRUB, and Two Slots

ONIE finds an installer or a NOS; GRUB reads one text file to choose a kernel
and initrd from one of two partitions; `boot-next` edits that file; nothing
validates it afterwards.

### Part 6 — The Smaller Boot Failures First

A clock past 2038, a UEFI `update-grub`, a `boot-next` that times out, an
upgrade that is really an ONIE reinstall. Each is a documented rung.
#5376220 is the rung with no operator mistake in it.

### Part 7 — The First and Most Fundamental Flaw: #5376220

Two processes, one file, no lock. The write is not atomic, the reader has no
contract, nothing validates the result and the bootloader has no fallback. The
corruption is silent and the failure is deferred to the next reboot.

### Part 8 — One Train, No Fixed Version

A single affected minor line and an empty fixed column. The public row has
since disappeared without a fix note; the series explains why a missing row is
worse than an open one and how to tell which image is really running.

### Part 9 — From a Successful Command to a Dead Switch

The failure chain at second-by-second resolution: the reader inside the file,
the writer over it, the action returning success, the fleet moving on, and the
reboot three weeks later that turns a text file into a dispatch.

### Part 10 — The Way Out: Quiesce, Run, Verify, Reboot

Eight rungs: baseline, quiesce the reader, wrap the command, verify before
reboot, reboot in a controlled window, recover from `grub>`, audit the fleet,
leave the train or escalate. The bundle ships the scripts.

## MITIGATION/

Closed source, open issue, no fixed release. The bundle is labelled
**VENDOR FIX: NONE / MITIGATION / DETECTION / RECOVERY**:

| File | Label | Purpose |
|---|---|---|
| `README.md` | — | Labels, facts, order of operations |
| `BOOT-NEXT-RUNBOOK.md` | MITIGATION | The safe `boot-next` procedure step by step |
| `VERSION-AVOIDANCE.md` | MITIGATION | 5.18.x matrix, missing row, leave/stay decision |
| `bin/boot-next-safe.sh` | MITIGATION | Wrapper: quiesce, run, verify, abort on failure |
| `bin/grub-cfg-baseline.sh` | MITIGATION | Backup + SHA-256 baseline + parse check |
| `bin/fleet-grub-audit.sh` | DETECTION | Read-only fleet audit, CSV, non-zero on failure |
| `bin/grub-cfg-collector.sh` | MITIGATION | Textfile collector under a shared lock |
| `config/inventory-read-serialization.md` | MITIGATION | Making reader and writer mutually exclusive |
| `config/console-recovery.md` | RECOVERY | Serial/BMC, GRUB prompt, ONIE reinstall |
| `config/reboot-window.md` | MITIGATION | Pre- and post-reboot checklist |
| `alerts/grub-cfg-integrity.rules.yml` | DETECTION | Prometheus rules for parse/hash/change |
| `alerts/metrics.example` | DETECTION | Example textfile exposition |
| `SHA256SUMS` | — | Integrity of the bundle |

## Images

- Labeled heroes: `images/part1-hero.jpg`, `part2-userbase.jpg`,
  `part3-uses.jpg`, `part4-alternatives.jpg`, `part5-boot-chain.jpg`,
  `part6-failures.jpg`, `part7-grub.jpg`, `part8-versions.jpg`,
  `part9-race.jpg`, `part10-wayout.jpg`, plus `cover-banner.jpg`.
- Pure-graphics companions: `other_images/part1..10.jpg` (1200×675, no text).
- Generators: `make-images.py`, `make-other-images.py`.

## Publication notes

- Topic: `network-hardware` (`6b05f6dcdb3012c767d50e6d`); category 413;
  author **Site Admin**; user `20662f7bd5163d58b8a8cc15`.
- Ingest: `build-ingest.py` emits the mongosh payload; two figures per article
  (labeled hero at top, unlabeled companion before the closing Next), BSON
  dates, upsert by slug.
- GitHub: **github.com/joomo-enterprises/cumulus-5376220** — `main`, release
  **v1.0.0** with `cumulus-5376220-documentation-set.zip`.
- Download item: kind `download`, slug
  `cumulus-5376220-grub-corruption-documentation-set`,
  series `cumulus-5376220-part-`, topic slug `network-hardware`, v1.0.0.
- Live: 10 articles under
  `https://owlman.info/article/network-hardware/cumulus-5376220-part-0N-*`.

## Verification record

- 10/10 article URLs return 200; 20/20 `article-fig` blocks (2 per article).
- 11 root images and 10 `v1/` companions return 200 by real filename.
- 0 `/mnt/` paths in any part; 0 donation markers on any article.
- Exactly one download module per article, matching `cumulus-5376220-part-`.
- `bin/boot-next-safe.sh` tested against a stub `nv`: a valid rewrite exits 0;
  a truncated rewrite exits 4 with "DO NOT REBOOT"; dry-run changes nothing.
- `bin/grub-cfg-baseline.sh` tested save/verify/list; a truncated file fails
  `--verify` with exit 3. `bin/fleet-grub-audit.sh` emits CSV and exits 5 when
  a host is unreachable.
- Mechanism claims beyond NVIDIA's note are labelled inferred, not vendor fact.
