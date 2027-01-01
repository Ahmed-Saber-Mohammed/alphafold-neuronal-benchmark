# Phase 2 — Prediction run protocol

Everything here is fixed by `PREREGISTRATION.md` §7. Do not change a setting
mid-way through the set; if you must, record it under "Deviations" there.

---

## 0. What you are running

| Arm | Tool | Model | Templates | Seeds | n complexes |
|---|---|---|---|---|---|
| **A1** | ColabFold | `alphafold2_multimer_v3` (cutoff 2021-09-30) | **off** | 1 (seed 0) | 29 |
| **A2** | ColabFold | `alphafold2_multimer_v2` (cutoff 2018-04-30) | **off** | 1 (seed 0) | 29 |
| **A3** | AlphaFold Server | AlphaFold 3 | n/a | server default | 29 |
| **V** | ColabFold | `alphafold2_multimer_v3` | off | **5** (seeds 0–4) | 5 (variability subset) |

Arms A1 and A2 are what make H3 testable. Do not skip A2 — it is the control
that tells you how much of the accuracy is memorisation.

**Templates must be off in every ColabFold arm.** A template search queries the
PDB as it exists *today*, so for a Set A target released in 2025 the template
search can hand the model the answer even though the weights never saw it. With
templates on, the leakage control is void.

---

## 1. ColabFold — the recommended route

ColabFold's batch notebook does not take a folder of FASTA files, so use the
**`colabfold_batch`** command line inside a Colab runtime. That gives you one
command for the whole set and identical settings everywhere.

### 1.1 Open a GPU runtime
<https://colab.research.google.com> → new notebook → Runtime → Change runtime
type → **T4 GPU** (free tier) → Save.

### 1.2 Cell 1 — install
```python
%%bash
set -e
pip install -q --no-warn-conflicts "colabfold[alphafold-minus-jax] @ git+https://github.com/sokrypton/ColabFold"
pip install -q "jax[cuda12]==0.4.35"
# MSA server access needs no key; it is the public ColabFold MMseqs2 API
colabfold_batch --help | head -5
```

### 1.3 Cell 2 — upload inputs
Zip the `fasta/` folder on your machine and upload it:
```python
from google.colab import files
up = files.upload()          # choose fasta.zip
!unzip -o -q fasta.zip -d /content/
!ls /content/fasta | wc -l   # expect 29
```

### 1.4 Cell 3 — mount Drive so results survive a disconnect
```python
from google.colab import drive
drive.mount('/content/drive')
!mkdir -p /content/drive/MyDrive/afbench/{v3,v2,v3_seeds}
```

### 1.5 Cell 4 — Arm A1 (v3 weights, primary)
```python
%%bash
cd /content
colabfold_batch \
  --model-type alphafold2_multimer_v3 \
  --num-models 5 \
  --num-recycle 3 \
  --num-seeds 1 \
  --random-seed 0 \
  --rank multimer \
  --msa-mode mmseqs2_uniref_env \
  --pair-mode unpaired_paired \
  --zip \
  /content/fasta \
  /content/drive/MyDrive/afbench/v3 \
  2>&1 | tee /content/drive/MyDrive/afbench/v3/colabfold_v3.log
```

### 1.6 Cell 5 — Arm A2 (v2 weights, leakage control)
Identical except `--model-type`:
```python
%%bash
cd /content
colabfold_batch \
  --model-type alphafold2_multimer_v2 \
  --num-models 5 --num-recycle 3 --num-seeds 1 --random-seed 0 \
  --rank multimer --msa-mode mmseqs2_uniref_env --pair-mode unpaired_paired --zip \
  /content/fasta \
  /content/drive/MyDrive/afbench/v2 \
  2>&1 | tee /content/drive/MyDrive/afbench/v2/colabfold_v2.log
```

