#!/usr/bin/env python3
"""Build the Anamnesis Edition EPUB of *The Enneads* of Plotinus, translated from the Greek by Stephen MacKenna
(the Library of Philosophical Translations, five volumes: London, Philip Lee Warner, publisher to the Medici Society,
1917 and 1921; the Medici Society, 1924, 1926 and 1930, the last with B. S. Page).

    python3 scripts/build_epub.py      # writes build/The Enneads.epub

Sources, all made from free readings of the scans and settled on the scans themselves (docs/plan.md):
  proofreading/text-final.md      the text of the five volumes, page by page (scripts/layout.py, notes.py,
                                  find_italics.py); its markup is described in scripts/layout.py
  proofreading/about.html         the note on the text

Page numbers: the `<!-- Page N -->` markers are pages of the scan PDFs, each volume's after the first with 1000 more
for each (scripts/volumes.py). A page is labelled with its volume, i.1 to v.254, as the printed page of that volume
(reconcile.printed_page). Volume IV's scan lacks the leaf of pp. 2-3, which is set from the Toronto copy with its own
markers ({page N}). The preliminary pages (series title, dedication, title page, the note of the edition's size and the
contents), which the book leaves unnumbered, are set again as each volume's opening page, without markers.
"""
import html
import re
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout  # noqa: E402
import reconcile  # noqa: E402
import text as page_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "proofreading" / "text-final.md"
ABOUT = ROOT / "proofreading" / "about.html"
COVER = ROOT / "artwork" / "cover.jpg"
CSS = Path(__file__).resolve().parent / "book.css"
OUT = ROOT / "build" / "The Enneads.epub"
BOOK_ID = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "reader-edition/the-enneads/1917-1930"))

# The Anamnesis Edition: its number (raise it for each release) and who prepared it
EDITION, EDITION_YEAR, EDITOR = "1.0", "2026", "Daniel Stout II"
REPO = "https://github.com/djstout/the-enneads"
SCANS = ["https://archive.org/details/plotinusethicalt0001step", "https://archive.org/details/plotinuspsychicp0002step",
         "https://archive.org/details/plotinusonnature0003step", "https://archive.org/details/plotinusdivinemi0004step",
         "https://archive.org/details/plotinusononegoo0005step"]

VOL = ["I", "II", "III", "IV", "V"]
ORDINAL = ["First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth", "Ninth"]
GAELIC = ["Do ċum glóire Dé ⁊ onóra na h-Éireann,", "i nDoṁnaċ-Broc Baile-Áṫa-Cliaṫ dom,"]

# Each volume's preliminary pages, as printed: (year, title, the rest of the title page, imprint, dedication)
VOLUMES = [
    ("1917", "The Ethical Treatises",
     "Being the Treatises of the First Ennead with Porphyry’s Life of Plotinus, and the Preller-Ritter Extracts forming "
     "a Conspectus of the Plotinian System",
     "Philip Lee Warner, Publisher to the Medici Society, Limited · 7 Grafton St. London, W. 1 · 1917",
     [*GAELIC, "Stiofán mac-Enna. Nodlaig 1916."]),
    ("1921", "Psychic and Physical Treatises", "Comprising the Second and Third Enneads",
     "Philip Lee Warner, Publisher to the Medici Society, Limited · 7 Grafton St. London, W. 1 · 1921",
     [*GAELIC, "Stiofán mac-Enna. Nodlaig 1916."]),
    ("1924", "On the Nature of the Soul", "Being the Fourth Ennead",
     "The Medici Society, Limited · 7 Grafton St. London, W. 1 · Also at Boston, U.S.A. · 1924",
     [GAELIC[0], "Stiofán mac-Enna."]),
    ("1926", "The Divine Mind", "Being the Treatises of the Fifth Ennead",
     "The Medici Society, Limited · 7 Grafton St. London, W. 1 · Also at Boston, U.S.A. · 1926",
     [GAELIC[0], "Stiofán mac-Enna."]),
    ("1930", "On the One and Good", "Being the Treatises of the Sixth Ennead",
     "London: The Medici Society, Ltd. · Boston: Hale, Cushman &amp; Flint · MCMXXX",
     [GAELIC[0], "Stiofán mac-Enna."]),
]

# The book's divisions as printed: (volume, Ennead, the number of its tractates)
ENNEADS = [(1, 1, 9), (2, 3, 9), (2, 2, 9), (3, 4, 9), (4, 5, 9), (5, 6, 9)]


