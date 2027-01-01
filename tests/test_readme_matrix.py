"""Structural traceability only. A matching row does not certify implementation."""

import re
from pathlib import Path


def test_readme_sections_match_matrix():
    root = Path(__file__).resolve().parents[1]
    readme = (root / "README.md").read_text(encoding="utf-8")
    matrix = (root / "docs" / "REQUIREMENTS_MATRIX.md").read_text(encoding="utf-8")
    titles = re.findall(r"^## (\d+\. .+)$", matrix, re.MULTILINE)
    assert len(titles) == 30
    for i, title in enumerate(titles, 1):
        assert title.startswith(f"{i}. ")
        body = readme.split(f"\n{title}\n", 1)[1]
        if i < len(titles):
            body = body.split(f"\n{titles[i]}\n", 1)[0]
        rows = re.findall(rf"^R{i:02d}\.\d+ \| {i} \| (.*?) \| ", matrix, re.MULTILINE)
        assert rows
        for row in rows:
            assert row.replace(" → ", "|") in body, (title, row)
