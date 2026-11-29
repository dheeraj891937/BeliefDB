# Confirmatory analysis — confirm-20261025 (confirmatory)

| H | scenario | role | BeliefDB mean ± sd (n) | transcript mean ± sd (n) | Δ (BeliefDB − transcript) [95% CI] | Cliff's δ [95% CI] | p | p (Holm) | decision |
|---|---|---|---|---|---|---|---|---|---|
| H1 | S6-conflicting-timestamps | primary | 0.92 ± 0.19 (25) | 0.66 ± 0.28 (25) | +0.26 [+0.12, +0.38] | +0.49 [+0.25, +0.72] | 0.0009 | 0.0009 | BeliefDB wins (confirmed) |
| H2 | S12-long-history | secondary | 0.76 ± 0.18 (25) | 0.92 ± 0.10 (25) | -0.16 [-0.24, -0.08] | -0.53 [-0.76, -0.26] | 0.0005 | 0.0010 | transcript wins (confirmed) |
| H3 | S9-ambiguous-history | secondary | 0.03 ± 0.13 (15) | 0.37 ± 0.30 (15) | -0.33 [-0.50, -0.17] | -0.60 [-0.87, -0.33] | 0.0017 | 0.0017 | transcript wins (confirmed) |

Excluded/failed runs: H1 BeliefDB gen.fail 0, excluded 0 / transcript gen.fail 0, excluded 0; H2 BeliefDB gen.fail 0, excluded 0 / transcript gen.fail 0, excluded 0; H3 BeliefDB gen.fail 0, excluded 0 / transcript gen.fail 0, excluded 0

*Exploratory:* stratified (scenario-aware) pooled Δ = -0.038, p = 0.3785 (directions differ by scenario, so not a confirmatory test).

## Per round (mean target accuracy)

- H1 S6-conflicting-timestamps: BeliefDB [0.92, 0.94, 0.92], transcript [0.7, 0.7, 0.66]
- H2 S12-long-history: BeliefDB [0.76, 0.81, 0.76], transcript [0.91, 0.87, 0.92]
- H3 S9-ambiguous-history: BeliefDB [0.03, 0.03, 0.03], transcript [0.37, 0.3, 0.37]

## Mechanism (BeliefDB) and cost

- H1: {"questions_per_run": 2.36, "conflict_questions": 29, "answers_truthful_determinate": 59, "distractor_or_irrelevant_in_prompt_r1": 0, "stale_in_prompt_r1": 0, "relevant_statements_with_no_claims": 0}
  - cost: BeliefDB {"s_per_round": 81.6, "gemini_calls_per_round": 1.6, "tokens_per_round": 13771.9, "history_ingest_calls_per_run": 4.0}; transcript {"s_per_round": 87.1, "gemini_calls_per_round": 1.0, "tokens_per_round": 13634.6, "history_ingest_calls_per_run": 0.0}
- H2: {"questions_per_run": 4.24, "conflict_questions": 37, "answers_truthful_determinate": 95, "distractor_or_irrelevant_in_prompt_r1": 50, "stale_in_prompt_r1": 25, "relevant_statements_with_no_claims": 0}
  - cost: BeliefDB {"s_per_round": 91.7, "gemini_calls_per_round": 1.6, "tokens_per_round": 15872.1, "history_ingest_calls_per_run": 16.0}; transcript {"s_per_round": 80.4, "gemini_calls_per_round": 1.0, "tokens_per_round": 14138.9, "history_ingest_calls_per_run": 0.0}
- H3: {"questions_per_run": 0.2, "conflict_questions": 0, "answers_truthful_determinate": 3, "distractor_or_irrelevant_in_prompt_r1": 0, "stale_in_prompt_r1": 0, "relevant_statements_with_no_claims": 15}
  - cost: BeliefDB {"s_per_round": 102.6, "gemini_calls_per_round": 1.5, "tokens_per_round": 14196.2, "history_ingest_calls_per_run": 2.0}; transcript {"s_per_round": 87.9, "gemini_calls_per_round": 1.2, "tokens_per_round": 12454.6, "history_ingest_calls_per_run": 0.0}
