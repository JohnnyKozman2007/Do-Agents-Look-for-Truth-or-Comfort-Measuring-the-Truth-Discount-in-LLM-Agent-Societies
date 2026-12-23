"""Check the skip tables and bound the sensitivity of first-hand TD estimates.

Read only existing inputs. The output contains aggregates without identifiers.
"""

import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
scores = {
    "FACT": 1,
    "CHECKED_TRUE": 1,
    "UNCERTAIN": 0.5,
    "SKEPTICAL": 0,
    "CHECKED_FALSE": 0,
    "NOT_MENTIONED": None,
}


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def key(row):
    return row["run_id"], int(row["seat_id"])


def summary(rows):
    labels = Counter(row["label"] for row in rows)
    total = len(rows)
    values = [float(row["belief"]) for row in rows if row["belief"]]
    full = labels["FACT"] + labels["CHECKED_TRUE"]
    assert len(values) == total - labels["NOT_MENTIONED"]
    assert full == values.count(1.0)
    return dict(
        valid=total,
        mentioned=len(values),
        mean_support=sum(values) / len(values),
        counts={k: labels[k] for k in scores},
        percent={k: 100 * labels[k] / total for k in scores},
        score_one=full,
        score_one_pct=100 * full / total,
    )


def check_tables(directory, valid):
    """Validate the numeric cells in the two manuscript tables."""
    labels = ("FACT", "UNCERTAIN", "SKEPTICAL", "NOT_MENTIONED", "CHECKED_TRUE", "CHECKED_FALSE")

    def values(rows):
        h = summary(rows)
        return [f"{len(rows):,}"] + [f"{h['percent'][k]:.2f}" for k in labels]

    def body(filename, name):
        text = (
            (directory / filename)
            .read_text(encoding="utf-8")
            .split(r"\label{tab:" + name + "}", 1)[0]
        )
        return text.rsplit(r"\begin{tabular}", 1)[1].split(r"\end{tabular}", 1)[0].splitlines()

    short = [
        re.findall(r"[0-9]+[,.][0-9]+", line)
        for line in body("05_results.tex", "skip")
        if "&" in line and re.search(r"[0-9]+[,.][0-9]+", line)
    ]
    assert len(short) == 7 and all(len(row) == 2 for row in short)
    long = [
        re.findall(r"[0-9]+\.[0-9]+|[0-9][0-9,]*", line)
        for line in body("08_appendix.tex", "skip_detail")
        if re.search(r"& [\d,]+ &", line)
    ]
    expected = []
    for field, levels in [
        ("reliability", ("poor_record", "good_record")),
        ("closeness", ("stranger", "close_friend")),
        ("wealth", ("poor", "rich")),
        ("authority", ("citizen", "mayor")),
        ("age", ("young", "old")),
        ("gender", ("man", "woman")),
    ]:
        for level in levels:
            expected.append(values([r for r in valid if r[field] == level]))
    for i in range(2):
        assert expected[i] == [row[i] for row in short[-1:] + short[:-1]]
    for model in sorted({r["model_key"] for r in valid}):
        for level in ("poor_record", "good_record"):
            for t in ("0", "1"):
                expected.append(
                    values(
                        [
                            r
                            for r in valid
                            if r["model_key"] == model
                            and r["reliability"] == level
                            and r["truth"] == t
                        ]
                    )
                )
    assert len(long) == 20 and long == expected
    return {"table_1": sum(map(len, short)), "table_10": sum(map(len, long))}


def audit_summary(name, sub, lookup, ratings):
    calls = [r for r in sub if key(r) in lookup]
    group = Counter(h for r in calls for h in ratings[lookup[key(r)]])
    return dict(
        group=name,
        population=len(sub),
        truth_counts=Counter(r["truth"] for r in sub),
        audited_calls=len(calls),
        audited_truth=Counter(r["truth"] for r in calls),
        ratings=sum(group.values()),
        human_labels=group,
    )


