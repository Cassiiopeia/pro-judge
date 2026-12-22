"""저장소 사실 추출 — 임시 git 저장소로 기간·작성자·건강 파일·fork 원본 대비 팀 커밋을 확인한다."""
import os
import subprocess

import pytest

import repo_facts as rf


def git(d, *a, date=None, author="Kim"):
    env = {**os.environ, "GIT_AUTHOR_NAME": author, "GIT_AUTHOR_EMAIL": f"{author}@x", "GIT_COMMITTER_NAME": author,
           "GIT_COMMITTER_EMAIL": f"{author}@x"}
    if date:
        env.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    subprocess.run(["git", "-C", str(d), *a], check=True, capture_output=True, env=env)


def commit(d, name, body, date, author="Kim"):
    p = d / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body)
    git(d, "add", name)
    git(d, "commit", "-q", "-m", name, date=date, author=author)


@pytest.fixture
def repo(tmp_path):
    d = tmp_path / "team"
    d.mkdir()
    git(d, "init", "-q", "-b", "main")
    commit(d, "README.md", "# 팀 프로젝트\n설치: npm i\n", "2025-04-01T10:00:00")
    commit(d, "LICENSE", "MIT License\nCopyright", "2025-06-01T10:00:00", author="Lee")
    commit(d, "tests/test_a.py", "def test(): pass\n", "2025-07-01T10:00:00")
    commit(d, ".github/workflows/ci.yml", "on: push\n", "2025-07-02T10:00:00", author="Lee")
    return d


def test_fork_counts_only_team_commits(tmp_path):
    up = tmp_path / "upstream"
    up.mkdir()
    git(up, "init", "-q", "-b", "main")
    for n in range(5):
        commit(up, f"core{n}.c", "x", f"2025-06-0{n + 1}T10:00:00", author="Upstream")
    fork = tmp_path / "fork"
    subprocess.run(["git", "clone", "-q", str(up), str(fork)], check=True)
    for n in range(3):
        commit(fork, f"port{n}.c", "y", f"2025-08-0{n + 1}T10:00:00", author="Team")
    text = rf.facts(fork, since="2025-05-20", until="2025-12-05", upstream=str(up))
    assert "원본 대비 팀 커밋 3개" in text and "Team 3" in text
    assert "기간 커밋 8개" in text  # 원본 커밋까지 섞인 숫자 — 그래서 원본 비교를 따로 보여 준다