### 1.7 Cell 6 — Arm V (sampling variability, 5 seeds, 5 complexes)
The subset is fixed by the rule in the pre-registration (Set A sorted by PDB ID,
every third). Run `scripts/07_variability_subset.py` locally to print it, then:
```python
%%bash
mkdir -p /content/varfa
# copy in only the subset FASTAs printed by scripts/07
for f in 10RJ 7MRS 7ZA1 8EGW 9N4T; do cp /content/fasta/$f.fasta /content/varfa/; done
colabfold_batch \
  --model-type alphafold2_multimer_v3 \
  --num-models 5 --num-recycle 3 --num-seeds 5 --random-seed 0 \
  --rank multimer --msa-mode mmseqs2_uniref_env --pair-mode unpaired_paired --zip \
  /content/varfa /content/drive/MyDrive/afbench/v3_seeds \
  2>&1 | tee /content/drive/MyDrive/afbench/v3_seeds/colabfold_seeds.log
```

### 1.8 Memory
On a free T4 the largest targets may OOM. Current set sizes (total residues):

| Target | residues | risk |
|---|---|---|
| 10RJ | 1776 | likely OOM on T4 |
| 9N4T | 1433 | borderline |
| 8G81 | 1340 | borderline |
| 6FKM | 1293 | borderline |
| 7Y4Q | 1246 | borderline |
| 7OL4 | 1209 | borderline |
| all others | ≤ 1007 | fine |

If one OOMs: **do not change the settings for that target only** — that breaks
comparability. Instead rerun the whole arm on Colab Pro (A100/L4) or your local
GPU, or record the target as "not attempted — compute limit" and exclude it from
every arm symmetrically. Record whichever you do in the Deviations section.

Colab free sessions time out; `--zip` plus writing to Drive means a disconnect
costs you one target, not the run. `colabfold_batch` skips targets whose output
already exists, so re-running the same cell resumes.

---

## 2. AlphaFold Server (AF3) — Arm A3

1. Go to <https://alphafoldserver.com> and sign in.
2. Check the current daily job quota and maximum job size shown in the UI. Note
   both in your lab notebook — they change, and the paper's Methods must state
   what they were on the day you ran.
3. Upload `af3_jobs/af3_jobs_batch1.json`, then `batch2.json` the next day if the
   quota requires it.
4. `af3_jobs/OVERSIZED.csv` lists jobs above 5000 residues. If the server refuses
   one, record it as not attempted rather than shrinking the construct.
5. Download each result as a ZIP into `predictions/af3/<PDBID>/`.

The server returns `*_model_0.cif` plus `*_summary_confidences_0.json`
(containing `iptm`, `ptm`, `ranking_score`, `chain_pair_iptm`) and
`*_confidences_0.json` (per-atom pLDDT, PAE matrix). The analysis scripts read
these directly — do not rename them.

---

## 3. Expected output layout

Arrange downloads exactly like this; the Phase 3 scripts assume it:

```
predictions/
  afm_v3/<PDBID>/   <PDBID>_unrelaxed_rank_001_alphafold2_multimer_v3_model_*.pdb
                    <PDBID>_scores_rank_001_*.json
                    <PDBID>_predicted_aligned_error_v1.json   (if produced)
                    log.txt
  afm_v2/<PDBID>/   same, multimer_v2
  af3/<PDBID>/      fold_<name>_model_0.cif
                    fold_<name>_summary_confidences_0.json
                    fold_<name>_confidences_0.json
  afm_v3_seeds/<PDBID>/  all 25 models (5 models x 5 seeds)
```

Run `scripts/08_check_predictions.py` before any analysis — it verifies every
expected file exists, every chain count matches the reference, and no target was
silently skipped. **Do not start Phase 3 until that script reports zero problems**,
because a missing target that you don't notice becomes a silent selection bias.

---

## 4. Record for the Methods section

Fill this in as you go; the paper needs it verbatim.

