#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Export one contact's iMessage thread with imessage-exporter and trim it for LLM reading.

Exports to a new scratch dir, trims, checks that the trim lost no messages,
and prints where the output went.

Trimming drops: duplicated reply blocks, read receipts, attachment paths, link-preview
blurbs. It compresses: timestamps, sender names, tapbacks.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_NUM = {m: i + 1 for i, m in enumerate(MONTHS)}

TS = re.compile(
    r"^(?P<indent> *)"
    r"(?P<mon>Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) "
    r"(?P<day>\d{1,2}), (?P<year>\d{4}) +"
    r"(?P<h>\d{1,2}):(?P<m>\d{2}):(?P<s>\d{2}) (?P<ampm>[AP]M)"
    r"(?P<rest>.*)$"
)
TAPBACK = re.compile(
    r"^(?P<kind>Loved|Liked|Laughed|Emphasized|Questioned|Disliked|.{1,4}) by "
    r"(?P<who>Me|.+)$"
)
EDITED = re.compile(r"^Edited .+? later: (?P<text>.*)$")
ATTACH = re.compile(r"^/Users/\S*/(?:Attachments|StickerCache)/.+$")
DUP_MARK = "This message responded to an earlier message."
PREVIEW_NOISE = re.compile(r"^https?://\S+$")

REACT = {
    "Loved": "♥", "Liked": "+1", "Laughed": "haha",
    "Emphasized": "!!", "Questioned": "?", "Disliked": "-1",
}
KIND_EXT = {
    ".heic": "img", ".png": "img", ".jpg": "img", ".jpeg": "img",
    ".gif": "gif", ".caf": "audio", ".m4a": "audio", ".mp3": "audio",
    ".mov": "video", ".mp4": "video", ".pdf": "pdf",
}


class Msg:
    __slots__ = ("body", "dt", "dup", "indent", "sender", "taps")

    def __init__(self, dt, sender, indent):
        self.dt, self.sender, self.indent = dt, sender, indent
        self.body, self.taps, self.dup = [], [], False


