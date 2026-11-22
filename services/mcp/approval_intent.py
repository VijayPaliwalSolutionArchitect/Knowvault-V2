"""services/mcp/approval_intent.py — Human-in-the-Loop Write Governance Broker.
Guarantees mutations (corpus purging, reindexing, ACL changes) require explicit confirmation.
"""
from __future__ import annotations

import enum
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


class ApprovalStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass
class ApprovalIntent:
    id: str
    tenant_id: str
    actor: str
    actor_role: str
    action: str                        # "purge_vectors", "modify_acl", "reindex_all"
    target_resource: str
    fields_before: Dict[str, Any]
    fields_after: Dict[str, Any]
    status: ApprovalStatus = ApprovalStatus.PENDING
    approver: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    resolved_at: Optional[float] = None


class MemoryApprovalStore:
    def __init__(self):
        self._intents: Dict[str, ApprovalIntent] = {}

    def save(self, intent: ApprovalIntent):
        self._intents[intent.id] = intent

    def get(self, intent_id: str) -> Optional[ApprovalIntent]:
        return self._intents.get(intent_id)

    def list_pending(self, tenant_id: str) -> List[ApprovalIntent]:
        return [
            intent for intent in self._intents.values()
            if intent.tenant_id == tenant_id and intent.status == ApprovalStatus.PENDING
        ]


class ApprovalBroker:
    def __init__(self, store: Optional[MemoryApprovalStore] = None):
        self.store = store or MemoryApprovalStore()

    def enqueue(
        self,
        tenant_id: str,
        actor: str,
        actor_role: str,
        action: str,
        target_resource: str,
        fields_before: Dict[str, Any],
        fields_after: Dict[str, Any]
    ) -> ApprovalIntent:
        intent = ApprovalIntent(
            id=f"appr-{uuid.uuid4().hex[:8]}",
            tenant_id=tenant_id,
            actor=actor,
            actor_role=actor_role,
            action=action,
            target_resource=target_resource,
            fields_before=fields_before,
            fields_after=fields_after
        )
        self.store.save(intent)
        return intent

    def approve(self, intent_id: str, approver: str) -> ApprovalIntent:
        intent = self.store.get(intent_id)
        if not intent:
            raise KeyError(f"Intent {intent_id} not found")
        intent.status = ApprovalStatus.APPROVED
        intent.approver = approver
        intent.resolved_at = time.time()
        self.store.save(intent)
        return intent

    def reject(self, intent_id: str, approver: str) -> ApprovalIntent:
        intent = self.store.get(intent_id)
        if not intent:
            raise KeyError(f"Intent {intent_id} not found")
        intent.status = ApprovalStatus.REJECTED
        intent.approver = approver
        intent.resolved_at = time.time()
        self.store.save(intent)
        return intent
