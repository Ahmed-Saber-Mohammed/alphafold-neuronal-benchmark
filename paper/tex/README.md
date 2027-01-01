# LaTeX manuscript

IEEE-style two-column format. **Pre-results draft — do not circulate or submit.**

## One file

`paper.tex` is the entire paper. **Copy or upload that one file and it compiles** — no
class file to install, no `\input` files, no figures, no `.bib` pass.

| File | What it is |
|---|---|
| `paper.tex` | the whole paper, self-contained |
| `references.bib` | optional — only if you switch to BibTeX (see below) |

The paper previously failed to build twice, both times because of an external
dependency: first `ieeeaccess.cls` (not bundled with TeX distributions), then the five
`\input` table files (not uploaded alongside `paper.tex`). Self-containment is now
enforced — `scripts/17_check_tex.py` fails if `\input`, `\includegraphics` or
`\bibliography` reappears.

## Compiling

```bash
cd paper/tex && tectonic -X compile paper.tex
```

or with any normal TeX installation:

```bash
cd paper/tex && pdflatex paper && pdflatex paper
```

(twice, so cross-references resolve). On Overleaf, upload `paper.tex` alone.

**Last build: 8 pages, 0 errors, 0 overfull boxes, 0 undefined references.** Verified by
compiling `paper.tex` by itself in an empty directory.

## The figures

Seven slots. **Three are already filled** and need no predictions:

```bash
.venv/bin/python scripts/19_make_data_figures.py
```

| Figure | What it shows | Needs predictions? |
|---|---|---|
| 1 | dataset composition, release dates vs both cutoffs | no |
| 2 | homology to the training window (the H5 result) | no |
| 3 | the arrangement measure recovering known errors | no |
| 4-7 | accuracy, interface vs global, confidence, leakage | **yes** |

Figure 3 is drawn from the rows the arrangement self-test actually computes, not from
numbers copied across, and the script refuses to draw it if that self-test fails.

All seven are `figure*` (spanning both columns) because each is a wide two-panel
figure; at `\columnwidth` every axis label would render at roughly half size.
Colours are slots 1-3 of a categorical palette validated for colour-vision
deficiency, and every series also carries a distinct marker or hatch, so the figures
survive greyscale printing.

## The tables

Five tables sit between these markers in `paper.tex`:

```
%% <<< GENERATED TABLES -- scripts/16_make_tex_tables.py -- DO NOT EDIT BY HAND
%% >>> END GENERATED TABLES
```

Every number in them is read from a data file; none is typed by hand. Regenerate after
any data change:

```bash
.venv/bin/python scripts/16_make_tex_tables.py
```

Never edit them by hand — the next regeneration overwrites the block, and a hand-edited
number is a number with no file behind it. Table 4 (accuracy) fills in automatically once
`results/table3_summary_by_arm.csv` exists.

## Checks

```bash
.venv/bin/python scripts/17_check_tex.py
```

verifies brace and environment balance, `\ref`→`\label`, `\cite`→`\bibitem`,
self-containment, the generated-table markers, and **17 numbers against the data files**
(set sizes, families, method counts, organisms, chain count, release dates, both homology
counts and both median identities). Before submission:

```bash
.venv/bin/python scripts/17_check_tex.py --submission-ready
```

which additionally fails while any `\awaiting{...}` result marker remains. There are
currently **12**; they render as loud red boxes so an unfinished draft cannot be mistaken
for a finished one.

## Author details

Edit **`paper/authors.json`**, never the block in `paper.tex`:

```bash
.venv/bin/python scripts/16_make_tex_tables.py
```

Name, e-mail and corresponding author are set. One placeholder remains — the
**department** — and the institution/city inferred from the e-mail domain should be
confirmed. Add a co-author by appending to `authors` in that file.

`scripts/17_check_tex.py --submission-ready` fails while any `REPLACE` value survives,
because a preprint byline cannot be corrected once posted. It also rejects a missing
corresponding author or a malformed address.

## Still to fill in

- **Department** in `paper/authors.json`, and whether a co-author should be listed.
- **The 12 result markers plus 4 figure slots** — they need the predictions.

## Bibliography

The references are inline (`thebibliography`), so `pdflatex` alone is enough. To switch
to BibTeX, delete that block and add:

```latex
\bibliographystyle{IEEEtran}
\bibliography{references}
```

The keys in `references.bib` match the inline `\bibitem` keys exactly. Note this
reintroduces an external dependency, and `scripts/17_check_tex.py` will flag it.

## IEEE Access styling

If you want true IEEE Access styling at submission, get `ieeeaccess.cls` from IEEE's
author kit, then restore `\history`, `\doi`, `\address`, `\corresp`,
`\markboth{...\headeretal...}`, `\titlepgskip`, `\EOD`, `\begin{keywords}`, and change
`\IEEEPARstart` back to `\PARstart`.
