# Serialising the image-inventory read against `boot-next`

**Label: MITIGATION.** This is the control that removes the #5376220 trigger.
It does not fix the non-atomic write; it guarantees the writer has no reader.

## The race, precisely

```
prometheus-node-exporter          nv action boot-next
        |                                 |
        | open(/boot/grub/grub.cfg)       |
        | read ...                        | truncate / rewrite
        |                                 |
        +-------- torn or interleaved file ---------+
                          |
                  grub-script-check fails
                          |
                 next reboot: grub>
```

Two ordinary operations, one file, no coordination. The corruption is silent
and the failure is deferred to the next boot.

## What does *not* work

- **Pausing Prometheus scrapes.** A textfile collector runs locally on a timer
  (cron, systemd timer, or inside the exporter). The server-side scrape is not
  the reader; stopping it changes nothing.
- **Raising the scrape interval.** It shrinks the probability per attempt and
  leaves the race in place across a fleet-sized number of attempts.
- **Reading only `nv show system image` and assuming no file access.** The
  documented trigger is an image-inventory read that reaches `grub.cfg` or its
  directory. If your collector shells out to a tool that reads the file, the
  race exists even though your script never opens it.

## Level 1 — stop the reader for the window (simplest, strongest)

```sh
systemctl list-units | grep -i node
sudo systemctl stop prometheus-node-exporter
systemctl is-active prometheus-node-exporter     # inactive
```

Restart only after `grub-script-check` and the slot check pass. This is what
`bin/boot-next-safe.sh` does by default.

Use `systemctl mask --runtime prometheus-node-exporter` if something (a
supervisor, an Ansible task) would restart it during the window.

## Level 2 — remove only the inventory collector

If the exporter must keep serving CPU, interface and filesystem metrics, take
the image-inventory collector out of the textfile directory for the window:

```sh
TEXTFILE_DIR=/var/lib/prometheus/node-exporter
sudo mv "$TEXTFILE_DIR/image_inventory.prom" /root/image_inventory.prom.hold
# run boot-next, verify, then:
sudo mv /root/image_inventory.prom.hold "$TEXTFILE_DIR/image_inventory.prom"
```

The collector's *timer* must also be stopped, or it will recreate the file
while `boot-next` runs. Find it with:

```sh
systemctl list-timers --all | grep -i -e image -e inventory -e cumulus
crontab -l -u root | grep -i -e image -e inventory
```

## Level 3 — a shared/exclusive lock around the file (keeps monitoring live)

This bundle ships both halves:

| Role | Script | Lock mode |
|---|---|---|
| Writer (`boot-next`) | `bin/boot-next-safe.sh` | **exclusive** on `/run/owlman-grub.lock` |
| Reader (collector) | `bin/grub-cfg-collector.sh` | **shared** on the same file |

Readers may run concurrently with each other; a writer excludes every reader
for the duration of the action and its verification. The collector, when the
lock is busy, writes only `grub_cfg_scrape_skipped 1` and leaves the rest of
the previous metrics file intact — it never reads during a write.

Install the collector and schedule it:

```sh
sudo install -m 0755 bin/grub-cfg-collector.sh /usr/local/bin/
sudo install -d -m 0755 /var/lib/prometheus/node-exporter
# root crontab
* * * * * root /usr/local/bin/grub-cfg-collector.sh --out /var/lib/prometheus/node-exporter/grub_cfg.prom
```

or as a systemd timer:

```ini
# /etc/systemd/system/grub-cfg-collector.service
[Unit]
Description=grub.cfg integrity collector for node_exporter
After=local-fs.target

[Service]
Type=oneshot
ExecStart=/usr/local/bin/grub-cfg-collector.sh --out /var/lib/prometheus/node-exporter/grub_cfg.prom
```

```ini
# /etc/systemd/system/grub-cfg-collector.timer
[Unit]
Description=Run grub.cfg integrity collector every minute

[Timer]
OnBootSec=30s
OnUnitActiveSec=60s
AccuracySec=5s

[Install]
WantedBy=timers.target
```

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now grub-cfg-collector.timer
```

### Why the lock lives in `/run`

`/run` is a tmpfs: the lock disappears on reboot, which is correct — after a
reboot there is no in-flight action to serialise. The lock file is opened by
both scripts with `flock`; no content is written to it.

### Verify the mutual exclusion

Terminal 1 — hold the exclusive lock for 20 seconds:

```sh
sudo flock -x /run/owlman-grub.lock -c 'echo holding; sleep 20'
```

Terminal 2 — the collector must report a skip and leave the metrics alone:

```sh
sudo /usr/local/bin/grub-cfg-collector.sh --out /tmp/grub_test.prom
grep scrape_skipped /tmp/grub_test.prom     # must be 1
```

After the holder exits, rerun the collector: `scrape_skipped 0` and a full
metric set. If both cannot be observed, the lock path or the unit is wrong —
do not run a campaign on an unverified lock.

## The gap this cannot close

An operator who runs `nv action boot-next ...` **directly**, outside the
wrapper, takes no lock. The collector is then only a detector, not a
serialiser. Policy: the wrapper is the only approved path on 5.18.x, and the
raw command is blocked in the runbook (and, where possible, by sudo policy).

```sudoers
# /etc/sudoers.d/owlman-boot-next
Cmnd_Alias NV_BOOTNEXT = /usr/bin/nv action boot-next *
%netops ALL = (root) /usr/local/sbin/boot-next-safe.sh
%netops ALL = (root) !NV_BOOTNEXT
```

Adjust paths to the `nv` binary on your image (`command -v nv`); the point is
that the only permitted state-changing path is the wrapper.

## Residual risk

With the unit stopped (level 1) or the lock enforced (level 3), the documented
race cannot occur. What remains is any *other* writer of `grub.cfg` — an
operator running `update-grub`, an ONIE reinstall, a failed `grub-install` —
which is why the pre-reboot parse check stays mandatory. Serialisation removes
this trigger, not the class of deferred boot failure.
