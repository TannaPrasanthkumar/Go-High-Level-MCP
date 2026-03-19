"""
Groq + GoHighLevel MCP Server
==============================
A FastMCP server that connects Groq's fast LLM inference with the
GoHighLevel CRM to power AI-assisted sales workflows.

Deployed as a persistent HTTP server on Railway.

Tools available:
  - get_ghl_contact        → Fetch a GHL lead by ID
  - search_ghl_contacts    → Search leads by name/email/phone
  - qualify_lead           → AI score + tier a lead using Groq
  - full_qualify_and_tag   → Qualify + auto-tag + add note in one shot
  - update_lead_tags       → Manually update tags on a GHL contact
  - add_qualification_note → Add a note to a GHL contact timeline
"""

import os
import uvicorn
from fastmcp import FastMCP
from tools import (
    get_contact,
    search_contacts,
    update_contact_tags,
    add_note_to_contact,
    qualify_lead_with_groq,
)

# ─── MCP Server Init ──────────────────────────────────────────────────────────

mcp = FastMCP(
    name="Groq-GHL Sales MCP",
    instructions=(
        "This MCP server connects Groq AI with GoHighLevel CRM to help sales teams "
        "qualify leads, tag contacts, and log AI-generated notes. "
        "Use qualify_lead for scoring, full_qualify_and_tag for the full workflow."
    ),
)

# ─── Tool 1: Get Contact ──────────────────────────────────────────────────────

@mcp.tool
async def get_ghl_contact(contact_id: str) -> dict:
    """
    Fetch a lead's full profile from GoHighLevel by their contact ID.

    Use this to retrieve all info about a lead before qualifying them —
    name, email, phone, company, source, tags, and custom fields.

    Args:
        contact_id: The GHL contact ID string (e.g. 'xKj92mAbcDef')

    Returns:
        Full contact object from GHL
    """
    contact = await get_contact(contact_id)
    return {
        "success": True,
        "contact": contact,
    }


# ─── Tool 2: Search Contacts ──────────────────────────────────────────────────

@mcp.tool
async def search_ghl_contacts(
    query: str,
    location_id: str,
    limit: int = 5,
) -> dict:
    """
    Search for leads/contacts in a GoHighLevel sub-account by name, email, or phone.

    Args:
        query: Search term — partial name, email, or phone number
        location_id: The GHL location/sub-account ID to search within
        limit: Number of results to return (default 5, max 20)

    Returns:
        List of matching contacts with their IDs and basic info
    """
    limit = min(limit, 20)
    contacts = await search_contacts(query, location_id, limit)
    return {
        "success": True,
        "count": len(contacts),
        "contacts": [
            {
                "id": c.get("id"),
                "name": f"{c.get('firstName', '')} {c.get('lastName', '')}".strip(),
                "email": c.get("email"),
                "phone": c.get("phone"),
                "tags": c.get("tags", []),
                "source": c.get("source"),
            }
            for c in contacts
        ],
    }


# ─── Tool 3: Qualify Lead (AI) ────────────────────────────────────────────────

@mcp.tool
async def qualify_lead(
    contact_id: str,
    extra_context: str = "",
) -> dict:
    """
    Use Groq AI (Llama 3.3 70B) to qualify and score a GHL lead.

    Automatically fetches the lead from GHL, then runs AI analysis to produce:
    - A score (1-100)
    - A tier: hot / warm / cold
    - BANT signals: budget fit, authority, need strength, timeline
    - 2-3 sentence summary of the lead
    - Key strengths and risks
    - Recommended next action for the sales rep
    - Suggested GHL tags

    Args:
        contact_id: GHL contact ID to qualify
        extra_context: Optional additional context from the sales rep
                       (e.g. 'They called in asking about enterprise plan pricing')

    Returns:
        Structured qualification report from Groq
    """
    # Step 1: Fetch the contact from GHL
    contact = await get_contact(contact_id)

    # Step 2: Run Groq qualification
    result = await qualify_lead_with_groq(contact, extra_context)

    return {
        "success": True,
        "qualification": result,
    }


# ─── Tool 4: Full Qualify + Tag + Note (Power Tool) ──────────────────────────