| Item | Value |
|---|---|
| ColabFold version | **1.6.3** (reported by `colabfold_batch` at run start) |
| GPU model | **Tesla T4, 15360 MiB** (free Colab allocation) |
| MMseqs2 API date accessed | **2026-12-28** (ColabFold public MSA server, `mmseqs2_uniref_env`) |
| AlphaFold Server access date | *(Arm A3 not yet run)* |
| AF Server stated daily quota | *(Arm A3 not yet run)* |
| AF Server stated max job size | *(Arm A3 not yet run)* |
| Any target not attempted + why | *(none yet; record in `data/not_attempted.csv`)* |

### 4.1 Run log

Kept as the runs happen, because Colab output scrolls away and the runtime is
reclaimed. One row per launch, not per target.

| Date | Arm | Targets | Outcome |
|---|---|---|---|
| 2026-12-28 | A1 (`afm_v3`) | 10 primary | Started 11:18. Runtime idle-reclaimed by Colab after ~1 h with 2 targets complete (7MRK, 8E51). |
| 2026-12-28 | A1 (`afm_v3`) | 10 primary | Resumed 12:54 on a fresh T4. ColabFold skipped 7MRK and 8E51 as already done and continued from 9AZ3. **No work lost** — outputs were in Drive, not on the runtime. |

**Operational notes for the Methods/Limitations text.** Free Colab reclaims an idle
GPU runtime after roughly 90 minutes, which ends the session and clears every cell
output. Writing predictions to Google Drive rather than the runtime's local disk made
this recoverable: a resumed run skips targets that already have results, so the only
loss is the target in flight. The interruption changes no setting and therefore does
not affect comparability between arms -- the flags are fixed in this file and were
identical before and after. Record any run where that was *not* true.

---

## Arm T — AF-Multimer v2.3, templates ON (added 2026-12-28)

Tests whether the template search leaks post-cutoff structures (H6). **Set A primary
only — 10 targets.** Everything except `--templates` must match arm A1 exactly, or the
comparison is not paired.

```bash
# Colab cell for arm T. Identical to arm A1 except --templates.
!colabfold_batch \
    --model-type alphafold2_multimer_v3 \
    --templates \
    --num-recycle 3 \
    --num-seeds 1 \
    --random-seed 0 \
    --num-models 5 \
    --msa-mode mmseqs2_uniref_env \
    --rank multimer \
    /content/fasta_setA_primary \
    /content/drive/MyDrive/predictions/afm_v3_tmpl
```

Build the 10-target input directory first:

```bash
!mkdir -p /content/fasta_setA_primary
!cd /content/fasta && cp 7ZA3.fasta 8EGW.fasta 7MRS.fasta 8E51.fasta 10RJ.fasta \
    7MRK.fasta 7MRN.fasta 8G81.fasta 9AZ3.fasta 9N4T.fasta \
    /content/fasta_setA_primary/
```

**Record for Methods:** the MMseqs2 template-search date, and the PDB release used for
templates. The template database is *not* frozen at the weight cutoff, which is the whole
point of the test — note the date so the result is interpretable.

Check it with:

```bash
.venv/bin/python scripts/08_check_predictions.py --arms afm_v3_tmpl
```

### Invalidated run — 2026-12-28, Arm A1 (first attempt)

**All predictions produced before this entry are discarded.** They are not
complexes.

The input FASTA files were written with one `>` record per chain. That is a valid
FASTA file, but it is not how `colabfold_batch` is told to build a complex: it
expects ONE record whose chains are joined by `:`. Given multiple records it logs

    More than one sequence in /content/in_primary/<ID>.fasta,
    ignoring all but the first sequence

and predicts a **monomer of chain 1**. The output is still named
`..._multimer_v3_model_N...`, so nothing in the filenames or the score JSONs
reveals the error.

Confirmed from the run log: `Query 3/10: 9AZ3 (length 305)`, while 9AZ3 is a
589-residue complex of 305 + 284. Seven targets had completed (7MRK, 8E51, 9AZ3,
7MRN, 7MRS, 8EGW, 7ZA3), roughly 3.5 h of T4 time. All are void: a monomer has no
interface, so DockQ — the primary endpoint — is undefined for every one of them.

