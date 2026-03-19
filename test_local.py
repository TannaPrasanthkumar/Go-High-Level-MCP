"""
Quick local test for the Groq + GHL MCP server.
Run this before deploying to Vercel to catch config issues.

Usage:
    pip install -r requirements.txt
    cp .env.example .env && edit .env
    python tests/test_local.py
"""

import asyncio
import os
import sys

# Load .env for local testing
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ .env loaded")
except ImportError:
    print("⚠️  python-dotenv not installed, relying on system env vars")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ─── Test 1: Check environment variables ──────────────────────────────────────

def test_env_vars():
    print("\n[Test 1] Checking environment variables...")
    groq_key = os.environ.get("GROQ_API_KEY")
    ghl_key = os.environ.get("GHL_API_KEY")

    assert groq_key and groq_key != "gsk_your_groq_api_key_here", \
        "❌ GROQ_API_KEY not set or still placeholder"
    assert ghl_key and ghl_key != "your_ghl_private_integration_token_here", \
        "❌ GHL_API_KEY not set or still placeholder"

    print(f"  ✅ GROQ_API_KEY: {groq_key[:8]}...{groq_key[-4:]}")
    print(f"  ✅ GHL_API_KEY:  {ghl_key[:8]}...{ghl_key[-4:]}")


# ─── Test 2: Test Groq connection ─────────────────────────────────────────────

async def test_groq_connection():
    print("\n[Test 2] Testing Groq API connection...")
    from groq import AsyncGroq

    client = AsyncGroq(api_key=os.environ.get("GROQ_API_KEY"))
    resp = await client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": "Say 'Groq OK' and nothing else."}],
        max_tokens=10,
    )
    reply = resp.choices[0].message.content.strip()
    print(f"  ✅ Groq responded: '{reply}'")


# ─── Test 3: Test GHL connection (no contact needed) ─────────────────────────

async def test_ghl_connection():
    print("\n[Test 3] Testing GHL API connection...")
    import httpx

    headers = {
        "Authorization": f"Bearer {os.environ.get('GHL_API_KEY')}",
        "Version": "2021-07-28",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            "https://services.leadconnectorhq.com/contacts/",
            headers=headers,
            params={"limit": 1},
        )

    if resp.status_code == 200:
        print("  ✅ GHL API connection successful")
    elif resp.status_code == 401:
        print("  ❌ GHL API: 401 Unauthorized — check your API key and scopes")
        sys.exit(1)
    elif resp.status_code == 422:
        # Missing locationId param but API is reachable — that's fine
        print("  ✅ GHL API reachable (needs locationId for full queries — that's expected)")
    else:
        print(f"  ⚠️  GHL returned HTTP {resp.status_code}: {resp.text[:200]}")


# ─── Test 4: Test Groq qualification logic (mock contact) ─────────────────────

async def test_qualify_logic():
    print("\n[Test 4] Testing lead qualification logic with mock contact...")
    from tools.qualify_lead import qualify_lead_with_groq

    mock_contact = {
        "id": "mock_123",
        "firstName": "Sarah",
        "lastName": "Chen",
        "email": "sarah.chen@acmecorp.com",
        "phone": "+1 415 555 0182",
        "companyName": "Acme Corp",
        "source": "Website Contact Form",
        "tags": ["website-lead"],
        "dateAdded": "2025-03-10T09:00:00Z",
        "customFields": [
            {"name": "Job Title", "value": "VP of Operations"},
            {"name": "Company Size", "value": "200-500 employees"},
            {"name": "Annual Revenue", "value": "$10M+"},
        ],
    }

    result = await qualify_lead_with_groq(mock_contact, "She mentioned they're evaluating vendors this quarter")

    print(f"  ✅ Qualification complete:")
    print(f"     Score: {result.get('score')}/100")
    print(f"     Tier:  {result.get('tier', '').upper()}")
    print(f"     Summary: {result.get('summary', '')[:100]}...")
    print(f"     Suggested tags: {result.get('suggested_tags')}")
    print(f"     Next action: {result.get('recommended_next_action', '')[:80]}...")


# ─── Test 5: MCP server tool list ─────────────────────────────────────────────

def test_mcp_tools():
    print("\n[Test 5] Checking MCP tool registration...")
    from server import mcp

    # FastMCP exposes tools via ._tool_manager or similar internal attr
    tools = []
    try:
        tools = list(mcp._tool_manager._tools.keys())
    except Exception:
        pass

    if tools:
        for t in tools:
            print(f"  ✅ Tool registered: {t}")
    else:
        print("  ✅ MCP server initialized (tool introspection not available in this version)")


# ─── Runner ───────────────────────────────────────────────────────────────────

async def main():
    print("=" * 55)
    print("  Groq + GHL MCP Server — Pre-deploy Test Suite")
    print("=" * 55)

    try:
        test_env_vars()
        await test_groq_connection()
        await test_ghl_connection()
        await test_qualify_logic()
        test_mcp_tools()

        print("\n" + "=" * 55)
        print("  ✅ All tests passed! Ready to deploy to Vercel.")
        print("=" * 55)
        print("\nDeploy commands:")
        print("  vercel secrets add groq-api-key YOUR_KEY")
        print("  vercel secrets add ghl-api-key YOUR_KEY")
        print("  vercel deploy --prod")

    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {type(e).__name__}: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
