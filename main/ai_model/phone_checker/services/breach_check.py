import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'local_breach_db.json')

def check_phone_breach(phone_number: str) -> dict:
    """
    Checks if a phone number was involved in known data breaches by querying a local database.
    Since there are no free online APIs for phone number breach data, the only way to get 
    real data for free is to download leaked databases yourself and query them locally.
    """
    if not phone_number:
        return {
            "is_breached": False,
            "risk_code": "ERR-001",
            "risk_score": 0,
            "risk_label": "UNKNOWN"
        }

    # Load the local real-data JSON (if you acquire 10 million leaked numbers, put them here)
    try:
        with open(DB_PATH, 'r') as f:
            local_db = json.load(f)
    except FileNotFoundError:
        local_db = {}

    # Check if the number exists in our local database and has breach records
    if phone_number in local_db and len(local_db[phone_number]) > 0:
        breaches = local_db[phone_number]
        
        # Calculate a dynamic risk score based on the severity of the breaches
        risk_score = 40 + (len(breaches) * 15)
        
        for breach in breaches:
            # Increase risk score if sensitive information was part of the breach
            if "Passwords" in breach.get("data_classes", []):
                risk_score += 20
            if "Locations" in breach.get("data_classes", []):
                risk_score += 10
            if "Email" in breach.get("data_classes", []):
                risk_score += 5

        # Cap the maximum score at 100
        risk_score = min(risk_score, 100)

        # Assign a risk label based on the calculated score
        if risk_score >= 85:
            risk_label = "CRITICAL RISK"
        elif risk_score >= 65:
            risk_label = "HIGH RISK"
        else:
            risk_label = "MEDIUM RISK"

        return {
            "is_breached": True,
            "risk_code": f"BRCH-{risk_score}",
            "risk_score": risk_score,
            "risk_label": risk_label,
            "breaches": breaches
        }
    else:
        return {
            "is_breached": False,
            "risk_code": "SAFE-000",
            "risk_score": 10,
            "risk_label": "SAFE",
            "breaches": []
        }
