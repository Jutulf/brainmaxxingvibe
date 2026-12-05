#!/usr/bin/env python3
"""Extract user and assistant messages from Vibe session logs.

Usage: extract-conversations.py <output-dir> [options]

Options:
  --sessions-dir DIR    Vibe session log root (default: ~/.vibe/logs/session)
  --project PATH        Only sessions whose working directory is PATH or below it
                        (default: the current directory; "" for every project)
  --include-subagents   Include sessions spawned as subagents (default: skip them)
  --batches N           Number of batch manifests to create (default: 5)
  --from YYYY-MM-DD     Include sessions started on or after this date
  --to YYYY-MM-DD       Include sessions started on or before this date
  --min-size BYTES      Minimum chunk payload in bytes (default: 500)

Date filters are composable:
  --from 2026-02-13 --to 2026-02-13   Exactly Feb 13
  --from 2026-02-13                    Feb 13 onwards
  --to 2026-02-13                      Up to and including Feb 13

A Vibe session lives in <sessions-dir>/unified/<session-id>/ and holds a
meta.json plus chunks/*.json. A chunk is a JSON array of records that come in
two shapes, both of which appear within one session:

  {"message": {"role": "user", "content": [...]}, "turn_id": "...", "turn_index": 0}
  {"role": "user", "content": [...], "turnId": "...", "id": "...", "type": "message"}

Chunks overlap and the same message can appear in both shapes, so messages are
deduplicated by (turn, role, text hash).

Output:
  <output-dir>/000_<session-id>.txt  — extracted messages per session
  <output-dir>/batches/batch_0.txt ... batch_N.txt — file lists for each batch
"""

import argparse
import glob
import hashlib
import json
import os
import sys
from datetime import date, datetime

USER_MAX_CHARS = 3000
ASSISTANT_MAX_CHARS = 800
MIN_MESSAGE_CHARS = 10


def content_texts(content) -> list:
    """Text parts of a message's content, ignoring tool calls and tool results."""
    if isinstance(content, str):
        return [content]
    texts = []
    if isinstance(content, list):
        for part in content:
            if isinstance(part, dict) and part.get("type") == "text":
                text = part.get("text")
                if isinstance(text, str):
                    texts.append(text)
    return texts


def extract_messages(session_dir: str) -> list:
    """User and assistant text of one session, oldest turn first, deduplicated."""
    messages = []
    seen = set()

    for chunk_path in session_chunks(session_dir):
        try:
            with open(chunk_path, encoding="utf-8") as f:
                records = json.load(f)
        except (json.JSONDecodeError, ValueError, OSError):
            continue
        if not isinstance(records, list):
            continue

        for record in records:
            if not isinstance(record, dict):
                continue

            message = record.get("message")
            if not isinstance(message, dict):
                message = record

            role = message.get("role")
            if role not in ("user", "assistant"):
                continue

            turn = record.get("turn_id") or record.get("turnId") or ""

            for text in content_texts(message.get("content")):
                clean = text.strip()
                if len(clean) <= MIN_MESSAGE_CHARS:
                    continue
                # System reminders and injected context are not the user talking.
                if clean.startswith("<system-reminder>"):
                    continue

                digest = hashlib.sha1(f"{turn}\0{role}\0{clean}".encode()).hexdigest()
                if digest in seen:
                    continue
                seen.add(digest)

                limit = USER_MAX_CHARS if role == "user" else ASSISTANT_MAX_CHARS
                label = "USER" if role == "user" else "ASSISTANT"
                messages.append(f"[{label}]: {clean[:limit]}")

    return messages


def session_chunks(session_dir: str) -> list:
    """Chunk payloads of one session, as (path, record) with records flattened."""
    paths = sorted(glob.glob(os.path.join(session_dir, "chunks", "*.json")))
    return paths


def session_meta(session_dir: str) -> dict:
    try:
        with open(os.path.join(session_dir, "meta.json"), encoding="utf-8") as f:
            meta = json.load(f)
        return meta if isinstance(meta, dict) else {}
    except (json.JSONDecodeError, ValueError, OSError):
        return {}


def session_project(meta: dict) -> str:
    environment = meta.get("environment") or {}
    return (
        meta.get("origin_directory")
        or environment.get("working_directory")
        or ""
    )


def session_date(meta: dict, session_dir: str) -> date:
    started = meta.get("start_time")
    if isinstance(started, str):
        try:
            return datetime.fromisoformat(started).date()
        except ValueError:
            pass
    return datetime.fromtimestamp(os.path.getmtime(session_dir)).date()


def under_project(project: str, session_path: str) -> bool:
    """True when a session ran in the project directory or somewhere below it."""
    if not project or not session_path:
        return True
    project = os.path.realpath(os.path.expanduser(project))
    session_path = os.path.realpath(os.path.expanduser(session_path))
    return session_path == project or session_path.startswith(project + os.sep)


