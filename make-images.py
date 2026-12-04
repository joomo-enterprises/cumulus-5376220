#!/usr/bin/env python3
"""Labeled heroes for the 10-part Cumulus Linux #5376220 disclosure."""
import os
import math
from PIL import Image, ImageDraw, ImageFont

DIR = "/mnt/d/k/internetworking/owlman/Cumulus-5376220/images"
os.makedirs(DIR, exist_ok=True)
W, H = 1200, 675
BG = (13, 15, 20); PANEL = (24, 28, 40); PANEL2 = (32, 37, 54); GRID = (28, 33, 47)
BLUE = (96, 165, 250); CYAN = (80, 200, 230); RED = (240, 72, 62)
AMBER = (245, 184, 61); GREEN = (74, 222, 128); VIOLET = (139, 124, 246)
WHITE = (240, 242, 248); GREY = (150, 158, 178); DARKGREY = (100, 108, 130)
FDIR = "/usr/share/fonts/truetype/dejavu/"

VIOL = []


def F(s, b=True):
    p = FDIR + ("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf")
    if not os.path.exists(p):
        p = FDIR + "DejaVuSans.ttf"
    return ImageFont.truetype(p, s)


class Checked:
    """Proxy that flags any text drawn past the canvas edge."""
    def __init__(self, d):
        self._d = d

    def text(self, xy, t, font=None, fill=None, **kw):
        try:
            w = self._d.textlength(t, font=font)
        except ValueError:
            VIOL.append(("MULTILINE", t, xy, 0)); w = 0
        size = getattr(font, "size", 0)
        if xy[0] + w > 1188 or xy[1] + size > 668 or xy[0] < 0:
            VIOL.append((t, xy, round(w)))
        return self._d.text(xy, t, font=font, fill=fill, **kw)

    def __getattr__(self, n):
        return getattr(self._d, n)


def new():
    img = Image.new("RGB", (W, H), BG); d = Checked(ImageDraw.Draw(img))
    for x in range(0, W, 60): d.line([(x, 0), (x, H)], fill=GRID, width=1)
    for y in range(0, H, 60): d.line([(0, y), (W, y)], fill=GRID, width=1)
    d.rectangle([0, 0, W, 10], fill=(20, 22, 30)); d.rectangle([0, H - 10, W, H], fill=(20, 22, 30))
    return img, d


def wrap(d, t, f, mw):
    out, cur = [], ""
    for w in t.split():
        x = (cur + " " + w).strip()
        if d.textlength(x, font=f) <= mw: cur = x
        else: out.append(cur); cur = w
    if cur: out.append(cur)
    return out


def fit(d, t, mw, size, b=True, minsize=10):
    s = size
    while s > minsize and d.textlength(t, font=F(s, b)) > mw:
        s -= 1
    return F(s, b)


def header(d, t, s, c=BLUE):
    y = 24; f = fit(d, t, 1080, 32)
    for ln in wrap(d, t, f, 1080):
        d.text((60, y), ln, font=f, fill=c); y += 38
    d.text((60, y + 2), s, font=F(15, False), fill=GREY)
    return y + 28


def panel(d, x, y, w, h, fill=PANEL, outline=(52, 60, 84), width=2, radius=14):
    d.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=fill, outline=outline, width=width)


def center(d, cx, y, t, s, c, b=True):
    f = F(s, b); d.text((cx - d.textlength(t, font=f) / 2, y), t, font=f, fill=c)


def arrow(d, x1, y1, x2, y2, col=BLUE, w=3, size=10):
    d.line([(x1, y1), (x2, y2)], fill=col, width=w)
    a = math.atan2(y2 - y1, x2 - x1)
    p1 = (x2 - size * math.cos(a - math.pi / 6), y2 - size * math.sin(a - math.pi / 6))
    p2 = (x2 - size * math.cos(a + math.pi / 6), y2 - size * math.sin(a + math.pi / 6))
    d.polygon([p1, (x2, y2), p2], fill=col)


