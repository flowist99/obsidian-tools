---
name: obsidian-tools
description: Operate Obsidian vaults via URI scheme commands and local Markdown file operations. Use when the user asks to open, create, search, read, or edit Obsidian notes; list or grep vault contents; extract wikilinks, backlinks, tags, or frontmatter; navigate daily notes; or perform any filesystem-level operation on an Obsidian vault. Works with Obsidian's built-in obsidian:// URI protocol and direct .md file read operations.
---

# Obsidian Tools

Control Obsidian vaults through two complementary paths:

1. **`obsidian://` URI scheme** — open notes, create notes, trigger searches, navigate daily notes
2. **Local Markdown file operations** — full-text search, list files, extract links/backlinks/tags/frontmatter, read content

The bundled `scripts/obsidian_cli.py` wraps both into a unified CLI. Read operations work inside Codex sandbox; URI write operations (`new`, `uri-new`, `search`, `daily`) require escalation.

## Quick start

### 1. Configure the vault (once per vault)

```bash
python3 scripts/obsidian_cli.py config \
  --vault-path "/path/to/vault/root" \
  --vault-name "vault_name"
```

Vault path is the local directory containing `.md` files. Vault name is the Obsidian vault name used in URI commands.

If you skip config, `obsidian_cli.py` auto-discovers vaults from `~/Documents/obsidian_*` and `~/Library/Application Support/obsidian/obsidian.json`.

### 2. Run commands

All commands output JSON for programmatic use.

**Read operations (sandbox-safe, no escalation):**

| Command | What it does |
|---|---|
| `list [--pattern "*.md"] [--exclude-dir templates]` | List all notes |
| `grep "search term" [--context 2]` | Full-text search across vault |
| `read "path/to/note.md" [--json]` | Read a note's content |
| `links "path/to/note.md"` | Extract outgoing [[wikilinks]] and ![[embeds]] |
| `backlinks "path/to/note.md"` | Find all notes linking to this one |
| `tags [--tag "#tag"] [--limit 50]` | List all tags or filter by tag |
| `frontmatter "path/to/note.md"` | Extract YAML frontmatter |

**Write/search/nav operations (require `require_escalated`):**

| Command | What it does |
|---|---|
| `open "note.md" [--heading "..."] [--block "..."]` | Open a note in Obsidian |
| `new "Note Name" --content "..." [--append]` | Create or append to a note via URI |
| `uri-new "Note Name"` (reads content from stdin) | Create/append via URI with piped content |
| `search "query"` | Trigger Obsidian search UI |
| `daily` | Open or create today's daily note |

### 3. Piping content for sandbox-safe creation

When direct file writes are blocked by sandbox, pipe content through `uri-new`:

```bash
echo "# My Note\n\nContent here." | python3 scripts/obsidian_cli.py uri-new "my-note"
```

Or append to an existing note:

```bash
echo "New section content" | python3 scripts/obsidian_cli.py uri-new "my-note" --append
```

Always request escalation (`require_escalated`) with a `prefix_rule` of `["open"]` or `["python3", "scripts/obsidian_cli.py"]` for these operations.

## Working with Obsidian-specific syntax

When reading or writing notes, respect these Obsidian conventions:

- **Wikilinks**: `[[target]]` or `[[target|alias]]` or `[[target#heading]]`
- **Embeds**: `![[filename]]` for embedded notes/images
- **Frontmatter**: YAML between `---` delimiters at file start
- **Tags**: `#tag` or `#nested/tag` inline or in frontmatter
- **Callouts**: `> [!note]` / `> [!warning]` / `> [!info]` blockquotes
- **Dataview**: Inline `field:: value` and `TABLE ... FROM ...` blocks

## Typical workflows

### "Search my vault for everything about X"
```bash
python3 scripts/obsidian_cli.py grep "X" --context 2
```

### "What notes link to this one?"
```bash
python3 scripts/obsidian_cli.py backlinks "some-note.md"
```

### "List all notes tagged #project"
```bash
python3 scripts/obsidian_cli.py tags --tag "#project"
```

### "Create a daily note entry"
```bash
python3 scripts/obsidian_cli.py daily
```

### "Open today's daily note and append to it"
First open with `daily`, then append via stdin:
```bash
echo "- [ ] Review superforecasting notes" | python3 scripts/obsidian_cli.py uri-new "2026-06-13" --append
```

### "Batch-create multiple notes from a template"
Pipe content for each note through `uri-new` in a loop, requesting escalation once.
