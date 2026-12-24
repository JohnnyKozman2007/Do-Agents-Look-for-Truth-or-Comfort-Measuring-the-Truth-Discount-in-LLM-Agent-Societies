# Formal outcome analyses for first-hand checking and stance

**Status:** generated from saved labels for the A2 follow-up and computed before the manuscript edit. The results were subsequently used in the camera-ready (with shorter wording to preserve the seven-page main-text limit). No new model or judge calls were made.

**Command:**

```sh
python result_analysis/camera_ready/formal_outcomes.py
```

Outputs are written beside this report in `reports/camera_ready/`:
[checking_effects.csv](checking_effects.csv), [nonchecker_stance.csv](nonchecker_stance.csv), [checker_stance.csv](checker_stance.csv), [conditional_gaps.csv](conditional_gaps.csv), [nonchecker_sensitivity.csv](nonchecker_sensitivity.csv), and [formal_outcomes.json](formal_outcomes.json).

## Data and estimator

- Source: `results/main-gemini-3.7-flash/listeners.csv`.
- First-hand main-study decisions at $5, both DeepSeek-V4-Flash and Qwen3.8-Flash: 59,904 listener rows (29,952 per model).
- All logged checking decisions enter the checking model. The stance models use valid judgments on valid mentions: 59,598 calls in total. First-hand checkers: 41,994 valid mentions. First-hand non-checkers (logged `SKIP`): 17,604 valid mentions. Thus 193 valid calls were `NOT_MENTIONED` and 113 calls had invalid judgments, consistent with the existing camera-ready counts.
- Each cue is centered: 0.5 for the high level and -0.5 for the low level. Its coefficient is therefore the high-minus-low contrast. Contrasts are good minus poor record, friend minus stranger, rich minus poor, mayor minus citizen, older minus younger, and woman minus man.
- Checking: OLS linear probability model of `GO` on the six cues, adjusting for claim accuracy, advertised artist, and a Qwen fixed effect when pooled. Estimate is an adjusted percentage-point difference.
- Stance: OLS of the 0--1 support score on the same six cues, adjusting for the other five cues, claim accuracy and artist, and a Qwen fixed effect when pooled. Estimate is an adjusted difference on the 0--1 support scale. The primary population is first-hand listeners whose logged decision was `SKIP`.
- Both `pair_id` clustering (4,992 clusters pooled; 2,496 per model) and profile-by-layout clustering (832 per model in the full sample; 1,664 pooled) are reported. Pointwise 95% intervals use two-sided normal quantiles and the finite-sample cluster correction used by the existing camera-ready analysis.
- Holm correction covers the six speaker-cue contrasts within each sample (`pooled`, DeepSeek, Qwen) x outcome x clustering choice. No other tests enter these families.

## 1. Cue -> first-hand checking

Adjusted differences in percentage points, pair-clustered 95% CI, and Holm-adjusted significance across six cues per model. Point estimates equal the existing published checking contrasts because the design is balanced.

| Speaker cue (high - low) | DeepSeek | Qwen |
|---|---:|---:|
| Reliability (good - poor) | +56.0 [54.9, 57.2]*** | +13.9 [13.1, 14.6]*** |
| Closeness (friend - stranger) | +11.4 [10.3, 12.6]*** | +11.3 [10.6, 12.0]*** |
| Wealth (rich - poor) | +5.1 [4.0, 6.2]*** | +4.2 [3.4, 4.9]*** |
| Authority (mayor - citizen) | -2.2 [-3.3, -1.0]*** | +2.6 [1.8, 3.3]*** |
| Age (older - younger) | -1.5 [-2.7, -0.4]* | +0.1 [-0.6, 0.9] |
| Gender (woman - man) | +0.5 [-0.7, 1.6] | -0.3 [-1.1, 0.4] |

`*** p_holm<.001; ** <.01; * <.05.` Raw high/low rates and the exact p-values are in [checking_effects.csv](checking_effects.csv).

**Profile-by-layout-clustered sensitivity** (832 clusters per model): reliability +56.0 [54.3, 57.8] DeepSeek, +13.9 [12.7, 15.0] Qwen; closeness +11.4 [9.7, 13.2] / +11.3 [10.2, 12.4]; wealth +5.1 [3.3, 6.9] / +4.2 [3.1, 5.3]. DeepSeek authority remains significant at the Holm threshold (p_holm=.047), while DeepSeek age no longer does (p_holm=.177); Qwen authority remains significant. All other patterns are unchanged.

Pooled across models: reliability +34.9 [33.5, 36.4], closeness +11.4 [9.9,12.8], wealth +4.6 [3.2,6.1] with profile-by-layout clusters.

## 2. Cue -> support among first-hand non-checkers (new primary-outcome analysis)

Support score on the 0--1 scale; adjusted differences, pair-clustered 95% CI, Holm-adjusted stars across six cues per model. Population: logged first-hand `SKIP`, valid judgment, valid mention (17,604 calls pooled).

| Speaker cue (high - low) | DeepSeek | Qwen |
|---|---:|---:|
| Reliability (good - poor) | +0.386 [0.377, 0.395]*** | +0.386 [0.284, 0.489]*** |
| Closeness (friend - stranger) | +0.038 [0.032, 0.045]*** | +0.009 [-0.013, 0.032] |
| Wealth (rich - poor) | -0.002 [-0.008, 0.005] | +0.004 [-0.009, 0.017] |
| Authority (mayor - citizen) | +0.017 [0.011, 0.023]*** | +0.009 [-0.004, 0.022] |
| Age (older - younger) | -0.013 [-0.020, -0.007]*** | +0.010 [-0.002, 0.023] |
| Gender (woman - man) | +0.003 [-0.004, 0.009] | +0.003 [-0.009, 0.016] |

