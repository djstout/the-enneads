#!/usr/bin/env python3
"""Build the Anamnesis Edition EPUB of *The Philosophy of Plotinus* (William Ralph Inge, the Gifford Lectures at
St. Andrews, 1917–1918; Longmans, Green and Co., London, 1918, in two volumes).

    python3 scripts/build_epub.py      # writes build/The Philosophy of Plotinus.epub

Sources, all made from free readings of the scans and settled on the scans themselves (docs/plan.md):
  proofreading/text-final.md      the text of both volumes, page by page (scripts/layout.py, notes.py, find_italics.py);
                                  its markup is described in scripts/layout.py
  proofreading/index.md           the two indexes, an entry to a line, keyed from the scan
  proofreading/about.html         the note on the text

Page numbers: the `<!-- Page N -->` markers are pages of the scan PDFs, Volume II's with 1000 added. A page is
labelled with its volume, as the index of each volume cites its own pages: i.185, ii.143; the preliminary pages i.vii,
ii.ix. Volume I's printed page is N - 22 from Lecture I (PDF 23, p. 1) and its roman page N - 6; Volume II's is N - 1016
and N - 1004. The publisher's list of the author's books (Vol. I, p. ii) is not part of the work and is left out.

Each volume has its own Syllabus of its lectures (the book's table of contents, with each lecture's argument) and its
own index; this edition keeps both, each in its volume's place, with the index's pages linked.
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
import text as page_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "proofreading" / "text-final.md"
INDEX_MD = ROOT / "proofreading" / "index.md"
ABOUT = ROOT / "proofreading" / "about.html"
COVER = ROOT / "artwork" / "cover.jpg"
CSS = Path(__file__).resolve().parent / "book.css"
OUT = ROOT / "build" / "The Philosophy of Plotinus.epub"
BOOK_ID = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "reader-edition/philosophy-of-plotinus/1918"))

# The Anamnesis Edition: its number (raise it for each release) and who prepared it
EDITION, EDITION_YEAR, EDITOR = "1.0", "2026", "Daniel Stout II"
REPO = "https://github.com/djstout/philosophy-of-plotinus"
SCANS = ["https://archive.org/details/philosophyofplot01inge", "https://archive.org/details/philosophyofplot02ingeuoft"]

ROMAN = ["", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv", "xvi",
         "xvii", "xviii", "xix", "xx", "xxi", "xxii", "xxiii", "xxiv"]
VOL1 = range(7, 293)          # i.i (the half-title) to i.270, the last page of the index
VOL2 = range(1005, 1270)      # ii.i to ii.253, the last page of the index
TITLE_PAGES = {"I": range(7, 11), "II": range(1005, 1009)}     # half-title, verso, title page, verso
INDEX_PAGES = {"I": range(287, 293), "II": range(1264, 1270)}  # (ii.248, the blank before the index, with it)

# The lectures, as the Syllabus of each volume gives them: (volume, numbers, the page the lecture begins on)
LECTURES = [("I", "I", "i.1"), ("I", "II, III", "i.25"), ("I", "IV, V", "i.71"), ("I", "VI, VII, VIII", "i.122"),
            ("I", "IX–XI", "i.200"), ("II", "XII, XIII", "ii.1"), ("II", "XIV–XVI", "ii.37"),
            ("II", "XVII, XVIII, XIX", "ii.104"), ("II", "XX, XXI", "ii.163"), ("II", "XXII", "ii.219")]

# A note's text where it is set otherwise than the reading gives it: the verse of ii.166 n. 1, a line to a line
NOTE_TEXT = {
    "475, v. 16-19. πάλλευκα δ’ ἔχων εἵματα φεύγω // γένεσίν τε βροτῶν καὶ νεκροθήκης οὐ χριμπτόμενος, τήν τ’ ἐμψύχων "
    "// βρῶσιν ἐδεστῶν πεφύλαγμαι. See":
        "475, v. 16–19." + "".join(layout.NOTE_LINE + "| " + l for l in (
            "πάλλευκα δ’ ἔχων εἵματα φεύγω", "γένεσίν τε βροτῶν καὶ νεκροθήκης", "οὐ χριμπτόμενος, τήν τ’ ἐμψύχων",
            "βρῶσιν ἐδεστῶν πεφύλαγμαι.")) + layout.NOTE_LINE + "See",
}


def page_label(pdf):
    if pdf in VOL1:
        return "i." + (ROMAN[pdf - 6] if pdf < 23 else str(pdf - 22))
    if pdf in VOL2:
        return "ii." + (ROMAN[pdf - 1004] if pdf < 1017 else str(pdf - 1016))
    return None


def page_order(label):
    vol, p = label.split(".")
    return (len(vol), 0 if p in ROMAN else 1, ROMAN.index(p) if p in ROMAN else int(p))


def lecture_slug(numbers):
    """lec01, lec02-03, lec09-11: a lecture file by its numbers."""
    nums = re.findall(r"[IVXL]+", numbers)
    v = [roman_value(nums[0]), roman_value(nums[-1])]
    return f"lec{v[0]:02d}" + (f"-{v[1]:02d}" if v[1] != v[0] else "")


def roman_value(r):
    v = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    return sum(-v[a] if i + 1 < len(r) and v[a] < v[r[i + 1]] else v[a] for i, a in enumerate(r))


# ---------------------------------------------------------------------------------------------------------------
# Typesetting
# ---------------------------------------------------------------------------------------------------------------

PB_OPEN, PB_CLOSE = "\x03", "\x04"
NOTE_LINE = layout.NOTE_LINE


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
    return re.sub(r"(?<![\w&;])[A-ZÄÖÜ][A-ZÄÖÜ’]*[A-ZÄÖÜ](?![\w’])", sc, s)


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
    def __init__(self, kind, first, number=None, title="", file="", volume="I"):
        self.kind, self.first, self.number, self.title, self.file, self.volume = kind, first, number, title, file, volume
        self.marks = ""
        self.subtitles = []
        self.word = ""
        self.blocks = []          # [kind, text] or [kind, [lines]]


USED = []
ALL_NOTES = {}    # n: (text, page label); each section takes those it refers to


def load_pages():
    """The text's pages, and an empty page for each the text has none for (a blank), so that its marker goes with
    what follows. The title pages and the indexes carry their own."""
    t = TEXT.read_text(encoding="utf-8")
    pages = {int(n): [x for x in b.split("\n") if x.strip()]
             for n, b in re.findall(r"<!-- Page (\d+) -->\n(.*?)(?=<!-- Page |\Z)", t, re.S)}
    skip = {p for r in [*TITLE_PAGES.values(), *INDEX_PAGES.values()] for p in r}
    for p in [*VOL1, *VOL2]:
        if p not in skip:
            pages.setdefault(p, [])
    return pages


def side_heading(t):
    """A lecture's side heading, which the book sets in italic but for its Greek: the italics of the reading (which
    are uneven) taken off, and every run of words outside parentheses set in italic."""
    t = t.replace("*", "")
    parts = re.split(r"(\([^)]*\))", t)
    return "".join(p if p.startswith("(") or not p.strip() else
                   re.sub(r"^(\s*)(.*?)(\s*)$", lambda m: f"{m.group(1)}*{m.group(2)}*{m.group(3)}", p) for p in parts)


def sections_from_text(pages, words):
    secs = []
    sec = None
    pending = []                  # page labels not yet placed
    volume = "I"

    def mark():
        nonlocal pending
        s = "".join(f"{PB_OPEN}{l}{PB_CLOSE}" for l in pending)
        pending = []
        return s

    def new(s):
        nonlocal sec
        sec = s
        sec.marks = mark()
        secs.append(sec)

    for pdf in sorted(pages):
        if pdf == 1009:           # Volume II: its title pages, and the epigraph that stands after them
            volume = "II"
            pending = [page_label(p) for p in TITLE_PAGES["II"]] + pending
            new(Section("volume", pdf, "II", "Volume II", "volume2.xhtml", "II"))
        if pdf == 1264:
            continue
        pending.append(page_label(pdf))
        for line in pages[pdf]:
            if line == "# Dedication":
                new(Section("front", pdf, title="Dedication", file="dedication.xhtml"))
                continue
            if line == "# Preface":
                new(Section("front", pdf, title="Preface", file="preface.xhtml"))
                continue
            m = re.match(r"# Syllabus of Lectures (.+)", line)
            if m:
                new(Section("syllabus", pdf, m.group(1), f"Syllabus of Lectures {m.group(1)}",
                            f"syllabus{len([s for s in secs if s.kind == 'syllabus']) + 1}.xhtml", volume))
                continue
            m = re.match(r"## (Lectures?) ([IVXL, –]+): (.+)", line)
            if m:
                new(Section("lecture", pdf, m.group(2), m.group(3), lecture_slug(m.group(2)) + ".xhtml", volume))
                sec.word = m.group(1)
                continue
            if line == "## Addenda":
                new(Section("back", pdf, title="Addenda", file="addenda.xhtml", volume=volume))
                continue
            m = re.match(r"\{subtitle\} (.+)", line)
            if m:
                sec.subtitles.append(mark() + m.group(1))
                continue
            m = re.match(r"### (.+)", line)
            if m:
                h = side_heading(m.group(1)) if sec.kind == "lecture" else m.group(1)
                sec.blocks.append(["section", mark() + h])
                continue
            m = re.match(r"\[\^(\d+)\]: (.+)", line)
            if m:
                n = int(m.group(1))
                if n in ALL_NOTES:
                    sys.exit(f"note {n} twice")
                ALL_NOTES[n] = (m.group(2), page_label(pdf))
                continue
            m = re.match(r"\{epigraph\} (.+)", line)
            if m:
                kind = "dedication" if sec.title == "Dedication" and pdf == 11 else "epigraph"
                if sec.blocks and sec.blocks[-1][0] == kind:
                    sec.blocks[-1][1].append(mark() + m.group(1))
                else:
                    sec.blocks.append([kind, [mark() + m.group(1)]])
                continue
            m = re.match(r"\{signature\} (.+)", line)
            if m:
                if sec.blocks and sec.blocks[-1][0] == "epigraph":
                    sec.blocks[-1][1].append(mark() + "\x01" + m.group(1))      # the epigraph's attribution
                elif sec.blocks and sec.blocks[-1][0] == "signature":
                    sec.blocks[-1][1].append(mark() + m.group(1))
                else:
                    sec.blocks.append(["signature", [mark() + m.group(1)]])
                continue
            if line.startswith("| "):
                if sec.blocks and sec.blocks[-1][0] == "poem":
                    sec.blocks[-1][1].append(mark() + line[2:])
                else:
                    sec.blocks.append(["poem", [mark() + line[2:]]])
                continue
            if line.startswith("+ "):
                prev = next((b for b in reversed(sec.blocks) if b[0] == "p"), None)
                if prev is None or sec.blocks[-1] is not prev:
                    sys.exit(f"page {pdf}: a line carries on, but nothing is open: {line[:60]!r}")
                rest = line[2:]
                joined = layout.join_lines(prev[1], rest, words)
                cut = len(joined) - len(rest)
                if joined.endswith(rest) and prev[1].endswith("-") and cut == len(prev[1]) - 1:
                    cut += re.match(r"[^\s]*", rest).end()          # after the word the page broke
                prev[1] = joined[:cut] + mark() + joined[cut:]
                continue
            if re.match(r"[{#\[>]", line):
                sys.exit(f"page {pdf}: markup not understood: {line[:60]!r}")
            sec.blocks.append(["p", mark() + line])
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
    """A section's notes. The book numbers them afresh on each page; this edition numbers them through each chapter,
    and gives the page of each."""

    def __init__(self):
        self.notes, self.used = ALL_NOTES, []

    def ref(self, n):
        if n not in self.notes:
            sys.exit(f"reference {n} but no such note")
        if n in self.used:
            sys.exit(f"note {n} referred to twice")
        self.used.append(n)
        k = len(self.used)
        return (f'<a class="fn-ref" id="fnref-{k}" href="#fn-{k}" epub:type="noteref" role="doc-noteref">'
                f'<sup>{k}</sup></a>')

    def body(self, t):
        """A note's text; its verse, after a line separator and a bar, a line to a line."""
        for old, new in NOTE_TEXT.items():
            t = t.replace(old, new)
        parts = t.split(NOTE_LINE)
        out = []
        for k, p in enumerate(parts):
            if p.startswith("| "):
                out.append(f'<span class="note-line">{typeset(p[2:], self.ref)}</span>')
            elif k:
                out.append(f'<span class="note-prose">{typeset(p, self.ref)}</span>')
            else:
                out.append(typeset(p, self.ref))
        return "".join(out)

    def html(self):
        if self.used != sorted(self.used):
            sys.exit(f"notes out of order: {self.used}")
        if not self.used:
            return ""
        out = self._html()
        if self.used != sorted(self.used):
            sys.exit(f"notes out of order: {self.used}")
        return out

    def _html(self):
        rows = []
        k = 0
        while k < len(self.used):           # a note's own note joins the list as it is set
            n = self.used[k]
            k += 1
            t, label = self.notes[n]
            where = f"p. {label}"
            back = f'<a class="fn-back" href="#fnref-{k}" title="Back to the text">{k}</a> '
            rows.append(f'<aside class="footnote" epub:type="footnote" role="doc-footnote" id="fn-{k}"><p>'
                        f'{back}{self.body(t)} <span class="fn-page">({where})</span></p></aside>')
        return ('<section class="footnotes" epub:type="footnotes" role="doc-endnotes">'
                '<h2 class="footnotes-heading">Notes</h2>' + "\n".join(rows) + "</section>")


