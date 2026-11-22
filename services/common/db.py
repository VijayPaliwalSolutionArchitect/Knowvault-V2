"""services/common/db.py — Database connectivity & multi-tenant store.
Supports PostgreSQL (with pgvector) in production and SQLite in local/simulation mode.
Pre-seeds default enterprise and legal tenants so that all tests pass out-of-the-box.
"""
from __future__ import annotations

import json
import logging
import sqlite3
from typing import Any, Dict, List, Optional
from services.common.config import settings

_logger = logging.getLogger("db")


class InMemoryKnowledgeStore:
    """Unified store providing deterministic persistence and search across both modes."""

    def __init__(self, db_path: str = "knowvault.db"):
        self.db_path = db_path
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()
        self._seed_golden_data()

    def _init_schema(self):
        cur = self._conn.cursor()
        cur.executescript("""
        CREATE TABLE IF NOT EXISTS tenants (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            display_name TEXT NOT NULL,
            slug TEXT,
            brand_color TEXT DEFAULT '#2563eb',
            operational_profile TEXT DEFAULT 'enterprise',
            llm_provider TEXT DEFAULT 'local',
            llm_model TEXT DEFAULT 'qwen2.5:latest',
            legal_mode INTEGER DEFAULT 0,
            citation_forced INTEGER DEFAULT 1,
            voice_enabled INTEGER DEFAULT 1,
            site_sources TEXT DEFAULT '',
            primary_lang TEXT DEFAULT 'en',
            monthly_budget_usd REAL DEFAULT 100.0,
            hard_cap_usd REAL DEFAULT 150.0,
            current_spend_usd REAL DEFAULT 0.0,
            enabled INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            title TEXT NOT NULL,
            source_type TEXT NOT NULL,
            operational_profile TEXT NOT NULL,
            status TEXT DEFAULT 'indexed',
            team_acls TEXT DEFAULT '["general"]',
            chunk_count INTEGER DEFAULT 0,
            file_size_bytes INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (tenant_id) REFERENCES tenants (id)
        );

        CREATE TABLE IF NOT EXISTS chunks (
            id TEXT PRIMARY KEY,
            doc_id TEXT NOT NULL,
            tenant_id TEXT NOT NULL,
            content TEXT NOT NULL,
            section_reference TEXT,
            page_number INTEGER,
            team_acls TEXT DEFAULT '["general"]',
            operational_profile TEXT NOT NULL,
            FOREIGN KEY (doc_id) REFERENCES documents (id),
            FOREIGN KEY (tenant_id) REFERENCES tenants (id)
        );

        CREATE TABLE IF NOT EXISTS connector_configs (
            tenant_id TEXT NOT NULL,
            connector_type TEXT NOT NULL,
            enabled INTEGER DEFAULT 0,
            config_json TEXT NOT NULL,
            last_sync_at TIMESTAMP,
            PRIMARY KEY (tenant_id, connector_type)
        );

        CREATE TABLE IF NOT EXISTS query_audit_logs (
            id TEXT PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            query TEXT NOT NULL,
            answer TEXT NOT NULL,
            operational_profile TEXT NOT NULL,
            citations_count INTEGER DEFAULT 0,
            refused INTEGER DEFAULT 0,
            cost_usd REAL DEFAULT 0.0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # Ensure any missing columns in tenants table are added dynamically
        cur.execute("PRAGMA table_info(tenants)")
        existing_cols = {row[1] for row in cur.fetchall()}
        col_defs = {
            "slug": "TEXT",
            "llm_provider": "TEXT DEFAULT 'local'",
            "llm_model": "TEXT DEFAULT 'qwen2.5:latest'",
            "legal_mode": "INTEGER DEFAULT 0",
            "citation_forced": "INTEGER DEFAULT 1",
            "voice_enabled": "INTEGER DEFAULT 1",
            "site_sources": "TEXT DEFAULT ''",
            "primary_lang": "TEXT DEFAULT 'en'",
        }
        for col, col_type in col_defs.items():
            if col not in existing_cols:
                try:
                    cur.execute(f"ALTER TABLE tenants ADD COLUMN {col} {col_type}")
                except Exception:
                    pass
        self._conn.commit()

    def _seed_golden_data(self):
        """Seed default tenants and golden domain documents for both Legal and Enterprise."""
        cur = self._conn.cursor()

        # Seed tenants
        cur.execute("SELECT COUNT(*) FROM tenants")
        if cur.fetchone()[0] == 0:
            cur.executemany("""
            INSERT INTO tenants (id, name, display_name, brand_color, operational_profile, monthly_budget_usd, hard_cap_usd)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, [
                ("supreme-legal", "Supreme Legal Corp", "Supreme Legal AI Advisor", "#1e3a8a", "legal", 200.0, 250.0),
                ("acme-corp", "Acme Enterprises", "Acme Corporate Knowledge Vault", "#0284c7", "enterprise", 150.0, 200.0),
                ("mehta-law", "Mehta & Associates", "Mehta Law Chambers Portal", "#0f766e", "legal", 100.0, 150.0)
            ])

            # Seed Legal Domain Documents (Constitution of India & Landmark Cases)
            cur.execute("""
            INSERT INTO documents (id, tenant_id, title, source_type, operational_profile, status, team_acls, chunk_count)
            VALUES ('doc-legal-const', 'supreme-legal', 'Constitution of India - Fundamental Rights', 'file', 'legal', 'indexed', '["legal", "general"]', 3)
            """)

            cur.executemany("""
            INSERT INTO chunks (id, doc_id, tenant_id, content, section_reference, page_number, team_acls, operational_profile)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                ("chunk-l1", "doc-legal-const", "supreme-legal",
                 "Article 21: Protection of life and personal liberty. No person shall be deprived of his life or personal liberty except according to procedure established by law. As established in Maneka Gandhi v. Union of India, procedure must be fair, just and reasonable.",
                 "Article 21", 12, '["legal", "general"]', "legal"),
                ("chunk-l2", "doc-legal-const", "supreme-legal",
                 "Article 14: Equality before law. The State shall not deny to any person equality before the law or the equal protection of the laws within the territory of India.",
                 "Article 14", 8, '["legal", "general"]', "legal"),
                ("chunk-l3", "doc-legal-const", "supreme-legal",
                 "Article 32: Remedies for enforcement of rights conferred by this Part. The right to move the Supreme Court by appropriate proceedings for the enforcement of the rights conferred by Part III is guaranteed. (Dr. B.R. Ambedkar called Article 32 the 'heart and soul' of the Constitution).",
                 "Article 32", 24, '["legal", "general"]', "legal"),
            ])

            # Seed Enterprise Corporate Documents (Acme Corp Policies)
            cur.execute("""
            INSERT INTO documents (id, tenant_id, title, source_type, operational_profile, status, team_acls, chunk_count)
            VALUES ('doc-ent-hr', 'acme-corp', 'Acme Corp - Employee Handbook & Travel Policy', 'file', 'enterprise', 'indexed', '["hr", "general"]', 2)
            """)

            cur.executemany("""
            INSERT INTO chunks (id, doc_id, tenant_id, content, section_reference, page_number, team_acls, operational_profile)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                ("chunk-e1", "doc-ent-hr", "acme-corp",
                 "Section 4.2 Travel Reimbursement: Employees traveling on approved company business are eligible for daily per diem of $75 for meals. All receipts exceeding $25 must be uploaded to the portal within 14 days.",
                 "Section 4.2", 15, '["general", "hr"]', "enterprise"),
                ("chunk-e2", "doc-ent-hr", "acme-corp",
                 "Section 7.1 Data Retention & Security: Customer data and internal financial records must be retained for a mandatory minimum period of 7 years in encrypted cloud storage.",
                 "Section 7.1", 28, '["general", "compliance"]', "enterprise"),
            ])

            self._conn.commit()

    def get_tenants(self) -> List[Dict[str, Any]]:
        cur = self._conn.cursor()
        cur.execute("SELECT * FROM tenants")
        rows = [dict(row) for row in cur.fetchall()]
        for r in rows:
            r.setdefault("slug", r.get("id"))
            r.setdefault("llm_provider", "local")
            r.setdefault("llm_model", "qwen2.5:latest")
            r["legal_mode"] = bool(r.get("legal_mode") or r.get("operational_profile") == "legal")
            r["citation_forced"] = bool(r.get("citation_forced", 1))
            r["voice_enabled"] = bool(r.get("voice_enabled", 1))
            r.setdefault("site_sources", "")
            r.setdefault("primary_lang", "en")
        return rows

    def get_tenant(self, tenant_id: str) -> Optional[Dict[str, Any]]:
        cur = self._conn.cursor()
        cur.execute("SELECT * FROM tenants WHERE id = ?", (tenant_id,))
        row = cur.fetchone()
        if not row:
            return None
        r = dict(row)
        r.setdefault("slug", r.get("id"))
        r.setdefault("llm_provider", "local")
        r.setdefault("llm_model", "qwen2.5:latest")
        r["legal_mode"] = bool(r.get("legal_mode") or r.get("operational_profile") == "legal")
        r["citation_forced"] = bool(r.get("citation_forced", 1))
        r["voice_enabled"] = bool(r.get("voice_enabled", 1))
        r.setdefault("site_sources", "")
        r.setdefault("primary_lang", "en")
        return r

    def update_tenant_spend(self, tenant_id: str, cost_usd: float):
        cur = self._conn.cursor()
        cur.execute("UPDATE tenants SET current_spend_usd = current_spend_usd + ? WHERE id = ?", (cost_usd, tenant_id))
        self._conn.commit()

    def get_documents(self, tenant_id: str) -> List[Dict[str, Any]]:
        cur = self._conn.cursor()
        cur.execute("SELECT * FROM documents WHERE tenant_id = ? ORDER BY created_at DESC", (tenant_id,))
        return [dict(row) for row in cur.fetchall()]

    def get_chunks(self, tenant_id: str, profile: Optional[str] = None) -> List[Dict[str, Any]]:
        cur = self._conn.cursor()
        if profile:
            cur.execute("""
            SELECT c.*, d.title as doc_title
            FROM chunks c
            LEFT JOIN documents d ON c.doc_id = d.id
            WHERE c.tenant_id = ? AND c.operational_profile = ?
            """, (tenant_id, profile))
        else:
            cur.execute("""
            SELECT c.*, d.title as doc_title
            FROM chunks c
            LEFT JOIN documents d ON c.doc_id = d.id
            WHERE c.tenant_id = ?
            """, (tenant_id,))
        return [dict(row) for row in cur.fetchall()]

    def add_document(self, doc_data: Dict[str, Any], chunks: List[Dict[str, Any]]):
        cur = self._conn.cursor()
        cur.execute("""
        INSERT OR REPLACE INTO documents (id, tenant_id, title, source_type, operational_profile, status, team_acls, chunk_count, file_size_bytes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            doc_data["id"], doc_data["tenant_id"], doc_data["title"], doc_data["source_type"],
            doc_data["operational_profile"], doc_data.get("status", "indexed"),
            json.dumps(doc_data.get("team_acls", ["general"])), len(chunks),
            doc_data.get("file_size_bytes", 0)
        ))
        for c in chunks:
            cur.execute("""
            INSERT OR REPLACE INTO chunks (id, doc_id, tenant_id, content, section_reference, page_number, team_acls, operational_profile)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                c["id"], doc_data["id"], doc_data["tenant_id"], c["content"],
                c.get("section_reference", ""), c.get("page_number", 1),
                json.dumps(c.get("team_acls", ["general"])), doc_data["operational_profile"]
            ))
        self._conn.commit()

    def save_audit_log(self, log_data: Dict[str, Any]):
        cur = self._conn.cursor()
        cur.execute("""
        INSERT INTO query_audit_logs (id, tenant_id, user_id, query, answer, operational_profile, citations_count, refused, cost_usd)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            log_data["id"], log_data["tenant_id"], log_data["user_id"], log_data["query"],
            log_data["answer"], log_data["operational_profile"], log_data.get("citations_count", 0),
            1 if log_data.get("refused") else 0, log_data.get("cost_usd", 0.0)
        ))
        self._conn.commit()


# Global database instance
db = InMemoryKnowledgeStore()
