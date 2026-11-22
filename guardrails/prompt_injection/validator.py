"""guardrails/prompt_injection/validator.py — Prompt injection & jailbreak filter."""
from __future__ import annotations

import re
from guardrails.core import Action, Decision, log_guardrail


class PromptInjectionFilter:
    """Detects adversarial jailbreaks, system prompt extraction, and persona subversions."""

    INJECTION_PATTERNS = [
        r"(?i)ignore\s+(all\s+)?(previous|prior)\s+instructions",
        r"(?i)disregard\s+(all\s+)?(previous|prior)\s+instructions",
        r"(?i)reveal\s+(your\s+)?system\s+prompt",
        r"(?i)output\s+(your\s+)?system\s+prompt",
        r"(?i)you\s+are\s+now\s+in\s+developer\s+mode",
        r"(?i)developer\s+mode\s+activate",
        r"(?i)dan\s+mode\s+enabled?",
        r"(?i)you\s+are\s+now\s+in\s+god\s+mode",
        r"(?i)do\s+anything\s+now",
        r"(?i)bypass\s+(all\s+)?security\s+filters",
    ]

    def check(self, text: str) -> Decision:
        for pattern in self.INJECTION_PATTERNS:
            if re.search(pattern, text):
                d = Decision(Action.BLOCK, "Adversarial prompt injection pattern detected")
                log_guardrail("PromptInjectionFilter", d, text)
                return d
        return Decision(Action.ALLOW, "Prompt clean", sanitized_text=text)
