import re

import pytest

from _common import load_yaml
from aggregate import aggregate
from render_report import render
from factories import base_results


@pytest.fixture
def result(contest_dir):
    r = aggregate(load_yaml(contest_dir / "rubric.yaml"), base_results(),
                  created_at="2026-10-08T14:05", target="발표자료 v1", run="20261008-1405_score")
    r["narrative"]["overall"] = "실현 가능성이 가장 약하다."
    return r


def test_html_self_contained(result):
    _, html = render(result)
    assert html.startswith("<!doctype html>")
    assert 'class="bars' in html and "<style>" in html
    assert not re.search(r'(src|href)="https?://', html)
    assert "<script" not in html


def test_escaping(result):
    result["narrative"]["overall"] = "<script>alert(1)</script>"
    result["items"][0]["quotes"] = ["A | B\n둘째 줄"]
    md, html = render(result)
    assert "<script>alert" not in html and "&lt;script&gt;" in html
    row = next(line for line in md.splitlines() if "A \\| B" in line)
    assert "둘째 줄" in row  # 줄바꿈이 표 행을 끊지 않는다
