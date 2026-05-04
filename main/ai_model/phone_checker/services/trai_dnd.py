import requests
from bs4 import BeautifulSoup
import re
import time

TRAI_DND_URL = "https://sms.trai.gov.in/PublicInterface/CheckInDNDlist.php"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://sms.trai.gov.in/",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# DND preference codes from TRAI
DND_CATEGORIES = {
    "0": "Fully Blocked (all commercial calls/SMS)",
    "1": "Banking / Insurance / Financial / Credit Cards",
    "2": "Real Estate",
    "3": "Education",
    "4": "Health",
    "5": "Consumer Goods and Automobiles",
    "6": "Communication / Broadcasting / Entertainment / IT",
    "7": "Tourism and Leisure",
    "8": "Food and Beverages",
    "9": "Partially blocked (specific categories only)",
}


def check_dnd(phone_number: str) -> dict:
    """
    Check if a number is registered on TRAI's DND (Do Not Disturb) list.
    Returns registration status and DND preference category.
    """
    result = {
        "checked": False,
        "is_registered": False,
        "dnd_category": None,
        "dnd_category_description": None,
        "registration_date": None,
        "risk_note": None,
        "error": None,
        "source": "TRAI DND Registry — sms.trai.gov.in",
    }

    # Strip country code, keep only 10-digit national number
    clean = re.sub(r"[^0-9]", "", phone_number)
    if clean.startswith("91") and len(clean) == 12:
        clean = clean[2:]
    if len(clean) != 10:
        result["error"] = "DND check requires a valid 10-digit Indian mobile number"
        return result

    try:
        session = requests.Session()
        session.verify = False  # Some environments block SSL verification

        # Step 1: GET the form page to grab any hidden tokens (CSRF etc.)
        resp = session.get(TRAI_DND_URL, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Extract any hidden form fields
        form_data = {"mobileNo": clean}
        for hidden in soup.find_all("input", {"type": "hidden"}):
            name = hidden.get("name")
            val = hidden.get("value", "")
            if name:
                form_data[name] = val

        # Some TRAI pages use a captcha — we'll detect and report that
        if soup.find("img", {"id": re.compile(r"captcha", re.I)}):
            result["error"] = (
                "TRAI portal requires CAPTCHA for automated checks. "
                "Please manually verify at: https://sms.trai.gov.in"
            )
            result["manual_check_url"] = f"https://sms.trai.gov.in/PublicInterface/CheckInDNDlist.php"
            return result

        # Step 2: POST the form
        time.sleep(0.5)  # polite delay
        post_resp = session.post(
            TRAI_DND_URL,
            data=form_data,
            headers={**HEADERS, "Content-Type": "application/x-www-form-urlencoded"},
            timeout=15,
        )
        post_resp.raise_for_status()
        result["checked"] = True

        page_text = post_resp.text.lower()
        soup2 = BeautifulSoup(post_resp.text, "html.parser")

        # ── Parse result from response ────────────────────────────────────────
        if "registered" in page_text and "not registered" not in page_text:
            result["is_registered"] = True

            # Try to extract category
            category_match = re.search(r"preference\s*[:\-]\s*(\d)", page_text)
            if category_match:
                cat_code = category_match.group(1)
                result["dnd_category"] = cat_code
                result["dnd_category_description"] = DND_CATEGORIES.get(
                    cat_code, "Unknown category"
                )

            # Try to extract registration date
            date_match = re.search(
                r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", post_resp.text
            )
            if date_match:
                result["registration_date"] = date_match.group(1)

            result["risk_note"] = (
                "Number IS on DND registry. If this number is calling you with "
                "unsolicited commercial content, that is a TRAI compliance violation — "
                "strong indicator of a spoofed or non-compliant number."
            )

        elif "not registered" in page_text or "not found" in page_text:
            result["is_registered"] = False
            result["risk_note"] = (
                "Number is NOT on DND registry — this means it is a commercial "
                "sender that has opted in to send promotional content, OR it is a "
                "personal number. Not inherently suspicious."
            )
        else:
            result["error"] = "Could not parse TRAI response. Site may have changed."
            result["manual_check_url"] = TRAI_DND_URL

    except requests.exceptions.Timeout:
        result["error"] = "TRAI portal timed out. Try again or check manually."
        result["manual_check_url"] = TRAI_DND_URL
    except requests.exceptions.ConnectionError:
        result["error"] = "TRAI portal unreachable (common outside India or on VPN). Check manually."
        result["manual_check_url"] = TRAI_DND_URL
    except Exception as e:
        result["error"] = f"Unexpected error: {str(e)}"

    return result
