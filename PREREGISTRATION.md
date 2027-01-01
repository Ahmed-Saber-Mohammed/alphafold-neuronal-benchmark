# Pre-registration — AlphaFold accuracy on neuronal extracellular recognition complexes

**Frozen:** 2026-12-27, before any structure prediction was run.
**Rule:** nothing in this document may be changed after the first prediction is scored.
If something must change, it is appended below under "Deviations", dated, with a reason.

---

## 1. Question

How accurately do AlphaFold-Multimer and AlphaFold 3 model the extracellular
recognition complexes that wire the nervous system (axon guidance + synaptic
adhesion), and does the model's own confidence identify its failures?

## 2. Hypotheses

**H1 (primary).** AlphaFold recovers the core 1:1 interface of these complexes
but systematically errs on interdomain arrangement, so that interface-local
accuracy (DockQ) is substantially better than global accuracy (full-complex
RMSD/TM-score).
*Prediction:* median DockQ ≥ 0.23 (CAPRI-acceptable) in a majority of targets,
while the same targets show global Cα-RMSD > 5 Å.
*Falsified if:* DockQ and global accuracy track each other closely (|Spearman ρ| > 0.7).

**H2 (confidence calibration).** ipTM does not reliably flag incorrect models for
this structural class.
*Prediction:* ROC-AUC of ipTM for discriminating DockQ ≥ 0.23 from DockQ < 0.23
is materially below the ~0.85–0.9 reported for generic heterodimers.
*Falsified if:* AUC ≥ 0.85 with a 95% CI excluding 0.75.

**H3 (training overlap).** Measured accuracy is inflated by training-set overlap.
*Prediction:* for the same targets, AlphaFold-Multimer v2.3 (cutoff 2021-09-30)
outperforms v2.2 (cutoff 2018-04-30) on Set B targets released between those two
dates, by more than it does on Set A targets (released after both cutoffs).
*Falsified if:* the version difference is the same in both sets.

**H4 (failure covariates, exploratory).** Failure is associated with small
interface area, high unresolved-residue fraction, interface glycans, and
higher-order assembly. Treated as exploratory, not confirmatory — the sample is
too small for four confirmatory tests.

## 3. Models tested and their documented training cutoffs

| Model | Access route | Training cutoff | Source |
|---|---|---|---|
| AlphaFold-Multimer v2.2 (`alphafold2_multimer_v2`) | ColabFold | **2018-04-30** | DeepMind technical note v2.3.0 |
| AlphaFold-Multimer v2.3 (`alphafold2_multimer_v3`) | ColabFold | **2021-09-30** | DeepMind technical note v2.3.0 |
| AlphaFold 3 | AlphaFold Server | **2021-09-30** | AF3 Nature paper + server docs (to re-verify in QC) |

Technical note, verbatim: *"We have fine-tuned new AlphaFold-Multimer weights
using identical model architecture but a new training cutoff of 2021-09-30.
Previously released versions of AlphaFold and AlphaFold-Multimer were trained
using PDB structures with a release date before 2018-04-30."*
<https://github.com/google-deepmind/alphafold/blob/main/docs/technical_note_v2.3.0.md>

**Per-target leakage status is therefore model-specific** and is assigned
mechanically from the PDB initial release date:

| Release date | vs v2.2 | vs v2.3 | vs AF3 |
|---|---|---|---|
| ≤ 2018-04-30 | in training | in training | in training |
| 2018-05-01 … 2021-09-30 | **leak-free** | in training | in training |
| ≥ 2021-10-01 | **leak-free** | **leak-free** | **leak-free** |

This is the natural experiment behind H3.

## 4. Dataset

Built by API query, not by hand. Pipeline: `scripts/01` → `01b` → `02` → `03`.

- **Set A — leakage-free (n = 14).** PDB release after 2021-09-30.
  - *primary tier* (n = 10): resolution ≤ 4.0 Å
  - *secondary low-resolution tier* (n = 4): 4.0–5.5 Å, reported separately, never pooled
