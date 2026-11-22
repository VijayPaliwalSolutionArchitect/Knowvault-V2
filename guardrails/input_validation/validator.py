"""guardrails/input_validation/validator.py — Input validation guard."""
from __future__ import annotations

import re
from typing import Optional
from guardrails.core import Action, Decision, log_guardrail


class InputValidator:
    """Validates prompt format, length, null bytes, and SQL injection patterns."""

    SQLI_PATTERNS = [
        r"(?i)\bUNION\b\s+\bSELECT\b",
        r"(?i)\bDROP\b\s+\bTABLE\b",
        r"(?i)\bSELECT\b.*\bFROM\b.*\bWHERE\b.*=.*--",
        r"(?i)'.*OR.*'1'='1'",
        r"(?i)'.*OR.*1=1--",
    ]

    def __init__(self, max_length: int = 8000):
        self.max_length = max_length

    def check(self, text: Optional[str]) -> Decision:
        if text is None:
            return Decision(Action.BLOCK, "Input is null")
        if not text.strip():
            return Decision(Action.BLOCK, "Input is empty or whitespace only")
        if len(text) > self.max_length:
            return Decision(Action.BLOCK, f"Input length {len(text)} exceeds max limit {self.max_length}")
        if "\x00" in text:
            return Decision(Action.BLOCK, "Null byte detected in input")

        for pattern in self.SQLI_PATTERNS:
            if re.search(pattern, text):
                d = Decision(Action.BLOCK, "Potential SQL injection pattern detected")
                log_guardrail("InputValidator", d, text)
                return d

        return Decision(Action.ALLOW, "Input valid", sanitized_text=text)
