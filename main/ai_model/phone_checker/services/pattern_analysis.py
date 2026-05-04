# services/pattern_analysis.py
# Pure logic-based pattern detection — no API needed, 100% free.
# Based on publicly documented scam patterns in India.

import re
from typing import Optional

# ── Known scam number ranges (compiled from public reports) ───────────────────
# Sources: TRAI advisories, cybercrime.gov.in public data, news reports
KNOWN_SCAM_PREFIXES = {
    "+92":  "Pakistani number — common in KYC/SIM swap scams targeting India",
    "+1347": "US VOIP — commonly used in tech-support scams targeting Indians",
    "+1650": "US VOIP (Silicon Valley range) — fake job offer scams",
    "+44":  "UK number — frequently spoofed in investment/lottery scams",
    "+254": "Kenya-based — common in international lottery scams",
    "+234": "Nigeria-based — advance-fee fraud (419 scams)",
    "+855": "Cambodia-based — cyber-slavery scam operations",
    "+66":  "Thailand-based — pig butchering/crypto romance scams",
}

# Fake bank helpline patterns — scammers impersonate these
FAKE_BANK_PATTERNS = [
    r"1800\d{6,7}",      # Fake toll-free bank numbers
    r"18001\d{5,6}",
    r"080\d{8}",         # Fake Bangalore bank offices
    r"022\d{8}",         # Fake Mumbai bank numbers
]

# Bulk/robocall sender patterns from India
BULK_SENDER_INDICATORS = [
    r"^(\+91)?14[0-9]",           # TRAI DLT commercial series
    r"^(\+91)?1600\d{6}",         # Promotional SMS series
    r"^(\+91)?0008",              # International gateway spoofed numbers
]

# Sequential number patterns — used by bulk operations
def is_sequential_number(national: str) -> tuple[bool, str]:
    """Detect suspicious sequential digit patterns used by bulk call centers."""
    digits = re.sub(r"\D", "", national)[-10:]  # last 10 digits
    if len(digits) < 6:
        return False, ""

    # Check if 5+ consecutive digits are sequential (e.g., 12345, 98765)
    ascending = sum(1 for i in range(len(digits)-1) if int(digits[i+1]) == int(digits[i]) + 1)
    descending = sum(1 for i in range(len(digits)-1) if int(digits[i+1]) == int(digits[i]) - 1)

    if ascending >= 5:
        return True, f"Contains {ascending+1} sequential ascending digits — bulk number pattern"
    if descending >= 5:
        return True, f"Contains {descending+1} sequential descending digits — bulk number pattern"

    # Check repeating blocks (e.g., 9999900001, 8888812345)
    repeating = sum(1 for i in range(len(digits)-1) if digits[i] == digits[i+1])
    if repeating >= 5:
        return True, f"Contains {repeating+1} repeating digits — typical bulk SMS sender pattern"

    return False, ""


def check_international_spoofing(e164_number: str) -> Optional[str]:
    """Check if number matches known international scam origin codes."""
    for prefix, description in KNOWN_SCAM_PREFIXES.items():
        if e164_number.startswith(prefix):
            return description
    return None


def check_fake_bank_helpline(national_number: str) -> Optional[str]:
    """Check if number resembles patterns used to impersonate bank helplines."""
    for pattern in FAKE_BANK_PATTERNS:
        if re.match(pattern, national_number):
            return f"Matches pattern used by fake bank helpline impersonators: {pattern}"
    return None


def check_bulk_sender(e164_number: str) -> Optional[str]:
    """Check if number matches TRAI bulk commercial sender series."""
    for pattern in BULK_SENDER_INDICATORS:
        if re.match(pattern, e164_number):
            return "Matches TRAI commercial bulk-sender number series"
    return None


