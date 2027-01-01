# PROJECT STATUS — latest work, what is missing, what comes next, and the setup

**Written 2026-12-30; AlphaFold 3 claims removed from the paper the same day.**
This is the operational companion to `HANDOFF.md`.
`HANDOFF.md` explains *what the project is and why*; this file answers four
questions: what was just done, what is missing from the paper, what to do next,
and what accounts and credentials the work depends on.

---

## PART 1 — THE ONE THING THAT MATTERS MOST

> ### Resolved 2026-12-30: the paper no longer claims an AlphaFold 3 benchmark.
>
> It used to. The AlphaFold 3 arm (`af3`) has **never been run** — zero predictions
> exist, and `predictions/` holds only the four ColabFold arms — yet the manuscript
> announced it in the title, abstract, keywords, contribution 1 and conclusion, listed
> arm A3 in Table I, and devoted two limitations bullets to constraints on it.
>
> **No automated check caught this, and none ever could.** `scripts/17
> --submission-ready` counts `\awaiting{}` placeholders, and a wholly absent arm
> leaves no placeholder behind. It passed before the fix and passes after it,
> identically. This is the limit of the whole QC approach: **the gates verify that
> claims are filled in, not that they are true.**
>
> **What was done:** fourteen edits removed AlphaFold 3 from every claim. §III-E and a
> new limitations bullet state that the study was designed with three model arms and
> reports two — the design history is preserved rather than quietly erased. Eleven
> AF3 mentions remain, all legitimate: introduction background, Peng *et al.* as a
> cited prior benchmark, the §III-E disclosure, the new limitation, the released-inputs
> note, and two bibliography entries. Full detail, including the table of all fourteen
> locations, is in the 2026-12-30 entry of `QC_AND_SUBMISSION.md`.
>
> **The part that is not resolved.** Running AlphaFold 3 is now optional and additive
> rather than a correction (Part 4, item 7). But the reason the error survived to the
> point of passing a submission gate is unchanged: nothing verifies that a claim has
> evidence behind it. The only defence is reading the manuscript against
> `data/not_attempted.csv` and the contents of `predictions/`, by hand. **That has now
> been done twice: once for AlphaFold 3, and once for every Results number** (Part 3,
> item 1), the second of which turned up ten corrections. Neither was found by a gate.

---

## PART 2 — LATEST WORK (what was completed on 2026-12-29 and 2026-12-30)

### Predictions

| Arm | Model | Templates | Seeds | Targets scored |
|-----|-------|-----------|-------|----------------|
| A1 `afm_v3` | AF-Multimer v2.3 | off | 1 | 28 |
| A2 `afm_v2` | AF-Multimer v2.2 | off | 1 | 28 |
| T `afm_v3_tmpl` | v2.3 | **on** | 1 | 10 |
| V `afm_v3_seeds` | v2.3 | off | **5** | 5 targets x 5 seeds = 25 models |
| A3 `af3` | AlphaFold 3 | — | — | **0 — never run, and no longer claimed** |

Total: 66 per-target scored pairs plus 25 per-seed models.

### Results obtained

**H1 — supported, and it is the paper's strongest finding.** Chains fold
correctly; assemblies are rotated wrongly. Median per-chain TM 0.934 (v2.2) and
0.876 (v2.3), while median inter-chain rotation error is 38.1 and 41.7 degrees.
In both arms 8 of 9 targets had every chain folded to TM >= 0.70, and 5 of those
8 were misplaced by more than 30 degrees. The window sweep (50/100/200-residue
windows at 0.61/0.85/1.29 A against 1.75 A whole-chain) localises the error to
the length scale a rigid-body explanation predicts.

**H3 — not supported.** Both models score far higher on pre-cutoff targets
(Set B median DockQ 0.435 and 0.652, vs 0.046 and 0.104 on Set A primary). But
the difference-in-differences isolating v2.3's extra exposure is
**0.008 [-0.014, 0.090]**. v2.3 holds a small edge everywhere, including where
neither model could have seen the answer. The Set A/Set B gap is better explained
by homology: 15/15 Set B targets had a close homologue in the training window
(median identity 0.994) against 7/14 in Set A (0.825).

**Sampling variability — the arm that reframed everything.** Median spread across
5 seeds is a reassuring 0.023, and the median is misleading:

| Target | DockQ range over 5 seeds | SD |
|---|---|---|
| 7ZA1 | 0.008–0.020 | 0.005 |
| 8EGW | 0.497–0.519 | 0.008 |
| 7MRS | 0.869–0.893 | 0.009 |
| **9N4T** | **0.076–0.350** | 0.097 |
| **10RJ** | **0.270–0.587** | 0.117 |

9N4T straddles the CAPRI acceptable threshold: only two of five seeds pass and
three fail, two of them (0.229, 0.226) by less than 0.005. Its success/failure
classification is partly determined by the random seed. The H3
estimate of 0.008 is **below the median seed-to-seed SD of 0.009** — we are not
measuring a small effect, we are below the noise floor.

**H6 — suggestive, underpowered.** Templates on vs off: paired difference 0.010
[-0.016, 0.777], p = 0.20. Split by prior homology: where a homologue existed,
gain 0.000; where none did, **0.405 [-0.002, 0.853]**. The direction leakage
predicts, and it vindicates disabling templates in the primary arms.

**H2 — works, fragile.** ipTM ROC-AUC 1.000 [1.000, 1.000]; pDockQ2 0.944/1.000.
The degenerate CI is a small-sample artefact (9 targets, 3–4 positives), stated
as such in the paper. Real finding: **zero confident failures, 2–3
under-confident successes** — the ipTM >= 0.80 gate would discard most usable
models here.

**H4 — null.** Nothing survives Benjamini–Hochberg; smallest q = 0.60.

**H5 — underpowered by design.** n=4 vs n=5; CIs span zero.

### 10RJ recovered

10RJ (1776 residues) failed with GPU out-of-memory in the core run. It
**succeeded in arms T and V** once the conflicting allocator setting was removed,
on the same 15 GB T4. The core-run failure was our configuration, not a hardware
limit. It remains `not_attempted` in A1/A2 because those arms have not been
re-run.

### Bugs found and fixed (full detail in `QC_AND_SUBMISSION.md`)

1. **Scoring compared 1:1 models against the whole assembly.** TM-score is
   normalised by reference length, so an 8-chain reference capped a 2-chain
   model near 0.25. It depressed accuracy on exactly the higher-order targets —
   **which is what H4 predicts** — so the bug was manufacturing evidence for a
   pre-registered hypothesis. Fixed: 7ZA3 0.165→0.579, 9N4T 0.177→0.529,
   8G81 0.417→0.778. DockQ deliberately untouched (pre-registered against the
   full assembly).
2. **Two whole arms were never scored.** `scripts/09` defaulted to
   `--arms afm_v3 afm_v2 af3`, omitting arms T and V, then printed
   "all 56 target/arm pairs scored". H6 and the entire variability analysis
   depended on them.
3. **Nothing ever wrote `results/scores_seeds.csv`.** `scripts/10` reads it to
   establish the variability floor and otherwise prints "no difference between
   arms should be called meaningful" — a guard that could never be satisfied
   because the producing code did not exist. Added `score_seeds()`.
4. **The submission gate undercounted placeholders.** It subtracted a pattern
   that never matched the definition, so the tally was always one too low. With
   one marker left it would have reported **0** and passed a paper containing a
   visible placeholder.
5. **The gate overcounted figure placeholders** (the `\IfFileExists` fallback
   boxes), reporting 7 unfilled results that did not exist.
6. **The run watcher reported success during a DNS failure** — it matched the
   word "error" inside the network error text and declared a still-QUEUED run
   finished.
7. **`scripts/12` was validating the superseded Markdown draft**, not the paper,
   while printing "20 dataset numbers ok" — which implied the manuscript had
   been checked. It had not; `scripts/17` is the real guard.
8. **pDockQ2 and ipSAE were promised but never extracted** from the score JSONs.
9. **Conflicting GPU allocator settings** caused the 10RJ OOM.
10. A label bug (`split('_w')[1]` matching `_window_`), and earlier a
    monomer-handling bug and a Kaggle OAuth expiry mid-download.

> **Pattern worth carrying forward:** items 2, 4, 6 and 7 are all the same
> failure — *a check that reports success without verifying what it claims*.
> Every one was found by reading what the check actually did, not by trusting
> its output.

