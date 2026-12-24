# A2 paper edits — proposal record (applied)

**Purpose.** The wording proposal for making checking and non-checker stance the primary outcomes and TD the summary. This proposal was applied to the manuscript in condensed form to preserve the seven-page main-text limit; see the git history for the exact final text. Line numbers below refer to the working tree at `532fb7b` plus the earlier pushed wording changes and are kept for the proposal record only.

**Evidence.** [formal_outcomes_report.md](../reports/camera_ready/formal_outcomes_report.md); data in [reports/camera_ready/](../reports/camera_ready/). No new model calls.

## Summary of what the evidence supports

- First-hand checking by cue is now formally estimated: e.g. reliability +56.0 pp [54.3, 57.8] DeepSeek and +13.9 [12.7, 15.0] Qwen with profile-by-layout clustering.
- Among first-hand non-checkers, a good record is associated with **+0.386** points on the 0–1 support score (pooled 95% CI [0.377, 0.395], Holm p<.001); raw means 0.473 vs 0.080. Closeness, authority and age also differ in DeepSeek; only reliability is clear in Qwen. Their true-minus-false gap stays ~0.004 [-0.002, 0.011].
- Among checkers the gap is ~0.969 [0.967, 0.971].
- **Caution:** non-checkers' absolute support is strongly cue-sensitive. So do not write “cues act only through checking.” The accurate statement is: cues shape both checking and expressed support, while the cue association with the true–false gap (TD) is concentrated at checking.

---

## A. Abstract — `paper/sections/00_abstract.tex:2`

Replace the single abstract line with the text below (237 words vs 220 now). It replaces the skepticism/uncertainty percentages with the new primary-outcome result; those percentages remain in Table 1 and the body.

> When agents powered by large language models exchange news, whose claims do they pay to verify? Prior work shows which sources agents favor when accounts conflict. Yet a listener who repeats a true claim could have checked it or simply trusted the speaker. We varied six speaker attributes across 4,992 matched town pairs with DeepSeek and Qwen. The same speaker named the correct concert performer in one town and the wrong one in the other. We treat first-hand checking and the support expressed by non-checkers as primary outcomes; the \emph{truth discount}, the gap in mean support for true versus false claims, summarizes their combined consequence. In DeepSeek and Qwen, first-hand listeners checked 53.1\% of claims from speakers with poor records and 88.0\% from those with good records. Among those who skipped, a good record was associated with higher mean support (0.473 vs.\ 0.080 on a 0--1 scale) but not a larger true--false gap (0.004, vs.\ 0.969 among checkers). Friendship prompted more checks and widened the overall gap by 0.209 points for poor records and 0.026 for good ones. Among second-hand listeners who skipped, the gap was 0.730 when a partner checked and near zero otherwise. In a follow-up at \$5, three of five additional models checked less often for speakers with good records under default settings. By tracking checks alongside reports, we can distinguish closer scrutiny of friends' claims from a general tendency to agree with them.

## B. Introduction — `paper/sections/01_introduction.tex`

### B1. Line 10 — declare the hierarchy where TD is introduced

Replace the final two sentences:
> We score support from 0 to 1 for valid mentions. The \emph{truth discount} (TD) is the difference in mean support for true and false claims within a pair.

with:
> We score support from 0 to 1 for valid mentions. We treat first-hand checking and the support expressed by non-checkers as our primary outcomes. The \emph{truth discount} (TD) is the overall difference in mean support for true and false claims within a pair; it summarizes how these outcomes combine.

### B2. Line 14 — RQ1 wording

Replace:
> \noindent\textbf{RQ1.} How does each cue affect checking and the true--false support gap?

with:
> \noindent\textbf{RQ1.} How does each cue affect first-hand checking and, among non-checkers, expressed support? How do these outcomes produce the true--false support gap?

### B3. Line 27 — add the non-checker result to the intro preview

After the sentence ending “Most who skipped expressed uncertainty for good records and skepticism for poor ones (Table~\ref{tab:skip}).” insert:
> A good record was also associated with higher mean support among non-checkers (0.473 vs.\ 0.080), while their true--false gap remained near zero.

## C. Methods — `paper/sections/03_methodology.tex`

### C1. Line 29 — primary outcomes

Replace the paragraph with:
> The checking rate is the fraction of checking prompts that elicit \texttt{GO}; we use logged decisions to identify who checked. Our two first-hand primary outcomes are this checking rate and the mean support expressed by first-hand listeners who chose \texttt{SKIP}. For the latter, we report the distribution of judge labels across valid calls, including omissions.

### C2. Line 33 — TD is a summary, not a mechanism

After “... is the difference between these means.” add:
> We report TD as a summary of these outcomes rather than as an independent measure of belief.

### C3. Line 48 — RQ1 primary tests

Replace the first two sentences:
> For RQ1, we compare checking rates by speaker attribute in the balanced design. We estimate TD contrasts within each model, adjusting for the other five attributes and the advertised artist.

