# AI Agent Execution Tracking

Last checked: 2026-11-11.

When AI agents execute analysis tasks (not just recommend them), their execution must be tracked with the same rigor as human-executed steps. Standard provenance tools assume human executors; this reference extends the provenance contract for agent-executed work.

## Why agent execution needs special tracking

AI agent execution differs from human execution in several ways relevant to scientific reproducibility:
- **Non-determinism**: LLM-based agents may produce different outputs on re-run, even with the same input (temperature > 0, non-deterministic sampling)
- **Opaque reasoning**: the agent's decision process is not directly auditable from output files alone
- **Hallucination risk**: agents may generate plausible but incorrect code, parameter choices, or interpretations
- **Tool chain**: agent execution often involves multiple tool calls (read file → compute → write file) that form an implicit pipeline

## Required provenance fields for agent-executed steps

Extend the standard `RunRegistration` record with these fields when an AI agent (not a human) executed the step:

```yaml
executor:
  type: "ai-agent"  # vs "human" or "automated-script"
  model: "claude-sonnet-4-6"  # or other model identifier
  agent_framework: "Antigravity"  # or other system
  execution_timestamp: "2026-11-11T10:30:00Z"
  deterministic: false  # LLM-based execution is generally non-deterministic
  
agent_execution_evidence:
  prompt_summary: "Brief description of what the agent was asked to do (not the full prompt)"
  tools_used: ["read_file", "run_command", "write_file"]  # tool types used
  human_review_status: "pending"  # or "approved" with reviewer name
  reproducibility_note: "Re-running this agent step may produce different output; the executed version is recorded in the run directory"
```

## Human review checkpoints

The following agent-executed steps require human review before the result can be promoted from candidate to current-selection:

| Step type | Review requirement | Why |
|---|---|---|
| Statistical analysis (DEG, enrichment) | Mandatory review | Parameter choices affect interpretation; agent may select inappropriate methods |
| Data transformation / normalization | Mandatory review | Incorrect transformation invalidates downstream analysis |
| Sample assignment / metadata mapping | Mandatory review | Errors propagate through entire pipeline |
| Figure generation | Spot-check review | Visual inspection for label errors, missing data, inverted axes |
| Report writing | Mandatory review | LLM may misstate statistical results or overstate conclusions |
| Code generation for execution scripts | Code review before first run | Security and correctness |

Record the human reviewer name and date in the provenance record.

## Checkpoint: when agent-generated code is executed

When an AI agent generates code that will be executed (not just for display):
1. Record the generated code in a versioned file before execution
2. Perform a human code review (even a brief one) before running on real data
3. Run on a small subset or dry-run first
4. Record the execution command, environment, and output hash

Do not automatically execute agent-generated code without at least one of: (a) human review, (b) sandboxed/dry-run first, or (c) a reversible operation (can be undone).

## Tracking agent decisions vs. human decisions

Maintain a clear distinction in project records:

| Decision | Record format |
|---|---|
| Human scientific decision (hypothesis, design choice) | `DECISION: [human] ...` |
| Agent recommendation accepted by human | `DECISION: [human, based on agent recommendation] ...` |
| Agent-executed operation (autonomously) | `ACTION: [agent-executed] ...` with provenance fields |
| Agent output under review | `CANDIDATE: [agent-generated, pending review] ...` |

This distinction matters for reproducibility audit and for understanding which decisions have human accountability.

## Non-determinism declaration

For agent-executed analysis steps where the output depends on LLM sampling (not just deterministic tool execution):

Declare in the run record:
```
reproducibility_status: "non-deterministic"
reproduction_note: "This step used an LLM-based agent. The output recorded here is the actual execution artifact. Re-running the same prompt may produce different output. For exact reproduction, use the recorded output files directly."
```

For deterministic tool use (agent runs `python script.py --input data.csv`), mark as `deterministic` if the script itself is deterministic.

## Integration with existing provenance contract

This reference extends `provenance-contract.md`. All existing provenance requirements still apply. Add the `executor` block to any `RunRegistration` where an AI agent performed execution. The `register_run.py` helper should accept an optional `--executor-type ai-agent --model MODEL_NAME` flag.