No result was computed from this output, and none entered the manuscript; the
accuracy sections were still unfilled when the error was found.

**Fixes, so this cannot recur silently:**

| Where | Guard |
|---|---|
| `scripts/03_finalize_set.py` | writes ONE record per complex, chains joined by `:`; header records chain ids, per-chain lengths and the total |
| `scripts/18_make_colab_notebook.py` | the staging cell asserts every input is single-record and colon-separated, before any GPU work |
| `scripts/08_check_predictions.py` | counts chains in each top-ranked model and fails the target if it has fewer than the entity list requires |

The third is the one that matters: it checks the *output*, so it catches any future
cause of a monomer prediction, not just this one.

Nothing else in the protocol changes. Weights, templates, recycles, seeds and
ranking are untouched, so the re-run is comparable to the plan as pre-registered.

### Interrupted run — 2026-12-28, Arm A1 (second attempt, corrected inputs)

Started 15:02 UTC on a Colab free-tier T4 with the corrected single-record FASTA.
The inputs were right this time: the log shows `Query 1/10: 8E51 (length 473)`,
matching `total_len` for 8E51 in `benchmark_set.csv`, with zero occurrences of
`ignoring all but the first sequence`. Per-model lines carry an ipTM value, which
is undefined for a monomer — independent confirmation that complexes were being
predicted.

The runtime was reclaimed at about 15:31 UTC, ~29 minutes in, during target 2 of
10 (7MRN). The browser tab had lost its connection; Colab free tier reclaims a
runtime whose front end is disconnected, and the VM is wiped with it. Completed
work: 8E51 only.

**Measured throughput.** 8E51 (473 aa) took 20.3 min wall-clock for 5 models at
3 recycles. Individual models took 247-250 s. Scaling that by L^2 over the Set A
primary targets gives ~14 h of T4 time for arm A1's 10 targets alone, and ~29 h
for all 29 targets in one arm. 10RJ (1776 aa) alone projects to ~4.8 h in a single
uninterrupted run, which free-tier Colab has not once sustained.

No results from this run enter the analysis; 8E51's output is kept on Drive and
will be reused if arm A1 resumes under the same settings, since the settings and
weights are identical and ColabFold skips targets that already have output.

### Free-tier GPU quota exhausted — 2026-12-28, ~21:05 UTC

After the second A1 interruption, a third runtime was requested and Colab refused:
"You cannot currently connect to a GPU due to usage limits in Colab." The free-tier
daily GPU allowance for this account is spent. No further ColabFold run is possible
today on this account; the allowance resets on Google's own schedule, typically
within 24 h.

Cumulative free-tier record for arm A1 so far: three runtime allocations, three
losses (one to the monomer-input bug, two to runtime reclaim), one target completed
(8E51). This is recorded because it bears directly on the feasibility section of
the protocol, not only on scheduling: the measured requirement of ~14 T4-hours for
arm A1's 10 targets, against observed uninterrupted sessions of 0.5-3.5 h and a
daily cap reached after roughly one hour of compute, means the pre-registered
protocol cannot be completed on free-tier Colab as written.

### Platform change and first Kaggle attempt — 2026-12-29

**Why the move.** Free-tier Colab proved unable to hold a runtime (three losses and a
quota cutoff on 2026-12-28, logged above). Kaggle commits a notebook to a server-side
batch run that needs no browser, allocates two T4s rather than one, and allows about
30 GPU-hours per week against Colab's roughly one hour per day. The protocol was
re-costed for it: with `--num-models 1` (deviation recorded in PREREGISTRATION.md) the
A1+A2 core on the 10 Set A primary targets is 5.7 T4-hours, or 2.9 h wall-clock across
the two GPUs, and the complete four-arm protocol including Set B is 24.3 GPU-hours,
inside the weekly quota.