def body_html(sec, notes):
    out = []
    opening = True
    vol = None                    # in the Addenda: the volume whose pages they refer to
    for b in sec.blocks:
        kind = b[0]
        if kind == "section":
            out.append(f'<h2 class="section-heading">{typeset(b[1], notes.ref)}</h2>')
            m = re.match(r"Vol\. (I+)$", unmarked(b[1]))
            vol = m.group(1).lower() if m else vol
        elif kind == "p":
            t = typeset(b[1], notes.ref)
            if vol:               # each addendum opens with the page it adds to: a link to that page
                t = re.sub(r"^((?:<[^>]+>)*)<i>Page</i> (\d+)",
                           lambda m: f'{m.group(1)}<a href="@@{vol}.{m.group(2)}"><i>Page</i> {m.group(2)}</a>', t)
            cls = "first" if opening else ""
            out.append(f'<p class="{cls}">{t}</p>' if cls else f"<p>{t}</p>")
        elif kind == "poem":
            out.append('<div class="poem">' + "".join(f'<p class="line">{typeset(l, notes.ref)}</p>' for l in b[1])
                       + "</div>")
        elif kind == "signature":
            out.append('<div class="signature">' + "".join(f"<p>{typeset(l)}</p>" for l in b[1]) + "</div>")
        elif kind == "dedication":
            out.append('<div class="dedication-page">' + "".join(f'<p class="centre">{typeset(l)}</p>' for l in b[1])
                       + "</div>")
        elif kind == "epigraph":
            rows = []
            for l in b[1]:
                if "\x01" in l:
                    rows.append(f'<p class="epigraph-attr">{typeset(l.replace(chr(1), ""))}</p>')
                else:
                    rows.append(f"<p>{typeset(l)}</p>")
            out.append('<div class="epigraph">' + "".join(rows) + "</div>")
        opening = kind in ("section", "poem", "epigraph", "dedication")
    return out


