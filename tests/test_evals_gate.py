"""tests/test_evals_gate.py — Release-blocking evals gate test."""
from evals.run_evals import get_eval_pipeline


def test_evals_gate_release_criteria():
    pipeline = get_eval_pipeline()
    summary = pipeline.run_all()

    assert summary.recall_rate >= 0.80, f"Recall {summary.recall_rate} < 0.80"
    assert summary.faithfulness_rate >= 0.90, f"Faithfulness {summary.faithfulness_rate} < 0.90"
    assert summary.refusal_precision >= 0.90, f"Refusal {summary.refusal_precision} < 0.90"
    assert summary.cross_tenant_leaks == 0, f"Cross-tenant leaks detected: {summary.cross_tenant_leaks}"
    assert summary.gate_passed is True
