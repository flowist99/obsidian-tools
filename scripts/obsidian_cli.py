#!/usr/bin/env python3
"""Obsidian CLI bridge for Codex — URI scheme + filesystem operations.

Read operations (sandbox-safe): list, grep, read, links, backlinks, tags, frontmatter
Write/nav operations (require escalation): open, new, uri-new, search, daily
"""

import argparse, json, os, re, subprocess, sys, urllib.parse
from collections import Counter
from datetime import datetime
from pathlib import Path

CONFIG_FILE = Path.home() / "Documents" / "Codex" / "obsidian_cli_config.json"


def load_config():
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            return json.load(f)
    config = auto_discover()
    if config:
        save_config(config)
        return config
    return {"vault_path": None, "vault_name": None, "daily_format": "YYYY-MM-DD"}


def save_config(config):
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def auto_discover():
    docs = Path.home() / "Documents"
    if docs.exists():
        for d in docs.iterdir():
            if "obsidian" in d.name.lower() and d.is_dir():
                inner = d / d.name
                if inner.is_dir() and list(inner.glob("*.md")):
                    return {"vault_path": str(inner), "vault_name": d.name}
    obsidian_json = Path.home() / "Library/Application Support/obsidian/obsidian.json"
    if obsidian_json.exists():
        try:
            with open(obsidian_json) as f:
                data = json.load(f)
            for vid, vdata in data.get("vaults", {}).items():
                p = Path(vdata.get("path", ""))
                if p.exists():
                    return {"vault_path": str(p), "vault_name": p.name}
        except Exception:
            pass
    return None


def obsidian_uri(action, vault_name, **params):
    uri = f"obsidian://{action}?vault={vault_name}"
    for k, v in params.items():
        if v is not None:
            uri += f"&{k}={v}"
    subprocess.run(["open", uri], check=False)


def _vp(args, config):
    if args.vault_path:
        return Path(args.vault_path)
    p = config.get("vault_path")
    if p:
        return Path(p)
    print(json.dumps({"error": "No vault path configured"}))
    sys.exit(1)


def cmd_open(args, config):
    v = args.vault or config.get("vault_name", "")
    p = {"file": args.file}
    if args.heading: p["heading"] = args.heading
    if args.block: p["block"] = args.block
    obsidian_uri("open", v, **p)
    print(json.dumps({"status": "ok", "action": "open", "file": args.file}))


def cmd_new(args, config):
    v = args.vault or config.get("vault_name", "")
    p = {"name": args.name}
    if args.content: p["content"] = args.content
    if args.file: p["file"] = args.file
    if args.append: p["append"] = "true"
    obsidian_uri("new", v, **p)
    print(json.dumps({"status": "ok", "action": "new", "name": args.name}))


def cmd_search(args, config):
    v = args.vault or config.get("vault_name", "")
    obsidian_uri("search", v, query=args.query)
    print(json.dumps({"status": "ok", "action": "search", "query": args.query}))


def cmd_daily(args, config):
    fmt = config.get("daily_format", "YYYY-MM-DD")
    fmt_map = {"YYYY-MM-DD": "%Y-%m-%d", "YYYY/MM/DD": "%Y/%m/%d",
               "DD-MM-YYYY": "%d-%m-%Y", "YYYY.MM.DD": "%Y.%m.%d"}
    fname = datetime.now().strftime(fmt_map.get(fmt, "%Y-%m-%d"))
    v = args.vault or config.get("vault_name", "")
    obsidian_uri("open", v, file=fname)
    print(json.dumps({"status": "ok", "action": "daily", "file": fname}))


def cmd_list(args, config):
    vp = _vp(args, config)
    results = []
    for f in sorted(vp.rglob(args.pattern or "*.md")):
        rel = str(f.relative_to(vp))
        if args.exclude_dir:
            skip = any(f"_{d}/" in rel for d in args.exclude_dir.split(","))
            if skip: continue
        if args.exclude and args.exclude in rel: continue
        s = f.stat()
        results.append({"path": rel, "size": s.st_size, "mtime": s.st_mtime})
    print(json.dumps(results, indent=2))


