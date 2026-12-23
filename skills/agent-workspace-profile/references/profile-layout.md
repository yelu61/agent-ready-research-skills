# Workspace layout and templates

## Files

Aim for seven files. More only when a section genuinely diverges.

| File | Owns | Edit frequency |
| --- | --- | --- |
| `README.md` | How to open, resume and update the workspace; what is not stored | When the procedure changes |
| `PROFILE.md` | Address, role, field, standing goals, refused behaviour | Rarely |
| `AGENTS.md` | Tool routing contract; discovered by several vendor CLIs | When tools or roles change |
| `CLAUDE.md` | Two-line pointer to `AGENTS.md` and `PROFILE.md` | Almost never |
| `GEMINI.md` | Two-line pointer to `AGENTS.md` and `PROFILE.md` | Almost never |
| `PORTABLE_BRIEF.md` | Derived summary for windows that cannot read the workspace | Regenerated, never hand-edited as a master |
| `profile-index.json` | Machine-readable tool and project route index | When a project or tool changes |

Recording rules that keep this from decaying:

- One fact, one file. A fact that appears in two places is wrong in one of them.
- Keep `PROFILE.md` stable; put project-specific standing work in that project.
- `PORTABLE_BRIEF.md` is generated. If the user edits it, treat that as a request
  to change the source file, not as a new source.
- No record stores are duplicated here. Status, decisions, tasks, provenance,
  readiness and analysis state remain in the project or in
  `manage-research-project` records.

## Projects that live somewhere else

Real projects rarely sit inside the profile folder. A common case is a synced
folder — iCloud Drive, OneDrive, a network volume — or an external disk. The index
handles it with one declared anchor instead of pretending the paths are local:

```json
"project_anchor": "~/Library/Mobile Documents/com~apple~CloudDocs/Projects/Ongoing",
"as_of_when": "2026-11-26"
```

- Paths under the anchor stay absolute; every project path must be relative to the
  workspace or under the anchor, and nothing else is accepted.
- The anchor requires `as_of_when`: the date the paths were last true. A path on a
  synced volume moves, unmounts or disappears without warning, so the index states
  when it was last confirmed rather than implying it is stable.
- A project under the anchor reports `project-outside-workspace` on every check.
  That is not an error; it records that existence was checked and contents were
  not read. Do not silence it with an accepted exception.
- If a project genuinely has no stable location, leave it out of the index and
  name it in `PROFILE.md` prose. An index entry that cannot be checked is a
  claim, not a route.

## Vendor entry-file caveat

These names are conventions from different vendors and change between versions.
Verify the current behaviour instead of assuming:

| File | Commonly read by | Reality check |
| --- | --- | --- |
| `AGENTS.md` | Several coding CLIs and repository agents | Read from the working directory chain and may also exist at user level; a global file can shadow or be shadowed by a project one |
| `CLAUDE.md` | Claude Code | Project and user scope are separate; a global file is not the same document as a repository one |
| `GEMINI.md` | Gemini CLI (while installed); Antigravity also honours it | Not read by consumer Gemini chat. When a descendant tool replaces the CLI, the old user-level file keeps existing as an empty leftover — check it is non-empty and still discovered before relying on it |
| none | Consumer chat windows, web apps, most subscription apps | Cannot read a private workspace; use the portable brief |

A user-level rule file is the only way to reach an agent that starts in a project
directory. Verify the vendor's actual global root by locating its own
documentation on disk (for example a built-in customization skill) rather than
assuming `~/.<vendor>/<NAME>.md`; the directory can outlive the binary that used it.

Ask of every pointer line: **does the agent decide whether to read, or does the
directory chain force the read?** Only the second is deterministic. Write the
pointer's trigger condition as a testable situation ("more than one project", "a
routing or quota decision"), not as a vague encouragement ("consult when
relevant"), and say plainly in the workspace README which of the two mechanisms
applies where.

A pointer file must not restate the contract. Two or three lines with the actual
path is enough; a duplicate contract guarantees disagreement later.

## `PROFILE.md` template

```markdown
# Profile

Last updated: YYYY-MM-DD

## Address and language
- Call me: UNKNOWN
- Preferred working language:
- Time zone if it matters for deadlines:

## Work
- Field and role:
- Data I usually handle: (types and sensitivity, no identifiers)
- Standing goals:

## How to work with me
- Answer shape I want:
- When to ask versus proceed:
- Explanations I do not need:

## Boundaries
- Always:
- Never:
- Requires my confirmation:

## Known unknown
- Fields above still `UNKNOWN`, and what would resolve them.
```

Keep it under roughly one screen per section. Anything that only applies to one
study belongs to that study.

## `AGENTS.md` template

```markdown
# Workspace routing

Read `PROFILE.md` before answering. This file decides which tool receives which
work; it does not define project state.

## Tools

| Tool | Kind | Trusted for | Must not |
| --- | --- | --- | --- |
| (primary) | model | conversation, decomposition, authoring, acceptance | claiming another tool's execution |
| | model | | |

## Steps

`ask` → `frontier` → `local` → `deliver`. One step per project. Record the
transition only when work moves.

## Review

A reviewer must come from a different model family than the author. Same-family
review is a style pass, not a check. A reviewer reports blocking and suggested
items; it does not edit the artifact it reviews.

## Records

Project state lives in the project. Use `manage-research-project` for status,
decisions, tasks, provenance and handoff. Do not create a second backlog or a
project-local profile.

## Quota roles

Record only what the user states for the current period, with a date. Do not
present a remembered allowance as current. Unstated capacity is unknown, not
unlimited.
```

An empty "Tools" row or an `UNKNOWN` cell is valid. An invented capability is
not.

## Smallest viable version

If the user resists structure, ship four files: `PROFILE.md`, `AGENTS.md`,
`CLAUDE.md` (pointer), `PORTABLE_BRIEF.md`. Add `profile-index.json` only when
more than three projects must be routed, and `README.md` when a second person or
a second machine must follow the procedure.
