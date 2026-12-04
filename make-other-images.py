#!/usr/bin/env python3
"""Pure-graphic (no writings) companions for the Cumulus #5376220 series.
Deliberately no ImageFont import and no text calls: any accidental writing
crashes with NameError instead of shipping a labelled image."""
import os
import math
from PIL import Image, ImageDraw

OUT = "/mnt/d/k/internetworking/owlman/Cumulus-5376220/other_images"
os.makedirs(OUT, exist_ok=True)
W, H = 1200, 675
BG = (13, 15, 20); PANEL = (24, 28, 40); PANEL2 = (32, 37, 54); GRID = (28, 33, 47)
BLUE = (96, 165, 250); CYAN = (80, 200, 230); RED = (240, 72, 62)
AMBER = (245, 184, 61); GREEN = (74, 222, 128); VIOLET = (139, 124, 246)
WHITE = (240, 242, 248); GREY = (150, 158, 178)


def new():
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    for x in range(0, W, 40): d.line([(x, 0), (x, H)], fill=GRID, width=1)
    for y in range(0, H, 40): d.line([(0, y), (W, y)], fill=GRID, width=1)
    d.rectangle([0, 0, W, 12], fill=(20, 22, 30)); d.rectangle([0, H - 12, W, H], fill=(20, 22, 30))
    return img, d


def panel(d, x, y, w, h, fill=PANEL, outline=(52, 60, 84), width=2, radius=16):
    d.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=fill, outline=outline, width=width)


def arrow(d, x1, y1, x2, y2, col=BLUE, w=4, size=12):
    d.line([(x1, y1), (x2, y2)], fill=col, width=w)
    a = math.atan2(y2 - y1, x2 - x1)
    p1 = (x2 - size * math.cos(a - math.pi / 6), y2 - size * math.sin(a - math.pi / 6))
    p2 = (x2 - size * math.cos(a + math.pi / 6), y2 - size * math.sin(a + math.pi / 6))
    d.polygon([p1, (x2, y2), p2], fill=col)


def link(d, x1, y1, x2, y2, col=GREY, w=3, dash=10):
    ln = math.hypot(x2 - x1, y2 - y1)
    if ln == 0: return
    ux, uy = (x2 - x1) / ln, (y2 - y1) / ln
    t = 0
    while t < ln:
        e = min(t + dash, ln)
        d.line([(x1 + ux * t, y1 + uy * t), (x1 + ux * e, y1 + uy * e)], fill=col, width=w)
        t += dash * 2


def save(img, n): img.save(os.path.join(OUT, n), quality=92)


def switch(d, x, y, w, h, ports=8, led=RED, dead=True):
    panel(d, x, y, w, h, fill=PANEL2, outline=(70, 78, 104), width=2, radius=10)
    d.rounded_rectangle([x + 16, y + 16, x + 58, y + 32], radius=4, fill=GREY if dead else CYAN)
    for i in range(ports):
        px = x + 20 + i * ((w - 44) / ports)
        d.rectangle([px, y + h - 54, px + 26, y + h - 26], outline=(58, 66, 90), width=2, fill=(20, 24, 34))
    d.ellipse([x + w - 34, y + 18, x + w - 22, y + 30], fill=led)


def terminal(d, x, y, w, h, col=RED, cursor=True):
    """Dead boot console glyph: dark rectangle with a blinking block cursor."""
    d.rectangle([x, y, x + w, y + h], fill=(10, 11, 15), outline=col, width=3)
    d.line([(x + 16, y + 18), (x + w - 20, y + 18)], fill=(40, 44, 58), width=2)
    if cursor:
        d.rectangle([x + 20, y + h / 2 - 10, x + 34, y + h / 2 + 10], fill=col)


def tear(d, cx, cy, w, h, col=RED):
    """Jagged vertical tear through a document block (no filled wedge)."""
    pts = []
    steps = 8
    for i in range(steps + 1):
        yy = cy - h / 2 + h * i / steps
        off = 12 if i % 2 == 0 else -12
        pts.append((cx + off, yy))
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=BG, width=16)
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=col, width=5)


