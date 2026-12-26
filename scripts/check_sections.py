"""Each tractate's numbered sections should run 1, 2, 3 … : list the tractates where they do not, with the page of
each number found."""
import re
from pathlib import Path

TEXT = Path(__file__).resolve().parent.parent / "proofreading" / "text.md"
page, head, nums = 0, None, []


def report():
    if head and nums:
        seq = [n for n, _ in nums]
        if seq != list(range(1, len(seq) + 1)):
            print(head[:60], "|", " ".join(f"{n}@{p}" for n, p in nums))


for line in TEXT.read_text(encoding="utf-8").splitlines():
    m = re.match(r"<!-- Page (\d+) -->", line)
    if m:
        page = int(m.group(1))
    elif line.startswith("## ") or line.startswith("# "):
        report()
        head, nums = line, []
    elif line.startswith("{section} "):
        nums.append((int(line.split()[1]), page))
report()