def box(d, x, y, w, h, t, s=None, c=BLUE, ts=18, ss=13):
    panel(d, x, y, w, h, outline=c, width=2)
    d.text((x + 14, y + 10), t, font=fit(d, t, w - 28, ts), fill=c)
    if s:
        yy = y + 10 + ts + 6
        for ln in wrap(d, s, F(ss, False), w - 28):
            d.text((x + 14, yy), ln, font=F(ss, False), fill=GREY); yy += ss + 5


def save(img, n): img.save(os.path.join(DIR, n), quality=92)


def switch(d, x, y, w, h, ports=8, led=RED):
    """1U whitebox switch, front panel, all ports dark."""
    panel(d, x, y, w, h, fill=PANEL2, outline=(70, 78, 104), width=2, radius=10)
    d.rounded_rectangle([x + 14, y + 14, x + 58, y + 30], radius=4, fill=CYAN)
    d.rounded_rectangle([x + 64, y + 14, x + 104, y + 30], radius=4, fill=(45, 52, 72))
    for i in range(ports):
        px = x + 18 + i * ((w - 40) / ports)
        d.rectangle([px, y + h - 52, px + 26, y + h - 24],
                    outline=(58, 66, 90), width=2, fill=(20, 24, 34))
    d.ellipse([x + w - 34, y + 18, x + w - 22, y + 30], fill=led)


def grub_prompt(d, x, y, w, h, size=20, col=RED, label="grub>"):
    d.rectangle([x, y, x + w, y + h], fill=(10, 11, 15), outline=col, width=2)
    d.text((x + 14, y + (h - size) / 2 - 2), label, font=F(size), fill=col)
    d.rectangle([x + 16 + d.textlength(label, font=F(size)), y + h / 2 - size / 2,
                 x + 20 + d.textlength(label, font=F(size)), y + h / 2 + size / 2], fill=col)


# ---------------------------------------------------------------- cover
img, d = new()
d.text((66, 86), "CUMULUS LINUX", font=F(56), fill=CYAN)
d.text((66, 164), "The switch that stops at grub>", font=F(29), fill=WHITE)
d.text((66, 214), "#5376220  ·  boot-next vs node-exporter  ·  5.18.x", font=F(19), fill=AMBER)
d.text((66, 250), "One file rewritten while it is read: /boot/grub/grub.cfg.", font=F(16, False), fill=GREY)
d.text((66, 274), "No fixed version. No remote recovery. A console and a procedure.", font=F(16, False), fill=GREY)
for i in range(10):
    x = 66 + i * 50
    d.rounded_rectangle([x, 330, x + 36, 338], radius=4, fill=RED if i == 6 else BLUE)
d.text((66, 362), "Impact 5.55 · rank 20 of 26 · C=0 · uncovered 5.55 · AVAIL", font=F(15, False), fill=AMBER)
switch(d, 680, 120, 440, 170, 7, RED)
grub_prompt(d, 680, 310, 440, 70, 24, RED)
d.text((680, 396), "bootloader config corrupt", font=F(16), fill=RED)
d.text((680, 424), "no kernel · no management · no telemetry", font=F(12, False), fill=GREY)
panel(d, 680, 462, 440, 72, fill=(38, 24, 26), outline=RED, width=2)
d.text((696, 474), "recovery: a person, a cable, a console", font=F(13), fill=WHITE)
d.text((66, 470), "Ten parts on a race between an image command", font=F(17), fill=WHITE)
d.text((66, 500), "and a monitoring read — and on owning the", font=F(17), fill=WHITE)
d.text((66, 530), "sequencing, the verification and the console.", font=F(17), fill=WHITE)
d.text((66, 585), "Closed source: a mitigation bundle, not a code patch.", font=F(13, False), fill=DARKGREY)
save(img, "cover-banner.jpg")

# ---------------------------------------------------------------- p1
img, d = new()
header(d, "A switch that won't come back",
       "It was healthy for three weeks. The command that killed it returned success.")
