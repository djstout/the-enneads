"""Corrections to the reconciled text (proofreading/reconciled.md), each checked on the scan.

PROOFREADING: (PDF page, text as reconciled, text as printed). Each old text must occur exactly once on its page,
and a correction must keep the page's count of lines: the lines' geometry, the headings (layout.STRUCTURE) and the
hand-set lines are found by their place on the page. A line to drop becomes empty; a signature or date set at the right
of a line stays on it (layout.split_signatures sets it on a line of its own).

These are words every reading got wrong the same way, so the vote could not see them, and the book's obvious
misprints (listed in proofreading/book-errors.md and in the note on the text).
"""

PROOFREADING = [
    # the book's misprints
    (58, "What is now sees", "What it now sees"),
    (71, "demands fulness of life.", "demands fulness of life,"),
    (125, "from the Rabbalah,", "from the Kabbalah,"),
    (164, "firmanent is,", "firmament is,"),
    (3087, "whosedwelling", "whose dwelling"),
    # words every reading got wrong
    (2077, "any foree", "any force"),
    (4232, "even Being we-", "even Being we"),
    # a section's number, garbled, left beside the number layout.py takes from Vision
    (2110, "\n43. |\n", "\n\n"), (2155, "\nig\n", "\n\n"), (2169, "\n5. |\n", "\n\n"), (4102, "\n< 7:\n", "\n\n"),
    (4020, "to the measured. |", "to the measured."),
    (125, "substantially a\nQ 113", "substantially a\n"),           # the page's number and a gathering's mark
]


CORRECTIONS_1927 = []      # (none: the 1902 printing is followed throughout)


# Dates in italic the readings garbled (9th as "2th" or "gtA", 10th as "loth"), each read on the scan: on its page,
# every occurrence of the old text becomes the new
DATES_ON_PAGE = []
