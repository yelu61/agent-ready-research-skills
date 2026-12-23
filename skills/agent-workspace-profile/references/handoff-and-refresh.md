# Handoff, portable brief and refresh

## Portable brief

For a consumer chat window, a phone, or a tool that cannot read the workspace,
produce one short brief from the files rather than from memory of the
conversation.

Include: how to address the user, field and standing goals, the two or three
preferences that change answers, the boundary list, and the current project's
goal and next action with its records path. Exclude: credentials, identifiers,
unpublished third-party results, any project detail the user has not authorized
sharing, and anything invented to fill a gap.

Send it with a visible date and a source line, for example "from
`PROFILE.md` + `projects/<id>/docs/PROJECT_STATUS.md`, 2026-11-26". When the
brief and the workspace disagree, the workspace wins; regenerate the brief.

Do not maintain the brief by hand across sessions. A brief that drifts becomes a
second profile with a different answer to the same question.

## Handoff between tools

A handoff carries state, not a transcript. Before moving work to another tool,
write or confirm in the owning project:

- what the work is for and what would count as done,
- what has actually been run or produced, and where it is,
- what is assumed but unverified,
- the single next action,

then name the receiving tool and the step. Reading a long chat log is the
receiving tool's last resort, not the handoff mechanism. If the project has no
records yet, `manage-research-project` owns creating them; this skill only points
at them.

## Refresh and prune

Trigger a refresh when a subscription, tool or project stage changes, or on the
user's request. Do not refresh on every task.

1. Compare each file with actual practice: is the stated receiver really the one
   receiving the work? Is a stated prohibition still needed?
2. Remove roles that no longer correspond to a tool the user has. A role without
   a tool is a wish.
3. Downgrade unsupported claims. A remembered quota becomes `UNKNOWN` with the
   date it was last stated.
4. Merge duplicated rules into the one file that owns them.
5. Reread the changed file and report the diff, not a summary of intent.

Prune rules:

- Delete a routing rule that has not changed a decision in two working cycles.
- Keep at most one open question per unknown field; unanswered for long, mark it
  `UNKNOWN` and move on.
- If `PROFILE.md` exceeds about two screens, move project scope into that project's
  records and leave a pointer.
- If `PORTABLE_BRIEF.md` grows past one screen, cut project detail and keep the
  path.

## What not to promise

- No cross-tool automatic synchronization. Each tool reads what it is configured
  to read, when it runs there.
- No recovery of deleted or unsynchronized work. A version history helps only
  what was committed.
- No memory across sessions by default. The workspace is text that must be read.
- No measurement of subscription consumption. Usage reporting needs the vendor's
  own surface.
