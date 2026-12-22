"""설계 리뷰 반영: 인용 원문 대조, 다음 앵커 기준 고칠 것 순위, 데모 회피 유인 제거,
회차 흔들림 경보, 보정 채점 분리, 정직한 보고서 표기."""
from datetime import datetime

import pytest

from _common import load_json, load_yaml, write_json
import aggregate
from aggregate import aggregate as agg
from contest_dirs import new_run
import render_dashboard
from render_report import render
from factories import base_results


@pytest.fixture
def rubric(contest_dir):
    return load_yaml(contest_dir / "rubric.yaml")


def item(result, iid):
    return next(i for i in result["items"] if i["id"] == iid)


# D1 — 원문에 없는 인용은 근거가 아니다
def test_quote_not_in_source_is_dropped(rubric):
    r = agg(rubric, base_results(), source_text="자료 본문 … impact   근거\n원문 …")
    assert r["quotes_verified"] is True
    feas = item(r, "feasibility")
    assert feas["by_persona"]["citizen"] == 6          # 8점이었지만 인용이 원문에 없어 6
    assert "quote-for-seven" in feas["caps"]
    assert item(r, "impact")["by_persona"]["developer"] == 8   # 공백·줄바꿈 차이는 같은 문장으로 본다
    assert any("원문에 없는 인용" in w for w in r["warnings"])


def test_read_target_skips_binary_originals(tmp_path):
    # 원본 PDF는 글자만 있어도 대조 원문에 섞이면 안 되고, 통째로 읽을 필요도 없다
    (tmp_path / "target").mkdir()
    (tmp_path / "target" / "slides.txt").write_text("추출한 본문", encoding="utf-8")
    (tmp_path / "target" / "slides.pdf").write_text("%PDF-1.4 ascii only", encoding="utf-8")
    (tmp_path / "target" / "shot.png").write_bytes(b"\x89PNG\r\n")
    assert aggregate._read_target(tmp_path) == "추출한 본문"


# D2 — 고칠 것은 다음 앵커까지 오르는 점수로 고른다


# D3 — 확인 불가가 시연 실패보다 유리하면 데모를 숨기게 된다


# D4 — 같은 심사위원이 회차마다 크게 흔들리면 그 점수는 믿기 어렵다


# D7 — 보정용으로 채점한 남의 작품은 내 회차 비교·추이에 섞이지 않는다
def test_calibration_runs_are_separate(contest_dir):
    cal = new_run(contest_dir, "score", datetime(2026, 10, 8, 9, 0))
    for res in base_results():
        write_json(cal / f"{res['persona']}.json", res)
    assert aggregate.main([str(cal), "--calibration", "--target", "2025 대상작"]) == 0
    mine = new_run(contest_dir, "score", datetime(2026, 10, 8, 10, 0))
    for res in base_results(gate=5):
        write_json(mine / f"{res['persona']}.json", res)
    assert aggregate.main([str(mine)]) == 0
    assert load_json(cal / "result.json")["calibration"] is True
    assert load_json(mine / "result.json")["previous"] is None
    history, html = render_dashboard.build(contest_dir)
    assert mine.name in history and cal.name not in history
    md, _ = render(load_json(cal / "result.json"))
    assert "보정용 채점" in md
