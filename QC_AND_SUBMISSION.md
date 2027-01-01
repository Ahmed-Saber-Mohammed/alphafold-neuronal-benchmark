# Phase 5 — Quality control and submission

Work through this in order. Do not submit with an unchecked box.

---

## 1. Reference verification

- [ ] `.venv/bin/python scripts/11_verify_refs.py` exits 0
      *(last run: 19 DOIs checked, 0 problems)*
- [x] MMseqs2 cited as reference 21 (10.1038/nbt.3988, PMID 29035372) — VERIFIED
- [ ] Every in-text citation number maps to the right row of `paper/REFERENCES.md`
- [ ] Reference 19 is still labelled a **preprint** in the text; re-check whether
      "Protein complex prediction with AlphaFold-Multimer" has been published
- [ ] Reference 20 (DeepMind technical note) cited as a software release note with
      its access date
- [ ] The two held-out references in `REFERENCES.md` are either (a) retrieved, read
      and promoted to VERIFIED, or (b) still absent from the manuscript
- [ ] **No reference is cited for a claim it does not make.** Read each cited paper's
      abstract against the sentence citing it. This is the single most common way an
      otherwise honest paper becomes wrong.

## 2. Every number traced to a file

- [ ] No `{{...}}` placeholder remains in `paper/MANUSCRIPT.md` (`grep -c '{{' paper/MANUSCRIPT.md` → 0)
- [ ] Every number in Results appears in `results/stats_report.md`, `results/table*.csv`,
      or `data/interface_features.csv`
- [ ] Every number in the Abstract matches the identical number in Results
- [ ] Figure values match the tables (spot-check three points per figure against the CSV)
- [ ] Dataset counts in Methods match `data/benchmark_set.csv` exactly
      *(currently: 1,073 screened, 1,004 excluded, 29 final, 14 Set A, 15 Set B,
      11 families, 25 X-ray / 4 cryo-EM, 1.65–5.30 Å, BSA 400–1,720 Å²;
      homology: 7/14 Set A and 15/15 Set B with a homologous complex in the
      pre-2021 window, 182,454 entry dates, 120,950 unique window sequences)*
- [ ] `scripts/12_check_numbers.py` reports 20/20 dataset numbers matching
- [ ] `scripts/12_check_numbers.py` passes

## 3. Pipeline integrity

- [ ] `scripts/99_smoke_test.py` passes (DockQ = 1.000 on self-comparison)
- [ ] `scripts/08_check_predictions.py` exits 0 — no silently missing target
- [ ] `data/not_attempted.csv` lists every target not run, with a reason, and the
      manuscript states them
- [ ] Each arm's model files came from the intended weights (arm A1 files contain
      `multimer_v3`, A2 contain `multimer_v2`) — checked automatically by script 08
- [ ] Templates were off in every ColabFold run (check `colabfold_*.log`)
- [ ] Sampling-variability subset was run; no difference smaller than the across-seed
      spread is described as meaningful anywhere in the text

## 4. Pre-registration discipline

- [ ] Every deviation from `PREREGISTRATION.md` is recorded in its Deviations section,
      dated, with a reason
- [ ] No hypothesis was added after seeing results; anything post-hoc is labelled
      exploratory in the text, not just in the stats table
- [ ] H4 is described as exploratory everywhere it appears, including the Abstract
- [ ] Negative and null results appear with the same prominence as positive ones
- [ ] The Discussion matches the pre-committed interpretation branches in §4, and was
      not retrofitted

---

## 5. The weakest claims, and what a skeptical reviewer will ask

Ranked by how much damage each could do. Prepare an answer for every one.

### 5.1 "n = 10 is not a benchmark." *(the most dangerous criticism)*
**Why it bites.** Ten primary leakage-free complexes cannot support a stable success
rate. A single target flipping moves the rate by 10 percentage points.
**Honest answer.** This is the complete set of qualifying structures, not a sample
from a larger pool — the exclusion log proves it. Frame the paper as *"what is the
state of the evidence for this class"*, not *"the success rate is X"*. Report every CI,
and state the minimum detectable effect.
**Strengthen it by:** reporting per-interface results (several references contain more
than one scorable interface, raising the effective n), and pre-committing to the
low-resolution tier as a sensitivity analysis rather than a headline.

### 5.2 "Release date does not prove absence from training." — **ANSWERED WITH DATA**
**Status: done.** Measured directly (Methods §2.3, `scripts/13`, `14a`, `14b`). Every
benchmark chain was searched against the PDB as it stood at each cutoff.
**The answer is now a result, not a defence:** 7 of 14 Set A targets and 15 of 15 Set B
targets already had a homologous complex in the pre-2021 window; median identity of the
least-known chain was 0.825 (Set A) vs 0.994 (Set B). Set A is split into A-novel and
A-homolog, and accuracy is reported for both.
**Remaining exposure:** the real training set is not public (the PDB window is a proxy),
and 30% identity is a crude novelty threshold — a structurally similar complex below it
goes uncounted, so the novelty estimate is optimistic. Both are in Limitations §2.
**Lead with this in the paper.** A reviewer who was going to raise this objection will
instead see it pre-empted and quantified, which is a strong signal about the rest of
the work.

### 5.3 "You disabled templates, so this isn't how people actually run it." — **ANSWERED WITH DATA**
**Status: done.** Arm T (Methods §2.5, `afm_v3_tmpl`) runs AF-Multimer v2.3 with
templates enabled on the 10 Set A primary targets, identical in every other setting to
the primary v2.3 arm. The cost of the leakage control is now measured, not assumed, and
the gain is additionally split by whether a homologous complex existed in the window.
**Remaining exposure:** n = 10, v2.3 only — AlphaFold Server exposes no template switch,
so the same control cannot be run for AlphaFold 3. In Limitations §11.


### 5.4 "AF3 and AF-Multimer aren't matched, so the comparison is confounded."
**Answer.** Stated in Limitations §4. Do not claim AF3 is better or worse than
AF-Multimer as architectures; claim only what a user gets from each access route under
default settings. Phrase every AF3-vs-AFM sentence that way.

