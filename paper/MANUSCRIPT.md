> **SUPERSEDED — this is no longer the submission document.**
>
> `paper/tex/paper.tex` is now canonical: it is the typeset manuscript, its tables and
> figures are generated from the data files by `scripts/16`, and its numbers are checked
> against those files by `scripts/17`. This Markdown draft is kept as the record of the
> pre-LaTeX text and of the pre-committed Discussion branches.
>
> **Do not edit both.** Two documents saying nearly the same thing will drift, and the
> one with no automated number-checking behind it is the one that will be wrong. Make
> changes in `paper/tex/paper.tex`.

# How reliably do AlphaFold-Multimer and AlphaFold 3 model neuronal extracellular recognition complexes?

**Status: DRAFT SKELETON — Introduction, Methods, Limitations and Data/Code Availability
are written. Results and Discussion contain NO numbers, because no predictions have
been run yet. Every place a number belongs is marked `{{...}}` with the script and
output file that will produce it. Do not circulate a version in which any `{{...}}`
remains.**

Author list, affiliations, ORCID: *to be completed.*

---

## Abstract

*Written last, after Results. Target 200–250 words. Structure to follow:*

**Background.** `{{one sentence: why neuronal recognition complexes, why prediction accuracy matters}}`
**Methods.** We assembled, by automated query of the PDB, {{N_total}} experimentally
determined complexes of axon-guidance and synaptic-adhesion ectodomains, split into a
leakage-free set released after the 2021-09-30 training cutoff shared by
AlphaFold-Multimer v2.3 and AlphaFold 3 ({{N_A}} complexes) and a training-overlap
control set ({{N_B}}). We predicted each with AlphaFold-Multimer v2.2, v2.3
(ColabFold, templates disabled) and AlphaFold 3 (AlphaFold Server) under identical
settings, and scored them with DockQ against the biological assembly.
**Results.** Measuring homology against the training window showed that a homologous
complex was already available for 7 of 14 nominally leakage-free targets, so accuracy is
reported both for the full set and for the stricter novel subset.
`{{median DockQ and success rate per arm; the interface-vs-global result; the confidence-calibration result; the leakage difference-in-differences; the A-novel vs A-homolog difference; the measured split between per-chain fold accuracy and inter-chain arrangement error}}`
**Conclusions.** `{{what a user should and should not trust}}`

**Keywords:** AlphaFold, protein complex prediction, axon guidance, synaptic adhesion,
benchmark, data leakage, model confidence, training-set homology

---

## 1. Introduction

The nervous system is wired by a comparatively small number of extracellular
protein–protein recognition events. Growth cones read guidance cues through
receptor–ligand pairs such as netrin–DCC/neogenin/UNC5, Slit–Robo, semaphorin–plexin
and ephrin–Eph [13, 17], and the synapses that form at the end of those trajectories
are organised by trans-synaptic adhesion complexes including neurexin–neuroligin,
LRRTM, teneurin–latrophilin and the LAR-family receptor phosphatases [14, 15, 16].
Mutations in these genes are recurrently implicated in neurodevelopmental disorders
[15, 16], and in almost every case the mechanistic question — which surfaces touch,
in what geometry, and what a disease variant does to that geometry — is a structural
question.

Experimental structures of these complexes are hard to obtain. The partners are large,
multi-domain, heavily disulfide-bonded and N-glycosylated type-I membrane proteins;
their ectodomains are flexible; and the physiological assemblies are often higher-order
rather than simple 1:1 heterodimers. The result is that the structural coverage of
neuronal recognition is sparse relative to its biological importance, and the gap is
being filled, in practice, by AlphaFold predictions.

AlphaFold-Multimer [19] and AlphaFold 3 [2] have made complex prediction routine, and
the community has benchmarked them extensively — on diverse heterodimers [5], on
multi-chain assemblies [7], on peptide–protein complexes [11], on CASP15 assembly
targets [12], and, in the broadest third-party evaluation to date, across nine dataset
types including protein multimers and antibody–antigen complexes [9]. Two lessons
recur. First, aggregate accuracy conceals large class-specific variation: antibody–antigen
and T-cell-receptor–antigen complexes fail at rates far above the global average [5, 6].
Second, because of that variation, **a family-specific benchmark tells a user something
the global benchmark cannot**. This is why the chemokine–chemokine-receptor benchmark
[8] was informative beyond its own field: it established both the accuracy and the
confidence calibration a user of that receptor class should expect.