### Documents written

- `HANDOFF.md` — full continuity document for a fresh session
- `PROJECT_STATUS.md` — this file
- `README.md` — brought up to date
- `paper/EXPLAINER_AR.pdf` — 8-page Arabic explainer, rebuilt with real results;
  AlphaFold 3 removed from its subtitle, its framing question and its arms table
  on 2026-12-30, with a paragraph stating the arm was never run
- `QC_AND_SUBMISSION.md` and `PROTOCOL_RUNS.md` — appended throughout

---

## PART 3 — WHAT IS MISSING FROM THE PAPER

Ordered by how much it matters.

### 1. Reading the Results prose against the stats report — DONE 2026-12-30

Completed. All eleven Results subsections were read against
`results/stats_report.md` and the four `results/*.csv` files, then swept
programmatically: **62 of 62 confidence intervals now trace to a generated file.**

**Ten corrections were needed, and the pattern was diagnostic.** Nine were
confidence intervals that had drifted while every point estimate still matched
exactly — `scripts/10` draws all bootstraps from one sequentially-consumed
generator, so adding arms T and V re-ordered the stream and shifted every interval
after it. The tenth was a reversed fact: 9N4T has **two** of five seeds at or
above DockQ 0.23 and three below, not three and two. An eleventh fixed a
covariate range quoted from the wrong row.

The pipeline is deterministic — re-running `scripts/10` reproduces the report
byte-for-byte, verified not assumed — so the paper is now in sync.

**Standing hazard:** any future change to the number or order of `boot_ci` calls in
`scripts/10` will shift every later interval while leaving point estimates intact,
so the paper will look correct and the gates will pass. Re-check intervals after
any edit to that script. Full detail in `QC_AND_SUBMISSION.md`.

### 2. 10RJ is missing from the core arms — recommended fix

Set A primary is n=9 rather than n=10 because of a GPU misconfiguration that is
now fixed and **demonstrably fixed** (10RJ succeeded in arms T and V). Re-running
it in A1/A2 costs roughly 1.9 h of quota and would remove a caveat. After it
runs, delete the two rows from `data/not_attempted.csv` and re-run the pipeline.

### 3. Author block — COMPLETE as of 2026-12-30 (two authors)

