"""
GoHighLevel (GHL) API Client
Handles all REST calls to the GHL v2 API for lead/contact operations.
"""

import os
import httpx
from typing import Optional


GHL_BASE_URL = "https://services.leadconnectorhq.com"


def _get_headers() -> dict:
    """Build auth headers using the GHL Private Integration Token."""
    token = os.environ.get("GHL_API_KEY")
    if not token:
        raise ValueError("GHL_API_KEY environment variable is not set.")
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Version": "2021-07-28",
    }


async def get_contact(contact_id: str) -> dict:
    """
    Fetch a single contact/lead by ID from GoHighLevel.

    Args:
        contact_id: The GHL contact ID (e.g. 'abc123xyz')

    Returns:
        Full contact object with name, email, phone, tags, custom fields, etc.
    """
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            f"{GHL_BASE_URL}/contacts/{contact_id}",
            headers=_get_headers(),
        )
        resp.raise_for_status()
        return resp.json().get("contact", resp.json())


async def search_contacts(query: str, location_id: str, limit: int = 5) -> list[dict]:
    """
    Search contacts by name, email, or phone in a GHL location/sub-account.

    Args:
        query: Search term (name, email, phone)
        location_id: GHL location/sub-account ID
        limit: Max results (default 5)

    Returns:
        List of matching contact objects
    """
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            f"{GHL_BASE_URL}/contacts/search",
            headers=_get_headers(),
            params={
                "locationId": location_id,
                "query": query,
                "limit": limit,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("contacts", [])


async def update_contact_tags(contact_id: str, tags: list[str]) -> dict:
    """
    Add tags to a contact in GoHighLevel (non-destructive, appends).

    Args:
        contact_id: The GHL contact ID
        tags: List of tag strings to add (e.g. ['hot-lead', 'qualified'])

    Returns:
        Updated contact object
    """
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.put(
            f"{GHL_BASE_URL}/contacts/{contact_id}",
            headers=_get_headers(),
            json={"tags": tags},
        )
        resp.raise_for_status()
        return resp.json().get("contact", resp.json())


async def add_note_to_contact(contact_id: str, note_body: str) -> dict:
    """
    Add a note to a GHL contact (visible in contact timeline).

    Args:
        contact_id: The GHL contact ID
        note_body: Text content of the note

    Returns:
        Created note object
    """
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            f"{GHL_BASE_URL}/contacts/{contact_id}/notes",
            headers=_get_headers(),
            json={"body": note_body},
        )
        resp.raise_for_status()
        return resp.json().get("note", resp.json())


async def update_opportunity_stage(
    pipeline_id: str,
    opportunity_id: str,
    stage_id: str,
) -> dict:
    """
    Move a deal/opportunity to a different pipeline stage.

    Args:
        pipeline_id: GHL pipeline ID
        opportunity_id: The opportunity/deal ID
        stage_id: The target stage ID

    Returns:
        Updated opportunity object
    """
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.put(
            f"{GHL_BASE_URL}/opportunities/{opportunity_id}",
            headers=_get_headers(),
            json={"pipelineStageId": stage_id},
        )
        resp.raise_for_status()
        return resp.json().get("opportunity", resp.json())
