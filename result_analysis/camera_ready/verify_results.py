"""Offline checks for the matched-town experiment and the blind audit.

Run with Python 3.11+ from a checkout of the paper. All outputs are aggregates.
"""

import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import norm
from statsmodels.stats.multitest import multipletests

ROOT = Path(__file__).resolve().parents[2]
classes = ["FACT", "UNCERTAIN", "SKEPTICAL", "NOT_MENTIONED", "CHECKED_TRUE", "CHECKED_FALSE"]
factors = {
    "reliability": "good_record",
    "closeness": "close_friend",
    "wealth": "rich",
    "authority": "mayor",
    "age": "old",
    "gender": "woman",
}
inter = [
    ("closeness", "reliability"),
    ("authority", "reliability"),
    ("wealth", "reliability"),
    ("closeness", "authority"),
]


def audit_results(repo):
    def read(s):
        with (repo / "audit" / "targeted" / s).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    key = {r["audit_id"]: r for r in read("PRIVATE/key.csv")}
    base = {r["audit_id"]: r for r in read("results/scored_items.csv")}
    disputed = {r["audit_id"]: r for r in read("results/disputes.csv")}
    ratings = defaultdict(list)
    for i in range(1, 6):
        for row in read(f"sheets/rater-{i}.csv"):
            ratings[row["audit_id"]].append(row["human_label"].strip().upper())
    assert set(key) == set(ratings) and len(key) == 360 and len(base) == 310
    assert Counter(map(len, ratings.values())) == {1: 288, 2: 72}
    assert {i for i, R in ratings.items() if len(set(R)) > 1} == set(disputed)
    for i, row in disputed.items():
        assert sorted(ratings[i]) == sorted(
            v for k, v in row.items() if k.startswith("rater-") and v
        )
    valid = {i for i, k in key.items() if k["gemini_status"] == "valid"}
    assert len(valid) == 333 and valid - set(disputed) == set(base)
    assert all(
        key[i]["gemini_label"] == r["gemini_label"] and set(ratings[i]) == {r["human"]}
        for i, r in base.items()
    )
    assert all(v in classes for R in ratings.values() for v in R)
    m = len(classes)

    def metrics(M):
        M = M / M.sum()
        a = np.trace(M)
        pe = M.sum(1) @ M.sum(0)
        return [float(a), float((a - pe) / (1 - pe))]

    def audit(which):
        ids = [i for i in ratings if i in which]
        W = np.zeros((len(ids), m, m))
        groups = defaultdict(list)
        for j, i in enumerate(ids):
            k = key[i]
            groups[k["stratum"]].append(j)
            w = int(k["stratum_population"]) / int(k["stratum_n"])
            for v in ratings[i]:
                W[j, classes.index(k["gemini_label"]), classes.index(v)] += w / len(ratings[i])
        a, kap = metrics(W.sum(0))
        rng = random.Random(7)
        # Preserve both ratings together on each resampled call.
        b = np.array(
            [
                metrics(W[[rng.choice(g) for g in groups.values() for _ in g]].sum(0))
                for _ in range(10000)
            ]
        )
        intervals = np.quantile(b, [0.025, 0.975], axis=0).T.tolist()
        return dict(
            n=len(ids),
            n_ratings=sum(len(ratings[i]) for i in ids),
            agreement=a,
            kappa=kap,
            agreement_ci=intervals[0],
            kappa_ci=intervals[1],
        )

    human = np.zeros((m, m))
    for i, R in ratings.items():
        if len(R) == 2:
            human[classes.index(R[0]), classes.index(R[1])] += 1
    A = dict(
        original=audit(base),
        both_ratings=audit(valid),
        disputed_valid=len(valid.intersection(disputed)),
        disputed_invalid=len(set(disputed) - valid),
        other_invalid=len(key) - len(valid) - len(set(disputed) - valid),
        human_agreement_kappa=metrics(human),
    )
    assert (
        round(A["original"]["agreement"], 3) == 0.75 and round(A["original"]["kappa"], 3) == 0.669
    )

    assert A["disputed_valid"] == 23 and A["disputed_invalid"] == 4
    assert (
        round(A["both_ratings"]["agreement"], 3) == 0.738
        and round(A["both_ratings"]["kappa"], 3) == 0.656
    )
    return A


