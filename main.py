#!/usr/bin/env python3
"""
jot.py - A dead-simple note-taking CLI with tags and search.

Usage:
    python jot.py add "Deploy fix for auth bug" -t work urgent
    python jot.py add "Try the ramen place on 5th" -t food
    python jot.py list
    python jot.py list -t work
    python jot.py search "auth"
    python jot.py delete 3
    python jot.py tags
    python jot.py export
"""

import argparse
import csv
import json
import sys
from datetime import datetime
from io import StringIO
from pathlib import Path

NOTES_FILE = Path(__file__).parent / "jot_notes.json"


def load() -> list[dict]:
    if NOTES_FILE.exists():
        return json.loads(NOTES_FILE.read_text())
    return []


def save(notes: list[dict]) -> None:
    NOTES_FILE.write_text(json.dumps(notes, indent=2))


def next_id(notes: list[dict]) -> int:
    return max((n["id"] for n in notes), default=0) + 1


def timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def truncate(text: str, width: int) -> str:
    return text if len(text) <= width else text[: width - 1] + "…"


def print_notes(notes: list[dict]) -> None:
    if not notes:
        print("  (none)")
        return

    id_w, time_w, tag_w = 4, 16, 20
    note_w = max(60 - tag_w, 30)

    print(f"  {'ID':>{id_w}}  {'DATE':<{time_w}}  {'NOTE':<{note_w}}  TAGS")
    print(f"  {'─' * id_w}  {'─' * time_w}  {'─' * note_w}  {'─' * tag_w}")

    for n in notes:
        tags = ", ".join(n.get("tags", []))
        print(f"  {n['id']:>{id_w}}  {n['created']:<{time_w}}  {truncate(n['text'], note_w):<{note_w}}  {tags}")


def cmd_add(args) -> None:
    notes = load()
    note = {
        "id": next_id(notes),
        "text": args.text,
        "tags": [t.lower() for t in args.tags] if args.tags else [],
        "created": timestamp(),
    }
    notes.append(note)
    save(notes)
    tags_str = f" [{', '.join(note['tags'])}]" if note["tags"] else ""
    print(f"  ✏️  Added #{note['id']}: {note['text']}{tags_str}")


def cmd_list(args) -> None:
    notes = load()
    if args.tags:
        filter_tags = {t.lower() for t in args.tags}
        notes = [n for n in notes if filter_tags & set(n.get("tags", []))]
        print(f"\n  Notes tagged: {', '.join(args.tags)}\n")
    else:
        print(f"\n  All notes ({len(notes)})\n")
    print_notes(notes)
    print()


def cmd_search(args) -> None:
    query = args.query.lower()
    notes = load()
    matches = [n for n in notes if query in n["text"].lower()]
    print(f"\n  Search: \"{args.query}\" ({len(matches)} match{'es' if len(matches) != 1 else ''})\n")
    print_notes(matches)
    print()


def cmd_delete(args) -> None:
    notes = load()
    target = next((n for n in notes if n["id"] == args.id), None)
    if not target:
        print(f"  Note #{args.id} not found.")
        return
    notes = [n for n in notes if n["id"] != args.id]
    save(notes)
    print(f"  🗑️  Deleted #{args.id}: {target['text']}")


def cmd_tags(_args) -> None:
    notes = load()
    tag_counts: dict[str, int] = {}
    for n in notes:
        for t in n.get("tags", []):
            tag_counts[t] = tag_counts.get(t, 0) + 1

    if not tag_counts:
        print("  No tags yet.")
        return

    print(f"\n  Tags:\n")
    for tag, count in sorted(tag_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"    #{tag:<16} {count} note{'s' if count != 1 else ''}")
    print()


def cmd_export(_args) -> None:
    notes = load()
    if not notes:
        print("  Nothing to export.")
        return

    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "date", "note", "tags"])
    for n in notes:
        writer.writerow([n["id"], n["created"], n["text"], "; ".join(n.get("tags", []))])

    output = Path(__file__).parent / "jot_export.csv"
    output.write_text(buf.getvalue())
    print(f"  📁 Exported {len(notes)} notes to {output.name}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Quick notes with tags and search.")
    sub = parser.add_subparsers(dest="command")

    p_add = sub.add_parser("add", help="Add a note")
    p_add.add_argument("text", help="Note text")
    p_add.add_argument("-t", "--tags", nargs="+", help="Tags for the note")

    p_list = sub.add_parser("list", help="List notes")
    p_list.add_argument("-t", "--tags", nargs="+", help="Filter by tags")

    p_search = sub.add_parser("search", help="Search notes")
    p_search.add_argument("query", help="Search term")

    p_del = sub.add_parser("delete", help="Delete a note")
    p_del.add_argument("id", type=int, help="Note ID to delete")

    sub.add_parser("tags", help="Show all tags")
    sub.add_parser("export", help="Export notes to CSV")

    args = parser.parse_args()

    commands = {
        "add": cmd_add,
        "list": cmd_list,
        "search": cmd_search,
        "delete": cmd_delete,
        "tags": cmd_tags,
        "export": cmd_export,
    }

    if args.command in commands:
        commands[args.command](args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
