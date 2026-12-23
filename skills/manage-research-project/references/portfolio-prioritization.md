# Portfolio Prioritization — Semi-Quantitative Framework

Last checked: 2026-11-11.

This reference provides a structured framework for prioritizing across multiple research projects or tasks when resources are constrained.

## When to use this framework

Apply portfolio prioritization when:
- Multiple active projects compete for the same person's time
- A new project or task needs to be added and existing work may need to pause
- A grant deadline, conference, or manuscript submission changes priorities
- Resources (compute, reagents, collaborators) are limited

Do not force portfolio prioritization for a single-project decision; use project-level `review` or `plan` modes instead.

## 2×2 Priority Matrix

Assess each project or task on two dimensions:

**Scientific Impact** (Y-axis):
- High: results expected to significantly advance understanding, enable next grant, or contribute to manuscript
- Low: incremental, confirmatory, or exploratory without clear path to impact

**Feasibility in Current Window** (X-axis):
- High: resources available, blockers resolved, clear next steps
- Low: waiting on collaborators, missing data, unresolved technical issues

| | High Feasibility | Low Feasibility |
|---|---|---|
| **High Impact** | ✅ Do first | 🔧 Fix blockers |
| **Low Impact** | 📋 Schedule or delegate | ❌ Deprioritize or drop |

## Scoring dimensions (optional, for explicit ranking)

When a qualitative 2×2 is insufficient, score each project 1–5 on each dimension:

| Dimension | 1 (Low) | 5 (High) | Weight |
|---|---|---|---|
| Scientific impact | Incremental/confirmatory | Field-changing / grant-enabling | 0.30 |
| Time to milestone | > 6 months | < 4 weeks | 0.25 |
| Feasibility | Multiple unresolved blockers | Clear path, all resources available | 0.25 |
| Risk of stopping | Low (can pause safely) | High (time-sensitive, collaborator dependent) | 0.20 |

**Priority score** = Σ (score × weight)

Record scores with justification. Do not treat the number as objective; use it to structure the conversation, not to override scientific judgment.

## Common portfolio anti-patterns

| Anti-pattern | Description | Better approach |
|---|---|---|
| Spreading thin | Working a little on everything, finishing nothing | Pick 1–2 primary projects; explicitly park others |
| Urgency over importance | Urgent but low-impact tasks displace important slow-burn work | Schedule protected time for high-impact work |
| Sunk cost continuation | Continuing a project because of past effort, not future value | Assess current value and future feasibility; not past investment |
| Missing the milestone window | Taking on new projects near a deadline | Freeze new starts 4 weeks before major milestone |
| Invisible work | Wet-lab, writing, and admin not tracked as project time | Record all project-related time in the portfolio |

## Portfolio review output format

A portfolio review should produce:
1. **Current project list** with status (active / blocked / paused / complete)
2. **Priority recommendation** (which 1–3 projects to focus on in the next period)
3. **Resource allocation recommendation** (approximate % time per project)
4. **Explicit parking decisions** (which projects are paused and what would restart them)
5. **Risk log** (what could cause a priority shift in the next 4 weeks)

Do not make the portfolio review a detailed project plan. It is a navigation decision, not an execution plan. Detailed plans belong in individual project `plan` mode outputs.

## Integrating with existing project records

Portfolio prioritization reads from project records but does not modify them directly. Record the portfolio decision as a separate document:
- Location: `portfolio/portfolio-review-YYYY-MM-DD.md` or in the project management notes
- Include the scoring rationale
- Link to the individual project records
- Record who made the final priority decision (this is a human decision)
