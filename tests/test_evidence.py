"""근거 장부(evidence.yaml): 형식 검사와 빈칸 계산."""

import pytest

from _common import load_yaml
import evidence as ev


def ledger(**over):
    base = {
        "scope": "target",
        "subject": "테스트 대상",
        "sources": [
            {"id": "s1", "kind": "repo", "ref": "https://github.com/x/y", "how": "repo_facts.py", "trust": "self", "status": "ok"},
            {"id": "s2", "kind": "user", "ref": "시연 영상 있나요?", "how": "사용자 답변", "trust": "user", "status": "ok"},
        ],
        "evidence": [
            {"item": "feasibility", "type": "demo", "source": "s1", "text": "배포 주소에서 로그인 작동"},
            {"item": "impact", "type": "numbers", "source": "s1", "text": "베타 사용자 12명"},
        ],
        "absent": [],
    }
    base.update(over)
    return base


@pytest.fixture
def rubric(contest_dir):
    return load_yaml(contest_dir / "rubric.yaml")


def test_valid_ledger_has_no_errors(rubric):
    assert ev.check(ledger(), rubric) == []


@pytest.mark.parametrize("mutate, word", [
    (lambda l: l.update(scope="all"), "scope"),
    (lambda l: l["sources"].append(dict(l["sources"][0])), "중복"),
    (lambda l: l["sources"][0].update(kind="tv"), "kind"),
    (lambda l: l["sources"][0].update(trust="maybe"), "trust"),
    (lambda l: l["sources"][0].update(status="done"), "status"),
    (lambda l: l["evidence"][0].update(source="s9"), "s9"),
    (lambda l: l["evidence"][0].update(type="vibe"), "type"),
    (lambda l: l["evidence"][0].update(item="nope"), "nope"),
])
def test_check_catches_errors(rubric, mutate, word):
    l = ledger()
    mutate(l)
    errs = ev.check(l, rubric)
    assert errs and any(word in e for e in errs), errs
