# Reproduce the camera-ready analyses

These scripts read the existing simulation outputs, audit files and Git history. They run offline without model credentials. The [published aggregates](../../reports/camera_ready/) accompany the [paper](../../paper/main.pdf).

## Run from the repository root

Use a full Git clone with the history of the main experiment. Python 3.11 and Node.js 20 were used for these checks. Install the pinned Python packages in a virtual environment. The Node script uses only built-in modules.

```sh
python3 -m pip install -r result_analysis/camera_ready/requirements.txt
out="$(mktemp -d)"
python3 result_analysis/camera_ready/verify_results.py --out "$out"
python3 result_analysis/camera_ready/verify_repetitions.py --out "$out"
python3 result_analysis/camera_ready/skip_sensitivity.py --out "$out"
python3 result_analysis/camera_ready/formal_outcomes.py --out "$out"
python3 result_analysis/camera_ready/appendix_tables.py --results "$out"
node result_analysis/camera_ready/verify_methods.mjs . > "$out/verification.json"
node result_analysis/camera_ready/verify_methods.mjs . --skip-csv > "$out/first-hand-skip.csv"
```

The Python analyses check the 4,992 town pairs, the 360 audited calls, the published pair-clustered contrasts and the two historical Qwen runs. The table check regenerates Tables 10 and 12 and compares their LaTeX with [Appendix A.5](../../paper/sections/08_appendix.tex). Add `--export "$out/tables"` to save both snippets for inspection. Use normal Python execution so the assertions run.

## Outputs

| File | Manuscript use |
| --- | --- |
| [skip.csv](../../reports/camera_ready/skip.csv) | Tables 1 and 10. Response counts and percentages after a logged first-hand SKIP, grouped by model, claim accuracy and each speaker cue. |
| [skip_sensitivity.json](../../reports/camera_ready/skip_sensitivity.json) | Tables 1 and 10, Sections 4.1 and 5.2, and Appendix A.5. Score-one shares, audit coverage and sensitivity bounds for first-hand outcomes. |
| [checking.csv](../../reports/camera_ready/checking.csv) | Figure 1 and Table 3. First-hand checking proportions, percentage-point contrasts and the friendship-by-reliability interaction. |
| [checking_effects.csv](../../reports/camera_ready/checking_effects.csv) | Table 3. Adjusted checking contrasts for the six cues, with confidence intervals and Holm-adjusted tests. |
| [nonchecker_stance.csv](../../reports/camera_ready/nonchecker_stance.csv) | Section 4.1 and Table 11. Adjusted support differences among first-hand non-checkers with valid mentions. |
| [conditional_gaps.csv](../../reports/camera_ready/conditional_gaps.csv) | Section 4.1. True–false support gaps and pair-clustered intervals by checking decision. |
| [nonchecker_sensitivity.csv](../../reports/camera_ready/nonchecker_sensitivity.csv) | Appendix A.5. Support contrasts after excluding or rescoring the 352 flagged labels. |
| [cluster.csv](../../reports/camera_ready/cluster.csv) | Tables 3 and 12. TD estimates, standard errors, pointwise intervals and Holm-adjusted tests for two clustering choices. |
| [audit.json](../../reports/camera_ready/audit.json) | Section 4.1 and Appendix A.5. Human agreement and judge agreement with and without disputed calls. |
| [descriptive.json](../../reports/camera_ready/descriptive.json) | Sections 4.1 and 4.3. Paired checking interval, support by decision, partner checks and agreement with the log. |
| [repetitions.json](../../reports/camera_ready/repetitions.json) | Sections 3.5 and 3.6 and Appendix B. Repeated decisions, the saved prompt baselines and the two Qwen configurations at $5. |
| [verification.json](../../reports/camera_ready/verification.json) | Independent check of budget prompts at five fares, pair coverage and 393 published summary rows. |
| [first-hand-skip.csv](../../reports/camera_ready/first-hand-skip.csv) | Independent counts by record and claim accuracy, including the number of invalid judgments. |

## Reading the checks