- **Set B — training-overlap control (n = 15).** Released before 2021-09-30,
  resolution ≤ 4.0 Å, total modelled length ≤ 1500 aa, at most 2 distinct cognate
  pairs per receptor family (highest resolution first).

Inclusion/exclusion criteria I1–I8 and E1–E4 are stated in
`scripts/02_build_dataset.py` and every screened candidate with its drop reason is
in `data/dataset_exclusion_log.csv` (1073 candidates screened).

**Construct policy.** We model the deposited SEQRES of each polymer entity, not
the full-length UniProt sequence, because the reference structure contains only
that construct. Stated as a limitation.

**Chain order.** Fixed by ascending RCSB entity id for every tool, so no tool
gets a different input ordering.

**Stoichiometry policy.** The primary arm models the **minimal heterotypic unit**:
one copy of each distinct protein entity (1:1, or 1:1:1 for the three-entity
targets). Reasons, decided before any run:
1. The paper's question is about the receptor–ligand interface, which the minimal
   unit tests directly.
2. PDB biological assembly 1 is frequently software-assigned rather than
   experimentally established, so forcing the input to match it would import that
   uncertainty into the input rather than test the model.
3. It keeps every target within reach of free compute, so no target is dropped for
   hardware reasons — which would otherwise be a selection bias.

Scoring is still done against **biological assembly 1**; DockQ's chain-mapping
search assigns the model's chains to the best-matching native interface, so a 1:1
model is scored against the corresponding native interface rather than penalised
for absent copies.

Because 10/29 targets have a higher-order assembly 1, **stoichiometry recovery
cannot be tested by the primary arm** and is reported as a separate observation,
not folded into DockQ. A *supplementary* arm S models the assembly-1 stoichiometry
for targets under 2000 aa. Stated honestly up front: every such target is in
Set B, so arm S is confounded with training overlap and can only be descriptive.
Extending arm S to the 2000–3000 aa Set A targets (8G81, 7Y4Q, 7OL4, 7ZA1, 7ZA3)
requires hardware beyond a free T4 and is conditional on that being available.

## 5. Metrics — fixed in advance

**Primary endpoint.** DockQ of the top-ranked model against biological assembly 1,
for the largest heterotypic interface in the reference.

**Success thresholds** (CAPRI, as implemented by DockQ):

| Class | DockQ |
|---|---|
| incorrect | < 0.23 |
| acceptable | 0.23 – 0.49 |
| medium | 0.49 – 0.80 |
| high | ≥ 0.80 |

"Success" = DockQ ≥ 0.23 on the **top-ranked** model (rank-1). `best-of-5` is
reported separately and never substituted for rank-1.

**Secondary endpoints.**
- interface RMSD (iRMS) and ligand RMSD (LRMS), the DockQ components
- fraction of native contacts (f_nat)
- global: Cα-RMSD and TM-score over the full complex after superposition
- **H1 discriminator:** Δ = (interface quality) − (global quality), i.e. whether
  interface-local accuracy exceeds global accuracy

**Confidence variables (predictors, from the tools themselves).**
ipTM, pTM, ranking_score, mean interface pLDDT, mean interface PAE,
and pDockQ2 (Zhu et al. 2023).

**Covariates (from the reference coordinates, already computed in
`data/interface_features.csv`).**
interface_area_A2, n_interface_residues, frac_unresolved (both chains),
n_chain_breaks (both chains), glycan_at_interface, glycan_bridging_interface,
n_chains_in_assembly, total modelled length, resolution, method.

## 6. Statistics — fixed in advance

- **Descriptive first.** n = 14 leakage-free complexes. Every estimate is reported
  with a 95% CI; CIs come from BCa bootstrap (10,000 resamples) over complexes.
- **H1:** paired comparison of interface vs global accuracy, Wilcoxon signed-rank,
  with the paired difference and its CI as the effect size. Spearman ρ with CI.
