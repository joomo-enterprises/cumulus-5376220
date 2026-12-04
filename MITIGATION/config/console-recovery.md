# Console recovery — a Cumulus switch stopped at `grub>`

**Label: RECOVERY.** For a switch that already failed to boot because
`/boot/grub/grub.cfg` is corrupt. No management plane, no SSH, no telemetry:
the only interface is the console.

## 1. Get a console

| Path | What you need |
|---|---|
| Serial console server | 115200 baud, 8 data bits, no parity, 1 stop bit, **no flow control** |
| BMC / IPMI serial-over-LAN | `ipmitool -I lanplus -H <bmc> -U <user> sol activate` |
| Laptop + USB-serial | 115200 8N1; the RJ-45 console pinout is vendor-specific — use the bundled adapter |

Cumulus's console speed is 115200 on the platforms in NVIDIA's documentation.
If you see garbage, try 9600 and 57600; if you see nothing, check the cable and
the flow-control setting before concluding the switch is dead.

Power-cycle only if the console is silent and the switch is not responding at
all. A switch sitting at `grub>` is alive; it is waiting for input.

## 2. Confirm what you are looking at

```
grub>
```

That prompt is GRUB's rescue shell. It means the bootloader loaded and could
not use its configuration — the exact symptom of #5376220. It is not a
firmware failure and not a dead disk.

## 3. Find a bootable image

```
grub> ls
(hd0) (hd0,gpt1) (hd0,gpt2) (hd0,gpt3) (hd0,gpt4) (hd0,gpt5) (hd0,gpt6)
grub> ls (hd0,gpt5)/
grub> ls (hd0,gpt5)/boot
```

Cumulus keeps two system images, typically on two partitions (the sibling
documentation uses `partition1`/`partition2`, backed by devices such as
`/dev/sda5` and `/dev/sda6`; your `ls` output is the authority). Look for
`vmlinuz-*` and `initrd.img-*` in each candidate's `/boot`.

Choose the slot you want to boot — normally the *other* slot, or the one whose
kernel is intact.

## 4. Boot it by hand

```
grub> set root=(hd0,gpt5)
grub> linux /boot/vmlinuz-<version> root=/dev/sda5
grub> initrd /boot/initrd.img-<version>
grub> boot
```

Substitute the real version and partition from step 3. Notes:

- `root=/dev/sda5` must match the partition you set as `root`; if the image
  uses a UUID or label in its normal entry, either form works at this prompt.
- If `linux` reports "file not found", the path is wrong — `ls` the `/boot`
  directory again; some images keep kernels under `/boot/vmlinuz-<ver>` and
  some under a subdirectory.
- Do not guess the initrd version. A kernel and initrd from different builds
  will boot to a panic, not to a shell.

If the kernel and initrd are intact in the other slot, this gets you a running
switch without reinstalling anything.

## 5. Repair the configuration from the running system

Once the switch is up (it may boot with the wrong pending target — that is
fine for now):

```sh
sudo cp -a /boot/grub/grub.cfg /root/grub.cfg.broken.$(date -u +%Y%m%dT%H%M%SZ)
sudo grub-script-check /boot/grub/grub.cfg || echo "confirmed broken"
```

Regenerate from the running system. On UEFI hardware, mount the EFI system
partition first — NVIDIA documents this prerequisite for `update-grub`:

```sh
mount | grep -i efi || sudo mount LABEL="EFI System" /boot/efi
sudo update-grub
sudo grub-script-check /boot/grub/grub.cfg && echo "parses"
```

If `update-grub` is unavailable, `grub-mkconfig -o /boot/grub/grub.cfg` is the
same generator on the Debian boot stack. Then confirm the entries:

```sh
grep -n '^menuentry' /boot/grub/grub.cfg
grep -n 'linux\|initrd' /boot/grub/grub.cfg
nv show system image
```

Set the intended next boot through the safe path, not a raw action:

```sh
sudo /usr/local/sbin/boot-next-safe.sh --yes --image other
```

If the original corruption happened during a `boot-next`, the pending target
may already be correct; verify it rather than re-running the action.

## 6. If the image itself is damaged — ONIE

When no slot has a usable kernel, or `/boot` will not mount, the path is a
reinstall through ONIE:

1. Reboot and interrupt the boot to reach the ONIE menu (platform-specific
   key; often Esc or a boot-menu selection).
2. Select ONIE, then the rescue/install mode your platform documents.
3. Install the same or a later Cumulus image, then restore configuration from
   the off-box backup.

An ONIE install rewrites partitions and reinstalls the bootloader. It also
removes the evidence: capture `grub.cfg`, the partition layout and
`/var/log/nvued.log` first if the disk still mounts from a rescue environment.

## 7. Capture evidence before you close the incident

The post-mortem needs the file, not the story:

```sh
sudo cp -a /root/grub.cfg.broken.* /var/tmp/evidence/ 2>/dev/null || true
sudo sha256sum /boot/grub/grub.cfg
sudo grep -i 'boot-next\|ActionKey' /var/log/nvued.log | tail -50
sudo systemctl cat prometheus-node-exporter
sudo nv show system image
```

Keep: the broken file, its hash, the action log lines, the exporter
configuration, the image release (`cat /etc/image-release`) and the console
transcript. NVIDIA cannot fix what it cannot see; your TAC case is stronger
with all six.

## 8. Post-recovery verification

- [ ] `grub-script-check /boot/grub/grub.cfg` passes.
- [ ] Every `menuentry` names a kernel and initrd that exist.
- [ ] `nv show system image` shows the intended pending slot.
- [ ] The switch has been rebooted once, on purpose, with the console attached.
- [ ] A new baseline is saved: `grub-cfg-baseline.sh --save`.

A recovery that has not been reboot-tested is a hypothesis.

## What not to do

- **Do not run `boot-next` again from the `grub>` prompt.** GRUB cannot run
  NVUE; the action needs a running Cumulus userspace.
- **Do not reinstall before trying the other slot.** The spare image is usually
  intact; the broken thing is the selector.
- **Do not reboot repeatedly hoping for a different result.** The file does not
  heal; each attempt costs another boot cycle and more console time.
- **Do not edit `grub.cfg` by hand on a running switch without a parse check.**
  A hand edit is another unchecked write; `grub-script-check` is the gate.
