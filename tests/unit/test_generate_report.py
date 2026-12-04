"""Tests for evaluation report generation, including the JSON round trip."""

import json

from src.eval.generate_report import (
    compute_archetype_metrics,
    generate_markdown_report,
    load_evaluation_results,
)


def _results(recall3=0.5, mrr=0.6):
    per_k = lambda v: {1: v, 3: v, 5: v}
    return {
        "config": {"top_k": 5},
        "aggregated_metrics": {
            "n_test_cases": 2,
            "avg_mrr": mrr,
            "avg_recall": per_k(recall3),
            "avg_precision": per_k(0.2),
            "avg_ndcg": per_k(0.4),
            "avg_exact_match": per_k(0.1),
        },
        "individual_results": [
            {
                "test_case_id": 1,
                "test_case_name": "case a",
                "archetype": "offense",
                "ground_truth": ["A", "B", "C"],
                "prediction_time_ms": 10.0,
                "metrics": {"mrr": 1.0, "recall": per_k(1.0), "ndcg": per_k(1.0)},
            },
            {
                "test_case_id": 2,
                "test_case_name": "case b",
                "archetype": "offense",
                "ground_truth": ["D", "E"],
                "prediction_time_ms": 30.0,
                "metrics": {"mrr": 0.0, "recall": per_k(0.0), "ndcg": per_k(0.0)},
            },
        ],
    }


def _ablations():
    entry = lambda r: {"avg_mrr": r, "avg_recall": {1: r, 3: r}, "avg_ndcg": {1: r, 3: r}}
    return {"baseline": entry(0.3), "type_only": entry(0.5)}


def test_archetype_metrics_average():
    out = compute_archetype_metrics(_results()["individual_results"])
    assert out["offense"]["count"] == 2
    assert out["offense"]["recall_3"] == 0.5
    assert out["offense"]["avg_time"] == 20.0


def test_report_from_in_memory_results():
    report = generate_markdown_report(_results(), _ablations())
    assert "## Overall Performance" in report
    assert "Recall@3 | 0.500" in report
    assert "**Best Recall@3**: type_only" in report
    assert "Meets local target" in report


def test_report_survives_json_round_trip(tmp_path):
    """JSON turns int k keys into strings; the report must still build."""
    rpath, apath = tmp_path / "r.json", tmp_path / "a.json"
    rpath.write_text(json.dumps(_results()))
    apath.write_text(json.dumps(_ablations()))
    report = generate_markdown_report(
        load_evaluation_results(rpath), load_evaluation_results(apath)
    )
    assert "Recall@3 | 0.500" in report
    assert "Challenging Test Cases" in report


def test_unloaded_json_dicts_also_accepted():
    """generate_markdown_report normalises raw json.loads output itself."""
    raw = json.loads(json.dumps(_results()))
    assert "Recall@3 | 0.500" in generate_markdown_report(raw)


def test_low_scores_trigger_recommendations():
    report = generate_markdown_report(_results(recall3=0.1, mrr=0.1))
    assert "Low Recall@3" in report
    assert "Low MRR" in report
