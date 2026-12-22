# Do Agents Look for Truth or Comfort?

[Read the camera-ready paper](main.pdf) · [Download the overview figure](figures/overview.pdf) · [Reproduce the additional analyses](../result_analysis/camera_ready/README.md)

Edit [main.tex](main.tex), [sections/](sections/), [references.bib](references.bib) and the figure sources. The paper has seven pages of main text including the two figures and the Ethical Statement. References start on page 7. The full PDF has 14 pages including the appendices and reproducibility checklist.

## Build the paper

Run these commands from the repository root with Python 3.11+, latexmk, pdfLaTeX and BibTeX. The checked-in AAAI style and bibliography files belong in this directory.

```sh
(cd paper && latexmk -pdf -halt-on-error main.tex)
python3 scripts/flatten_paper.py
(cd paper && latexmk -pdf -halt-on-error submission_single.tex)
```

[submission_single.tex](submission_single.tex) is generated from the same sources. It embeds the sections, the TikZ overview and the checklist. Keep the AAAI files, `references.bib` and `figures/price_sweep.pdf` alongside it in their existing locations. Rebuild [submission_single.pdf](submission_single.pdf) after source changes.

## Figures

- Figure 1 uses [alder-creek.tex](figures/alder-creek.tex) directly. To export a standalone PDF, run `cd paper/figures && pdflatex -halt-on-error overview.tex` from the repository root.
- Figure 2 uses [price_sweep.pdf](figures/price_sweep.pdf). Its [source](figures/price_sweep.tex) and [fare data](figures/price_sweep_data.csv) are in the same directory.

See the [writing and analysis handoff](../docs/09_writing_and_analysis_handoff.md) and the [related-work comparison](../docs/10_related_work.md) for earlier project notes.