switch(d, 60, 150, 520, 190, 8, RED)
grub_prompt(d, 60, 360, 520, 64, 22, RED)
d.text((60, 438), "console only · no SSH · no forwarding", font=F(13, False), fill=GREY)
for i, (t, s, c) in enumerate([
        ("No management plane", "the address you would SSH to is not up", RED),
        ("No forwarding", "ports dark, BGP down, tenants isolated", RED),
        ("No telemetry", "the exporter died with the kernel it needed", AMBER)]):
    box(d, 620, 148 + i * 108, 520, 92, t, s, c, ts=19, ss=13)
panel(d, 60, 500, 1080, 96, fill=(20, 24, 34))
d.text((78, 514), "The damage was written at T+0. The failure fired at T+21 days.", font=F(17), fill=WHITE)
d.text((78, 544), "Nothing in between reported a problem, because nothing checks the file.", font=F(14, False), fill=GREY)
d.text((78, 568), "Cumulus issue #5376220 · 5.18.x · no fixed version", font=F(13), fill=AMBER)
save(img, "part1-hero.jpg")

# ---------------------------------------------------------------- p2
img, d = new()
header(d, "Who runs Cumulus, and where it hurts",
       "Few operators, many switches, heavy automation — and often no console nearby")
sites = [("Cloud fabric", "32–128 leaves per pod", CYAN),
         ("Enterprise DC", "two leaves per rack", BLUE),
         ("Colo / edge POP", "often a single switch", AMBER),
         ("Branch", "the switch is the site", RED)]