def volume_of(pdf):
    return reconcile.volume(pdf) // 1000 + 1


def page_label(pdf, printed=None):
    v = volume_of(pdf)
    if printed is None:
        printed = 1 if pdf == 3013 else reconcile.printed_page(pdf)
    return f"{VOL[v - 1].lower()}.{printed}"


def page_order(label):
    v, p = label.split(".")
    return [x.lower() for x in VOL].index(v), int(p)


# ---------------------------------------------------------------------------------------------------------------
# Typesetting
# ---------------------------------------------------------------------------------------------------------------

PB_OPEN, PB_CLOSE = "\x03", "\x04"


def pb(label):
    return (f'<span class="pb" id="p{label}" epub:type="pagebreak" role="doc-pagebreak" '
            f'aria-label="Page {label}" title="Page {label}"></span>')


def small_caps(s):
    """Words the book sets in capitals as small capitals; a numeral (XI, LXX) stays as it is."""
    def sc(m):
        w = m.group(0)
        if re.fullmatch(r"[IVXLC]+", w):
            return w
        return f'<span class="sc">{w[0] + w[1:].lower()}</span>'
    return re.sub(r"(?<![\w&;])[A-ZÄÖÜÉ][A-ZÄÖÜÉ’]*[A-ZÄÖÜÉ](?![\w’])|(?<![\w&;])[A-Z](?=’S\b)", sc, s)


def typeset(s, refs=None):
    """Escape, then italics (*...*), capitals, page markers and note references ([^n])."""
    if s.count("*") % 2:
        sys.exit(f"unbalanced italics: {s[:120]!r}")
    s = html.escape(s, quote=False)
    s = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", s)
    s = small_caps(s)
    s = re.sub(r"[ \t]{2,}", " ", s).strip()
    s = re.sub(PB_OPEN + r"([^" + PB_CLOSE + r"]+)" + PB_CLOSE, lambda m: pb(m.group(1)), s)
    s = re.sub(r"\[\^(\d+)\]", (lambda m: refs(int(m.group(1)))) if refs else (lambda m: ""), s)
    return s


def unmarked(s):
    """A heading without its page markers and note references, its italics kept."""
    return re.sub(r"\[\^\d+\]|" + PB_OPEN + "[^" + PB_CLOSE + "]*" + PB_CLOSE, "", s)


def plain(s):
    """A heading for the contents and the tab: no marks, notes or asterisks."""
    return unmarked(s).replace("*", "")


# ---------------------------------------------------------------------------------------------------------------
# The text: sections and their blocks
# ---------------------------------------------------------------------------------------------------------------

class Section:
    def __init__(self, kind, first, title, file, volume, ennead=None, number=None):
        self.kind, self.first, self.title, self.file = kind, first, title, file
        self.volume, self.ennead, self.number = volume, ennead, number
        self.marks = ""
        self.subtitles = []
        self.blocks = []          # [kind, text] or [kind, [lines]]


ALL_NOTES = {}    # n: (text, page label)
USED = []


def load_pages():
    """The text's pages, and an empty page for each the text has none for (a blank, or a page of the printer's or a
    library's marks), so that its marker goes with what follows."""
    t = TEXT.read_text(encoding="utf-8")
    pages = {int(n): [x for x in b.split("\n") if x.strip()]
             for n, b in re.findall(r"<!-- Page (\d+) -->\n(.*?)(?=<!-- Page |\Z)", t, re.S)}
    for base in (0, 1000, 2000, 3000, 4000):
        mine = [p for p in pages if reconcile.volume(p) == base]
        for p in range(min(mine), max(mine) + 1):
            pages.setdefault(p, [])
    return pages


FILES = {"Porphyry": "porphyry.xhtml", "Bibliography": "explanatory-matter.xhtml", "The Preller": "conspectus.xhtml",
         "Note on the Order": "note-on-the-order.xhtml"}


def slug(title):
    return next((f for k, f in FILES.items() if title.startswith(k)), None) or \
        re.sub(r"[^a-z0-9]+", "-", plain(title).lower()).strip("-")[:40] + ".xhtml"


