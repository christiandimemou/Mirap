"""
Gestion des traductions de l'interface sans GNU gettext (Windows).

  python manage.py traductions --extract   # met à jour locale/en/LC_MESSAGES/django.po
  python manage.py traductions --compile   # génère django.mo (équivalent de compilemessages)
  python manage.py traductions --missing   # liste les textes non traduits

Les traductions déjà saisies dans le .po sont conservées à chaque extraction.
"""

import io
import tokenize
from pathlib import Path

import polib
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils.translation.template import templatize

APPS = ["core", "marches", "produits", "partenaires", "actualites", "mirap"]
FUNCS = {
    "_": ("msgid",), "gettext": ("msgid",), "gettext_lazy": ("msgid",), "gettext_noop": ("msgid",),
    "ngettext": ("msgid", "plural"), "ngettext_lazy": ("msgid", "plural"),
    "pgettext": ("ctx", "msgid"), "pgettext_lazy": ("ctx", "msgid"),
    "npgettext": ("ctx", "msgid", "plural"), "npgettext_lazy": ("ctx", "msgid", "plural"),
}


def _literal(tok):
    import ast

    try:
        value = ast.literal_eval(tok)
    except (ValueError, SyntaxError):
        return None
    return value if isinstance(value, str) else None


def extract_from_source(source, origin):
    """Repère les appels gettext(...) dont les arguments sont des chaînes littérales."""
    found = []
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return found
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.type == tokenize.NAME and tok.string in FUNCS and i + 1 < len(tokens) and tokens[i + 1].string == "(":
            prev = tokens[i - 1].string if i else ""
            if prev in (".", "def"):
                i += 1
                continue
            roles, args, j, current = FUNCS[tok.string], [], i + 2, []
            depth = 1
            while j < len(tokens) and depth:
                t = tokens[j]
                if t.string in "([{":
                    depth += 1
                elif t.string in ")]}":
                    depth -= 1
                    if depth == 0:
                        args.append(current)
                        break
                elif t.string == "," and depth == 1:
                    args.append(current)
                    current = []
                    j += 1
                    continue
                if t.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT):
                    current.append(t)
                j += 1
            values = {}
            for role, arg in zip(roles, args):
                # Seules les chaînes littérales (éventuellement concaténées) sont traduisibles
                if arg and all(a.type == tokenize.STRING for a in arg):
                    values[role] = "".join(filter(None, (_literal(a.string) for a in arg)))
                else:
                    values[role] = None
            if values.get("msgid"):
                found.append((values.get("ctx"), values["msgid"], values.get("plural"), f"{origin}:{tok.start[0]}"))
            i = j
        i += 1
    return found


class Command(BaseCommand):
    help = "Extrait et compile les traductions de l'interface (FR → EN) sans GNU gettext."

    def add_arguments(self, parser):
        parser.add_argument("--extract", action="store_true")
        parser.add_argument("--compile", action="store_true")
        parser.add_argument("--missing", action="store_true")
        parser.add_argument("--lang", default="en")

    def po_path(self, lang):
        path = Path(settings.BASE_DIR) / "locale" / lang / "LC_MESSAGES" / "django.po"
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def handle(self, *args, **opts):
        lang = opts["lang"]
        if opts["extract"]:
            self.extract(lang)
        if opts["missing"]:
            po = polib.pofile(str(self.po_path(lang)))
            for e in po.untranslated_entries():
                self.stdout.write(f"- {e.msgctxt + ' | ' if e.msgctxt else ''}{e.msgid!r}")
            self.stdout.write(f"{len(po.untranslated_entries())} non traduit(s) / {len(po)}")
        if opts["compile"]:
            path = self.po_path(lang)
            po = polib.pofile(str(path))
            po.save_as_mofile(str(path.with_suffix(".mo")))
            self.stdout.write(self.style.SUCCESS(f"Compile : {path.with_suffix('.mo')} ({po.percent_translated()} % traduit)"))

    def extract(self, lang):
        base = Path(settings.BASE_DIR)
        entries = {}

        def add(ctx, msgid, plural, ref):
            key = (ctx, msgid)
            e = entries.setdefault(key, {"plural": plural, "refs": []})
            e["plural"] = e["plural"] or plural
            e["refs"].append(ref)

        for tpl in sorted((base / "templates").rglob("*.html")) + sorted((base / "templates").rglob("*.txt")):
            src = templatize(tpl.read_text(encoding="utf-8"), origin=str(tpl))
            rel = tpl.relative_to(base).as_posix()
            # Ligne par ligne : une ligne non analysable ne fait pas perdre tout le fichier
            for lineno, line in enumerate(src.splitlines(), 1):
                for ctx, msgid, plural, _ref in extract_from_source(line + "\n", rel):
                    add(ctx, msgid, plural, f"{rel}:{lineno}")
        for app in APPS:
            for py in sorted((base / app).rglob("*.py")):
                if "migrations" in py.parts:
                    continue
                for item in extract_from_source(py.read_text(encoding="utf-8"), py.relative_to(base).as_posix()):
                    add(*item)

        path = self.po_path(lang)
        old = polib.pofile(str(path)) if path.exists() else None
        po = polib.POFile(wrapwidth=0)
        po.metadata = {
            "Project-Id-Version": "MIRAP",
            "Language": lang,
            "MIME-Version": "1.0",
            "Content-Type": "text/plain; charset=UTF-8",
            "Content-Transfer-Encoding": "8bit",
            "Plural-Forms": "nplurals=2; plural=(n != 1);",
        }
        for (ctx, msgid), data in sorted(entries.items(), key=lambda kv: (kv[0][1].lower(), kv[0][0] or "")):
            entry = polib.POEntry(msgid=msgid, msgctxt=ctx, occurrences=[(r, "") for r in data["refs"][:3]])
            entry.occurrences = [(r.rsplit(":", 1)[0], r.rsplit(":", 1)[1]) for r in data["refs"][:3]]
            if data["plural"]:
                entry.msgid_plural = data["plural"]
                entry.msgstr_plural = {0: "", 1: ""}
            if "%(" in msgid:
                entry.flags.append("python-format")
            prev = old.find(msgid, msgctxt=ctx) if old else None
            if prev:
                if data["plural"] and prev.msgstr_plural:
                    entry.msgstr_plural = prev.msgstr_plural
                else:
                    entry.msgstr = prev.msgstr
            po.append(entry)
        po.save(str(path))
        self.stdout.write(self.style.SUCCESS(f"{len(po)} textes extraits -> {path} ({len(po.untranslated_entries())} à traduire)"))
