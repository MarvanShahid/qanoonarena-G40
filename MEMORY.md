# MEMORY.md — Group G40, memory type M2

## 1. What our memory stores

Each conversation has a small in-process fact table. A row contains a slot key, type
(`date`, `offence`, `section`, or `party`), the user's wording/value, source turn,
importance, and score. Only facts extracted from the user's current message are stored.
Retrieved passages, tool output, generated answers, and model guesses are never written.

## 2. Write policy

| Question | Our rule |
| --- | --- |
| What is written? | Dates, matter/offence descriptions, explicit section references, and explicitly identified parties/roles. |
| When? | After each answer, if a supported pattern found a fact in that user message. |
| What is never written? | Search results, citations, assistant output, and unverified inferences. |
| How are facts scored? | Lecture 10's equal-weight rule: `score = recency + importance + relevance`. Recency is `0.99^hours_since_last_access`; importance is date/offence/section `9/10`, party `8/10`; relevance is cosine similarity between binary meaningful-word vectors for the fact and query. The lexical vectors are a deterministic, dependency-free proxy for embeddings. |
| What happens on correction? | Correction phrases (`sorry`, `actually`, `I meant`, `not … but`, and similar) select the replacement span and replace the old slot. Dates are normalized to `YYYY-MM-DD`. |

Repeated keys update their row; a new value for a single-valued slot replaces its prior
value. Up to 32 rows are retained, preferring higher importance and newer facts.

## 3. Read policy

Facts are dynamically rescored for the current question and included in score order until
the configured `memory_budget_tokens` is reached. Items that do not fit are skipped, so a
shorter later item may still be included. Offence, section, and date values are also added
to `retrieval_hint`; party details are not used to broaden document search. Fact memory
does not claim that a user-stated fact is independently verified. A selected fact's access
timestamp is refreshed after scoring so the trace records which facts were actually read.

## 4. State versus memory

The graph state and trace contain retrieved documents and generated answers for the current
turn only. M2 stores only extracted user-provided facts, keeping retrieval evidence and
assistant claims from becoming persistent case facts.

## 5. Three example conversations

Examples below illustrate the values emitted by the implementation; they are not claims
that a model has already been trained or that these are evaluation results.

### Example 1: memory working normally

1. User: “I need help with a matter about care to be taken by bailee. It happened on 4 March 2025.”
   Memory: `offence = care to be taken by bailee`; `date = 2025-03-04`.
2. User: “The other person involved is my brother-in-law.”
   Memory adds `party:other_person_involved = my brother-in-law`.
3. User asks which Contract Act section applies. Memory read supplies these relevant facts
   and retrieval is prompted with the offence/date. In the supplied example conversation,
   the answer is Section 151, citing `[CA-151]`.

### Example 2: correcting an earlier fact

1. User: “It happened on 3 March 2025.” Memory: `date = 2025-03-03`.
2. User: “Sorry, the date is 5 March 2025, not 3 March 2025.”
   Memory removes the old date and stores `date = 2025-03-05`, marked `corrected`.
3. A later read returns 5 March 2025 only; it does not retain the superseded date.

### Example 3: a known extraction limitation

1. User: “My cousin Hamza took my phone on 3 March 2025.”
   Memory can extract the date, but this wording does not match the current explicit
   offence/party patterns, so it does not infer a theft or identify Hamza as a suspect.
2. A later question depending on those missing details may fail. This conservative
   behaviour avoids turning unrecognized wording into unsupported facts; the patterns
   can be extended only with verified examples.
