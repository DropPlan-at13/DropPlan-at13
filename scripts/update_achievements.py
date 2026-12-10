#!/usr/bin/env python3
"""Fetch a user's GitHub achievements and write them into README.md.

The badges go between <!-- ACHIEVEMENTS:START --> and <!-- ACHIEVEMENTS:END -->.
Badge images come straight from GitHub, so new achievements show up as soon
as GitHub awards them and this script runs again.
"""
import html
import os
import re
import sys
import urllib.request

USER = os.environ.get("GH_USER", "DropPlan-at13")
README = os.environ.get("README_PATH", "README.md")
START, END = "<!-- ACHIEVEMENTS:START -->", "<!-- ACHIEVEMENTS:END -->"
PER_ROW = 6

PAGES = [
    f"https://github.com/{USER}?tab=achievements",
    f"https://github.com/{USER}",
]


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (achievements-readme-updater)",
        "Accept": "text/html",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def parse(page):
    """Return [(name, image_url, tier_or_None)] in page order, no duplicates."""
    found, seen = [], set()
    for m in re.finditer(r'<img\b[^>]*\balt="Achievement:\s*([^"]+)"[^>]*>', page):
        tag, name = m.group(0), html.unescape(m.group(1)).strip()
        if name in seen:
            continue
        src = re.search(r'\bsrc="([^"]+)"', tag)
        if not src:
            continue
        # The tier label (x2, x3, x4) follows the image in the same badge.
        nxt = page[m.end(): m.end() + 800]
        nxt = nxt.split('alt="Achievement:')[0]
        tier = re.search(r'achievement-tier-label[^>]*>\s*(x\d+)\s*<', nxt)
        seen.add(name)
        found.append((name, html.unescape(src.group(1)), tier.group(1) if tier else None))
    return found


def render(badges):
    link = f"https://github.com/{USER}?tab=achievements"
    rows = [badges[i:i + PER_ROW] for i in range(0, len(badges), PER_ROW)]
    out = ["<table>"]
    for row in rows:
        out.append("  <tr>")
        for name, src, tier in row:
            label = f"{name} <b>{tier}</b>" if tier else name
            out.append(
                f'    <td align="center"><a href="{link}">'
                f'<img src="{src}" width="90" alt="{html.escape(name)}" title="{html.escape(name)}"/>'
                f"</a><br/><sub>{label}</sub></td>"
            )
        out.append("  </tr>")
    out.append("</table>")
    return "\n".join(out)


def main():
    badges = []
    for url in PAGES:
        try:
            badges = parse(fetch(url))
        except Exception as e:  # keep going with the next page
            print(f"Could not read {url}: {e}", file=sys.stderr)
        if badges:
            break

    if not badges:
        # Never wipe the README section because of a failed or changed page.
        print("No achievements found; README left unchanged.")
        return

    with open(README, encoding="utf-8") as f:
        text = f.read()
    if START not in text or END not in text:
        sys.exit(f"Markers {START} / {END} not found in {README}")

    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    new = f"{head}{START}\n{render(badges)}\n{END}{tail}"

    if new != text:
        with open(README, "w", encoding="utf-8") as f:
            f.write(new)
        print("README updated:", ", ".join(n + (f" {t}" if t else "") for n, _, t in badges))
    else:
        print("Achievements unchanged.")


if __name__ == "__main__":
    main()
