import copy

import pytest

from _common import load_yaml
from aggregate import AggregateError, aggregate as agg
from factories import base_results, persona_result


@pytest.fixture
def rubric(contest_dir):
    return load_yaml(contest_dir / "rubric.yaml")


def item(result, iid):
    return next(i for i in result["items"] if i["id"] == iid)


def test_basic_total(rubric):
    r = agg(rubric, base_results())
    assert r["raw_total"] == 62.0 and r["total"] == 62.0
    assert item(r, "feasibility")["earned"] == 32.0
    assert item(r, "impact")["earned"] == 30.0
    assert r["gate"]["multiplier"] == 1.0 and r["gate"]["warning"] is False
    assert r["total_range"] is None
    assert r["participation"] == {"expected": 3, "succeeded": 3}


def test_gate_bands(rubric):
    assert agg(rubric, base_results(gate=5))["total"] == 52.7   # 62 × 0.85
    r = agg(rubric, base_results(gate=4))
    assert r["total"] == 37.2 and r["gate"]["warning"] is True  # 62 × 0.6


def test_median_over_runs(rubric):
    results = base_results()
    results[0]["runs"] = [copy.deepcopy(results[0]["runs"][0]) for _ in range(3)]
    for run, s in zip(results[0]["runs"], (3, 6, 9)):
        run["items"]["feasibility"]["score"] = s
    assert item(agg(rubric, results), "feasibility")["by_persona"]["developer"] == 6


def test_cap_clamp(rubric):
    results = base_results()
    results[1] = persona_result("domain-expert", {"feasibility": 7, "impact": 6}, caps={"feasibility": "no-demo"})
    assert item(agg(rubric, results), "feasibility")["by_persona"]["domain-expert"] == 4


def test_broken_persona_excluded(rubric):
    results = base_results()
    del results[1]["runs"][0]["items"]["impact"]
    r = agg(rubric, results)
    assert r["participation"] == {"expected": 3, "succeeded": 2}
    assert r["missing_personas"] == ["domain-expert"]
    assert any("impact" in e for e in r["failed"]["domain-expert"])
    # feasibility 24+12=36, impact 24+9=33
    assert r["total"] == 69.0


def test_group_all_failed_raises(rubric):
    results = base_results()
    results[2]["runs"] = []
    with pytest.raises(AggregateError, match="citizens"):
        agg(rubric, results)