- **H2:** ROC-AUC of ipTM for success/failure, with bootstrap CI. Also reported:
  the fraction of failures that carried ipTM > 0.8 ("confident failures") — the
  number a user actually cares about.
- **H3:** difference-in-differences on paired v2.2 vs v2.3 DockQ across Set A and
  Set B, with a bootstrap CI on the interaction term.
- **H4:** Spearman correlations of each covariate with DockQ, reported as a table
  with uncorrected p-values **and** Benjamini–Hochberg q-values, explicitly
  labelled exploratory. No model selection, no stepwise regression.
- **No p-value will be used as a threshold for whether a result is reported.**
  Null and mixed results are reported with the same prominence as positive ones.
- With n = 14 we are powered only to detect large effects. The Limitations section
  will state the minimum detectable effect size rather than implying absence of
  evidence is evidence of absence.

## 7. Prediction protocol — identical across all complexes

Settings held constant (see `PROTOCOL_RUNS.md` for exact commands):

| Setting | Value | Why |
|---|---|---|
| `--templates` | **off** | A template search hits the PDB as it is *today*, which would leak the answer for Set A targets regardless of weight cutoff. This is the single most important control. |
| `--num-recycle` | 3 | ColabFold default; held fixed |
| `--num-seeds` | 1 (primary), 5 (sampling-variability subset) | one seed is the realistic user setting |
| `--model-type` | `alphafold2_multimer_v2` and `alphafold2_multimer_v3` | the H3 contrast |
| `--msa-mode` | `mmseqs2_uniref_env` | ColabFold default |
| `--rank` | `multimer` (ipTM-weighted) | tool default ranking |
| `--num-models` | 5 | tool default |
| random seed | 0 for primary runs | reproducibility |

AlphaFold Server (AF3): default settings, seed left at server default, no
templates offered by the interface. Exact UI state recorded per job.

**Sampling variability.** A pre-specified subset of 5 complexes (chosen by
sorting Set A by PDB ID and taking every third, so the choice is not
results-dependent) is run with 5 seeds to quantify run-to-run spread. The spread
is reported as the uncertainty floor on every other number.

## 8. What would make us abandon the paper

If median DockQ in Set A is ≥ 0.80 with no confident failures and no
interface/global dissociation, there is no interesting finding — we would report
it as a short negative/confirmatory note rather than inflate it.

---

## Deviations

### 2026-12-28 — Addition: homology to the training window (H5, and a new stratum)

**What changed.** Added a measurement of how much homologous information about each
target already existed inside each model's training window, and a corresponding
stratification of Set A.

**Why this is not results-driven.** No prediction has been run or scored at the time of
this entry. The measurement depends only on the PDB and the benchmark set, both frozen,
so it cannot have been chosen to favour any outcome. It was added because release-date
partitioning alone answers "was this structure in training?" but not "was this *kind of
complex* in training?", which is the objection this study is most exposed to.

**Method** (`scripts/13`, `14a`, `14b`). Release dates for all 182,454 PDB entries
released on or before 2021-09-30 were retrieved from the RCSB. `pdb_seqres` was streamed
and filtered to each window, de-duplicated to unique sequences (pre-2018: 91,178 unique
over 396,857 chains; pre-2021: 120,950 unique over 592,073 chains). Each benchmark
chain was searched against each window with MMseqs2 (`-s 7.5`, E ≤ 1e-3). Hits were
expanded to the PDB entries containing them, and **the target's own entry was always
excluded from its own evidence**. Two quantities per target per window:

1. `max_ident_per_entity` — maximum sequence identity of each chain to anything in the window
2. `homologous_complex_in_window` — whether any **single entry** in the window contains
   homologues (≥30% identity, ≥50% query coverage) of **all** partners

**New stratum.** Set A is now split on `homologous_complex_in_window` for the pre-2021
window:
- **A-novel** — no homologous complex in the window
- **A-homolog** — a homologous complex was already present

