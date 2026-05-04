import re
import ssl
import socket
import base64
import json
import requests
import whois
import Levenshtein
from urllib.parse import urlparse, unquote, urlencode, parse_qs, urlunparse
from datetime import datetime, timezone
from groq import Groq
import os
import concurrent.futures

# ─── CONFIG ───────────────────────────────────────────────────────────────────

VIRUSTOTAL_API_KEY = os.environ.get("VIRUSTOTAL_API_KEY", "")
GROQ_API_KEY       = os.environ.get("GROQ_API_KEY", "")

# URLhaus and PhishTank need NO API key

# Known Indian + global bank domains for typosquatting detection
KNOWN_BANK_DOMAINS = [
    "sbi.co.in", "hdfcbank.com", "icicibank.com", "axisbank.com",
    "pnbindia.in", "bankofbaroda.in", "canarabank.com", "unionbankofindia.co.in",
    "kotak.com", "yesbank.in", "indusind.com", "federalbank.co.in",
    "idfcfirstbank.com", "rblbank.com", "paytmbank.com",
    "chase.com", "bankofamerica.com", "wellsfargo.com", "citibank.com",
    "paypal.com", "amazon.com", "google.com", "microsoft.com", "apple.com",
]

URL_SHORTENERS = [
    "bit.ly", "tinyurl.com", "goo.gl", "t.co", "ow.ly", "buff.ly",
    "short.link", "cutt.ly", "rebrand.ly", "is.gd", "clck.ru",
]


# ─── STEP 1: URL NORMALIZATION ─────────────────────────────────────────────

def normalize_url(raw_url: str) -> dict:
    """Normalize URL and extract components."""
    url = raw_url.strip()

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    url = unquote(url)
    parsed = urlparse(url)

    # Handle the @-trick: https://google.com@evil.com → real domain is evil.com
    netloc = parsed.netloc
    if "@" in netloc:
        netloc = netloc.split("@")[-1]

    # Strip UTM and tracking params
    query_params = parse_qs(parsed.query)
    clean_params = {
        k: v for k, v in query_params.items()
        if not k.startswith("utm_") and k not in ["fbclid", "gclid", "ref", "source"]
    }
    clean_query = urlencode(clean_params, doseq=True)
    clean_parsed = parsed._replace(netloc=netloc, query=clean_query)
    clean_url = urlunparse(clean_parsed)
    domain = netloc.split(":")[0]

    return {
        "original_url": raw_url,
        "normalized_url": clean_url,
        "scheme": parsed.scheme,
        "domain": domain,
        "path": parsed.path,
        "had_at_trick": "@" in parsed.netloc,
    }


# ─── STEP 2a: VIRUSTOTAL ──────────────────────────────────────────────────
# Free tier: 500 requests/day, 4 requests/min
# Docs: https://developers.virustotal.com/reference/scan-url

def check_virustotal(url: str) -> dict:
    """Submit URL to VirusTotal and get detections from 70+ engines."""
    if not VIRUSTOTAL_API_KEY:
        return {
            "status": "skipped",
            "reason": "No VIRUSTOTAL_API_KEY set",
            "malicious": 0,
            "suspicious": 0,
            "total_engines": 0,
        }

    headers = {"x-apikey": VIRUSTOTAL_API_KEY}

    try:
        # VirusTotal uses URL-safe base64 of the URL as the ID
        url_id = base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")

        # First try GET (returns cached result instantly if URL was scanned before)
        resp = requests.get(
            f"https://www.virustotal.com/api/v3/urls/{url_id}",
            headers=headers,
            timeout=8,
        )

        if resp.status_code == 404:
            # Not in cache — submit for scanning
            scan_resp = requests.post(
                "https://www.virustotal.com/api/v3/urls",
                headers=headers,
                data={"url": url},
                timeout=8,
            )
            if scan_resp.status_code != 200:
                return {"status": "error", "reason": f"VT scan submit failed: {scan_resp.status_code}", "malicious": 0, "suspicious": 0, "total_engines": 0}

            # Get the analysis ID and poll for result
            analysis_id = scan_resp.json().get("data", {}).get("id", "")
            if not analysis_id:
                return {"status": "error", "reason": "No analysis ID returned", "malicious": 0, "suspicious": 0, "total_engines": 0}

            import time
            time.sleep(3)  # Give VT time to scan

            result_resp = requests.get(
                f"https://www.virustotal.com/api/v3/analyses/{analysis_id}",
                headers=headers,
                timeout=8,
            )
            data = result_resp.json()
            stats = data.get("data", {}).get("attributes", {}).get("stats", {})
        else:
            data = resp.json()
            stats = data.get("data", {}).get("attributes", {}).get("last_analysis_stats", {})

        malicious  = stats.get("malicious", 0)
        suspicious = stats.get("suspicious", 0)
        harmless   = stats.get("harmless", 0)
        undetected = stats.get("undetected", 0)
        total      = malicious + suspicious + harmless + undetected

        if malicious >= 3:
            status = "DANGEROUS"
        elif malicious >= 1 or suspicious >= 2:
            status = "SUSPICIOUS"
        else:
            status = "CLEAN"

        return {
            "status": status,
            "malicious": malicious,
            "suspicious": suspicious,
            "harmless": harmless,
            "total_engines": total,
            "detection_rate": f"{malicious}/{total}" if total else "0/0",
        }

    except Exception as e:
        return {"status": "error", "reason": str(e), "malicious": 0, "suspicious": 0, "total_engines": 0}