for i, (t, s, c) in enumerate(sites):
    x = 60 + (i % 2) * 550; y = 150 + (i // 2) * 140
    box(d, x, y, 530, 120, t, s, c, ts=20, ss=13)
    # console present or absent glyph
    cx = x + 470
    d.rectangle([cx, y + 26, cx + 44, y + 52], outline=c, width=2, fill=PANEL2)
    d.line([(cx + 8, y + 39), (cx + 36, y + 39)], fill=c, width=2)
    if i >= 2:
        d.line([(cx + 4, y + 22), (cx + 40, y + 56)], fill=RED, width=3)
        d.line([(cx + 40, y + 22), (cx + 4, y + 56)], fill=RED, width=3)
d.text((60, 448), "console server: path present", font=F(11, False), fill=GREY)
d.text((610, 448), "console server: path absent", font=F(11, False), fill=GREY)
panel(d, 60, 480, 1080, 116, fill=PANEL2)
d.text((78, 494), "The trigger condition is the default state of a modern fleet:", font=F(17), fill=WHITE)
d.text((78, 524), "an automated image operation, a monitoring agent, and nobody", font=F(15, False), fill=GREY)
d.text((78, 548), "watching the bootloader. The market that benefits most is the", font=F(15, False), fill=GREY)
d.text((78, 572), "market with the thinnest physical presence.", font=F(15, False), fill=GREY)
save(img, "part2-userbase.jpg")

# ---------------------------------------------------------------- p3
img, d = new()
header(d, "Every job a dead switch takes with it",
       "One hardware failure, six services, no automatic restart")
jobs = [("Gateway", "anycast ARP stops answering", CYAN),
        ("Tenant isolation", "VRFs and VXLAN go dark", BLUE),
        ("Underlay", "spine next-hops vanish at once", VIOLET),
        ("Route reflection", "clients keep stale routes", AMBER),
        ("Storage / RoCE", "lossless path becomes no path", GREEN),
        ("The fix path", "SSH and automation lived here", RED)]
for i, (t, s, c) in enumerate(jobs):
    x = 60 + (i % 3) * 370; y = 140 + (i // 3) * 150
    box(d, x, y, 340, 130, t, s, c, ts=19, ss=12)
d.text((60, 454), "Redundancy is a property of a path, not of a device.", font=F(17), fill=WHITE)
d.text((60, 484), "Maintenance compresses it; shared automation removes it;", font=F(14, False), fill=GREY)
d.text((60, 508), "a switch at grub> never recovers on its own.", font=F(14, False), fill=GREY)
panel(d, 60, 540, 1080, 80, fill=(38, 24, 26), outline=RED, width=2)
d.text((78, 554), "The sixth job is the one operators forget: the path you would use to fix it.", font=F(15), fill=WHITE)
d.text((78, 582), "Console servers get attached to spines and skipped on access leaves.", font=F(12, False), fill=GREY)
save(img, "part3-uses.jpg")

# ---------------------------------------------------------------- p4
img, d = new()
header(d, "Why whitebox wins until it won't boot",
       "What each platform wins, what it trades, and who answers at 03:00")
rows = [("Cumulus", "cost, Linux ops, FRR, NVUE", "closed ASIC + boot layer; this bug", BLUE),
        ("Arista EOS", "one vendor, mature boot tooling", "Arista hardware only; unit cost", GREEN),
        ("Cisco NX-OS", "TAC accountability, integration", "cost, licensing, proprietary model", CYAN),
        ("Juniper Junos", "routing depth, commit/rollback", "cost; not a whitebox play", VIOLET),
        ("SONiC", "open source, merchant silicon", "you own integration and boot tests", AMBER)]
for i, (p, w, l, c) in enumerate(rows):
    y = 138 + i * 80
    panel(d, 60, y, 1080, 70)
    d.text((76, y + 22), p, font=F(17), fill=c)
    d.text((230, y + 10), "wins: " + w, font=fit(d, "wins: " + w, 500, 13, False), fill=WHITE)
    d.text((230, y + 38), "pays: " + l, font=fit(d, "pays: " + l, 500, 12, False), fill=GREY)
panel(d, 60, 548, 1080, 72, fill=(24, 34, 30), outline=GREEN, width=2)
d.text((78, 562), "The alternative nobody tables: a console server.", font=F(17), fill=GREEN)
d.text((78, 590), "A few hundred dollars per site converts every failure here from a dispatch into ten minutes.", font=F(12, False), fill=GREY)
save(img, "part4-alternatives.jpg")

# ---------------------------------------------------------------- p5
img, d = new()
header(d, "Inside the boot chain: ONIE, GRUB, two slots",
       "Five stages, one text file, and nothing that validates it")
stages = ["BIOS / UEFI", "ONIE", "GRUB", "kernel", "Cumulus userspace"]
for i, t in enumerate(stages):
    x = 60 + i * 216
    c = RED if i == 2 else BLUE
    panel(d, x, 150, 196, 84, outline=c, width=2)
    for j, ln in enumerate(wrap(d, t, F(13), 168)):
        d.text((x + 14, 170 + j * 18), ln, font=F(13), fill=WHITE)
    if i < 4: arrow(d, x + 200, 192, x + 212, 192, col=GREY, w=2, size=5)
panel(d, 60, 260, 520, 250)
d.text((78, 276), "two slots", font=F(15), fill=CYAN)
for i, (n, rel, dev) in enumerate([("partition1", "5.18.2", "/dev/sda5"), ("partition2", "5.18.3", "/dev/sda6")]):
    y = 308 + i * 88
    d.rounded_rectangle([86, y, 554, y + 70], radius=8, outline=BLUE, width=2, fill=PANEL2)
    d.text((100, y + 10), n, font=F(16), fill=WHITE)
    d.text((100, y + 36), rel + "  ·  " + dev, font=F(13, False), fill=GREY)
    d.rectangle([470, y + 18, 540, y + 52], outline=GREY, width=2, fill=(22, 26, 38))
panel(d, 620, 260, 520, 250, fill=(30, 24, 28), outline=RED, width=3)
d.text((638, 276), "one selector", font=F(15), fill=RED)
d.text((638, 310), "/boot/grub/grub.cfg", font=F(16), fill=WHITE)
d.text((638, 338), "on the RUNNING partition", font=F(12, False), fill=GREY)
for i in range(4):
    d.line([(638, 372 + i * 24), (1040, 372 + i * 24)], fill=(80, 60, 64), width=4)
d.text((638, 470), "menuentry → linux → initrd → root=", font=F(12, False), fill=GREY)
d.text((60, 540), "Two images, one configuration. If the selector breaks,", font=F(17), fill=WHITE)
d.text((60, 570), "the spare image is present and unreachable.", font=F(17), fill=RED)
save(img, "part5-boot-chain.jpg")

# ---------------------------------------------------------------- p6
img, d = new()
header(d, "The smaller boot failures first",
       "Every rung already documented — #5376220 is the one with no operator mistake")
rungs = [("1", "Clock past 2038", "VFAT timestamp overflow; grub-install fails", AMBER),
         ("2", "update-grub on UEFI", "wrong ONIE entry unless ESP is mounted", AMBER),
         ("3", "boot-next times out", "action still running; rerun or reboot makes it worse", RED),
         ("4", "Upgrade that is a reinstall", "ONIE rewrites the slot table", VIOLET),
         ("5", "The file nothing checks", "two routine operations, no lock", RED)]
for i, (n, t, s, c) in enumerate(rungs):
    y = 136 + i * 84
    panel(d, 60, y, 1080, 70, outline=c, width=2)
    d.text((78, y + 18), n, font=F(22), fill=c)
    d.text((116, y + 10), t, font=F(17), fill=WHITE)
    d.text((116, y + 38), s, font=fit(d, s, 900, 12, False), fill=GREY)
panel(d, 60, 566, 1080, 62, fill=(38, 24, 26), outline=RED, width=2)
d.text((78, 580), "Before you reboot, look at the bootloader. It is the only rule the whole family teaches.", font=F(15), fill=WHITE)
d.text((78, 604), "grub-script-check costs nothing and catches every rung that produces a bad file.", font=F(12, False), fill=GREY)
save(img, "part6-failures.jpg")

# ---------------------------------------------------------------- p7
img, d = new()
header(d, "The first and most fundamental flaw: #5376220",
       "Two processes, one file, no lock — and a command that reports success")
panel(d, 60, 140, 500, 380)
d.text((78, 154), "the writer", font=F(15), fill=AMBER)
d.rounded_rectangle([84, 190, 536, 264], radius=8, outline=AMBER, width=3, fill=PANEL2)
d.text((100, 202), "nv action boot-next", font=F(17), fill=WHITE)
d.text((100, 230), "system image other", font=F(13, False), fill=GREY)
arrow(d, 310, 268, 310, 314, col=AMBER, w=3, size=8)
d.rounded_rectangle([84, 320, 536, 394], radius=8, outline=RED, width=3, fill=(38, 24, 26))
d.text((100, 334), "rewrite grub.cfg", font=F(17), fill=RED)
d.text((100, 362), "truncate + write, no atomic rename", font=F(12, False), fill=GREY)
d.text((78, 420), "reader: prometheus-node-exporter", font=F(13), fill=CYAN)
d.text((78, 446), "inventory scrape, no contract, no shared lock", font=F(12, False), fill=GREY)
d.line([(400, 404), (470, 452)], fill=CYAN, width=2)
panel(d, 620, 140, 520, 380)
d.text((638, 154), "the file", font=F(15), fill=WHITE)
for i in range(7):
    y = 196 + i * 34
    col = (80, 88, 112) if i < 4 else (120, 70, 70)
    d.rectangle([648, y, 1080, y + 24], outline=col, width=2, fill=(22, 26, 38))
d.text((660, 200), "menuentry {", font=F(11, False), fill=GREY)
d.text((660, 234), "  linux /boot/vmlinuz-…", font=F(11, False), fill=GREY)
d.text((660, 268), "  initrd /boot/initrd.img-…", font=F(11, False), fill=GREY)
d.text((660, 302), "}", font=F(11, False), fill=GREY)
d.text((660, 336), "menuentry \"torn\" {", font=F(11), fill=RED)
d.text((660, 370), "  linux /boot/vmlinuz-…", font=F(11, False), fill=RED)
d.text((660, 420), "missing initrd · unclosed block", font=F(13), fill=RED)
grub_prompt(d, 648, 452, 460, 54, 18, RED)
d.text((60, 548), "No atomic replace. No reader contract. No post-write parse check.", font=F(16), fill=WHITE)
d.text((60, 578), "No fallback entry. A single text file is the whole boot decision.", font=F(16), fill=RED)
save(img, "part7-grub.jpg")

# ---------------------------------------------------------------- p8
img, d = new()
header(d, "One train, no fixed version",
       "5.18.x is affected. The fixed column is empty, and the row has gone missing.")
for i, rel in enumerate(["5.18.0", "5.18.1", "5.18.2", "5.18.3"]):
    x = 60 + i * 200
    panel(d, x, 150, 180, 110, outline=AMBER, width=2)
    d.text((x + 14, 164), rel, font=F(19), fill=WHITE)
    d.text((x + 14, 196), "affected", font=F(13), fill=AMBER)
    d.text((x + 14, 220), "fixed: —", font=F(12, False), fill=GREY)
d.text((860, 158), "5.19.0", font=F(15), fill=GREY)
d.text((860, 182), "not listed", font=F(12, False), fill=GREY)
d.text((860, 204), "not a fix note", font=F(12), fill=RED)
panel(d, 60, 292, 520, 180, fill=(30, 30, 40))
d.text((78, 306), "the version string lies twice", font=F(15), fill=CYAN)
d.text((78, 336), "/etc/image-release  →  base image", font=F(12, False), fill=WHITE)
d.text((78, 360), "/etc/os-release     →  packages", font=F(12, False), fill=WHITE)
d.text((78, 396), "5.18.3 in nv show version can sit on a", font=F(12, False), fill=GREY)
d.text((78, 418), "5.17 image with 5.18 packages.", font=F(12, False), fill=GREY)
d.text((78, 444), "The boot config belongs to the image.", font=F(12), fill=AMBER)
panel(d, 620, 292, 520, 180, fill=(38, 24, 26), outline=RED, width=2)
d.text((638, 306), "the row that is not there", font=F(15), fill=RED)
d.text((638, 338), "checked 2026-12-04: 5.18.3 open issues", font=F(11, False), fill=GREY)
d.text((638, 360), "list nine other issues; 5376220 absent", font=F(11, False), fill=GREY)
d.text((638, 392), "fixed silently? withdrawn? notes regenerated?", font=F(12), fill=WHITE)
d.text((638, 420), "An operator cannot tell. Absence is not a repair.", font=F(12), fill=AMBER)
d.text((60, 500), "Treat 5.18.x as affected. Verify before every reboot.", font=F(18), fill=WHITE)
d.text((60, 532), "A missing row is not a fix notice and not a safe upgrade target.", font=F(14, False), fill=GREY)
d.text((60, 570), "The only artefact available is a MITIGATION bundle.", font=F(15), fill=GREEN)
save(img, "part8-versions.jpg")

# ---------------------------------------------------------------- p9
img, d = new()
header(d, "From a successful command to a dead switch",
       "Three weeks between the damage and the symptom")
steps = [("T+0", "boot-next runs", BLUE), ("T+0.2s", "reader inside", CYAN),
         ("T+0.4s", "torn write", AMBER), ("T+0.6s", "success reported", RED)]
for i, (t, s, c) in enumerate(steps):
    x = 60 + i * 270
    panel(d, x, 150, 250, 84, outline=c, width=2)
    d.text((x + 14, 162), t, font=F(15), fill=c)
    d.text((x + 14, 192), s, font=fit(d, s, 222, 14, False), fill=WHITE)
    if i < 3: arrow(d, x + 254, 192, x + 264, 192, col=GREY, w=2, size=5)
d.line([(60, 280), (1140, 280)], fill=(60, 68, 92), width=3)
for i in range(10):
    x = 80 + i * 108
    d.ellipse([x - 4, 276, x + 4, 284], fill=GREY)
d.text((80, 292), "silence: every health check is green", font=F(12, False), fill=GREY)
panel(d, 60, 326, 1080, 90, fill=(38, 24, 26), outline=RED, width=3)
d.text((78, 340), "T+21 days — reboot", font=F(17), fill=RED)
d.text((78, 368), "GRUB reads the file, hits a syntax error, stops. The alert says \"node down\".", font=F(13, False), fill=GREY)
grub_prompt(d, 60, 440, 300, 58, 18, RED)
d.text((380, 448), "→ remote hands check power, optics, upstream", font=F(12, False), fill=GREY)
d.text((380, 472), "→ nothing answers: no kernel was loaded", font=F(12, False), fill=GREY)
panel(d, 700, 440, 440, 116, fill=PANEL2)
d.text((716, 452), "the one control that breaks the chain", font=F(14), fill=GREEN)
d.text((716, 478), "grub-script-check", font=F(18), fill=WHITE)
d.text((716, 510), "before the reboot, not at the console", font=F(12, False), fill=GREY)
d.text((716, 532), "it moves the failure to a running switch", font=F(12, False), fill=GREY)
d.text((60, 582), "The command succeeded. The operator followed the runbook. The file was wrong.", font=F(14), fill=WHITE)
save(img, "part9-race.jpg")

# ---------------------------------------------------------------- p10
img, d = new()
header(d, "The way out: quiesce, run, verify, reboot",
       "Eight rungs, one script, and a console path you have already tested")
rungs = [("1", "Baseline", "hash + parse", GREEN),
         ("2", "Quiesce reader", "stop the inventory scrape", GREEN),
         ("3", "Wrapped action", "no reader during the write", GREEN),
         ("4", "Verify before reboot", "grub-script-check + slot", GREEN),
         ("5", "Controlled window", "drain, console, rollback ready", GREEN)]
for i, (n, t, s, c) in enumerate(rungs):
    y = 138 + i * 76
    panel(d, 60, y, 700, 64, outline=c, width=2)
    d.text((76, y + 14), n, font=F(20), fill=c)
    d.text((112, y + 10), t, font=F(16), fill=WHITE)
    d.text((112, y + 36), s, font=fit(d, s, 620, 11, False), fill=GREY)
d.polygon([(960, 160), (1070, 198), (1070, 320), (960, 386), (850, 320), (850, 198)],
          fill=PANEL2, outline=GREEN, width=5)
d.line([(915, 252), (950, 294), (1010, 210)], fill=GREEN, width=8)
d.text((852, 404), "verified boot", font=F(13), fill=GREEN)
for i, (t, c) in enumerate([("recover", AMBER), ("audit", CYAN), ("avoid", VIOLET)]):
    y = 446 + i * 40
    d.rounded_rectangle([850, y, 1074, y + 32], radius=8, outline=c, width=2, fill=PANEL2)
    d.text((866, y + 8), t, font=F(13), fill=c)
d.text((60, 528), "Then: recover from grub>, audit the fleet, leave 5.18.x or escalate.", font=F(15), fill=WHITE)
d.text((60, 558), "The bundle ships the wrapper, baseline tool, collector, audit and runbooks.", font=F(12, False), fill=GREY)
d.text((60, 594), "You cannot patch the write. You own the sequencing, the verification and the console.", font=F(13), fill=AMBER)
save(img, "part10-wayout.jpg")

print("wrote", len([f for f in os.listdir(DIR) if f.endswith('.jpg')]), "heroes")
if VIOL:
    print("WIDTH VIOLATIONS:", len(VIOL))
    for v in VIOL[:20]:
        print("  ", v)
else:
    print("no width violations")