**First push failed: no accelerator.** Kernel version 1 of
`ahmedyousef3333/axon-guidance-colabfold-arms` was pushed with
`machine_shape: NvidiaTeslaT4` and `enable_gpu: true`, both confirmed by pulling the
metadata back from Kaggle. The run nonetheless executed on CPU: the log's first
substantive line is `nvidia-smi: command not found`, and the notebook stopped there.
No GPU quota was consumed.

The probable cause is that the account is not phone-verified. Kaggle gates both GPU
access and notebook internet access on phone verification and, rather than refusing a
push that requests an accelerator, runs it without one. This has not been confirmed
directly — the account settings page was not readable from this session — so it is
recorded as the leading hypothesis, not a finding.

**Change made in response.** The notebook's first cell is now a preflight that checks
for an accelerator and for outbound internet, reports whichever is missing in terms of
the setting that fixes it, and exits before any install or GPU work. The previous
version raised `FileNotFoundError` from `nvidia-smi`, which states the symptom and
hides the cause.

### Arm A1 + A2 core run started — 2026-12-29, Kaggle

Kernel version 3 of `ahmedyousef3333/axon-guidance-colabfold-arms`, stage `core`:
arms A1 (v2.3) and A2 (v2.2), templates off, `--num-models 1`, `--num-recycle 3`,
`--random-seed 0`, `--rank multimer`, MSA mode `mmseqs2_uniref_env`, on the 10 Set A
primary targets, split across two T4s by predicted cost (GPU 0: 10RJ 8EGW 7ZA3 7MRK
8E51, 1.44 h; GPU 1: 9N4T 8G81 9AZ3 7MRS 7MRN, 1.41 h).

Versions 1 and 2 failed in the preflight with no accelerator and no outbound internet;
the account was phone-verified between versions 2 and 3, after which the preflight
passed and the run proceeded. That sequence confirms the hypothesis recorded above:
Kaggle gates GPU and notebook internet on phone verification and silently runs an
unverified request on CPU rather than refusing it. Neither failed version consumed GPU
quota.

### Arm A1 + A2 core run completed — 2026-12-29, Kaggle

Kernel `ahmedyousef3333/axon-guidance-colabfold-arms`, version 3, stage `core`,
status COMPLETE after **2.68 h** wall clock on 2x Tesla T4 (estimate was 2.9 h).
Both primary arms ran: `afm_v2` (AlphaFold-Multimer **v2.2** weights,
`alphafold2_multimer_v2`) and `afm_v3` (**v2.3**, `alphafold2_multimer_v3`), one
model per target, templates off, `--msa-mode mmseqs2_uniref_env`.

**9 of 10 Set A primary targets completed per arm. 10RJ failed on both.** The
failure is recorded, not silently dropped; from `log_gpu0.txt`:

```
2026-12-29 00:10:03  Query 5/5: 10RJ (length 1776)
E1229 00:11:00  cuda_executor.cc:1348] [0] Failed to allocate device memory of
    10.49GiB (11268364248 bytes): RESOURCE_EXHAUSTED: CUDA_ERROR_OUT_OF_MEMORY
2026-12-29 00:11:01  Could not predict 10RJ. Not Enough GPU memory?
```

10RJ is 1,776 residues. `TF_FORCE_UNIFIED_MEMORY=1` with
`XLA_PYTHON_CLIENT_MEM_FRACTION=4.0` was set and did not rescue it: the request
is a single 10.49 GiB allocation on a 15 GB card already holding the MSA and
model parameters. This was the risk flagged before the run. 10RJ produced its
MSA (`10RJ.a3m`, `10RJ_env/`, `10RJ_pairgreedy/`) but no structure, so the MSA
need not be recomputed if it is retried on a larger card.