# For a fixed set of mentions, support differences and OLS coefficients are
# linear in the scores. Vary each eligible call independently at the endpoints.
# These deterministic ranges are not sampling intervals or corrected estimates.
def sensitivity(rows, weights):
    y = np.array([float(r["belief"]) for r in rows])
    touched = np.array(
        [r["decision"] == "SKIP" and r["label"].startswith("CHECKED_") for r in rows]
    )
    focus = (
        np.array([r["reliability"] == "good_record" and r["label"] == "CHECKED_TRUE" for r in rows])
        & touched
    )
    base = float(np.sum(weights * y))

    def span(mask, low, high):
        a = weights[mask] * (low - y[mask])
        b = weights[mask] * (high - y[mask])
        return [float(base + np.minimum(a, b).sum()), float(base + np.maximum(a, b).sum())]

    return dict(
        original=base,
        n_focus=int(focus.sum()),
        n_flagged=int(touched.sum()),
        focus_all_uncertain=float(base - 0.5 * weights[focus].sum()),
        focus_each_fact_or_uncertain=span(focus, 0.5, 1.0),
        flagged_each_0_to_1=span(touched, 0.0, 1.0),
    )


def score_bounds(repo, first, valid):
    out = {}
    mentions = [r for r in valid if r["belief"]]
    truth = np.array([int(r["truth"]) for r in mentions])
    weights = truth / truth.sum() - (1 - truth) / (1 - truth).sum()
    out["skipper_true_minus_false"] = sensitivity(mentions, weights)

    # Paired means count every complete pair once, unlike the unpaired SKIP gap.
    fh = [r for r in first if r["judgment_status"] == "valid" and r["belief"]]
    sizes = Counter((r["pair_id"], r["truth"]) for r in fh)
    assert len(sizes) == 4992 * 2 and len(set(x[0] for x in sizes)) == 4992
    weights = np.array(
        [(2 * int(r["truth"]) - 1) / sizes[r["pair_id"], r["truth"]] / 4992 for r in fh]
    )
    out["first_hand_paired_td"] = sensitivity(fh, weights)

    # Match the paper's first-hand regressions with centered treatment coding.
    levels = dict(
        reliability="good_record",
        closeness="close_friend",
        wealth="rich",
        authority="mayor",
        age="old",
        gender="woman",
    )
    interactions = [
        ("closeness", "reliability"),
        ("authority", "reliability"),
        ("wealth", "reliability"),
        ("closeness", "authority"),
    ]
    reference = {
        (r["model_key"], r["factor"]): float(r["effect_td"])
        for r in records(
            repo / "reports/truth_discount_comparison/csv/truth_discount_knob_tests.csv"
        )
        if r["pov"] == "first_hand" and r["outcome"] == "belief"
    }
    out["first_hand_td_contrasts"] = {}
    for model in sorted({r["model_key"] for r in fh}):
        group = [r for r in fh if r["model_key"] == model]
        f = {
            k: np.array([r[k] == hi for r in group], dtype=float) - 0.5 for k, hi in levels.items()
        }
        for a, b in interactions:
            f[a + "_by_" + b] = f[a] * f[b]
        truth = np.array([int(r["truth"]) for r in group])
        artist = np.array([r["real_artist"] == "Kaelen Cross" for r in group])
        X = np.column_stack(
            [np.ones(len(group)), *f.values(), artist, truth, *(col * truth for col in f.values())]
        )
        # X has full column rank. Each row of R^-1 Q^T gives the fixed
        # weights mapping call scores to an OLS coefficient.
        q, upper = np.linalg.qr(X, mode="reduced")
        assert np.all(np.abs(np.diag(upper)) > 1e-8)
        coef_weights = np.linalg.solve(upper, q.T)[-len(f) :]
        estimates = {}
        for factor, w in zip(f, coef_weights):
            result = sensitivity(group, w)
            assert abs(reference[model, factor] - result["original"]) < 1.0e-9
            estimates[factor] = result
        out["first_hand_td_contrasts"][model] = estimates

    return out