# ─── STEP 2b: URLHAUS ─────────────────────────────────────────────────────
# Completely free, no API key needed
# Docs: https://urlhaus-api.abuse.ch/

def check_urlhaus(url: str) -> dict:
    """Check URL against URLhaus malware database (no API key needed)."""
    try:
        resp = requests.post(
            "https://urlhaus-api.abuse.ch/v1/url/",
            data={"url": url},
            timeout=6,
        )
        data = resp.json()
        query_status = data.get("query_status", "")

        if query_status == "is_listed":
            threat = data.get("threat", "UNKNOWN")
            url_status = data.get("url_status", "unknown")
            tags = data.get("tags") or []
            return {
                "status": "DANGEROUS",
                "threat": threat,
                "url_status": url_status,
                "tags": tags,
                "date_added": data.get("date_added", ""),
            }
        elif query_status == "no_results":
            return {"status": "CLEAN", "threat": None}
        else:
            return {"status": "unknown", "query_status": query_status}

    except Exception as e:
        return {"status": "error", "reason": str(e)}


# ─── STEP 2c: PHISHTANK ───────────────────────────────────────────────────
# Free, no API key required for basic lookups
# Docs: https://www.phishtank.com/api_info.php

def check_phishtank(url: str) -> dict:
    """Check URL against PhishTank phishing database."""
    try:
        resp = requests.post(
            "https://checkurl.phishtank.com/checkurl/",
            data={
                "url": base64.b64encode(url.encode()).decode(),
                "format": "json",
                "app_key": "",   # Optional — works without key at lower rate limit
            },
            headers={"User-Agent": "phishtank/url-checker"},
            timeout=8,
        )
        data = resp.json()
        results = data.get("results", {})
        in_database = results.get("in_database", False)
        valid        = results.get("valid", False)

        if in_database and valid:
            return {
                "status": "DANGEROUS",
                "phish_id": results.get("phish_id", ""),
                "verified": results.get("verified", False),
                "verified_at": results.get("verified_at", ""),
            }
        elif in_database and not valid:
            return {"status": "CLEAN", "note": "Was listed but verified as not a phish"}
        else:
            return {"status": "CLEAN", "note": "Not found in PhishTank database"}

    except Exception as e:
        return {"status": "error", "reason": str(e)}


# ─── STEP 2: COMBINED REPUTATION CHECK ────────────────────────────────────