Consequence: the primary paired contrast rests on **9 targets, not 10**, and
10RJ — the largest target in the set — is absent from both arms equally, so the
pairing is preserved. It must be reported as a compute failure, not as a
prediction failure, and it must not be read as evidence for H4 (large assemblies
fail): the model never ran.

**Incomplete retrieval.** The Kaggle OAuth token (issued 00:08) expired during
`kernels output`, which then returned
`Permission 'kernels.get' was denied` and stopped mid-download. Retrieved so
far: `afm_v2` complete (9 scored targets + run logs), `afm_v3` truncated after
3 targets. The server-side run finished all of both arms; this is a transfer
gap, not a run gap. Re-authenticating (`kaggle auth login`, the user's own
OAuth step) and re-running `scripts/21_kaggle_launch.py fetch` completes it.

### Stage two started — 2026-12-29, Kaggle kernel version 4

Stage `rest`: Set B (19 targets), arm T (templates on, H6) and arm V (five
seeds, H1 variability). Pushed after two fixes made during the core-run
post-mortem:

1. `XLA_PYTHON_CLIENT_ALLOCATOR=platform` removed from the per-shard
   environment. It was set alongside `TF_FORCE_UNIFIED_MEMORY=1`, which it
   silently cancels: the platform allocator services each allocation straight
   from the driver and cannot oversubscribe the card. That is why 10RJ died
   asking for 10.49 GiB on a 15 GB T4, and the error naming
   `allocator SE_0_space_0` (StreamExecutor's own) is the evidence. Arms T and V
   both include 10RJ and would have hit the same wall.
2. The label bug in `scripts/10_analyze.py` (`split('_w')[1]` matched the `_w`
   inside `_window_`, printing "indow aa" instead of the window size).

**Why stage two is now the critical path.** The core run leaves H3's central
cells empty: the difference-in-differences needs targets released
2018-05-01 … 2021-09-30, seen by v2.3 but not v2.2, and Set A has none of those
by construction. The core run established the **control** condition instead —
Δ DockQ (v2.3 − v2.2) on leakage-free targets, 0.005 [-0.011, 0.029], n = 9,
i.e. no advantage where neither model saw the answer. The contrast that tests
memorisation lives entirely in Set B.

GPU quota: 2.68 h of ~30 h consumed by the core run before this one started.

### Stage two completed — 2026-12-30, Kaggle kernel version 4

Status reached COMPLETE. The run sat QUEUED for several hours first; that is
Kaggle's GPU queue and not a fault in the notebook.

Two process notes worth keeping, because both cost time:

1. The first watcher of this run exited reporting success while the kernel was
   still QUEUED. It matched the word "error" inside a DNS failure message. The
   watcher now parses only the `KernelWorkerStatus.<STATE>` token and treats an
   unreadable reply as "retry", never as an outcome. See QC_AND_SUBMISSION.md.
2. `timeout` does not exist on macOS. A download command prefixed with it failed
   with "command not found" and the fetch never ran, while the surrounding
   output still printed and looked plausible. Use `gtimeout`, or omit it.

Outputs are downloaded into `kaggle_output/` and staged into `predictions/` as
symlinks, so the prediction data exists on disk exactly once. Disk space has been
the binding constraint on this machine throughout; see HANDOFF.md section 8.

### All arms scored and analysed — 2026-12-30

Final inventory: `afm_v2` 28, `afm_v3` 28, `afm_v3_tmpl` 10 per-target rows, plus
25 per-seed models from `afm_v3_seeds` (5 targets x 5 seeds). `af3` remains
unrun; it needs manual submission at AlphaFold Server by a human who accepts the
terms, and its daily quota and job-size limit must be recorded on the day it runs.

10RJ succeeded in arms T and V with the allocator conflict removed, confirming
that the core-run failure was configuration and not a hardware limit. The two
`data/not_attempted.csv` rows remain correct for the core arms as actually run.
Re-running 10RJ in A1/A2 (~1.9 h of quota) would complete Set A primary at n=10.