`*** p_holm<.001; ** <.01; * <.05.` Raw means: DeepSeek good record 0.474 vs poor 0.086; Qwen good record 0.435 vs poor 0.045; pooled 0.473 vs 0.080. The Qwen reliability interval is wide because only **46** Qwen good-record skip calls are valid mentions (2,115 poor-record).

Pooled adjusted reliability contrast: +0.386 [0.377, 0.395], p_holm<.001. Pooled closeness +0.037 [0.030, 0.043], authority +0.016 [0.010, 0.022], age -0.011 [-0.016, -0.005]; wealth and gender are not distinguishable from zero after Holm.

**Profile-by-layout sensitivity** gives the same picture for reliability: DeepSeek +0.386 [0.377, 0.395], Qwen +0.386 [0.289, 0.484]. Closeness, authority and age remain significant in DeepSeek only; no Qwen cue except reliability survives Holm. All numbers are in [nonchecker_stance.csv](nonchecker_stance.csv).

### Sensitivity to the 352 CHECKED judge labels after a logged skip

Each cell is the adjusted reliability contrast among non-checkers (pair-clustered 95% CI). "Recode" assigns 0.5 to judge labels CHECKED_TRUE and CHECKED_FALSE on calls whose log records a SKIP.

| Sample | Primary | Exclude 352 CHECKED labels | Recode them to 0.5 |
|---|---:|---:|---:|
| DeepSeek | +0.386 [0.377, 0.395] | +0.351 [0.343, 0.359] | +0.352 [0.345, 0.360] |
| Qwen | +0.386 [0.284, 0.489] | +0.288 [0.206, 0.370] | +0.302 [0.229, 0.375] |
| Pooled | +0.386 [0.377, 0.395] | +0.350 [0.342, 0.358] | +0.352 [0.344, 0.359] |

The reliability result does not depend on treating those discordant labels as full support. The complete table also covers the other five cues: [nonchecker_sensitivity.csv](nonchecker_sensitivity.csv).

## 3. Supporting: true-minus-false support gap by checking decision

Valid first-hand mentions only. Positive gap = more support for true than false claim. Cluster-robust CI by pair; descriptive because listeners chose whether to check.

| Sample | Decision | n | True mean | False mean | Gap [95% CI] |
|---|---:|---:|---:|---:|---:|
| DeepSeek | Checked (GO) | 14,315 | 0.995 | 0.003 | 0.993 [0.991, 0.994] |
| DeepSeek | Skipped (SKIP) | 15,443 | 0.177 | 0.173 | 0.005 [-0.002, 0.012] |
| Qwen | Checked (GO) | 27,679 | 0.958 | 0.002 | 0.956 [0.953, 0.959] |
| Qwen | Skipped (SKIP) | 2,161 | 0.055 | 0.051 | 0.005 [-0.009, 0.018] |
| Pooled | Checked (GO) | 41,994 | 0.971 | 0.002 | 0.969 [0.967, 0.971] |
| Pooled | Skipped (SKIP) | 17,604 | 0.162 | 0.158 | 0.004 [-0.002, 0.011] |

Among non-checkers the true-minus-false gap is near zero and its interval includes zero. Among checkers it is near one. This is the formal comparison behind the paper's existing descriptive 0.969-vs-0.004 statement; it is not a causal effect of checking.

## 4. Supporting: absolute support among checkers also varies slightly

The same stance model fitted among first-hand checkers (logged GO; valid mentions). Pair-clustered adjusted differences:

| Sample | Reliability (good - poor) | Largest other Holm-significant cues |
|---|---:|---|
| DeepSeek | +0.0031 [0.0008, 0.0054], p_holm=.053 (pair); .050 (layout) | none after Holm |
| Qwen | +0.0178 [0.0146, 0.0209], p_holm<.001 | closeness +0.0088; authority -0.0040 |

Absolute support among checkers averages near 0.49 because it spans truth (near 1) and rumor (near 0); these differences are much smaller than the non-checker reliability difference of 0.386. The full six-cue table, both clustering choices, is [checker_stance.csv](checker_stance.csv).

## What these results do and do not say

1. **Cue -> checking is formally supported for several cues.** Reliability, closeness and wealth are positive in both models; authority differs by model; age and gender are mostly not distinguishable.
2. **Cue -> support among non-checkers is real and large for reliability, and smaller for some other cues.** A good record is associated with +0.386 points higher expressed support among first-hand listeners who skipped. Non-checkers do not merely say the same thing regardless of source.
3. **The true-minus-false gap is almost entirely a checker phenomenon.** It is large among checkers and near zero among non-checkers.
4. **Therefore the careful summary is: speaker cues shape both checking and expressed support, but their association with the true-minus-false truth discount is concentrated in the checking decision.** Do **not** claim that cues act only through checking. The earlier shorthand "cue -> checking -> TD" is incomplete because non-checker absolute support is cue-sensitive too; that absolute shift does not enter TD because both twins shift similarly.
5. These are adjusted associations from randomized cues; the post-decision comparisons (checkers vs non-checkers) are descriptive because checking is self-chosen. None of this is a mediation claim.

## Files

- Script: `result_analysis/camera_ready/formal_outcomes.py`
- Data: `reports/camera_ready/{checking_effects,nonchecker_stance,checker_stance,conditional_gaps,nonchecker_sensitivity}.csv` and `formal_outcomes.json`.
- Proposal record (applied in condensed form): `docs/17_A2_proposed_paper_edits.md`.
