"""
sop_writer.py

Generates a structured SOP using the Claude API and creates a formatted
page in the Notion SOP Library database.

Usage:
    python sop_writer.py "Lead Handoff Process" "CRM"

Environment variables required:
    ANTHROPIC_API_KEY   — Anthropic API key
    NOTION_TOKEN        — Notion integration token

Dependencies:
    pip install requests anthropic
"""

import os
import sys
import argparse
import requests
import anthropic

# ── Configuration ─────────────────────────────────────────────────────────────

NOTION_API_URL   = "https://api.notion.com/v1"
NOTION_VERSION   = "2022-06-28"
SOP_DATABASE_ID  = "34ba8e337bf580a3befdd11b6dd70776"
CLAUDE_MODEL     = "claude-sonnet-4-20250514"

# Section headings expected in Claude's response (used to parse the output)
SECTIONS = [
    "Purpose",
    "When to use this",
    "Prerequisites",
    "Step-by-step process",
    "Common mistakes to avoid",
    "Owner",
    "Review frequency",
]

# ── Claude ────────────────────────────────────────────────────────────────────

def generate_sop(sop_title: str, process_area: str, api_key: str) -> str:
    """
    Call the Claude API to generate a structured SOP document.

    Sends a detailed prompt incorporating the SOP title and process area so
    the output is specific to that workflow rather than generic boilerplate.
    Returns Claude's raw response text.
    """
    client = anthropic.Anthropic(api_key=api_key)

    prompt = f"""You are a RevOps expert writing internal documentation for a B2B SaaS company.

Write a detailed, practical SOP (Standard Operating Procedure) for the following:

Title: {sop_title}
Process area: {process_area}

Format the SOP with exactly these section headers (use "## " prefix for each):

## Purpose
One clear sentence explaining what this process achieves and why it matters for a B2B SaaS RevOps team.

## When to use this
2-3 specific trigger conditions or scenarios that tell someone exactly when to follow this SOP. Be concrete — name real events (e.g. "when a deal stage moves to Closed Won", not "when needed").

## Prerequisites
A bulleted list of what must be in place before starting: systems access, data quality checks, prior steps completed, etc.

## Step-by-step process
6-10 numbered steps. Each step should be a single, actionable instruction. Include the system or tool involved where relevant (e.g. HubSpot, Salesforce, Notion, Slack).

## Common mistakes to avoid
3-4 bullet points describing the most frequent errors people make in this process and how to prevent them.

## Owner
The role (not a person's name) responsible for executing and maintaining this SOP within a typical B2B SaaS RevOps team.

## Review frequency
How often this SOP should be reviewed and updated, and what events should trigger an unscheduled review.

Write specifically for "{sop_title}" in the "{process_area}" area. Do not use placeholder text — every line should be directly relevant to this process."""

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text


# ── SOP parser ────────────────────────────────────────────────────────────────

def parse_sop(raw_text: str) -> dict[str, list[str]]:
    """
    Parse Claude's markdown-formatted SOP response into a dict keyed by section name.

    Each value is a list of content lines belonging to that section.
    Lines that are empty or contain only whitespace are excluded.
    """
    sections: dict[str, list[str]] = {}
    current_section: str | None = None

    for line in raw_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            current_section = stripped[3:].strip()
            sections[current_section] = []
        elif current_section is not None and stripped:
            sections[current_section].append(stripped)

    return sections


# ── Notion block builders ─────────────────────────────────────────────────────

def _heading2(text: str) -> dict:
    """Return a Notion heading_2 block."""
    return {
        "object": "block",
        "type": "heading_2",
        "heading_2": {"rich_text": [{"type": "text", "text": {"content": text}}]},
    }


def _paragraph(text: str) -> dict:
    """Return a Notion paragraph block."""
    return {
        "object": "block",
        "type": "paragraph",
        "paragraph": {"rich_text": [{"type": "text", "text": {"content": text}}]},
    }


def _numbered_item(text: str) -> dict:
    """Return a Notion numbered_list_item block."""
    return {
        "object": "block",
        "type": "numbered_list_item",
        "numbered_list_item": {"rich_text": [{"type": "text", "text": {"content": text}}]},
    }


def _bullet_item(text: str) -> dict:
    """Return a Notion bulleted_list_item block."""
    return {
        "object": "block",
        "type": "bulleted_list_item",
        "bulleted_list_item": {"rich_text": [{"type": "text", "text": {"content": text}}]},
    }


def _callout(text: str) -> dict:
    """Return a Notion callout block with a clipboard emoji."""
    return {
        "object": "block",
        "type": "callout",
        "callout": {
            "rich_text": [{"type": "text", "text": {"content": text}}],
            "icon": {"emoji": "📋"},
        },
    }


# ── Page builder ──────────────────────────────────────────────────────────────

