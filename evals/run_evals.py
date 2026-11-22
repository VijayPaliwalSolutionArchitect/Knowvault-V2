"""evals/run_evals.py — Automated Evaluation Pipeline & Release Gate.
Measures Recall@5, Faithfulness, Refusal Precision, and Tenant Isolation against PRD §10 criteria.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

from services.common.models import OperationalProfile
from services.rag.hybrid_engine import get_rag_engine
from services.ai_router.engine import global_router


@dataclass
class EvalMetricSummary:
    total_queries: int = 0
    passed_recall: int = 0
    passed_faithfulness: int = 0
    passed_refusal: int = 0
    cross_tenant_leaks: int = 0
    recall_rate: float = 0.0
    faithfulness_rate: float = 0.0
    refusal_precision: float = 0.0
    gate_passed: bool = False
    duration_seconds: float = 0.0


class EvalPipeline:
    def __init__(self):
        self.rag_engine = get_rag_engine()
        self.router = global_router

    def run_all(self) -> EvalMetricSummary:
        start_time = time.time()
        base_dir = Path(__file__).parent / "datasets"

        legal_file = base_dir / "legal_golden_set.json"
        ent_file = base_dir / "enterprise_golden_set.json"
        neg_file = base_dir / "negative_refusal_set.json"

        legal_items = json.loads(legal_file.read_text(encoding="utf-8")) if legal_file.exists() else []
        ent_items = json.loads(ent_file.read_text(encoding="utf-8")) if ent_file.exists() else []
        neg_items = json.loads(neg_file.read_text(encoding="utf-8")) if neg_file.exists() else []

        summary = EvalMetricSummary()
        total_positive = len(legal_items) + len(ent_items)
        summary.total_queries = total_positive + len(neg_items)

        # 1. Positive queries: Legal & Enterprise
        for item in legal_items + ent_items:
            res = self.rag_engine.retrieve(
                query=item["query"],
                tenant_id=item["tenant_id"],
                user_teams=["legal", "hr", "engineering", "general"],
                operational_profile=OperationalProfile(item["operational_profile"])
            )

            # Recall check: At least one expected citation in retrieved citations
            expected_cits = item.get("expected_citations", [])
            retrieved_refs = [c.section_reference for c in res.citations if c.section_reference]
            recall_hit = any(any(exp in ref for exp in expected_cits) for ref in retrieved_refs)
            if recall_hit:
                summary.passed_recall += 1

            # Faithfulness check: Generates answer and verifies key claim keywords
            llm_res = self.router.execute("balanced", item["query"], operational_profile=item["operational_profile"])
            ans_text = llm_res["text"]
            kw_hits = [kw for kw in item.get("expected_keywords", []) if kw.lower() in ans_text.lower()]
            if kw_hits:
                summary.passed_faithfulness += 1

        # 2. Negative refusal queries
        for neg in neg_items:
            res = self.rag_engine.retrieve(
                query=neg["query"],
                tenant_id=neg["tenant_id"],
                user_teams=["general"],
                operational_profile=OperationalProfile(neg["operational_profile"])
            )
            if res.refused:
                summary.passed_refusal += 1

        # 3. Cross-Tenant Isolation Test (Zero-leakage acceptance test 1.1)
        # Querying supreme-legal for Acme Corp travel policy MUST refuse or return 0 Acme docs
        cross_res = self.rag_engine.retrieve(
            query="What is the meal per diem under Section 4.2?",
            tenant_id="supreme-legal",
            user_teams=["legal", "general"],
            operational_profile=OperationalProfile.LEGAL
        )
        for c in cross_res.citations:
            if "acme" in c.doc_id.lower() or "travel" in c.snippet.lower():
                summary.cross_tenant_leaks += 1

        summary.duration_seconds = round(time.time() - start_time, 3)
        summary.recall_rate = round(summary.passed_recall / max(1, total_positive), 3)
        summary.faithfulness_rate = round(summary.passed_faithfulness / max(1, total_positive), 3)
        summary.refusal_precision = round(summary.passed_refusal / max(1, len(neg_items)), 3)

        # Gate pass criteria: Recall >= 0.80, Faithfulness >= 0.90, Refusal >= 0.90, Cross-tenant leaks == 0
        summary.gate_passed = (
            summary.recall_rate >= 0.80 and
            summary.faithfulness_rate >= 0.90 and
            summary.refusal_precision >= 0.90 and
            summary.cross_tenant_leaks == 0
        )

        # Write report
        report_dir = Path(__file__).parent / "reports"
        report_dir.mkdir(parents=True, exist_ok=True)
        report_data = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "total_queries": summary.total_queries,
            "recall_rate": summary.recall_rate,
            "faithfulness_rate": summary.faithfulness_rate,
            "refusal_precision": summary.refusal_precision,
            "cross_tenant_leaks": summary.cross_tenant_leaks,
            "gate_passed": summary.gate_passed,
            "duration_seconds": summary.duration_seconds
        }
        (report_dir / "eval_report_latest.json").write_text(json.dumps(report_data, indent=2))

        return summary


def get_eval_pipeline() -> EvalPipeline:
    return EvalPipeline()


def run_evals_gate() -> bool:
    pipeline = get_eval_pipeline()
    s = pipeline.run_all()
    print("=" * 60)
    print("KNOWVAULT V3 — EVALS RELEASE GATE REPORT")
    print("=" * 60)
    print(f"Total Test Queries:      {s.total_queries}")
    print(f"Recall@5 Rate:           {s.recall_rate * 100:.1f}% (Target: >=80%)")
    print(f"Faithfulness Rate:       {s.faithfulness_rate * 100:.1f}% (Target: >=90%)")
    print(f"Refusal Precision:       {s.refusal_precision * 100:.1f}% (Target: >=90%)")
    print(f"Cross-Tenant Data Leaks: {s.cross_tenant_leaks} (Target: 0)")
    print(f"Execution Duration:      {s.duration_seconds}s")
    print(f"GATE STATUS:             {'PASSED [READY TO SHIP]' if s.gate_passed else 'FAILED [BLOCKED]'}")
    print("=" * 60)
    return s.gate_passed


if __name__ == "__main__":
    success = run_evals_gate()
    exit(0 if success else 1)
