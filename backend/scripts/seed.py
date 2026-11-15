"""
KnowVault V2 — Supreme Legal Advisor
====================================
scripts/seed.py — populate the platform + legal demo KB.

Creates (idempotently):
  1. First superadmin user (from ADMIN_FIRST_EMAIL/PASSWORD).
  2. Ingest the demo legal corpus: Constitution of India (text file or a
     curated constitution.md) + a small landmark case-law pack.

For a real deployment, point LEGAL sources at the portal + crawler instead;
this script is the "one command to see it work" path.

Run (from backend/):
    python -m scripts.seed
"""
from __future__ import annotations

import asyncio
import logging
import sys
import uuid
from pathlib import Path

logging.basicConfig(level=logging.INFO)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: E402  (loads .env + registers router order-independent)
from core import db as dbmod  # noqa: E402
from core.config import settings  # noqa: E402
from core.security import hash_password  # noqa: E402
from ingest.parser import ParsedSource  # noqa: E402
from ingest.pipeline import ingest_source  # noqa: E402
from rag.engine import chunk_text, sniff_legal_citation  # noqa: E402

log = logging.getLogger("seed")


# A compact, real excerpt of the Constitution of India for the demo corpus.
# In production, ingest the full text via URL/webhook/crawler instead.
CONSTITUTION_PRELUDE = """
The Constitution of India (Part III — Fundamental Rights, excerpts):

Article 14. Equality before law. The State shall not deny to any person equality
before the law or the equal protection of the laws within the territory of India.

Article 19. Protection of certain rights regarding freedom of speech, etc.
(1) All citizens shall have the right
 (a) to freedom of speech and expression;
 (b) to assemble peaceably and without arms;
 (c) to form associations or unions;
 (d) to move freely throughout the territory of India;
 (e) to reside and settle in any part of the territory of India; and
 (g) to practise any profession, or to carry on any occupation, trade or business.
(2) Nothing in sub-clause (a) of clause (1) shall affect the operation of any
existing law, or prevent the State from making any law, in so far as such law
imposes reasonable restrictions on the exercise of the right conferred by the
said sub-clause in the interests of the sovereignty and integrity of India,
the security of the State, friendly relations with foreign States, public order,
decency or morality or in relation to contempt of court, defamation or
incitement to an offence.

Article 21. Protection of life and personal liberty. No person shall be deprived
of his life or personal liberty except according to procedure established by law.

Article 32. Remedies for enforcement of rights conferred by this Part.
(1) The right to move the Supreme Court by appropriate proceedings for the
enforcement of the rights conferred by this Part is guaranteed.
(2) The Supreme Court shall have power to issue directions or orders or writs,
including writs in the nature of habeas corpus, mandamus, prohibition, quo
warranto and certiorari, whichever may be appropriate, for the enforcement of
any of the rights conferred by this Part.
"""

CASE_LAW_PACK = [
    {
        "title": "Kesavananda Bharati v. State of Kerala (1973) — Basic Structure",
        "text": """
Kesavananda Bharati v. State of Kerala, AIR 1973 SC 1461. Landmark majority
held that Parliament's amending power under Article 368 is subject to the
"basic structure" of the Constitution. While Parliament may amend any provision,
it cannot destroy or alter the basic features — including the supremacy of the
Constitution, rule of law, separation of powers, judicial review, secularism,
federalism, and the dignity of the individual. The Court overruled the earlier
view in Golak Nath. Fundamental Rights cannot be amended out of the basic
structure. This is the foundational authority on the Constitution's identity
and the limits of constituent power.
""",
        "doc_type": "case_law",
        "source_url": "https://en.wikipedia.org/wiki/Kesavananda_Bharati_v._State_of_Kerala",
    },
    {
        "title": "Vishaka v. State of Rajasthan (1997) — Sexual Harassment",
        "text": """
Vishaka v. State of Rajasthan, AIR 1997 SC 3011. Recognising the absence of
enacted legislation, the Supreme Court laid down guidelines on sexual
harassment at the workplace, drawn from Article 14 (equality), Article 15
(no discrimination on sex), Article 19(1)(g) (right to practice a profession)
and Article 21 (life with dignity). The guidelines were binding until the
Sexual Harassment of Women at Workplace (Prevention, Prohibition and
Redressal) Act, 2013 was enacted. It affirmed that sexual harassment violates
fundamental rights to equality, dignity and life.
""",
        "doc_type": "case_law",
        "source_url": "https://en.wikipedia.org/wiki/Vishaka_v._State_of_Rajasthan",
    },
]