def sections_from_text(pages, words):
    secs = []
    sec = None
    pending = []                  # page labels not yet placed
    ennead = None
    vol = 0

    def mark():
        nonlocal pending
        s = "".join(f"{PB_OPEN}{l}{PB_CLOSE}" for l in pending)
        pending = []
        return s

    def new(s, marked=True):
        nonlocal sec
        sec = s
        if marked:
            sec.marks = mark()
        secs.append(sec)

    def add_line(line, pdf):
        m = re.match(r"\{page (\d+)\}$", line)
        if m:                      # a page of the Toronto copy's leaf, set in its place (Vol. IV, pp. 2-3)
            pending.append(page_label(pdf, int(m.group(1))))
            return
        line = re.sub(r"\{page (\d+)\} ", lambda m: f"{PB_OPEN}{page_label(pdf, int(m.group(1)))}{PB_CLOSE}", line)
        m = re.match(r"\{section\} (\d+)$", line)
        if m:
            sec.blocks.append(["section", mark() + m.group(1)])
            return
        m = re.match(r"\{subtitle\} (.+)", line)
        if m:
            sec.subtitles.append(mark() + m.group(1))
            return
        m = re.match(r"\{center\} (.+)", line)
        if m:
            sec.blocks.append(["centre", mark() + m.group(1)])
            return
        m = re.match(r"\{tr\} (.+)", line)
        if m:
            cells = [c.strip() for c in m.group(1).split("|")]
            if sec.blocks and sec.blocks[-1][0] == "table" and len(sec.blocks[-1][1][-1]) == len(cells):
                sec.blocks[-1][1].append(cells)
            else:
                sec.blocks.append(["table", [cells]])
            if pending:
                sys.exit(f"page {pdf}: a page marker in a table")
            return
        m = re.match(r"(#{2,4}) (.+)", line)
        if m:
            sec.blocks.append([f"h{len(m.group(1))}", mark() + m.group(2)])
            return
        m = re.match(r"\[\^(\d+)\]: (.+)", line)
        if m:
            n = int(m.group(1))
            if n in ALL_NOTES:
                sys.exit(f"note {n} twice")
            ALL_NOTES[n] = (m.group(2), page_label(pdf))
            return
        if line.startswith("| "):
            if sec.blocks and sec.blocks[-1][0] == "poem":
                sec.blocks[-1][1].append(mark() + line[2:])
            else:
                sec.blocks.append(["poem", [mark() + line[2:]]])
            return
        if line.startswith("+ "):
            prev = sec.blocks[-1] if sec.blocks else None
            if prev is None or prev[0] != "p":
                sys.exit(f"page {pdf}: a line carries on, but nothing is open: {line[:60]!r}")
            rest = line[2:]
            joined = layout.join_lines(prev[1], rest, words)
            cut = len(joined) - len(rest)
            if joined.endswith(rest) and prev[1].endswith("-") and cut == len(prev[1]) - 1:
                cut += re.match(r"[^\s]*", rest).end()          # after the word the page broke
            prev[1] = joined[:cut] + mark() + joined[cut:]
            return
        if re.match(r"[{#>]|\[\^", line):
            sys.exit(f"page {pdf}: markup not understood: {line[:60]!r}")
        sec.blocks.append(["p", mark() + line])

    for pdf in sorted(pages):
        v = volume_of(pdf)
        if v != vol:              # a volume's opening: its preliminary pages, set again
            vol = v
            new(Section("volume", pdf, f"Volume {VOL[v - 1]}: {VOLUMES[v - 1][1]}", f"volume{v}.xhtml", v),
                marked=False)
        pending.append(page_label(pdf))
        for line in pages[pdf]:
            m = re.match(r"# The (\w+) Ennead$", line)
            if m:
                ennead = ORDINAL.index(m.group(1)) + 1
                new(Section("ennead", pdf, f"The {m.group(1)} Ennead", f"ennead{ennead}.xhtml", v, ennead))
                continue
            m = re.match(r"## (\w+) Tractate: (.+)", line)
            if m and ennead:
                k = ORDINAL.index(m.group(1)) + 1
                new(Section("tractate", pdf, m.group(2), f"e{ennead}-{k}.xhtml", v, ennead, k))
                continue
            m = re.match(r"#{1,2} (Acknowledgements?)$", line)
            if m:
                ennead = None
                new(Section("back", pdf, m.group(1), f"acknowledgements{v}.xhtml", v))
                continue
            m = re.match(r"# (.+)", line)
            if m:
                ennead = None
                new(Section("matter", pdf, m.group(1), slug(m.group(1)), v))
                continue
            add_line(line, pdf)
    if pending:
        sys.exit(f"page markers with nowhere to go: {pending}")
    return secs


