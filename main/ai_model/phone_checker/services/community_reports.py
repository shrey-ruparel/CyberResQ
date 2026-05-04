# services/community_reports.py
# Local community spam report database — grows with your userbase.
# Uses SQLite (built into Python, zero external dependencies).

import hashlib
import json
from datetime import datetime
from database.db import get_connection

VALID_REPORT_TYPES = {"spam", "scam", "fraud", "robocall", "impersonation", "safe"}


def _hash_ip(ip: str) -> str:
    """Hash reporter IP for deduplication without storing raw IP."""
    return hashlib.sha256(ip.encode()).hexdigest()[:16]


def submit_report(phone: str, report_type: str, description: str, reporter_ip: str) -> dict:
    """Submit a community report for a phone number."""
    if report_type not in VALID_REPORT_TYPES:
        return {"success": False, "error": f"Invalid report type. Use: {', '.join(VALID_REPORT_TYPES)}"}

    # Normalize phone to digits only
    clean_phone = "".join(filter(str.isdigit, phone))
    ip_hash = _hash_ip(reporter_ip)

    conn = get_connection()
    try:
        # Check for duplicate report from same IP in last 24 hours
        existing = conn.execute(
            """
            SELECT id FROM reports
            WHERE phone = ? AND ip_hash = ?
            AND datetime(created_at) > datetime('now', '-1 day')
            """,
            (clean_phone, ip_hash),
        ).fetchone()

        if existing:
            return {"success": False, "error": "You already reported this number in the last 24 hours"}

        conn.execute(
            """
            INSERT INTO reports (phone, report_type, description, ip_hash)
            VALUES (?, ?, ?, ?)
            """,
            (clean_phone, report_type, description[:500], ip_hash),
        )
        conn.commit()
        return {"success": True, "message": "Report submitted. Thank you for protecting the community."}
    finally:
        conn.close()


def get_reports(phone: str) -> dict:
    """Fetch community reports summary for a phone number."""
    clean_phone = "".join(filter(str.isdigit, phone))

    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT report_type, COUNT(*) as count,
                   MAX(created_at) as latest
            FROM reports
            WHERE phone = ?
            GROUP BY report_type
            ORDER BY count DESC
            """,
            (clean_phone,),
        ).fetchall()

        total = sum(r["count"] for r in rows)
        breakdown = [
            {
                "type": r["report_type"],
                "count": r["count"],
                "latest": r["latest"],
            }
            for r in rows
        ]

        # Get 3 most recent descriptions (non-empty)
        recent_descriptions = conn.execute(
            """
            SELECT description, report_type, created_at
            FROM reports
            WHERE phone = ? AND description IS NOT NULL AND description != ''
            ORDER BY created_at DESC
            LIMIT 3
            """,
            (clean_phone,),
        ).fetchall()

        # Determine community verdict
        type_counts = {r["report_type"]: r["count"] for r in rows}
        safe_count = type_counts.get("safe", 0)
        harmful_count = total - safe_count

        if total == 0:
            verdict = "No community reports yet"
            community_risk = "unknown"
        elif harmful_count > safe_count:
            verdict = f"Flagged by {harmful_count} community member(s)"
            community_risk = "flagged"
        else:
            verdict = f"Marked safe by {safe_count} community member(s)"
            community_risk = "safe"

        return {
            "total_reports": total,
            "breakdown": breakdown,
            "verdict": verdict,
            "community_risk": community_risk,
            "recent_descriptions": [
                {
                    "text": r["description"],
                    "type": r["report_type"],
                    "date": r["created_at"],
                }
                for r in recent_descriptions
            ],
        }
    finally:
        conn.close()