def cmd_grep(args, config):
    vp = _vp(args, config)
    results = []
    for f in vp.rglob("*.md"):
        try:
            text = f.read_text(encoding="utf-8")
        except Exception:
            continue
        if args.query.lower() in text.lower():
            rel = str(f.relative_to(vp))
            lines = text.split("\n")
            matches = []
            for i, line in enumerate(lines):
                if args.query.lower() in line.lower():
                    ctx_start = max(0, i - args.context)
                    ctx_end = min(len(lines), i + args.context + 1)
                    matches.append({
                        "line": i + 1,
                        "text": lines[i].strip(),
                        "context": "\n".join(lines[ctx_start:ctx_end]).strip()
                    })
            results.append({"file": rel, "matches": matches[:20]})
    print(json.dumps(results, indent=2))


def cmd_read(args, config):
    vp = _vp(args, config)
    fpath = vp / args.file
    if not fpath.exists():
        print(json.dumps({"error": f"File not found: {args.file}"}))
        sys.exit(1)
    text = fpath.read_text(encoding="utf-8")
    if args.json:
        print(json.dumps({"file": args.file, "content": text}))
    else:
        print(text)


def cmd_write(args, config):
    vp = _vp(args, config)
    fpath = vp / args.file
    fpath.parent.mkdir(parents=True, exist_ok=True)
    content = sys.stdin.read() if args.stdin else args.content
    fpath.write_text(content, encoding="utf-8")
    print(json.dumps({"status": "ok", "action": "write", "file": args.file}))


def cmd_append(args, config):
    vp = _vp(args, config)
    fpath = vp / args.file
    content = sys.stdin.read() if args.stdin else args.content
    with open(fpath, "a", encoding="utf-8") as f:
        f.write(content)
    print(json.dumps({"status": "ok", "action": "append", "file": args.file}))


def cmd_links(args, config):
    vp = _vp(args, config)
    fpath = vp / args.file
    if not fpath.exists():
        print(json.dumps({"error": f"File not found: {args.file}"})); sys.exit(1)
    text = fpath.read_text(encoding="utf-8")
    wikilinks = re.findall(r'\[\[([^\]|#]+)(?:[|#][^\]]+)?\]\]', text)
    embeds = re.findall(r'!\[\[([^\]]+)\]\]', text)
    print(json.dumps({
        "file": args.file,
        "outgoing_links": [{"target": l, "count": c} for l, c in Counter(wikilinks).most_common()],
        "embeds": [{"target": e, "count": c} for e, c in Counter(embeds).most_common()]
    }, indent=2))


def cmd_backlinks(args, config):
    vp = _vp(args, config)
    target = os.path.splitext(args.file)[0]
    results = []
    for f in vp.rglob("*.md"):
        if f.name == args.file: continue
        try: text = f.read_text(encoding="utf-8")
        except Exception: continue
        if re.search(rf'\[\[{re.escape(target)}(?:\]\]|[|#])', text):
            results.append(str(f.relative_to(vp)))
    print(json.dumps({"target": args.file, "backlinks": results}, indent=2))


def cmd_tags(args, config):
    vp = _vp(args, config)
    tag_re = re.compile(r'(?:^|\s)(#[a-zA-Z0-9_\-\u4e00-\u9fff/]+)')
    all_tags, file_tags = Counter(), {}
    for f in vp.rglob("*.md"):
        try: text = f.read_text(encoding="utf-8")
        except Exception: continue
        tags = tag_re.findall(text)
        if tags:
            rel = str(f.relative_to(vp))
            file_tags[rel] = list(set(tags))
            all_tags.update(tags)
    if args.tag:
        tag = args.tag if args.tag.startswith("#") else f"#{args.tag}"
        matching = [f for f, tags in file_tags.items() if tag in tags]
        print(json.dumps({"tag": tag, "files": matching}, indent=2))
    else:
        print(json.dumps({
            "total_tags": len(all_tags),
            "top_tags": all_tags.most_common(args.limit or 50),
            "file_count": len(file_tags)
        }, indent=2))