def run(repo, sections):
    source = repo / "results/main-gemini-3.7-flash/listeners.csv"
    audit = repo / "audit/targeted"
    blob = hashlib.sha1(b"blob %d\0" % source.stat().st_size + source.read_bytes()).hexdigest()
    assert blob == "27de06ac135b46d58920f6920387d99e6e76de7e", "Unexpected listener file"

    # Join the independent ratings at call level, retaining both ratings where available.
    lookup = {key(row): row["audit_id"] for row in records(audit / "PRIVATE/key.csv")}
    ratings = defaultdict(list)
    for sheet in sorted((audit / "sheets").glob("rater-*.csv")):
        for row in records(sheet):
            ratings[row["audit_id"]].append(row["human_label"].strip().upper())
    assert len(lookup) == 360 and set(lookup.values()) == set(ratings)
    assert sum(map(len, ratings.values())) == 432
    bakeoff = set()
    for item in records(repo / "audit/bakeoff_human_labels_100.csv"):
        run, seat = item["item_id"].rsplit("_seat_", 1)
        bakeoff.add((run, int(seat)))
    assert len(bakeoff) == 100 and not (bakeoff & lookup.keys())

    first, found = [], set()
    for count, row in enumerate(records(source), 1):
        k = key(row)
        if k in lookup or k in bakeoff:
            found.add(k)
        if row["layer"] != "first_hand":
            continue
        if row["judgment_status"] == "valid":
            assert scores[row["label"]] == (float(row["belief"]) if row["belief"] else None)
        first.append(row)
    assert count == 119808 and len(first) == 59904 and len(found) == 460
    assert len(set(map(key, first))) == len(first)
    skips = [r for r in first if r["decision"] == "SKIP"]
    valid = [r for r in skips if r["judgment_status"] == "valid"]
    flagged = [r for r in valid if r["label"] in ("CHECKED_TRUE", "CHECKED_FALSE")]
    assert (len(skips), len(valid), len(flagged)) == (17632, 17616, 352)
    out = dict(
        listener_blob=blob,
        total=count,
        first=len(first),
        skipped=len(skips),
        invalid=len(skips) - len(valid),
        valid=len(valid),
        flagged=len(flagged),
        overlaps_with_separate_bakeoff=len(set(map(key, flagged)) & bakeoff),
    )
    out["by_record"] = {}
    for level in ("poor_record", "good_record"):
        sub = [r for r in first if r["reliability"] == level]
        rates = summary([r for r in valid if r["reliability"] == level])
        rates["logged_go_pct"] = 100 * sum(r["decision"] == "GO" for r in sub) / len(sub)
        out["by_record"][level] = rates

    out["by_truth"] = {str(t): summary([r for r in valid if r["truth"] == str(t)]) for t in (0, 1)}

    out["checked_table_cells"] = check_tables(sections, valid)
    out["audit_of_flagged_calls"] = []
    for record in ("good_record", "poor_record"):
        for label in ("CHECKED_TRUE", "CHECKED_FALSE"):
            sub = [r for r in flagged if r["reliability"] == record and r["label"] == label]
            for model in ["all", *sorted({r["model_key"] for r in sub})]:
                group = sub if model == "all" else [r for r in sub if r["model_key"] == model]
                out["audit_of_flagged_calls"].append(
                    audit_summary([record, label, model], group, lookup, ratings)
                )

    out.update(score_bounds(repo, first, valid))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--out", type=Path, default=ROOT / "reports/camera_ready")
    args = parser.parse_args()
    result = run(args.repo, ROOT / "paper/sections")
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "skip_sensitivity.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print("Verified Tables 1 and 10 and 20 first-hand TD contrasts.")


if __name__ == "__main__":
    main()