def page_doc(title, body):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head>
  <meta charset="UTF-8"/>
  <title>{html.escape(title)}</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body>
{body}
</body>
</html>
"""


def header(h, kicker=None, marks="", subtitles=()):
    out = '<div class="chapter-header">'
    if kicker:
        out += f'<p class="chapter-kicker">{marks}{kicker}</p>'
    out += f'<h1 class="chapter-title">{"" if kicker else marks}{h}</h1>'
    for s in subtitles:
        out += f'<p class="chapter-subtitle">{s}</p>'
    return out + '<p class="chapter-fleuron" aria-hidden="true">❦</p></div>'


class Notes:
    """A section's notes, numbered through it, each giving its page."""

    def __init__(self):
        self.used = []

    def ref(self, n):
        if n not in ALL_NOTES:
            sys.exit(f"reference {n} but no such note")
        if n in USED or n in self.used:
            sys.exit(f"note {n} referred to twice")
        self.used.append(n)
        k = len(self.used)
        return (f'<a class="fn-ref" id="fnref-{k}" href="#fn-{k}" epub:type="noteref" role="doc-noteref">'
                f'<sup>{k}</sup></a>')

    def html(self):
        if not self.used:
            return ""
        rows = []
        for k, n in enumerate(self.used, 1):
            t, label = ALL_NOTES[n]
            back = f'<a class="fn-back" href="#fnref-{k}" title="Back to the text">{k}</a> '
            rows.append(f'<aside class="footnote" epub:type="footnote" role="doc-footnote" id="fn-{k}"><p>'
                        f'{back}{typeset(t)} <span class="fn-page">(p. {label})</span></p></aside>')
        return ('<section class="footnotes" epub:type="footnotes" role="doc-endnotes">'
                '<h2 class="footnotes-heading">Notes</h2>' + "\n".join(rows) + "</section>")


def body_html(sec, notes):
    out = []
    opening = True
    for b in sec.blocks:
        kind = b[0]
        if kind == "section":
            n = unmarked(b[1])
            out.append(f'<h2 class="section-number" id="s{n}">{typeset(b[1])}</h2>')
        elif kind in ("h2", "h3", "h4"):
            cls = {"h2": "section-heading", "h3": "subheading", "h4": "subheading minor"}[kind]
            tag = {"h2": "h2", "h3": "h3", "h4": "h4"}[kind]
            out.append(f'<{tag} class="{cls}">{typeset(b[1], notes.ref)}</{tag}>')
        elif kind == "centre":
            out.append(f'<p class="centre">{typeset(b[1], notes.ref)}</p>')
        elif kind == "p":
            t = typeset(b[1], notes.ref)
            out.append(f'<p class="first">{t}</p>' if opening else f"<p>{t}</p>")
        elif kind == "poem":
            out.append('<div class="poem">' + "".join(f'<p class="line">{typeset(l, notes.ref)}</p>' for l in b[1])
                       + "</div>")
        elif kind == "table":
            rows = "".join("<tr>" + "".join(f"<td>{typeset(c)}</td>" for c in r) + "</tr>" for r in b[1])
            out.append(f'<div class="table-wrap"><table class="order-table">{rows}</table></div>')
        opening = kind in ("section", "h2", "h3", "h4", "centre", "poem", "table")
    return out


def doc_title(sec):
    if sec.kind == "tractate":
        return f"{ORDINAL[sec.ennead - 1]} Ennead, {ORDINAL[sec.number - 1]} Tractate: {plain(sec.title)}"
    return plain(sec.title)


def volume_doc(sec):
    year, title, sub, imprint, dedication = VOLUMES[sec.volume - 1]
    by = "Stephen MacKenna and B. S. Page" if sec.volume == 5 else "Stephen MacKenna"
    return page_doc(doc_title(sec), f"""<div class="title-page volume-page">
  <p class="edition-tag">The Library of Philosophical Translations · Volume {VOL[sec.volume - 1]}</p>
  <h1 class="book-title">Plotinus</h1>
  <p class="book-subtitle">{title}</p>
  <p class="colophon-small">{sub}</p>
  <hr class="ornament-rule"/>
  <p class="book-by">Translated from the Greek by</p>
  <p class="book-author">{by}</p>
  <p class="colophon-small">{imprint}</p>
</div>
<div class="dedication-page gaelic" lang="ga" xml:lang="ga">
{"".join(f'<p class="{"right" if k == len(dedication) - 1 else "centre"}">{l}</p>' for k, l in enumerate(dedication))}
</div>
<p class="colophon-note">Of this Edition 1000 copies have been printed on pure rag paper.</p>""")


