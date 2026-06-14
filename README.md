# Obsidian Tools — Codex Skill

Control Obsidian vaults from Codex: search notes, extract wikilinks/backlinks/tags/frontmatter, create and open notes, navigate daily notes.

Two complementary paths under one CLI:
- **`obsidian://` URI scheme** — open, create, search, daily notes
- **Local `.md` file operations** — grep, list, read, links, backlinks, tags, frontmatter

## Install

In Codex, ask:

> Install the obsidian-tools skill from `YOUR_GITHUB_USERNAME/obsidian-tools`

Or use the skill-installer CLI directly:

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo YOUR_GITHUB_USERNAME/obsidian-tools \
  --path .
```

## Configure

```bash
python3 scripts/obsidian_cli.py config \
  --vault-path "/path/to/vault/root" \
  --vault-name "vault_name"
```

Auto-discovery falls back to `~/Documents/obsidian_*` and Obsidian's `obsidian.json`.

## Usage

### Read operations (sandbox-safe)

| Command | What it does |
|---|---|
| `list [--pattern "*.md"]` | List all notes |
| `grep "search term" [--context 2]` | Full-text search |
| `read "note.md" [--json]` | Read a note |
| `links "note.md"` | Extract `[[wikilinks]]` and `![[embeds]]` |
| `backlinks "note.md"` | Find all notes linking to this one |
| `tags [--tag "#tag"]` | List or filter tags |
| `frontmatter "note.md"` | Extract YAML frontmatter |

### Write / navigation (require escalation)

| Command | What it does |
|---|---|
| `open "note.md" [--heading "..."]` | Open in Obsidian |
| `new "Name" --content "..."` | Create a note |
| `uri-new "Name"` (stdin) | Create via URI with piped content |
| `search "query"` | Trigger Obsidian search UI |
| `daily` | Open today's daily note |

## License

MIT
