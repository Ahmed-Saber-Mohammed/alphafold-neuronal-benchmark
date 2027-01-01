# HANDOFF — read this first

This file exists so that anyone picking this project up cold -- on another
machine, or months from now -- can continue it without losing anything. It is
written for a reader who does not already know the project.

**Last updated: 2026-12-30 (all ColabFold arms scored; AlphaFold 3 removed from
the paper's claims; submission gate passes).**

> ## READ FIRST: the paper is now a benchmark of AlphaFold-Multimer only.
> It previously claimed to benchmark AlphaFold 3 as well, in the title, abstract,
> keywords, contributions, conclusion and Table I — an arm that has **never been
> run**. Every automated check passed anyway, because the gates count unfilled
> placeholders and a wholly absent arm leaves none.
>
> **This was corrected on 2026-12-30.** AlphaFold 3 is out of the title and every
> other claim; §III-E and the limitations state plainly that three model arms were
> designed and two are reported. `QC_AND_SUBMISSION.md` has the full entry.
>
> **The standing lesson, which has not been fixed and cannot be:** the gates verify
> that claims are *filled in*, not that they are *true*. They passed identically
> before and after this correction. Any future claim must be read against
> `data/not_attempted.csv` and the contents of `predictions/`, by a person.

`PROJECT_STATUS.md` is the companion to this file: latest work, what is missing
from the paper, the ordered task list, and the accounts and credentials.

If anything below contradicts another file, trust the dated run log in
`PROTOCOL_RUNS.md` for what happened, `PREREGISTRATION.md` for what we committed
to in advance, and this file for where things stand right now.

---

## 0. The one-paragraph version

We are benchmarking how well AlphaFold-Multimer (v2.2 and v2.3) models
**neuronal extracellular recognition complexes** (axon-guidance and
synaptic-adhesion ectodomains). The point is not "is AlphaFold good" but two
sharper questions: (1) does it get the individual chains right while placing them
wrongly, and (2) how much of its apparent accuracy is **memorisation** of
structures it saw during training. The memorisation question is answered by a
natural experiment: v2.2 and v2.3 have different training cutoffs, so targets
released in the gap between them were seen by v2.3 and not by v2.2.

**All ColabFold arms are now run, scored and analysed, and every Results section
is written from real measurements.** The paper benchmarks AlphaFold-Multimer v2.2
and v2.3 and says so; AlphaFold 3 is named only as future work.
`scripts/17_check_tex.py --submission-ready` exits 0 with zero unfilled markers;
the paper compiles to 13 pages in OUP's `oup-authoring-template`, the class
Bioinformatics uses.

The headline answers:
- **H1 supported.** Chains fold correctly, assemblies are rotated wrongly.
- **H3 not supported.** Both models do much better on pre-cutoff targets, but the
  difference-in-differences isolating v2.3's extra exposure is 0.008
  [-0.014, 0.090] — and that is smaller than the seed-to-seed noise floor.
- **The variability arm turned out to matter more than expected**: two of five
  targets move by >0.27 DockQ on seed alone, enough to flip a CAPRI class.

Still outstanding: a venue and a Zenodo deposit, plus the byline-name question
(Scholar says *Ahmed Saber Mohamed*, the paper says *Ahmed Saber Mohammed
Yousef*) — all of which need the author. 10RJ could be recovered in the core arms,
and arm A3 (AlphaFold 3) remains unrun and is presented as future work rather than
as a gap in the paper's claims. Every Results number was checked against
`results/stats_report.md` on 2026-12-30. See §11.

---

## 1. Ground rules this project runs on

These are not stylistic preferences. They have been enforced in code and they
must keep being enforced.

1. **No invented numbers, ever.** Every number in the paper comes from a file
   produced by a script. `scripts/12_check_numbers.py` enforces this for dataset
   numbers automatically. Results numbers are copied from
   `results/stats_report.md`, which `scripts/10_analyze.py` writes.
2. **Every reference verified.** DOIs resolve against Crossref via
   `scripts/11_verify_refs.py`. Preprints are labelled as preprints.
3. **Unfilled results are visible, never guessed.** Each unwritten Results
   paragraph is an `\awaiting{...}` marker that renders as a visible box in the
   PDF. `scripts/17_check_tex.py` counts them; `--submission-ready` fails while
   any remain.
4. **A compute failure is not a scientific result.** If a prediction dies for
   lack of GPU memory, it is recorded in `data/not_attempted.csv` with a reason,
   and it must never be scored as a bad prediction. See §5 on 10RJ for why this
   matters so much here.
5. **Arms must stay comparable.** Any change to how one arm is run has to be made
   to all of them, or the contrast between them is meaningless.

---

## 2. The hypotheses (short form; full text in PREREGISTRATION.md)

| ID | Question |
|----|----------|
| H1 | Are the chains folded correctly but **arranged** incorrectly? |
| H2 | Does the model's own confidence (ipTM, PAE, pLDDT, pDockQ2) flag its failures? |
| H3 | **How much accuracy is memorisation?** (v2.2 vs v2.3 difference-in-differences) |
| H4 | What structural covariates predict failure? (exploratory only) |
| H5 | Does prior homology in the training window explain accuracy? |
| H6 | Does the template search leak post-cutoff structures? |

H1 and H3 are the two that carry the paper. H4 is explicitly exploratory and
nothing in it survives multiple-testing correction.

---

## 3. The dataset (frozen — do not rebuild)

- **29 complexes**, selected by automated RCSB query from 1,073 screened
  candidates, across 11 protein families.
- **Set A (14)** — released *after* the 2021-09-30 cutoff, so leakage-free for
  **both** v2.2 and v2.3. Ten of these are the "primary" subset at <= 4.0 A
  resolution.
- **Set B (15)** — released *before* it.
- Built by `scripts/01`–`03`, annotated by `04`–`05`, with release dates fetched
  by `13` and training-window homology measured by `14a`/`14b`.

**Important subtlety that is easy to miss:** a release-date filter only proves
that *that particular structure* was unavailable. It does not prove the complex
was unseen. We measured this directly: **7 of 14 Set A** targets already had a
homologous complex in the pre-2021 window (median identity of the least-known
chain 0.825), and **15 of 15 Set B** did (median 0.994). This is why H5 exists.

---

## 4. The prediction arms

| Arm | Model | Templates | Seeds | Targets | State |
|-----|-------|-----------|-------|---------|-------|
| A1 / `afm_v3` | ColabFold / AF-Multimer **v2.3** | off | 1 | 29 | **core done (9/10 Set A primary)** |
| A2 / `afm_v2` | ColabFold / AF-Multimer **v2.2** | off | 1 | 29 | **core done (9/10 Set A primary)** |
| A3 / `af3` | AlphaFold 3 (AlphaFold Server) | — | default | 29 | **NOT RUN, and no longer claimed** — future work; inputs prepared |
| T / `afm_v3_tmpl` | v2.3 | **on** | 1 | 10 | stage two, just completed |
| V / `afm_v3_seeds` | v2.3 | off | **5** | 5 | stage two, just completed |

A2 is the **control** arm: it tells us how much accuracy is memorisation rather
than inference. V measures how much results scatter between runs with identical
settings — without it, no difference between arms can be called meaningful.

---

## 5. What has actually happened (chronological, with the hard-won details)

### Core run — completed 2026-12-29, 2.68 h of GPU quota

Both A1 and A2 ran to completion on Kaggle. Each produced **9 of 10** Set A
primary targets: 7MRK, 7MRN, 7MRS, 7ZA3, 8E51, 8EGW, 8G81, 9AZ3, 9N4T.

**10RJ failed in both arms.** At 1776 residues, ColabFold requested a single
10.49 GiB allocation on a 15 GB Tesla T4 and died with RESOURCE_EXHAUSTED. No
structure was produced.

> **Why this matters more than it looks.** H4 predicts that *larger complexes
> are modelled worse*. If 10RJ were scored as a failure, the absence of GPU
> memory would become fabricated evidence for a pre-registered hypothesis. It is
> recorded in `data/not_attempted.csv` for both arms as a **compute failure, not
> a prediction failure**. Because it failed identically in both arms, the paired
> contrast stays balanced at n=9.

### Stage two — pushed 2026-12-29, COMPLETE 2026-12-30

Kernel version 4: Set B (19 targets) + arm T + arm V. It sat QUEUED for hours
(Kaggle GPU queue, nothing wrong). Downloaded in full: **3.5 GB**.

Final inventory from `scripts/08_check_predictions.py`:

| arm | ok | not attempted |
|---|---|---|
| `afm_v2` | 28 | 1 (10RJ) |
| `afm_v3` | 28 | 1 (10RJ) |
| `afm_v3_tmpl` (T) | 10 | — |
| `afm_v3_seeds` (V) | 5 | — |
| `af3` | — | not run at all (29 missing) |

**10RJ succeeded in both arm T and arm V.** With `XLA_PYTHON_CLIENT_ALLOCATOR`
removed, the same 1776-residue target that exhausted memory in the core run
completed on the same 15 GB T4 hardware. The core-run failure was ours, not the
hardware's. See item 5 in section 11.

---

## 6. Results so far (Set A only — these numbers are final and will not change)

All from `results/stats_report.md`, regenerated by `scripts/10_analyze.py`.

### H1 — the headline, and it is strong

Chains fold correctly; they are assembled at the wrong angle.

| Measure | v2.2 | v2.3 |
|---|---|---|
| Median per-chain TM | 0.934 | 0.876 |
| Worst chain per target | 0.893 | 0.850 |
| Median inter-chain rotation error | **38.1 deg** | **41.7 deg** |
| Median centroid displacement | 24.9 A | 12.8 A |
| All chains TM >= 0.70 yet misplaced > 30 deg | **5 of 8** | **5 of 8** |

Window sweep (v2.2): 50-residue windows fit at 0.61 A, 100 at 0.85, 200 at 1.29,
whole chain 1.75 A. Local geometry is right; error accumulates with span. That is
the signature of correct pieces assembled at the wrong angle.

**Do not rest H1 on DockQ-vs-TM alone.** DockQ is interface-local and TM is
global *by construction*, so a gap between them is partly an artefact of the
metrics. The per-chain and inter-chain measurements above do not share that
weakness, and they agree. Both are reported; the paper says why.

### Accuracy

| | v2.2 | v2.3 |
|---|---|---|
| Median DockQ | 0.046 [0.027, 0.506] | 0.104 [0.029, 0.495] |
| Success (DockQ >= 0.23) | 3/9 | 4/9 |
| CAPRI classes (high/med/acc/incorrect) | 1/1/1/6 | 1/1/2/5 |

Mostly failure with a few near-solved targets (7MRS reaches 0.88 in both arms),
not uniform mediocrity.

### H2 — confidence works, but the estimate is fragile

ipTM ROC-AUC 1.000 [1.000, 1.000] in both arms; pDockQ2 0.944 / 1.000; ipSAE
1.000; -interface PAE 0.889 / 0.950; pLDDT measures weaker (0.70–0.83).

> **An AUC of 1.000 [1.000, 1.000] is a small-sample artefact, not perfection.**
> With 9 targets and 3–4 positives, every bootstrap resample preserves perfect
> separation. The paper says this explicitly. The real finding is the asymmetry:
> **zero confident failures**, but 2–3 **under-confident successes**. At the
> conventional ipTM >= 0.80 gate only one prediction per arm would be accepted,
> so that threshold discards most usable models here.

### H3 — the control condition only, so far

- Delta DockQ (v2.3 - v2.2), leakage-free for both: **0.005 [-0.011, 0.029], n=9**
- Seen by v2.3 only: **n = 0** — Set A has none of these *by construction*
- Seen by both: **n = 0**

**This is the single most important thing for whoever picks this up.** The
memorisation test needs targets released 2018-05-01 to 2021-09-30. Set A contains
none. They are all in **Set B**, which is exactly what stage two just computed.
The core run established the *control*: no v2.3 advantage where neither model saw
the answer. If v2.3 now shows an advantage on Set B, that is hard to explain by
anything but memorisation.

### H5 / H4 — underpowered and null respectively

H5: A-novel vs A-homolog differs by 0.054 (v2.2) and 0.259 (v2.3), both with CIs
spanning zero, n=4 vs n=5. Underpowered **by design**; no conclusion drawn.

H4: nothing survives Benjamini–Hochberg; smallest q = 0.60. The largest raw
association (inter-chain rotation, rho = -0.733) is close to a restatement of H1,
not an independent finding.

---

## 7. Bugs found and fixed — read this before trusting any script

Code that produces numbers for a paper must be tested like a measuring
instrument. These were all real, and several would have corrupted the results.

1. **Scoring compared 1:1 models against the whole assembly** (worst one).
   TM-score is normalised by reference length, so an 8-chain reference capped a
   2-chain model's TM near 0.25 no matter how good it was. This depressed
   accuracy on exactly the higher-order targets — **which is precisely what H4
   predicts**, so the bug was manufacturing evidence for a pre-registered
   hypothesis. After the fix: 7ZA3 0.165 -> 0.579, 9N4T 0.177 -> 0.529,
   8G81 0.417 -> 0.778. **DockQ was deliberately left alone** — the
   pre-registration says DockQ is measured against the full assembly.
2. **Submission gate undercounted placeholders.** It subtracted
   `count("\newcommand{\awaiting}")` from `count("\awaiting{")`, but the
   definition is `\newcommand{\awaiting}[1]{%` whose `\awaiting}` never matches
   `\awaiting{`. The tally was always one too low — with one marker left it
   would have reported **0** and let `--submission-ready` pass a paper with a
   visible placeholder in it.
3. **Gate overcounted figure placeholders.** Each figure's `\IfFileExists`
   else-branch contains `\awaiting{<file>.png}`, never typeset while the image
   exists. Those are now excluded and reported separately; a placeholder whose
   image is genuinely missing is raised as a problem.
4. **pDockQ2 and ipSAE were promised but never extracted.** The paper commits to
   a pDockQ2 ROC-AUC; `scripts/09` never read them out of the score JSONs, so no
   column existed. Now extracted (averaged over directed chain-pair entries).
5. **The run watcher reported a finished run that was still queued.** It decided
   the run was over by searching the reply for "complete"/"error"/"cancel"; a DNS
   failure containing the word "error" matched, so it **exited 0 and declared
   stage two finished while the kernel was QUEUED**. Now it parses only the
   `KernelWorkerStatus.<STATE>` token; unparseable replies mean "retry", and after
   24 consecutive failures it reports **UNKNOWN** (exit 2), never success.
6. **Conflicting GPU allocator settings.** The notebook set
   `XLA_PYTHON_CLIENT_ALLOCATOR=platform` alongside `TF_FORCE_UNIFIED_MEMORY=1`;
   the former silently cancels the latter (it cannot oversubscribe the card).
   That is why 10RJ died. Removed, so 10RJ has a real chance in arms T and V.
7. **Label bug** in `10_analyze.py`: `split('_w')[1]` matched the `_w` inside
   `_window_`, printing "indow aa" instead of the window size.
8. **Two whole arms were silently never scored.** `scripts/09` defaulted to
   `--arms afm_v3 afm_v2 af3`, omitting arm T (`afm_v3_tmpl`) and arm V
   (`afm_v3_seeds`) — then printed "all 56 target/arm pairs scored", which
   reads as a finished job. Both arms had passed the gate and were on disk.
   H6 and the whole variability analysis depend on them. Fixed, and the message
   now names the arms it actually scored.
9. **Nothing ever wrote `results/scores_seeds.csv`.** `scripts/10` reads it for
   the sampling-variability floor and otherwise prints "no difference between
   arms should be called meaningful" — a guard that could never be satisfied,
   because the producing code did not exist. Added `score_seeds()` in
   `scripts/09`. Arm V is kept out of the per-target table on purpose: five
   models per target would duplicate `pdb_id` and inflate n everywhere.
10. Earlier: a monomer-handling bug and a Kaggle OAuth token expiry that
    interrupted a download (the token refreshes itself roughly hourly).

---

## 8. Environment and credentials — what a new machine needs

- **Python venv at `.venv/`**, Python 3.11.15. Key packages: `dockq 2.1.3`,
  `biopython 1.89`, `numpy 1.26.4`, `pandas 2.3.3`, `scipy 1.17.1`,
  `kaggle 2.2.6`.
- **Kaggle auth lives OUTSIDE the project** at `~/.kaggle/credentials.json`
  (OAuth, username `ahmedyousef3333`). On a new machine run:
  `.venv/bin/kaggle auth login` — it opens a browser, you approve, it caches.
  **This file is not in the project folder and will not travel with it.**
- **Kernel slug:** `ahmedyousef3333/axon-guidance-colabfold-arms` (private).
  Metadata in `kaggle_run/kernel-metadata.json`.
- **GPU quota:** ~30 h/week, resets Saturday. Core run used 2.68 h; stage two
  is the bulk of the rest.
- **LaTeX:** `tectonic` at `/opt/homebrew/bin/tectonic`.
- **Arabic explainer PDF** is rebuilt with headless Chrome; see §10.

### Gotchas that cost real time

- `timeout` **does not exist on macOS** — use `gtimeout` or omit it. A command
  prefixed with `timeout` silently fails with "command not found" and the real
  work never runs.
- **Disk filled to 100%** mid-project and broke every tool. Freed 11 GB by
  deleting `~/Library/Developer/CoreSimulator` (user approved; Xcode rebuilds it
  on demand). Predictions are staged into `predictions/` as **symlinks** into
  `kaggle_output/`, so the data exists only once — do not replace them with
  copies.
- Only **one kernel version runs at a time** per slug. A new push supersedes the
  previous run.

---

## 9. Exact commands to resume

Run from the project root, in order. Each is safe to re-run.

```bash
# 1. Is the run finished?
.venv/bin/python scripts/21_kaggle_launch.py status

# 2. Download outputs (resumable; re-run if it is interrupted)
.venv/bin/kaggle kernels output ahmedyousef3333/axon-guidance-colabfold-arms -p kaggle_output

# 3. Stage as symlinks, never copies (repeat per arm present)
mkdir -p predictions
for a in afm_v2 afm_v3 afm_v3_tmpl afm_v3_seeds; do
  rm -rf "predictions/$a"; ln -s "../kaggle_output/predictions/$a" "predictions/$a"
done

# 4. Integrity gate. Must report 0 problems for the arms you intend to score.
#    Anything that genuinely failed goes in data/not_attempted.csv with a reason.
.venv/bin/python scripts/08_check_predictions.py

# 5. Score, then analyse. 10 writes results/stats_report.md and figures/.
.venv/bin/python scripts/09_score_predictions.py
.venv/bin/python scripts/10_analyze.py

# 6. Rebuild tables + figures into the paper, then compile and check
.venv/bin/python scripts/16_make_tex_tables.py
cd paper/tex && tectonic -X compile paper.tex && cd ../..
.venv/bin/python scripts/17_check_tex.py
.venv/bin/python scripts/12_check_numbers.py
```

---

## 10. State of the deliverables

| File | State |
|---|---|
| `paper/tex/paper.tex` | **13 pages**, compiles clean, self-contained (no `\input`) |
| | **OUP `oup-authoring-template`** (Bioinformatics), author-year citations |
| | every float in its own `SLOT` marker, placed beside the text that cites it |
| | benchmarks **AlphaFold-Multimer only**; AF3 claims removed 2026-12-30 |
| | **all 11** Results subsections written from real data |
| | **0 `\awaiting{}` markers**; `--submission-ready` exits 0 |
| `figures/` | all **7** present and generated from real data |
| `results/stats_report.md` | current as of the Set A scoring |
| `paper/EXPLAINER_AR.pdf` | **8 pages**, Arabic, real results; AF3 claims removed 2026-12-30 |
| `README.md` | current as of 2026-12-30 |
| `paper/authors.json` | complete: two authors (Yousef, Mahmoud), Department of Bioinformatics, E-JUST |

No markers remain. The seven `\awaiting{}` occurrences the checker still counts
separately are the figure fallback boxes inside `\IfFileExists`, which are never
typeset while the images are present.

Rebuild the Arabic explainer after editing `paper/EXPLAINER_AR.html`:

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --disable-gpu \
  --no-pdf-header-footer --print-to-pdf="$PWD/paper/EXPLAINER_AR.pdf" \
  "file://$PWD/paper/EXPLAINER_AR.html"
```

---

## 11. What to do next, in priority order

1. **Have the user review the paper.** It is complete, passes every automated
   check, and as of 2026-12-30 every Results number has been checked by hand
   against `results/stats_report.md` (62/62 intervals trace to a generated file;
   ten corrections were made — see `QC_AND_SUBMISSION.md`). What it needs now is
   the author's own reading, not more code.
2. **The byline name, the AI-assistance section and the venue** are what only the
   user can settle. See §12.
3. **The variability result should shape how the paper is read.** Two of five
   targets move by more than 0.27 DockQ on seed alone. Do not let any later
   edit reintroduce language calling a between-arm difference of ~0.01–0.06
   meaningful; that is below the noise floor, and §\ref{subsec:res_variability}
   says so explicitly.
4. **Retry 10RJ in arms A1/A2 — this is now known to work, not a gamble.**
   Stage two produced 10RJ successfully in **both** arm T and arm V with the
   allocator fix in place. That confirms the original diagnosis: the failure was
   our own conflicting GPU settings, **not** an inherent size limit at 1776
   residues on a 15 GB T4. Retrying it in the two core arms would complete Set A
   primary at n=10 instead of n=9 and remove a caveat from the paper. One kernel
   runs at a time per slug; cost is roughly 1.9 h of quota for both arms. If it
   is retried, update `data/not_attempted.csv` (remove the two rows) and re-run
   the §9 sequence.
5. **Deposit data and code to Zenodo** and cite the DOI before submission.
6. **Arm A3 (AlphaFold 3) — optional, and no longer blocking.** The paper no
   longer claims it, so running it is now an enhancement rather than a
   correction. It needs manual submission at AlphaFold Server, which requires
   accepting terms — **a human must do this, not the assistant**. Its daily quota
   and per-job size limit must be recorded on the day it is run, because the
   limitations section commits to reporting them. If it is run, AlphaFold 3 goes
   back into the title, abstract, keywords, contribution 1, conclusion and
   Table I — see the 2026-12-30 entry in `QC_AND_SUBMISSION.md` for the exact
   list of places to restore.
7. **Expand the variability arm** if any GPU quota is spare. It currently rests on
   5 targets, it already reframed the H3 conclusion, and it is the most
   informative arm per GPU-hour available.

---

## 12. Open questions for the user (do not guess these)

1. **The byline name.** `paper/authors.json` and the paper use *Ahmed Saber
   Mohammed Yousef*; the author's Google Scholar profile says *Ahmed Saber
   Mohamed*. Only the author can say which belongs on the paper. A byline that
   differs from the indexed Scholar/ORCID name breaks citation matching later.
   ~~Department at E-JUST~~ — **resolved 2026-12-30**: Department of
   Bioinformatics, from the author's own Scholar profile.
2. **Co-authorship — settled 2026-12-30.** **Amena Mahmoud** (Associate
   Professor, Department of Bioinformatics, E-JUST) was added as second author on
   the author's instruction, with the stated role of having supervised the whole
   project. Author Contributions, the AI-assistance statement and the
   conflict-of-interest statement were all changed from singular to joint.
   **She has not yet seen the manuscript.** Her name is now on an AI-assistance
   disclosure and a responsibility statement, so she should read both before
   submission. No e-mail is recorded for her — Scholar confirms a verified
   ejust.edu.eg address but does not publish it, and it must not be guessed; add
   it to `paper/authors.json` if she is to be a corresponding author too.
3. **The "Use of AI Assistance" section** was drafted but the user has not
   reviewed it. It carries their name — it should not ship unexamined.
4. **Funding -- settled 2027-01-01.** The authors confirmed the work was
   unfunded. The Funding section now carries the standard sentence; there is no
   marker left there. If a departmental allocation, studentship or compute credit
   is identified later it has to be declared in that section.

5. **ORCID iDs — not a manuscript item.** Checked 2027-01-01: "orcid" appears
   nowhere in `paper.tex` or `authors.json`, and the OUP class defines no
   `\orcid` command. It is collected by the submission system's author form, not
   from the manuscript file, so nothing here is blocked on it and it does not
   belong with the `\awaiting` markers. Register free at orcid.org if you do not
   already have one; each author must create their own. If you later want it in
   the Zenodo metadata, add an `orcid` key per author in `paper/authors.json` —
   `scripts/23_make_deposit.py` reads it and omits the field while it is absent.
6. **Archive deposit — declined 2027-01-01.** The author decided against
   depositing to Zenodo or any archive for now. The availability section therefore
   names the public GitHub repository, which is real and resolvable, and states
   plainly that the 1,598 predicted structure files (3.6 GB) are too large to
   distribute with the code and are available from the authors on request. No
   placeholder remains anywhere in the paper.
   **Before journal submission, check this is acceptable:** a growing number of
   journals no longer accept on-request availability for primary data, and a
   GitHub URL is not a citable archive — a branch can be force-pushed and a
   repository deleted. If the target journal requires a DOI,
   `scripts/23_make_deposit.py` assembles the package and
   `deposit/PREDICTIONS_MANIFEST.csv` lists every prediction file to upload; an
   unpublished v1.0.0 draft release is already waiting on GitHub for that purpose.

7. **Target journal / venue.** Formatted for *Bioinformatics* (OUP class,
   author-year citations) on 2026-12-30, but the venue is not confirmed and the
   paper has not been checked against its current author guidelines.

---

## 13. Where things are written down

| File | Holds |
|---|---|
| `HANDOFF.md` | this file — current state and how to resume |
| `PREREGISTRATION.md` | hypotheses, thresholds, analysis plan, fixed in advance |
| `PROTOCOL_RUNS.md` | dated log of every run, with settings and failures |
| `QC_AND_SUBMISSION.md` | every bug found, how it was diagnosed, how it was fixed |
| `README.md` | project overview (current as of 2026-12-30) |
| `data/not_attempted.csv` | targets not attempted, per arm, with reasons |

Keep appending to `PROTOCOL_RUNS.md` and `QC_AND_SUBMISSION.md` as work
continues. They are the project's memory, and they are why this handoff is
possible at all.