No equivalent evaluation exists for neuronal extracellular recognition. The closest
work is a screen asking whether AlphaFold2 can identify which secreted ligand binds
which single-pass receptor [10] — a discrimination question (does it bind?) rather
than a geometric one (is the predicted interface right?). The only AlphaFold study we
found on a synaptic adhesion molecule concerns monomer stability under mutation [18].
The structural class that builds the brain has not been evaluated as a class.

There is a specific methodological reason to expect this class to behave differently
from a generic heterodimer set, and it motivates our primary hypothesis. These
complexes are built from strings of small domains connected by linkers; the *local*
recognition chemistry may be well determined by coevolutionary signal while the
*relative arrangement* of domains is not. If so, a prediction can be simultaneously
right about the binding site and wrong about the molecule — a failure mode that a
single global accuracy number hides, and that matters enormously to anyone using the
model to interpret a disease variant or design a mutation.

A second concern is methodological rather than biological. Benchmarks of models
trained on the PDB are only meaningful if the test structures were not in training.
AlphaFold-Multimer v2.3 and AlphaFold 3 share a documented training cutoff of
2021-09-30, while v2.2 and earlier used 2018-04-30 [20]. Many published evaluations
of these tools do not partition on that date, and template search — which queries the
PDB as it stands today — can leak a recent answer even to a model whose weights never
saw it. We treat leakage as a first-class experimental variable rather than a caveat.

This study therefore asks three questions, pre-registered before any prediction was run:

1. **Accuracy.** How accurately are neuronal recognition complexes modelled, measured
   on structures released after every tested model's training cutoff?
2. **Failure mode.** Is interface-local accuracy dissociated from global accuracy, as
   the domain-linker architecture predicts?
3. **Trustworthiness.** Does the model's own confidence (ipTM, PAE) identify its
   failures for this class — the only thing that makes a prediction usable when no
   experimental structure exists?

We additionally exploit the two different AlphaFold-Multimer cutoffs as a natural
experiment: for structures released between 2018-05-01 and 2021-09-30, v2.2 is
leakage-free and v2.3 is not, on the *same targets*. The difference between those two
differences estimates how much apparent accuracy is memorisation.

---

## 2. Methods

### 2.1 Dataset construction

All dataset construction was automated; no entry was selected by hand. Scripts
`01`–`03` in the repository reproduce it end to end.

**Candidate retrieval.** We queried the RCSB PDB Search API (full-text service) for
entries containing ≥2 distinct protein polymer entities and matching any of
69 search terms (37 + 32 across two passes) spanning axon-guidance and synaptic-adhesion families
(two passes, `scripts/01_rcsb_candidates.py` and `01b`). Entry-level metadata
(release date, experimental method, resolution, entity descriptions, source organisms,
UniProt accessions, branched glycan entities, non-polymer entities, per-entity sequence
lengths) was retrieved from the RCSB Data API GraphQL endpoint. This returned
**1,073 unique candidate entries**.

**Inclusion and exclusion criteria** (`scripts/02_build_dataset.py`), fixed before any
prediction:

- **I1** experimental structure, X-ray or cryo-EM
- **I2** ≥2 distinct protein polymer entities
- **I3** ≥1 entity in the target class (axon-guidance or synaptic-adhesion receptor or
  its cognate extracellular ligand), matched against the RCSB entity description
- **I4** ≥1 target entity plus a non-immunoglobulin physiological partner
- **I5** resolution ≤4.0 Å (primary); 4.0–5.5 Å retained as a separate low-resolution
  tier, never pooled with the primary tier
- **I6** every protein entity ≥80 aa, which removes peptide-in-groove complexes — a
  distinct problem already benchmarked separately [11]
- **I7** metazoan source organism
- **I8** no viral source organism (receptor hijacking is not endogenous recognition)
- **E1** no antibody fragment, nanobody, VHH, megabody, DARPin or other
  crystallisation aid — antibody–antigen modelling is a separate, already-characterised
  problem [6]
