# Brain

The `brain/` directory is an Obsidian vault — persistent memory across sessions.

- **Read first.** Read brain files relevant to your task before acting. The `inject-brain` hook puts `brain/index.md` in front of you at session start.
- **Write** after mistakes, corrections, or notable codebase learnings. `/reflect` does this in one pass.
- **Structure:** One topic per file. Directories with `[[wikilink]]` indexes — no inlined content.
- **Maintain:** Delete outdated notes and stale artifacts.

## Vibe wiring

- **Skills:** `.vibe/skills/<name>/SKILL.md`. `/reflect`, `/ruminate`, `/meditate`, `/plan`, `/review` are user-invocable; `brain` is model-only.
- **Hooks:** `.vibe/hooks.toml`. `session_start` injects the vault index, `post_tool` rebuilds `brain/index.md` whenever a tool touches `brain/`.
- **Subagents:** `.vibe/agents/` holds the read-only `brain-auditor` and `brain-reviewer` that `/meditate` spawns.
- **Never edit `brain/index.md` by hand.** It is generated from the files on disk; hand edits are reverted on the next tool call that touches the vault.

Project-local config loads only in a trusted folder. If the skills or hooks don't appear, trust this folder in Vibe.
