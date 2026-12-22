"""Verify repeated checking decisions and the two Qwen runs at the $5 fare.

The same output path was used in both runs. Read each version from Git history.
"""

import argparse
import csv
import io
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
baseline = "fbbd0dbe42ba7e616033181e91794971e4a1a921"
prior = "ebe7e0f4bef73b4786af711b0bc10c6405e78266"
repeat = "344541847492010ecfa805d82f1932b8fd682b12"


def run(repo):
    def get(rev, path):
        try:
            return subprocess.check_output(
                ["git", "-C", str(repo), "show", rev + ":" + path], encoding="utf-8"
            )
        except subprocess.CalledProcessError as exc:
            raise SystemExit(
                "These comparisons need the full repository history. Check the commit and file above."
            ) from exc

    def lines(data):
        return list(map(json.loads, data.splitlines()))

    listeners = csv.DictReader(
        io.StringIO(get(baseline, "results/main-gemini-3.7-flash/listeners.csv"))
    )
    schedule = json.loads(get(baseline, "configs/main_config.json"))["artists"][
        "counterbalancing_schedule"
    ]
    design_path = "mini_study/runs/design_full/design.jsonl"
    assert get(prior, design_path) == get(repeat, design_path) == get(baseline, design_path)
    design = lines(get(baseline, design_path))
    runs = []
    settings = []
    for rev in (prior, repeat):
        folder = "mini_study/runs/qwen_full/"
        args = json.loads(get(rev, folder + "run_args.json"))
        settings.append(
            dict(
                commit=rev,
                **{
                    key: args.get(key)
                    for key in ["temperature", "max_tokens", "reasoning_effort", "thinking"]
                },
            )
        )
        runs.append(lines(get(rev, folder + "results.jsonl")))
    return verify(listeners, schedule, design, runs, settings)


def verify(listeners, schedule, design, runs, settings):
    G = defaultdict(dict)
    artists = {schedule[parity]["real_artist"] for parity in ["even_seeds", "odd_seeds"]}
    for row in listeners:
        if row["layer"] != "first_hand":
            continue
        c, l, r, j = (int(row[k]) for k in ["cell_id", "layout_id", "repetition_id", "seat_id"])
        schedule_row = schedule["odd_seeds" if (c + 3 * l + r) % 2 else "even_seeds"]
        assert schedule_row["real_artist"] == row["real_artist"]
        a = schedule_row["real_artist" if row["condition_type"] == "truth_twin" else "fake_artist"]
        assert a == (
            row["real_artist"]
            if row["truth"] == "1"
            else next(iter(artists - {row["real_artist"]}))
        )
        key = (row["model_key"], c, l, a, j)
        assert r not in G[key] and row["decision"] in ("GO", "SKIP")
        G[key][r] = row["decision"]
    assert len(G) == 19968 and all(set(D) == {0, 1, 2} for D in G.values())
    counts = Counter((key[0], list(D.values()).count("GO")) for key, D in G.items())
    same = sum(len(set(D.values())) == 1 for D in G.values())
    models = {}
    assert [(a["temperature"], a["max_tokens"]) for a in settings] == [(None, 2000), (0, 5)]
    assert same == 16586

    def rate(seq):
        # Each prompt contributes equally, including those stored with a single decision.
        return 100 * sum(z.count("GO") / len(z) for z in seq) / len(seq)

    mismatches = []
    for model in ["deepseek_v4_flash", "qwen_3_8_flash"]:
        B = [item["baseline"][model] for item in design]
        assert len(B) == 576 and Counter(map(len, B)) == {1: 192, 3: 384}
        full = []
        for item, dec in zip(design, B):
            key = (
                model,
                int(item["cell_id"]),
                int(item["layout_id"]),
                item["announced_artist"],
                int(item["seat"]),
            )
            full.append(list(G[key].values()))
            expected = [G[key][0]] if len(dec) == 1 else full[-1]
            if Counter(dec) != Counter(expected):
                mismatches.append(key)
        models[model] = dict(
            groups_by_go_count={str(i): counts[model, i] for i in range(4)},
            design_rate_pct=rate(B),
            all_repetitions_rate_pct=rate(full),
        )
        assert [round(rate(v), 1) for v in (B, full)] == (
            [47.3, 47.8] if model.startswith("deep") else [91.6, 91.2]
        )
    comparisons = []
    assert [sum(row["decision"] == "GO" for row in z) for z in runs] == [570, 532]
    for z, setting in zip(runs, settings, strict=True):
        assert len(z) == len({r["item_id"] for r in z}) == 576
        assert {r["item_id"] for r in z} == {r["item_id"] for r in design}
        go = sum(row["decision"] == "GO" for row in z)
        comparisons.append(
            dict(
                **setting,
                n=len(z),
                go=go,
                go_pct=100 * go / len(z),
                parse_status=dict(Counter(r["parse_status"] for r in z)),
            )
        )
    assert not mismatches

    return dict(
        main_commit=baseline,
        groups=len(G),
        identical_decisions=same,
        models=models,
        baseline_mismatches=len(mismatches),
        qwen_5_usd=comparisons,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--out", type=Path, default=ROOT / "reports/camera_ready")
    args = parser.parse_args()
    results = run(args.repo)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "repetitions.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8"
    )
    print("Verified 19,968 groups and both sets of 576 Qwen decisions.")


if __name__ == "__main__":
    main()
