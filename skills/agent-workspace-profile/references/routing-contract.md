# Route work without inventing capabilities

## Start from constraints, not leaderboards

Rank publicly is unstable, and a remembered ranking becomes wrong within months.
Assign work from three facts the user can actually state:

1. **Access and interface.** Can the tool read the files, run commands, reach the
   network, or only converse? A model that cannot see the repository cannot
   review it.
2. **Billing shape.** A time-window subscription rewards sustained generation; a
   per-call API meters each review; a credit pool expires; a daily feature
   counter punishes iteration. The same task costs wildly different amounts
   depending on shape.
3. **Family diversity.** Whether the tool can act as an independent reviewer or
   only as a second author.

Do not assign roles from a remembered benchmark, a context-length figure or a
vendor claim. If the user asserts a capability, record it as a user statement
with a date; do not upgrade it into a verified fact.

## Map task classes to billing shapes

| Task class | Prefer the shape that | Notes |
| --- | --- | --- |
| Sustained authoring, decomposition, acceptance | Has headroom in a time-window subscription | Long agent loops consume it fastest; start after a window resets rather than at the end |
| Long-context bulk reading, whole-repository triage, conversation compression | Meters per token with a large window | Frequent but cheap; do not spend a window allowance here |
| Deep research with retrieval and report synthesis | Counting feature with a daily cap | Budget by report, not by prompt; iterating inside it wastes the cap |
| Packaging, formatting, recurring production, scheduled output | Produces a durable deliverable | Keep generation out of it; use it to assemble work that already exists |
| Independent review | A different family from the author | Two products from one vendor are one opinion |

A credit pool that expires monthly should never run open-ended exploration. An
exploration-heavy habit inside a capped feature is the most common cause of
"the subscription ran out on the wrong task".

## Make the routing contract falsifiable

For each tool record: trusted for, must not, and the observation that would
change the assignment. A role without a falsifier becomes folklore.

Good: "Bulk reading of long transcripts; stop using it here if two consecutive
summaries drop a stated constraint."

Bad: "Best at long context." Nothing can contradict it, so it survives every
counterexample.

Reassign a step when the observed failure is about the step, not about the model.
A project that stalls because acceptance criteria are unstated is in `ask`, not
in a weaker `frontier` model.

## Review discipline

- Author and reviewer from different families; otherwise label the pass as style
  editing.
- The reviewer reads the artifact and the acceptance criteria, not the whole
  conversation.
- Output two lists only: blocking defects with location, and suggestions. No
  rewrite, no silent edit.
- The author fixes blocking items; the reviewer does not take over the artifact.
- Escalate to a stronger model for diagnosis of a repeated failure, not for every
  task. Raising model strength on a task that is merely tedious is the expensive
  default.
- Record which review found which defect. A review that never finds anything is a
  cost, not a safeguard; drop it or change its instruction.

## Report honestly

State the routing rule, the evidence it rests on, and what remains unmeasured.
Never translate a file written into a capability gained, or a plan into an
execution. When the user's subscription facts are missing, keep the role generic
and name the missing input instead of guessing a tier.
