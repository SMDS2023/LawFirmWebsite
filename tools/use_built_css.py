#!/usr/bin/env python3
"""Point every page at the ready-made Tailwind styles (assets/tw.css).

Pages used to download Tailwind's 126 KB script and build their styles in the
visitor's browser, which holds up the first view on a phone. This swaps that
script for one small stylesheet with the same rules, built by build_css.sh.

It also drops cdn.tailwindcss.com/typography@0.5.x. That address has never
existed as a version: it answers with a script that only prints an error.

Left alone: pages that set their own tailwind.config, because their extra rules
are not in the shared file. Safe to run again.
"""
import os
import re
from pathlib import Path

from ll_firstscreen import ROOT, all_pages

SCRIPT = re.compile(r'[ \t]*<script src="https://cdn\.tailwindcss\.com(?P<extra>/typography@0\.5\.x)?"></script>\r?\n?')


def switch(rel: str, html: str) -> str:
    """The page with the stylesheet in place of the script."""
    # The error-only script goes everywhere.
    html = SCRIPT.sub(lambda m: "" if m["extra"] else m[0], html)
    if re.search(r"tailwind\.config\s*=|text/tailwindcss", html) or not SCRIPT.search(html):
        return html
    html = SCRIPT.sub("", html)
    # 404.html is served at any depth, so its links start from the site root.
    href = "/assets/tw.css" if rel == "404.html" else os.path.relpath("assets/tw.css", os.path.dirname(rel) or ".")
    # Last in the head, where the script used to put its rules, so the same
    # rules win as before.
    newline = "\r\n" if "\r\n" in html else "\n"
    return re.sub(r"</head>", f'<link rel="stylesheet" href="{href}">{newline}</head>', html, count=1, flags=re.I)


if __name__ == "__main__":
    changed = 0
    for rel in all_pages():
        path: Path = ROOT / rel
        with path.open(encoding="utf-8", newline="") as f:
            old = f.read()
        new = switch(rel, old)
        if new != old:
            changed += 1
            with path.open("w", encoding="utf-8", newline="") as f:
                f.write(new)
    print(f"{changed} page(s) switched to assets/tw.css")