# 1 — 1U switch, its boot cable torn, kernel block unreachable, console lit
img, d = new()
panel(d, 60, 80, 1080, 520)
switch(d, 120, 180, 460, 210, 8, RED)
terminal(d, 120, 440, 460, 90, RED)
# boot path to the kernel block, torn in the middle
link(d, 600, 260, 760, 260, col=AMBER, w=6, dash=18)
d.line([(700, 220), (730, 250)], fill=RED, width=7)
d.line([(730, 220), (700, 250)], fill=RED, width=7)
panel(d, 790, 180, 300, 180, fill=PANEL2, outline=BLUE, width=4)
d.ellipse([900, 220, 980, 300], outline=BLUE, width=6)
d.line([(940, 300), (940, 330)], fill=BLUE, width=6)
# dark overlay of unavailable services
for k in range(3):
    d.rounded_rectangle([790, 390 + k * 60, 1090, 430 + k * 60], radius=8, outline=(70, 70, 84), width=3, fill=PANEL)
    d.line([(810, 410 + k * 60), (1070, 410 + k * 60)], fill=(80, 84, 100), width=4)
save(img, "part1.jpg")

# 2 — four sites, one dark and console-less; a console plug with no socket
img, d = new()
panel(d, 60, 80, 1080, 520)
sites = [(150, 140), (640, 140), (150, 360), (640, 360)]
for i, (x, y) in enumerate(sites):
    col = RED if i == 3 else [CYAN, BLUE, AMBER][i]
    panel(d, x, y, 380, 170, fill=PANEL2, outline=col, width=3)
    if i == 0:  # cloud
        d.arc([x + 130, y + 50, x + 220, y + 110], 180, 360, fill=col, width=4)
        d.arc([x + 180, y + 40, x + 270, y + 110], 180, 360, fill=col, width=4)
        d.line([(x + 130, y + 95), (x + 270, y + 95)], fill=col, width=4)
    elif i == 1:  # racks
        for k in range(3):
            d.rectangle([x + 120 + k * 46, y + 40, x + 156 + k * 46, y + 130], outline=col, width=3)
    elif i == 2:  # cage / POP
        d.polygon([(x + 190, y + 35), (x + 270, y + 75), (x + 270, y + 135), (x + 190, y + 135),
                   (x + 110, y + 135), (x + 110, y + 75)], outline=col, width=3, fill=PANEL)
    else:  # branch: switch silhouette, no console
        switch(d, x + 110, y + 50, 160, 80, 4, RED)
        d.line([(x + 110, y + 150), (x + 270, y + 150)], fill=RED, width=5)
        d.line([(x + 170, y + 140), (x + 210, y + 160)], fill=RED, width=5)
# console cable ending in an empty socket
link(d, 1010, 250, 1010, 470, col=GREEN, w=6, dash=16)
d.rectangle([980, 470, 1040, 520], outline=GREEN, width=4, fill=PANEL2)
d.line([(1080, 495), (1120, 495)], fill=GREY, width=4)
d.line([(1120, 495), (1120, 525)], fill=GREY, width=4)
d.ellipse([1108, 525, 1132, 549], outline=GREY, width=3)
save(img, "part2.jpg")