- **E2** no pathogen-derived protein
- **E3** no intracellular-domain-only or enzyme-partner complexes
- **E4** redundancy reduction: one entry per unique set of UniProt accessions, highest
  resolution retained

Of 1,073 candidates, **1,004 were excluded**; `data/dataset_exclusion_log.csv` records
every candidate with the specific criterion that removed it.

**Set definition.**
- **Set A (leakage-free), n = 14.** Released after 2021-09-30, i.e. after the training
  cutoff of every model tested. Primary tier n = 10 (≤4.0 Å); low-resolution tier n = 4.
- **Set B (training-overlap control), n = 15.** Released before 2021-09-30, ≤4.0 Å,
  total modelled length ≤1500 aa, at most two distinct cognate pairs per receptor
  family (highest resolution first).

Final set: **29 complexes**, median total modelled length 593 aa (range 213–1,776),
spanning 11 receptor families. Table 1 and Supplementary Table S1 give the
full set; Supplementary Table S2 is the complete exclusion log.

### 2.2 Input construction

We modelled the **deposited construct** — the SEQRES sequence of each polymer entity,
retrieved from the RCSB Data API — rather than the full-length UniProt sequence. The
reference structure contains only that construct, so modelling a longer chain would add
residues with no experimental counterpart and make global RMSD uninterpretable. The
consequence, stated here and in Limitations, is that these results describe accuracy
for ectodomain-fragment inputs.

The primary arm models the **minimal heterotypic unit**: one copy of each distinct
protein entity. We did not force the deposited stoichiometry, because PDB biological
assembly 1 is frequently software-assigned rather than experimentally established, and
because doing so would push several targets beyond freely available compute and thereby
drop them — a selection bias worse than the problem it solves. Twelve of 29 targets have a
higher-order assembly 1; for those, stoichiometry recovery is reported as a separate
observation and is *not* folded into the accuracy metric.

Chain order was fixed by ascending RCSB entity id for every tool, so no tool received a
different input ordering.

### 2.3 Homology to each model's training window

Release-date partitioning establishes that a structure was absent from training; it does
not establish that the *kind of complex* was unseen. We measured the latter directly.

Release dates for all **182,454** PDB entries released on or before 2021-09-30 were
retrieved from the RCSB (`scripts/13`). `pdb_seqres` was streamed from the RCSB and
filtered on the fly to each training window, then de-duplicated to unique sequences
(`scripts/14a`): **91,178** unique sequences covering 396,857 chains for the
pre-2018-04-30 window, and **120,950** unique sequences covering 592,073 chains for the
pre-2021-09-30 window. Each of the 59 benchmark chains was searched against each window
with MMseqs2 [21] (sensitivity 7.5, E ≤ 1 × 10⁻³), hits were expanded to the PDB entries
containing them, and **each target's own entry was excluded from its own evidence**
(`scripts/14b`).

Two quantities are reported per target per window:

1. **per-chain maximum sequence identity** — had this protein been seen before?
2. **homologous complex in window** — does any *single* entry in the window contain
   homologues (≥30% identity, ≥50% query coverage) of *all* partners? This is the
   stronger leakage proxy, because it asks whether the pairing, not just the fold, was
   available during training.

Set A is accordingly split into **A-novel** (no homologous complex in the pre-2021
window) and **A-homolog**. The whole-Set-A figure remains the headline, because that is
what a release-date-partitioned benchmark reports and is what makes this study
comparable to published ones; the A-novel subset is reported alongside it as the
stricter estimate. Neither is dropped in favour of whichever is more favourable.

This analysis was added on 2026-12-28, after the pre-registration was frozen but
**before any prediction had been run or scored**, and is recorded as a dated addition in
`PREREGISTRATION.md`. Because it depends only on the frozen benchmark set and the PDB,
it cannot have been shaped by results.

### 2.4 Structure prediction

Four arms, with all settings held constant across every complex within an arm
(`PROTOCOL_RUNS.md` gives the exact commands):

| Arm | Tool | Model | Templates | Seeds |
|---|---|---|---|---|
| A1 | ColabFold {{colabfold_version}} [3] | `alphafold2_multimer_v3` (v2.3 weights, cutoff 2021-09-30) | off | 1 (seed 0) |
| A2 | ColabFold {{colabfold_version}} [3] | `alphafold2_multimer_v2` (v2.2 weights, cutoff 2018-04-30) | off | 1 (seed 0) |
| A3 | AlphaFold Server [2] | AlphaFold 3 | n/a | server default |
| V | ColabFold | `alphafold2_multimer_v3` | off | 5 (seeds 0–4), 5-complex subset |

