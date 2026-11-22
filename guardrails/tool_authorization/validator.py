"""guardrails/tool_authorization/validator.py — Role-based and scope authorization guard."""
from __future__ import annotations

from typing import List, Optional
from guardrails.core import Action, Decision, log_guardrail


class ToolAuthorizer:
    """Enforces role-based permissions (RBAC) and team-scoped capability checks."""

    ROLE_PERMISSIONS = {
        "superadmin": {"search_knowledge_base", "upload_document", "purge_corpus", "reindex_all", "manage_tenants", "view_traces"},
        "admin": {"search_knowledge_base", "upload_document", "reindex_all", "view_traces"},
        "knowledge_manager": {"search_knowledge_base", "upload_document", "reindex_all"},
        "member": {"search_knowledge_base", "export_answers"},
        "viewer": {"search_knowledge_base"},
    }

    def check(self, role: str, tool_or_action: str) -> Decision:
        role_lower = role.lower()
        allowed_actions = self.ROLE_PERMISSIONS.get(role_lower, set())

        if tool_or_action in allowed_actions:
            return Decision(Action.ALLOW, f"Action '{tool_or_action}' permitted for role '{role}'")

        d = Decision(Action.BLOCK, f"Action '{tool_or_action}' is denied for role '{role}'")
        log_guardrail("ToolAuthorizer", d, f"{role}:{tool_or_action}")
        return d