# 3 — central dead switch with six service glyphs on spokes, all severed
img, d = new()
panel(d, 60, 80, 1080, 520)
cx, cy = 600, 340
d.ellipse([cx - 110, cy - 80, cx + 110, cy + 80], outline=RED, width=6, fill=(38, 24, 26))
d.rectangle([cx - 70, cy - 30, cx + 70, cy + 30], outline=RED, width=4, fill=PANEL2)
d.line([(cx - 40, cy - 10), (cx + 40, cy - 10)], fill=RED, width=4)
d.line([(cx - 40, cy + 12), (cx + 10, cy + 12)], fill=RED, width=4)
glyphs = [(cx, 130), (cx + 300, 200), (cx + 300, 430), (cx, 540), (cx - 300, 430), (cx - 300, 200)]
for i, (gx, gy) in enumerate(glyphs):
    col = [CYAN, BLUE, VIOLET, AMBER, GREEN, WHITE][i]
    d.ellipse([gx - 58, gy - 58, gx + 58, gy + 58], outline=col, width=4, fill=PANEL2)
    link(d, cx + (gx - cx) * 0.45, cy + (gy - cy) * 0.45, gx - (gx - cx) * 0.22, gy - (gy - cy) * 0.22,
         col=(90, 60, 66), w=3, dash=8)
    # a cut mark on every spoke
    mx = cx + (gx - cx) * 0.62; my = cy + (gy - cy) * 0.62
    d.line([(mx - 12, my - 12), (mx + 12, my + 12)], fill=RED, width=5)
    if i == 0:  # gateway arrows
        arrow(d, gx - 30, gy, gx + 30, gy, col=col, w=4, size=8)
    elif i == 1:  # VRF grid
        for k in range(2):
            d.line([(gx - 28 + k * 28, gy - 28), (gx - 28 + k * 28, gy + 28)], fill=col, width=3)
            d.line([(gx - 28, gy - 28 + k * 28), (gx + 28, gy - 28 + k * 28)], fill=col, width=3)
    elif i == 2:  # spine mesh
        for a, b in [((gx - 30, gy - 20), (gx + 30, gy - 20)), ((gx - 30, gy + 20), (gx + 30, gy + 20)),
                     ((gx, gy - 20), (gx, gy + 20))]:
            d.line([a, b], fill=col, width=3)
    elif i == 3:  # reflector star
        for a in range(0, 360, 45):
            d.line([(gx, gy), (gx + 30 * math.cos(math.radians(a)), gy + 30 * math.sin(math.radians(a)))],
                   fill=col, width=3)
    elif i == 4:  # storage cylinder
        d.ellipse([gx - 30, gy - 34, gx + 30, gy - 6], outline=col, width=3)
        d.line([(gx - 30, gy - 20), (gx - 30, gy + 24)], fill=col, width=3)
        d.line([(gx + 30, gy - 20), (gx + 30, gy + 24)], fill=col, width=3)
        d.arc([gx - 30, gy + 10, gx + 30, gy + 38], 0, 180, fill=col, width=3)
    else:  # terminal
        terminal(d, gx - 36, gy - 26, 72, 52, RED)
save(img, "part3.jpg")

