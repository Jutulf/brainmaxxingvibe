---
name: ruminate
description: >-
  Mine past Vibe sessions for uncaptured patterns, corrections, and knowledge.
  Cross-references with existing brain content. Triggers: "ruminate", "mine my history".
user-invocable: true
---

# Ruminate

Mine session history for brain-worthy knowledge that was never captured. Complements `reflect` (current session) and `meditate` (brain vault audit) by looking at the full archive of past sessions.

## Process

### 1. Read the brain

Build a brain snapshot so the analysis agents can read the whole vault as one file:

```bash
sh .vibe/skills/meditate/scripts/snapshot.sh brain/ /tmp/brain-snapshot-ruminate.md
```

Pass the snapshot path to each agent. Do not load the full brain into this context.

### 2. Locate sessions

Vibe writes one directory per session under `~/.vibe/logs/session/unified/<session-id>/`, holding `meta.json` (title, start time, working directory, model) and `chunks/*.json` (the transcript). There is no per-project directory: sessions are filtered by the working directory recorded in their metadata.

### 3. Extract conversations

```bash
python3 .vibe/skills/ruminate/scripts/extract-conversations.py /tmp/ruminate --batches N
```

By default it keeps only sessions that ran in the current project, skips subagent sessions, and splits the result into `N` batch manifests. Useful flags:

- `--project PATH` — mine another project's sessions
- `--project ""` — mine every project
- `--from YYYY-MM-DD` / `--to YYYY-MM-DD` — bound the date range
- `--include-subagents` — include sessions Vibe spawned as subagents

Choose N based on the number of sessions found: ~1 batch per 20 sessions, minimum 2, maximum 10. The script prints the session count and the output directory.

### 4. Spawn analysis team

Spawn one subagent per batch with `agents.spawn`, giving each a generic child (no `config_name`) with instructions written for the job, and run them in parallel. Then `wait` for them; do not poll.

Each child's instructions should include:

- The batch manifest path (`/tmp/ruminate/batches/batch_N.txt`) and that it lists conversation files to read
- The output path (`/tmp/ruminate/findings_N.md`)
- The brain snapshot path, so it can skip knowledge already captured
- Instructions to extract from each conversation:
  - **User corrections**: times the user corrected the assistant's approach, code, or understanding
  - **Recurring preferences**: things the user explicitly asked for or pushed back on repeatedly
  - **Technical learnings**: codebase-specific knowledge, gotchas, patterns discovered
  - **Workflow patterns**: how the user prefers to work
  - **Frustrations**: friction points, wasted effort, things that went wrong
  - **Skills wished for**: capabilities the user expressed wanting
  - **Tool friction**: places where Vibe's own tools, hooks or skills got in the way

Each child writes structured findings to its output file and reports back a one-line count. They are read-only; this orchestrator applies changes.

### 5. Synthesize

After all children report, read the findings files. Cross-reference with existing brain content. Deduplicate across batches.

**Filter by frequency and impact.** Most findings won't be worth adding. Apply these filters before presenting:

- **Frequency**: Did this come up in multiple sessions, or was the user correcting the same mistake repeatedly? One-off corrections are usually not worth a brain entry — the brain should capture *patterns*, not incidents.
- **Factual accuracy**: Is something in the brain now wrong? These are always worth fixing regardless of frequency.
- **Impact**: Would failing to capture this cause repeated wasted effort in future sessions?

**Discard aggressively.** It's better to present 3 high-signal findings than 9 that include noise.

### 6. Present and apply

Present findings to the user in a table with columns: finding, frequency/evidence, and proposed action. Be honest about which findings are one-offs vs. recurring patterns — let the user decide what's worth adding.

**Route skill-specific learnings.** Check if any findings are about how a specific skill should work — its process, prompts, edge cases, or troubleshooting. Update the skill's SKILL.md directly. Read the skill first to avoid duplicating or contradicting existing content.

**Route standing instructions.** A finding that is a rule to follow (not knowledge to recall) belongs in `AGENTS.md`, which Vibe loads every session.

Apply only the changes the user approves. Follow brain writing conventions:

- One topic per file, organized in directories
- Use `[[wikilinks]]` to connect related notes
- Do not edit `brain/index.md` — the `index-brain` hook rebuilds it from disk
- Default to updating existing notes over creating new ones

### 7. Clean up

Remove the temporary extraction directory and the snapshot:

```bash
rm -rf /tmp/ruminate /tmp/brain-snapshot-ruminate.md
```

## Guidelines

- **Filter aggressively.** Most sessions will have low signal — automated tasks, trivial exchanges, already-captured knowledge. Only surface what's genuinely new and impactful.
- **Prefer reduction.** If a finding is a special case of an existing brain principle, update the existing note rather than creating a new one.
- **Quote the user.** When a finding stems from a direct user correction, include the user's words — they carry the most signal about what matters.
- **Respect the archive.** Session logs are the user's own history: read them, never modify or delete them.