def parse(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    msgs, cur, root, want_sender, in_taps = [], None, None, False, False
    i = 0
    while i < len(lines):
        line = lines[i]
        m = TS.match(line)
        if m and (not m["rest"].strip() or m["rest"].lstrip().startswith("(")):
            indent = len(m["indent"])
            dt = (int(m["year"]), MONTH_NUM[m["mon"]], int(m["day"]),
                  int(m["h"]) % 12 + (12 if m["ampm"] == "PM" else 0),
                  int(m["m"]), int(m["s"]))
            cur = Msg(dt, None, indent)
            if indent == 0:
                root = cur
            msgs.append(cur)
            want_sender, in_taps = True, False
            i += 1
            continue
        if cur is None:
            i += 1
            continue
        stripped = line.strip()
        if want_sender:
            cur.sender = stripped
            want_sender = False
            i += 1
            continue
        if not stripped:
            i += 1
            continue
        if stripped == "Tapbacks:":
            in_taps = True
            i += 1
            continue
        if stripped == DUP_MARK:
            cur.dup = True
            i += 1
            continue
        if in_taps:
            t = TAPBACK.match(stripped)
            if t:
                cur.taps.append((t["kind"], t["who"]))
                i += 1
                continue
            in_taps = False
        target = root if (cur.indent > 0 and not line.startswith(" ")) else cur
        if target is not None:
            target.body.append(stripped)
        i += 1
    return msgs


def render_body(msg):
    out = []
    for ln in msg.body:
        e = EDITED.match(ln)
        if e:
            if out:
                out[-1] = e["text"]
            else:
                out.append(e["text"])
            continue
        if ATTACH.match(ln):
            name = ln.rsplit("/", 1)[-1]
            ext = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
            out.append(f"[{KIND_EXT.get(ext, 'file')}: {name}]")
            continue
        m = TS.match(ln)
        if m and m["rest"].strip():
            ln = m["rest"].strip()
        out.append(ln)
    if out and PREVIEW_NOISE.match(out[0]) and len(out) > 2:
        out = out[:2]
    return out


def initials(senders):
    labels, used = {}, {"S"}
    for name in senders:
        if name == "Me":
            labels[name] = "S"
            continue
        stem = name.split()[0] if name.split() else name
        for n in range(1, len(stem) + 1):
            cand = stem[:n].capitalize()
            if cand not in used:
                break
        else:
            cand = stem
        used.add(cand)
        labels[name] = cand
    return labels


def trim(src, dst):
    msgs = parse(src)
    dups = sum(1 for m in msgs if m.dup)
    kept = [m for m in msgs if not m.dup and (m.body or m.taps)]
    empties = len(msgs) - dups - len(kept)

    labels = initials(sorted({m.sender for m in kept if m.sender}))
    lines, last_day = [], None
    for m in kept:
        y, mon, d, hh, mm, _ = m.dt
        day = f"{MONTHS[mon - 1]} {d}"
        stamp = ""
        if m.indent == 0:
            if day != last_day:
                lines.append(f"\n## {day}, {y}")
                last_day = day
        elif day != last_day:
            stamp = f"({day}) "
        who = labels.get(m.sender, "?")
        arrow = "> " + stamp if m.indent else ""
        body = render_body(m)
        taps = ""
        if m.taps:
            taps = " " + "".join(
                f"[{REACT.get(k, k)}{labels.get(w, w[:1])}]" for k, w in m.taps
            )
        head = f"{hh:02d}:{mm:02d} {who}: {arrow}"
        if not body:
            lines.append(head.rstrip() + taps)
            continue
        lines.append(head + body[0] + (taps if len(body) == 1 else ""))
        for extra in body[1:-1]:
            lines.append(f"        {extra}")
        if len(body) > 1:
            lines.append(f"        {body[-1]}{taps}")
    Path(dst).write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    return len(msgs), dups, empties, len(kept)


FILTERING = re.compile(r"Filtering for \d+ handles? across \d+ chatrooms?")
OUT_MSG = re.compile(r"^\d\d:\d\d ", re.MULTILINE)


def export(contact, since, until, dest):
    cmd = ["imessage-exporter", "-f", "txt", "-t", contact, "-o", str(dest), "--no-progress"]
    if since:
        cmd += ["-s", since]
    if until:
        cmd += ["-e", until]
    run = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if run.returncode:
        sys.exit(f"imessage-exporter failed (needs Full Disk Access, outside the sandbox):\n{run.stderr}")
    found = FILTERING.search(run.stdout + run.stderr)
    print(found[0] if found else "no 'Filtering for' line in exporter output")
    files = [p for p in dest.glob("*.txt") if "," not in p.name and p.name != "orphaned.txt"]
    if len(files) != 1:
        sys.exit(f"expected one 1:1 transcript, found {len(files)}; use a full name or a handle")
    return files[0]


def check(src, out, stats):
    _, dups, _, kept = stats
    marks = src.read_text(encoding="utf-8").count(DUP_MARK)
    written = len(OUT_MSG.findall(out.read_text(encoding="utf-8")))
    ok = marks == dups and written == kept
    print(f"control: {dups} reply duplicates dropped, {marks} marked; "
          f"{written} messages written, {kept} kept, {'ok' if ok else 'MISMATCH'}")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("contact", help="contact name, number or email (full name avoids matching other contacts)")
    ap.add_argument("--since", metavar="YYYY-MM-DD", help="first day included")
    ap.add_argument("--until", metavar="YYYY-MM-DD", help="first day excluded")
    ap.add_argument("--out-dir", type=Path, help="default: a new temp dir")
    args = ap.parse_args()
    dest = args.out_dir or Path(tempfile.mkdtemp(prefix="imsg-"))
    dest.mkdir(parents=True, exist_ok=True)
    src = export(args.contact, args.since, args.until, dest / "export")
    out = dest / "trimmed.md"
    stats = trim(src, out)
    print(f"{stats[0]} parsed, {stats[1]} duplicate-reply blocks, {stats[2]} empty, {stats[3]} kept")
    passed = check(src, out, stats)
    print(f"trimmed transcript: {out}")
    print(f"raw export: {dest / 'export'}")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