def _clean_line(line: str) -> str:
    """Strip leading markdown list markers (-, *, •, digits+dot) from a line."""
    for prefix in ("- ", "* ", "• "):
        if line.startswith(prefix):
            return line[len(prefix):].strip()
    # numbered: "1. text" or "1) text"
    parts = line.split(". ", 1)
    if len(parts) == 2 and parts[0].strip().isdigit():
        return parts[1].strip()
    parts = line.split(") ", 1)
    if len(parts) == 2 and parts[0].strip().isdigit():
        return parts[1].strip()
    return line


def build_page_blocks(sop_title: str, process_area: str, sections: dict[str, list[str]]) -> list[dict]:
    """
    Convert the parsed SOP sections into a flat list of Notion block objects.

    Sections with numbered steps use numbered_list_item blocks; sections that
    are naturally bullet-style (Prerequisites, Common mistakes) use
    bulleted_list_item blocks; single-line sections (Purpose, Owner, Review
    frequency) use paragraph blocks.
    """
    bullet_sections  = {"Prerequisites", "Common mistakes to avoid"}
    numbered_sections = {"Step-by-step process"}

    blocks: list[dict] = [
        _callout(f"Process area: {process_area}  |  Status: Not started"),
    ]

    for section in SECTIONS:
        blocks.append(_heading2(section))
        lines = sections.get(section, ["(not generated)"])
        for line in lines:
            clean = _clean_line(line)
            if not clean:
                continue
            if section in numbered_sections:
                blocks.append(_numbered_item(clean))
            elif section in bullet_sections:
                blocks.append(_bullet_item(clean))
            else:
                blocks.append(_paragraph(clean))

    return blocks


def build_page_payload(sop_title: str, process_area: str, blocks: list[dict]) -> dict:
    """
    Assemble the full Notion API payload for creating a new SOP page.

    Maps sop_title → Doc name (title), process_area → Category (multi_select),
    and Status → 'Not started'. The page body is the provided list of blocks.
    """
    return {
        "parent": {"database_id": SOP_DATABASE_ID},
        "properties": {
            "Doc name": {
                "title": [{"text": {"content": sop_title}}]
            },
            "Category": {
                "multi_select": [{"name": process_area}]
            },
            "Status": {
                "status": {"name": "Not started"}
            },
        },
        "children": blocks,
    }


# ── Notion API ────────────────────────────────────────────────────────────────

def create_notion_page(payload: dict, notion_token: str) -> dict:
    """
    POST the page payload to the Notion API and return the response JSON.

    Raises requests.exceptions.HTTPError on a non-2xx response.
    """
    response = requests.post(
        f"{NOTION_API_URL}/pages",
        headers={
            "Authorization": f"Bearer {notion_token}",
            "Notion-Version": NOTION_VERSION,
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=20,
    )
    response.raise_for_status()
    return response.json()


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    """Parse CLI arguments, generate the SOP via Claude, and publish it to Notion."""
    parser = argparse.ArgumentParser(
        description="Generate an SOP with Claude and publish it to Notion."
    )
    parser.add_argument("sop_title",    help='SOP name, e.g. "Lead Handoff Process"')
    parser.add_argument("process_area", help='Business area, e.g. "CRM" or "Marketing"')
    args = parser.parse_args()

    # ── Credentials ──────────────────────────────────────────────────────────
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY")
    if not anthropic_key:
        print("Error: ANTHROPIC_API_KEY environment variable is not set.")
        sys.exit(1)

    notion_token = os.environ.get("NOTION_TOKEN")
    if not notion_token:
        print("Error: NOTION_TOKEN environment variable is not set.")
        sys.exit(1)

    # ── Generate SOP ─────────────────────────────────────────────────────────
    print(f'Generating SOP for "{args.sop_title}" ({args.process_area})...')
    try:
        raw_text = generate_sop(args.sop_title, args.process_area, anthropic_key)
    except anthropic.APIError as e:
        print(f"Error: Claude API request failed — {e}")
        sys.exit(1)

    sections = parse_sop(raw_text)

    missing = [s for s in SECTIONS if s not in sections]
    if missing:
        print(f"Warning: Claude did not return these sections: {', '.join(missing)}")

    # ── Publish to Notion ─────────────────────────────────────────────────────
    print("Publishing to Notion...")
    blocks  = build_page_blocks(args.sop_title, args.process_area, sections)
    payload = build_page_payload(args.sop_title, args.process_area, blocks)

    try:
        result = create_notion_page(payload, notion_token)
    except requests.exceptions.HTTPError as e:
        error_body = e.response.json() if e.response else {}
        print(f"Error: Notion API returned {e.response.status_code}")
        print(f"  {error_body.get('message', str(e))}")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"Error: could not reach Notion API — {e}")
        sys.exit(1)

    page_url = result.get("url", "URL not available")
    print(f"SOP created: {args.sop_title} — {page_url}")


if __name__ == "__main__":
    main()