async def main():
    # 1. DB pool
    await dbmod._ensure_pool()

    # 2. Bootstrap superadmin (idempotent)
    exists = await dbmod.fetchrow("SELECT id FROM users WHERE role='superadmin' LIMIT 1")
    admin_email = settings.ADMIN_FIRST_EMAIL.lower()
    if not exists:
        suid = uuid.uuid4()
        await dbmod.execute(
            "INSERT INTO users (id, email, password_hash, full_name, role, tenant_id) "
            "VALUES (%s,%s,%s,'Super Admin','superadmin',NULL)",
            (suid, admin_email, hash_password(settings.ADMIN_FIRST_PASSWORD)),
        )
        log.info("Created superadmin: %s", admin_email)
    else:
        log.info("Superadmin already present: %s", admin_email)

    # 3. Create / find the demo legal tenant
    legal = await dbmod.fetchrow(
        "SELECT id FROM tenants WHERE slug='supreme-legal'"
    )
    if not legal:
        tid = uuid.uuid4()
        import secrets
        await dbmod.execute(
            """
            INSERT INTO tenants (id, slug, name, description, brand_color, legal_mode,
              citation_forced, voice_enabled, llm_provider, llm_model, webhook_secret)
            VALUES (%s,'supreme-legal',%s,%s,%s,TRUE,TRUE,TRUE,'local','qwen2.5:latest',%s)
            """,
            (tid, "Supreme Legal Advisor (Demo)",
             "Constitution of India + landmark case-law Q&A",
             "#7c3aed", secrets.token_urlsafe(24)),
        )
        legal = {"id": tid}
        log.info("Created demo tenant: supreme-legal (%s)", tid)

    # demo voice/chat admin member for the tenant
    member = await dbmod.fetchrow(
        "SELECT id FROM users WHERE email='demo@shivamitcs.com'"
    )
    if not member:
        mid = uuid.uuid4()
        await dbmod.execute(
            "INSERT INTO users (id, email, password_hash, full_name, role, tenant_id) "
            "VALUES (%s,'demo@shivamitcs.com', %s, 'Demo Counsel', 'admin', %s)",
            (mid, hash_password('demo123'), legal["id"]),
        )
        log.info("Created demo admin: demo@shivamitcs.com / demo123")

    # 4. Ingest the Constitution excerpt
    const_src = ParsedSource(
        title="Constitution of India — Fundamental Rights (excerpt)",
        text=CONSTITUTION_PRELUDE,
        mime_type="text/markdown",
        source_type="seed",
        source_ref="seed:constitution-fundamental-rights",
        source_url="https://legislative.gov.in/constitution-of-india/",
        doc_type="constitution",
    )
    r1 = await ingest_source(legal["id"], const_src)
    log.info("Constitution ingest: %s (%d chunks)", r1.get("status"), r1.get("chunks", 0))

    # 5. Ingest the case-law pack
    for case in CASE_LAW_PACK:
        src = ParsedSource(
            title=case["title"],
            text=case["text"],
            mime_type="text/markdown",
            source_type="seed",
            source_ref=f"seed:case:{case['title'].split('(')[0].strip().lower().replace(' ', '-' )[:40]}",
            source_url=case["source_url"],
            doc_type=case["doc_type"],
        )
        r = await ingest_source(legal["id"], src)
        log.info("Case ingest '%s': %s (%d chunks)", case["title"][:40], r.get("status"), r.get("chunks", 0))

    log.info("Seed complete. Open the admin panel and confirm → supreme-legal tenant shows 3 documents.")
    await dbmod.close_pool()


if __name__ == "__main__":
    asyncio.run(main())