---
name: agent-workspace-profile
description: "Establish one global personal profile and tool-routing contract that many AI tools read instead of duplicating files in every project. Use for 建立个人AI档案、跨AI工具配置、全局AGENTS.md/CLAUDE.md、工具与额度分工、防止各项目重复建档、交接摘要生成 and 档案精简与审查. Skip single-project memory records (use manage-research-project), ordinary writing, and any task that only needs the current project."
---

# Agent Workspace Profile

Solve one problem: several AI tools, several subscriptions, many projects, and no
shared memory between them. Keep **one** profile, **one** routing contract and
**one** index in a private workspace; every tool reads those files and owns its
records where they already live.

This skill configures where facts live and who reads them. It does not manage a
research project, copy project records, decide research priorities, report
subscription usage, measure model quality or verify that a record is correct or
current.

## Keep three layers separate

| Layer | Content | Scope | Owner |
| --- | --- | --- | --- |
| Profile | How to address the user, role, standing goals, accepted and refused behaviour | Global, small, rarely edited | This workspace |
| Routing contract | For each tool: what it is trusted with, what it must not touch, which records it reads | Global, changes when subscriptions or tools change | This workspace |
| Project records | Goal, status, decisions, tasks, provenance, readiness | Per project, already exists | That project, or `manage-research-project` |

Do **not** create a per-project copy of the profile or the routing contract. A
project may hold a two-line pointer to the profile; it must not restate it. When
a project needs design, status, decision or handoff records, hand that request
to `manage-research-project` instead of writing a second document set here.

## Step vocabulary

Every project is in exactly one step. The step chooses which tool receives the
work; it is not a quality label and not evidence about results.

| Step | Meaning | Typical receiver |
| --- | --- | --- |
| `ask` | The question and the standard of acceptable evidence are still open | The tool that converses best, or the user directly |
| `frontier` | Reasoning or authoring that benefits from the strongest general model | The primary or strongest model tool |
| `local` | Bounded execution against real files, repository or compute | The tool with file and command access |
| `deliver` | Assembly, formatting, packaging and repeated production into a deliverable | The producing tool, not a chat window |

Rules that keep the vocabulary honest:

- One step per project at a time. Record the transition only when work actually
  moves, and record what evidence moved it.
- A step names a receiver, never a claim of superiority. Reassigning a project
  between two same-family models is a preference, not a review.
- Review needs a different model family from the author. Two configurations of
  one vendor are not a cross-check; say so instead of counting the review.
- `deliver` does not imply publication, external write or a guarantee of
  reproducibility.

## Profile content boundary

Ask once, at most five questions, and only for what is missing: how to address
the user, the main field of work, the standing goal, the interaction style the
user wants, and behaviour the user refuses. Record unknown values as `UNKNOWN`.
Never infer a person's history, credentials, collaborators or constraints from
file names, browsing traces, mail or chat history.

Never store direct identifiers, credentials, tokens, patient or participant
data, third-party personal data, or unpublished results of others in the
profile. Keep the profile small enough to be read at the start of every task;
when it grows past a screen or two, move standing work detail into the owning
project and leave a pointer.

## Establish or revise the workspace

For a new workspace, a migration, or a requested audit:

1. Resolve the target directory and read what already exists: `AGENTS.md`,
   `CLAUDE.md`, `GEMINI.md`, `README.md`, any `profile-index.json`. Stop and
   report a conflict instead of overwriting an established global configuration.
2. Distinguish a global configuration from a project one. Ask before changing a
   global file; never silently replace user-authored content.
3. Create only the missing files in [Layout](references/profile-layout.md), in
   that order: profile, routing contract, tool entry files, index.
4. Fill facts from the supplied material or an explicit statement. Keep the
   remaining fields `UNKNOWN`; do not write an example value into a contract.
5. When projects live outside the workspace — a synced folder, an external disk —
   declare one `project_anchor` and an `as_of_when` date instead of a fabricated
   relative path. A project whose location is not stable belongs in prose, not in
   the index.
6. Validate the index with the bundled helper and report exactly what was and
   was not verified:

```bash
python scripts/profile_index.py --index /path/to/workspace/profile-index.json --workspace-root /path/to/workspace --json
```

Read [Layout](references/profile-layout.md) for the file responsibilities,
templates and the vendor entry-file caveat. Read
[Routing contract](references/routing-contract.md) before assigning tools,
models or quota roles.

## Keep tool distribution honest

Vendors disagree on which instruction file is discovered automatically, and a
consumer chat window cannot read a private repository at all. Therefore:

- Treat every entry file (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`) as a pointer
  with at most a few lines, and keep normative content in one profile file.
- State per tool whether the file is auto-discovered, read only when the tool
  runs in that directory, or never read without a pasted brief.
- Generate [the portable brief](references/handoff-and-refresh.md) for windows
  that cannot read the workspace; derive it from the profile and never edit it
  as an independent master.
- Do not claim that a tool synchronized, discovered or applied a rule that was
  not observed. A file written is not a file read.

## Verify before reporting

- A profile change: reread the written file and confirm the intended sections
  changed and nothing else did.
- An index change: run the helper and report its findings, including declared
  paths that do not resolve inside the workspace.
- A routing change: confirm the receiving tool's entry file exists and names the
  profile path; confirm no project gained a duplicate profile.
- Regression protection lives in the repository test suite; a passing helper does
  not establish that another vendor's interface works.

Report the result first, then the files changed, the checks actually run, the
claims not checked, and the smallest next action.

## Boundaries

- Configuring a workspace does not authorize publishing, pushing to a remote,
  installing tools, or rewriting another tool's global configuration.
- The workspace is private by default. Changing visibility, uploading records or
  sharing the brief outside the machine needs explicit authorization.
- Quota and subscription facts age quickly and are not bundled here. Record only
  what the user states for the current period, date it, and never present a
  remembered limit as current policy. This skill does not measure usage.
- Do not describe this workspace as active memory. It is text that a tool reads
  when configured to read it.