def check_url_reputation(url: str) -> dict:
    """Run all three reputation checks in parallel and merge results."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        f_vt = executor.submit(check_virustotal, url)
        f_urlhaus = executor.submit(check_urlhaus, url)
        f_phish = executor.submit(check_phishtank, url)
        
        vt = f_vt.result()
        urlhaus = f_urlhaus.result()
        phish = f_phish.result()

    # Any DANGEROUS signal → overall DANGEROUS
    any_dangerous = (
        vt.get("status") == "DANGEROUS" or
        urlhaus.get("status") == "DANGEROUS" or
        phish.get("status") == "DANGEROUS"
    )
    any_suspicious = vt.get("status") == "SUSPICIOUS"

    if any_dangerous:
        overall = "DANGEROUS"
    elif any_suspicious:
        overall = "SUSPICIOUS"
    else:
        overall = "CLEAN"

    sources_flagged = []
    if vt.get("status") == "DANGEROUS":
        sources_flagged.append(f"VirusTotal ({vt.get('detection_rate')} engines)")
    if vt.get("status") == "SUSPICIOUS":
        sources_flagged.append(f"VirusTotal (suspicious — {vt.get('detection_rate')} engines)")
    if urlhaus.get("status") == "DANGEROUS":
        sources_flagged.append(f"URLhaus ({urlhaus.get('threat', 'malware')})")
    if phish.get("status") == "DANGEROUS":
        sources_flagged.append("PhishTank (confirmed phishing)")

    return {
        "overall_status": overall,
        "sources_flagged": sources_flagged,
        "virustotal": vt,
        "urlhaus": urlhaus,
        "phishtank": phish,
    }


# ─── STEP 3: SSL CERTIFICATE CHECK ────────────────────────────────────────

def check_ssl(domain: str, scheme: str) -> dict:
    if scheme == "http":
        return {"has_ssl": False, "valid": False, "note": "Using HTTP — no encryption", "risk": "high"}
    try:
        context = ssl.create_default_context()
        with socket.create_connection((domain, 443), timeout=5) as sock:
            with context.wrap_socket(sock, server_hostname=domain) as ssock:
                cert = ssock.getpeercert()
                expiry_str = cert.get("notAfter", "")
                try:
                    expiry = datetime.strptime(expiry_str, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
                    days_left = (expiry - datetime.now(timezone.utc)).days
                except Exception:
                    days_left = None
                return {
                    "has_ssl": True,
                    "valid": True,
                    "expiry": expiry_str,
                    "days_until_expiry": days_left,
                    "risk": "low" if (days_left and days_left > 30) else "medium",
                }
    except ssl.SSLCertVerificationError as e:
        return {"has_ssl": True, "valid": False, "note": str(e), "risk": "high"}
    except Exception as e:
        return {"has_ssl": False, "valid": False, "note": str(e), "risk": "medium"}


# ─── STEP 4: WHOIS DOMAIN AGE ─────────────────────────────────────────────

def check_domain_age(domain: str) -> dict:
    try:
        w = whois.whois(domain)
        creation = w.creation_date
        if isinstance(creation, list):
            creation = creation[0]
        if creation is None:
            return {"age_days": None, "risk": "medium", "note": "Could not determine domain age"}
        if creation.tzinfo is None:
            creation = creation.replace(tzinfo=timezone.utc)
        age_days = (datetime.now(timezone.utc) - creation).days
        risk = "high" if age_days < 30 else "medium" if age_days < 180 else "low"
        return {
            "age_days": age_days,
            "created": creation.strftime("%Y-%m-%d"),
            "risk": risk,
            "registrar": w.registrar,
        }
    except Exception as e:
        return {"age_days": None, "risk": "medium", "note": str(e)}


# ─── STEP 5: REDIRECT CHAIN ────────────────────────────────────────────────

def _base_domain(netloc: str) -> str:
    """Strip www. and port, return bare domain for comparison."""
    host = netloc.split(":")[0].lower()
    return re.sub(r"^www\.", "", host)


def follow_redirects(url: str) -> dict:
    try:
        hops = []
        resp = requests.get(url, allow_redirects=True, timeout=8, stream=True)
        for r in resp.history:
            hops.append({"url": r.url, "status": r.status_code})
        hops.append({"url": resp.url, "status": resp.status_code})

        start_base = _base_domain(urlparse(hops[0]["url"]).netloc)
        final_base  = _base_domain(urlparse(resp.url).netloc)

        # Suspicious only when:
        # 1. More than 3 hops (excessive chaining), OR
        # 2. The final domain is genuinely different from origin
        #    (www.x.com → x.com is NOT suspicious — same base domain)
        suspicious = len(hops) > 3 or (start_base != final_base)

        return {"chain": hops, "final_url": resp.url, "hop_count": len(hops), "suspicious": suspicious}
    except Exception as e:
        return {"chain": [], "final_url": url, "hop_count": 0, "suspicious": False, "note": str(e)}


# ─── STEP 6: TYPOSQUATTING ────────────────────────────────────────────────

def check_typosquatting(domain: str) -> dict:
    base = re.sub(r"^www\.", "", domain)
    base_no_tld = re.sub(r"\.[a-z]{2,}$", "", base)
    closest, min_dist = None, 999

    for known in KNOWN_BANK_DOMAINS:
        known_no_tld = re.sub(r"\.[a-z]{2,}$", "", known)
        dist = Levenshtein.distance(base_no_tld.lower(), known_no_tld.lower())
        if dist < min_dist:
            min_dist = dist
            closest = known

    if min_dist == 0 and base != closest:
        return {"is_typosquat": True, "closest": closest, "distance": 0, "risk": "high",
                "note": f"Exact name match but different TLD than {closest}"}
    elif 1 <= min_dist <= 2:
        return {"is_typosquat": True, "closest": closest, "distance": min_dist, "risk": "high",
                "note": f"Very close to legitimate domain '{closest}'"}
    elif 3 <= min_dist <= 4:
        return {"is_typosquat": False, "closest": closest, "distance": min_dist, "risk": "medium",
                "note": f"Somewhat similar to '{closest}'"}
    else:
        return {"is_typosquat": False, "closest": closest, "distance": min_dist, "risk": "low"}


# ─── STEP 7: URL SHORTENER CHECK ──────────────────────────────────────────

def is_url_shortener(domain: str) -> bool:
    base = re.sub(r"^www\.", "", domain).lower()
    return any(base == s or base.endswith("." + s) for s in URL_SHORTENERS)


# ─── STEP 8: GROQ AI ANALYSIS ────────────────────────────────────────────

def analyze_with_groq(url: str, domain: str, preprocessing: dict) -> dict:
    """Use Groq (LLaMA 3) to analyze URL string for suspicious patterns."""
    if not GROQ_API_KEY:
        return {
            "risk_level": "MEDIUM",
            "confidence": 0,
            "flags": [],
            "reasoning": "Groq API key not configured. Set GROQ_API_KEY environment variable.",
            "is_suspicious": False,
        }

    client = Groq(api_key=GROQ_API_KEY)

    prompt = f"""You are a cybersecurity expert specializing in URL threat analysis.