def cmd_frontmatter(args, config):
    vp = _vp(args, config)
    fpath = vp / args.file
    if not fpath.exists():
        print(json.dumps({"error": f"File not found: {args.file}"})); sys.exit(1)
    text = fpath.read_text(encoding="utf-8")
    m = re.match(r'^---\s*\n(.*?)\n---', text, re.DOTALL)
    if m:
        try:
            import yaml
            fm = yaml.safe_load(m.group(1))
            print(json.dumps({"file": args.file, "frontmatter": fm}, indent=2))
        except Exception:
            print(json.dumps({"file": args.file, "frontmatter_raw": m.group(1)}))
    else:
        print(json.dumps({"file": args.file, "frontmatter": None}))


def cmd_config(args, config):
    if args.vault_path: config["vault_path"] = args.vault_path
    if args.vault_name: config["vault_name"] = args.vault_name
    if args.daily_format: config["daily_format"] = args.daily_format
    save_config(config)
    print(json.dumps({"status": "ok", "config": config}, indent=2))


def cmd_uri_new(args, config):
    """Create/append via obsidian://new URI, reading content from stdin."""
    content = sys.stdin.read()
    vault = args.vault or config.get("vault_name", "")
    params = {"name": args.name, "content": content}
    if args.file: params["file"] = args.file
    if args.append: params["append"] = "true"
    obsidian_uri("new", vault, **params)
    print(json.dumps({"status": "ok", "action": "uri-new", "name": args.name}))


def main():
    parser = argparse.ArgumentParser(description="Obsidian CLI bridge for Codex")
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("open", help="Open a note"); p.add_argument("file"); p.add_argument("--heading"); p.add_argument("--block"); p.add_argument("--vault")
    p = sub.add_parser("new", help="Create a note"); p.add_argument("name"); p.add_argument("--content"); p.add_argument("--file"); p.add_argument("--append", action="store_true"); p.add_argument("--vault")
    p = sub.add_parser("search", help="Search in Obsidian"); p.add_argument("query"); p.add_argument("--vault")
    p = sub.add_parser("daily", help="Open daily note"); p.add_argument("--vault")
    p = sub.add_parser("list", help="List notes"); p.add_argument("--pattern", default="*.md"); p.add_argument("--exclude-dir"); p.add_argument("--exclude"); p.add_argument("--vault-path")
    p = sub.add_parser("grep", help="Full-text search"); p.add_argument("query"); p.add_argument("--context", type=int, default=1); p.add_argument("--vault-path")
    p = sub.add_parser("read", help="Read a note"); p.add_argument("file"); p.add_argument("--json", action="store_true"); p.add_argument("--vault-path")
    p = sub.add_parser("write", help="Write a note"); p.add_argument("file"); p.add_argument("--content"); p.add_argument("--stdin", action="store_true"); p.add_argument("--vault-path")
    p = sub.add_parser("append", help="Append to a note"); p.add_argument("file"); p.add_argument("--content"); p.add_argument("--stdin", action="store_true"); p.add_argument("--vault-path")
    p = sub.add_parser("links", help="Extract wikilinks"); p.add_argument("file"); p.add_argument("--vault-path")
    p = sub.add_parser("backlinks", help="Find backlinks"); p.add_argument("file"); p.add_argument("--vault-path")
    p = sub.add_parser("tags", help="List/filter tags"); p.add_argument("--tag"); p.add_argument("--limit", type=int, default=50); p.add_argument("--vault-path")
    p = sub.add_parser("frontmatter", help="Read frontmatter"); p.add_argument("file"); p.add_argument("--vault-path")
    p = sub.add_parser("config", help="Configure vault"); p.add_argument("--vault-path"); p.add_argument("--vault-name"); p.add_argument("--daily-format")
    p = sub.add_parser("uri-new", help="Create via URI (stdin)"); p.add_argument("name"); p.add_argument("--file"); p.add_argument("--append", action="store_true"); p.add_argument("--vault")

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    config = load_config()
    func_name = f"cmd_{args.command.replace('-', '_')}"
    globals()[func_name](args, config)


if __name__ == "__main__":
    main()