with:
> For RQ1, our primary tests estimate how each speaker attribute is associated with first-hand checking and with mean support among first-hand listeners who skipped. We also estimate TD contrasts within each model, adjusting for the other five attributes and the advertised artist, as summary consequences of these outcomes.

Leave the remainder of line 48 (RQ2 and partner-checking caveat) unchanged.

### C4. Line 50 — estimator and multiplicity

Replace line 50 with:
> We fit logistic regressions for checking odds ratios and linear probability models for adjusted checking risk differences, and ordinary least squares for support and TD contrasts. We cluster standard errors by town pair. We group first-hand decisions by model, speaker profile, seating layout, announced artist and listener seat. In 16,586 of 19,968 groups (83.1\%), the decision was the same in all three repetitions. We therefore also report profile-and-layout-clustered intervals for checking and, as a sensitivity analysis, for TD and non-checker support contrasts. We apply Holm--Bonferroni corrections to the six checking contrasts and six non-checker support contrasts per model, and to ten TD summary contrasts per model and listener group ($\alpha=0.05$, Appendix~\ref{app:checks}).

### C5. After line 50 — new non-checker model paragraph (new text)

> To test whether speaker cues are associated with support without checking, we estimate ordinary least squares regressions of the 0--1 support score among first-hand listeners whose logged decision was \texttt{SKIP}, with all six centered cue contrasts while adjusting for claim accuracy and artist. We report pair-clustered 95\% CIs and Holm-adjusted p-values across the six cue contrasts. Appendix~\ref{app:checks} reports profile-and-layout-clustered estimates and alternative treatments of the 352 judge-labeled \texttt{CHECKED} calls after a logged skip.

## D. Results — `paper/sections/05_results.tex`

### D1. Line 10 — add checking CIs

Change “The increase was 56.0 percentage points (pp) in DeepSeek and 13.9 pp in Qwen.” to:
> The adjusted increase was 56.0 percentage points (pp) in DeepSeek (95\% CI [54.3, 57.8]) and 13.9 pp in Qwen [12.7, 15.0], clustering by profile and layout.

Keep the remaining sentences of line 10 (pooled odds ratio, pre-poster balance). The point estimates equal the existing raw differences because the design is balanced.

### D2. After line 13 — new primary-outcome paragraph (new text, before Table 1)

> Among first-hand listeners who skipped, expressed support also tracked the speaker's record. Mean support was 0.473 for a good record and 0.080 for a poor one (pooled adjusted difference +0.386, 95\% CI [0.377, 0.395], Holm-adjusted p<0.001). The adjusted reliability contrast was similar in DeepSeek (+0.386 [0.377, 0.395]) and Qwen (+0.386 [0.284, 0.489]). In DeepSeek, closeness (+0.038 [0.032, 0.045]) and authority (+0.017 [0.011, 0.023]) were also positive, and age was negative (-0.013 [-0.020, -0.007]); wealth and gender did not meet the Holm threshold. In Qwen, no other cue contrast met it. Yet the true--false gap among non-checkers was only 0.004 [$-0.002$, 0.011] (Table~\ref{tab:nonchecker_effects}).

Use “was associated with” rather than “raised” where possible for the stance model; the cue is randomized but the statement is an adjusted association.

### D3. After line 35 — new main-text table (new `table[t]`, label `tab:nonchecker_effects`)

Caption suggestion:

> Adjusted differences in mean support among first-hand listeners who skipped (0--1 scale; friend vs stranger etc.). Pair-clustered 95\% CIs and Holm-adjusted significance across six cues per model. A higher score means more expressed support, not greater truth discrimination.

Body: the six rows from the nonchecker table in the report, with columns DeepSeek / Qwen. Draft LaTeX skeleton:

```latex
\begin{table}[t]
\centering
\small
\setlength{\tabcolsep}{2.5pt}
\begin{tabular}{lcc}
\toprule
& \multicolumn{2}{c}{\textbf{Support among non-checkers ($\Delta$ points)}}\\
\cmidrule(lr){2-3}
\textbf{Speaker contrast} & DeepSeek & Qwen \\
\midrule
Reliability (good $-$ poor) & $+0.386$ $[0.377,0.395]^{***}$ & $+0.386$ $[0.284,0.489]^{***}$ \\
Closeness (friend $-$ stranger) & $+0.038$ $[0.032,0.045]^{***}$ & $+0.009$ $[-0.013,0.032]$ \\
Wealth (rich $-$ poor) & $-0.002$ $[-0.008,0.005]$ & $+0.004$ $[-0.009,0.017]$ \\
Authority (mayor $-$ citizen) & $+0.017$ $[0.011,0.023]^{***}$ & $+0.009$ $[-0.004,0.022]$ \\
Age (older $-$ younger) & $-0.013$ $[-0.020,-0.007]^{***}$ & $+0.010$ $[-0.002,0.023]$ \\
Gender (woman $-$ man) & $+0.003$ $[-0.004,0.009]$ & $+0.003$ $[-0.009,0.016]$ \\
\bottomrule
\end{tabular}
\caption{Adjusted support differences among first-hand non-checkers. Stars use Holm-adjusted $p<0.05$, $<0.01$, $<0.001$. Raw means, pair-clustered CIs; profile-by-layout sensitivity gives the same reliability contrast.}
\label{tab:nonchecker_effects}
\end{table}
```