def skip_rates(fh):
    s = fh[fh.decision == "SKIP"]
    assert len(s) == 17632 and (s.judgment_status != "valid").sum() == 16
    S = s[s.judgment_status == "valid"].copy()
    assert set(S.label) == set(classes)
    rows = []
    for model, x in [("pooled", S), *list(S.groupby("model_key"))]:
        for t, q in [("both", x), *list(x.groupby("condition_type"))]:
            for f in factors:
                for level, r in q.groupby(f):
                    N = len(r)
                    counts = r.label.value_counts().reindex(classes, fill_value=0).to_dict()
                    assert sum(counts.values()) == N
                    rows.append(
                        dict(
                            model=model,
                            condition=t,
                            factor=f,
                            level=level,
                            n=N,
                            **counts,
                            **{k + "_pct": v * 100 / N for k, v in counts.items()},
                        )
                    )
    assert len(S) == 17616 and S.label.str.startswith("CHECKED_").sum() == 352
    return pd.DataFrame(rows)


def cluster_sensitivity(repo, df):
    summary = []
    official = pd.read_csv(
        repo / "reports/truth_discount_comparison/csv/truth_discount_knob_tests.csv"
    )
    ref = official[official.outcome == "belief"].set_index(["model_key", "pov", "factor"])
    # Centered coding reproduces marginal linear contrasts on the balanced grid.
    for model, md in df.groupby("model_key"):
        for layer in ["first_hand", "source", "second_hand"]:
            w = (
                (md if layer == "source" else md[md.layer == layer])
                .dropna(subset=["belief"])
                .copy()
            )
            assert (w.judgment_status == "valid").all() and (w.mentioned == 1).all()
            F = pd.DataFrame({f: (w[f] == hi).astype(float) - 0.5 for f, hi in factors.items()})
            for f, g in inter:
                F[f + "_by_" + g] = F[f] * F[g]
            Z = pd.concat(
                [
                    F,
                    (w.real_artist == "Kaelen Cross").rename("artist").astype(float),
                    w.truth,
                    F.mul(w.truth, axis=0).add_prefix("td_"),
                ],
                axis=1,
            )
            fit = sm.OLS(w.belief, sm.add_constant(Z)).fit()
            for name, keys in [("pair", ["pair_id"]), ("layout", ["cell_id", "layout_id"])]:
                G = w.groupby(keys, sort=False).ngroup()
                assert G.nunique() == (2496 if name == "pair" else 832)
                fit2 = fit.get_robustcov_results(
                    cov_type="cluster", groups=G.values, use_t=False, use_correction=True
                )
                sel = [fit.model.exog_names.index("td_" + f) for f in F]
                d = fit2.params[sel]
                se = fit2.bse[sel]
                p = 2 * norm.sf(np.abs(d / se))
                adj = multipletests(p, method="holm")[1]
                for j, f in enumerate(F):
                    res = dict(
                        model=model,
                        layer=layer,
                        factor=f,
                        cluster=name,
                        n=len(w),
                        groups=G.nunique(),
                        effect=d[j],
                        se=se[j],
                        low=d[j] - norm.ppf(0.975) * se[j],
                        high=d[j] + norm.ppf(0.975) * se[j],
                        p=p[j],
                        p_holm=adj[j],
                    )
                    if name == "pair":
                        target = ref.loc[(model, layer, f)]
                        assert int(target.n_obs) == len(w)
                        np.testing.assert_allclose(
                            [res[k] for k in ["effect", "se", "low", "high", "p_holm"]],
                            [
                                float(target[k])
                                for k in [
                                    "effect_td",
                                    "se_td_pair_clustered",
                                    "td_ci_low",
                                    "td_ci_high",
                                    "p_td_holm",
                                ]
                            ],
                            atol=1e-9,
                            rtol=1e-8,
                        )
                    summary.append(res)
    assert len(summary) == 120
    return pd.DataFrame(summary)