Common ColabFold settings: 5 models, 3 recycles, `--msa-mode mmseqs2_uniref_env`,
`--pair-mode unpaired_paired`, ipTM-weighted multimer ranking.

**Templates were disabled in every ColabFold arm.** This is the central leakage control:
a template search queries the current PDB, so for a target released in 2025 it can
supply the answer regardless of the weight cutoff. Any benchmark of post-cutoff targets
run with templates enabled is not leakage-free.

The sampling-variability subset was fixed by a mechanical rule (Set A sorted by PDB ID,
every third entry) so that the choice could not depend on results: {{variability_subset}}.

### 2.5 Separating fold accuracy from arrangement accuracy

DockQ is interface-local by construction, so a finding that DockQ exceeds a global
TM-score could be a property of the two metrics rather than an observation about the
models. We therefore measured arrangement directly
(`scripts/15_arrangement_error.py`, called from `scripts/09`).

**Per-chain fold accuracy.** Each model chain is superposed onto its native counterpart
*alone* (Kabsch, Cα, after global sequence alignment of model to native), giving a
per-chain RMSD and TM-score. These say whether each chain is correctly folded,
independently of where it sits.

**Inter-chain arrangement error.** The model is superposed on chain A only, that
transform is applied to the whole model, and we then measure the rigid-body motion still
required to bring model chain B onto native chain B — reported as a rotation in degrees
and a centroid displacement in Å. Zero means perfect relative placement. This quantity is
independent of how well either chain is folded.

**Within-chain multi-scale fit.** Each chain is additionally fitted in sliding windows of
50, 100 and 200 residues. Short windows fitting well while the whole chain does not means
the local structure is right and its internal arrangement is wrong — the mechanism we
hypothesise for multi-domain ectodomains on flexible linkers. Window lengths are declared
rather than fitted, and the full sweep is reported, so the conclusion can be inspected at
every scale.

**Validation.** Both measurements are validated against synthetic deformations of
reference structures (`scripts/15_arrangement_error.py --self-test`). Rotating one chain
of 7MRK by 0°, 5°, 15°, 45° and 90° recovers each applied angle to 0.00° while per-chain
TM remains 1.0000 throughout, confirming the measurement separates arrangement from fold
by construction. Bending 9OUA chain A at its midpoint by up to 60° leaves 50-residue
windows at 0.00 Å while whole-chain RMSD rises to 10.91 Å.

We also implemented a recursive spectral domain parser to measure inter-domain
arrangement within chains explicitly. It behaved inconsistently on this benchmark,
leaving 8G81's 539-residue multi-LNS-domain ectodomain unsplit while splitting 7Y4Q
asymmetrically, and its behaviour was governed by an arbitrary split-quality threshold.
Rather than tune that threshold, we report the parameter-free window analysis instead.
The parser is retained in the released code but is used for no reported quantity.

This analysis was added on 2026-12-28, after the pre-registration was frozen but before
any prediction had been run or scored, and is recorded as a dated addition in
`PREREGISTRATION.md`.

We additionally ran a **templates-on arm** (arm T): AF-Multimer v2.3 with identical
weights, seed and recycle count to the primary v2.3 arm, templates enabled, on the 10
Set A primary targets. Because a template search queries the present-day PDB rather than
the PDB as it stood at the weight cutoff, it can supply post-cutoff structural
information irrespective of the weights. Disabling templates in the primary arms is
therefore a deliberate leakage control, and arm T measures what that control costs
instead of asserting that it costs nothing (H6).

### 2.6 Scoring

**Reference.** Biological assembly 1, downloaded as mmCIF from the RCSB
(`scripts/04_download_structures.py`), because that is the object the tools are asked
to predict.

