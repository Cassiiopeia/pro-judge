

from _common import load_yaml
from validate_rubric import validate_rubric as check


def load(contest_dir):
    return load_yaml(contest_dir / "rubric.yaml")


def has(errors, text):
    return any(text in e for e in errors), errors


def test_weight_sum(contest_dir):
    r = load(contest_dir)
    r["evaluator_groups"][0]["weight"] = 60
    ok, errs = has(check(r), "weight 합이 100이 아님")
    assert ok, errs


def test_wrong_types_do_not_crash(contest_dir):
    r = load(contest_dir)
    r["items"] = "abc"
    r["evaluator_groups"] = {"x": 1}
    errs = check(r)
    assert any("items: 목록이어야 함" in e for e in errs)
    assert any("evaluator_groups: 목록이어야 함" in e for e in errs)
    assert check("문자열") == ["rubric.yaml 최상위는 매핑이어야 함"]
