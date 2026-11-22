"""guardrails/compliance_policies/validator.py — Legal & Corporate Compliance Verification."""
from __future__ import annotations

from typing import Any, Dict, List
from guardrails.core import Action, Decision, log_guardrail


class CompliancePolicyGuard:
    """Verifies that generated answers cite verified sources and adhere to the refusal policy."""

    def check_citations(self, answer: str, citations: List[Any], operational_profile: str) -> Decision:
        # In legal mode, factual claims must carry statutory or case law citations
        if operational_profile == "legal" and not citations and len(answer) > 80:
            if "could not find sufficient evidence" in answer.lower():
                return Decision(Action.ALLOW, "Refusal policy appropriately honored")
            d = Decision(Action.BLOCK, "Legal operational profile requires verified Article/Statute citations")
            log_guardrail("CompliancePolicyGuard", d, answer)
            return d

        return Decision(Action.ALLOW, "Compliance checks satisfied")