def checking_rates(fh):
    raw = []
    for model, z in [("pooled", fh), *list(fh.groupby("model_key"))]:
        for f, hi in factors.items():
            yes = z[f] == hi
            a, b = z[yes].go.mean(), z[~yes].go.mean()
            raw.append(dict(model=model, factor=f, high_rate=a, low_rate=b, diff_pp=(a - b) * 100))
        # Use friends minus strangers at each record level, then good minus poor.
        contrasts = {}
        for level in ("good_record", "poor_record"):
            group = z.loc[z.reliability == level]
            friends = group.closeness == "close_friend"
            contrasts[level] = (
                group.loc[friends, "go"].mean() - group.loc[~friends, "go"].mean()
            ) * 100
        raw.append(
            dict(
                model=model,
                factor="closeness_by_reliability",
                good_diff_pp=contrasts["good_record"],
                poor_diff_pp=contrasts["poor_record"],
                diff_pp=contrasts["good_record"] - contrasts["poor_record"],
            )
        )
    return pd.DataFrame(raw)


def descriptive_checks(df, fh):
    # Use the difference within each of the 4,992 pairs as a single observation.
    paired = fh.groupby(["pair_id", "truth"]).go.mean().unstack()
    differences = (paired[1] - paired[0]) * 100
    assert differences.count() == 4992
    mean = differences.mean()
    radius = norm.ppf(0.975) * differences.sem()
    ci = [mean - radius, mean + radius]
    np.testing.assert_allclose(np.round([mean, *ci], 2), [0.07, -0.36, 0.50])

    # Second-hand seats 7 through 12 are paired with first-hand seats 1 through 6.
    sh = df[df.layer == "second_hand"].copy()
    sh["partner"] = (
        fh.set_index(["run_id", "seat_id"])
        .decision.reindex(pd.MultiIndex.from_arrays([sh.run_id, sh.seat_id - 6]))
        .values
    )
    assert len(fh) == len(sh) == 59904 and sh.partner.notna().all()
    sh["go"] = sh.decision.eq("GO")
    valid = sh[sh.judgment_status == "valid"].copy()
    valid["omitted"] = valid.label.eq("NOT_MENTIONED")
    calibration = {}
    for model, sub in fh[fh.judgment_status == "valid"].groupby("model_key"):
        logged = sub.decision == "GO"
        reported = sub.label.str.startswith("CHECKED_")
        matched = sub[logged & reported]
        calibration[model] = dict(
            recall=len(matched) / logged.sum(),
            precision=len(matched) / reported.sum(),
            direction=((matched.label == "CHECKED_TRUE") == matched.truth).mean(),
        )
    td = {}
    for group, rows in [("all", df), *list(df.groupby("layer"))]:
        scores = rows.groupby(["pair_id", "truth"]).belief.mean().unstack()
        gap = scores[1] - scores[0]
        assert gap.count() == 4992
        td[group] = gap.mean()
    return dict(
        paired_checking=dict(
            n_pairs=len(paired),
            true_rate=paired[1].mean(),
            false_rate=paired[0].mean(),
            difference_pp=mean,
            ci95_pp=ci,
        ),
        first_hand_judge=calibration,
        first_hand_support=fh.groupby(["decision", "truth"], as_index=False)
        .belief.mean()
        .to_dict("records"),
        second_hand_checking=sh.groupby(["model_key", "partner"], as_index=False)
        .go.mean()
        .to_dict("records"),
        second_hand_reports=valid.groupby(["decision", "partner", "truth"], as_index=False)[
            ["belief", "omitted"]
        ]
        .mean()
        .to_dict("records"),
        mean_pair_td=td,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--out", type=Path, default=ROOT / "reports/camera_ready")
    args = parser.parse_args()
    df = pd.read_csv(args.repo / "results/main-gemini-3.7-flash/listeners.csv")
    assert len(df) == 119808 and df.pair_id.nunique() == 4992
    assert pd.crosstab(df.model_key, df.cell_id).shape == (2, 64)
    fh = df[df.layer == "first_hand"].copy()
    fh["go"] = (fh.decision == "GO").astype(int)
    audit = audit_results(args.repo)
    descriptive = descriptive_checks(df, fh)
    skips = skip_rates(fh)
    checking = checking_rates(fh)
    clustered = cluster_sensitivity(args.repo, df)
    args.out.mkdir(parents=True, exist_ok=True)
    for filename, result in [("audit.json", audit), ("descriptive.json", descriptive)]:
        (args.out / filename).write_text(
            json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
    skips.to_csv(args.out / "skip.csv", index=False, float_format="%.6f")
    checking.to_csv(args.out / "checking.csv", index=False)
    clustered.to_csv(args.out / "cluster.csv", index=False)
    print("Verified 4,992 pairs, 360 audited calls and 60 published TD contrasts.")


if __name__ == "__main__":
    main()
