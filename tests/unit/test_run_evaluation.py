"""Unit tests for the offline evaluation runner (src/eval/run_evaluation.py)."""

import json
from types import SimpleNamespace

import pytest

from src.eval.run_evaluation import (
    TestCase,
    load_test_cases,
    run_evaluation,
    save_results,
)

# Keep pytest from trying to collect the imported dataclass as a test class.
TestCase.__test__ = False


def _case(case_id=1, ground_truth=("C", "D", "E")):
    return TestCase(
        id=case_id,
        name=f"case {case_id}",
        archetype="balance",
        input=["A", "B", "X"],
        ground_truth=list(ground_truth),
        complete_team=["A", "B", "X", *ground_truth],
    )


def _rec(*names):
    return SimpleNamespace(trio=[SimpleNamespace(name=n) for n in names])


class StubRecommender:
    def __init__(self, recs=None, fail=False):
        self.recs = recs or []
        self.fail = fail
        self.calls = []

    def recommend(self, input_names, top_k, candidate_pool_size):
        self.calls.append((input_names, top_k, candidate_pool_size))
        if self.fail:
            raise RuntimeError("boom")
        return self.recs


def test_load_test_cases_reads_required_fields(tmp_path):
    path = tmp_path / "cases.json"
    path.write_text(json.dumps([{
        "id": 7, "name": "n", "archetype": "rain",
        "input": ["A", "B", "C"], "ground_truth": ["D", "E", "F"],
        "complete_team": ["A", "B", "C", "D", "E", "F"],
        "extra": "ignored",
    }]))
    cases = load_test_cases(path)
    assert len(cases) == 1
    assert cases[0].id == 7
    assert cases[0].archetype == "rain"
    assert cases[0].ground_truth == ["D", "E", "F"]


def test_load_test_cases_missing_key_raises(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps([{"id": 1, "name": "n"}]))
    with pytest.raises(KeyError):
        load_test_cases(path)


def test_run_evaluation_flattens_and_dedupes_predictions():
    rec = StubRecommender([_rec("C", "D", "E"), _rec("C", "F", "D")])
    results, _ = run_evaluation(rec, [_case()], top_k=5, verbose=False)
    assert results[0].predictions == ["C", "D", "E", "F"]
    assert rec.calls == [(["A", "B", "X"], 5, 100)]


def test_run_evaluation_truncates_predictions_to_top_k():
    rec = StubRecommender([_rec("C", "D", "E"), _rec("F", "G", "H")])
    results, _ = run_evaluation(rec, [_case()], top_k=4, verbose=False)
    assert results[0].predictions == ["C", "D", "E", "F"]


def test_run_evaluation_records_result_fields():
    rec = StubRecommender([_rec("C", "D", "E")])
    results, aggregated = run_evaluation(rec, [_case(3)], verbose=False)
    r = results[0]
    assert (r.test_case_id, r.test_case_name) == (3, "case 3")
    assert r.prediction_time_ms >= 0
    assert isinstance(r.metrics, dict)
    assert aggregated.to_dict()


def test_run_evaluation_counts_failed_cases_without_result_entry(capsys):
    rec = StubRecommender(fail=True)
    results, aggregated = run_evaluation(rec, [_case(1), _case(2)], verbose=False)
    assert results == []
    assert "Error on test case 1" in capsys.readouterr().out
    assert aggregated is not None


def test_run_evaluation_verbose_with_all_failures_does_not_divide_by_zero(capsys):
    rec = StubRecommender(fail=True)
    results, _ = run_evaluation(rec, [_case()], verbose=True)
    assert results == []
    assert "n/a" in capsys.readouterr().out


def test_save_results_writes_json_and_creates_parent_dirs(tmp_path):
    rec = StubRecommender([_rec("C", "D", "E")])
    results, aggregated = run_evaluation(rec, [_case()], verbose=False)
    out = tmp_path / "nested" / "dir" / "results.json"
    save_results(results, aggregated, out, config={"top_k": 10})
    data = json.loads(out.read_text())
    assert data["config"] == {"top_k": 10}
    assert data["aggregated_metrics"] == json.loads(json.dumps(aggregated.to_dict()))
    assert data["individual_results"][0]["predictions"] == ["C", "D", "E"]


def test_save_results_default_config_is_empty(tmp_path):
    _, aggregated = run_evaluation(StubRecommender(fail=True), [_case()], verbose=False)
    out = tmp_path / "r.json"
    save_results([], aggregated, out)
    assert json.loads(out.read_text())["config"] == {}
