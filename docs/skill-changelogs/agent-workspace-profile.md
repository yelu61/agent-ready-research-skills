# Changelog — agent-workspace-profile

## 2026-11-26

### Added
- `SKILL.md` — three-layer separation (profile, routing contract, project records), the four-step project vocabulary, profile content boundary, honest tool-distribution rules and verification requirements.
- `references/profile-layout.md` — seven-file layout, ownership table, vendor entry-file caveat (`AGENTS.md` / `CLAUDE.md` / `GEMINI.md` versus consumer chat), `PROFILE.md` and `AGENTS.md` templates, smallest viable version.
- `references/routing-contract.md` — assign by access, billing shape and family diversity; map task classes to billing shapes; falsifiable roles; cross-family review discipline; escalation limits.
- `references/handoff-and-refresh.md` — derived portable brief, state-not-transcript handoff, refresh triggers and pruning thresholds, and what the workspace cannot promise.
- `scripts/profile_index.py` — `personal-profile-index/v1` validation, primary-tool uniqueness, hyphen-case IDs, step vocabulary, relative non-hidden path rules, declared-path scanning, accepted exceptions and a `--check` exit code.
- `test-prompts.json` — five evaluation cases covering per-project duplication, routing without invented capability, same-family review, index reporting versus verification, and derived briefs.
- Repository tests in `tests/test_agent_workspace_profile.py` (14 cases).

### Changed
- `profile_index.py` accepts projects that live outside the workspace (iCloud, an external disk, a synced folder) through one declared `project_anchor` plus an `as_of_when` date, instead of rejecting the absolute path or forcing a fabricated relative one. Such projects report `project-outside-workspace` at info level: existence is checked, records are not read, and the line must not be silenced with an accepted exception.
- `references/profile-layout.md` documents the anchor convention; `SKILL.md` adds it to the establish procedure.
- `references/profile-layout.md` adds two vendor-interface checks learned from a real machine: a user-level rule file can outlive the binary that read it (an empty `~/.gemini/GEMINI.md` remained after Gemini CLI was replaced by Antigravity, whose global root is `~/.gemini/config/`), and every pointer line must be classified as either agent-decided or directory-chain-forced, because only the latter is deterministic.

### Notes
- No cross-tool synchronization, usage measurement, model ranking or record verification is implemented. Quota facts are stored only as dated user statements.
- Project status, decisions, tasks, provenance and readiness remain owned by `manage-research-project`; this skill points at them.