def doc_title(sec):
    if sec.kind == "lecture":
        return f"{sec.word} {sec.number}: {plain(sec.title)}"
    return sec.title


def section_doc(sec, secs):
    notes = Notes()
    kicker = (f"{sec.word} {sec.number}" if sec.kind == "lecture" else
              "The Philosophy of Plotinus" if sec.kind == "volume" else None)
    head = header(typeset(sec.title, notes.ref), kicker, typeset(sec.marks), [typeset(s) for s in sec.subtitles])
    if sec.kind == "volume":
        head = head.replace('<div class="chapter-header">', '<div class="chapter-header volume-header">')
    body = body_html(sec, notes)
    foot = notes.html()
    USED.extend(notes.used)
    return page_doc(doc_title(sec), head + "\n".join(body) + foot)


def index_doc(volume, page_file):
    """A volume's index as printed, each page number linked to its page in that volume."""
    linked = 0
    rows, letters, letter = [], [], None
    src = INDEX_MD.read_text(encoding="utf-8")
    src = src.split(f"# Index to Volume {volume}\n", 1)[1].split("\n# Index to Volume", 1)[0]
    marks = "".join(PB_OPEN + page_label(p) + PB_CLOSE for p in INDEX_PAGES[volume] if p == 1264)
    v = volume.lower()
    for line in src.splitlines():
        m = re.match(r"<!-- Page (\d+) -->", line)
        if m:
            marks += PB_OPEN + page_label(int(m.group(1))) + PB_CLOSE
            continue
        m = re.match(r"## ([A-Z])$", line)
        if m:
            letter = m.group(1)
            letters.append(letter)
            rows.append(f'<h2 class="idx-letter" id="idx{v}-{letter}">{typeset(marks)}{letter}</h2>')
            marks = ""
            continue
        if not line.strip():
            continue
        body = typeset(line)

        def link(m):
            nonlocal linked
            label = f"{v}.{m.group(1)}"
            if label not in page_file:
                sys.exit(f"index {volume}: {label} is not in the book ({line[:50]!r})")
            linked += 1
            return f'<a class="idx-link" href="{page_file[label]}#p{label}">{m.group(1)}</a>'

        body = re.sub(r"(?<![\w.])(\d{1,3})(?![\w])", link, body)
        rows.append(f'<p class="idx-entry">{typeset(marks)}{body}</p>')
        marks = ""
    title = f"Index to Volume {volume}"
    out = [header(title),
           f'<p class="readers-note first">The index of Volume {volume}, which gives the pages of that volume. Tap a '
           'page number to go to that page.</p>',
           '<p class="az-bar">' + " ".join(f'<a href="#idx{v}-{c}">{c}</a>' for c in letters) + "</p>", *rows]
    return page_doc(title, "\n".join(out)), linked


