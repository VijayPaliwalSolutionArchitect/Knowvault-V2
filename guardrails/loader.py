"""guardrails/loader.py — Unified Guardrail Pipeline orchestrating all defenses."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from guardrails.core import Action, Decision
from guardrails.input_validation.validator import InputValidator
from guardrails.prompt_injection.validator import PromptInjectionFilter
from guardrails.pii_redaction.validator import PIIRedactor
from guardrails.tool_authorization.validator import ToolAuthorizer
from guardrails.compliance_policies.validator import CompliancePolicyGuard
from guardrails.escalation_policies.validator import EscalationPolicy


class GuardrailPipeline:
    """End-to-end guardrail enforcement pipeline."""

    def __init__(self):
        self.input_validator = InputValidator()
        self.prompt_filter = PromptInjectionFilter()
        self.pii_redactor = PIIRedactor()
        self.authorizer = ToolAuthorizer()
        self.compliance = CompliancePolicyGuard()
        self.escalation = EscalationPolicy()

    def process_incoming(self, prompt: str, user_role: str = "member") -> Decision:
        """Runs input validation, prompt injection filter, PII redaction, and escalation detection."""
        # 1. Input Validation
        d1 = self.input_validator.check(prompt)
        if d1.blocked:
            return d1

        # 2. Prompt Injection
        d2 = self.prompt_filter.check(prompt)
        if d2.blocked:
            return d2

        # 3. Escalation check
        d3 = self.escalation.check(prompt)
        if d3.escalated:
            return d3

        # 4. PII Redaction
        d4 = self.pii_redactor.check(prompt)
        return d4


_pipeline = GuardrailPipeline()


def get_guardrail_pipeline() -> GuardrailPipeline:
    return _pipeline
