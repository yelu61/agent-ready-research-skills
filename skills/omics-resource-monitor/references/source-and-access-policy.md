# Source and access policy

## Keep four claims separate

1. **Registry scope** describes what a resource generally hosts.
2. **Collection health** records whether this metadata request succeeded.
3. **Access conditions** describe public, mixed or controlled content.
4. **Freshness** records when this snapshot was collected and, only when sourced,
   when the resource says its content changed.

Do not collapse these into a single `available = true` statement. A working API
can expose controlled-access records; a failed API does not make a repository
unavailable to every user; an old successful snapshot does not establish the
current count.

## Controlled and sensitive data

GDC and SRA can include controlled-access content. Other archives may also link
to external restrictions. Record the governing access reference and direct users
to the repository's authorization process. Never use this skill to circumvent
authentication, copy restricted files into reports or place credentials in URLs,
snapshots, logs or prompts.

The registry's `public`, `mixed` and `controlled` labels are orientation, not a
legal determination or permission to reuse every record. Check dataset-specific
license, consent, data-use and publication conditions before redistribution.

## Update evidence

`generated_at` and `source.retrieved_at` are local observation times. They are
not the repository's last-content-update date. `resource_updated_at` remains
null when the count endpoint provides no defensible update timestamp. Do not
infer updates from a changed count alone: ingestion, deletion, indexing and API
corrections can all change totals.

A numeric change between compatible snapshots is an observed count difference,
not proof of how many new scientific datasets were deposited. Report possible
indexing or denominator changes when relevant.

## Scheduling and publication

One-shot collection is the default. A recurring schedule, external delivery,
public dashboard or shared remote write needs separate authorization and an
explicit destination. Failures should be visible in the next report rather than
silently replaced by stale values presented as current.