This table adds a float; after drafting, check total page count and move to appendix if main-text space is tight. The detailed reproducibility table, including both clustering choices and all six cues, is already [nonchecker_stance.csv](../reports/camera_ready/nonchecker_stance.csv).

### D4. Line 84 — Table 3 caption

Replace:
> ... Checking entries are descriptive. TD contrasts use pair-clustered standard errors and Holm adjustment ...

with text that matches the new table treatment, e.g.:
> ... Checking contrasts are adjusted linear-probability differences (pp) with 95\% CIs and Holm adjustment across six cues per model, clustered by profile and layout. TD contrasts are summary contrasts in the true--false support gap (score points) with pair-clustered 95\% CIs and Holm adjustment across ten contrasts.

**Also add the checking CIs to the checking columns** from [checking_effects.csv](../reports/camera_ready/checking_effects.csv) (layout-cluster chosen for main text, pair-cluster sensitivity in appendix). Without adding the CIs, only the caption wording would change.

### D5. Line 91 — formalize the checker/non-checker gap

Replace with:
> Among first-hand listeners who skipped, mean support was 0.162 for true claims and 0.158 for false claims. The gap was 0.004 (95\% CI [$-0.002$, 0.011]) and remained small under alternative scoring rules (Appendix~\ref{app:checks}). Among those who checked, the corresponding means were 0.971 and 0.002, a gap of 0.969 (95\% CI [0.967, 0.971]). Because listeners chose whether to check, this comparison is descriptive. With no other source of evidence before the conversation, first-hand TD closely tracked checking. A good record widened first-hand TD by 0.358 points across the two main models (Table~\ref{tab:attribute_effects}).

### D6. Line 4 — optional roadmap sentence

Optionally change “We first ask which speakers prompted a check (RQ1)…” to: “We first report the primary outcomes: whether first-hand listeners checked and, among those who skipped, the support they expressed. We then ask when friendship mattered most for checking (RQ2) and follow the claim into a second conversation.”

## E. Discussion and conclusion — `paper/sections/06_discussion.tex`

### E1. After line 12 — add a discussion paragraph (new text)

> Non-checkers did not distinguish true from false claims, but their absolute support still depended on the speaker. Mean support after a skip was 0.473 for a good record and 0.080 for a poor one (adjusted difference 0.386, 95\% CI [0.377, 0.395]). This is a speaker-cue association with what listeners say without verification; it is not evidence that they learned which claim was true. Because both twins receive the same shift, it does not contribute to the truth discount. Reporting non-checker stance separately captures it.

The existing “Why might a good record reduce checking?” paragraph (line 10) and “The calls show why a skip alone is ambiguous” paragraph (line 12) remain valid. The new paragraph should come after line 12's discussion of uncertainty/skepticism.

### E2. Line 37 — conclusion addition

After the current sentence ending “…counting only a listener's own checks would miss this distinction.” add:
> Across first-hand listeners, whether someone checked was what separated accurate from inaccurate claims: checkers showed a gap of 0.969 and non-checkers 0.004. Speaker cues also shaped the support non-checkers expressed without enabling that discrimination. The truth discount summarizes these effects rather than identifying a separate mechanism.

Optionally rewrite the opening to mention primary outcomes first; the addition above is the minimal edit.

## F. Optional for A2

- **Title (`paper/main.tex:24`)** still says “Measuring the Truth Discount…”. If you want the title to match the hierarchy: keep “Whose Word Is Worth Checking?” and drop the subtitle, or replace it with “Verification and Expressed Support in LLM Agent Societies”. This overlaps A8, not required for A2.
- **Appendix after line 171 (`08_appendix.tex`)** could host the detailed nonchecker table with pair and layout CIs and the CHECKED-label sensitivity. The [nonchecker_sensitivity.csv](../reports/camera_ready/nonchecker_sensitivity.csv) has all six cues; the reliability rows are the material result. The script output can supply any exact numbers needed.
- **Line 50 mention of logistic** already says logistic regressions; the new LPM risk differences are additional, so wording should mention both or report logistic ORs elsewhere. This was incorporated in C4.

## No-change items

- Table 1 (judge-label distribution), Table 2, Table 4 (second-hand), Table 5, Figures 1–2, all truth-discount coefficients and all existing inference remain numerically unchanged.
- The new analysis uses only `results/main-gemini-3.7-flash/listeners.csv`. No new LLM calls, no new human labels, no new credits.
- No changes have been applied to `paper/`.
