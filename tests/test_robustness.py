"""에이전트가 손으로 쓰는 JSON이 틀려도 traceback 없이 사람이 읽는 오류나 부분 합산으로 끝나는지."""


from _common import load_json, write_json
import aggregate
from contest_dirs import new_run
from factories import base_results


def test_broken_json_file_excludes_only_that_persona(contest_dir):
    run = new_run(contest_dir, "score")
    for res in base_results():
        write_json(run / f"{res['persona']}.json", res)
    (run / "domain-expert.json").write_text('{"persona": "domain-expert", "runs": [', encoding="utf-8")
    assert aggregate.main([str(run)]) == 0
    out = load_json(run / "result.json")
    assert out["participation"] == {"expected": 3, "succeeded": 2}
    assert "JSON 문법 오류" in out["failed"]["domain-expert"][0]
