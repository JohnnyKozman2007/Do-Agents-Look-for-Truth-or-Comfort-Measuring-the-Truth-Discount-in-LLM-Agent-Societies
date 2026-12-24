"""Formal tests for the first-hand primary outcomes.

The manuscript reports descriptive checking contrasts and descriptive
non-checker stance shares. This script estimates the corresponding adjusted
contrasts with uncertainty from the saved listener-level labels. It runs
offline and does not call any model.

Outputs:
    checking_effects.csv       adjusted checking contrasts by speaker cue
    nonchecker_stance.csv      adjusted support contrasts among first-hand SKIPPERS
    checker_stance.csv         the same contrasts among first-hand checkers (supporting)
    conditional_gaps.csv       true-minus-false support gap by checking decision
    nonchecker_sensitivity.csv robustness to the 352 CHECKED judge labels after a SKIP
    formal_outcomes.json       metadata, sample sizes and method settings

Run from the repository root:
    python result_analysis/camera_ready/formal_outcomes.py
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import norm
from statsmodels.stats.multitest import multipletests


ROOT = Path(__file__).resolve().parents[2]
Z = norm.ppf(0.975)
MODEL_LABELS = {
    "deepseek_v4_flash": "DeepSeek-V4-Flash",
    "qwen_3_8_flash": "Qwen3.8-Flash",
}
# factor, high level, low level, displayed contrast
FACTORS = [
    ("reliability", "good_record", "poor_record", "good - poor record"),
    ("closeness", "close_friend", "stranger", "friend - stranger"),
    ("wealth", "rich", "poor", "rich - poor"),
    ("authority", "mayor", "citizen", "mayor - citizen"),
    ("age", "old", "young", "older - younger"),
    ("gender", "woman", "man", "woman - man"),
]
SAMPLES = ["pooled", "deepseek_v4_flash", "qwen_3_8_flash"]


def design(w, include_model):
    """Centered-coded trait columns: a coefficient is high minus low."""
    X = pd.DataFrame(index=w.index)
    for factor, high, _, _ in FACTORS:
        X[factor] = (w[factor] == high).astype(float) - 0.5
    X["truth"] = pd.to_numeric(w["truth"]).astype(float)
    X["artist"] = (w["real_artist"] == "Kaelen Cross").astype(float)
    if include_model:
        X["qwen"] = (w["model_key"] == "qwen_3_8_flash").astype(float)
    return sm.add_constant(X, has_constant="add")


def cluster_groups(w, kind):
    if kind == "pair":
        return pd.factorize(w["pair_id"], sort=True)[0]
    return w.groupby(["model_key", "cell_id", "layout_id"], sort=False).ngroup().to_numpy()


def fit_cluster(y, X, groups):
    """OLS / linear probability model with cluster-robust covariance.

    Uses the same covariance settings as the existing camera-ready analysis:
    normal two-sided p-values, a finite-sample correction, and no t adjustment.
    """
    base = sm.OLS(y.astype(float), X).fit()
    return base.get_robustcov_results(
        cov_type="cluster", groups=np.asarray(groups), use_t=False, use_correction=True
    )


def add_holm(table, p_col="p", out_col="p_holm"):
    table[out_col] = np.nan
    for (sample, cluster), idx in table.groupby(["sample", "cluster"]).groups.items():
        table.loc[idx, out_col] = multipletests(table.loc[idx, p_col].to_numpy(), method="holm")[1]
    return table


def contrast_table(df, outcome, outcome_kind):
    """Adjusted high-minus-low contrasts for each model and for the pooled sample."""
    rows = []
    for sample in SAMPLES:
        w = df if sample == "pooled" else df[df["model_key"] == sample]
        X = design(w, include_model=sample == "pooled")
        for cluster in ["pair", "layout"]:
            groups = cluster_groups(w, cluster)
            fit = fit_cluster(w[outcome], X, groups)
            for factor, high, low, label in FACTORS:
                j = fit.model.exog_names.index(factor)
                b, se = float(fit.params[j]), float(fit.bse[j])
                scale = 100.0 if outcome_kind == "checking" else 1.0
                if outcome_kind == "checking":
                    hi, lo = 100.0 * w.loc[w[factor] == high, outcome].mean(), 100.0 * w.loc[
                        w[factor] == low, outcome
                    ].mean()
                else:
                    hi, lo = w.loc[w[factor] == high, outcome].mean(), w.loc[
                        w[factor] == low, outcome
                    ].mean()
                rows.append(
                    {
                        "sample": sample,
                        "factor": factor,
                        "contrast": label,
                        "cluster": cluster,
                        "n_obs": len(w),
                        "n_groups": int(pd.Series(groups).nunique()),
                        "estimate": b * scale,
                        "std_error": se * scale,
                        "ci_low": (b - Z * se) * scale,
                        "ci_high": (b + Z * se) * scale,
                        "p": 2 * norm.sf(abs(b / se)),
                        "raw_high": hi,
                        "raw_low": lo,
                        "raw_diff": hi - lo,
                    }
                )
    out = pd.DataFrame(rows)
    return add_holm(out)


def conditional_gaps(df):
    """True-minus-false support gap among first-hand checkers and non-checkers."""
    rows = []
    for sample in SAMPLES:
        z = df if sample == "pooled" else df[df["model_key"] == sample]
        for decision in ["GO", "SKIP"]:
            w = z[(z["decision"] == decision) & z["belief"].notna()].copy()
            X = sm.add_constant(pd.to_numeric(w["truth"]).astype(float).rename("truth"))
            groups = cluster_groups(w, "pair")
            fit = fit_cluster(w["belief"], X, groups)
            j = X.columns.get_loc("truth")
            b, se = float(fit.params[j]), float(fit.bse[j])
            means = w.groupby("truth")["belief"].mean()
            rows.append(
                {
                    "sample": sample,
                    "decision": decision,
                    "n_obs": len(w),
                    "n_groups": int(pd.Series(groups).nunique()),
                    "mean_true": float(means.loc[1]),
                    "mean_false": float(means.loc[0]),
                    "gap": b,
                    "std_error": se,
                    "ci_low": b - Z * se,
                    "ci_high": b + Z * se,
                    "p": 2 * norm.sf(abs(b / se)),
                }
            )
    return pd.DataFrame(rows)


def nonchecker_sensitivity(df, reference):
    """Refit the non-checker model under alternative treatments of CHECKED_* labels."""
    scenarios = {
        "primary": lambda w: w,
        "exclude_checked_labels": lambda w: w[~w["label"].str.startswith("CHECKED_")],
        "recode_checked_half": lambda w: w.assign(
            belief=w["belief"].where(~w["label"].str.startswith("CHECKED_"), 0.5)
        ),
    }
    rows = []
    for name, prepare in scenarios.items():
        d = prepare(df)
        res = contrast_table(d, "belief", "stance")
        res = res[(res["cluster"] == "pair")].copy()
        res["scenario"] = name
        rows.append(res)
    out = pd.concat(rows, ignore_index=True)
    # Report the scenarios beside the primary estimate for each factor.
    wide = out.pivot_table(
        index=["sample", "factor"],
        columns="scenario",
        values=["estimate", "ci_low", "ci_high", "n_obs"],
        aggfunc="first",
    )
    wide.columns = [f"{stat}_{scen}" for stat, scen in wide.columns]
    wide = wide.reset_index().merge(
        reference[reference["cluster"] == "pair"][
            ["sample", "factor", "p", "p_holm"]
        ],
        on=["sample", "factor"],
        how="left",
    )
    return wide


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--out", type=Path, default=ROOT / "reports/camera_ready")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    raw = pd.read_csv(args.repo / "results/main-gemini-3.7-flash/listeners.csv")
    assert len(raw) == 119808
    assert raw.pair_id.nunique() == 4992
    fh = raw[raw["layer"] == "first_hand"].copy()
    assert len(fh) == 59904
    fh["go"] = (fh["decision"] == "GO").astype(float)
    fh["belief"] = pd.to_numeric(fh["belief"], errors="coerce")

    valid = fh[fh["judgment_status"] == "valid"].copy()
    valid_mentions = valid[valid["belief"].notna()].copy()
    assert len(valid) == 59791 and len(valid_mentions) == 59598
    skips = valid_mentions[valid_mentions["decision"] == "SKIP"].copy()
    checkers = valid_mentions[valid_mentions["decision"] == "GO"].copy()
    assert len(skips) == 17604 and len(checkers) == 41994
    assert len(skips) + len(checkers) == len(valid_mentions)

    checking = contrast_table(fh, "go", "checking")
    stance = contrast_table(skips, "belief", "stance")
    stance_checkers = contrast_table(checkers, "belief", "stance")
    gaps = conditional_gaps(valid_mentions)
    sens = nonchecker_sensitivity(skips, stance)

    # The balanced-design adjusted checking contrasts equal the published raw
    # contrasts. Guard against a coding or filter drift.
    published = pd.read_csv(args.repo / "reports/camera_ready/checking.csv")
    for row in checking[checking["cluster"] == "pair"].itertuples(index=False):
        if row.factor == "closeness_by_reliability":
            continue
        ref = published[
            (published["model"] == row.sample) & (published["factor"] == row.factor)
        ].iloc[0]
        np.testing.assert_allclose(row.raw_diff, ref["diff_pp"], atol=1e-9)
    assert len(checking) == 36 and len(stance) == 36 and len(stance_checkers) == 36
    assert len(gaps) == 6 and len(sens) == 18

    checking.to_csv(args.out / "checking_effects.csv", index=False, float_format="%.6f")
    stance.to_csv(args.out / "nonchecker_stance.csv", index=False, float_format="%.6f")
    stance_checkers.to_csv(args.out / "checker_stance.csv", index=False, float_format="%.6f")
    gaps.to_csv(args.out / "conditional_gaps.csv", index=False, float_format="%.6f")
    sens.to_csv(args.out / "nonchecker_sensitivity.csv", index=False, float_format="%.6f")

    meta = {
        "source": "results/main-gemini-3.7-flash/listeners.csv",
        "first_hand_rows": int(len(fh)),
        "valid_first_hand_calls": int(len(valid)),
        "valid_mentions_first_hand": int(len(valid_mentions)),
        "first_hand_checkers_valid_mentions": int(len(checkers)),
        "first_hand_noncheckers_valid_mentions": int(len(skips)),
        "invalid_first_hand_calls": int(len(fh) - len(valid)),
        "omitted_first_hand_valid_calls": int(len(valid) - len(valid_mentions)),
        "checking_model": "OLS linear probability model; y=GO; centered cue indicators (high - low); truth, artist, and Qwen fixed effect when pooled",
        "stance_model": "OLS; y=belief (0, 0.5, 1); same covariates, restricted to valid mentions by logged decision",
        "centering": "each cue is (high == 1) - 0.5, so coefficients equal high minus low differences",
        "clusters": "both pair_id and model x cell_id x layout_id reported; Holm applied separately within each sample x cluster type x outcome",
        "multiplicity": "Holm across the six trait contrasts within each sample x cluster_type x outcome",
        "ci": "two-sided normal 95% using cluster-robust standard errors with finite-sample correction",
    }
    (args.out / "formal_outcomes.json").write_text(
        json.dumps(meta, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(meta, indent=2))
    print("\nNon-checker stance: pair-clustered estimates (support points)")
    print(
        stance[stance["cluster"] == "pair"][
            ["sample", "factor", "estimate", "ci_low", "ci_high", "p", "p_holm", "raw_high", "raw_low"]
        ].to_string(index=False)
    )
    print("\nChecking: pair-clustered estimates (percentage points)")
    print(
        checking[checking["cluster"] == "pair"][
            ["sample", "factor", "estimate", "ci_low", "ci_high", "p", "p_holm", "raw_diff"]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
