from validate_persona import validate_persona as check


def read(contest_dir, name):
    return (contest_dir / "personas" / f"{name}.md").read_text(encoding="utf-8")


def test_missing_section(contest_dir):
    text = read(contest_dir, "developer").replace("## 단골 질문", "## 다른 칸")
    assert any("'## 단골 질문' 칸 없음" in e for e in check(text, "developer"))