Analyze this URL and return a JSON response ONLY. No explanation, no markdown, no backticks.

URL: {url}
Domain: {domain}
Has @ trick: {preprocessing.get('had_at_trick', False)}

Check for:
1. Suspicious subdomain patterns (e.g., sbi-bank-login.xyz vs sbi.co.in)
2. Typosquatting (hdfc-bank.net vs hdfcbank.com)
3. URL shorteners hiding real destination
4. HTTP instead of HTTPS for sensitive-looking pages
5. Excessive hyphens or numbers in domain
6. Mismatched brand names in URL
7. Fake login page patterns (/login, /signin, /verify in path)
8. Suspicious TLDs (.xyz, .tk, .ml, .ga, .cf, .gq for financial sites)
9. Very long or encoded subdomains
10. IP address used instead of domain name

Return ONLY valid JSON in exactly this format:
{{"risk_level": "LOW", "confidence": 85, "flags": ["list of issues"], "reasoning": "2-3 sentence explanation.", "is_suspicious": false}}"""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {
                    "role": "system",
                    "content": "You are a cybersecurity URL analysis engine. Respond ONLY with valid JSON. No markdown, no backticks, no text outside the JSON object.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            max_tokens=400,
        )
        raw = response.choices[0].message.content.strip()
        raw = re.sub(r"```json|```", "", raw).strip()
        return json.loads(raw)
    except Exception as e:
        return {
            "risk_level": "MEDIUM",
            "confidence": 0,
            "flags": [],
            "reasoning": f"Groq analysis failed: {str(e)}",
            "is_suspicious": False,
        }


# ─── STEP 9: VERDICT MERGE ────────────────────────────────────────────────

def compute_verdict(reputation: dict, groq: dict, ssl: dict, whois_data: dict,
                    redirects: dict, typosquat: dict, is_shortener: bool) -> dict:
    """Merge all signals into a final verdict."""

    risk_scores = []
    reasons = []

    # ── Reputation layer (VirusTotal + URLhaus + PhishTank) ──
    overall_rep = reputation.get("overall_status", "CLEAN")
    sources_flagged = reputation.get("sources_flagged", [])

    if overall_rep == "DANGEROUS":
        return {
            "verdict": "DANGEROUS",
            "score": 100,
            "color": "red",
            "summary": "This URL is flagged as a known threat by one or more security databases.",
            "reasons": sources_flagged,
            "threats": sources_flagged,
        }
    elif overall_rep == "SUSPICIOUS":
        risk_scores.append(75)
        reasons.extend(sources_flagged)

    # ── Groq AI flags ──
    groq_risk = groq.get("risk_level", "LOW")
    groq_configured = groq.get("confidence", 0) > 0  # 0 confidence = key not set / failed
    if not groq_configured:
        pass  # No signal — don't inflate score
    elif groq_risk == "HIGH":
        risk_scores.append(80)
        reasons.extend(groq.get("flags", []))
    elif groq_risk == "MEDIUM":
        risk_scores.append(50)
        reasons.extend(groq.get("flags", []))
    else:
        risk_scores.append(10)

    # ── SSL ──
    ssl_risk = ssl.get("risk", "low")
    if ssl_risk == "high":
        risk_scores.append(70)
        reasons.append("No valid SSL certificate / using HTTP")
    elif ssl_risk == "medium":
        risk_scores.append(40)
        reasons.append("SSL certificate issue detected")

    # ── Domain age ──
    whois_risk = whois_data.get("risk", "medium")
    if whois_risk == "high":
        age = whois_data.get("age_days", 0)
        risk_scores.append(65)
        reasons.append(f"Domain registered only {age} days ago")
    elif whois_risk == "medium":
        risk_scores.append(30)

    # ── Typosquatting ──
    if typosquat.get("is_typosquat"):
        risk_scores.append(75)
        reasons.append(typosquat.get("note", "Possible typosquatting"))

    # ── Redirects ──
    if redirects.get("suspicious"):
        risk_scores.append(60)
        reasons.append(f"Suspicious redirect chain ({redirects.get('hop_count')} hops)")

    # ── Shortener ──
    if is_shortener:
        risk_scores.append(45)
        reasons.append("URL shortener hiding real destination")

    # Final score — average of top 3 signals
    if risk_scores:
        top_signals = sorted(risk_scores, reverse=True)[:3]
        score = int(sum(top_signals) / len(top_signals))
    else:
        score = 5

    if score >= 70:
        verdict, color = "SUSPICIOUS", "red"
        summary = "Multiple risk signals detected. Avoid sharing personal information on this site."
    elif score >= 40:
        verdict, color = "CAUTION", "orange"
        summary = "Some risk factors present. Proceed with caution."
    else:
        verdict, color = "LIKELY SAFE", "green"
        summary = "No significant threats detected. Standard caution still advised."

    return {
        "verdict": verdict,
        "score": score,
        "color": color,
        "summary": summary,
        "reasons": list(set(reasons)),
    }


# ─── MAIN ENTRY POINT ─────────────────────────────────────────────────────

def full_url_check(raw_url: str) -> dict:
    """Run all checks and return combined result."""

    # 1. Normalize
    pre = normalize_url(raw_url)
    url = pre["normalized_url"]
    domain = pre["domain"]

    # 2. Run all checks concurrently for maximum speed
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        f_rep = executor.submit(check_url_reputation, url)
        f_ssl = executor.submit(check_ssl, domain, pre["scheme"])
        f_whois = executor.submit(check_domain_age, domain)
        f_typo = executor.submit(check_typosquatting, domain)
        f_short = executor.submit(is_url_shortener, domain)
        f_redir = executor.submit(follow_redirects, url)
        f_groq = executor.submit(analyze_with_groq, url, domain, pre)

        # 3. Wait for reputation first (most critical)
        reputation = f_rep.result()

        # If clearly DANGEROUS, we can return early
        if reputation.get("overall_status") == "DANGEROUS":
            verdict = compute_verdict(reputation, {}, {}, {}, {}, {}, False)
            return {
                "url": url,
                "domain": domain,
                "preprocessing": pre,
                "reputation": reputation,
                "verdict": verdict,
            }

        # 4. Wait for remaining checks
        ssl_result       = f_ssl.result()
        whois_result     = f_whois.result()
        typosquat_result = f_typo.result()
        shortener        = f_short.result()
        redirects        = f_redir.result()
        groq_result      = f_groq.result()

    # 5. Merge verdict
    verdict = compute_verdict(
        reputation, groq_result, ssl_result, whois_result,
        redirects, typosquat_result, shortener
    )

    return {
        "url": url,
        "domain": domain,
        "preprocessing": pre,
        "reputation": reputation,
        "ssl": ssl_result,
        "whois": whois_result,
        "redirects": redirects,
        "typosquatting": typosquat_result,
        "is_url_shortener": shortener,
        "groq_analysis": groq_result,
        "verdict": verdict,
    }
