#!/usr/bin/env python3
"""
Notion Backup
Backup Markdown files to Notion pages
"""
import json
import os
import sys
from datetime import datetime
from pathlib import Path
import requests

NOTION_VERSION = "2022-06-28"

def get_api_key():
    """Get Notion API key from env or file"""
    if os.environ.get('NOTION_API_KEY'):
        return os.environ['NOTION_API_KEY']
    key_file = Path.home() / ".config/notion/api_key"
    if key_file.exists():
        return key_file.read_text().strip()
    raise ValueError("No API key. Set NOTION_API_KEY or create ~/.config/notion/api_key")


def notion_request(method, endpoint, data=None):
    """Make a Notion API request"""
    url = f"https://api.notion.com/v1/{endpoint}"
    headers = {
        "Authorization": f"Bearer {get_api_key()}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }
    
    if method == "GET":
        response = requests.get(url, headers=headers)
    elif method == "POST":
        response = requests.post(url, headers=headers, json=data)
    elif method == "PATCH":
        response = requests.patch(url, headers=headers, json=data)
    else:
        raise ValueError(f"Unsupported method: {method}")
    
    return response.json()


def md_to_blocks(content):
    """Convert Markdown content to Notion blocks"""
    blocks = []
    lines = content.split("\n")
    in_code_block = False
    code_content = []
    code_lang = ""
    
    for line in lines:
        if line.startswith("```"):
            if in_code_block:
                blocks.append({
                    "object": "block",
                    "type": "code",
                    "code": {
                        "rich_text": [{"text": {"content": "\n".join(code_content)[:2000]}}],
                        "language": code_lang or "plain text"
                    }
                })
                code_content = []
                in_code_block = False
            else:
                in_code_block = True
                code_lang = line[3:].strip() or "plain text"
            continue
        
        if in_code_block:
            code_content.append(line)
            continue
        
        if not line.strip():
            continue
        
        if line.startswith("# "):
            blocks.append({
                "object": "block",
                "type": "heading_1",
                "heading_1": {"rich_text": [{"text": {"content": line[2:].strip()[:2000]}}]}
            })
        elif line.startswith("## "):
            blocks.append({
                "object": "block",
                "type": "heading_2",
                "heading_2": {"rich_text": [{"text": {"content": line[3:].strip()[:2000]}}]}
            })
        elif line.startswith("### "):
            blocks.append({
                "object": "block",
                "type": "heading_3",
                "heading_3": {"rich_text": [{"text": {"content": line[4:].strip()[:2000]}}]}
            })
        elif line.startswith("- ") or line.startswith("* "):
            blocks.append({
                "object": "block",
                "type": "bulleted_list_item",
                "bulleted_list_item": {"rich_text": [{"text": {"content": line[2:].strip()[:2000]}}]}
            })
        elif line.startswith("> "):
            blocks.append({
                "object": "block",
                "type": "quote",
                "quote": {"rich_text": [{"text": {"content": line[2:].strip()[:2000]}}]}
            })
        elif line.strip() in ["---", "***", "___"]:
            blocks.append({
                "object": "block",
                "type": "divider",
                "divider": {}
            })
        else:
            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {"rich_text": [{"text": {"content": line[:2000]}}]}
            })
    
    return blocks[:98]


def find_existing_page(parent_id, title):
    """Find existing page with same title under parent"""
    result = notion_request("POST", "search", {
        "query": title,
        "filter": {"property": "object", "value": "page"}
    })
    
    parent_normalized = parent_id.replace("-", "")
    for page in result.get("results", []):
        page_parent = page.get("parent", {}).get("page_id", "").replace("-", "")
        if page_parent == parent_normalized:
            page_title = page.get("properties", {}).get("title", {}).get("title", [])
            if page_title and page_title[0].get("plain_text") == title:
                return page["id"]
    return None


def backup_file(file_path, parent_page, archive_existing=True):
    """Backup a Markdown file to Notion"""
    file_path = Path(file_path)
    
    if not file_path.exists():
        print(f"⚠️ File not found: {file_path}")
        return False
    
    file_name = file_path.name
    content = file_path.read_text()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    if archive_existing:
        existing = find_existing_page(parent_page, file_name)
        if existing:
            notion_request("PATCH", f"pages/{existing}", {"archived": True})
            print(f"📦 Archived previous version of {file_name}")
    
    blocks = md_to_blocks(content)
    blocks.append({"object": "block", "type": "divider", "divider": {}})
    blocks.append({
        "object": "block",
        "type": "paragraph",
        "paragraph": {"rich_text": [{"text": {"content": f"🕐 Last updated: {timestamp}"}}]}
    })
    
    result = notion_request("POST", "pages", {
        "parent": {"page_id": parent_page},
        "icon": {"emoji": "📄"},
        "properties": {
            "title": {"title": [{"text": {"content": file_name}}]}
        },
        "children": blocks
    })
    
    if "id" in result:
        print(f"✅ {file_name} backed up successfully")
        return True
    else:
        print(f"❌ Error backing up {file_name}: {result.get('message', 'Unknown error')}")
        return False


def main():
    if len(sys.argv) < 3:
        print("Usage: notion-backup.py <parent_page_id> <file1.md> [file2.md ...]")
        print("")
        print("Environment:")
        print("  NOTION_API_KEY  or  ~/.config/notion/api_key")
        print("")
        print("Example:")
        print("  notion-backup.py abc123-def456 README.md NOTES.md")
        sys.exit(1)
    
    parent_page = sys.argv[1]
    files = sys.argv[2:]
    
    print(f"🚀 Backing up {len(files)} file(s) to Notion...")
    print()
    
    success = 0
    errors = 0
    
    for f in files:
        if backup_file(f, parent_page):
            success += 1
        else:
            errors += 1
    
    print()
    print(f"✨ Done: {success} OK, {errors} errors")
    sys.exit(errors)


if __name__ == "__main__":
    main()