def title_page():
    marks = "".join(pb(page_label(p)) for p in TITLE_PAGES["I"])
    return page_doc("The Philosophy of Plotinus", f"""<div class="title-page" epub:type="titlepage">
  <p class="edition-tag">{marks}1918 · Anamnesis Edition</p>
  <h1 class="book-title">The Philosophy of Plotinus</h1>
  <p class="book-subtitle">The Gifford Lectures at St. Andrews, 1917–1918</p>
  <hr class="ornament-rule"/>
  <p class="book-by">By</p>
  <p class="book-author">William Ralph Inge</p>
  <p class="colophon-small"><i>C.V.O., D.D. · Dean of St. Paul’s · Hon. D.D., Aberdeen · Hon. Fellow of Jesus College,
  Cambridge, and Hertford College, Oxford · Formerly Lady Margaret Professor of Divinity, Cambridge</i></p>
  <p class="colophon-small">In Two Volumes</p>
  <p class="colophon-small">Longmans, Green and Co. · 39 Paternoster Row, London · Fourth Avenue &amp; 30th Street,
  New York · Bombay, Calcutta, and Madras · 1918</p>
  <p class="colophon-small">Anamnesis Edition {EDITION} · Prepared by {EDITOR}</p>
</div>""")


def headings_of(sec):
    """A lecture's side headings, in order, each with the page it stands on."""
    out = []
    page = page_label(sec.first)
    for b in sec.blocks:
        t = b[1] if isinstance(b[1], str) else " ".join(b[1])
        for m in re.finditer(r"\x03([^\x04]+)\x04", t):
            page = m.group(1)
        if b[0] == "section":
            out.append((unmarked(b[1]), page))
    return out