def find_sessions(sessions_dir: str) -> list:
    """Every session directory holding a meta.json and a chunks/ directory."""
    candidates = sorted(glob.glob(os.path.join(sessions_dir, "unified", "*")))
    return [
        path
        for path in candidates
        if os.path.isdir(path) and os.path.isdir(os.path.join(path, "chunks"))
    ]


def main():
    parser = argparse.ArgumentParser(
        description="Extract messages from Vibe session log directories."
    )
    parser.add_argument("output_dir", help="Directory to write extracted conversations")
    parser.add_argument(
        "--sessions-dir",
        default=os.path.join(os.path.expanduser("~"), ".vibe", "logs", "session"),
        help="Vibe session log root (default: ~/.vibe/logs/session)",
    )
    parser.add_argument(
        "--project",
        default=os.getcwd(),
        help="Only sessions that ran in this directory or below it "
        "(default: the current directory; pass an empty string for every project)",
    )
    parser.add_argument(
        "--include-subagents",
        action="store_true",
        help="Include sessions spawned as subagents (default: skip them)",
    )
    parser.add_argument("--batches", type=int, default=5, help="Number of batch manifests (default: 5)")
    parser.add_argument("--from", dest="from_date", type=date.fromisoformat,
                        help="Include sessions started on or after this date (YYYY-MM-DD)")
    parser.add_argument("--to", dest="to_date", type=date.fromisoformat,
                        help="Include sessions started on or before this date (YYYY-MM-DD)")
    parser.add_argument("--min-size", type=int, default=500,
                        help="Minimum chunk payload in bytes (default: 500)")

    args = parser.parse_args()

    if not os.path.isdir(args.sessions_dir):
        print(f"No session log directory at {args.sessions_dir}", file=sys.stderr)
        return 1

    sessions = []
    for session_dir in find_sessions(args.sessions_dir):
        meta = session_meta(session_dir)
        if meta.get("parent_session_id") and not args.include_subagents:
            continue
        if not under_project(args.project, session_project(meta)):
            continue

        chunks = session_chunks(session_dir)
        if sum(os.path.getsize(p) for p in chunks) < args.min_size:
            continue

        started = session_date(meta, session_dir)
        if args.from_date and started < args.from_date:
            continue
        if args.to_date and started > args.to_date:
            continue

        sessions.append((started, session_dir, meta))

    # Newest first, like the session list a user scrolls.
    sessions.sort(key=lambda item: (item[0], os.path.getmtime(item[1])), reverse=True)

    date_desc = ""
    if args.from_date and args.to_date:
        date_desc = f" (from {args.from_date} to {args.to_date})"
    elif args.from_date:
        date_desc = f" (from {args.from_date})"
    elif args.to_date:
        date_desc = f" (to {args.to_date})"

    project_desc = f" for {os.path.realpath(args.project)}" if args.project else ""
    print(f"Found {len(sessions)} sessions{project_desc}{date_desc}", file=sys.stderr)

    os.makedirs(args.output_dir, exist_ok=True)

    extracted = []
    for index, (started, session_dir, meta) in enumerate(sessions):
        messages = extract_messages(session_dir)
        if not messages:
            continue

        session_id = meta.get("session_id") or os.path.basename(session_dir)
        out_path = os.path.join(args.output_dir, f"{index:03d}_{session_id}.txt")

        title = meta.get("title") or "(untitled)"
        model = (meta.get("config") or {}).get("model_name") or ""
        header = [f"=== Session {session_id} ===", f"Date: {started}", f"Title: {title}"]
        if model:
            header.append(f"Model: {model}")
        header.append("")

        with open(out_path, "w", encoding="utf-8") as out:
            out.write("\n".join(header) + "\n")
            out.write("\n\n".join(messages) + "\n")
        extracted.append(out_path)

    print(f"Extracted {len(extracted)} sessions with content", file=sys.stderr)

    batches = max(1, args.batches)
    batch_dir = os.path.join(args.output_dir, "batches")
    os.makedirs(batch_dir, exist_ok=True)
    batch_size = max(1, (len(extracted) + batches - 1) // batches)

    for b in range(batches):
        batch_files = extracted[b * batch_size : (b + 1) * batch_size]
        if not batch_files:
            continue
        manifest = os.path.join(batch_dir, f"batch_{b}.txt")
        with open(manifest, "w", encoding="utf-8") as mf:
            mf.write("\n".join(batch_files) + "\n")
        print(f"Batch {b}: {len(batch_files)} sessions", file=sys.stderr)

    # The output directory is the script's one piece of stdout.
    print(args.output_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
