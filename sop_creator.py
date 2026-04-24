"""
sop_creator.py

Creates a new SOP page in the Notion SOP Library database.
Requires a Notion integration token with access to the GTM Operations Hub.

Usage:
    python sop_creator.py

Dependencies:
    pip install requests
"""

import os
import sys
from datetime import date
import requests

# ── Configuration ────────────────────────────────────────────────────────────

NOTION_API_URL = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"

# SOP Library database ID (from GTM Operations Hub)
SOP_DATABASE_ID = "34ba8e337bf580a3befdd11b6dd70776"

# Available category options (will be created in Notion if they don't exist yet)
CATEGORIES = [
    "CRM",
    "Marketing",
    "CS",
    "Reporting",
    "Sales Process",
    "Onboarding",
]

# ── Helpers ───────────────────────────────────────────────────────────────────

def get_auth_token() -> str:
    """Read the Notion integration token from env or prompt the user."""
    token = os.environ.get("NOTION_TOKEN")
    if not token:
        print("\nNo NOTION_TOKEN environment variable found.")
        token = input("Enter your Notion integration token: ").strip()
    if not token:
        print("Error: a Notion token is required.")
        sys.exit(1)
    return token


def prompt_category() -> str:
    """Display the category menu and return the user's selection."""
    print("\nSelect a category:")
    for i, cat in enumerate(CATEGORIES, start=1):
        print(f"  {i}. {cat}")
    while True:
        choice = input("Enter number (1-6): ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(CATEGORIES):
            return CATEGORIES[int(choice) - 1]
        print("  Invalid choice, please enter a number between 1 and 6.")


def build_page_payload(title: str, category: str, description: str) -> dict:
    """
    Build the Notion API payload for a new SOP page.

    Properties mapped to the SOP Library schema:
      - Doc name  → title
      - Category  → multi_select  (new options are created automatically)
      - Status    → status        ('Not started' is the closest to 'Draft')
      - Summary   → rich_text     (short description shown in list/gallery views)

    Body content uses Notion block objects to render the structured template.
    """
    today = date.today().isoformat()  # used in the body; Last updated time is auto-set

    payload = {
        "parent": {"database_id": SOP_DATABASE_ID},
        # ── Database properties ──────────────────────────────────────────────
        "properties": {
            "Doc name": {
                "title": [{"text": {"content": title}}]
            },
            "Category": {
                "multi_select": [{"name": category}]
            },
            "Status": {
                # 'Draft' does not exist in the schema; 'Not started' is equivalent
                "status": {"name": "Not started"}
            },
            "Summary": {
                "rich_text": [{"text": {"content": description}}]
            },
        },
        # ── Page body ────────────────────────────────────────────────────────
        "children": [
            # Meta info banner
            _callout(f"Status: Draft  |  Last Updated: {today}  |  Category: {category}"),

            # ## Purpose
            _heading2("Purpose"),
            _paragraph(description),

            # ## When to use this process
            _heading2("When to use this process"),
            _paragraph("Describe the trigger conditions or scenarios where this SOP applies."),

            # ## Steps
            _heading2("Steps"),
            _numbered_item("Step 1 — [Action]"),
            _numbered_item("Step 2 — [Action]"),
            _numbered_item("Step 3 — [Action]"),

            # ## Owner
            _heading2("Owner"),
            _paragraph("Name / role responsible for maintaining and executing this process."),

            # ## Notes
            _heading2("Notes"),
            _paragraph("Any additional context, edge cases, or references go here."),
        ],
    }
    return payload


# ── Block builders ────────────────────────────────────────────────────────────

def _heading2(text: str) -> dict:
    return {
        "object": "block",
        "type": "heading_2",
        "heading_2": {"rich_text": [{"type": "text", "text": {"content": text}}]},
    }


def _paragraph(text: str) -> dict:
    return {
        "object": "block",
        "type": "paragraph",
        "paragraph": {"rich_text": [{"type": "text", "text": {"content": text}}]},
    }


def _numbered_item(text: str) -> dict:
    return {
        "object": "block",
        "type": "numbered_list_item",
        "numbered_list_item": {"rich_text": [{"type": "text", "text": {"content": text}}]},
    }


def _callout(text: str) -> dict:
    return {
        "object": "block",
        "type": "callout",
        "callout": {
            "rich_text": [{"type": "text", "text": {"content": text}}],
            "icon": {"emoji": "📋"},
        },
    }


# ── Notion API call ───────────────────────────────────────────────────────────

def create_sop_page(token: str, payload: dict) -> dict:
    """POST the page payload to Notion and return the response JSON."""
    response = requests.post(
        f"{NOTION_API_URL}/pages",
        headers={
            "Authorization": f"Bearer {token}",
            "Notion-Version": NOTION_VERSION,
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("=" * 50)
    print("  Notion SOP Creator — GTM Operations Hub")
    print("=" * 50)

    token = get_auth_token()

    # Collect inputs
    print()
    process_name = input("Process name: ").strip()
    if not process_name:
        print("Error: process name cannot be empty.")
        sys.exit(1)

    print()
    process_description = input("Process description: ").strip()
    if not process_description:
        print("Error: description cannot be empty.")
        sys.exit(1)

    category = prompt_category()

    # Build and send
    print("\nCreating SOP page in Notion...")
    payload = build_page_payload(process_name, category, process_description)

    try:
        result = create_sop_page(token, payload)
    except requests.exceptions.HTTPError as e:
        error_body = e.response.json() if e.response else {}
        print(f"\nError: Notion API returned {e.response.status_code}")
        print(f"  {error_body.get('message', str(e))}")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"\nError: could not reach Notion API — {e}")
        sys.exit(1)

    # Confirmation
    page_url = result.get("url", "URL not available")
    print()
    print("=" * 50)
    print(f"  SOP created successfully!")
    print(f"  Title    : {process_name}")
    print(f"  Category : {category}")
    print(f"  URL      : {page_url}")
    print("=" * 50)


if __name__ == "__main__":
    main()