def ennead_doc(sec):
    head = (f'<div class="part-header solo"><p class="part-number">{typeset(sec.marks)}Volume {VOL[sec.volume - 1]}</p>'
            f'<h1 class="part-title">{html.escape(sec.title)}</h1></div>')
    return page_doc(sec.title, head + "\n".join(body_html(sec, Notes())))


def section_doc(sec):
    if sec.kind == "volume":
        return volume_doc(sec)
    if sec.kind == "ennead":
        return ennead_doc(sec)
    notes = Notes()
    kicker = (f"The {ORDINAL[sec.ennead - 1]} Ennead · {ORDINAL[sec.number - 1]} Tractate"
              if sec.kind == "tractate" else None)
    head = header(typeset(sec.title, notes.ref), kicker, typeset(sec.marks), [typeset(s) for s in sec.subtitles])
    body = body_html(sec, notes)
    foot = notes.html()
    USED.extend(notes.used)
    return page_doc(doc_title(sec), head + "\n".join(body) + foot)


def title_page():
    return page_doc("The Enneads", f"""<div class="title-page" epub:type="titlepage">
  <p class="edition-tag">1917–1930 · Anamnesis Edition</p>
  <h1 class="book-title">The Enneads</h1>
  <p class="book-subtitle">The Six Enneads in Five Volumes, with Porphyry’s Life of Plotinus</p>
  <hr class="ornament-rule"/>
  <p class="book-by">By</p>
  <p class="book-author">Plotinus</p>
  <p class="colophon-small">Translated from the Greek by Stephen MacKenna</p>
  <p class="colophon-small">(the Sixth Ennead by Stephen MacKenna and B. S. Page)</p>
  <p class="colophon-small">The Library of Philosophical Translations · London: Philip Lee Warner, Publisher to the
  Medici Society, 1917–1921 · The Medici Society, 1924–1930</p>
  <p class="colophon-small">Anamnesis Edition {EDITION} · Prepared by {EDITOR}</p>
</div>""")


def name_of(s):
    if s.kind == "tractate":
        return f"{ORDINAL[s.number - 1]} Tractate: {typeset(unmarked(s.title))}"
    if s.kind == "volume":
        return f"Title Page and Dedication"
    return typeset(unmarked(s.title))


def first_label(s):
    m = re.search(PB_OPEN + "([^" + PB_CLOSE + "]+)" + PB_CLOSE, s.marks)
    return m.group(1) if m else None


def contents_page(secs):
    """The Contents: each volume, its Enneads with their tractates, and its other matter, each with its page."""
    rows = []
    for v in range(1, 6):
        year, title = VOLUMES[v - 1][:2]
        rows.append(f'<h2 class="toc-group">Volume {VOL[v - 1]}: {title} ({year})</h2><ul class="toc-list">')
        open_ennead = False
        for s in secs:
            if s.volume != v:
                continue
            label = first_label(s)
            pg = f' <span class="toc-pg">p. {label}</span>' if label else ""
            if s.kind == "ennead":
                if open_ennead:
                    rows.append("</ul></li>")
                rows.append(f'<li><a href="{s.file}"><b>{html.escape(s.title)}</b></a>{pg}<ul class="toc-list">')
                open_ennead = True
                continue
            if s.kind != "tractate" and open_ennead:
                rows.append("</ul></li>")
                open_ennead = False
            rows.append(f'<li><a href="{s.file}">{name_of(s)}</a>{pg}</li>')
        if open_ennead:
            rows.append("</ul></li>")
        rows.append("</ul>")
    rows.append('<h2 class="toc-group">Anamnesis Edition</h2><ul class="toc-list">'
                '<li><a href="about.xhtml">About This Edition</a></li></ul>')
    return page_doc("Contents", header("Contents") + "\n".join(rows))


