# Software, APIs, data, automation and infrastructure

## Inspect

Entry points, data flow, dependencies and versions, contracts, state and ownership, side effects, trust boundaries, failure paths, existing tests and commands. Trace one real request from start to finish, then what happens when its slowest or least reliable step fails. Cite file and line.

**An unfamiliar codebase:** go from the outside in. Manifest and README for the stated purpose, entry points (main, exports, routes, commands), then follow one real call down to where the work happens. Search for the unusual parts that explain an architecture: registries and plugin loading, base classes and what overrides them, event names, queues, background threads, locks, caches, generated code, and what runs at import or start-up. Name the function that makes the decision, not only the one that calls it, and check every branch that returns early: special cases hide there. Confirm by reading the tests.

## Translate

| They say | Usually means | Say it as |
| --- | --- | --- |
| Reliable | Survives a specific failure | Timeout, bounded retries with exponential backoff and jitter, idempotency key, dead-letter queue. Name the failure |
| Scalable | A load that is not stated | Requests per second, payload size, growth. Then the bottleneck: connection pool, lock, N+1 query, single worker |
| Fast | Latency or throughput | p50 and p95 under stated load, and where the time goes before choosing a cache |
| Loses data | Acknowledged before it was stored | Durable write before acknowledging, transaction boundary, at-least-once delivery with deduplication |
| Overloaded | No backpressure | Bounded queue, load shedding with 429 or 503 and Retry-After, circuit breaker |
| Secure | An unstated threat | Trust boundary, input validation, least privilege, secret handling, audit trail |
| Out of sync, wrong numbers | Two writers, or a stale copy | One owner per fact, eventual consistency with a stated delay, reconciliation, optimistic locking with a version |
| Falls over when it restarts | Everyone retries at once | Thundering herd: jitter, warm-up, request coalescing |
| Works on one server | State kept in the process | Shared store, leader election or a lease with expiry, sticky sessions as a stopgap |
| Hard to debug | No trace across parts | Correlation id, structured logs, a metric and an alert per failure mode |
| Clean, maintainable | Change is costly | Name the change that is hard today and the seam that would make it easy |

Example: "make downloads reliable" becomes keep completed bytes when a connection drops, resume only if the server supports ranges and the file still matches (ETag), otherwise restart safely, never expose a partial file as ready. Test an interruption, an app restart and a changed file.

## Preview: rendered diagram

A Mermaid block shows as plain text in a terminal, so render it. Write `content.html` with one block per diagram and join it to `assets/diagram.html`, which draws common Mermaid syntax itself and works offline:

```html
<script type="text/plain" data-title="Today: an interrupted download">
flowchart TD
  A["Start download"] -->|GET /file| B["Write to report.pdf"]
  B --> C{"Dropped?"}
  C -->|no| D["File complete"]
  C -->|yes| E["Partial file looks finished"]:::fault
</script>
```

Pick the diagram by the question:

| Question | Diagram |
| --- | --- |
| Which parts exist, who owns them, what crosses a boundary | `flowchart` with one `subgraph` per owner or trust zone |
| Where does this request or event go, and where can it fail | `flowchart TD`, normal path first, failures as branches |
| Who waits for whom, in what order, what if a reply is late | `sequenceDiagram` with `alt`; `-x` is a lost message |
| What states can it be in, what is allowed next | `stateDiagram-v2` |
| What data exists and how it is related | `erDiagram` |

- Write the normal path first and in order: the page keeps the first path straight and puts branches beside it.
- Use real component names. Label the edges with what travels along them, and put the file and line in the box when the diagram describes existing code.
- Show at least one failure or recovery path. In flowcharts the classes `:::fault` (red) and `:::proposed` (green) are ready to use. For a change, draw today and the proposal as two blocks.
- Keep one diagram to one question. Up to about 15 boxes reads at a glance. For a larger system, draw an overview with one box per subsystem, then one block for each part that matters.
- Quote labels that contain punctuation: `A["GET /file (PDF)"]`. Anything the page cannot draw is listed above the diagram, so look for that notice when you check it. Class, Gantt and pie diagrams are not supported.
- The page also gives zoom, a step-by-step walk through the links, and the steps as a table.

Text fallback: a table of step, state change and failure outcome.

## Checks

- Before a fix is implemented, reproduce the fault so there is a baseline to compare with
- One normal case, one likely failure, and the behaviour around the change
- Data integrity after a crash between any two steps
- Latency or throughput measured under stated conditions
- Rollback: how to undo it, and what happens to data written in the meantime
- A bug: expected against actual behaviour, a failing test that reproduces it before the fix, the cause fixed rather than the symptom, the test kept as a regression check
- Records people rely on (money, invoices, orders, accounts): money in integer minor units or an exact decimal with a stated scale and rounding rule, never floats; uniqueness, references and ranges enforced by database constraints; the transaction boundary that keeps them consistent under concurrent writes, tested with real parallel requests; an append-only audit trail of who changed what
- A migration: forward and backward steps, behaviour while it is half applied, and a dry run on a copy of real data
- Offline or on-device: storage limits, a write interrupted halfway, recovery on the next start, and resource use on a low-end device
- AI or automation: a small test set with expected outputs, behaviour on malformed or hostile input, what data leaves the system, cost and latency per run