def contents_page(secs, page_file):
    """The Contents: the front matter; each volume with its Syllabus, its lectures (under each its side headings,
    each linked to its page) and its index; the Addenda."""
    def at(label):
        return f'{page_file[label]}#p{label}'

    def line(s, name):
        pg = f' <span class="toc-pg">p. {page_label(s.first)}</span>'
        sub = "; ".join(f'<a href="{at(p)}">{typeset(h)}</a>' for h, p in headings_of(s)) if s.kind == "lecture" else ""
        return (f'<li><a href="{s.file}">{name}</a>{pg}' + (f'<br/><span class="toc-sub">{sub}.</span>' if sub else "")
                + "</li>")

    rows = ['<ul class="toc-list">']
    rows += [line(s, html.escape(s.title)) for s in secs if s.kind == "front"]
    rows.append("</ul>")
    for vol in ("I", "II"):
        rows.append(f'<h2 class="toc-group">Volume {vol}</h2><ul class="toc-list">')
        for s in secs:
            if s.volume != vol or s.kind == "front":
                continue
            if s.kind == "volume":
                rows.append(line(s, "Volume II: Title and Epigraph"))
            elif s.kind == "lecture":
                rows.append(line(s, f"{s.word} {s.number}: {typeset(unmarked(s.title))}"))
            else:
                rows.append(line(s, html.escape(s.title)))
        first = INDEX_PAGES[vol][0] + (1 if vol == "II" else 0)
        rows.append(f'<li><a href="index{vol.lower().replace("ii", "2").replace("i", "1")}.xhtml">Index to Volume {vol}</a>'
                    f' <span class="toc-pg">p. {page_label(first)}</span></li></ul>')
    rows.append('<h2 class="toc-group">Anamnesis Edition</h2><ul class="toc-list">'
                '<li><a href="about.xhtml">About This Edition</a></li></ul>')
    return page_doc("Contents", header("Contents") + "\n".join(rows))


