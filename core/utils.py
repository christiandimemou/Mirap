"""Outils de mise en forme des contenus éditoriaux."""

import re

from django.utils.html import strip_tags
from django.utils.text import slugify

H2 = re.compile(r"<h2(?P<attrs>\s[^>]*)?>(?P<text>.*?)</h2>", re.S | re.I)
ID_ATTR = re.compile(r'\sid="([^"]+)"', re.I)


def add_heading_ids(html):
    """Ajoute un id à chaque <h2> et renvoie (html, sommaire) — sommaire = [(id, titre)]."""
    toc, used = [], set()

    def repl(match):
        attrs = match.group("attrs") or ""
        text = strip_tags(match.group("text")).strip()
        existing = ID_ATTR.search(attrs)
        if existing:
            anchor = existing.group(1)
        else:
            base = slugify(text) or "section"
            anchor, i = base, 2
            while anchor in used:
                anchor, i = f"{base}-{i}", i + 1
            attrs = f'{attrs} id="{anchor}"'
        used.add(anchor)
        toc.append((anchor, text))
        return f"<h2{attrs}>{match.group('text')}</h2>"

    return H2.sub(repl, html or ""), toc