def nav_doc(secs, page_targets):
    toc = ['<li><a href="title.xhtml">Title Page</a></li>', '<li><a href="contents.xhtml">Contents</a></li>']
    for v in range(1, 6):
        items, sub = [], None
        for s in secs:
            if s.volume != v:
                continue
            name = html.escape(plain(re.sub(r"<[^>]+>", "", name_of(s))) if s.kind != "tractate" else
                               f"{ORDINAL[s.number - 1]} Tractate: {plain(s.title)}")
            if s.kind == "ennead":
                sub = []
                items.append([f'<li><a href="{s.file}">{html.escape(s.title)}</a>', sub])
            elif s.kind == "tractate":
                sub.append(f'<li><a href="{s.file}">{name}</a></li>')
            else:
                sub = None
                items.append([f'<li><a href="{s.file}">{name}</a>', None])
        lis = "".join(h + (f"<ol>{''.join(c)}</ol>" if c else "") + "</li>" for h, c in items)
        first = next(s.file for s in secs if s.volume == v)
        toc.append(f'<li><a href="{first}">Volume {VOL[v - 1]}: {VOLUMES[v - 1][1]}</a><ol>{lis}</ol></li>')
    toc.append('<li><a href="about.xhtml">About This Edition</a></li>')
    plist = "\n".join(f'<li><a href="{f}#p{l}">{l}</a></li>' for l, f in page_targets)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head><meta charset="UTF-8"/><title>Contents</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<nav epub:type="toc" id="toc"><h1>Contents</h1><ol>
{chr(10).join(toc)}
</ol></nav>
<nav epub:type="page-list" id="page-list" hidden="hidden"><h1>Pages</h1><ol>
{plist}
</ol></nav>
<nav epub:type="landmarks" id="landmarks" hidden="hidden"><h1>Landmarks</h1><ol>
<li><a epub:type="titlepage" href="title.xhtml">Title Page</a></li>
<li><a epub:type="toc" href="contents.xhtml">Contents</a></li>
<li><a epub:type="bodymatter" href="{secs[1].file}">Porphyry’s Life of Plotinus</a></li>
</ol></nav>
</body>
</html>
"""


def edition_credit():
    return (f'<h2 class="section-heading">This Edition</h2>'
            f'<p class="first">Anamnesis Edition {EDITION}, {EDITION_YEAR}. Prepared by {EDITOR}.</p>'
            f'<p>The latest version, the scans it was made from and the scripts that build it are at '
            f'<a href="{REPO}">{REPO.removeprefix("https://")}</a>, where you can also report a mistake.</p>')


def about_page():
    body = ABOUT.read_text(encoding="utf-8") if ABOUT.exists() else ""
    return page_doc("About This Edition", header("About This Edition") + body + edition_credit())


def opf(files, images):
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    items = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
             '<item id="css" href="style.css" media-type="text/css"/>']
    for f in files:
        items.append(f'<item id="x-{Path(f).stem}" href="{f}" media-type="application/xhtml+xml"/>')
    for img in images:
        props = ' properties="cover-image"' if img == "cover.jpg" else ""
        items.append(f'<item id="img-{Path(img).stem}" href="images/{img}" media-type="image/jpeg"{props}/>')
    spine = "\n".join(f'<itemref idref="x-{Path(f).stem}"/>' for f in files)
    sources = "\n".join(f"<dc:source>{s}</dc:source>" for s in SCANS)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{BOOK_ID}</dc:identifier>
<dc:title>The Enneads</dc:title>
<dc:creator id="author">Plotinus</dc:creator>
<dc:contributor id="translator">Stephen MacKenna</dc:contributor>
<meta refines="#translator" property="role" scheme="marc:relators">trl</meta>
<dc:contributor id="translator2">B. S. Page</dc:contributor>
<meta refines="#translator2" property="role" scheme="marc:relators">trl</meta>
<dc:contributor id="editor">{EDITOR}</dc:contributor>
<meta refines="#editor" property="role" scheme="marc:relators">edt</meta>
<dc:language>en</dc:language>
<dc:date>1917</dc:date>
<dc:publisher>Anamnesis Edition</dc:publisher>
<dc:description>The whole of Plotinus in Stephen MacKenna's translation, the one that made the Enneads an English classic: all six Enneads, with Porphyry's Life of Plotinus, MacKenna's Bibliography and Explanatory Matter and the Preller-Ritter extracts forming a conspectus of the Plotinian system. The five volumes of the first edition (London: Philip Lee Warner and the Medici Society, 1917–1930; the last with B. S. Page) in one book, rebuilt from scans, keeping the printed page numbers of every volume.</dc:description>
{sources}
<meta property="dcterms:modified">{modified}</meta>
<meta property="schema:accessMode">textual</meta>
<meta property="schema:accessModeSufficient">textual</meta>
<meta property="schema:accessibilityFeature">structuralNavigation</meta>
<meta property="schema:accessibilityFeature">printPageNumbers</meta>
<meta property="schema:accessibilityHazard">none</meta>
<meta property="schema:accessibilitySummary">Headings, numbered sections, and the printed page numbers of all five volumes.</meta>
<meta property="pageBreakSource">Plotinus, translated by Stephen MacKenna, the Medici Society, London, 1917–1930, 5 vols.</meta>
</metadata>
<manifest>
{chr(10).join(items)}
</manifest>
<spine>
{spine}
</spine>
</package>
"""