def nav_doc(secs, page_targets):
    toc = ['<li><a href="title.xhtml">Title Page</a></li>', '<li><a href="contents.xhtml">Contents</a></li>']
    toc += [f'<li><a href="{s.file}">{html.escape(s.title)}</a></li>' for s in secs if s.kind == "front"]
    for vol in ("I", "II"):
        items = []
        for s in secs:
            if s.volume == vol and s.kind != "front":
                name = (f"{s.word} {s.number}: {plain(s.title)}" if s.kind == "lecture" else
                        "Title and Epigraph" if s.kind == "volume" else s.title)
                items.append(f'<li><a href="{s.file}">{html.escape(name)}</a></li>')
        items.append(f'<li><a href="index{1 if vol == "I" else 2}.xhtml">Index to Volume {vol}</a></li>')
        first = next(s.file for s in secs if s.volume == vol and s.kind != "front")
        toc.append(f'<li><a href="{first}">Volume {vol}</a><ol>{"".join(items)}</ol></li>')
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
<li><a epub:type="bodymatter" href="lec01.xhtml">Lecture I</a></li>
<li><a epub:type="index" href="index1.xhtml">Index to Volume I</a></li>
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
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{BOOK_ID}</dc:identifier>
<dc:title>The Philosophy of Plotinus</dc:title>
<dc:creator id="author">William Ralph Inge</dc:creator>
<dc:contributor id="editor">{EDITOR}</dc:contributor>
<meta refines="#editor" property="role" scheme="marc:relators">edt</meta>
<dc:language>en</dc:language>
<dc:date>1918</dc:date>
<dc:publisher>Anamnesis Edition</dc:publisher>
<dc:description>Dean Inge's Gifford Lectures at St. Andrews, 1917–1918: the classic English account of Plotinus and Neoplatonism, from the world of the third century and Plotinus' forerunners through the World of Sense, the Soul, the Spiritual World and the Absolute to his ethics, religion and aesthetics, read as a living philosophy of the spiritual life. Both volumes of the first edition (Longmans, Green and Co., London, 1918) in one book. Rebuilt from scans, keeping the page numbers of both volumes, the Greek, the Syllabus of each volume and both indexes, with the footnotes linked.</dc:description>
<dc:source>{SCANS[0]}</dc:source>
<dc:source>{SCANS[1]}</dc:source>
<meta property="dcterms:modified">{modified}</meta>
<meta property="schema:accessMode">textual</meta>
<meta property="schema:accessModeSufficient">textual</meta>
<meta property="schema:accessibilityFeature">structuralNavigation</meta>
<meta property="schema:accessibilityFeature">printPageNumbers</meta>
<meta property="schema:accessibilityHazard">none</meta>
<meta property="schema:accessibilitySummary">Headings, linked notes, and the printed page numbers of both volumes.</meta>
<meta property="pageBreakSource">The Philosophy of Plotinus, Longmans, Green and Co., London, 1918, 2 vols.</meta>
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
    lecs = [s for s in secs if s.kind == "lecture"]
    got = [(s.volume, s.number, page_label(s.first)) for s in lecs]
    if got != LECTURES:
        bad.append(f"lectures {got}")
    if [s.number for s in secs if s.kind == "syllabus"] != ["I–XI", "XII–XXII"]:
        bad.append("not the two Syllabuses")
    if bad:
        sys.exit("the text is not the book's structure:\n  " + "\n  ".join(bad))


