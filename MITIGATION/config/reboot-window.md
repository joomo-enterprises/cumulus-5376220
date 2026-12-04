# Reboot window — the last gate before the bootloader is tested for real

**Label: MITIGATION.** The corruption is written silently and discovered at a
reboot. This checklist makes the reboot the moment you *look*, with a console
already proven and a rollback already understood.

## T-24h — schedule and evidence

- [ ] Change record names the switch, the current slot, the target slot and the
      console path (device, port, baud).
- [ ] A configuration backup exists **off the switch** and is recent enough to
      rebuild the device.
- [ ] The console was logged into within the last day. Not "the port is
      patched" — a session that produced a prompt.
- [ ] `grub-cfg-baseline.sh --save --note "pre-reboot <change-id>"` has been run
      and the archive copy is readable.
- [ ] The peer/alternate path is healthy and carrying traffic.

## T-30m — drain

Drain before you touch the bootloader. The exact commands are site-specific;
the requirement is that the switch is not the only path when it goes down.

```sh
# examples — use your fabric's drain method
sudo nv set router bgp autonomous-system <asn>   # inspect first
sudo nv config apply
# or: raise local preference on the peer, shut the uplinks, move anycast
```

Confirm from the other side: the peer's BGP session is down or depreferenced,
the servers have a second path, and the monitoring system has stopped paging
for the expected interface counters.

## T-5m — the file check that decides everything

```sh
grub-script-check /boot/grub/grub.cfg || echo "ABORT: grub.cfg does not parse"
sha256sum /boot/grub/grub.cfg
grep -c '^menuentry' /boot/grub/grub.cfg
nv show system image
```

Abort the reboot if:

- the parse check fails;
- the number of `menuentry` blocks is lower than the last known-good count;
- the pending slot is not the one in the change record;
- the file's hash changed since the last verified state without a recorded
  reason.

A switch that stays up is recoverable. A switch that reboots onto a broken
config is a dispatch. There is no prize for completing the window.

## The reboot

```sh
sudo reboot
```

Watch the console, not the monitoring system. The sequence you want to see:

1. firmware → ONIE → GRUB menu;
2. the selected `menuentry` starts;
3. kernel messages;
4. `systemd` and the login prompt.

A stop at `grub>` is the failure this bundle exists for: go to
`console-recovery.md`. Do not power-cycle first; the prompt is information.

## T+0 — post-boot verification

```sh
nv show system image
cat /etc/image-release
grub-script-check /boot/grub/grub.cfg && echo "parses"
sha256sum /boot/grub/grub.cfg
systemctl is-active prometheus-node-exporter
```

Then the network:

- [ ] interfaces up, correct speed and MTU;
- [ ] BGP/EVPN sessions Established, expected prefix counts;
- [ ] FIB populated, ECMP width restored;
- [ ] tenants reachable, storage paths healthy;
- [ ] telemetry scraping again;
- [ ] drain reversed and traffic confirmed on the switch.

Finally:

```sh
sudo grub-cfg-baseline.sh --save --note "post-reboot <change-id>"
```

The new baseline is the reference for the next window.

## If it does not come back

1. Console: confirm `grub>` (not a hardware POST failure).
2. `console-recovery.md` steps 3–4: boot the other slot by hand.
3. Once up, regenerate and verify the config; do not re-run `boot-next` blind.
4. If no slot boots, ONIE reinstall; restore configuration from the off-box
   backup.
5. Capture evidence before closing: broken file, hash, `nvued` log, exporter
   config, image release.

## Rollback expectations

- **Before reboot:** `boot-next-safe.sh --yes --image rollback` is a real
  rollback and is verified the same way.
- **After a failed boot:** rollback is not available. The selector is the
  broken file; only the console can choose a slot.
- **After an ONIE reinstall:** rollback is a restore from backup, not a slot
  selection.

Write down which of the three you are relying on before the window starts.
