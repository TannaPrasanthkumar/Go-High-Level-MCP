# 🤖 Groq + GoHighLevel MCP Server

An MCP (Model Context Protocol) server that connects **Groq's ultra-fast LLM inference** with the **GoHighLevel CRM** to power AI-assisted sales qualification workflows.

Deployed as a **persistent HTTP server on Railway** — no timeout limits, full SSE streaming support.

## ✨ What It Does

When a sales rep (or AI agent) needs to qualify a lead, this server:

1. **Fetches** the lead's full profile from GoHighLevel
2. **Scores** them using Groq's Llama 3.3 70B — producing a score (1–100), tier (hot/warm/cold), BANT signals, and recommended next action
3. **Tags** the contact in GHL automatically (`ai-hot-lead`, etc.)
4. **Logs** a detailed qualification note to the contact's activity timeline

---

## 🛠️ MCP Tools

| Tool | Description |
|------|-------------|
| `get_ghl_contact` | Fetch a lead by GHL contact ID |
| `search_ghl_contacts` | Search leads by name, email, or phone |
| `qualify_lead` | AI-score a lead using Groq |
| `full_qualify_and_tag` | Full workflow: qualify + tag + note in one call |
| `update_lead_tags` | Manually set tags on a contact |
| `add_qualification_note` | Add a note to a contact's timeline |

---

## 🗂️ Project Structure

```
groq-ghl-mcp/
├── tools/
│   ├── __init__.py
│   ├── ghl_client.py     # GHL REST API wrapper
│   └── qualify_lead.py   # Groq qualification engine
├── server.py             # FastMCP server + tool definitions
├── requirements.txt
├── railway.toml          # Railway deployment config
├── Dockerfile            # Docker build (Railway uses this)
└── .env.example
```

---

## 🚀 Setup & Deploy

### 1. Clone & Install Locally

```bash
git clone https://github.com/TannaPrasanthkumar/Go-High-Level-MCP
cd groq-ghl-mcp
pip install -r requirements.txt
```

### 2. Configure Environment Variables

```bash
cp .env.example .env
```

Fill in `.env`:

```env
GROQ_API_KEY=gsk_...
GHL_API_KEY=eyJ...
```

**GHL Private Integration Token scopes required:**
- `contacts.readonly` + `contacts.write`
- `notes.write`
- `opportunities.write`

### 3. Test Locally

```bash
# Run test suite (validates Groq + GHL connections)
python tests/test_local.py

# Or start the server
python server.py
# → Running on http://localhost:8000/mcp
```

---

## ☁️ Deploy to Railway

### Option A — Railway Dashboard (Easiest)

1. Go to [railway.app](https://railway.app) → **New Project** → **Deploy from GitHub repo**
2. Connect your GitHub repo
3. Go to your service → **Variables** tab → add:
   ```
   GROQ_API_KEY = gsk_your_key_here
   GHL_API_KEY  = your_ghl_token_here
   ```
4. Railway auto-detects the `Dockerfile` and deploys
5. Go to **Settings** → **Networking** → **Generate Domain**

Your server is live at:
```
https://your-project.up.railway.app/mcp
```

### Option B — Railway CLI

```bash
npm install -g @railway/cli

railway login
railway init
railway variables set GROQ_API_KEY=gsk_your_key
railway variables set GHL_API_KEY=your_ghl_token
railway up --detach
```

---

## 🔌 Connect to MCP Clients

**Claude Desktop** (`~/Library/Application Support/Claude/claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "groq-ghl-sales": {
      "url": "https://your-project.up.railway.app/mcp",
      "transport": "streamable-http"
    }
  }
}
```

**Cursor** (`~/.cursor/mcp.json`):
```json
{
  "mcpServers": {
    "groq-ghl-sales": {
      "url": "https://your-project.up.railway.app/mcp"
    }
  }
}
```

---

## 📄 License

MIT
