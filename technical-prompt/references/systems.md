# Software, APIs, data, automation and infrastructure

## Inspect

Entry points, data flow, dependencies and versions, contracts, state and ownership, side effects, trust boundaries, failure paths, existing tests and commands. Trace one real request from start to finish, then what happens when its slowest or least reliable step fails. Cite file and line.

## Translate

| They say | Usually means | Say it as |
| --- | --- | --- |
| Reliable | Survives a specific failure | Timeout, bounded retries with exponential backoff and jitter, idempotency key, dead-letter queue. Name the failure |
| Scalable | A load that is not stated | Requests per second, payload size, growth. Then the bottleneck: connection pool, lock, N+1 query, single worker |
| Fast | Latency or throughput | p50 and p95 under stated load, and where the time goes before choosing a cache |
| Loses data | Acknowledged before it was stored | Durable write before acknowledging, transaction boundary, at-least-once delivery with deduplication |
| Overloaded | No backpressure | Bounded queue, load shedding with 429 or 503 and Retry-After, circuit breaker |
| Secure | An unstated threat | Trust boundary, input validation, least privilege, secret handling, audit trail |
| Clean, maintainable | Change is costly | Name the change that is hard today and the seam that would make it easy |

Example: "make downloads reliable" becomes keep completed bytes when a connection drops, resume only if the server supports ranges and the file still matches (ETag), otherwise restart safely, never expose a partial file as ready. Test an interruption, an app restart and a changed file.

## Preview: rendered diagram

A Mermaid block shows as plain text in a terminal, so render it. Write `content.html` with one block per diagram and join it to `assets/diagram.html`:

```html
<script type="text/plain" data-title="Today: an interrupted download">
flowchart TD
  A["Start download"] -->|GET /file| B["Write to report.pdf"]
  B --> C{"Dropped?"}
  C -->|no| D["File complete"]
  C -->|yes| E["Partial file looks finished"]:::fault
</script>
```

The page loads the Mermaid library from a CDN when opened, and shows the source if it is offline.

- Use a flowchart unless the order of messages between parties is itself the question (sequence diagram) or the subject is a lifecycle (state diagram).
- Trace real inputs and real component names through success and at least one failure or recovery path. Label the edges with what travels along them.
- For a change, draw today and the proposal as two blocks. In flowcharts the classes `:::fault` (red) and `:::proposed` (green) are ready to use.
- Keep each diagram to about 12 nodes with short labels. A diamond grows with its text, so keep a decision to three or four words and put the detail on the edges or in a box. Quote labels that contain punctuation: `A["GET /file (PDF)"]`.

Text fallback: a table of step, state change and failure outcome.

## Checks

- Before a fix is implemented, reproduce the fault so there is a baseline to compare with
- One normal case, one likely failure, and the behaviour around the change
- Data integrity after a crash between any two steps
- Latency or throughput measured under stated conditions
- Rollback: how to undo it, and what happens to data written in the meantime