**Primary endpoint.** DockQ [4] (v2 implementation) of the **top-ranked** model, taking
the best interface when the reference contains more than one. DockQ's chain-mapping
search assigns model chains to native chains, so a minimal-unit model is scored against
the corresponding native interface. CAPRI classes follow the standard DockQ thresholds:
incorrect <0.23, acceptable 0.23–0.49, medium 0.49–0.80, high ≥0.80. "Success" means
DockQ ≥0.23 on the rank-1 model; best-of-5 is reported separately and never substituted.

**Secondary endpoints.** iRMSD, LRMSD, f_nat and f_nonnat (DockQ components); global
TM-score and Cα-RMSD over the concatenated complex by TM-align.

**Confidence variables**, read from each tool's own output: ipTM, pTM, ranking score,
mean pLDDT, mean interface pLDDT, and mean inter-chain interface PAE. Interface residues
were defined as any residue with a heavy atom within 5.0 Å of the partner chain.

**Structural covariates**, computed from the reference coordinates
(`scripts/05_annotate_interfaces.py`): buried surface area by Shrake–Rupley
(BSA = (SASA_A + SASA_B − SASA_AB)/2, 1.4 Å probe), number of interface residues,
fraction of SEQRES residues unresolved (disorder proxy), number of chain breaks
(linker-flexibility proxy), presence of a sugar residue contacting the interface and
whether a sugar bridges both partners, chain count in assembly 1, and resolution.

**Pipeline validation.** Before scoring any prediction, the pipeline was validated in
both directions. Scoring each reference against itself returned DockQ = 1.000,
TM-score = 1.000, RMSD = 0.000 Å for every tested target. Rigid-body translation of one
chain produced the expected monotonic decay (DockQ 1.000 → 0.721 → 0.366 → 0.096 → 0.016
for 0, 2, 5, 15 and 40 Å), crossing the CAPRI-acceptable threshold between 5 and 15 Å.
`scripts/99_smoke_test.py` reproduces this.

An integrity gate (`scripts/08_check_predictions.py`) verifies that every expected
output file exists and that each model file came from the intended weights before any
scoring runs. Targets not attempted are recorded explicitly in `data/not_attempted.csv`
rather than being silently absent, because a quietly missing target is a selection bias.

### 2.7 Statistical analysis

Pre-registered in `PREREGISTRATION.md` §6 before any prediction was scored; implemented
in `scripts/10_analyze.py`.

All estimates are reported as the point estimate with a 95% bootstrap confidence
interval (10,000 resamples over complexes); proportions use Jeffreys intervals.
H1 is tested by a paired Wilcoxon signed-rank test of interface against global accuracy
with the paired difference as the effect size, plus Spearman ρ. H2 is tested by the
ROC-AUC of each confidence variable for discriminating success from failure, with a
bootstrap CI, and by directly counting *confident failures* (ipTM ≥0.80 with DockQ
<0.23). H3 is tested by a difference-in-differences on paired v2.2-versus-v2.3 DockQ
across leakage strata. H4 (structural covariates) is explicitly **exploratory**:
Spearman correlations are reported with uncorrected p-values and Benjamini–Hochberg
q-values, with no model selection.

With n = 14 leakage-free complexes this study is powered only for large effects. We
report the minimum detectable effect rather than treating a null result as evidence of
no effect. No result is withheld or emphasised on the basis of its p-value.

---

## 3. Results

> **NOTHING IN THIS SECTION MAY BE WRITTEN UNTIL `results/stats_report.md` EXISTS.**
> Each number below is a placeholder naming the file and field that will supply it.

### 3.1 A benchmark set of neuronal recognition complexes

Table 1 describes the final set. *(This subsection can be written now — it describes
the dataset, not the predictions.)* The 29 complexes span 11 receptor
families and 11 source organisms: 25 X-ray and 4 cryo-EM structures, resolution
1.65–5.30 Å (median 2.96), with interfaces burying 400–1,720 Å² (median 852) across
22–92 interface residues (median 47). Twelve of 29 have a higher-order biological
assembly (>2 chains). Sugars contact the interface in only 4 references and bridge
both partners in 2, which limits what can be concluded about glycosylation (§5).
The leakage-free primary tier (n = 10) spans 6 families at 2.05–4.00 Å.

