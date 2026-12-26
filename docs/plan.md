# The Enneads (1917-1930): plan

## The book

Plotinus, translated from the Greek by Stephen MacKenna, in five volumes (the Library of Philosophical
Translations). London: Philip Lee Warner, publisher to the Medici Society, 1917-1921; the Medici Society, 1924-1930.

| Volume | Title | Year | Translator |
|---|---|---|---|
| I | The Ethical Treatises: the First Ennead, with Porphyry's Life of Plotinus and the Preller-Ritter extracts | 1917 | MacKenna |
| II | Psychic and Physical Treatises: the Second and Third Enneads | 1921 | MacKenna |
| III | On the Nature of the Soul: the Fourth Ennead | 1924 | MacKenna |
| IV | The Divine Mind: the Fifth Ennead | 1926 | MacKenna |
| V | On the One and Good: the Sixth Ennead | 1930 | MacKenna and B. S. Page |

The edition is the first edition of each volume, the translation as MacKenna made it. The one-volume second (1956)
and third (1962) editions, revised by B. S. Page, are not used: their text differs, and their revisions are in
copyright.

## Rights

United States: every volume was published by 1930, so all are in the public domain (1930 works since 2026).
MacKenna died in 1934: Volumes I-IV are public domain in life + 70 countries. Volume V is also Page's (B. S. Page,
d. after 1955): it stays in copyright there. The edition as a whole is marked U.S. public domain only.

## Scans

- **Primary, all five:** the Internet Archive's set from the University of Edinburgh, scanned in 2025 at 360 ppi:
  `plotinusethicalt0001step`, `plotinuspsychicp0002step`, `plotinusonnature0003step`, `plotinusdivinemi0004step`,
  `plotinusononegoo0005step` (original/, each with its hOCR, page numbers and page images).
- **Witnesses:** Toronto's copies of Volumes I-IV, `plotinustranslat01burkuoft`, `plotinustranslat02burkuoft`,
  `plotinustranslat03burkuoft`, `plotinustranslat04plotuoft` (Emmanuel and Robarts, 400 ppi), and two more of Volumes I
  and II, `plotinusethicalt01plotuoft` and `plotinuspsychicp00plotuoft` (Fisher, Toronto). Their hOCR votes; their
  page images are large (Volume IV's alone is 1.5 GB), so Vision reads them from their PDFs where it is needed.
  Volume V has no other free scan of the 1930 printing: its pages are settled from the scan's hOCR and Vision, and
  every disagreement is checked on the scan.
- The edge check (tools/check_scan_edges.py) passed for all nine scans (25 Dec 2026), and full pages of Volume I
  were looked at: margins whole on both sides.
- A page is numbered by its volume's PDF page, plus 1000 for each volume after the first (scripts/volumes.py). PDF
  page p is the leaf the page-numbers file gives for it.

## Existing free editions

- Not on Standard Ebooks (its page for MacKenna and Page's *Six Enneads* is a placeholder, "We don't have this ebook
  in our catalog yet"), nor on Project Gutenberg (which has Guthrie's translation, not MacKenna's), searched
  25 Dec 2026. Free copies elsewhere are of the 1956 revised text, typed without the first edition's notes, its
  explanatory matter or its pagination.

## Work

1. Readings: read_scan.py (Archive hOCR + Vision of each volume), read_witnesses.py for the witnesses.
2. reconcile.py: settle every page by vote; the open passages checked on the scan.
3. Layout: each volume's front matter, the treatises with their numbered sections, MacKenna's notes and explanatory
   matter, the Greek words, and each volume's index if it has one.
4. Notes, italics (slant), then EPUB, PDF, MOBI and release, as one book in five volumes.

## Done (25 Dec 2026)

- Every page of the five volumes settled: no open passage left (scripts/settled.py holds the places decided on the
  scan, 314 of them, most in Volume V, which has no witness).
- Volume IV's missing leaf (pp. 2-3) set from the Toronto copy (proofreading/hand.md), and the tables of the Note on
  the Order of the Tractates (ii.245) set by hand.
- Every tractate's sections run 1..n (scripts/check_sections.py); eight numbers that neither reading has are given in
  layout.SECTION_AT, each read on the scan.
- Five misprints corrected (proofreading/book-errors.md); every "ae" checked on the scan (the book prints both
  Timæus and Timaeus).
- EPUB: 73 files of text, 54 tractates, 668 numbered sections, 920 page markers (i.1 to v.254); EPUBCheck clean.