**New hypothesis (H5, confirmatory).** Prediction accuracy is higher for A-homolog than
for A-novel targets.
*Prediction:* median DockQ(A-homolog) > median DockQ(A-novel).
*Test:* Mann–Whitney U with a bootstrap CI on the median difference.
*Falsified if:* the CI spans zero.
Note in advance: both groups are ~5 targets in the primary tier, so this test is badly
underpowered and will be reported as such. It is pre-specified because an underpowered
pre-specified test is still more honest than a post-hoc one.

**Consequence for the primary analysis.** The headline accuracy figure remains Set A as
a whole, because that is what a release-date-partitioned benchmark reports and is what
makes this study comparable to published ones. The A-novel subset is reported alongside
it as the stricter estimate. Neither is dropped in favour of whichever looks better.

**Result of the measurement itself** (data, not prediction): for the pre-2021 window,
7 of 14 Set A targets and 15 of 15 Set B targets already had a homologous complex in
the window. This is reported as a finding about benchmark construction in its own right.

### 2026-12-28 — Addition: direct measurement of arrangement error (H1 made non-definitional)

**What changed.** Added a direct measurement separating *fold* accuracy from *arrangement*
accuracy, and promoted it to the primary evidence for H1.

**Why.** As originally specified, H1 was tested by comparing DockQ against a global
TM-score. DockQ is interface-local by construction, so DockQ exceeding TM whenever
domains are misplaced is arguably a property of the two metrics rather than an
observation about the models. That makes the original H1 test open to a reviewer
dismissing it as definitional.

**Why this is not results-driven.** No prediction has been run or scored at the time of
this entry. The measurement is validated against synthetic deformations of reference
structures only.

**Method** (`scripts/15_arrangement_error.py`, called from `scripts/09`).
- *Per-chain fold accuracy*: each model chain is superposed onto its native counterpart
  alone, giving `chain_rmsd` and `chain_tm`. High values mean the fold is right.
- *Inter-chain arrangement error*: superpose on chain A only, apply that transform to
  the whole model, then measure the rigid-body motion still required to bring model
  chain B onto native chain B — reported as a rotation in degrees and a centroid
  displacement in Å. This is independent of how well either chain is folded.
- *Within-chain multi-scale fit*: each chain is fitted in sliding windows of 50, 100 and
  200 residues. Short windows fitting well while the whole chain does not means the
  local structure is right and its internal arrangement is wrong. Window lengths are
  declared, not fitted, and the whole sweep is reported.

**Validation** (`scripts/15_arrangement_error.py --self-test`, both pass):
- Rotating one chain of 7MRK by 0°, 5°, 15°, 45° and 90° recovers each angle to
  **0.00°**, while per-chain TM stays at **1.0000** throughout — the measurement
  isolates arrangement from fold by construction.
- Bending 9OUA chain A at its midpoint by 0°, 10°, 30° and 60° leaves 50-residue
  windows at **0.00 Å** while whole-chain RMSD rises to **10.91 Å** at 60°.

**Revised H1.** The confirmatory statement becomes: *correctly folded chains are
incorrectly placed.* Operationally — the fraction of targets whose every chain reaches
chain TM ≥ 0.70 while the inter-chain rotation error exceeds 30°, together with the
Spearman correlation between worst-chain TM and inter-chain rotation.
*Falsified if:* that fraction is near zero, or |Spearman ρ| > 0.7 (fold quality and
placement quality are not separable).
The original DockQ-versus-TM comparison is retained and reported, now labelled as the
metric-based version of the same claim.

**What was tried and rejected.** A recursive spectral domain parser was written to
measure inter-domain arrangement within chains directly. It behaved inconsistently on
this benchmark — it left 8G81's 539-residue multi-LNS-domain ectodomain unsplit while
splitting 7Y4Q asymmetrically — and the only lever for improving it was its
split-quality threshold, which would have made the reported quantity a function of a
tuned parameter. It is retained in the code as `spectral_domains`, is used for no
reported quantity, and the parameter-free window analysis replaces it. This is recorded
rather than deleted so the choice is auditable.

### 2026-12-28 — Addition: templates-on arm (H6), and the per-interface view

