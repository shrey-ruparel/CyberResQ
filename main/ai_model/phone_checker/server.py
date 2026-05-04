# server.py — Main Flask application
# Phone Number Exposure Checker — free, open-source, India-focused

import os
import json
from flask import Flask, request, jsonify, send_from_directory
from dotenv import load_dotenv

from database.db import init_db
from services.phone_parser import parse_phone
from services.trai_dnd import check_dnd
from services.pattern_analysis import run_pattern_analysis
from services.ai_analysis import get_ai_analysis
from services.community_reports import submit_report, get_reports
from services.breach_check import check_phone_breach
from flask_cors import CORS

load_dotenv()
init_db()

app = Flask(__name__, static_folder="public", static_url_path="")
CORS(app)

# ── Serve frontend ────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory("public", "index.html")


# ── Main analysis endpoint ────────────────────────────────────────────────────
@app.route("/api/analyze", methods=["POST"])
def analyze():
    data = request.get_json()
    if not data or not data.get("phone"):
        return jsonify({"error": "Phone number is required"}), 400

    raw_phone = data["phone"].strip()
    user_message = data.get("message", "").strip()

    # ── Signal 1: Phone parsing + carrier detection ───────────────────────────
    parsed = parse_phone(raw_phone)
    if parsed.get("error") and not parsed.get("number_e164"):
        return jsonify({"error": parsed["error"]}), 400

    # ── Signal 2: TRAI DND check ──────────────────────────────────────────────
    dnd = check_dnd(raw_phone)

    # ── Signal 3: Pattern analysis ────────────────────────────────────────────
    patterns = run_pattern_analysis(parsed, user_message)

    # ── Signal 4: Community reports ───────────────────────────────────────────
    community = get_reports(raw_phone)

    # ── Signal 5: Breach check ────────────────────────────────────────────────
    breach = check_phone_breach(parsed.get("number_e164") or raw_phone)

    # ── Sync Pattern Risk with Breach Risk ────────────────────────────────────
    # Ensure that if the number is breached, the overall patterns risk score 
    # and label are elevated to match the severity of the breach.
    if breach["is_breached"]:
        patterns["pattern_flags"].append("Exposed in known data breaches")
        patterns["risk_score"] = max(patterns["risk_score"], breach["risk_score"])
        
        if patterns["risk_score"] >= 85:
            patterns["risk_label"] = "CRITICAL RISK"
            patterns["risk_color"] = "red"
        elif patterns["risk_score"] >= 70:
            patterns["risk_label"] = "HIGH RISK"
            patterns["risk_color"] = "red"
        elif patterns["risk_score"] >= 40:
            patterns["risk_label"] = "MEDIUM RISK"
            patterns["risk_color"] = "orange"

    # ── Signal 6: AI synthesis (Groq, free) ───────────────────────────────────
    ai = get_ai_analysis(parsed, dnd, patterns, community, user_message)

    return jsonify({
        "phone": parsed,
        "patterns": patterns,
        "breach_check": breach
    })


# ── Community report submission ───────────────────────────────────────────────
@app.route("/api/report", methods=["POST"])
def report():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    phone = data.get("phone", "").strip()
    report_type = data.get("report_type", "").strip()
    description = data.get("description", "").strip()

    if not phone or not report_type:
        return jsonify({"error": "phone and report_type are required"}), 400

    reporter_ip = request.remote_addr or "unknown"
    result = submit_report(phone, report_type, description, reporter_ip)

    status = 200 if result.get("success") else 400
    return jsonify(result), status


# ── Health check ──────────────────────────────────────────────────────────────
@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "message": "Phone Checker is running"})


if __name__ == "__main__":
    port = int(os.getenv("PORT", 3000))
    print(f"\n🔍 Phone Number Exposure Checker running at http://localhost:{port}\n")
    app.run(host="0.0.0.0", port=port, debug=True)
