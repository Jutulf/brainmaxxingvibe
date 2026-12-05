# Report Template

How `/meditate` presents its consolidated summary. Each subagent returns its own report; merge them into these sections, then ask the user before applying anything that is not a clear deletion.

```
## Audit Results — Brain
- X notes flagged (Y outdated, Z redundant, V low-value, U verbose, W orphaned)
- [list each with one-line reason]

## Audit Results — AGENTS.md
- X sections flagged (Y outdated, Z redundant, V verbose)
- [list each with one-line reason, naming which AGENTS.md]

## Synthesis Results
- M new connections found
- T tensions identified
- [list each with one-line summary]

## Distiller Results
- P new principles proposed
- [list each with one-line summary and evidence count]

## Skill Review Results
- S skills reviewed, N findings
- [list each with: skill name, principle gap, proposed fix]

## Proposed Changes
- [grouped by brain / skills / AGENTS.md, each with the action: update, merge, condense, delete]
```

## Notes

- Lead with what would be deleted. The user can veto quickly.
- Report low-signal findings as counts, not as individual entries.
- Subagent reports are read-only; step 6 of the skill applies the changes.
- The two subagents are defined as Vibe agent configs in `.vibe/agents/`: their prompts live there, not in this repo's markdown.