**Release date alone overstates novelty.** Measuring homology against the pre-2021-09-30
training window (Methods §2.3) shows that a homologous complex — a single PDB entry
containing homologues of all partners — was already present for **7 of 14 Set A targets**
and for **15 of 15 Set B targets**. The median identity of each complex's least-known
chain was **0.825** in Set A and **0.994** in Set B. Set A is therefore genuinely less
covered than Set B, but half of it is not novel at the complex level, and Set A is split
into A-novel (n = 7) and A-homolog (n = 7) accordingly; in the primary tier the split is
5 and 5.

This is a finding about benchmark construction, not about AlphaFold: **a set that passes
a release-date leakage filter can still be half-composed of complexes whose homologues
were available during training.** Benchmarks that partition on release date alone, this
one included, should report this quantity.

*Source: `results/table1_dataset.csv`, `data/interface_features.csv`,
`data/training_window_homology.csv`.*

### 3.2 Accuracy on leakage-free targets

`{{median DockQ [CI] and success rate [CI] for each arm, Set A primary tier; CAPRI class counts; the same for the low-resolution tier reported separately}}`

*Figure 1. Source: `results/table3_summary_by_arm.csv`, `figures/fig1_accuracy.png`.*

### 3.3 Interface-local versus global accuracy (H1)

`{{H1 by direct measurement: median per-chain TM and worst-chain TM per arm; median inter-chain rotation error in degrees and centroid displacement; the fraction of targets with every chain at TM >= 0.70 yet misplaced by > 30 degrees; Spearman rho between worst-chain TM and inter-chain rotation; the 50/100/200-residue window sweep against whole-chain RMSD}}`


`{{paired difference DockQ − TM-score with CI; Wilcoxon p; Spearman ρ with CI; count of targets with acceptable interface but global RMSD > 5 Å}}`

*Figure 2. Source: `results/stats_report.md` §H1, `figures/fig2_interface_vs_global.png`.*

### 3.4 Does the model know when it is wrong? (H2)

`{{ROC-AUC with CI for ipTM, interface pLDDT, interface PAE; number of confident failures and which targets; number of under-confident successes}}`

*Figure 3. Source: `results/stats_report.md` §H2, `figures/fig3_confidence.png`.*

### 3.5 How much accuracy is memorisation? (H3)

`{{Δ DockQ (v2.3 − v2.2) in each of the three leakage strata, with CIs; difference-in-differences estimate with CI; explicit statement of whether the CI excludes zero}}`

*Figure 4a. Source: `results/stats_report.md` §H3.*

### 3.6 Does prior homology explain accuracy? (H5)

`{{median DockQ [CI] for A-novel vs A-homolog in each arm; median difference with CI; Mann-Whitney p; Spearman rho of least-known-chain identity against DockQ; explicit statement that ~5 per group is underpowered}}`

*Source: `results/stats_report.md` §H5, `results/table3_summary_by_arm.csv`.*

### 3.7 Does the template search leak? (H6)

`{{paired median DockQ with templates off and on across the 10 Set A primary targets; the paired difference with CI and Wilcoxon p; the difference split by whether a homologous complex existed in the training window}}`

*Source: `results/stats_report.md` §H6.*

### 3.8 Unit of analysis: per-interface results

`{{interface counts per arm, median per-interface DockQ, the median of per-target medians, and the within-target spread across interfaces}}`

*Source: `results/stats_report.md` §Per-interface, `results/scores_raw.csv`.*

### 3.9 What predicts failure? (H4, exploratory)

`{{Spearman ρ with CI and BH q for each covariate; explicit note of which covariates had too little variance to test}}`

*Figure 4b, Table 4. Source: `results/table4_covariates.csv`.*

### 3.10 Stoichiometry and sampling variability

`{{for the 10 higher-order targets, whether the minimal-unit prediction corresponds to the native interface; across-seed DockQ range and SD from the 5-seed subset, as the noise floor for every comparison above}}`

---

## 4. Discussion

> *To be written against the actual results. The following are the pre-committed
> interpretations, written now so that the discussion cannot be retrofitted to whatever
> the data happen to show. Each branch is stated with what would license it.*

**If H1 is supported** (interface accurate, global arrangement wrong): the practical
message is that these models are usable for reasoning about binding chemistry — which
residues contact which — and not usable for reasoning about overall molecular geometry,
receptor clustering distance, or the spatial consequences of a variant far from the
interface. This would also mean that reporting a single global accuracy number for this
class is misleading in a specific, correctable way.

