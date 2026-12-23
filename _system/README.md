# _system — Cross-Skill Governance

This repository-level directory helps maintainers review how independently
installable skills fit together. It is not a runtime dependency of a skill.
Each package owns its own execution and evidence requirements.

| File | Purpose |
|---|---|
| [skill-interaction-map.md](skill-interaction-map.md) | Supported handoff examples and contract ownership |
| [uncertainty-vocabulary.md](uncertainty-vocabulary.md) | Guidance for comparing evidence and claim terminology |
| [integration-test-cases.md](integration-test-cases.md) | Cross-skill evaluation scenarios, not executed-test claims |

## Maintenance

- Keep the interaction map consistent with the affected packages' actual contracts.
  Update a package only when its own behavior needs to change; keep its resources self-contained.
- Resolve terminology conflicts against the scoped evidence and the owning package's
  contract. This summary does not override scientific assumptions or user authorization.
- Review integration cases when an output contract changes. Their criteria are
  evaluation proposals until actually run with recorded results.
