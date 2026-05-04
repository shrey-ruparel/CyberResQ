# services/phone_parser.py
# Uses Google's libphonenumber (free, open-source) for deep phone analysis

import phonenumbers
from phonenumbers import (
    geocoder, carrier, timezone,
    PhoneNumberType, NumberParseException
)

# ── Indian carrier prefix map (compiled from TRAI allocation tables) ──────────
# These are known Mobile Number Series allocations as published by TRAI.
# Source: https://www.trai.gov.in/sites/default/files/MNPReport.pdf
INDIAN_CARRIER_PREFIXES = {
    "Jio": [
        "6000","6001","6002","6003","6004","6005","6006","6007","6008","6009",
        "7000","7001","7002","7003","7004","7005","7006","7007","7008","7009",
        "8000","8001","8003","8004","8079","8080","8291","8369","8433","8655",
        "9152","9326","9594","9653","9699","9819","9870","9920","9967",
    ],
    "Airtel": [
        "7400","7401","7403","7404","7405","7406","7407","7408","7409",
        "8800","8810","8860","8882","8826","8700","8701","8702","8703",
        "9810","9811","9818","9958","9871","9968","9643","9711","9718",
    ],
    "Vi (Vodafone Idea)": [
        "7303","7304","7305","7306","7307","7308","7309",
        "9820","9821","9833","9869","9892","9867","9004",
        "8082","8097","8422","8657","8976","9022","9137","9167",
    ],
    "BSNL": [
        "9415","9450","9451","9452","9453","9454","9455","9456","9457",
        "7523","7524","7525","7526","7527","7528","7705","7706","7707",
        "9868","9436","9435","9402","9401","9774","9862","9856",
    ],
    "Aircel": [
        "9843","9994","9995","9790","9751","9944","9789","8807","8015",
    ],
}

# Known VoIP / Gateway number ranges used for caller-ID spoofing in India
VOIP_SUSPICIOUS_PREFIXES = [
    "0120","0110","0114","0115","0116","0117","0118","0119",  # Delhi landline VoIP
    "1800","1860","1900",  # toll-free / IVR often spoofed
]

# Prefixes commonly used by bulk SMS services
BULK_SMS_PREFIXES = [
    "140","141","142","143","144","145","146","147","148","149",  # TRAI DLT series
]


def detect_carrier_from_prefix(national_number: str) -> str:
    """
    Match the first 4 digits of a national number against known TRAI allocations.
    Falls back to phonenumbers.carrier if no match found.
    """
    prefix4 = national_number[:4]
    prefix3 = national_number[:3]

    for carrier_name, prefixes in INDIAN_CARRIER_PREFIXES.items():
        if prefix4 in prefixes:
            return carrier_name

    if prefix3 in BULK_SMS_PREFIXES:
        return "Bulk SMS / Commercial Sender (TRAI DLT)"

    return None  # Will fall back to library detection


def parse_phone(raw_number: str) -> dict:
    """
    Full phone number analysis using Google libphonenumber + TRAI prefix data.
    Accepts numbers in any format: +91XXXXXXXXXX, 09XXXXXXXXX, plain 10-digit.
    """
    result = {
        "raw_input": raw_number,
        "valid": False,
        "number_e164": None,
        "national_number": None,
        "country": None,
        "country_code": None,
        "region": None,
        "carrier_name": None,
        "line_type": None,
        "timezones": [],
        "is_indian": False,
        "is_mobile": False,
        "is_voip": False,
        "is_landline": False,
        "is_bulk_sender": False,
        "risk_flags": [],
        "error": None,
    }

    try:
        # Try parsing with India as default region
        parsed = phonenumbers.parse(raw_number, "IN")
    except NumberParseException as e:
        result["error"] = f"Could not parse number: {str(e)}"
        return result

    # ── Basic validity ────────────────────────────────────────────────────────
    result["valid"] = phonenumbers.is_valid_number(parsed)
    result["number_e164"] = phonenumbers.format_number(
        parsed, phonenumbers.PhoneNumberFormat.E164
    )
    result["national_number"] = phonenumbers.format_number(
        parsed, phonenumbers.PhoneNumberFormat.NATIONAL
    ).replace(" ", "").replace("-", "")
    result["country_code"] = parsed.country_code
    result["is_indian"] = parsed.country_code == 91

    # ── Geographic region ─────────────────────────────────────────────────────
    result["region"] = geocoder.description_for_number(parsed, "en") or "Unknown"
    result["country"] = geocoder.country_name_for_number(parsed, "en") or "Unknown"

    # ── Carrier detection ─────────────────────────────────────────────────────
    national_digits = str(parsed.national_number)

    if result["is_indian"]:
        detected = detect_carrier_from_prefix(national_digits)
        if detected:
            result["carrier_name"] = detected
        else:
            # Fallback to library (less accurate for India)
            lib_carrier = carrier.name_for_number(parsed, "en")
            result["carrier_name"] = lib_carrier or "Unknown / Unallocated"
    else:
        result["carrier_name"] = carrier.name_for_number(parsed, "en") or "Unknown"

    # ── Line type ─────────────────────────────────────────────────────────────
    num_type = phonenumbers.number_type(parsed)
    type_map = {
        PhoneNumberType.MOBILE: "Mobile",
        PhoneNumberType.FIXED_LINE: "Landline",
        PhoneNumberType.FIXED_LINE_OR_MOBILE: "Landline/Mobile",
        PhoneNumberType.VOIP: "VoIP",
        PhoneNumberType.TOLL_FREE: "Toll-Free",
        PhoneNumberType.PREMIUM_RATE: "Premium Rate",
        PhoneNumberType.SHARED_COST: "Shared Cost",
        PhoneNumberType.PERSONAL_NUMBER: "Personal Number",
        PhoneNumberType.PAGER: "Pager",
        PhoneNumberType.UAN: "Universal Access Number",
        PhoneNumberType.UNKNOWN: "Unknown",
    }
    result["line_type"] = type_map.get(num_type, "Unknown")
    result["is_mobile"] = num_type in (
        PhoneNumberType.MOBILE, PhoneNumberType.FIXED_LINE_OR_MOBILE
    )
    result["is_voip"] = num_type == PhoneNumberType.VOIP
    result["is_landline"] = num_type == PhoneNumberType.FIXED_LINE

    # ── Timezone ──────────────────────────────────────────────────────────────
    result["timezones"] = list(timezone.time_zones_for_number(parsed))

    # ── Bulk sender check ─────────────────────────────────────────────────────
    if national_digits[:3] in BULK_SMS_PREFIXES:
        result["is_bulk_sender"] = True
        result["risk_flags"].append("Number is a TRAI-registered commercial/bulk sender series")

    # ── VoIP flag ─────────────────────────────────────────────────────────────
    if result["is_voip"]:
        result["risk_flags"].append("VoIP line — cannot physically verify location")

    # ── Not valid ─────────────────────────────────────────────────────────────
    if not result["valid"]:
        result["risk_flags"].append("Number failed ITU-T E.164 validity check")

    return result