@mcp.tool
async def full_qualify_and_tag(
    contact_id: str,
    extra_context: str = "",
    auto_tag: bool = True,
    add_note: bool = True,
) -> dict:
    """
    Full qualification workflow in one call:
    1. Fetch contact from GHL
    2. Run Groq AI qualification
    3. (Optional) Apply AI-suggested tags to the contact
    4. (Optional) Log qualification summary as a note in GHL timeline

    This is the recommended tool for end-to-end lead qualification.

    Args:
        contact_id: GHL contact ID to process
        extra_context: Extra info from the sales rep about this lead
        auto_tag: Whether to automatically apply AI-suggested tags (default True)
        add_note: Whether to log the AI analysis as a GHL note (default True)

    Returns:
        Qualification report + confirmation of GHL updates
    """
    actions_taken = []

    # Step 1: Fetch contact
    contact = await get_contact(contact_id)
    contact_name = f"{contact.get('firstName', '')} {contact.get('lastName', '')}".strip()

    # Step 2: Qualify with Groq
    qualification = await qualify_lead_with_groq(contact, extra_context)

    # Step 3: Apply tags in GHL
    tags_applied = []
    if auto_tag and qualification.get("suggested_tags"):
        # Merge existing tags + new AI tags (avoid duplicates)
        existing_tags = contact.get("tags", [])
        new_tags = qualification["suggested_tags"]
        
        # Always add tier tag
        tier_tag = f"ai-{qualification.get('tier', 'unknown')}-lead"
        all_tags = list(set(existing_tags + new_tags + [tier_tag]))
        
        await update_contact_tags(contact_id, all_tags)
        tags_applied = new_tags + [tier_tag]
        actions_taken.append(f"Applied tags: {', '.join(tags_applied)}")

    # Step 4: Add note to GHL timeline
    note_added = False
    if add_note:
        score = qualification.get("score", "N/A")
        tier = qualification.get("tier", "unknown").upper()
        summary = qualification.get("summary", "No summary.")
        next_action = qualification.get("recommended_next_action", "N/A")
        strengths = "\n".join(f"  ✓ {s}" for s in qualification.get("strengths", []))
        risks = "\n".join(f"  ⚠ {r}" for r in qualification.get("risks", []))

        note_body = f"""🤖 AI Lead Qualification Report
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Score: {score}/100  |  Tier: {tier}
Budget Fit: {qualification.get('budget_fit', 'unknown')}
Authority: {qualification.get('authority', 'unknown')}
Need Strength: {qualification.get('need_strength', 'unknown')}
Timeline: {qualification.get('timeline', 'unknown')}

📋 Summary:
{summary}

✅ Strengths:
{strengths if strengths else '  (none identified)'}

⚠️ Risks:
{risks if risks else '  (none identified)'}

🎯 Recommended Next Action:
{next_action}

Model: {qualification.get('model_used', 'Groq')}
"""
        await add_note_to_contact(contact_id, note_body)
        note_added = True
        actions_taken.append("Added qualification note to contact timeline")

    return {
        "success": True,
        "contact_name": contact_name,
        "contact_id": contact_id,
        "qualification": qualification,
        "ghl_actions": {
            "tags_applied": tags_applied,
            "note_added": note_added,
            "actions_taken": actions_taken,
        },
    }


# ─── Tool 5: Update Tags ──────────────────────────────────────────────────────

@mcp.tool
async def update_lead_tags(contact_id: str, tags: list[str]) -> dict:
    """
    Manually update/set tags on a GoHighLevel contact.

    Args:
        contact_id: The GHL contact ID
        tags: Complete list of tags to set on the contact
              (this replaces all existing tags)

    Returns:
        Confirmation with updated contact info
    """
    updated = await update_contact_tags(contact_id, tags)
    return {
        "success": True,
        "contact_id": contact_id,
        "tags_set": tags,
        "contact": updated,
    }


# ─── Tool 6: Add Note ─────────────────────────────────────────────────────────

@mcp.tool
async def add_qualification_note(contact_id: str, note: str) -> dict:
    """
    Add a custom note to a GHL contact's activity timeline.

    Useful for logging sales rep observations, call notes, or
    AI-generated insights about a lead.

    Args:
        contact_id: The GHL contact ID
        note: The note text to add (supports plain text, max ~5000 chars)

    Returns:
        Confirmation with created note details
    """
    created_note = await add_note_to_contact(contact_id, note)
    return {
        "success": True,
        "contact_id": contact_id,
        "note_id": created_note.get("id"),
        "body_preview": note[:120] + ("..." if len(note) > 120 else ""),
    }


# ─── Entry Point (Railway + Local) ───────────────────────────────────────────

if __name__ == "__main__":
    transport = os.environ.get("MCP_TRANSPORT", "streamable-http")
    port = int(os.environ.get("PORT", 8000))  # Railway injects PORT automatically
    host = os.environ.get("HOST", "0.0.0.0")

    if transport == "stdio":
        # Local testing with MCP Inspector
        mcp.run(transport="stdio")
    else:
        # Railway / production — use uvicorn directly for reliable host/port binding
        print(f"🚀 Starting Groq-GHL MCP Server on {host}:{port}")
        app = mcp.http_app(transport="streamable-http")
        uvicorn.run(app, host=host, port=port)