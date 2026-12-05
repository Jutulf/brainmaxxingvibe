# Brainmaxxing (Vibe)

![brainmaxxing](brainmaxxing.png)

Stupid simple persistent memory for [Mistral Vibe](https://docs.mistral.ai/vibe/code/overview). A markdown vault that your agent reads at session start and writes to when it learns something. It's also an [Obsidian](https://obsidian.md) vault, so you can browse your agent's memory yourself.

Comes with 16 engineering principles as starter content and six skills. Four form a learning loop: `reflect` after sessions, `ruminate` over past sessions, `meditate` to audit and prune. Two support structured work: `plan` for breaking down tasks into phased plans, `review` for principle-grounded code and plan review. Two hooks handle the plumbing: injecting the brain index at startup and rebuilding it when files change.

This is a port of [poteto/brainmaxxing](https://github.com/poteto/brainmaxxing), rewritten from Claude Code to Vibe. Everything Claude-specific — `.claude/settings.json`, `CLAUDE.md`, the `Task`/`TeamCreate` subagent plumbing, `AskUserQuestion`, the `~/.claude/projects` transcript miner — is gone, replaced by the Vibe equivalents listed in [What changed](#what-changed).

```mermaid
graph LR
    A[talk to vibe] --> B["/reflect"]
    B --> C["brain/"]
    C --> D["/meditate"]
    D --> E[your skills get better]
    D --> F[your principles evolve]
    F --> C
    F --> E
    G["/ruminate"] --> C
    G -. mines .-> H[Vibe session logs]
    C -. principles .-> I["/plan"]
    I -. plans .-> C
    C -. principles .-> J["/review"]
    J --> K[accept or revise]
```

## Usage

**`/reflect`**: Run this at the end of a session, or after Vibe makes a mistake and you correct it. It scans the conversation for things worth remembering and writes them to the brain. Most of your brain content will come from this.

**`/meditate`**: Run this after your brain has accumulated some content. It reviews your skills against what's in the brain, finds contradictions, and suggests improvements to them. Also prunes stale notes and surfaces unstated principles hiding across multiple entries.

**`/ruminate`**: Run this occasionally (weekly, monthly, whenever). It digs through your past Vibe sessions looking for patterns that `/reflect` missed. Corrections you gave, preferences you repeated, knowledge that never got captured. Good for bootstrapping a brain from an existing session history.

**`/plan`**: Run this when you have a medium-to-large task that spans multiple files or has unclear scope. It breaks the work into small, phased plans grounded in your principles and writes them to `brain/plans/`. Planning only — it won't implement anything.

**`/review`**: Run this on code changes or plans. It walks through architecture, code quality, tests, and performance, numbering each issue with severity and tradeoff options. Checks principle compliance and scope discipline.

You don't need to use all of these. `/reflect` alone gets you most of the value.

The `brain` skill is model-only: it holds the vault's writing conventions and loads itself when Vibe needs them.

## Installation

Tell Vibe:

> Install brainmaxxing from https://github.com/Jutulf/brainmaxxingvibe into this project.

It needs to:

1. Copy `brain/` into the project root (the starter vault)
2. Copy `.vibe/skills/` (brain, reflect, ruminate, meditate, plan, review)
3. Copy `.vibe/hooks.toml` and `.vibe/hooks/` (the hook config and its two scripts)
4. Copy `.vibe/agents/` (the `brain-auditor` and `brain-reviewer` subagents `/meditate` spawns)
5. Append the brain instructions from `AGENTS.md` into the project's `AGENTS.md`

Then trust the project folder in Vibe: project-local `.vibe/` config — skills, hooks and agents — loads only from a trusted folder.

**Requirements:** `python3` on `PATH`. The `inject-brain` hook emits its result as JSON with it, and `/ruminate` uses it to parse session logs.

## What changed

| Claude Code | Vibe |
|---|---|
| `.claude/settings.json` hooks | `.vibe/hooks.toml` |
| `SessionStart` / `PostToolUse` events | `session_start` / `post_tool` hooks |
| `$CLAUDE_PROJECT_DIR` | hook `cwd`, plus a walk up to the vault root |
| plain-text hook stdout | JSON `hook_specific_output.additional_context` |
| `CLAUDE.md` | `AGENTS.md` |
| `.agents/skills/` | `.vibe/skills/`, with `user-invocable: true` for the slash commands |
| `subagent_type: general-purpose` / `Explore` | `.vibe/agents/*.toml` and `agents.spawn` |
| `TeamCreate` with `model: opus` | one `agents.spawn` child per batch, all on the session's model |
| `AskUserQuestion` | `ask_user_question` |
| `TaskCreate` / `TaskUpdate` | the `todo` tool |
| `find-skills` | installed-skill listing, then Vibe's `skill-creator` |
| `~/.claude/projects/*/*.jsonl` | `~/.vibe/logs/session/unified/<id>/` |
| auto-memory directory | nested `AGENTS.md` files |

Three fixes came along with the port:

- **The index hook no longer deletes `[[plans/index]]`.** The original skipped every file named `index.md`, which silently dropped the plans entrypoint on its first run. Only the root index is excluded now.
- **The index hook runs on macOS.** It used GNU `sed`'s `\U` to capitalize section headers, which BSD `sed` doesn't support. Capitalization is now portable.
- **`references/agents.md` is now `references/report-template.md`.** Vibe discovers `AGENTS.md` case-insensitively, so the old filename was being injected into context as project instructions.

## Layout

```
brain/                      Obsidian vault
├── index.md                generated — do not edit by hand
├── principles.md           hand-maintained index for principles/
├── principles/             16 starter principles
└── plans/                  phased plans, plans/index.md is hand-maintained

.vibe/
├── hooks.toml              session_start + post_tool
├── hooks/
│   ├── inject-brain.sh     adds brain/index.md to the session's first message
│   └── index-brain.sh      rebuilds brain/index.md when the vault changes
├── agents/
│   ├── brain-auditor.toml  read-only vault + AGENTS.md audit
│   └── brain-reviewer.toml read-only synthesis, distillation, skill review
└── skills/                 brain, reflect, ruminate, meditate, plan, review
```

## Credit

Original project, principles and skill design: [poteto/brainmaxxing](https://github.com/poteto/brainmaxxing).

## License

MIT — see [LICENSE](LICENSE).
