"""
Groq-powered Lead Qualification Engine

Uses Groq's fast inference to score and analyze leads pulled from GHL.
Outputs structured qualification data: score, tier, reasoning, next steps.
"""

import os
import json
from groq import AsyncGroq


QUALIFICATION_SYSTEM_PROMPT = """You are an expert sales qualification AI for a high-performance sales team.

Your job is to analyze a lead's profile and produce a structured qualification report.

You MUST respond with ONLY a valid JSON object — no markdown, no explanation, no extra text.

JSON schema:
{
  "score": <integer 1-100>,
  "tier": <"hot" | "warm" | "cold">,
  "budget_fit": <"high" | "medium" | "low" | "unknown">,
  "authority": <"decision_maker" | "influencer" | "unknown">,
  "need_strength": <"strong" | "moderate" | "weak" | "unknown">,
  "timeline": <"immediate" | "short_term" | "long_term" | "unknown">,
  "summary": <string, 2-3 sentences about this lead>,
  "strengths": [<list of positive signals, max 4>],
  "risks": [<list of concerns or missing info, max 4>],
  "recommended_next_action": <string, specific CRM action to take>,
  "suggested_tags": [<list of GHL tag strings, max 3>]
}

Scoring guide:
- 80-100: Hot lead — strong BANT signals, act immediately
- 50-79:  Warm lead — some signals, needs nurturing
- 1-49:   Cold lead — poor fit or insufficient data
"""


def _build_lead_prompt(contact: dict, extra_context: str = "") -> str:
    """Format the contact data into a structured prompt for Groq."""
    name = f"{contact.get('firstName', '')} {contact.get('lastName', '')}".strip() or "Unknown"
    email = contact.get("email", "N/A")
    phone = contact.get("phone", "N/A")
    company = contact.get("companyName", "N/A")
    source = contact.get("source", "N/A")
    tags = ", ".join(contact.get("tags", [])) or "None"
    custom_fields = contact.get("customFields", [])

    # Format custom fields (key GHL data)
    cf_lines = ""
    for cf in custom_fields:
        field_name = cf.get("name") or cf.get("id", "field")
        value = cf.get("value") or cf.get("fieldValue", "N/A")
        cf_lines += f"  - {field_name}: {value}\n"

    prompt = f"""Qualify this sales lead based on their profile:

CONTACT PROFILE:
- Name: {name}
- Email: {email}
- Phone: {phone}
- Company: {company}
- Lead Source: {source}
- Current Tags: {tags}
- Date Added: {contact.get('dateAdded', 'N/A')}

CUSTOM FIELDS:
{cf_lines if cf_lines else '  (none)'}
"""

    if extra_context:
        prompt += f"\nADDITIONAL CONTEXT FROM SALES REP:\n{extra_context}\n"

    prompt += "\nProvide your qualification analysis as a JSON object."
    return prompt


async def qualify_lead_with_groq(contact: dict, extra_context: str = "") -> dict:
    """
    Run lead qualification via Groq LLM.

    Args:
        contact: Full GHL contact dict
        extra_context: Optional extra info from the sales rep

    Returns:
        Parsed qualification dict with score, tier, tags, etc.
    """
    client = AsyncGroq(api_key=os.environ.get("GROQ_API_KEY"))

    prompt = _build_lead_prompt(contact, extra_context)

    response = await client.chat.completions.create(
        model="llama-3.3-70b-versatile",   # Fast + smart for sales tasks
        messages=[
            {"role": "system", "content": QUALIFICATION_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,        # Low temp = consistent, reliable scores
        max_tokens=800,
        response_format={"type": "json_object"},  # Groq JSON mode
    )

    raw = response.choices[0].message.content
    result = json.loads(raw)

    # Inject metadata
    result["model_used"] = response.model
    result["contact_id"] = contact.get("id")
    result["contact_name"] = f"{contact.get('firstName', '')} {contact.get('lastName', '')}".strip()

    return result
