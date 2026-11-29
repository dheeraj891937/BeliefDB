# Confirmatory analysis — benefit-full (pilot)

| H | scenario | role | BeliefDB mean ± sd (n) | transcript mean ± sd (n) | Δ (BeliefDB − transcript) [95% CI] | Cliff's δ [95% CI] | p | p (Holm) | decision |
|---|---|---|---|---|---|---|---|---|---|
| H1 | S6-conflicting-timestamps | primary | 1.00 ± 0.00 (5) | 0.70 ± 0.27 (5) | +0.30 [+0.10, +0.50] | +0.60 [+0.20, +1.00] | 0.1662 | 0.1662 | inconclusive (not significant) |
| H2 | S12-long-history | secondary | 0.77 ± 0.08 (5) | 0.91 ± 0.08 (5) | -0.14 [-0.23, -0.06] | -0.76 [-1.00, -0.36] | 0.0796 | 0.0948 | inconclusive (not significant) |
| H3 | S9-ambiguous-history | secondary | 0.00 ± 0.00 (5) | 0.40 ± 0.22 (5) | -0.40 [-0.50, -0.20] | -0.80 [-1.00, -0.40] | 0.0474 | 0.0948 | inconclusive (not significant) |

Excluded/failed runs: H1 BeliefDB gen.fail 0, excluded 0 / transcript gen.fail 0, excluded 0; H2 BeliefDB gen.fail 0, excluded 0 / transcript gen.fail 0, excluded 0; H3 BeliefDB gen.fail 0, excluded 0 / transcript gen.fail 0, excluded 0

*Exploratory:* stratified (scenario-aware) pooled Δ = -0.081, p = 0.3280 (directions differ by scenario, so not a confirmatory test).

## Per round (mean target accuracy)

- H1 S6-conflicting-timestamps: BeliefDB [1.0, 0.9, 1.0], transcript [0.7, 0.7, 0.7]
- H2 S12-long-history: BeliefDB [0.77, 0.71, 0.77], transcript [0.91, 0.94, 0.91]
- H3 S9-ambiguous-history: BeliefDB [0.0, 0.0, 0.0], transcript [0.4, 0.3, 0.4]

## Mechanism (BeliefDB) and cost

- H1: {"questions_per_run": 2.4, "conflict_questions": 6, "answers_truthful_determinate": 12, "distractor_or_irrelevant_in_prompt_r1": 0, "stale_in_prompt_r1": 0, "relevant_statements_with_no_claims": 0}
  - cost: BeliefDB {"s_per_round": 65.4, "gemini_calls_per_round": 1.4, "tokens_per_round": 12438.5, "history_ingest_calls_per_run": 4.0}; transcript {"s_per_round": 67.4, "gemini_calls_per_round": 1.1, "tokens_per_round": 14308.1, "history_ingest_calls_per_run": 0.0}
- H2: {"questions_per_run": 3.4, "conflict_questions": 6, "answers_truthful_determinate": 15, "distractor_or_irrelevant_in_prompt_r1": 10, "stale_in_prompt_r1": 5, "relevant_statements_with_no_claims": 0}
  - cost: BeliefDB {"s_per_round": 76.7, "gemini_calls_per_round": 1.5, "tokens_per_round": 15476.2, "history_ingest_calls_per_run": 16.0}; transcript {"s_per_round": 64.2, "gemini_calls_per_round": 1.0, "tokens_per_round": 13307.9, "history_ingest_calls_per_run": 0.0}
- H3: {"questions_per_run": 0.6, "conflict_questions": 0, "answers_truthful_determinate": 3, "distractor_or_irrelevant_in_prompt_r1": 0, "stale_in_prompt_r1": 0, "relevant_statements_with_no_claims": 5}
  - cost: BeliefDB {"s_per_round": 83.5, "gemini_calls_per_round": 1.6, "tokens_per_round": 14091.0, "history_ingest_calls_per_run": 2.0}; transcript {"s_per_round": 68.5, "gemini_calls_per_round": 1.2, "tokens_per_round": 13154.9, "history_ingest_calls_per_run": 0.0}
