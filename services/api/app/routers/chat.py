"""services/api/app/routers/chat.py — RAG Conversational Q&A with Guardrails & 5-Pool Router."""
import time
import uuid
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.ai_router.engine import global_router
from services.common.db import db
from services.common.models import OperationalProfile, QueryRequest, QueryResponse
from guardrails.loader import get_guardrail_pipeline
from services.rag.hybrid_engine import get_rag_engine

router = APIRouter()


@router.post("/")
def chat_query(req: QueryRequest) -> QueryResponse:
    start_time = time.time()
    guardrails = get_guardrail_pipeline()
    rag = get_rag_engine()
    router_engine = global_router

    # 1. Guardrail Entry Checks (Input Validation + Injection + PII Redaction)
    decision = guardrails.process_incoming(req.message, user_role=req.user_role.value)
    if decision.blocked:
        raise HTTPException(status_code=400, detail=f"Guardrail blocked query: {decision.reason}")

    sanitized_query = decision.sanitized_text or req.message

    # 2. Resolve Operational Profile (Legal vs Enterprise)
    tenant = db.get_tenant(req.tenant_id)
    default_profile_str = tenant["operational_profile"] if tenant else "enterprise"
    resolved_profile = req.operational_profile or OperationalProfile(default_profile_str)

    # 3. Hybrid RAG Retrieval (BM25 + Dense + RRF + Citation Synthesis)
    retrieval_res = rag.retrieve(
        query=sanitized_query,
        tenant_id=req.tenant_id,
        user_teams=req.user_teams,
        operational_profile=resolved_profile
    )

    # 4. Refusal Policy Gate
    if retrieval_res.refused:
        latency = (time.time() - start_time) * 1000
        ans = retrieval_res.refusal_reason or "I could not find sufficient evidence in your organization's documents."
        return QueryResponse(
            answer=ans,
            citations=[],
            operational_profile=resolved_profile,
            refused=True,
            refusal_reason=retrieval_res.refusal_reason,
            model_used="guardrail/refusal-gate",
            latency_ms=round(latency, 2),
            claims_verified=True
        )

    # 5. Route to AI Model Pool (Balanced or High-Reasoning based on profile)
    pool = "high-reasoning" if resolved_profile == OperationalProfile.LEGAL else "balanced"
    llm_res = router_engine.execute(pool, sanitized_query, operational_profile=resolved_profile.value)

    # 6. Compliance Citation Verification
    compliance_check = guardrails.compliance.check_citations(
        llm_res["text"], retrieval_res.citations, resolved_profile.value
    )

    latency = (time.time() - start_time) * 1000

    # 7. Audit log & Spend recording
    db.save_audit_log({
        "id": f"aud-{uuid.uuid4().hex[:8]}",
        "tenant_id": req.tenant_id,
        "user_id": req.user_id,
        "query": sanitized_query,
        "answer": llm_res["text"],
        "operational_profile": resolved_profile.value,
        "citations_count": len(retrieval_res.citations),
        "refused": False,
        "cost_usd": llm_res["cost_usd"]
    })
    db.update_tenant_spend(req.tenant_id, llm_res["cost_usd"])

    return QueryResponse(
        answer=llm_res["text"],
        citations=retrieval_res.citations,
        operational_profile=resolved_profile,
        refused=False,
        model_used=llm_res["model_id"],
        cost_usd=llm_res["cost_usd"],
        latency_ms=round(latency, 2),
        trace_id=f"trc-{uuid.uuid4().hex[:8]}",
        claims_verified=compliance_check.allowed
    )
