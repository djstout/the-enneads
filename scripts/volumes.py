"""The five volumes, each its own scan, and where each PDF page is among the scan's leaves.

A page of the edition is numbered by its place in its volume's PDF plus 1000 for each volume after the first (page
1024 is Volume II's PDF page 24). The Internet Archive's PDFs leave out some leaves of the scan (a colour target, a
blank): its page-numbers file gives each PDF page's leaf, which numbers both the hOCR's pages and the page images.
"""
import json
from pathlib import Path

ORIG = Path(__file__).resolve().parent.parent / "original"
VOLUMES = {0: "The Enneads, Vol. I (1917)", 1000: "The Enneads, Vol. II (1921)", 2000: "The Enneads, Vol. III (1924)",
           3000: "The Enneads, Vol. IV (1926)", 4000: "The Enneads, Vol. V (1930)"}
ITEMS = {0: "plotinusethicalt0001step", 1000: "plotinuspsychicp0002step", 2000: "plotinusonnature0003step",
         3000: "plotinusdivinemi0004step", 4000: "plotinusononegoo0005step"}


def _leaves(base):
    f = ORIG / f"{VOLUMES[base]} - Internet Archive page numbers.json"
    if not f.exists():
        return {}
    return {i: p["leafNum"] for i, p in enumerate(json.loads(f.read_text())["pages"], 1)}


LEAF_OF = {base: _leaves(base) for base in VOLUMES}
LEAF_OF = {base: m for base, m in LEAF_OF.items() if m}       # the volumes downloaded so far
PDF_OF = {base: {leaf: pdf for pdf, leaf in m.items()} for base, m in LEAF_OF.items()}


def volume(pdf):
    return pdf // 1000 * 1000