**If H1 is not supported**, the domain-linker intuition is wrong for this class and
interface and global accuracy stand or fall together, which simplifies the user's
decision rule.

**If H2 shows poor calibration** (low AUC, or any confident failures): this is the most
actionable finding, because ipTM is the number users actually act on. We will state the
ipTM threshold, if any, above which no failure was observed in this set — and state the
sample size that supports it, since with n = 14 an apparently clean threshold is weak
evidence.

**If H3 shows a positive difference-in-differences**: published accuracy figures for
these tools are inflated for structures inside the training window, and family
benchmarks that do not partition by release date should be read with that in mind. If
the CI spans zero, we will say that this study could not detect a memorisation effect
and give the minimum effect it could have detected — not that none exists.

**H1 rests on two independent measurements, not on a metric comparison.** If correctly
folded chains (per-chain TM ≥ 0.70) are nonetheless misplaced by tens of degrees, then
the failure mode is arrangement, not folding, and the practical implication is concrete:
a user should trust the local structure of each subunit far more than the relative
geometry of the assembly, and interface-local confidence should not be read as
confidence in the quaternary arrangement. If instead fold quality and placement quality
move together, the dissociation we hypothesised does not exist and the DockQ-versus-TM
gap was indeed a metric artifact — which we would report as such.

**H5 and the A-novel subset.** If accuracy is markedly lower on A-novel than on
A-homolog targets, then even release-date-partitioned benchmarks overstate
generalisation, and the A-novel figure is the one a user facing a genuinely
uncharacterised complex should use. If the two are indistinguishable, that is evidence
the models generalise beyond memorised pairings — but with ~5 targets per group we will
state the minimum detectable difference rather than claim equivalence.

Independently of the prediction results, the composition finding stands on its own: half
of a set that passes a release-date leakage filter had homologous complexes available
during training. We recommend that any benchmark of PDB-trained models report this
quantity, and we provide the scripts to compute it.

Relation to prior work: we will compare the Set A success rate directly against the
heterodimer rates of [5] and [9] and the chemokine-receptor rates of [8], noting that
differences in target selection, ranking and scoring conventions make such comparisons
indicative rather than exact.

---

## 5. Limitations

Written before results, so that it cannot be trimmed to fit them.

1. **Sample size.** Fourteen leakage-free complexes, ten in the primary tier. This is
   not a limitation of effort but of the field: these are all the qualifying structures
   that exist. Confidence intervals will be wide; only large effects are detectable; and
   subgroup comparisons within Set A are descriptive only.
2. **Training overlap is controlled and measured, but not eliminated.** Release date
   establishes only that a structure was absent from training. We therefore measured
   homology to each training window directly (Methods §2.3) and found that 7 of 14 Set A
   targets already had a homologous complex available, which is why results are also
   reported for the stricter A-novel subset. Two residual gaps remain: the actual
   training set is not public, so the PDB window is a proxy for it; and sequence identity
   is a proxy for what the model can transfer — a structurally similar complex below 30%
   identity would not be counted, so our novelty estimate is, if anything, optimistic.
3. **Template leakage.** Controlled by disabling templates. Results therefore describe
   the no-template setting, which is more conservative than typical usage; users who
   enable templates should expect different, and on recent targets artificially better,
   numbers.
4. **AlphaFold Server is not fully controllable.** Seeds, recycling and ranking are not
   user-settable in the way they are in ColabFold, so arm A3 is not matched to A1/A2 in
   every respect. Differences between AF3 and AF-Multimer confound model architecture
   with inference settings.
5. **AF3's documented cutoff needs re-verification.** The 2021-09-30 date is taken from
   the AF3 publication and server documentation; at least one secondary source reports
   that AF3 trained two models with different cutoffs. This is flagged for the Phase 5
   check and the conclusion about AF3 leakage depends on it.
6. **Construct, not protein.** We model deposited constructs, so results do not speak to
   full-length receptors, transmembrane or cytoplasmic regions.
7. **Stoichiometry.** Twelve of 29 references are higher-order assemblies. The primary
   arm models the minimal heterotypic unit, so it cannot
   test whether the tools recover higher-order assembly. The supplementary stoichiometry
   arm is confounded: every target small enough to run at deposited stoichiometry is in
   Set B, so it is descriptive only.