def check_structure(secs):
    bad = []
    for v, e, n in ENNEADS:
        got = [s.number for s in secs if s.kind == "tractate" and s.ennead == e]
        if got != list(range(1, n + 1)):
            bad.append(f"Ennead {e}: tractates {got}")
        if [s.volume for s in secs if s.kind == "ennead" and s.ennead == e] != [v]:
            bad.append(f"Ennead {e} not once in Volume {v}")
    for s in secs:
        if s.kind == "tractate":
            got = [int(unmarked(b[1])) for b in s.blocks if b[0] == "section"]
            if got and got != list(range(1, len(got) + 1)):
                bad.append(f"{s.file}: sections {got}")
    files = [s.file for s in secs]
    if len(set(files)) != len(files):
        bad.append(f"files twice: {sorted({f for f in files if files.count(f) > 1})}")
    if bad:
        sys.exit("the text is not the book's structure:\n  " + "\n  ".join(bad))


def main():
    raw = page_text.load()
    words = layout.unbroken_words(raw)
    pages = load_pages()
    secs = sections_from_text(pages, words)
    check_structure(secs)

    docs = {}
    if COVER.exists():
        with Image.open(COVER) as im:
            cw, ch = im.size
        docs["cover.xhtml"] = page_doc("Cover", f'<div class="cover"><img src="images/cover.jpg" alt="Cover" '
                                       f'width="{cw}" height="{ch}"/></div>')
    docs["title.xhtml"] = title_page()
    docs["contents.xhtml"] = contents_page(secs)
    for s in secs:
        docs[s.file] = section_doc(s)
    if sorted(USED) != sorted(ALL_NOTES):
        sys.exit(f"notes without a reference: {sorted(set(ALL_NOTES) - set(USED))}")
    docs["about.xhtml"] = about_page()

    page_targets = []
    for f, x in docs.items():
        page_targets += [(l, f) for l in re.findall(r'<span class="pb" id="p([^"]+)"', x)]
    page_targets.sort(key=lambda t: page_order(t[0]))
    labels = [l for l, _ in page_targets]
    if len(set(labels)) != len(labels):
        sys.exit(f"page markers in the book twice: {sorted({l for l in labels if labels.count(l) > 1})}")
    for v in range(5):            # each volume's pages run from 1 without a gap
        nums = [page_order(l)[1] for l in labels if page_order(l)[0] == v]
        if nums != list(range(1, len(nums) + 1)):
            sys.exit(f"Volume {VOL[v]}: pages {[n for n in range(1, max(nums) + 1) if n not in nums]} missing")

    files = list(docs)
    images = ["cover.jpg"] if COVER.exists() else []
    OUT.parent.mkdir(exist_ok=True)
    tmp = OUT.with_suffix(".tmp.epub")
    with zipfile.ZipFile(tmp, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>
""", compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/package.opf", opf(files, images), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/nav.xhtml", nav_doc(secs, page_targets), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/style.css", CSS.read_text(encoding="utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        for f, d in docs.items():
            z.writestr(f"OEBPS/{f}", d, compress_type=zipfile.ZIP_DEFLATED)
        for img in images:
            z.write(COVER, f"OEBPS/images/{img}", compress_type=zipfile.ZIP_STORED)
    tmp.replace(OUT)
    ntr = sum(s.kind == "tractate" for s in secs)
    nsec = sum(b[0] == "section" for s in secs for b in s.blocks)
    print(f"Built {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.1f} MB): {len(secs)} files of text, {ntr} "
          f"tractates, {nsec} numbered sections, {len(USED)} notes, {len(page_targets)} page markers")


if __name__ == "__main__":
    main()