- The [input revision](https://github.com/JohnnyKozman2007/Do-Agents-Look-for-Truth-or-Comfort-Measuring-the-Truth-Discount-in-LLM-Agent-Societies/commit/fbbd0dbe42ba7e616033181e91794971e4a1a921) contains the listener logs, the original stratified audit and the reference regression output. Run the scripts on this PR or a later checkout with those inputs unchanged. The reports contain only aggregate results.
- Of 17,632 logged first-hand skips, 16 lack valid judgments. Shares use all 17,616 valid calls, including omissions. Means exclude omissions. FACT and CHECKED_TRUE both score 1. The share receiving 1 was 322/3,582 (8.99%) for good records and 15/14,034 (0.11%) for poor records. Logged decisions determine checking rates.
- For each stratum, a call receives the stratum population divided by its original sample size. Double-coded calls split that weight equally. Four of the 27 disputed calls lack valid judge labels. Retaining both ratings on the other 23 raises coverage from 310 to 333 calls and changes weighted agreement from 75.0% to 73.8%. The bootstrap draws whole calls within strata 10,000 times with seed 7. The original published interval used 1,000 draws, so the recomputed endpoints can differ slightly.
- In the model-specific regressions, `source` denotes all listeners. Moving from `pair` to `layout` groups the three repetitions of each profile and layout, changing 2,496 clusters to 832. Holm correction uses ten contrasts within each model and listener group. Very small numerical differences across linear algebra libraries are possible.
- The Qwen check reads [the earlier run](https://github.com/JohnnyKozman2007/Do-Agents-Look-for-Truth-or-Comfort-Measuring-the-Truth-Discount-in-LLM-Agent-Societies/commit/ebe7e0f4bef73b4786af711b0bc10c6405e78266) and [the repeated run](https://github.com/JohnnyKozman2007/Do-Agents-Look-for-Truth-or-Comfort-Measuring-the-Truth-Discount-in-LLM-Agent-Societies/commit/344541847492010ecfa805d82f1932b8fd682b12) from the same path in different commits. The same 576 items produced 570 and 532 GO decisions. Temperature and the token limit both changed. The comparison cannot isolate a temperature effect.

## How sensitive are the findings to scores after a skip?

The judge assigned CHECKED_TRUE to 243 calls and CHECKED_FALSE to 109 after a logged first-hand SKIP. A listener can describe a trip absent from the log. A judge can also treat the speaker's sighting as evidence of verification. We kept all original labels.

The [sensitivity script](skip_sensitivity.py) matches the audit sample to the listener data by run and seat. It verifies the 154 displayed numeric entries in Tables 1 and 10. It reports the counts of individual human ratings and distinct audited calls separately. Of 234 CHECKED_TRUE calls for good records, eight were in the audit, all in the false condition. The five DeepSeek and three Qwen transcripts illustrate possible interpretations. They cannot establish a population error rate. The numerical checks use saved ratings. The transcript descriptions in Appendix A.5 reflect a qualitative review.

- `focus_all_uncertain` assigns 0.5 to all 234 calls. The true-minus-false mean support gap among first-hand listeners who skipped falls from 0.0044 to 0.0036. Reassigning the calls to FACT would leave their score at 1.
- `focus_each_fact_or_uncertain` allows either 0.5 or 1 independently for each of the 234 calls. The gap can range from −0.0027 to 0.0106.
- `flagged_each_0_to_1` allows any score from 0 to 1 for each of the 352 calls. The mean first-hand TD across 4,992 pairs ranges from 0.678 to 0.690. The reliability contrasts remain positive and the friendship-by-reliability interactions remain negative in both models.

The script computes a separate minimum and maximum for each point estimate. It fixes valid mentions, all other scores and the regression design. The skip-only gap pools mentions by truth condition. The paired TD gives each town pair equal weight. For model-specific contrasts, the regression weights come from the QR decomposition of the original design matrix. The script checks all 20 baseline contrasts against the published results. For each maximum it assigns the high score to positive weights and the low score to negative weights, reversing these choices for the minimum. These ranges describe changes under alternative scores. They provide neither confidence intervals nor new significance tests.

## Formal checks for the first-hand primary outcomes

The [formal-outcomes script](formal_outcomes.py) turns the descriptive checking and non-checker stance results into adjusted estimates with uncertainty. It uses only the saved listener-level labels and makes no model calls.

```sh
python result_analysis/camera_ready/formal_outcomes.py
```

It writes `reports/camera_ready/checking_effects.csv`, `nonchecker_stance.csv`, `checker_stance.csv`, `conditional_gaps.csv`, `nonchecker_sensitivity.csv` and `formal_outcomes.json`. The paired and profile-by-layout clustered estimates are both reported; Holm correction covers the six cue contrasts within each outcome, sample and clustering choice. The script asserts that its unadjusted checking contrasts match `checking.csv`. See the [formal outcomes report](../../reports/camera_ready/formal_outcomes_report.md) for the numbers and interpretation.
