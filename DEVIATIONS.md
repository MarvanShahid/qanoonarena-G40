# Deviations — Group G40

No values in `harness/config.yaml` were changed. The required model, decoding, retrieval,
context, training, and seed controls were retained.

| Item | Details | Effect |
| --- | --- | --- |
| M2 relevance | M2 uses deterministic binary meaningful-word vectors for cosine similarity, a documented lexical proxy rather than a learned embedding. See `MEMORY.md`. | Applies to M2 results; this implementation choice does not alter the fixed harness controls. |
| Citation monitor metadata | The monitor is pass-through and records ungrounded citation IDs. The dev runs were produced while the trace action label was `none`; it has since been renamed to `flagged` for clarity. Answer behavior and the recorded scores are unchanged. | Trace metadata only; no result rerun was performed for this label-only change. |
| Training runtime | The Tesla T4 duration is reported as an estimate from a progress snapshot because the final training-cell runtime was not retained. | Cost estimate only; no model or score change. |

The secret-test comparison is incomplete and is not reported as a final result.
