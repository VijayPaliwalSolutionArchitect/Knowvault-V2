"""guardrails/pii_redaction/validator.py — PII Sanitizer & Redactor (DPDP 2023 compliant)."""
from __future__ import annotations

import re
from guardrails.core import Action, Decision, log_guardrail


class PIIRedactor:
    """Sanitizes sensitive Personally Identifiable Information (SSN, PAN, Aadhaar, Email, Phone)."""

    PATTERNS = {
        "[REDACTED_SSN]": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        "[REDACTED_AADHAAR]": re.compile(r"\b\d{4}\s\d{4}\s\d{4}\b"),
        "[REDACTED_PAN]": re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]{1}\b"),
        "[REDACTED_EMAIL]": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"),
        "[REDACTED_PHONE]": re.compile(r"\b(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"),
    }

    def check(self, text: str) -> Decision:
        redacted_text = text
        redacted_any = False

        for placeholder, pattern in self.PATTERNS.items():
            if pattern.search(redacted_text):
                redacted_text = pattern.sub(placeholder, redacted_text)
                redacted_any = True

        if redacted_any:
            d = Decision(Action.REDACT, "PII detected and sanitized", sanitized_text=redacted_text)
            log_guardrail("PIIRedactor", d, text)
            return d

        return Decision(Action.ALLOW, "No PII detected", sanitized_text=text)
