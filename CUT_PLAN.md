# Cut plan: 13 pages to ~7

**Status: EXECUTED 2026-12-30.** Parts 1-3 are done. Result: 13 pages to 9, main text
6,401 to 5,531 words, with a 6-page supplement in its own file. The 7-page target was
not reached; see the QC log entry "Cut plan executed" for what happened and what the
last two pages would now cost.

Target, from the verified guideline: Original Paper, "Up to 7 pages; this is
approx. 5,000 words. excluding figures".

Current: 13 pages, 6,401 words of main text (Introduction through Conclusion),
7 figures, 5 main-text tables.

Needed: **−1,401 words** and roughly **−4 pages** of float space.

---

## Part 1 — Figures: 7 in main text, to 4, none full width

Five of the seven figures span the full text width. In a two-column layout that is
where the pages are going, so the plan attacks width before it attacks count.

| Figure | Now | Proposal | Why |
|---|---|---|---|
| `fig:accuracy` | 1-col | **keep as is** | The headline result. Untouchable. |
| `fig:confidence` (H2) | 1-col | **keep as is** | Core finding, already cheap. |
| `fig:interface_vs_global` (H1) | full width | **narrow to 1-col**; companion "directly measured" panel to Supp. Fig. S4 | H1 is a headline claim and keeps its figure. The second panel is corroboration of the measure, not the finding. |
| `fig:leakage` (H3 + H4) | full width | **split**: keep the left panel (difference-in-differences) as 1-col; right panel (H4 covariates) to Supp. Fig. S5 | The DiD is the paper's central pre-registered test. The covariate scatter is the H4 material the paper already calls exploratory. |
| `fig:arrangement_validation` | full width | **to Supp. Fig. S1** | A validation of the measure, not a result. Travels with the Methods text that explains it. |
| `fig:dataset` | full width | **to Supp. Fig. S2** | Descriptive. Release dates against cutoffs are already in `tab:composition` and the supplementary table. |
| `fig:homology` (H5) | full width | **to Supp. Fig. S3** | H5 is a null with intervals spanning zero. One sentence carries it. |

Net: full-width figures **5 to 0**, main-text figures **7 to 4**.
Estimated saving: **2.0–2.5 pages**.

## Part 2 — Tables: 5 in main text, to 3

| Table | Now | Proposal | Why |
|---|---|---|---|
| `tab:results` | full width, 11 rows | **keep** | The headline accuracy table. |
| `tab:composition` | 1-col, 12 rows | **keep** | Compact, and carries the training-window homology measurement. |
| `tab:arms` | 1-col, 5 rows | **fold into prose** | Five rows restating what two sentences say. The templates-off rationale stays in the text. |
| `tab:dataset` | **full width, 14 rows** | **delete from main text** | Largest single win. It lists Set A with ten columns; the supplementary table already lists all 29 with eleven, including a `Set` column. Move its two unique columns (`Method`, `Iface res.`) into `tab:supp_dataset` and nothing is lost. |

Estimated saving: **0.8 page**.

## Part 3 — Prose: where the 1,401 words come from

| Section / subsection | Now | To | Saved | What moves |
|---|---|---|---|---|
| **Related Work** (whole section) | 262 | ~60 | **200** | Fold into the Introduction. A standalone Related Work is unusual for this journal; the "no benchmark addresses this class" claim is already in the Introduction and abstract. |
| Methods — Separating fold from arrangement accuracy | 436 | 180 | **256** | Definition stays. The validation walk-through goes to Supplementary Methods with Fig. S1. |
| Methods — Prediction protocol | 440 | 260 | **180** | ColabFold invocation, MSA settings, seed handling, hardware to Supplementary Methods. **The templates-off rationale stays in main text** — it is load-bearing for every accuracy claim. |
| Methods — Homology to training window | 214 | 120 | **94** | Procedure to supplementary; definition stays. |
| Results — H4, exploratory | 262 | 60 | **202** | Whole analysis to supplementary. The paper already states nothing here survives multiple-testing correction and reports it as exploratory; keep that sentence and a pointer. |
| Results — H5, prior homology | 168 | 90 | **78** | State the null, point to Fig. S3. |
| Results — H6, template search | 202 | 120 | **82** | Keep the finding, trim the mechanism narration. |
| Results — Unit of analysis (per-interface) | 158 | 70 | **88** | Robustness check to supplementary; keep the one-line result. |
| Results — Stoichiometry and sampling variability | 269 | 180 | **89** | Trim the stoichiometry rationale. **Keep the 9N4T seed finding in full** (two of five seeds pass, two of the three failures miss by under 0.005) — it qualifies the headline and must survive. |
| Results — A benchmark set of... | 244 | 180 | **64** | Overlaps Methods dataset construction and the tables. |
| **Conclusion** | 298 | 190 | **108** | Trim restatement of Results. |
| | | | **1,441** | |

Main text lands at **~4,960 words**, under the 5,000 guide.

---

## What must not be cut, at any page count

These are the parts that make the paper honest. If the page limit can only be met
by cutting one of them, the venue is wrong, not the paper.

- The **limitations list**, including the bullet stating AlphaFold 3 was not evaluated.
- Every **"we draw no conclusion from it"** and **"underpowered by design"** statement.
- The **9N4T seed-sensitivity finding** — it undercuts the headline, which is why it stays.
- **"Nothing in this section survives multiple-testing correction"**, wherever H4 ends up.
- The **Use of AI Assistance** disclosure.
- Every **confidence interval** that remains beside a point estimate. Intervals do not
  get dropped to save space while their point estimates stay.
- The **10RJ compute-failure note** — it must never read as a prediction failure.

## Expected result, stated honestly

| | Now | After |
|---|---|---|
| Pages | 13 | **~8–9** |
| Main text | 6,401 | ~4,960 |
| Figures in text | 7 (5 full width) | 4 (0 full width) |
| Tables in text | 5 | 3 |
| Supplementary | 1 table | 1 table, 5 figures, 3 methods subsections |

**This plan does not reach 7 pages, and I do not think it can without damage.**
It reaches roughly 8–9, of which about 1.2 pages are the 21 references.

Whether that is compliant depends on the guideline question that could not be
resolved: "7 pages ... approx. 5,000 words. excluding figures" can be read as
*figures are extra*, in which case ~4,960 words of main text conforms and this plan
is enough. If instead everything counts toward 7 formatted pages, the remaining gap
has to come from narrowing `tab:results`, cutting references, or compressing the
Methods further — and at that point the Methods stop being reproducible, which is
the one thing this paper is actually for.

**Resolve the page-counting question with the editorial office before executing
Part 1.** It changes how aggressive Part 1 needs to be, and the figure moves are
the most laborious part to undo.
