# Notion GTM Operations Hub — SOP Automation

Automates the creation of Standard Operating Procedures (SOPs) for a B2B SaaS RevOps team. Scripts connect to the Anthropic Claude API to generate structured, role-specific content and publish formatted pages directly to a Notion database — replacing copy-paste templates with a single command.

---

## Project overview

RevOps teams live and die by process documentation, but writing SOPs from scratch is slow and inconsistently done. This project solves that by combining an LLM (Claude) with Notion's API to produce publication-ready SOPs in seconds. Every section is generated with the specific process title and business area in mind, so the output is immediately usable rather than generic filler text.

The project targets a **Notion SOP Library database** as the destination, mapping generated content to database properties (title, category, status) and writing the full document body as structured Notion blocks.

---

## Scripts

### `sop_creator.py` — Interactive template scaffold

A command-line tool that prompts the user for a process name, description, and category, then creates a blank SOP page in Notion using a fixed template structure. No AI involved — the page body contains placeholder text that a human fills in afterward.

**Best for:** Quickly scaffolding a page when you already know what you want to write.

```
python sop_creator.py
```

### `sop_writer.py` — AI-generated SOP publisher

Accepts a title and process area as command-line arguments, calls Claude to generate a complete, context-aware SOP, parses the response into discrete sections, and publishes the full document to Notion as structured blocks.

**Best for:** Generating a first draft that is 80–90% production-ready without writing a word.

```
python sop_writer.py "Lead Handoff Process" "CRM"
```

| | `sop_creator.py` | `sop_writer.py` |
|---|---|---|
| Input method | Interactive prompts | CLI arguments |
| Content source | Human-written | Claude API |
| Notion body | Placeholder template | Fully generated sections |
| Use case | Blank scaffold | AI first draft |
| External APIs | Notion only | Notion + Anthropic |

---

## Requirements

**Python:** 3.10+

**Install dependencies:**
```bash
pip install requests anthropic
```

**Environment variables:**

| Variable | Required by | Description |
|---|---|---|
| `NOTION_TOKEN` | Both scripts | Notion internal integration token. Create one at [notion.so/my-integrations](https://www.notion.so/my-integrations) and share it with your database. |
| `ANTHROPIC_API_KEY` | `sop_writer.py` only | Anthropic API key from [console.anthropic.com](https://console.anthropic.com). |

Set them in your shell before running:

```bash
# macOS / Linux
export NOTION_TOKEN=ntn_xxxxxxxxxxxx
export ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxx

# Windows Command Prompt
set NOTION_TOKEN=ntn_xxxxxxxxxxxx
set ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxx

# Windows PowerShell
$env:NOTION_TOKEN="ntn_xxxxxxxxxxxx"
$env:ANTHROPIC_API_KEY="sk-ant-xxxxxxxxxxxx"
```

---

## Running `sop_writer.py`

```
python sop_writer.py "<sop_title>" "<process_area>"
```

**Arguments:**

| Argument | Description | Example |
|---|---|---|
| `sop_title` | The name of the process being documented | `"Lead Handoff Process"` |
| `process_area` | The business area or team this belongs to | `"CRM"` |

**Examples:**

```bash
python sop_writer.py "Lead Handoff Process" "CRM"
python sop_writer.py "MQL to SQL Conversion Workflow" "Marketing"
python sop_writer.py "Customer Health Score Review" "CS"
python sop_writer.py "Pipeline Forecast Submission" "Reporting"
python sop_writer.py "New Rep Ramp Checklist" "Onboarding"
```

**Expected output:**
```
Generating SOP for "Lead Handoff Process" (CRM)...
Publishing to Notion...
SOP created: Lead Handoff Process — https://www.notion.so/...
```

---

## What gets created in Notion

Each run creates one new page in the SOP Library database with the following structure:

**Database properties:**

| Property | Value |
|---|---|
| Doc name | The `sop_title` argument |
| Category | The `process_area` argument (multi-select) |
| Status | `Not started` |

**Page body — seven sections, each as a `heading_2` block:**

1. **Purpose** — one sentence explaining what the process achieves
2. **When to use this** — 2–3 specific trigger conditions (e.g. "when a deal moves to Closed Won")
3. **Prerequisites** — bulleted list of required access, data, or prior steps
4. **Step-by-step process** — 6–10 numbered actions, each referencing the relevant tool
5. **Common mistakes to avoid** — 3–4 bullet points on known failure modes
6. **Owner** — the role responsible for execution and upkeep
7. **Review frequency** — cadence plus triggers for an unscheduled review

The prompt explicitly instructs Claude to write for a RevOps team at a B2B SaaS company using the specific title and process area provided, so each generated SOP reflects real workflows rather than generic descriptions.

---

## Adapting for a different database

Three changes are needed:

**1. Update the database ID** in `sop_writer.py`:
```python
# Line 16
SOP_DATABASE_ID = "your_database_id_here"
```
Find the ID in the Notion URL when viewing the database: `notion.so/your-workspace/<database_id>?v=...`

**2. Update the properties block** in `build_page_payload()` to match your schema:
```python
"properties": {
    "Name": {                          # your title property name
        "title": [{"text": {"content": sop_title}}]
    },
    "Team": {                          # your category/tag property name
        "select": {"name": process_area}   # use "select" if single, "multi_select" if multiple
    },
    "Stage": {                         # your status property name
        "status": {"name": "Draft"}
    },
},
```

**3. Make sure your integration has access** to the new database: open the database in Notion → `...` menu → Connections → add your integration.

No other changes are required. The Claude prompt, block builders, and section parser are all database-agnostic.

---

## Project structure

```
notion-gtm-hub/
├── sop_creator.py   # Interactive scaffold (Notion only)
├── sop_writer.py    # AI-generated SOP publisher (Claude + Notion)
└── README.md
```