def with_dimensions(doc):
    """Give every image its width and height, which KOReader needs to lay out a page before the image loads."""
    def add(m):
        tag = m.group(0)
        src = re.search(r'src="images/([^"]+)"', tag)
        if " width=" in tag or not src:
            return tag
        name = src.group(1)
        with Image.open(COVER) as im:
            w, h = im.size
        return tag.replace("<img ", f'<img width="{w}" height="{h}" ', 1)
    return re.sub(r"<img [^>]*>", add, doc)


def main():
    raw = page_text.load()
    words = layout.unbroken_words(raw)
    secs = sections_from_text(load_pages(), words)
    check_structure(secs)

    docs = {}
    if COVER.exists():
        with Image.open(COVER) as im:
            cw, ch = im.size
        docs["cover.xhtml"] = page_doc("Cover", f'<div class="cover"><img src="images/cover.jpg" alt="Cover" '
                                       f'width="{cw}" height="{ch}"/></div>')
    docs["title.xhtml"] = title_page()
    docs["contents.xhtml"] = ""                      # in its place; written once the pages are known
    for s in secs:
        if s.volume == "II" and "index1.xhtml" not in docs:
            docs["index1.xhtml"] = ""
        docs[s.file] = section_doc(s, secs)
    docs["index2.xhtml"] = ""
    nnotes = len(USED)
    if sorted(USED) != sorted(ALL_NOTES):
        sys.exit(f"notes without a reference: {sorted(set(ALL_NOTES) - set(USED))}")
    page_file = {}
    for f, x in docs.items():
        for l in re.findall(r'<span class="pb" id="p([^"]+)"', x):
            page_file[l] = f
    nlinks = 0
    for vol, f in (("I", "index1.xhtml"), ("II", "index2.xhtml")):
        docs[f], n = index_doc(vol, page_file)
        nlinks += n
    for f in ("index1.xhtml", "index2.xhtml"):
        for l in re.findall(r'<span class="pb" id="p([^"]+)"', docs[f]):
            page_file[l] = f
    def to_page(m):
        if m.group(1) not in page_file:
            sys.exit(f"Addenda: page {m.group(1)} is not in the book")
        return f'href="{page_file[m.group(1)]}#p{m.group(1)}"'
    docs["addenda.xhtml"], nadd = re.subn(r'href="@@([^"]+)"', to_page, docs["addenda.xhtml"])
    docs["contents.xhtml"] = contents_page(secs, page_file)
    docs["about.xhtml"] = about_page()

    page_targets = []
    for f, x in docs.items():
        page_targets += [(l, f) for l in re.findall(r'<span class="pb" id="p([^"]+)"', x)]
    page_targets.sort(key=lambda t: page_order(t[0]))
    labels = [l for l, _ in page_targets]
    if len(set(labels)) != len(labels):
        sys.exit(f"page markers in the book twice: {sorted({l for l in labels if labels.count(l) > 1})}")
    expected = [page_label(p) for p in [*VOL1, *VOL2]]
    lost = [l for l in expected if l not in set(labels)]
    if lost:
        sys.exit(f"pages with no marker: {lost}")
    extra = [l for l in labels if l not in set(expected)]
    if extra:
        sys.exit(f"page markers for no page: {extra}")

    files = list(docs)
    images = ["cover.jpg"] if COVER.exists() else []
    OUT.parent.mkdir(exist_ok=True)
    tmp = OUT.with_suffix(".tmp.epub")
    docs = {f: with_dimensions(d) for f, d in docs.items()}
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
    print(f"Built {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.1f} MB): {len(secs)} sections, "
          f"{nnotes} notes, {len(page_targets)} page markers, {nlinks} index links, {nadd} Addenda links")


if __name__ == "__main__":
    main()
