"""services/api/app/routers/export.py — Compliance Q&A Export (JSON, CSV)."""
import csv
import io
import json
from fastapi import APIRouter, Response
from services.common.db import db

router = APIRouter()


@router.get("/csv")
def export_audit_csv(tenant_id: str = "supreme-legal"):
    cur = db._conn.cursor()
    cur.execute("SELECT * FROM query_audit_logs WHERE tenant_id = ? ORDER BY created_at DESC", (tenant_id,))
    rows = cur.fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "tenant_id", "user_id", "query", "answer", "operational_profile", "citations_count", "refused", "cost_usd", "created_at"])

    for r in rows:
        writer.writerow([r["id"], r["tenant_id"], r["user_id"], r["query"], r["answer"], r["operational_profile"], r["citations_count"], r["refused"], r["cost_usd"], r["created_at"]])

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=knowvault_{tenant_id}_audit.csv"}
    )