# 4 — balance: whitebox chassis vs vendor boxes; console plug on the light side
img, d = new()
panel(d, 60, 80, 1080, 520)
d.line([(600, 150), (600, 500)], fill=GREY, width=8)
d.line([(300, 235), (900, 235)], fill=BLUE, width=8)
d.polygon([(600, 500), (530, 550), (670, 550)], fill=GREY)
d.line([(280, 235), (280, 330)], fill=GREY, width=4)
d.line([(920, 235), (920, 330)], fill=GREY, width=4)
switch(d, 150, 330, 260, 120, 6, RED)
panel(d, 790, 330, 260, 100, fill=PANEL2, outline=GREEN, width=3)
for k in range(4):
    d.rectangle([810 + (k % 2) * 110, 350 + (k // 2) * 40, 890 + (k % 2) * 110, 375 + (k // 2) * 40],
                outline=[GREEN, CYAN, VIOLET, BLUE][k], width=3, fill=PANEL)
# console cable snaking from the chassis upward (the cheap counterweight)
link(d, 280, 450, 400, 520, col=GREEN, w=5, dash=14)
link(d, 400, 520, 500, 470, col=GREEN, w=5, dash=14)
d.rectangle([500, 450, 560, 490], outline=GREEN, width=4, fill=PANEL2)
arrow(d, 600, 430, 600, 380, col=RED, w=5, size=10)
save(img, "part4.jpg")

# 5 — five boot stages, two partition slabs, one torn selector document
img, d = new()
panel(d, 60, 80, 1080, 520)
for i in range(5):
    x = 100 + i * 205
    col = RED if i == 2 else BLUE
    d.rounded_rectangle([x, 130, x + 170, 230], radius=10, outline=col, width=4, fill=PANEL2)
    for k in range(3):
        d.line([(x + 20, 160 + k * 22), (x + 120 - k * 20, 160 + k * 22)], fill=GREY, width=3)
    if i < 4:
        arrow(d, x + 175, 180, x + 195, 180, col=GREY, w=3, size=6)
# two partitions
for i in range(2):
    x = 120 + i * 480
    panel(d, x, 290, 440, 150, fill=PANEL2, outline=CYAN, width=3)
    for k in range(3):
        d.line([(x + 30, 330 + k * 34), (x + 410, 330 + k * 34)], fill=(70, 80, 104), width=3)
    d.rectangle([x + 350, 310, x + 410, 350], outline=GREY, width=2)
# one torn selector document shared by both
panel(d, 480, 470, 240, 110, fill=PANEL2, outline=RED, width=4)
for k in range(3):
    d.line([(500, 495 + k * 20), (700, 495 + k * 20)], fill=(90, 70, 74), width=3)
tear(d, 600, 525, 240, 110, RED)
save(img, "part5.jpg")

# 6 — a ladder of documented failures, last rung broken, terminal at the top
img, d = new()
panel(d, 60, 80, 1080, 520)
d.line([(260, 560), (260, 150)], fill=GREY, width=8)
d.line([(860, 560), (860, 150)], fill=GREY, width=8)
for i in range(5):
    y = 500 - i * 78
    col = RED if i == 4 else [AMBER, AMBER, VIOLET, BLUE][i]
    d.rectangle([260, y, 860, y + 22], fill=col)
    d.ellipse([250, y - 4, 274, y + 26], fill=col)
    d.ellipse([846, y - 4, 870, y + 26], fill=col)
# break the top rung
tear(d, 560, 500 - 4 * 78 + 11, 600, 26, BG)
terminal(d, 430, 110, 260, 90, RED)
arrow(d, 560, 205, 560, 170, col=RED, w=4, size=10)
save(img, "part6.jpg")

# 7 — reader and writer arrows into one document, torn, terminal below
img, d = new()
panel(d, 60, 80, 1080, 520)
# writer (top left) -> document
panel(d, 110, 140, 300, 120, fill=PANEL2, outline=AMBER, width=4)
arrow(d, 260, 265, 430, 330, col=AMBER, w=6, size=14)
# reader (bottom left) -> document
panel(d, 110, 400, 300, 120, fill=PANEL2, outline=CYAN, width=4)
arrow(d, 260, 395, 430, 340, col=CYAN, w=6, size=14)
# document with tear
panel(d, 450, 230, 300, 220, fill=PANEL2, outline=RED, width=4)
for k in range(4):
    d.line([(475, 265 + k * 42), (720, 265 + k * 42)], fill=(90, 76, 84), width=4)
tear(d, 600, 340, 300, 220, RED)
# output: dead terminal
arrow(d, 760, 340, 850, 340, col=RED, w=6, size=14)
terminal(d, 860, 270, 240, 140, RED)
# sparks at the collision point
for a in range(0, 360, 45):
    d.line([(600 + 30 * math.cos(math.radians(a)), 340 + 30 * math.sin(math.radians(a))),
            (600 + 52 * math.cos(math.radians(a)), 340 + 52 * math.sin(math.radians(a)))],
           fill=RED, width=3)
save(img, "part7.jpg")

# 8 — four firmware bars, one empty row, two diverging version plates
img, d = new()
panel(d, 60, 80, 1080, 520)
for i in range(4):
    y = 150 + i * 78
    d.rounded_rectangle([110, y, 700, y + 54], radius=8, outline=AMBER, width=3, fill=PANEL2)
    for k in range(6):
        d.rectangle([130 + k * 90, y + 18, 150 + k * 90, y + 36], outline=GREY, width=2)
    # missing fixed marker: an empty slot at the end
    d.rectangle([660, y + 14, 690, y + 40], outline=RED, width=3)
    d.line([(662, 16 + y), (688, 38 + y)], fill=RED, width=3)
# a blank row where the advisory row should be
d.rounded_rectangle([110, 468, 700, 522], radius=8, outline=(60, 64, 80), width=2, fill=(20, 22, 30))
# two plates: image release vs package release, diverging
for i in range(2):
    x = 790 + i * 130
    panel(d, x, 160, 110, 300, fill=PANEL2, outline=[CYAN, VIOLET][i], width=4)
    for k in range(5):
        d.line([(x + 20, 200 + k * 46), (x + 90, 200 + k * 46)], fill=GREY, width=3)
    arrow(d, x + 55, 470, x + 55 + (-20 if i else 20), 510, col=[CYAN, VIOLET][i], w=4, size=8)
save(img, "part8.jpg")

# 9 — timeline, silent gap, burst, dead terminal
img, d = new()
panel(d, 60, 80, 1080, 520)
d.line([(110, 300), (1050, 300)], fill=(60, 68, 92), width=6)
for i in range(9):
    x = 130 + i * 110
    d.ellipse([x - 6, 294, x + 6, 306], fill=GREY)
# the burst at the end
for a in range(0, 360, 30):
    d.line([(990 + 26 * math.cos(math.radians(a)), 300 + 26 * math.sin(math.radians(a))),
            (990 + 70 * math.cos(math.radians(a)), 300 + 70 * math.sin(math.radians(a)))],
           fill=RED, width=4)
d.ellipse([960, 270, 1020, 330], fill=(40, 22, 26), outline=RED, width=5)
# before: healthy green pulses above the line; after: dark
for i in range(5):
    x = 150 + i * 110
    d.rectangle([x - 10, 205, x + 10, 225], fill=GREEN)
for i in range(3):
    x = 700 + i * 70
    d.rectangle([x - 10, 205, x + 10, 225], fill=(60, 70, 60))
# dead terminal below the burst
arrow(d, 990, 340, 990, 400, col=RED, w=4, size=10)
terminal(d, 850, 410, 280, 100, RED)
# a red gap bracket over the silent stretch
d.line([(560, 360), (900, 360)], fill=(90, 60, 66), width=3)
d.line([(560, 350), (560, 370)], fill=(90, 60, 66), width=3)
d.line([(900, 350), (900, 370)], fill=(90, 60, 66), width=3)
save(img, "part9.jpg")

# 10 — ladder up to a shield, console cable, verification check
img, d = new()
panel(d, 60, 80, 1080, 520)
for i in range(5):
    x = 100 + i * 52
    y = 500 - i * 62
    d.rounded_rectangle([x, y, x + 230, y + 34], radius=6, outline=GREEN if i == 4 else GREY,
                        width=3, fill=PANEL2)
# shield
d.polygon([(700, 170), (800, 205), (800, 300), (700, 365), (600, 300), (600, 205)],
          fill=PANEL2, outline=GREEN, width=5)
d.line([(655, 255), (685, 290), (745, 215)], fill=GREEN, width=9)
# console cable from the base up the right side, ending in a plug
link(d, 420, 540, 900, 540, col=AMBER, w=5, dash=14)
link(d, 900, 540, 900, 420, col=AMBER, w=5, dash=14)
d.rectangle([870, 380, 930, 420], outline=AMBER, width=4, fill=PANEL2)
d.line([(880, 395), (920, 395)], fill=AMBER, width=3)
# verification halo behind the shield
d.ellipse([560, 130, 840, 410], outline=(40, 70, 50), width=3)
save(img, "part10.jpg")
print("wrote", len([f for f in os.listdir(OUT) if f.endswith('.jpg')]), "companions")
