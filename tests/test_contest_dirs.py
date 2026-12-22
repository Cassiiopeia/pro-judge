import subprocess
from datetime import datetime


from _common import list_runs
from contest_dirs import init_contest, new_run

NOW = datetime(2026, 10, 8, 14, 5)


def test_init_creates_gitignore(tmp_path):
    contest, notices = init_contest(tmp_path, "테스트 대회")
    assert contest == tmp_path / "docs" / "pro-judge" / "테스트-대회"
    assert (contest / "personas").is_dir() and (contest / "runs").is_dir()
    assert (tmp_path / "docs" / "pro-judge" / ".gitignore").read_text() == "*\n"
    assert notices == []


def test_init_keeps_existing_gitignore(tmp_path):
    base = tmp_path / "docs" / "pro-judge"
    base.mkdir(parents=True)
    (base / ".gitignore").write_text("custom\n")
    init_contest(tmp_path, "a")
    assert (base / ".gitignore").read_text() == "custom\n"


def test_init_warns_tracked_files(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    f = tmp_path / "docs" / "pro-judge" / "old.md"
    f.parent.mkdir(parents=True)
    f.write_text("x")
    subprocess.run(["git", "-C", str(tmp_path), "add", "docs/pro-judge/old.md"], check=True)
    _, notices = init_contest(tmp_path, "a")
    assert notices and "추적 중" in notices[0]
    assert f.read_text() == "x"


def test_new_run_same_minute(tmp_path):
    a = new_run(tmp_path, "score", NOW)
    b = new_run(tmp_path, "score", NOW)
    c = new_run(tmp_path, "score", NOW)
    assert [a.name, b.name, c.name] == ["20261008-1405_score", "20261008-1405_score-2", "20261008-1405_score-3"]
    assert [p.name for p in list_runs(tmp_path, "score")] == [a.name, b.name, c.name]