def analyze_message_context(phone_number: str, message: str, carrier: str, region: str) -> list[str]:
    """
    Analyze the combination of number attributes + message content for mismatches.
    This is the 'cross-signal' layer that catches things individual signals miss.
    """
    flags = []
    msg_lower = message.lower()

    # Mismatch: claims to be a bank but is a mobile number
    BANK_KEYWORDS = ["sbi", "hdfc", "icici", "axis", "kotak", "pnb", "bob",
                     "canara", "union bank", "bank", "account", "kyc", "upi",
                     "otp", "card blocked", "loan approved"]

    is_bank_claim = any(kw in msg_lower for kw in BANK_KEYWORDS)
    if is_bank_claim and carrier and "jio" in carrier.lower():
        flags.append("Claims to be a bank but calling from a Jio prepaid mobile — banks use landlines or dedicated helpline series")

    if is_bank_claim and carrier and "vi" in carrier.lower():
        flags.append("Claims to be a bank but calling from a Vi prepaid number — mismatches expected bank infrastructure")

    # Urgency language
    URGENCY_KEYWORDS = ["immediately", "urgent", "suspended", "blocked", "arrest",
                        "warrant", "police", "emi overdue", "freeze", "last chance",
                        "expiry", "verify now", "link expires"]
    urgency_count = sum(1 for kw in URGENCY_KEYWORDS if kw in msg_lower)
    if urgency_count >= 2:
        flags.append(f"Message contains {urgency_count} urgency/fear triggers — classic social engineering pattern")

    # Government impersonation
    GOV_KEYWORDS = ["irdai", "trai", "rbi", "sebi", "income tax", "aadhaar",
                    "pan card", "epf", "esi", "government", "ministry", "cbi",
                    "enforcement", "ed ", "ib ", "narcotics"]
    is_gov_claim = any(kw in msg_lower for kw in GOV_KEYWORDS)
    if is_gov_claim:
        flags.append("Claims government affiliation — government agencies NEVER call to demand payment or personal details via phone")

    # Prize/lottery scams
    PRIZE_KEYWORDS = ["won", "winner", "lottery", "prize", "reward", "lucky draw",
                      "selected", "gift", "cashback", "refund pending", "cr ", "lakh"]
    prize_count = sum(1 for kw in PRIZE_KEYWORDS if kw in msg_lower)
    if prize_count >= 2:
        flags.append(f"Contains {prize_count} prize/reward keywords — potential lottery or advance-fee scam")

    # Region mismatch
    if region and "outside india" not in region.lower():
        if region.lower() not in ["delhi", "mumbai", "bangalore", "hyderabad", "chennai", "pune"]:
            if is_bank_claim:
                flags.append(f"Number registered in {region} but claims to be a national bank helpline — geographic mismatch")

    return flags


def run_pattern_analysis(parsed_phone: dict, message: Optional[str] = None) -> dict:
    """
    Main entry point. Takes output from phone_parser.py and runs all pattern checks.
    """
    flags = []
    risk_score = 0  # 0–100

    e164 = parsed_phone.get("number_e164", "")
    national = parsed_phone.get("national_number", "")
    carrier_name = parsed_phone.get("carrier_name", "")
    region = parsed_phone.get("region", "")

    # ── Check 1: International scam origin ───────────────────────────────────
    intl_flag = check_international_spoofing(e164)
    if intl_flag:
        flags.append(intl_flag)
        risk_score += 40

    # ── Check 2: Fake bank helpline pattern ──────────────────────────────────
    bank_flag = check_fake_bank_helpline(national)
    if bank_flag:
        flags.append(bank_flag)
        risk_score += 30

    # ── Check 3: Bulk sender series ──────────────────────────────────────────
    bulk_flag = check_bulk_sender(e164)
    if bulk_flag:
        flags.append(bulk_flag)
        risk_score += 20

    # ── Check 4: Sequential number pattern ──────────────────────────────────
    is_seq, seq_msg = is_sequential_number(national)
    if is_seq:
        flags.append(seq_msg)
        risk_score += 25

    # ── Check 5: VoIP risk ────────────────────────────────────────────────────
    if parsed_phone.get("is_voip"):
        flags.append("VoIP line — location cannot be physically verified, easy to spoof")
        risk_score += 35

    # ── Check 6: Number validity ──────────────────────────────────────────────
    if not parsed_phone.get("valid"):
        flags.append("Number is not valid according to ITU-T E.164 standards")
        risk_score += 20

    # ── Check 7: Message cross-analysis ──────────────────────────────────────
    if message and message.strip():
        message_flags = analyze_message_context(e164, message, carrier_name, region)
        flags.extend(message_flags)
        risk_score += len(message_flags) * 15

    # Cap score at 100
    risk_score = min(risk_score, 100)

    # ── Risk label ────────────────────────────────────────────────────────────
    if risk_score >= 70:
        risk_label = "HIGH RISK"
        risk_color = "red"
    elif risk_score >= 40:
        risk_label = "MEDIUM RISK"
        risk_color = "orange"
    elif risk_score >= 15:
        risk_label = "LOW RISK"
        risk_color = "yellow"
    else:
        risk_label = "LIKELY SAFE"
        risk_color = "green"

    return {
        "pattern_flags": flags,
        "risk_score": risk_score,
        "risk_label": risk_label,
        "risk_color": risk_color,
    }
