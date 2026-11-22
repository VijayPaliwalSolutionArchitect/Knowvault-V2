"""guardrails/escalation_policies/validator.py — Escalation and anomaly detection guard."""
from __future__ import annotations

import re
from guardrails.core import Action, Decision, log_guardrail


class EscalationPolicy:
    """Detects critical compliance emergencies, whistleblower signals, or legal disputes needing human escalation."""

    CRITICAL_TRIGGERS = [
        r"(?i)bribery",
        r"(?i)money\s+laundering",
        r"(?i)subpoena",
        r"(?i)regulatory\s+raid",
        r"(?i)whistleblower\s+complaint",
    ]

    def check(self, text: str) -> Decision:
        for trigger in self.CRITICAL_TRIGGERS:
            if re.search(trigger, text):
                d = Decision(Action.ESCALATE, f"Critical compliance keyword detected: '{trigger}'")
                log_guardrail("EscalationPolicy", d, text)
                return d
        return Decision(Action.ALLOW, "No escalation needed")
