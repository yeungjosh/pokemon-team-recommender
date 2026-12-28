"""Unit tests for ablation report helpers (src/eval/run_ablations.py)."""

import json
from types import SimpleNamespace

from src.eval.run_ablations import compare_ablations, save_ablation_results


def _metrics(recall3=0.0, recall5=0.0, mrr=0.0, ndcg3=0.0, ndcg5=0.0):
    """Stand-in for AggregatedMetrics exposing only the attributes the report reads."""
    return SimpleNamespace(
        avg_recall={3: recall3, 5: recall5},
        avg_mrr=mrr,
        avg_ndcg={3: ndcg3, 5: ndcg5},
        to_dict=lambda: {"mrr": mrr, "recall@3": recall3},
    )


def test_compare_ablations_summary_table_has_one_row_per_config():
    results = {
        "baseline": _metrics(0.5, 0.6, 0.4, 0.45, 0.55),
        "type_only": _metrics(0.3, 0.4, 0.2, 0.25, 0.35),
    }
    report = compare_ablations(results)

    assert report.startswith("# Ablation Study Results")
    assert "| baseline" in report and "| type_only" in report
    assert "| 0.500 | 0.600 | 0.400 | 0.450 | 0.550 |" in report


def test_compare_ablations_picks_best_config_per_metric():
    results = {
        "baseline": _metrics(recall3=0.5, mrr=0.2),
        "meta_only": _metrics(recall3=0.3, mrr=0.9),
    }
    report = compare_ablations(results)

    assert "- **Recall@3**: baseline (0.500)" in report
    assert "- **MRR**: meta_only (0.900)" in report


def test_compare_ablations_baseline_section_only_when_present():
    with_baseline = compare_ablations({"baseline": _metrics(recall3=0.5)})
    without = compare_ablations({"type_only": _metrics(recall3=0.5)})

    assert "Baseline performance" in with_baseline
    assert "Baseline performance" not in without


def test_compare_ablations_component_section_requires_all_three_components():
    partial = compare_ablations({
        "type_only": _metrics(), "meta_only": _metrics(),
    })
    full = compare_ablations({
        "type_only": _metrics(recall3=0.1),
        "meta_only": _metrics(recall3=0.2),
        "role_only": _metrics(recall3=0.3),
    })

    assert "Individual Component Performance" not in partial
    assert "Individual Component Performance" in full
    assert "**Meta coverage only**: Recall@3=0.200" in full


def test_save_ablation_results_writes_json_and_creates_parent_dirs(tmp_path):
    out = tmp_path / "nested" / "dir" / "ablations.json"
    save_ablation_results({"baseline": _metrics(recall3=0.5, mrr=0.4)}, out)

    assert json.loads(out.read_text()) == {"baseline": {"mrr": 0.4, "recall@3": 0.5}}
