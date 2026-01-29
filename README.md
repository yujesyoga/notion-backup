# Notion Backup

Backup Markdown files to Notion pages. Converts MD syntax to Notion blocks and archives previous versions.

## Features

- 📄 Convert Markdown to Notion blocks (headers, lists, code, quotes)
- 📦 Auto-archive previous versions
- 🕐 Timestamp each backup
- 🔄 Idempotent (safe to run repeatedly)

## Installation

```bash
# Clone
git clone https://github.com/yujesyoga/notion-backup.git
cd notion-backup

# Install dependencies
pip install requests

# Setup API key
mkdir -p ~/.config/notion
echo "your-notion-integration-token" > ~/.config/notion/api_key
```

## Notion Setup

1. Go to [Notion Integrations](https://www.notion.so/my-integrations)
2. Create a new integration
3. Copy the "Internal Integration Token"
4. Share your target page with the integration

## Usage

```bash
# Backup single file
python notion-backup.py <parent_page_id> README.md

# Backup multiple files
python notion-backup.py <parent_page_id> *.md

# Using environment variable
NOTION_API_KEY=secret_xxx python notion-backup.py <page_id> notes.md
```

### Finding Page ID

The page ID is in the URL:
```
https://notion.so/My-Page-abc123def456...
                      ^^^^^^^^^^^^^^^^
                      This is the page ID
```

## Supported Markdown

- `# H1`, `## H2`, `### H3` → Headings
- `- item` or `* item` → Bullet lists
- `> quote` → Quote blocks
- ``` code ``` → Code blocks
- `---` → Dividers
- Regular text → Paragraphs

## Output

```
🚀 Backing up 3 file(s) to Notion...

📦 Archived previous version of README.md
✅ README.md backed up successfully
✅ NOTES.md backed up successfully
⚠️ File not found: MISSING.md

✨ Done: 2 OK, 1 errors
```

## Cron Example

```bash
# Daily backup at 3 AM
0 3 * * * cd /path/to/project && python /path/to/notion-backup.py PAGE_ID *.md
```

## License

MIT