`paper/authors.json` has the institution, city and postcode verified
(E-JUST, New Borg El-Arab City, Alexandria 21934) and the corresponding e-mail
`ahmed.yousef@ejust.edu.eg`. The department — **Department of Bioinformatics** —
was added on 2026-12-30, taken from the author's own Google Scholar profile
("Undergraduate, Department of Bioinformatics, Egypt-Japan University of Science
and Technology"), which matches the department on the supervisor's profile.
Never edit the author block in `paper.tex` directly — the next regeneration
overwrites it; edit `paper/authors.json` and re-run `scripts/16_make_tex_tables.py`.

**Still to check:** the Scholar profile gives the name as *Ahmed Saber Mohamed*
while the paper and the corresponding e-mail use *Ahmed Saber Mohammed Yousef*.
Decide which form should appear on the paper; a mismatch between the byline and
the name indexed against your ORCID/Scholar record causes citation-matching
problems later.

### 4. "Use of AI Assistance" — needs your review

Section at `paper/tex/paper.tex:951`. It states that an AI assistant helped write
and review the scripts, draft and revise the text, and operate the compute
platforms; that it did not design the study, choose hypotheses, select targets or
decide conclusions; and that you take full responsibility. **It carries your name
and should not ship unexamined.** Journals differ on what they require here.

### 5. Zenodo DOI — not deposited

The superseded draft carried a `{{Zenodo DOI — deposit before submission}}`
placeholder. Data and code should be deposited and the DOI cited before
submission.

### 6. Target venue — formatted for Bioinformatics, not yet confirmed

Reformatted on 2026-12-30 from IEEEtran to OUP's `oup-authoring-template`, the
class *Bioinformatics* uses, with author-year citations per house style. The
journal has **not** been confirmed as the target and the submission has not been
checked against its current author guidelines (word limits, section order,
structured-abstract requirements, reference entry style). The reference *entries*
are still in their previous consistent format rather than OUP's, deliberately:
see `QC_AND_SUBMISSION.md`.

### 7. Things the paper states honestly but that remain real limits

These are *not* defects — they are disclosed in the manuscript — but a reader
should know they are the weak points:

- **n = 9** on the primary endpoint. Most comparisons are underpowered by design.
- **H5 at n=4 vs n=5** cannot detect anything but a huge effect.
- **H4 is exploratory**; nothing survives correction.
- **The variability arm covers 5 targets**, and two of them are wildly
  seed-sensitive. Single-seed success rates carry instability that a binomial CI
  does not capture.
- **One model per target, not five** — a deviation from the pre-registration,
  documented with its timing justification.
- **AlphaFold 3 is not evaluated at all** — three model arms were designed, two are
  reported. Disclosed in §III-E and the limitations.

---

## PART 4 — UPCOMING WORK, IN ORDER

### Immediate (blocking submission)

1. **Settle the byline name** (see Part 3, item 3): *Ahmed Saber Mohamed* on
   Scholar versus *Ahmed Saber Mohammed Yousef* on the paper.
2. **Confirm Bioinformatics as the venue** and check the paper against its
   current author guidelines. The class and citation style are already OUP's.
3. **Read the expanded "Use of AI Assistance" section** and confirm you are content
   to sign it. It now also discloses the two corrective tasks of 2026-12-30.

~~Read the Results prose against the stats report~~ — **done 2026-12-30**, see
Part 3 item 1.

### Short (improves the paper)

4. **Re-run 10RJ in A1/A2** to reach n=10 on Set A primary.
5. **Deposit data and code to Zenodo**, cite the DOI.
6. **Choose a venue** and check formatting against its actual requirements.

### Optional (strengthens, does not block)

7. **Run AlphaFold 3 after all.** No longer a correction — the paper is honest
   without it — but it would add a third model. Inputs are ready:
   `af3_jobs/af3_jobs_batch1.json` (20 jobs) and `batch2.json` (9 jobs), with
   `MANIFEST.csv` giving chain order per job. Needs a person at
   <https://alphafoldserver.com>; the terms must be accepted by a human and the
   assistant must not do it. Record the daily quota and per-job size limit **on
   the day you run it**. Then `scripts/08` → `09` → `10` → `16` → `17`, and
   restore AlphaFold 3 to the title, abstract, keywords, contribution 1,
   conclusion and Table I using the location table in `QC_AND_SUBMISSION.md`.

8. **Expand the variability arm.** It is the most informative arm per GPU-hour
   and it currently rests on 5 targets. Extending it to all of Set A primary
   would convert the noise floor from an estimate into a solid bound — and given
   that it already reframed the H3 conclusion, this is the highest-value extra
   compute available.
9. **Expand Set A.** n=9 limits everything. More post-cutoff targets would help
   more than any additional arm.
10. **Re-run the five-model protocol** on a subset, to check what the
    one-model-per-target deviation cost.

### Never do these

- Do not call a between-arm difference of ~0.01–0.06 meaningful. It is below the
  seed-to-seed noise floor, and `scripts/10` and the variability section both say
  so. Any edit that reintroduces such language is a regression.
- Do not score 10RJ's core-arm absence as a prediction failure. It is a compute
  failure and feeding it to H4 would fabricate support for a pre-registered
  hypothesis.
- Do not replace the `predictions/` symlinks with copies. Disk has been the
  binding constraint on this machine throughout.

---

## PART 5 — SETUP, ACCOUNTS AND CREDENTIALS

### Accounts in use

| Service | Account / identity | Purpose | Auth |
|---|---|---|---|
| **Kaggle** | username **`ahmedyousef3333`** | runs all ColabFold prediction arms on 2x T4 GPUs | **OAuth**, cached at `~/.kaggle/credentials.json` |
| **AlphaFold Server** | *not yet used* | the unrun AlphaFold 3 arm; needs a Google sign-in and human acceptance of terms | interactive, human-only |
| **Google Colab** | abandoned | earlier attempt; daily quota exhausted after 3 runs completing 1 target | — |
| **Crossref / PubMed** | none | reference verification (`scripts/11`) | public, no auth |
| **RCSB PDB** | none | dataset construction and structure download | public, no auth |

The corresponding-author e-mail in the manuscript is
`ahmed.yousef@ejust.edu.eg` (institutional, intended to be public).

### Kaggle auth — the important details

- Authentication is **OAuth**, not an API token. The credentials cache is
  `~/.kaggle/credentials.json` (600 permissions, ~372 bytes).
- **This file lives OUTSIDE the project folder and will not travel with it.**
  Copying `intelligent_research_paper/` to another machine does not carry Kaggle
  access.
- To authenticate on a new machine:
  ```
  .venv/bin/kaggle auth login
  ```
  It opens a browser, you approve, and it caches locally.
- Verify with `.venv/bin/kaggle config view` — it should print
  `username: ahmedyousef3333` and `auth_method: OAUTH`.
- **The OAuth token expires roughly hourly and refreshes itself.** A poll that
  comes back "Permission 'kernels.get' was denied" is usually just an expired
  token, not a real failure. This once interrupted a download mid-run. The
  watcher now treats such replies as "retry", never as an outcome.

### The Kaggle kernel

- Slug: **`ahmedyousef3333/axon-guidance-colabfold-arms`** (private)
- Metadata: `kaggle_run/kernel-metadata.json`
- GPU: `NvidiaTeslaT4`, internet enabled
- **Quota: ~30 h/week, resets Saturday.** Core run used 2.68 h; stage two used
  the bulk of the remainder.
- **Only one kernel version runs at a time per slug.** Pushing supersedes the
  running version — never push while a run you need is in flight.
- Push and watch:
  ```
  .venv/bin/python scripts/21_kaggle_launch.py push <stage>
  .venv/bin/python scripts/21_kaggle_launch.py watch
  .venv/bin/python scripts/21_kaggle_launch.py status
  ```

### Local environment

- **venv at `.venv/`**, Python 3.11.15. Key packages: `dockq 2.1.3`,
  `biopython 1.89`, `numpy 1.26.4`, `pandas 2.3.3`, `scipy 1.17.1`,
  `kaggle 2.2.6`.
- **LaTeX:** `tectonic` at `/opt/homebrew/bin/tectonic`.
- **Arabic explainer PDF:** rebuilt with headless Chrome:
  ```
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --disable-gpu \
    --no-pdf-header-footer --print-to-pdf="$PWD/paper/EXPLAINER_AR.pdf" \
    "file://$PWD/paper/EXPLAINER_AR.html"
  ```

### Machine-specific gotchas that cost real time

- **`timeout` does not exist on macOS.** A command prefixed with it fails with
  "command not found" while surrounding output still looks plausible, so the real
  work silently never runs. Use `gtimeout`, or omit it.
- **The disk filled to 100%** and broke every tool, including the shell's history
  lock and Homebrew. Freed 11 GB by deleting `~/Library/Developer/CoreSimulator`
  (Xcode rebuilds it on demand). Currently ~8 GB free — still tight.
- **Predictions are symlinks.** `predictions/<arm>` points into
  `kaggle_output/predictions/<arm>` so the ~3.5 GB exists once.

---

## PART 6 — VERIFICATION STATUS AS OF 2026-12-30

| Check | Result |
|---|---|
| `scripts/08_check_predictions.py` | all 4 ColabFold arms ok; `af3` absent by design |
| `scripts/09_score_predictions.py` | 66 per-target pairs + 25 per-seed models |
| `scripts/10_analyze.py` | full report; all hypotheses analysed |
| `scripts/11_verify_refs.py` | 21 references verified, citations map correctly |
| `scripts/12_check_numbers.py` | 0 problems |
| `scripts/17_check_tex.py --submission-ready` | **exit 0**, zero unfilled markers |
| `tectonic` | compiles clean, **13 pages**, 7 figures present and guarded |
| float placement | every figure/table on its citing page or the next; none dumped at the end |
| document class | `oup-authoring-template` (Bioinformatics), author-year citations |
| rendered PDF page 1 | title read back: "A Leakage-Controlled Benchmark of AlphaFold-Multimer on Neuronal Extracellular Recognition Complexes" |

**And the caveat that matters, which the AlphaFold 3 fix did not remove:** every
one of those checks passed on the uncorrected paper too, with identical output. A
gate cannot tell a true claim from an unsupported one. The title was confirmed by
reading the rendered PDF; the Results numbers have still only ever been confirmed
by the person who copied them. Read Part 1.
