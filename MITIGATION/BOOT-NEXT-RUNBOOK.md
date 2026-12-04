# Safe `boot-next` runbook — Cumulus Linux 5.18.x

**Applies to:** Cumulus Linux 5.18.x with prometheus-node-exporter (or any
agent that reads the image inventory).
**Removes:** the #5376220 race between `nv action boot-next system image other`
and the inventory reader.
**Does not remove:** the defect. The write is still non-atomic; this procedure
makes sure nothing is reading when it happens, and that a bad file is caught
before it matters.

Run one switch at a time. The scripted form is `bin/boot-next-safe.sh`; this
document is the procedure it implements and the manual fallback.

## 0. Preconditions (all must be true)

- [ ] A tested console path: serial console server, BMC serial-over-LAN, or a
      terminal server. "It exists" is not enough — log in through it once.
- [ ] A current configuration backup stored **off the switch**.
- [ ] The target image is already installed in the other slot
      (`nv show system image` lists both).
- [ ] A change window with time to recover, not a five-minute gap.
- [ ] This switch passed `bin/grub-cfg-baseline.sh --save` at least once while
      healthy.

If any box is unticked, stop. A switch without console access is the exact
device this bug turns into an RMA.

## 1. Record the state

```sh
nv show system image
cat /etc/image-release
sha256sum /boot/grub/grub.cfg
grub-script-check /boot/grub/grub.cfg && echo "parses"
```

Write down: the two slot names, the release in each, the current boot slot, and
the pending target. `nv show system image` is the operator view; the release
notes' own troubleshooting path uses `ActionKey.*boot-next` in
`/var/log/nvued.log` when an action appears to hang, so keep that file in mind
if step 4 is slow.

## 2. Quiesce the inventory reader

Stopping the *scrape* is not enough — a textfile collector runs locally. Stop
the unit:

```sh
systemctl list-units | grep -i node          # confirm the unit name
sudo systemctl stop prometheus-node-exporter
systemctl is-active prometheus-node-exporter # must print "inactive"
```

If the exporter must keep running for other metrics, remove the image-inventory
collector from its textfile directory for the window, or mask the unit
(`systemctl mask --runtime`). Confirm nothing still holds the file:

```sh
sudo fuser -v /boot/grub/grub.cfg 2>&1 || true
sudo lsof /boot/grub/grub.cfg 2>&1 || true
```

Both should be empty. A process listed here is a reader that will race the
write; stop it before continuing.

## 3. Confirm the file is good *before* the change

```sh
grub-script-check /boot/grub/grub.cfg && echo "pre-check OK"
sha256sum /boot/grub/grub.cfg
```

Compare the hash with the baseline from `grub-cfg-baseline.sh`. If the file
already differs from the last known-good value, do not run the action: find out
why first. A pre-existing difference may be a previous unchecked write.

## 4. Run the action

```sh
sudo nv action boot-next system image other
```

Notes:

- Run it from a session that will survive; use `tmux`/`screen` over SSH, or the
  console.
- If the command times out, **do not run it again and do not reboot**.
  NVIDIA's guidance for the related timeout issues is that the action may still
  be executing: find the request id in `/var/log/nvued.log`
  (`ActionKey.*boot-next`) and query the action state before doing anything
  else. A second write during the first is another way to corrupt the file.
- The action reports completion, not validity. Step 5 is not optional.

## 5. Verify before anything else

```sh
grub-script-check /boot/grub/grub.cfg && echo "parse OK"
sha256sum /boot/grub/grub.cfg
grep -n '^menuentry' /boot/grub/grub.cfg
grep -n 'linux\|initrd' /boot/grub/grub.cfg
nv show system image
```

Accept only if all four are true:

1. `grub-script-check` exits 0.
2. The file is non-empty and contains the expected number of `menuentry`
   blocks (normally one per installed image).
3. Every `menuentry` has a `linux` and an `initrd` line whose paths exist in
   the partition named by its `root=` / `set root=` line.
4. `nv show system image` reports the intended slot as the next boot target.

The hash will normally change — the pending target changed. What must not
happen is a hash equal to a truncated file, a missing `menuentry`, or a parse
error. If any check fails: **abort the reboot**, restore the baseline copy
(`grub-cfg-baseline.sh --restore`), and open a TAC case with the file, the
hash, the action log and the exporter configuration.

## 6. Restore the reader

```sh
sudo systemctl start prometheus-node-exporter
systemctl is-active prometheus-node-exporter
```

Only after step 5 passed. If the switch is not going to be rebooted in this
window, the exporter can stay up: the dangerous write is finished. Keep the
baseline and the post-change hash; the pre-reboot check below is what protects
the eventual reboot.

## 7. Reboot in a controlled window

Follow `config/reboot-window.md`. The short form:

```sh
# drain first: raise local preference / shut uplinks gracefully
sudo nv set router bgp ...        # site-specific drain
sudo nv config apply
# last check, immediately before reboot
grub-script-check /boot/grub/grub.cfg || echo "DO NOT REBOOT"
sudo reboot
```

Watch the console through the boot. A switch that reaches the login prompt is
recovered; a switch that stops at `grub>` is `config/console-recovery.md`.

## 8. After the reboot

```sh
nv show system image          # confirm the running slot
grub-script-check /boot/grub/grub.cfg
sha256sum /boot/grub/grub.cfg
systemctl is-active prometheus-node-exporter
```

Then re-baseline the new known-good file:

```sh
sudo bin/grub-cfg-baseline.sh --save --note "post-upgrade $(date -u +%FT%TZ)"
```

## Abort criteria

Abort the operation — do not reboot — if any of these is true:

- `grub-script-check` fails at any point;
- the post-change file has fewer `menuentry` blocks than before;
- a `linux` or `initrd` path in the selected entry does not exist;
- `nv show system image` does not show the intended pending target;
- the action timed out and its state cannot be resolved;
- console access cannot be proven.

A switch that is still running is a switch you can fix. A switch that reboots
onto a broken config is a dispatch.

## Rollback

Before a reboot, selecting the previous image is another `boot-next` with the
`rollback` keyword after the partition id:

```sh
sudo nv action boot-next system image other rollback
```

The partition id is the one you are rolling back *from* (`other` means the
partition that is not running). Run it through the same quiesce/verify
sequence. After a failed boot, rollback is not available — the selector is the
broken file. That is what `config/console-recovery.md` is for.
