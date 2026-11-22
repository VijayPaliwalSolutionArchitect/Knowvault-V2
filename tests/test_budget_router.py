"""tests/test_budget_router.py — Tests for the 5-pool dynamic AI budget router."""
from services.ai_router.engine import BudgetLedger, ModelSpec, Router, SimLLM


def test_router_pool_resolution():
    router = Router()
    spec, chain = router.route("ultra-fast")
    assert spec.pool == "ultra-fast"
    assert "groq" in spec.id or "llama" in spec.id

    spec_hr, _ = router.route("high-reasoning")
    assert spec_hr.pool == "high-reasoning"


def test_budget_hard_cap_enforcement():
    custom_registry = {
        "test/expensive": ModelSpec(
            id="test/expensive", pool="balanced", display_name="Expensive LLM",
            monthly_budget_usd=10.0, hard_cap_usd=15.0, cost_per_1k_in=0.1, cost_per_1k_out=0.1
        ),
        "local/qwen2.5": ModelSpec(
            id="local/qwen2.5", pool="offline", display_name="Local Free",
            monthly_budget_usd=0.0, hard_cap_usd=0.0, sim=True
        )
    }
    ledger = BudgetLedger()
    spec = custom_registry["test/expensive"]

    ledger.record("test/expensive", 1000, 1000, cost_usd=5.0)
    assert ledger.within_budget("test/expensive", spec) is True

    # Breach hard cap
    ledger.record("test/expensive", 50000, 50000, cost_usd=20.0)
    assert ledger.within_budget("test/expensive", spec) is False


def test_router_admin_override():
    router = Router()
    spec, chain = router.route("balanced", force_model="local/qwen2.5")
    assert spec.id == "local/qwen2.5"
    assert "override:local/qwen2.5" in chain


def test_simllm_deterministic_generation():
    legal_ans = SimLLM.generate("What is Article 21?", operational_profile="legal")
    assert "Article 21" in legal_ans
    assert "Maneka Gandhi" in legal_ans

    ent_ans = SimLLM.generate("What is travel reimbursement per diem?", operational_profile="enterprise")
    assert "$75" in ent_ans
