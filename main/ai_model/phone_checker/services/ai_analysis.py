# services/ai_analysis.py
# Uses Groq's free API (Llama 3.1 8B) to synthesize all signals into
# a plain-language risk assessment.
# Free tier: 14,400 requests/day — more than enough.
# Get your free key at: https://console.groq.com

import os
import json
from groq import Groq

def get_ai_analysis(
    parsed_phone: dict,
    dnd_result: dict,
    pattern_result: dict,
    community_result: dict,
    user_message: str = "",
) -> dict:
    """
    Feed all signal data to Groq's Llama 3.1 and get a synthesized risk assessment.
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "your_groq_api_key_here":
        return {
            "available": False,
            "summary": "AI analysis unavailable — add GROQ_API_KEY to your .env file (free at console.groq.com)",
            "verdict": None,
            "reasoning": [],
        }

    # ── Build the analysis prompt ─────────────────────────────────────────────
    prompt = f"""You are an expert cybersecurity analyst specializing in Indian phone scams and telecom fraud.

Analyze the following phone number intelligence data and provide a clear, concise risk assessment.

=== PHONE NUMBER DATA ===
Number (E164): {parsed_phone.get('number_e164', 'Unknown')}
Valid: {parsed_phone.get('valid', False)}
Country: {parsed_phone.get('country', 'Unknown')}
Region/State: {parsed_phone.get('region', 'Unknown')}
Carrier: {parsed_phone.get('carrier_name', 'Unknown')}
Line Type: {parsed_phone.get('line_type', 'Unknown')}
Is Mobile: {parsed_phone.get('is_mobile', False)}
Is VoIP: {parsed_phone.get('is_voip', False)}
Is Landline: {parsed_phone.get('is_landline', False)}
Is Bulk Sender: {parsed_phone.get('is_bulk_sender', False)}

=== TRAI DND STATUS ===
DND Registered: {dnd_result.get('is_registered', 'Not checked')}
DND Category: {dnd_result.get('dnd_category_description', 'N/A')}
DND Check Error: {dnd_result.get('error', 'None')}
Note: {dnd_result.get('risk_note', 'N/A')}

=== PATTERN ANALYSIS ===
Risk Score: {pattern_result.get('risk_score', 0)}/100
Risk Level: {pattern_result.get('risk_label', 'Unknown')}
Detected Flags: {json.dumps(pattern_result.get('pattern_flags', []), indent=2)}

=== COMMUNITY REPORTS ===
Total Reports: {community_result.get('total_reports', 0)}
Verdict: {community_result.get('verdict', 'No data')}
Community Risk: {community_result.get('community_risk', 'unknown')}
Breakdown: {json.dumps(community_result.get('breakdown', []), indent=2)}
Recent reports: {json.dumps([r.get('text','') for r in community_result.get('recent_descriptions', [])], indent=2)}

=== USER-PROVIDED MESSAGE (if any) ===
{user_message if user_message.strip() else "No message provided by user."}

=== YOUR TASK ===
Provide a concise risk assessment with:
1. A one-sentence VERDICT (e.g., "This is HIGH RISK — likely an impersonation scam.")
2. 3–5 bullet points of KEY REASONING explaining exactly why
3. One RECOMMENDED ACTION the user should take

Be specific to India. Reference Indian institutions, telecom rules, and known scam patterns where relevant.
Keep each bullet point under 25 words.
Do NOT be vague. Do NOT just repeat the data. SYNTHESIZE it.

Format your response as JSON with this exact structure:
{{
  "verdict": "one sentence verdict here",
  "risk_level": "HIGH|MEDIUM|LOW|SAFE",
  "reasoning": ["point 1", "point 2", "point 3"],
  "recommended_action": "one clear action the user should take"
}}"""

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",   # Free model on Groq
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,                 # Low temp for consistent analysis
            max_tokens=600,
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content
        parsed = json.loads(raw)

        return {
            "available": True,
            "verdict": parsed.get("verdict", "No verdict generated"),
            "risk_level": parsed.get("risk_level", "UNKNOWN"),
            "reasoning": parsed.get("reasoning", []),
            "recommended_action": parsed.get("recommended_action", ""),
            "model": "Llama 3.1 8B (via Groq)",
        }

    except json.JSONDecodeError as e:
        return {
            "available": True,
            "verdict": "AI analysis completed but response parsing failed",
            "error": str(e),
            "reasoning": [],
        }
    except Exception as e:
        return {
            "available": False,
            "verdict": f"AI analysis failed: {str(e)}",
            "reasoning": [],
        }