8. **Reference quality.** Several Set A references are at 3.5–5.3 Å, where side-chain
   placement and therefore f_nat are themselves uncertain. The low-resolution tier is
   reported separately for this reason, and DockQ against a 4.8 Å reference should not
   be read to three decimal places.
9. **Interface glycans are nearly untestable here.** Sugars contact the interface in
   only a handful of references and bridge it in fewer. Any glycosylation conclusion
   would be anecdotal, and we report it as untestable rather than null.
10. **Model versions are a moving target.** These results apply to the specific weights
    and server state recorded in Methods on the dates given. They are not a permanent
    statement about "AlphaFold".
11. **The templates-on arm is small and unpaired to AF3.** Arm T covers only the 10 Set
    A primary targets and only AF-Multimer v2.3. AlphaFold Server does not expose a
    template switch, so the equivalent control cannot be run for AlphaFold 3.
12. **Arrangement error is measured on rigid-body terms only.** The inter-chain
    rotation treats each chain as a rigid body, so a chain that is itself distorted
    contributes to both the fold and the arrangement term. The window sweep partly
    separates these, but a model that is wrong at every scale is not decomposed
    cleanly. We report per-chain TM alongside, so such cases are visible.
13. **The novelty stratification is underpowered.** A-novel and A-homolog contain
    about five primary-tier targets each. H5 is pre-specified but cannot resolve
    anything but a very large difference; a confidence interval spanning zero means this
    study could not detect the effect, not that none exists.
14. **Single top-ranked model.** The primary endpoint is rank-1, matching realistic use.
    Heavier sampling improves accuracy for other complex classes [11], and best-of-5 is
    reported, but we did not explore large sampling budgets.
15. **No experimental validation.** This is a computational benchmark against existing
    structures. Where we comment on complexes lacking experimental structures, those are
    predictions with stated confidence limits, not findings.

---

## 6. Data and code availability

All data, code and intermediate outputs are in the project repository:

| Item | Path |
|---|---|
| Pre-registration (frozen before predictions) | `PREREGISTRATION.md` |
| Run protocol with exact commands | `PROTOCOL_RUNS.md` |
| Dataset construction | `scripts/01`–`03` |
| Candidate pull (1,073 entries) and exclusion log | `data/rcsb_candidates_all.csv`, `data/dataset_exclusion_log.csv` |
| Final benchmark set | `data/benchmark_set.csv` |
| Input sequences, exactly as submitted | `fasta/`, `data/sequences.csv` |
| AlphaFold Server job files | `af3_jobs/` |
| Reference structures | `data/pdb/` (from RCSB) |
| Interface features from reference coordinates | `data/interface_features.csv` |
| PDB entry release dates (182,454 entries) | `data/pdbseq/entry_release_dates.csv` (`scripts/13`) |
| Training-window sequence databases | `data/pdbseq/window_*.fasta` (`scripts/14a`) |
| Training-window homology per target | `data/training_window_homology.csv` (`scripts/14b`) |
| All homology hits | `data/training_window_hits.csv.gz` |
| Arrangement-error measurement + self-tests | `scripts/15_arrangement_error.py` |
| Scoring and analysis | `scripts/08`–`10` |
| Pipeline validation | `scripts/99_smoke_test.py` |
| All predicted structures | {{Zenodo DOI — deposit before submission}} |

Experimental structures are from the RCSB PDB; accession codes are in Table 1 and
Supplementary Table S1. Predictions were produced with ColabFold [3] and the AlphaFold
Server [2]. Scoring used DockQ [4].

**Reproducibility note.** `scripts/01`–`05` reconstruct the dataset from the live PDB.
Because the PDB grows, re-running them after the date in Methods may return additional
candidates; `data/benchmark_set.csv` is the frozen set this paper analyses.

---

## 7. Author contributions, funding, competing interests

*To be completed.* Declare: no competing interests; any compute funding; and that
AlphaFold Server was used under its terms of service.

---

## References

See `paper/REFERENCES.md` for the verified list with DOIs and PMIDs. Numbering in this
manuscript follows that table. Reference 19 is a preprint and is labelled as such;
reference 20 is a software release note cited with its access date.
