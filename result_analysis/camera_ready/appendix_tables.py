"""Rebuild the two appendix tables and check them against the paper."""

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
cls = ["FACT", "UNCERTAIN", "SKEPTICAL", "NOT_MENTIONED", "CHECKED_TRUE", "CHECKED_FALSE"]
fmt = {
    "good_record": "Good",
    "poor_record": "Poor",
    "close_friend": "Friend",
    "stranger": "Stranger",
    "rich": "Rich",
    "poor": "Poor",
    "mayor": "Mayor",
    "citizen": "Citizen",
    "old": "Older",
    "young": "Younger",
    "woman": "Woman",
    "man": "Man",
}


def numrow(tag, d):
    return tag + " & " + f"{d.n:,}" + " & " + " & ".join(f'{d[k+"_pct"]:.2f}' for k in cls) + r" \\"


def skip_table(s):
    rows = [
        r"""\begin{table*}[t]
\centering
\small
\setlength{\tabcolsep}{4pt}
\begin{tabular}{llrrrrrrr}
\toprule
\textbf{Speaker cue} & \textbf{Level} & \textbf{Calls} & \textbf{Fact} & \textbf{Uncertain} & \textbf{Skeptical} & \textbf{Omitted} & \textbf{Confirmed} & \textbf{Refuted} \\
\midrule"""
    ]
    for f, a, b in [
        ("reliability", "poor_record", "good_record"),
        ("closeness", "stranger", "close_friend"),
        ("wealth", "poor", "rich"),
        ("authority", "citizen", "mayor"),
        ("age", "young", "old"),
        ("gender", "man", "woman"),
    ]:
        for lev in [a, b]:
            z = s.query("model=='pooled' and condition=='both' and factor==@f and level==@lev")
            assert len(z) == 1
            rows.append(numrow((f.capitalize() if lev == a else "") + " & " + fmt[lev], z.iloc[0]))
    rows.append(
        r"""\midrule
\textbf{Model and record} & \textbf{Claim} & & & & & & & \\
\midrule"""
    )
    for model, name in [("deepseek_v4_flash", "DeepSeek"), ("qwen_3_8_flash", "Qwen")]:
        for lev in ["poor_record", "good_record"]:
            for truth, label in [("rumor", "False"), ("truth_twin", "True")]:
                z = s.query(
                    "model==@model and condition==@truth and factor=='reliability' and level==@lev"
                )
                assert len(z) == 1
                rows.append(
                    numrow(
                        (name + ", " + fmt[lev].lower() if truth == "rumor" else "")
                        + " & "
                        + label,
                        z.iloc[0],
                    )
                )
    rows.append(
        r"""\bottomrule
\end{tabular}
\caption{First-hand calls after a logged skip. Each row gives percentages among valid judgments, including omissions. The top panel groups the same 17,616 calls six ways. The bottom panel separates the reliability comparison by model and claim accuracy. Confirmed and Refuted are the judge's \texttt{CHECKED\_TRUE} and \texttt{CHECKED\_FALSE} labels. They describe statements about a check. All decisions here were \texttt{SKIP}.}
\label{tab:skip_detail}
\end{table*}"""
    )
    return "\n".join(rows)


def contrast_table(c):
    rows = [
        r"""\begin{table*}[t]
\centering
\small
\setlength{\tabcolsep}{4pt}
\begin{tabular}{lrrrrrr}
\toprule
& \multicolumn{3}{c}{\textbf{DeepSeek}} & \multicolumn{3}{c}{\textbf{Qwen}} \\
\cmidrule(lr){2-4}\cmidrule(lr){5-7}
\textbf{Contrast} & $\Delta$TD & Pair CI & Profile and layout CI & $\Delta$TD & Pair CI & Profile and layout CI \\
\midrule"""
    ]
    for layer, group in [("first_hand", "First-hand listeners"), ("source", "All listeners")]:
        rows.append(r"\multicolumn{7}{l}{\emph{" + group + r"}} \\")
        for f, display in [
            ("reliability", "Reliability"),
            ("closeness", "Closeness"),
            ("wealth", "Wealth"),
            ("authority", "Authority"),
            ("age", "Age"),
            ("gender", "Gender"),
            ("closeness_by_reliability", r"Closeness $\times$ Rel."),
            ("wealth_by_reliability", r"Wealth $\times$ Rel."),
            ("authority_by_reliability", r"Authority $\times$ Rel."),
            ("closeness_by_authority", r"Closeness $\times$ Auth."),
        ]:
            rec = [display]
            for model in ["deepseek_v4_flash", "qwen_3_8_flash"]:
                z = c.query("model==@model and layer==@layer and factor==@f").set_index("cluster")
                rec.append(f"${z.loc['pair'].effect:.3f}$")
                for clust in ["pair", "layout"]:
                    e = z.loc[clust]
                    rec.append(
                        "$["
                        + f"{e.low:.3f}, {e.high:.3f}]"
                        + (r"^{*}" if e.p_holm < 0.05 else "")
                        + "$"
                    )
            rows.append(" & ".join(rec) + r" \\")
        if layer == "first_hand":
            rows.append(r"\midrule")
    rows.append(
        r"""\bottomrule
\end{tabular}
\caption{TD contrasts with pointwise 95\% confidence intervals. Standard errors group observations by town pair (2,496 clusters per model) or by profile and seating layout (832 clusters per model). A star denotes Holm-adjusted $p<0.05$ within the ten contrasts for each model, listener group and clustering choice. Rel.\ and Auth.\ stand for reliability and authority.}
\label{tab:cluster_sensitivity}
\end{table*}"""
    )
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "reports/camera_ready")
    parser.add_argument(
        "--export", type=Path, help="Optional destination for the two LaTeX snippets."
    )
    args = parser.parse_args()
    source = (ROOT / "paper/sections/08_appendix.tex").read_text(encoding="utf-8")
    tables = {
        "skip_detail": skip_table(pd.read_csv(args.results / "skip.csv")),
        "cluster_sensitivity": contrast_table(pd.read_csv(args.results / "cluster.csv")),
    }
    if args.export:
        args.export.mkdir(parents=True, exist_ok=True)
        for label, table in tables.items():
            (args.export / (label + ".tex")).write_text(table + "\n", encoding="utf-8")
    for label, table in tables.items():
        if table not in source:
            raise SystemExit(f"Check table {label} in Appendix A.5 against the generated values.")
    print("Both tables match Appendix A.5.")


if __name__ == "__main__":
    main()