### 5.5 "Your 'interface right, global wrong' result could be a scoring artifact." — **ANSWERED WITH DATA**
**Status: done.** Measured directly (Methods §2.5, `scripts/15_arrangement_error.py`).
H1 no longer rests on DockQ-versus-TM at all. It rests on two measurements that are
independent of each other and of metric normalisation: per-chain TM (is each chain
folded correctly?) and inter-chain rotation in degrees (are correctly folded chains
correctly placed?).
**Both are validated by construction**, which is the part to put in the response letter:
applied rotations of 0–90° are recovered to **0.00°** while per-chain TM stays at
**1.0000**, and a 60° hinge bend leaves 50-residue windows at **0.00 Å** while
whole-chain RMSD rises to **10.91 Å**. The DockQ-versus-TM comparison is retained but
demoted to "the metric-based version of the same claim".
**Remaining exposure:** the rotation term treats each chain as rigid, so a chain that is
itself distorted contributes to both terms; the window sweep only partly separates
these. In Limitations §11.
**A spectral domain parser was written and rejected** because its output depended on an
arbitrary split-quality threshold (it left 8G81's 539-residue ectodomain unsplit). It
ships in the code, unused, and the rejection is recorded in `PREREGISTRATION.md`. If a
reviewer asks for explicit per-domain numbers, the honest answer is that we declined to
report a quantity that was a function of a tuned parameter, and offered a parameter-free
multi-scale measure instead.

### 5.6 "Biological assembly 1 isn't always the biological unit."
**Answer.** Acknowledged in Methods §2.2. Where assembly 1 is questionable, say so per
target in the supplementary table rather than silently trusting it.

### 5.7 "Why these families? The set looks assembled to taste."
**Answer.** It was not: `scripts/02` applies I1–I8 and E1–E4 mechanically and
`data/dataset_exclusion_log.csv` records all 1,073 decisions. Put that sentence in
Results, with the exclusion log as a supplementary file. This is the strongest
structural defence the paper has — use it.

### 5.8 "Several references are at 4–5 Å; DockQ against them is noise."
**Answer.** Exactly why the low-resolution tier is reported separately and never
pooled. Never quote DockQ against a 4.8 Å reference to three decimals.

### 5.9 "Twelve of 29 are higher-order but you modelled 1:1."
**Answer.** Methods §2.2 gives the reasoning and Limitations §7 gives the confound.
Do not let any sentence imply the tools were tested on assembly prediction.

---

## 6. Additions that would most improve acceptance

In priority order. The first two are the ones a reviewer is most likely to demand.

1. ~~Sequence-identity-to-training-window measurement~~ — **DONE** (§5.2). It
   produced a publishable finding in its own right: half of a release-date-filtered
   "leakage-free" set had homologous complexes available during training.
2. ~~Direct measurement of inter-domain arrangement error~~ — **DONE** (§5.5). H1 is
   now a measurement, validated against synthetic deformations, rather than a
   comparison of two differently normalised scores.
3. ~~A templates-on arm~~ — **DONE** (§5.3, arm T). Quantifies template leakage, and
   the gain is split by whether a homologous complex was available.
4. ~~Per-interface rather than per-target analysis~~ — **DONE**. Reported alongside the
   per-target primary endpoint, with the within-target spread, so the choice of unit is
   visible rather than implicit. Note it does *not* raise effective n, as the original
   note assumed: interfaces within one assembly share a sequence, an MSA and a single
   prediction, so they are not independent. That is why the per-target figure stays
   primary.
5. **One or two blind predictions** of neuronal pairs lacking structures, reported
   with explicit confidence limits derived from this benchmark's own calibration
   results. Only worth doing if H2 shows confidence *is* informative — otherwise the
   benchmark says those predictions cannot be trusted, and making them anyway would
   contradict the paper.

---

## 7. Target venues

**Post to bioRxiv first, in all cases.** Category: Bioinformatics (cross-list
Biophysics and Neuroscience). It establishes priority, costs nothing, and these
benchmarks are routinely cited as preprints. Do it as soon as Results are final and
QC sections 1–4 pass.

Then, in order of recommendation:

| Rank | Venue | Why it fits | Watch out for |
|---|---|---|---|
| **1** | **Protein Science** (Wiley) | Published *both* closest-analogue benchmarks — Yin & Pierce 2022 [10.1002/pro.4379] and 2024 [10.1002/pro.4865]. The editors have twice judged "family-specific AlphaFold benchmark with failure analysis" to be in scope and of interest. Strongest precedent fit of any journal. | Will expect comparison against their own prior heterodimer and antibody numbers. Have §5.1 and the Discussion comparison ready. |
| **2** | **Journal of Chemical Information and Modeling** (ACS) | Published the chemokine-receptor benchmark [10.1021/acs.jcim.3c01835], which is this paper's design twin: one receptor family, global + interface metrics, confidence analysis, then a blind prediction. Explicitly welcomes method-evaluation work. | More chemistry/CADD-facing; lead with the methodology and the user-facing calibration message rather than the neurobiology. |
| **3** | **Bioinformatics** or **Briefings in Bioinformatics** (OUP) | Published Zhu *et al.* [10.1093/bioinformatics/btad424] and the AF3 benchmark [10.1093/bib/bbaf616]. Natural home for leakage-controlled evaluation; *Briefings* in particular likes comprehensive benchmarking. | *Bioinformatics* favours a new method or resource over a pure evaluation — pitch the leakage-partitioned protocol and released dataset as the reusable resource. n = 10 will be scrutinised hardest here. |

Two others worth considering if the above decline:
- **Proteins: Structure, Function, and Bioinformatics** — the CAPRI/DockQ community's
  home journal; very comfortable with small, carefully controlled benchmark sets.
- **Journal of Molecular Biology** (Computation Resources section) — if the
  neurobiological framing ends up carrying the paper.

**Probably not worth trying:** *Nature Methods* / *Nature Communications* (needs a new
method or a much larger study), or a neuroscience journal such as *Neuron* / *eLife*
(a prediction-accuracy benchmark will read as methodological there, with no new
biology). Reconsider a neuroscience venue only if you add the blind-prediction
extension *and* it produces a biologically testable claim.

---

## 8. Before you click submit

- [ ] Predicted structures deposited (Zenodo), DOI inserted in Data Availability
- [ ] Code repository public, with the commit hash used for the final numbers
- [ ] `PREREGISTRATION.md` included as a supplementary file — it is a major credibility
      asset for a small-n benchmark; do not leave it out
- [ ] Supplementary: S1 full benchmark set, S2 exclusion log (all 1,073), S3 per-target
      results, S4 per-interface results, S5 training-window homology per target
- [ ] AlphaFold Server terms of service respected and acknowledged
- [ ] Author contributions, funding, competing interests completed
- [ ] Someone who did not write it has read the Limitations section and agrees it is
      complete

## Scoring-pipeline validation — 2026-12-29

Run before any prediction was available, so that a failure in the scorer could not be
mistaken for a failure of the models. Each measurement was given a native structure
(`8E51-assembly1.cif`) as both model and reference; a correct implementation must
return the perfect score.

| Measurement | Result | Expected |
|---|---|---|
| DockQ v2, best interface | 0.999999999999814 | 1.0 |
| fnat | 1.0 | 1.0 |
| Global TM-score (TM-align) | 1.0000 | 1.0 |
| Global RMSD | 0.0000 Å | 0.0 |
| Median per-chain TM | 1.0 | 1.0 |
| Worst-chain TM | 1.0 | 1.0 |
| Max inter-chain rotation | 0.0 deg | 0.0 |
| Max inter-chain centroid shift | 0.0 Å | 0.0 |

This exercises the whole path: locating the DockQ binary, parsing mmCIF, detecting
interfaces, parsing DockQ's JSON, the tmtools call, and the arrangement module's
Kabsch superposition. All 29 reference assemblies are present in `data/pdb/`.

### Three pipeline bugs found and fixed in the same pass

1. **`08` expected five models per target.** The one-model deviation would have made
   every target/arm pair fail the integrity gate. The expected count is now derived
   from named constants (`NUM_MODELS`, `NUM_SEEDS_PRIMARY`, `NUM_SEEDS_VAR`) that
   mirror the notebook's flags.
2. **`08` and `09` expected `predictions/<arm>/<target>/`.** `colabfold_batch` writes
   every target of an arm flat into one directory, prefixed with the job id, which is
   the layout both run notebooks produce. `08` reported "directory absent" for all 29
   targets; `09` would have silently skipped every one. Both now accept either layout.
3. **`09` skipped unreadable targets silently.** A layout mismatch therefore produced
   an empty results table indistinguishable from "nothing was predicted". Skips are
   now collected, listed, and flagged as a pipeline bug rather than a small *n*.

Bugs 1 and 2 were each sufficient on their own to stop the project dead at the moment
results arrived. They were found by running the gate against a two-target synthetic
fixture, one correct dimer and one deliberate monomer: the dimer passed and the monomer
was caught with the expected message. The fixture was deleted afterwards, and
`results/` was confirmed empty, so no synthetic value can reach the manuscript.

## Scoring bug found on first real data — 2026-12-29

The first real predictions exposed a bug that the native-vs-native validation
could not: **TM-score and the arrangement measures were comparing a 1:1 model
against the whole biological assembly.**

`scripts/09` passed `data/pdb/<PID>-assembly1.cif` to `global_tm` and to
`arrangement.analyse`. Neither searches chain mappings. TM-align concatenated
all native chains and `tm_norm_chain2` normalised by the *reference* length, so a
two-chain model against an eight-chain reference is capped near
n_model_chains / n_native_chains however good it is. Chain-to-counterpart
matching by sequence is also ambiguous when four copies of a chain are
identical, which made the inter-chain rotation arbitrary for those targets.

Effect on the three higher-order targets in hand:

| Target | Assembly 1 | TM before | TM after | RMSD before | RMSD after |
|---|---|---|---|---|---|
| 7ZA3 | A4B4 (8 chains) | 0.165 | 0.579 | 4.43 | 2.82 |
| 9N4T | 6 chains | 0.177 | 0.529 | 6.93 | 6.41 |
| 8G81 | A2B2 (4 chains) | 0.417 | 0.778 | 4.45 | 2.93 |
| 7MRS | true 1:1 dimer | 0.825 | 0.825 | 3.73 | 3.73 |

**Why this mattered more than an ordinary bug.** The error was *flattering to a
pre-registered hypothesis*. H4 predicts that large, multi-chain assemblies are
modelled worst. The bug depressed fold accuracy on exactly the higher-order
targets and on no others, so it would have produced apparent support for H4 from
an artifact of the reference, while the targets whose assembly is genuinely 1:1
were untouched. Nothing in the numbers themselves looked wrong; it surfaced only
because TM 0.165 for a 732-residue complex was implausible enough to check
against the native chain composition.

**The fix, and what it deliberately does not change.** A new `native_pair()` in
`scripts/09` extracts one copy of the interface — the chain pair with the most
inter-entity contacts in `data/interface_pairs.csv`, i.e. the "largest
heterotypic interface in the reference" that PREREGISTRATION.md already names as
the unit of the primary endpoint — caches it under `data/pdb_pairs/`, and hands
it to TM and the arrangement measures.

**DockQ is untouched and still scores against biological assembly 1**, because
PREREGISTRATION.md lines 100-102 commit to exactly that and DockQ searches chain
mappings itself. Every DockQ value above is identical before and after. This is
a bug fix to two secondary descriptive measures, not a change of endpoint or of
analysis: the primary result is unaffected by it either way.

Re-validated after the change: `15_arrangement_error.py --self-test` 2/2 PASS,
and native-vs-native through the new code path still returns TM 1.0, RMSD 0.0.

## Two bugs in the submission gate itself — 2026-12-29

`scripts/17_check_tex.py` is the check that decides whether the paper may be
circulated. Both of its placeholder counts were wrong, in opposite directions.

**Undercount (the dangerous one).** The tally was
`count("\awaiting{") - count("\newcommand{\awaiting}")`. The definition in
paper.tex is `\newcommand{\awaiting}[1]{%`, whose `\awaiting}` never matches
`\awaiting{`, so the subtraction removed a genuine call site rather than the
definition. The count was always one too low. With a single unfilled marker
remaining it would have reported **0** and `--submission-ready` would have
passed a paper containing a visible placeholder. Fixed with a negative
lookbehind, which also stays correct if the definition is rewritten as
`\newcommand{\awaiting}{...}`.

**Overcount.** Every figure is wrapped in `\IfFileExists`, whose else-branch
draws a box reading `\awaiting{<file>.png}`. That box is never typeset while the
image is present, so counting it reported unfilled results that do not exist --
7 of a reported 17. Figure placeholders are now excluded from the tally and
reported separately, and a placeholder whose image is genuinely absent is raised
as a problem instead of disappearing. Verified by moving
`figures/fig3_confidence.png` aside: the check reported
"figure placeholder with no image on disk: fig3_confidence.png" and still did not
count it as an unfilled marker. The file was restored immediately.

Net effect: the reported figure went 18 -> 17 (figure exclusion) -> 10 (after
six Results sections were written) -> 5 (after the undercount fix). Five genuine
markers remain: the abstract, H3, H6, sampling variability, and the accuracy
conclusions -- each of which needs stage-two predictions.

## pDockQ2 and ipSAE were promised but never extracted — 2026-12-29

The H2 section commits to a ROC-AUC for pDockQ2. ColabFold writes `pdockq`,
`pdockq2` and `ipsae` into each score JSON as dicts keyed by chain pair, and
`scripts/09` extracted none of them, so no column existed from which that
number could have been computed. Added to `conf_colabfold()` (averaged over the
directed entries, so the value does not depend on chain naming order) and to the
H2 measure list in `scripts/10`.

## The run watcher reported a finished run that was still queued — 2026-12-29

`cmd_watch` in `scripts/21_kaggle_launch.py` decided the run was over by
searching the whole reply for the substrings "complete", "error" and "cancel".
A DNS failure --- `HTTPSConnectionPool(host='api.kaggle.com' ...)
NameResolutionError ... Max retries exceeded` --- contains "error", so the
watcher matched it, **exited with status 0, and reported stage two finished
while the kernel was still QUEUED**. Nothing was lost, because the fetch that
followed showed no new output, but the failure mode is the dangerous kind: a
transient network fault presented as a successful result.

Fixed. The decision now rests only on the status token parsed out of
`KernelWorkerStatus.<STATE>`; a reply that does not contain one is treated as
"ask again later" with exponential backoff, and after 24 consecutive
unreadable replies the watcher gives up reporting the outcome as **UNKNOWN**
(exit 2), never as success. Verified against six recorded replies: DNS error and
the expired-token permission error both retry; QUEUED and RUNNING continue;
COMPLETE exits 0; ERROR exits 1. The permission case matters too, because the
Kaggle OAuth token expires roughly hourly and refreshes by itself, so a denied
poll is routine and must not end a watch.

## The 10RJ memory failure is confirmed as ours, not the hardware's — 2026-12-30

Stage two produced 10RJ successfully in **both** arm T (templates on) and arm V
(five seeds), on the same Tesla T4 with the same 15 GB that the core run failed
on. The only relevant change was removing `XLA_PYTHON_CLIENT_ALLOCATOR=platform`,
which silently cancels `TF_FORCE_UNIFIED_MEMORY=1` by servicing every allocation
straight from the driver with no oversubscription.

This matters beyond the one target. Had it not been retried, the paper would have
carried a caveat implying that 1776-residue assemblies are beyond a 15 GB card
for ColabFold -- a claim about the method that was in fact a claim about our own
misconfiguration. The two rows in `data/not_attempted.csv` remain correct for the
core arms as actually run, and must stay until those arms are re-run; but the
reason text should not be read as a statement about feasibility.

Recommended: re-run 10RJ in arms A1/A2 so Set A primary is complete at n=10.

## Two whole arms were silently never scored — 2026-12-30

`scripts/09_score_predictions.py` defaulted to `--arms afm_v3 afm_v2 af3`. The
templates arm (`afm_v3_tmpl`, arm T) and the multi-seed arm (`afm_v3_seeds`,
arm V) were not in that list, so a plain run scored neither -- and then printed

    all 56 target/arm pairs scored

which reads as a complete job. `scripts/08` had already reported both arms as
`ok` (10 and 5 targets), and both were downloaded and present on disk. Nothing
in the output said anything was missing. H6 and the entire sampling-variability
analysis depend on these two arms.

Two separate defects, fixed together:

1. **Arm T was missing from the default arm list.** Added. The success message
   now names the arms it actually scored, so an arm that was never in the list
   cannot hide behind a plausible-looking total.
2. **Nothing ever wrote `results/scores_seeds.csv`.** `scripts/10_analyze.py`
   reads that file to establish the sampling-variability floor, and prints
   "Until it is, no difference between arms should be called meaningful" when it
   is absent. The producing code did not exist, so that guard could never be
   satisfied no matter how many times the arm was run. Added `score_seeds()`,
   which scores all five seeds of each of the five variability targets (25
   models) with the same `run_dockq` against assembly 1, one row per
   (target, seed).

Arm V is deliberately kept OUT of the per-target table: it has five models per
target and would duplicate `pdb_id` rows, inflating n in every per-target
statistic. It goes only to `scores_seeds.csv`.

## scripts/12 was guarding the archived draft, not the paper — 2026-12-30

`scripts/12_check_numbers.py` reads `paper/MANUSCRIPT.md`. That file is the
superseded Markdown draft; the submission document is `paper/tex/paper.tex`. The
Markdown draft still carries 22 `{{...}}` placeholders, which is exactly what an
archived draft should carry, and 12 reported them as a FAIL.

Two things were wrong with that. The failure itself was spurious. More
importantly, a reader seeing "20 dataset numbers ok" from this script would
reasonably conclude the *paper* had been checked -- it had not. Pointing 12 at
the .tex was tried and rejected: every pattern is written for Markdown phrasing
and returned `None` against LaTeX, so it would have produced 20 confident
failures on a correct document.

The real guard already exists. `scripts/17_check_tex.py::check_numbers()`
validates the same quantities against the same data files with LaTeX-aware
patterns, over whitespace-normalised text so that a phrase wrapping across lines
still matches. It reports clean.

Fixed: 12 now detects the SUPERSEDED banner, reports the remaining placeholders
as expected rather than failing, and names `scripts/17` as the check that covers
the submission document.

## Final verification — 2026-12-30

- `scripts/08`: all four prediction arms ok (`af3` not run, 29 missing by design)
- `scripts/09`: 66 per-target pairs + 25 per-seed models scored
- `scripts/10`: full report written, all hypotheses analysed
- `scripts/12`: 0 problems
- `scripts/17 --submission-ready`: **exit 0, zero unfilled markers**
- `tectonic`: compiles clean, **15 pages**, 7 figures all present and guarded
- references: 21 verified, every in-text citation maps to the right row

## The paper claimed an AlphaFold 3 benchmark that was never run — 2026-12-30

The most serious defect found in this project, and the only one no script could
have caught.

The manuscript's title, abstract, keywords, first contribution and conclusion all
announced a benchmark of "AlphaFold-Multimer **and AlphaFold 3**". Table I listed
arm A3 (AlphaFold 3, 29 targets) as part of the design. The limitations section
carried two bullets discussing that arm's MSA mismatch and the constraints
AlphaFold Server places on it. **Zero AlphaFold 3 predictions have ever existed**;
`predictions/` contains only `afm_v2`, `afm_v3`, `afm_v3_tmpl` and `afm_v3_seeds`.

Earlier on the same day one part of this was corrected: a Methods sentence reading
"AlphaFold 3 **was run** through AlphaFold Server" — false in the past tense — was
replaced with an explicit statement that the arm is not included. That fix was
applied in one place and left thirteen others standing, including the two a
reviewer reads first.

### Why no check caught it

`scripts/17_check_tex.py --submission-ready` passed throughout, exactly as
designed. It counts `\awaiting{}` placeholders, and a wholly absent arm leaves no
placeholder behind: there was nothing unfilled, because nothing had been written
to fill. `scripts/12_check_numbers.py` validates dataset quantities against data
files and reported 0 problems, correctly — the dataset numbers were never wrong.
`scripts/08_check_predictions.py` reported `af3` as absent on every run, and that
report was accurate and ignored.

This is the structural limit of the whole QC approach, and it belongs on record
next to the four earlier instances of the same pattern (arms never scored, the
undercounting gate, the watcher that read "error" as completion, and 12 guarding
the archived draft):

> **The gates verify that claims are filled in, not that they are true.** A claim
> with no evidence behind it at all is invisible to every one of them. Only
> reading the manuscript against the inventory of what was actually run can catch
> it.

### What was changed

Fourteen edits to `paper/tex/paper.tex`:

| Location | Change |
|---|---|
| title | "and AlphaFold 3" removed |
| abstract | evaluates AlphaFold-Multimer v2.2 and v2.3 |
| keywords | AlphaFold 3 removed |
| §I-B cutoffs | 2021-09-30 attributed to v2.3 alone |
| contribution 1 | "first benchmark of AlphaFold-Multimer" |
| §III dataset split | "all three models" → "both models"; Set B inside "the v2.3 window" |
| §III-E protocol | "not included in this version" → "not evaluated here; left to future work" |
| limitations | **two bullets deleted** (AF3/AFM MSA mismatch; AlphaFold Server constraints) |
| limitations | templates-on bullet no longer "unpaired to AlphaFold 3" |
| limitations | **one bullet added**: AF3 not evaluated, three arms designed and two reported |
| conclusion | "and AlphaFold 3" removed |
| data availability | predictions are ColabFold only; prepared AF3 inputs noted as unrun |
| Fig. 1 caption | leakage-free for v2.3 |
| **Table I** | **arm A3 row deleted** |
| Table II caption | cutoff of AlphaFold-Multimer v2.3 |

Eleven AlphaFold 3 mentions remain and all are legitimate: background in the
introduction, Peng *et al.* as a cited prior AF3 benchmark, the §III-E disclosure,
the new limitation, the released-inputs note, and two bibliography entries.

The design history is deliberately preserved rather than erased. Both §III-E and
the new limitation state that the study was designed with three model arms and
reports two. Silently rewriting the paper as though AlphaFold 3 had never been
planned would misrepresent the record as much as claiming the arm had run.

### Verification after the fix

- `tectonic`: compiles clean, **15 pages** (unchanged), 7 figures present and guarded
- `scripts/17 --submission-ready`: exit 0, 0 unfilled markers, 21/21 references cited
- `scripts/12`: 0 problems, 20 dataset numbers match
- rendered page 1 read back from the PDF to confirm the printed title

**And the point that matters: every one of those checks passed before this fix as
well, identically.** Nothing in the toolchain distinguishes the corrected paper
from the uncorrected one. The printed title was confirmed by reading the rendered
PDF, not by a gate.

### Addendum: the Arabic explainer carried the same claim — 2026-12-30

`paper/EXPLAINER_AR.pdf` is an 8-page Arabic explainer for a non-specialist
reader, and it repeated the AlphaFold 3 claim independently of the manuscript.
Three of its five AF3 mentions were corrected in `paper/EXPLAINER_AR.html`:

- **subtitle** — described the project as a benchmark of AlphaFold-Multimer *and
  AlphaFold 3*; now AlphaFold-Multimer only.
- **the framing question** ("what the project asks") — same removal.
- **the arms table** — the A3 row now reads `29 — لم تُشغّل` (not run), and a new
  paragraph after the table states the arm was never run, why AlphaFold Server
  requires human submission, that AF3 was removed from the paper on 2026-12-30,
  and that the study was designed with three model arms and reports two.

Two mentions were deliberately left: the training-cutoff table (2021-09-30 for
AlphaFold 3 is a true published fact) and the description of `scripts/06`, which
does genuinely prepare AlphaFold Server job files. The table heading already read
"the five *planned* arms", so keeping A3 there with an explicit not-run marker
preserves the design history, as in the paper.

PDF rebuilt with headless Chrome: still 8 pages, subtitle and arms note confirmed
by reading the rendered text back.

> **Worth noting for next time:** this document was not found by the search that
> produced the manuscript fix. It surfaced only because the deliverables table in
> `HANDOFF.md` was read afterwards. A claim removed from the paper is not removed
> from the project — `paper/EXPLAINER_AR.html`, `README.md`, `HANDOFF.md` and
> `PROJECT_STATUS.md` each restated it in their own words.

## Every Results number checked against the stats report — 2026-12-30

The one check no script performs, and the last blocking item. Performed by reading
all eleven Results subsections against `results/stats_report.md`,
`results/scores_per_target.csv`, `results/scores_seeds.csv` and
`results/table4_covariates.csv`, then sweeping the section programmatically.

**62 confidence intervals appear in the Results. 60 were located verbatim in the
stats report; the remaining 2 are the H4 rotation covariate, which the report
prints as table columns rather than bracket notation, and were confirmed against
`table4_covariates.csv`.** Point estimates, CAPRI class counts, success rates,
per-target DockQ values, the five-seed ranges and standard deviations, the
novelty-stratum split and the covariate list were all checked individually.

### Ten corrections

Nine were confidence intervals that no longer matched the report:

| § | Quantity | Paper had | Report has |
|---|---|---|---|
| H1 | ρ(worst chain TM, rotation) v2.2 | [0.111, 0.887] | [0.105, 0.895] |
| H1 | ρ(worst chain TM, rotation) v2.3 | [−0.250, 0.737] | [−0.316, 0.719] |
| H2 | −interface PAE v2.3 | [0.714, 1.000] | [0.700, 1.000] |
| H2 | interface pLDDT v2.2 | [0.395, 1.000] | [0.375, 1.000] |
| H2 | interface pLDDT v2.3 | [0.214, 1.000] | [0.250, 1.000] |
| H5 | ρ(identity, DockQ) v2.2 | [−0.684, 0.890] | [−0.670, 0.895] |
| H5 | ρ(identity, DockQ) v2.3 | [−0.597, 1.000] | [−0.607, 1.000] |
| H4 | ρ(rotation) v2.2 | [−0.982, −0.182] | [−0.948, −0.178] |
| H4 | ρ(rotation) v2.3 | [−0.947, 0.026] | [−0.940, 0.043] |

**Cause, which matters more than the individual values.** Every point estimate
matched exactly while only intervals drifted. `scripts/10_analyze.py` seeds its
bootstrap once at module level (`RNG = np.random.default_rng(0)`) and draws from
that single generator sequentially, so each interval depends on *how many
bootstrap calls precede it*. Adding arms T and V to the analysis (QC items of
2026-12-30) changed the call order and shifted every downstream interval. The
prose had been copied from a report generated before that change.

The pipeline is nonetheless deterministic: re-running `scripts/10_analyze.py`
reproduces `results/stats_report.md` byte-for-byte, which was verified rather than
assumed. The paper has been synced to the current report.

> **Standing hazard.** Any future change to the *number or order* of `boot_ci`
> calls in `scripts/10` will silently shift every interval after the change, while
> leaving all point estimates untouched — so the paper will look right and the
> gates will pass. After any edit to `scripts/10`, re-run it and re-check the
> intervals. Giving each call its own generator keyed to the data would remove the
> hazard, at the cost of re-syncing every interval once more.

### The tenth correction is not a drift, it is a reversed fact

§ Sampling variability stated:

> "9N4T straddles the CAPRI acceptable threshold: three of its five seeds land at
> or above 0.23 and two fall below."

`results/scores_seeds.csv` gives 9N4T at 0.3498, 0.2293, 0.0764, 0.2324, 0.2262.
**Two seeds reach 0.23 and three fall below** — the counts were the wrong way
round. The corrected text also notes that two of the three failures (0.229, 0.226)
miss the threshold by under 0.005, which makes the section's point about seed
sensitivity stronger, not weaker. The same reversal had propagated into
`PROJECT_STATUS.md` and was corrected there.

An eleventh item: §H4 gave the unresolved-fraction correlation range as
"between −0.468 and 0.650". The −0.468 is `n_chain_breaks_a` for v2.3, a different
covariate; the actual `frac_unresolved` range is −0.450 to 0.650. Corrected.

### Verification after the corrections

- `tectonic`: clean, 15 pages, no undefined cross-references in the rendered PDF
- `scripts/17 --submission-ready`: exit 0
- `scripts/12`: 0 problems
- `scripts/11`: 21 references verified, citations map correctly
- programmatic sweep: 62/62 intervals now trace to a generated file

> **What this episode says about the earlier ones.** Four previous QC entries
> describe checks that reported success without verifying their claim. This is the
> inverse and worse: a human-only check that was *listed as outstanding in two
> documents for a day* while the paper was described as complete and
> submission-ready. The gate output said nothing false; the gap was that no gate
> covered this at all, and the status documents said so in a line that was easy to
> read past.

## Reformatted for Bioinformatics, and floats moved inline — 2026-12-30

Two changes requested together; the second turned out to need a change of
architecture, not just a move of text.

### Class: IEEEtran to oup-authoring-template

`oup-authoring-template` is the class OUP supplies for *Bioinformatics* and its
sister journals, and it is on CTAN, so the paper still builds anywhere without a
manual install — the property the IEEEtran version had and that we did not want to
lose. Conversion work:

| Was | Now |
|---|---|
| `\documentclass[journal]{IEEEtran}` | `\documentclass[unnumsec,webpdf,contemporary,large,namedate]{oup-authoring-template}` |
| `\begin{abstract}`, `\begin{IEEEkeywords}` | `\abstract{}`, `\keywords{}` |
| `\IEEEpeerreviewmaketitle`, `\markboth{}{}` | `\maketitle`, `\authormark{}` + `\titlemark{}` |
| `\IEEEPARstart{T}{he}` | plain text (no OUP equivalent) |
| `\author{...\thanks{...}}` | `\author[1,$\ast$]{}`, `\address[1]{}`, `\corresp[$\ast$]{}` |

Four things the class does **not** provide had to be supplied or rerouted:

1. **`description`** is undefined — the class is not built on `article`, and
   `enumitem` patches `description` unconditionally when it loads, so loading
   enumitem aborted the run. Defined before enumitem.
2. **`\today`** is undefined. Defined in the preamble.
3. **No author-note hook.** `\appnotes` is the paper-*category* banner and is set
   in caps, so the preprint status from `authors.json` rendered as a shouting
   headline. It now goes to `\access`, the publication-status slot of the same
   metadata block, and `\appnotes` carries "Original Paper".
4. **natbib defaults to author-year**, which is *Bioinformatics* house style, so
   the plain `\bibitem{key}` entries were incompatible. Rather than forcing
   numeric with `\setcitestyle`, all 21 entries were given `[Author et al.(Year)]`
   labels and the class was given `namedate`.

Two labels could not be derived mechanically and were set by reading the entry:

- **`zang2021`** — a naive "last year in the entry" rule returned **2020**, which
  is the year inside the DOI `10.1016/bs.ctdb.2020.11.008`. The paper is 2021.
- **`deepmind_v23`** — a software release note with **no publication year at all**,
  only an access date of 27 Dec 2026. Labelling it `DeepMind(2026)` would have
  cited the day we looked at it as the year of the work; labelling it
  `DeepMind(2022)` would assert a date the reference does not carry. It is
  labelled **`DeepMind(v2.3.0)`**, which is what the note actually identifies.

The reference *entries* themselves are left in their current consistent format
rather than restyled to OUP's. They are the one fully verified part of the paper —
21 DOIs resolved against Crossref — and rewriting 21 of them by hand is where a
transcription error would most likely be introduced for a purely typographic gain
that OUP applies at production anyway.

### Floats: from one block at the end to one slot each, in place

All twelve referenced floats had been defined in two generated blocks at the end
of the file, 181 to 949 lines after the text that cites them. LaTeX cannot place a
float before its definition, so every one of them piled up at the back of the PDF.

Moving them by hand would not have held: `scripts/16_make_tex_tables.py` rewrote
both blocks wholesale on every run and would have herded them straight back.
**The generator was changed instead.** Each float now has its own marked slot:

    %% <<< SLOT fig:accuracy
    ... generated float ...
    %% >>> END SLOT fig:accuracy

`scripts/16` fills a slot *wherever it sits in the file*, so a float can be moved
by moving its marked region and regeneration follows it. `scripts/17` gained
matching checks: every expected slot present, opened and closed in order, and
containing the `\label` it is named for. Both negative cases were tested — deleting
a marker and emptying a slot each make the gate fail.

Placement result, caption page against first-mention page:

| | Fig. 1 | Fig. 2 | Fig. 3 | Fig. 4 | Fig. 5 | Fig. 6 | Fig. 7 |
|---|---|---|---|---|---|---|---|
| gap | same | same | +1 | +1 | +1 | same | same |

Tables 1, 3 and 5 land on the citing page or the next; Table 4 is +3 because it is
forward-referenced from the Methods; Table S1 is supplementary and sits at the end
by design, now numbered S1 rather than continuing the main sequence.

Two figures had to be re-cited to be placed sensibly: `fig:dataset` and
`fig:homology` were referenced **only** from the Discussion and Conclusion, with
nothing pointing to them from the Results section that actually describes the
benchmark set and the homology measurement. Both are now cited there as well, and
placed there; the later references remain as back-references.

### A third AF3 leak, found while doing this

`scripts/16` still contained the AlphaFold 3 claims in **three** places: the
Table II caption, the `A3 & AlphaFold 3` row of the arms table, and the Fig. 1
caption. **Running the generator would have reinstated all three in the paper.**
This is the third time the same lesson has had to be learned in two days: the
AlphaFold 3 claim lived in the manuscript, in four project documents, in an Arabic
explainer, and in the code that writes the manuscript. Fixed.

### Verification

- `tectonic`: clean, **13 pages** (down from 15 — OUP sets more compactly)
- `scripts/16`: fills 12 slots, author block complete, 7 figures placed
- `scripts/17 --submission-ready`: exit 0, with the new slot checks
- `scripts/12`: exit 0 — `scripts/11`: exit 0, 21 references
- front matter, running heads (verso `Yousef`, recto the short title) and
  "Supplementary Table S1" all confirmed by reading the rendered PDF

## Second author added; author block completed — 2026-12-30

Two Google Scholar profiles were supplied: the first author's own and that of
**Amena Mahmoud**, Associate Professor in the Department of Bioinformatics at
E-JUST. Both list the same department, which resolved the one field that had been
blocking submission since the project began.

**Department.** `paper/authors.json` now reads "Department of Bioinformatics,
Egypt-Japan University of Science and Technology (E-JUST), New Borg El-Arab City,
Alexandria 21934, Egypt". It was taken from the first author's own profile
("Undergraduate, Department of Bioinformatics, E-JUST") and cross-checked against
the supervisor's, not inferred from the project's subject matter.

**Co-author.** Added on the first author's explicit instruction, with the stated
role that she supervised the whole project. It was *not* done when the profiles
were first supplied, because a link to someone's profile is not that person's
consent to be named, and authorship asserts both contribution and responsibility.
Changes made together, so that no part of the paper still claims a single author:

| Location | Change |
|---|---|
| author block | `\author[1]{Amena~Mahmoud}` added, same affiliation |
| running head | `\authormark` now "Yousef and Mahmoud" |
| Author Contributions | rewritten: A.S.M.Y. carried out the work, A.M. supervised throughout and reviewed; both approve and accept responsibility |
| Use of AI Assistance | "The author takes full responsibility" to "The authors take" |
| Conflict of Interest | "The author declares" to "The authors declare" |

`scripts/16` was also changed: `\authormark` produced "Yousef et al." for any
multi-author paper, which is wrong for exactly two — it now gives "Yousef and
Mahmoud" and reserves "et al." for three or more.

**No e-mail is recorded for the second author.** Scholar confirms a verified
ejust.edu.eg address but does not publish it. Deriving one from the first author's
pattern would be a guess at a real person's contact details on a paper that will
carry it, so the field is left empty with a note, and she is not listed as a
corresponding author. Add it to `authors.json` and set `corresponding` if she
should be.

> **Outstanding and worth stating plainly:** the second author has not seen the
> manuscript. Her name is now on an AI-assistance disclosure, a joint
> responsibility statement and a conflict-of-interest declaration. Those are
> statements about her, made on her behalf, and she should read them before
> anything is submitted.

Verified: `tectonic` clean at 13 pages; byline, running head and all three
backmatter sections read back from the rendered PDF; `scripts/17
--submission-ready`, `12` and `11` all exit 0; a sweep of the rendered text finds
no remaining singular-author phrasing.

## Prose audited against the humanizer patterns — 2026-12-30

Requested as "humanize all the paper". Two findings worth recording: what the
audit actually said, and a checker bug the change exposed.

### There was one skill, not a set

`humanizer` was already available; a search for further humanizing or
writing-style skills returned nothing. Nothing was downloaded, because there was
nothing to download.

### The paper was already clean on almost every documented tell

Measured over the ~7,000 words of body prose, excluding generated floats:

| Pattern | Hits |
|---|---|
| AI-overused vocabulary (delve, pivotal, crucial, leverage, robust, foster, underscore, …, 44 terms) | **3**, all "additionally" |
| `, highlighting/underscoring/emphasizing…` tacked-on clauses | 0 |
| "not just X, it's Y" / "not only… but also" | 0 |
| copula avoidance ("serves as", "stands as", "acts as") | 0 |
| "In summary" / "In conclusion" / "Overall" | 0 |
| hedging stacks ("may potentially", "could possibly") | 0 |

The three "additionally" are genuine mid-sentence adverbs ("no benchmark in this
literature additionally measures…", "each chain is additionally fitted…"), not
the paragraph-opening connector the pattern targets. They were left.

Rhythm is uneven in the way human prose is: 299 sentences, mean 28.6 words,
SD 20.8, shortest 4 words and longest 261. Not the flat 3-to-4-sentence
paragraphs the pattern describes.

### The one real tell was emphasis, and it was heavy

84 `\textbf{}` in total, 72 of them in running prose. Classified by hand:

- **22 bolded bare numbers** mid-sentence ("**29** complexes", "**1,073**
  screened", "**0.825**") — removed.
- **14 bolded whole sentences** used as emphatic claims ("**H3 is not supported
  by this experiment.**", "**The median badly understates the problem…**") —
  removed. The sentences are unchanged; only the bold is gone. These claims are
  load-bearing and should be carried by their position and wording, not by
  typography, which is also what a journal expects.
- **Kept (36):** table column and row headers, `\item` labels in the limitations
  and contributions lists, bold run-in paragraph headings ("*Per-chain fold
  accuracy.*"), and the defined terms *A-novel* / *A-homolog* on first use.

Bold in running prose: **72 to 36**.

Em-dashes were left alone. There are 59, one per 144 words, and in this register
they are overwhelmingly parenthetical asides rather than the punchy sales
emphasis the pattern describes. The skill's own caveat applies: these are signs,
not proof, and the real fix is specificity and accuracy, which this text already
has.

### What was deliberately NOT done

No wholesale rewrite. The audit found no vocabulary or structural problem to fix,
and rewriting 299 sentences would have put two things at risk for no measurable
gain: the 62 confidence intervals verified earlier the same day, and the precise
statistical hedging the paper depends on. "A failure to detect, not a
demonstration of absence" and "underpowered by design and we draw no conclusion
from it" are not padding — turning either into cleaner, punchier prose would
misstate the result.

**Numbers were verified unchanged, not assumed unchanged.** All 1,721
reader-visible numbers are identical before and after. A first comparison showed
2331 numeric tokens against 2330, which was chased down before going further and
proved to be a tokenisation artefact: unbolding `\textbf{2}.` merges the digit
and the following full stop into one token for a naive `[\d.]+` scan.

### The change exposed a real checker bug

`scripts/17_check_tex.py` matched eleven dataset numbers with `\\textbf\{` written
into the pattern, so removing the bold made all eleven checks fail:

    number check: pattern for 'candidates excluded' not found in .tex
    number check: pattern for 'final set size' not found in .tex
    ...

**The gate failed loudly rather than passing**, which is the behaviour every
earlier QC entry in this file was written about not getting. But the coupling was
wrong: whether a number is correct has nothing to do with whether it is bold. All
eleven patterns now accept the value with or without `\textbf{}` around it, so
re-styling the paper can no longer silently disarm its own number checking.

### Verification

`tectonic` clean at 13 pages; `scripts/17 --submission-ready`, `12` and `11` all
exit 0; sample sections read back from the rendered PDF.

## Checked against the Bioinformatics author guidelines — 2026-12-30

First time the paper has been compared against the journal's actual requirements
rather than an assumption about them. **The format is not submission-ready.** The
guidelines page was only partly retrievable, so this check is partial and says so.

### Retrieved, and the paper fails

| Requirement (verified, "Types of Manuscript") | Paper |
|---|---|
| Original Paper: "Up to 7 pages; this is approx. 5,000 words. excluding figures" | **13 pages**, ~6,400 words of main text |

Per-section prose, floats excluded: Introduction 707, Related Work 262, Methods
1,878, Results 2,611, Discussion 645, Conclusion 298 (6,401 main text; 6,742 with
back matter; abstract a further 447).

Over on both measures: roughly **1,400 words** above the word guide and **6 pages**
above the page limit. The page overage is worse than the word overage because the
paper carries **7 figures and 6 tables**, five of them full width. That float load
is the main driver and cannot be fixed by trimming prose alone.

*A first count of 3,456 words was wrong and was corrected before being acted on.
The regex stripped `\command` sequences without preserving the surrounding word
boundaries and dropped roughly half the body. The per-section count above is the
one to use.*

### Retrieved, and the paper is fine or nearly so

- **Data availability statement** is required; the paper has one.
- **ML training-data subsection**: "Papers using machine learning must contain a
  dedicated subsection clearly describing the composition of the training dataset",
  in Methods for Original Papers. Arguably not applicable (no model is trained
  here) but the paper does describe training windows; worth a look.
- **Leave-one-out** is an editorial-rejection trigger; not used here.

### Retrieved, and needs action

- **ORCID iD is required at submission.** `paper/authors.json` records none for
  either author.
- **CRediT roles are required.** The paper has an Author Contributions section in
  prose, not CRediT taxonomy terms.
- **AI disclosure placement.** The guidelines name two different places and they do
  not agree with each other: the authorship section says disclose "both in cover
  letters to editors and in the Methods or Acknowledgements section", while the LLM
  section says declare it "in the supplementary materials". The paper has a
  standalone "Use of AI Assistance" section, which is neither. A cover-letter
  disclosure does not exist yet. Which rule governs should be confirmed with the
  editorial office rather than guessed.

### NOT retrieved — the format cannot be certified

The "Preparing your manuscript" section of the author guidelines never appeared in
the retrieved text, and academic.oup.com served a Cloudflare bot challenge to the
browser, which was not worked around. So these remain unverified:

- **Whether a structured abstract is required**, and with which headings. The paper
  has a 447-word narrative abstract. If Bioinformatics wants
  Motivation / Results / Availability and Implementation / Contact, the abstract
  needs rewriting, not editing.
- **Reference style** (author-year vs numbered) and entry format. The paper uses
  natbib author-year on the assumption that this is OUP house style.
- **Figure resolution and colour rules.**
- **Which LaTeX template the journal specifies.** The conversion to
  `oup-authoring-template` was an assumption and has never been checked against a
  Bioinformatics instruction naming that class.

Note also that the journal accepts **Format-Free** first submissions, in which case
the template matters less at submission but the word and figure limits still apply.

**Status: not ready to submit on formatting grounds.** The length overage is
certain; the abstract, reference and template questions are open and need the live
guidelines page or the editorial office.

## Cut plan executed, Parts 1-3 — 2026-12-30

13 pages to 9, with a 6-page supplement. The plan's own estimate was 8-9 pages, and
it did not promise 7; that is still not reached, and the reasons are below.

### Result

| | Before | After |
|---|---|---|
| Main paper | 13 pages | **9 pages** |
| Main text | 6,401 words | **5,531 words** (cut 870, 14%) |
| Figures in main text | 7 (5 full width) | **4 (0 full width)** |
| Tables in main text | 6 (3 full width) | **2** |
| Supplement | none (a section at the back) | **6 pages, own file** |

### Part 1, figures

`fig2` and `fig4` were each reduced to one panel in `scripts/10_analyze.py`, their
companion panels becoming Supplementary Figs. S4 and S5. `figA`, `figB` and `figC`
moved to the supplement. No figure in the main text is full width any more; `WIDE_FIGS`
in `scripts/16` is now the supplementary set only.

Re-running `scripts/10_analyze.py` left `results/stats_report.md` **byte-identical**,
which was checked before anything downstream was touched: the figure code reads saved
frames and consumes no RNG draws, so the shared sequential generator is undisturbed.

### Part 2, tables

`tab:dataset` is gone from the main text. Its two columns that the supplementary table
lacked, `Method` and `Iface res.`, were added to `tab:supp_dataset`, so no per-target
datum was lost. `tab:arms` was folded into prose in Section~\ref{subsec:protocol}; its
caption carried the templates-off rationale, which is load-bearing for every accuracy
claim, so that moved into the text rather than going.

A **sixth main-text table** turned up that the float inventory had missed:
`tab:validation`, hand-written in Methods with no slot marker. It moved to the
supplement with the figure it belongs to.

### Part 3, prose

870 words. The largest single saving was removing a paragraph **this assistant had
itself added** an hour earlier: folding Related Work into the Introduction duplicated a
citation list already in the Introduction's second paragraph. Removing the duplicate
saved 128 words and `liu2023`, cited only there, was moved into the surviving list so
no reference was orphaned. All 21 remain cited.

Moved to Supplementary Methods, with pointers from the main text: the training-window
construction, the compute budget for the one-model deviation with the rejected
alternative, the integrity gate, the arrangement-measure validation sweep, the unused
domain parser, the scoring-pipeline validation sweep, the inclusion and exclusion
criteria, and the pre-registered H1--H6 falsification criteria. Moved to Supplementary
Results: the full H4 covariate screen.

**The Results barely compressed.** H5 rewritten saved 1 word, H6 saved 26. Those
sections are almost entirely numbers and required caveats, and the attempt to shorten
them confirmed there is nothing in them to remove. Every item on the plan's
do-not-cut list was checked afterwards and is present.

### Four real defects found while doing this

1. **The PDF was built from stale figure copies.** `scripts/16` copied figures next to
   the `.tex`, and `paper/tex/fig2_interface_vs_global.png` was an older 2-panel
   version than the one in `figures/`. Fixed by removing the copy step; both documents
   now read `figures/` directly.
2. **Then that fix broke every figure, and the compile still reported success.**
   `\graphicspath` does not affect `\IfFileExists`, which resolves against the compile
   directory, so all four guards failed, every figure became an `\awaiting{}`
   placeholder box, and the PDF embedded **zero images** while exiting 0. Caught by
   checking `pdfimages -list` rather than the exit status. Both the test and the
   `\includegraphics` now carry the full relative path.
3. **`fig2`'s caption described a different plot than the code drew.** It promised
   "per-chain TM against inter-chain rotation error"; the code plotted DockQ against
   global C$\alpha$-RMSD. Both captions were rewritten to match what is actually drawn.
4. **A hardcoded cross-reference.** The split caption said "Supplementary Fig.~S4" as
   literal text. Replaced with `\ref{fig:supp_signature}`, resolved across documents by
   `xr`, so the number cannot drift.

### Gates extended

`scripts/17` now reads both documents: a `EXPECTED_SUPP_SLOTS` set, labels and
references unioned across the two files (otherwise every `\ref` into the supplement
reads as undefined), and the number checks run over the concatenation, so the numbers
that moved are still checked rather than silently unverified. `scripts/16` routes each
float to whichever file holds its slot.

### Verification

- `tectonic` clean on both documents; 8 images in the paper, 10 in the supplement.
- `scripts/17 --submission-ready`, `12` and `11` all exit 0.
- **73 confidence intervals, 0 untraced** to `results/stats_report.md`.
- Every numeric value in the pre-cut paper is still present in paper plus supplement,
  except `1.15` and `3.5` — `\arraystretch` and `\tabcolsep` from the two deleted
  tables. No statistic was lost.
- All 11 do-not-cut items verified present.

### Still not at 7 pages, and what that would now cost

9 pages and 5,531 words against "up to 7 pages; this is approx. 5,000 words". Still
11% over on words and 2 pages over.

What remains is not compressible without losing substance. The Results are numbers and
caveats. The Methods have already given up every procedure that can live in the
supplement and still leave the work reproducible. The Limitations are on the do-not-cut
list. Closing the last 2 pages means cutting references, cutting a figure the Results
argue from, or cutting caveats — and the caveats are the paper.

**Whether any of this is needed is still unresolved**, and it is the same open question
as before: "7 pages ... approx. 5,000 words. excluding figures" can be read as figures
being extra, in which case 5,531 words of main text is within "approx." and the paper
is close to compliant as it stands. Ask the editorial office before cutting further.

## Both abstracts drafted; a missing data DOI surfaced — 2026-12-30

### Two abstracts, one typeset

Whether *Bioinformatics* wants a structured abstract for Original Papers could not be
established from the guidelines and has been asked (`paper/EDITORIAL_QUERY.md`). Rather
than guess, `paper/tex/paper.tex` now carries both:

```latex
\newif\ifstructuredabstract
\structuredabstractfalse   %% narrative (current default)
```

Flipping that one word switches to a Motivation / Results / Availability and
implementation / Contact / Supplementary information version. Both were compiled and
read back from the rendered PDF; both give 9 pages, so the choice does not move the
pagination.

- narrative: **405 words** (unchanged, still the default)
- structured: **282 words**

Both are live LaTeX. Neither is commented out, deliberately: a commented-out abstract is
invisible to `scripts/12` and `scripts/17`, so its numbers could drift away from the
Results while it waited. As written, every number in both is inside the checked text, and
all of them already trace to `results/stats_report.md`.

The structured version carries the same claims and the same hedging as the narrative one,
including that the difference-in-differences gives **no evidence** of version-specific
memorisation rather than evidence of none, and the seed-variability bound that limits
what differences of this size can mean. Nothing was strengthened to fit a shorter format.

### The data availability statement promises a release nobody can reach

Writing the structured abstract's "Availability and implementation" field surfaced a
submission blocker that had been sitting in plain sight. The Data and Code Availability
section states that the scripts, the frozen pre-registration, the exclusion log and the
benchmark set "are released" — and **gives no URL and no DOI anywhere in the paper**.
Every DOI in the file belongs to a reference.

The journal is explicit that a data availability statement must "describe and provide
means of access, where possible, by linking to the data or providing the required unique
identifier", so this would not survive submission.

No URL was invented. Instead both places now carry
`\awaiting{data repository DOI -- deposit not yet made}`, which puts the gap inside the
machinery that already exists for unfilled results:

    NOTE: 2 unfilled result marker(s) remain. This draft must not be circulated or
    submitted until they are zero:
      - data repository DOI -- deposit not yet made
      - data repository DOI -- deposit not yet made
    FAIL: --submission-ready requires zero unfilled markers.

`scripts/17 --submission-ready` now **exits 1**, and will keep doing so until the Zenodo
deposit is made and the DOI filled in. That is the correct state: the paper is not
submission-ready, and now says so by itself rather than relying on someone remembering.

Two smaller fixes made alongside:

- The gate's note said markers would clear "until predictions are run", which was true
  when every marker was a missing score and misleading as soon as one marked something
  else. It now **names each outstanding marker** instead of guessing at its cause.
- `17 --submission-ready` was read as exit 0 at first. That was `tail`'s status, not the
  script's, which is the same trap recorded earlier in this file. Re-checked without a
  pipe: plain run 0, `--submission-ready` 1, as intended.

---

## 2026-12-30 — Typesetting repair

Rendered every page of `paper.pdf` as an image and read them, rather than trusting
`tectonic`'s exit status. Six defects were visible on the page that no gate catches,
because every one of them compiles cleanly.

**1. Every citation was textual instead of parenthetical.** natbib's bare `\cite` is
`\citet` under author-year. All twenty citations in this paper are parenthetical — the
prose names the authors itself — so the text read "AlphaFold2 Jumper et al. (2021),
AlphaFold-Multimer Evans et al. (2021) and AlphaFold 3 Abramson et al. (2024) have made
complex prediction routine", with the citation standing where the sentence wanted a
noun. Fixed with `\let\cite\citep` in the preamble. All twenty were checked individually
first; none was textual by intent.

**2. Eleven cross-references pointed at nothing.** The class option `unnumsec`
suppresses printed section numbers but still steps the counter, so `Section~\ref{...}`
resolved to "Section 2", "Section 2.3" and so on while no heading on any page carried a
number. Removed `unnumsec`. Sections are now numbered, which is also how *Bioinformatics*
prints them, and the eight distinct section references in the PDF — 2, 2.1, 2.3, 2.4,
2.5, 3, 4, 5 — all resolve to headings a reader can find.

**3. Two three-panel figures were unreadable.** fig1 and fig3 are 2979x934 px strips,
aspect 3.2, and were set at `\columnwidth`: each panel came out about 25 mm wide with
axis labels under 5 pt. Keeping `WIDE_FIGS` empty to save page count was a false economy,
and it is recorded as such in `scripts/16`. Both are now `figure*`. fig2 and fig4 are
roughly square and stay single-column. Page count did not change.

**4. Table 2's Success column was ten blank cells.** `scripts/16` read it with
`getattr(row, 'success_rate_DockQ_ge_0.23', '')` over `itertuples()`. The dot makes the
name an invalid Python identifier, so pandas renames the column positionally, the lookup
missed, and the `''` default absorbed the miss silently — a published-looking table with
a whole column of nothing. Now indexed by name via `iterrows()`, with an explicit column
check that raises `KeyError`. The ten recovered values were not retyped; they come from
`results/table3_summary_by_arm.csv` as every other number does.

**5. List labels had no separator** — "1.To our knowledge", "2.A direct measurement".
The class leaves `\labelsep` at zero. `\setlist{labelsep=0.4em}`.

**6. The reference list was in order of first citation.** Correct for a numbered style,
unusable for author-year: the text gives a name and the reader has nowhere to look it up.
Re-sorted alphabetically by first-author surname, accents folding to their base letter
(Südhof after Steinegger). A comment above `thebibliography` records that a new entry goes
in its alphabetical place.

Also widened Table 1's property column from 3.9 cm to 4.3 cm: "Homologous complex in
window" was 2 mm too long and broke onto a second line with its three words stretched
across it — the one row the caption tells the reader to look at.

**Not defects, left alone.** The grey rectangle on page 1 and the empty `doi:` are the
template's own: `oup-authoring-template.cls` hardcodes `{\color{black!20}\rule{45pt}{55pt}}`
as the journal-logo placeholder and prints the `doi:` label whether or not `\DOI` is set.
Twenty `Overfull \hbox` warnings survive, and all twenty are the class's. This was
verified rather than assumed: a sixteen-line document using nothing but the same class
options, a `\titlemark` and an `\authormark` reproduces both — 4 x 53.5 pt from
`\maketitle` and 253.25 pt per page from the running head. Nothing overflows visually.
The probe is at `scratchpad/clsprobe/`.

**State after:** `tectonic` clean on both documents, 9 pages + 6 supplementary, 8 images
in the paper and 10 in the supplement, zero unresolved `??` references, zero undefined
citations. `11_verify_refs` 0, `12_check_numbers` 0, `17_check_tex` 0. `17 --submission-ready`
still **1** on the two unfilled data-repository DOI markers, unchanged by this work.

### Same pass — the supplement, and the build order

Reading the supplement's pages turned up four more, and one of them was worse than
anything in the paper.

**The cross-document link only ran one way.** `paper.tex` reads `supplementary.aux`;
`supplementary.tex` read nothing, so the `\ref{subsec:*}` that `scripts/16` generates
into the supplementary captions printed as a literal `??` — "scoring is against assembly
1 (Section ??)" — in a PDF that compiled with exit status 0. Added `xr` and
`\externaldocument{paper}` to the supplement, making the link symmetric.

**And the .aux the paper was reading was six hours stale.** `tectonic` deletes
intermediates unless told not to, so `supplementary.aux` on disk dated from 14:21 while
the supplement had been rebuilt repeatedly since. The paper's supplementary figure
numbers were resolving against it. This is the worse failure of the two: a missing .aux
gives `??`, which is visible; a stale one gives a number that is simply wrong.

**So there is now a build script**, `scripts/22_build_pdfs.py`. It compiles supplementary
then paper, twice each, with `--keep-intermediates`, and then reads the finished PDFs:
no `??` anywhere, figures embedded rather than placeholder boxes, page counts reported.
The build order was being carried in a comment and in whoever's head was at the keyboard,
which is how the stale .aux survived.

Its first version had the same class of bug it exists to catch. It counted
`"AWAITING PREDICTIONS"` in the raw extracted text and reported zero for a paper that
plainly shows one: the marker had wrapped between `[AWAITING` and `PREDICTIONS:`, and a
substring test cannot see a phrase across a line break. It now searches
whitespace-normalised text and reports the marker correctly.

**Also in the supplement:** the heading was set in a plain `center` inside the two-column
body, so it was confined to the left column and broke over four short lines; it is now in
`\twocolumn[...]` and spans the width. A `\clearpage` after the intro paragraph left page
1 as a heading, three lines and 200 mm of white — removed, and the page is now full. The
running head was blank, because the class takes it from `\titlemark` and `\authormark`
and neither was set. And `\cite{steinegger2017}` rendered as a bare `?`, the supplement
having no bibliography: written out as "(Steinegger and Söding, 2017)", which is better
than a one-entry reference list.

**State after:** `scripts/22` exit 0 — 9 pages and 8 images in the paper, 6 pages and 10
images in the supplement, zero unresolved references in either. `11` 0, `12` 0, `17` 0,
`17 --submission-ready` 1 on the data-repository DOI, unchanged.

### 2026-12-30 — Float distribution

Asked to spread the figures across the paper. Mapped which page every float lands on
before changing anything, built five placement configurations, and measured each the
same way rather than judging by eye.

**What was wrong.** Every float carried `[!t]` or `[!tb]`. The `!` tells LaTeX to ignore
its own limits on how much of a page may be float, and the class ships those limits wide
open anyway (`totalnumber` 10, `topnumber` 5, `textfraction` .06). Three of the six floats
landed on page 5 while the pages either side carried none.

**What was changed.** Dropped the `!` from all four generators in `scripts/16`, and set
real limits in the preamble: `totalnumber` and `topnumber` 1, `dbltopnumber` 1,
`textfraction` 0.2. `topnumber`/`totalnumber` are per column and govern the single-column
floats; `dbltopnumber` governs the full-width ones, which is why a page can still take one
of each.

| | before | after |
|---|---|---|
| p4 | Table 1 | Table 1 |
| p5 | Table 2, Fig. 1, Fig. 2 | Table 2, Fig. 1 |
| p6 | Fig. 3 | Fig. 2 |
| p7 | Fig. 4 | Fig. 3, Fig. 4 |

Five configurations were built and scored by landing page: `[tb]`, `[htb]`, `[tbp]`,
`[bt]`, and a looser counter set. Four tied; `[tbp]` was worse, letting a third float back
onto page 5. `h` changed nothing. `[tb]` with the strict counters was kept.

**What could not be fixed, and why I stopped.** Pages 1–3 are the title page, Introduction
and Methods, and pages 8–9 are Discussion, Conclusion and references. There is no figure
that belongs on any of them — all four are Results figures, and all six floats are first
referenced within pages 4 to 6. Spreading further means moving a figure away from the text
that explains it.

Two attempts at it were built and rejected:

- Moving the `fig:leakage` slot later in the source, twice — to the end of the H3 section
  and then past two further subsections. Neither moved the figure, because the surrounding
  text is still on page 7; a float cannot be placed before the text that declares it. The
  slot was returned to its natural position beside the H3 paragraph.
- Making Fig. 4 a full-width float. This does work — a `figure*` can only sit at the top of
  a page, so it moves to page 8 and the result is one float per page across 4 to 8. It
  costs a tenth page. Drawing it smaller inside the full-width float keeps nine pages but
  then it is small enough to share page 7 with Fig. 3 again, which was the whole point.
  Both were built and measured; neither is worth it while the paper is already two pages
  over the Original Paper limit. `WIDE_WIDTH` is left in `scripts/16` as an empty dict with
  this recorded next to it.

**State:** 9 pages, floats on pages 4, 5, 6 and 7, none crowded three-deep. Figures embed
at 316–459 ppi. `scripts/22` exit 0, `11` 0, `12` 0, `17` 0, `17 --submission-ready` 1 on
the data-repository DOI, unchanged.

### 2026-12-30 — One float per page

Asked again to de-crowd. I first proposed splitting Fig. 1 and Fig. 3 into their
constituent panels and splitting Table 2 into two tables. **The author rejected this and
was right to**: the three panels of each figure are a comparison — the same two model
versions seen three ways — and separating them into three floats destroys the thing the
figure exists to show. The figures and tables are unchanged. Only placement moved.

**The mechanism.** `\dbltopnumber` is 1, so only one full-width float can sit at a page
top — but the OUP class also permits full-width floats at the page *foot*, and that is
not governed by the same counter. With `[tb]` on the wide floats, LaTeX put Fig. 1 at the
top of a page and Fig. 2 at the bottom of the same page. Changing the wide floats to `[t]`
is the whole fix: with no bottom slot to fall into, each one has to take a page top of its
own. Single-column floats keep `[tb]`, since they are small and belong beside their text.

Four configurations were built and scored on two numbers, not one — how many floats land
on the busiest page, and how many pages separate a float from the first sentence that
mentions it:

| config | pages | max floats/page | worst reference lag |
|---|---|---|---|
| all wide, top-only, Table 1 also wide | 10 | 1 | 5 |
| **all wide, top-only, Table 1 in column** | **10** | **1** | **3** |
| strips wide top-only, squares in column | 9 | 2 | 2 |
| strips wide `[tb]`, squares in column (previous) | 9 | 2 | 2 |

The second was taken. Table 1 stays a single-column `table`: it is small, and as a column
float it sits on the page that discusses it rather than claiming a page top, which is
worth two pages of reference lag on its own. Fig. 2 and Fig. 4 are square, so they are
`figure*` for placement and drawn at 0.52\textwidth — the float spans the page, the
picture does not.

**The cost, stated plainly.** The paper is 10 pages rather than 9, and the worst gap
between a figure and its first mention grew from 2 pages to 3. A figure one page further
from its text is a real loss, and it is the price of the layout that was asked for; it is
recorded here so the choice can be reversed knowingly. Reverting is two lines in
`scripts/16`: drop `fig:interface_vs_global` and `fig:leakage` from `WIDE_FIGS`, and put
the wide specifier back to `tb`.

**A check that was wrong twice.** `scripts/22` reported `0 awaiting-marker(s)` for a paper
that plainly shows one. First time the marker had wrapped between `[AWAITING` and
`PREDICTIONS:`; I fixed that by normalising whitespace, and it broke again when the marker
straddled a page break and the page number was extracted between its words — "AWAITING 9
PREDICTIONS:". It now counts the bare word `AWAITING`, which appears nowhere else in
either document and cannot be split. Noted because this is the second time a check of mine
has under-reported by matching a phrase that the typesetting is free to break.

**State:** 10 pages, floats alone on pages 4 to 9, supplement unchanged at 6. `scripts/22`
exit 0, `11` 0, `12` 0, `17` 0, `17 --submission-ready` 1 on the data-repository DOI.

## 2026-12-31 — Title page, page-1 flow, and four plotting errors

Three faults reported from the rendered PDF: the header looked unfinished, the paper
was not laid out well, and the graphs had errors. All three were real.

### The figures

Four genuine errors, found by reading the PNGs rather than the captions.

1. **Fig. 1b — the legend was drawn on top of the bars.** It sat inside the axes with
   no frame and covered the medium and high segments it was labelling: the reader could
   see a key for four classes and only two of them. Moved above the axes, where it cannot
   cover data whatever the counts turn out to be. The first attempt then collided with
   the panel title, which needed `pad=24` to clear.
2. **Fig. 3b — one of the two ROC curves was invisible.** Both arms score AUC 1.000 on
   this set, so the curves are the same line and the second drawn hid the first: the panel
   showed one orange curve under a legend claiming two, which reads as a missing result.
   The first arm is now drawn wider and solid, the second narrower and dashed. Neither
   moved off its real coordinates.
3. **Fig. 4 had no key at all.** Two colours, no legend, and the whole point of the panel
   is the comparison between them. The reader had to take the mapping from the caption.
   Added, along with the "CAPRI acceptable" label the other panels already carry on the
   same dashed line.
4. **Fig. 3c had no key either**, though it draws the same two arms in the same two
   colours as 3a.

Also: Fig. 1a's x-axis read "A" and "B" where the rest of the paper, including that
figure's own caption, says Set A and Set B. Fig. 1b's two bars sat either side of a
column of white wide enough to read as a missing third arm. Fig. 3a's title ran to two
lines while b and c ran to one, so the three panels no longer shared a baseline; the
second line said the lower right means confident failure, which the caption already says.

`scripts/10_analyze.py` draws jitter from the module-level RNG, so any reordering there
can move the figures. **`results/stats_report.md` was diffed before and after and is
byte-identical**, as it was the last time this file changed. No number moved.

### The title page

Two marks on page 1 belong to the class, not to us, and both read as unfinished: a grey
`\rule{45pt}{55pt}` where the publisher drops the journal logo at production, and the
word **doi:** with nothing after it, the label being hardcoded whether or not `\DOI` has
a value. This paper has no DOI — it does not exist until the journal assigns one, and
inventing a plausible-looking one is not an option.

Both are patched out of `\@maketitle` with `etoolbox`, not edited in the class, so the
file still builds against a stock `oup-authoring-template`. The logo keeps its 45 pt of
horizontal space, so the header geometry is untouched; the doi label is dropped and the
empty line collapses. Give `\DOI` a real value and the line returns by itself. `\patchcmd`
replaces the first match only and the class repeats both tokens once per layout branch,
hence the loop.

### Page 1 into page 2

The abstract and keywords fill page 1, leaving room for a section heading and two lines
of Introduction — and since the two-column body starts there, those two lines landed in
the right column with the left one empty. It looked like a typesetting fault. A
`\clearpage` after `\maketitle` gives up the last 8% of page 1 and starts the body at the
top of page 2, where both columns fill. Page count did not change.

**State:** 10 pages, one float per page on 4 to 9, supplement 6 pages. `scripts/22` exit 0,
`11` 0, `12` 0, `17` 0, `17 --submission-ready` 1 on the data-repository DOI.

## 2026-12-31 — Filling what can be filled

Asked to fill the `[AWAITING PREDICTIONS: data repository DOI ...]` placeholder and
every other missing part. Everything that can be derived from facts already in the
project is now done; three items cannot be, and are named below rather than invented.

### The fragment that was quoted was a typesetting fault, not just a placeholder

The text pointed at — `PREDICTIONS: data repository DOI – deposit not yet made].` —
was the **tail of a marker split across a column break**. One column ended "...are
released at [AWAITING" and the next began "PREDICTIONS: ...]". It read as corrupted
output. `\awaiting` is now an `\mbox`, so it cannot break across a line or a column,
and its argument is a few words naming the gap; the reason a gap is open belongs in
this file, not on the typeset page.

The macro also still said **AWAITING PREDICTIONS**, wording from when every marker
stood for an unscored prediction. It was labelling a missing DOI. It now reads
**TO FILL**, which is true of all three.

### Done

- **CRediT contributor roles.** The journal requires the CRediT taxonomy and the
  Author Contributions paragraph was prose. Every role is mapped from a clause of that
  paragraph and nothing is added: conceptualisation → Conceptualization; study design
  and pre-registration → Methodology; the analysis code → Software and Visualization;
  dataset construction → Data curation; execution of the runs → Investigation;
  interpretation → Formal analysis; writing → Writing – original draft. For A.M.:
  supervised throughout → Supervision, including its design → Conceptualization, the
  interpretation of its results → Formal analysis, reviewed the manuscript → Writing –
  review & editing. "Both authors read and approved" is not a CRediT role and stays
  prose. Set as one `\noindent` paragraph it ran straight on from the prose above it
  and overflowed the column by a word; it now has a run-in heading and `\raggedright`.
- **A Funding section**, which the journal requires and the paper did not have.
- **`scripts/23_make_deposit.py`**, which assembles `deposit/` — 2.5 MB, 63 files —
  holding exactly what the Data and Code Availability section names, in that section's
  own order and wording, with a README, `.zenodo.json` metadata from
  `paper/authors.json`, and an explicit list of what is deliberately left out and why.
  Any promised file that is missing is a hard error, so what is deposited and what the
  paper says is deposited cannot drift apart.
  The 1,598 prediction files (3.6 GB) are **listed, not copied**: this machine has had
  under 2 GB free throughout, a copy would fill the disk and a zip would fill it twice.
  They are in `deposit/PREDICTIONS_MANIFEST.csv` with their real paths.

### Cannot be done here, and why

- **The DOI.** There is no repository URL, no DOI and no git repository anywhere in
  the project — the identifier does not exist yet. Minting one means creating an
  account in the authors' names and publishing their data under it. The package is
  ready; that step is theirs.
- **The funding statement.** Whether this work was funded is a fact about grants that
  only the authors have. Writing the standard unfunded sentence on their behalf would
  be asserting it.
- **ORCID iDs.** An ORCID identifies a specific person; a guessed one credits the work
  to somebody else. `scripts/23` reads an `orcid` key from `paper/authors.json` and
  omits it while absent, so the metadata is correct either way.

Also still open and unchanged: the byline-name question, Amena Mahmoud's e-mail, her
reading of a manuscript that carries her name on an AI-disclosure and a responsibility
statement, the unsent editorial query, and the unconfirmed venue. All are in HANDOFF §12.

### A check that was wrong a third time

`scripts/22` reported `0 awaiting-marker(s)` for a paper showing two: the marker's
wording had changed from "AWAITING PREDICTIONS" to "TO FILL" and the search string was
left behind. That is three failures of the same check in three different ways — wrapped
text, an injected page number, and now a rewording. It accepts both spellings with any
separator, and when a document's source uses `\awaiting` but nothing reaches the page it
now says so instead of printing a clean zero.

**State:** 10 pages, one float per page on 4 to 9, supplement 6 pages. `scripts/22`
exit 0 (paper: 2 markers), `11` 0, `12` 0, `17` 0, `17 --submission-ready` **1** on
three markers: the DOI twice (the live one and the one in the inactive structured
abstract) and the funding statement.

## 2027-01-01 — Repository URL in Data and Code Availability

The code is now public at
`https://github.com/Ahmed-Saber-Mohammed/alphafold-neuronal-benchmark`, so the
availability section names it. The DOI marker stays: a GitHub branch can be
force-pushed or the repository deleted, so it is not a citable archive. The
section now names both — the archive for citing, the repository for reading —
and the archive is also where the 3.6 GB of predicted structures live, since
they are too large for git and are untracked there.

Three typesetting attempts, recorded because the first two were wrong:
`\url` alone overflowed the column by 9 pt; `xurl` fixed the overflow but
justified the line by letter-spacing the URL into "h t t p s : / / g i t h u b";
`needspace` did not move the section, because `\Needspace` measures the page and
this is a two-column layout. What worked was `sloppypar`, which keeps hyperref's
break points at the slashes and absorbs the slack in word spaces, plus moving the
URL to the section's last sentence so it no longer straddled the page break —
page 8 had ended "are at https://github." with the rest on page 9.

Also fixed: the CRediT role list had been wrapped in `\begin{raggedright}`, which
compiled but never took effect, leaving a 9 pt overflow. A grouped `{\raggedright
... \par}` does work. The paper now has no overfull box that is not the class's own.

**State:** 10 pages, gates `11`/`12`/`17` exit 0, `22` exit 0 with 2 markers
(the DOI and the funding statement).

## 2027-01-01 — Funding statement filled

The authors confirmed the work was unfunded. The Funding section now reads
"This research received no specific grant from any funding agency in the public,
commercial, or not-for-profit sectors" — the standard wording, written only once
they said so, because it is a factual claim about grants and not a formality.
If a departmental allocation, studentship or compute credit is identified later,
it has to be declared there instead.

ORCID was removed from the blocking list the same day. Checked: "orcid" appears
nowhere in `paper.tex` or `authors.json`, and the OUP class defines no `\orcid`
command. It is collected by the submission system's author form, not from the
manuscript, so it never belonged beside the `\awaiting` markers.

**State:** one marker left, the data repository DOI, in the live availability
section and again in the inactive structured-abstract branch. Gates `11`/`12`/`17`
exit 0; `17 --submission-ready` exits 1 on that one marker. 10 pages.

## 2027-01-01 — Availability without an archive deposit; paper complete

The author decided against depositing to Zenodo. The DOI marker could not simply
be deleted — the sentence around it promised an archive — so the availability
section was rewritten to say what is actually true: the code, pre-registration,
exclusion log, benchmark set, interface features, homology measurement and
arrangement-error self-tests are public at the GitHub repository, and the 1,598
predicted structure files (3.6 GB) are too large to distribute with the code and
are available from the authors on request. The same marker in the inactive
structured-abstract branch was replaced too; it is live LaTeX and the gates check it.

**Flagged in the source and in HANDOFF, not in the paper:** on-request availability
for primary data is no longer accepted by a number of journals, and a GitHub URL is
not a citable archive — a branch can be force-pushed and a repository deleted. That
is a submission-time decision, not a defect in the draft going to the supervisor.
The unpublished v1.0.0 draft release is still on GitHub if a DOI is wanted later.

The URL had to be moved to the section's closing sentence a second time. Mid-
paragraph it lands at the column foot and splits across the page — page 8 ended
"are at https://github." with the remainder on page 9.

**State: zero unfilled markers.** `11`, `12`, `17`, `17 --submission-ready` and `22`
all exit 0. No overfull box that is not the class's own. Paper 10 pages, supplement
6 pages, one float per page on 4 through 9.

## 2027-01-01 — The Overleaf build, and a guard that failed silently

The paper was compiled on Overleaf and came back as eleven pages with a blank
title page, **zero images** and seven `??` references. Three independent causes.

### 1. A different version of the class

Overleaf runs TeX Live 2026, which ships **v1.5** of `oup-authoring-template`.
Everything here was written against the **v1.0** in tectonic's bundle. They differ
in ways that are not cosmetic:

- v1.5 *uses* `\authormark` inside `\@@title` and never defines it. Our
  `\authormark{Yousef and Mahmoud}` therefore raised "Undefined control sequence",
  and in batch mode that took the entire title page with it — page 1 came out
  blank apart from a stray "Yousef and Mahmoud" at the top.
- v1.5 draws a society logo via `\societylogo`, whose definitions in the shipped
  file are all commented out; on Overleaf it resolved to
  `\includegraphics{PNAS-Nexus-Logo-CMYK}`, a PNAS Nexus logo we have no file for
  and would not want.
- The grey title-page block lives in `\@maketitle` in v1.0 but in `\ps@opening`
  in v1.5, so the `\patchcmd` that removes it silently did nothing there — it was
  written with empty failure branches, which is correct for a cosmetic patch and
  is also why nothing said it had failed.

Fixed by vendoring `oup-authoring-template.cls` into `paper/tex/`. A
project-local class takes precedence over the distribution's, so every
environment now builds against the same file. LPPL 1.2+, redistributed
unmodified. `\providecommand{\authormark}` and an empty `\societylogo` are in the
preamble as a fallback if that file is ever lost.

### 2. The figure guard made its own failure invisible

`FIG_REL` was the literal `"../../figures/"`, correct only when the file sits in
`paper/tex/` of this repository. Flat on Overleaf it resolved to nothing, all four
`\IfFileExists` tests failed, every figure became a placeholder box — **and the
PDF compiled without an error.** That guard was added to make a missing figure
loud. A wrong base path turned it into the opposite: a silent, total loss of every
figure in a document that reported success.

`FIG_REL` now emits `\figdir`, defined in both preambles by probing the layout:
the repository path, then a `figures/` folder beside the file, then the file's own
directory. Both `paper.tex` and `supplementary.tex` carry the probe.

### 3. supplementary.aux was not there

`\externaldocument{supplementary}` needs the supplement's `.aux`; Overleaf
compiles only the main document. Seven references printed `??`. The call is now
wrapped in `\IfFileExists` and emits a named warning to the log when the file is
missing. `paper/tex/OVERLEAF.md` gives the two-step: set the supplement as main
document, compile, switch back.

Also recorded there: the two ChkTeX "errors" on the `\awaiting` definition are
false. `[TO FILL:` and `]` sit in different brace groups and the linter cannot
tell that from a mismatched delimiter.

**Verified:** the local PDF's extracted text is byte-identical to the build before
any of these changes. `11`, `12`, `17`, `17 --submission-ready` and `22` all exit 0.
10 pages, 8 images.
