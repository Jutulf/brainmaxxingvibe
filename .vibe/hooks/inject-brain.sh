#!/bin/sh
# inject-brain.sh — session_start hook
#
# Puts the brain vault index in front of the agent at the start of every
# session, so it knows which knowledge exists before it acts.
#
# Vibe spawns this in the session's working directory and reads one JSON object
# from stdout. `additional_context` is added to the next user message, out of
# the user's sight; anything else on stdout is a hook failure.

set -u

root=$(pwd)
while [ -n "$root" ]; do
    [ -f "$root/brain/index.md" ] && break
    [ "$root" = "/" ] && exit 0
    root=$(dirname "$root")
done

index=$(cat "$root/brain/index.md")

printf 'Brain vault (%s) — read the relevant files before acting:\n\n%s\n' \
    "$root/brain" "$index" |
    python3 -c 'import json, sys; print(json.dumps({"hook_specific_output": {"additional_context": sys.stdin.read()}}))'
