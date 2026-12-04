#!/usr/bin/env python3
"""Build the mongosh ingest payload for the Cumulus Linux #5376220 series."""
import json
import re
import os

import markdown

SRC = "/mnt/d/k/internetworking/owlman/Cumulus-5376220"
PRODUCT = "cumulus-5376220"
TOPIC_ID = "6b05f6dcdb3012c767d50e6d"   # network-hardware
USER_ID = "20662f7bd5163d58b8a8cc15"     # Site Admin

FIG1 = ('<figure class="article-fig" style="margin-top:1rem">'
        '<img src="https://owlman.info/assets/img/%s/%s" alt=""></figure>')
FIG2 = ('<figure class="article-fig">'
        '<img src="/assets/img/%s/v1/%s" alt="" loading="lazy"></figure>')

HERO = {
    1: "part1-hero.jpg",
    2: "part2-userbase.jpg",
    3: "part3-uses.jpg",
    4: "part4-alternatives.jpg",
    5: "part5-boot-chain.jpg",
    6: "part6-failures.jpg",
    7: "part7-grub.jpg",
    8: "part8-versions.jpg",
    9: "part9-race.jpg",
    10: "part10-wayout.jpg",
}

HOMETEXT = {
    1: "A Cumulus switch reboots and stops at grub>. Nothing forwards, nothing answers on the management network, and the fix lives on a serial console. The cause was a routine image command racing a monitoring read of the image inventory — issue #5376220, 5.18.x, no fixed version.",
    2: "Cumulus lives where the switch is a server: cloud fabrics, enterprise leaf-spine, colocation and edge POPs. The install base is defined less by a customer count than by a deployment style — few people, many switches, heavy automation, and often no console server within driving distance.",
    3: "A leaf is a first-hop router, a tenant boundary, a route-reflector client, a storage gateway and the management path to itself. One grub> prompt stops all of them at once, and none of them restarts on its own.",
    4: "Cumulus wins on cost, Linux operations and automation. EOS, NX-OS and Junos win on accountability; SONiC wins on openness and loses on integration. The alternative nobody puts in the comparison table is a console server.",
    5: "ONIE finds an installer or a NOS. GRUB reads one text file to decide which kernel and initrd on which partition become the switch. boot-next edits that file. Nothing in the chain validates it afterwards.",
    6: "Cumulus's own release notes document several ways to land at grub>: a clock past 2038, a UEFI update-grub, a boot-next that times out, an upgrade that is really an ONIE reinstall. Each one is a rung. #5376220 is the rung with no operator mistake in it.",
    7: "A bootloader configuration is rewritten while a monitoring agent reads it. The file ends up truncated or interleaved, the command reports success, and the switch stops at grub> at the next reboot. There is no lock, no atomic replace, no post-write check and no fallback entry.",
    8: "The corpus records #5376220 against 5.18.x with an empty fixed column. A live check of the 5.18 release notes finds no row for the issue at all — no fix, no fixed version and no changelog line. Absence is not a repair.",
    9: "The command succeeds. The switch forwards for three weeks. Then a maintenance reboot stops at grub>, the monitoring system reports node down, and the only useful evidence is on the partition that will not mount.",
    10: "There is no patch. There is a sequence: silence the reader, run the command, prove the file parses, prove it points at the slot you meant, and only then reboot — with a console path you have already tested.",
}


def build_story(part_no: int) -> dict:
    path = os.path.join(SRC, f"part-{part_no:02d}.md")
    with open(path, encoding="utf-8") as fh:
        text = fh.read()

    fm = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    meta = dict(re.findall(r'^(\w+):\s*"?(.*?)"?\s*$', fm.group(1), re.M))
    body = text[fm.end():]

    body = re.sub(r"^# .*$\n", "", body, count=1, flags=re.M)
    body = re.sub(r"!\[[^\]]*\]\(images/[^)]+\)\n?", "", body, count=1)

    html = markdown.markdown(body, extensions=["tables", "fenced_code", "sane_lists", "nl2br"])

    fig1 = FIG1 % (PRODUCT, HERO[part_no])
    fig2 = FIG2 % (PRODUCT, f"part{part_no}.jpg")
    mnext = re.search(r"<p><strong>Next:", html)
    if mnext:
        html = html[:mnext.start()] + fig2 + "\n" + html[mnext.start():]
    else:
        html = html + "\n" + fig2

    bodytext = (fig1 + "\n" + html).strip()
    hometext = " ".join(HOMETEXT[part_no].split())

    print(f"part-{part_no:02d}: slug={meta['slug']} bodychars={len(bodytext)}")

    return {
        "title": meta["title"],
        "slug": meta["slug"],
        "hometext": hometext,
        "bodytext": bodytext,
        "status": "published",
        "comments_enabled": 1,
        "counter": 0,
        "rating_sum": 0,
        "rating_count": 0,
        "language": "en",
        "category_id": 413,
        "legacy_id": None,
        "author_name": "Site Admin",
    }


stories = [build_story(n) for n in range(1, 11)]

js = """const now = new Date();
const topic = ObjectId("%s");
const user = ObjectId("%s");
const stories = %s;
let inserted = 0, updated = 0;
for (const s of stories) {
  s.topic_id = topic; s.user_id = user; delete s._id;
  s.published_at = new Date(now); s.created_at = new Date(); s.updated_at = new Date();
  const r = db.stories.updateOne({slug: s.slug}, {$set: s}, {upsert: true});
  if (r.upsertedCount) inserted++; else if (r.modifiedCount) updated++;
}
print("inserted=" + inserted + " modified=" + updated);
""" % (TOPIC_ID, USER_ID, json.dumps(stories, indent=1))

out = "/home/sardius/.hermes/cache/scratch/cumulus-5376220-ingest.js"
with open(out, "w", encoding="utf-8") as fh:
    fh.write(js)
print("Wrote", out, "(", len(js), "bytes )")