**What changed.** Added a fourth prediction arm and a secondary unit-of-analysis report.

**Arm T — templates ON** (`afm_v3_tmpl`). AF-Multimer v2.3, identical weights and seed to
arm A1, templates enabled, run on the 10 Set A primary targets only.

**Why.** The primary arms disable templates because a template search queries *today's*
PDB and can therefore supply post-cutoff structural information regardless of the weight
cutoff. That is a stated design decision, and a reviewer may reasonably ask what it
costs, or whether it is doing the work behind our accuracy figures. Arm T measures it
instead of asserting it.

**New hypothesis (H6, confirmatory).** Enabling templates raises accuracy on targets whose
homologues were available, which is the signature of leakage through the template search.
*Test:* paired Wilcoxon on DockQ (ON − OFF) across the 10 paired targets, with a bootstrap
CI on the median difference, plus the difference split by
`homologous_complex_in_window`.
*Falsified if:* the paired difference CI spans zero — in which case disabling templates
cost nothing on these targets, and the primary arms lose nothing by it.
Restricted to Set A primary (n = 10) to keep the comparison paired and the compute small.

**Per-interface analysis.** The primary endpoint remains one number per target, because
targets are the independent units: interfaces within one assembly share a sequence, an
MSA and a single prediction, so treating them as independent would inflate n. The
per-interface numbers are now reported alongside — interface count, median DockQ,
the median of per-target medians, and the within-target spread across interfaces — so the
choice of unit is visible rather than implicit. This is a reporting addition, not a new
hypothesis, and the primary endpoint is unchanged.

**Why neither is results-driven.** No prediction has been run or scored at the time of
this entry.

---

### 2026-12-28 — Deviation: one model per target instead of five

**What changed.** `--num-models` goes from **5** (the ColabFold default, as pre-registered
in the settings table) to **1**, for every ColabFold arm (A1, A2, T, V). Every other
setting is unchanged: templates still off in the primary arms, `--num-recycle 3`,
`--num-seeds 1` in the primary arms and 5 in arm V, `--random-seed 0`, `--rank multimer`.

**Why.** Compute, and nothing else. Measured on a Colab T4, one 473-residue target takes
20.3 min at 5 models; the 10 Set A primary targets need ~14.3 T4-hours per arm, and the
A1+A2 core needs ~28.6. The free-tier resources available to this project — documented in
`PROTOCOL_RUNS.md`, where three consecutive runtime losses and a quota cutoff are logged —
cannot deliver that. At one model the A1+A2 core is 5.7 T4-hours, which fits in a single
unattended Kaggle session on two T4s. The alternative considered and **rejected** was
dropping the three largest targets (10RJ, 9N4T, 8G81), which would have removed precisely
the large multi-chain assemblies H4 predicts will fail, biasing accuracy upward and
gutting the hypothesis. Cutting the model count is the cheaper sacrifice.

**What it costs.** AlphaFold-Multimer is normally run as best-of-5 ranked by ipTM. With one
model there is no ranking, so absolute DockQ will sit somewhat below what the same targets
would score under standard usage, and **our accuracy figures are therefore not directly
comparable to published AFM benchmarks**. This must be stated wherever an absolute
accuracy number appears, not only in the limitations section.

**What it does not cost.** The deviation applies identically to arms A1 and A2, which share
targets, settings, weights and seed and differ only in the training cutoff. The paired
v2.2-vs-v2.3 contrast — the primary question of this paper — is therefore unaffected, as
are the paired comparisons in arms T and V. H1-H6 all remain testable as written.

**Consequence for arm V.** With a single model per target, run-to-run spread can no longer
be read from model-to-model disagreement, so arm V (5 seeds) becomes the only variability
estimate in the study rather than a supplementary one. It is promoted accordingly and is
no longer optional.

**Why this is not results-driven.** No prediction has been scored at the time of this entry.
Arm A1 stands at 1 of 10 targets completed (8E51) and no DockQ has been computed for it.
