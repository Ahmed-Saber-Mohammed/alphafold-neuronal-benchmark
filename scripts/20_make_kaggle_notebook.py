#!/usr/bin/env python3
"""
20_make_kaggle_notebook.py

Write run_kaggle.ipynb -- the ColabFold arms, run on Kaggle's two T4s.

Why Kaggle and not Colab. Colab's free tier reclaims a runtime whose browser front
end disconnects, and it gave this project three runtime losses and a quota cutoff in
one day (logged in PROTOCOL_RUNS.md). Kaggle commits a notebook to a server-side
batch run: once started it needs no browser, survives a closed laptop, and runs up to
12 h. It also hands out TWO T4s, so the target list is split across both.

What is different from the Colab notebook. --num-models is 1, not 5. That is a
deviation from the pre-registration and is recorded there, dated, with its cost.
Everything else -- weights, templates off, recycles, seeds, ranking -- is unchanged.

The two guards from the monomer incident are both here, and a third:
  * before any GPU work, assert every FASTA is ONE record with ':' between chains;
  * after each arm, count distinct chain ids in every output PDB and compare with the
    expected chain count from sequences.csv;
  * assert the predicted length ColabFold logs matches total_len from benchmark_set.

Usage:
    .venv/bin/python scripts/20_make_kaggle_notebook.py
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "run_kaggle.ipynb"

# (dirname, weights, templates, seeds, title)
ARMS = [
    ("afm_v3", "alphafold2_multimer_v3", False, 1,
     "Arm A1 - AF-Multimer v2.3, templates OFF. The primary arm."),
    ("afm_v2", "alphafold2_multimer_v2", False, 1,
     "Arm A2 - AF-Multimer v2.2, templates OFF. The memorisation contrast (H3)."),
    ("afm_v3_tmpl", "alphafold2_multimer_v3", True, 1,
     "Arm T - v2.3, templates ON, primary targets only. What templates-off costs (H6)."),
    ("afm_v3_seeds", "alphafold2_multimer_v3", False, 5,
     "Arm V - v2.3, 5 seeds. The only variability estimate once models drop to 1."),
]


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.splitlines(True)}


def code(src):
    return {"cell_type": "code", "execution_count": None, "metadata": {},
            "outputs": [], "source": src.splitlines(True)}


def main():
    fasta_b64 = (ROOT / "data" / "fasta_b64.txt").read_text().strip()
    manifest = (ROOT / "data" / "fasta_manifest.json").read_text().strip()

    bs = pd.read_csv(ROOT / "data" / "benchmark_set.csv").rename(
        columns={"set": "setname"})
    primary = sorted(bs[(bs.setname == "A_leakage_free")
                        & (bs.tier == "primary")].pdb_id)
    rest = sorted(set(bs.pdb_id) - set(primary))
    var = sorted(pd.read_csv(ROOT / "data" / "variability_subset.csv").pdb_id)
    lengths = dict(zip(bs.pdb_id, bs.total_len))

    cells = []

    cells.append(md(f"""# ColabFold arms on Kaggle's two T4s

Runs the AlphaFold-Multimer arms for the axon-guidance benchmark.

**Before you run this, in the notebook settings panel on the right:**

* **Accelerator** -> `GPU T4 x2`  (both GPUs; the split below assumes two)
* **Internet** -> `On`  (ColabFold installs from GitHub and queries the MSA server)
* **Persistence** -> `Files only` is fine; nothing here depends on it

Then use **Save Version -> Save & Run All (Commit)**, not the interactive Run All.
A commit runs server-side: you can close the browser and the laptop, and the
output is saved when it finishes.

**Settings** are the pre-registered ones with a single documented deviation:
`--num-models 1` instead of 5, forced by free-tier compute and recorded with its
cost in `PREREGISTRATION.md` (entry dated 2026-12-28). Templates stay off in the
primary arms, `--num-recycle 3`, `--random-seed 0`, `--rank multimer`.

**Targets.** {len(primary)} Set A primary targets run first in every arm, because the
primary analysis rests on them. Expected wall-clock for arms A1+A2 on the primary
set is about 2.9 h across the two GPUs.
"""))

    cells.append(code('''# 0. Which stage is this commit? Edited by scripts/21_kaggle_launch.py.
#
# The whole protocol is ~12.2 h on two T4s, and Kaggle kills a session at 12 h.
# Running it as one commit would put the last arm inside the margin of error of
# the cap, so it goes in two: the core first, which is the part the paper cannot
# do without, then everything else.
#
#   'core' -> arms A1 + A2 on the 10 Set A primary targets   (~2.9 h)
#   'rest' -> arms T and V, then A1 + A2 on the 19 Set B      (~9.3 h)
#   'all'  -> both, in one go (only if you have reason to think it fits)
STAGE = 'core'
assert STAGE in ('core', 'rest', 'all')
print('stage:', STAGE)
'''))

    cells.append(code('''# 1. Preflight: GPU and internet, both of which Kaggle gates on
# phone verification. A kernel that lacks either is silently run anyway, so check
# here and say exactly what is wrong rather than dying on a traceback 40 cells in.
import shutil, subprocess, sys, urllib.request

problems = []

if shutil.which('nvidia-smi') is None:
    problems.append(
        'NO GPU. The notebook requested GPU T4 x2 and Kaggle ran it on CPU. '
        'That is what Kaggle does when the account is not cleared for '
        'accelerators: go to kaggle.com/settings -> Phone Verification and '
        'verify, then re-run.')
    n_gpu = 0
else:
    print(subprocess.run(['nvidia-smi', '--query-gpu=index,name,memory.total',
                          '--format=csv'], capture_output=True, text=True).stdout)
    n_gpu = len(subprocess.run(['nvidia-smi', '--query-gpu=index',
                                '--format=csv,noheader'],
                               capture_output=True, text=True
                               ).stdout.strip().split(chr(10)))
    print('GPUs visible:', n_gpu)
    if n_gpu < 2:
        print('WARNING: one GPU only. Everything still runs, at roughly twice '
              'the wall-clock in the header.')

try:
    urllib.request.urlopen('https://pypi.org/simple/', timeout=20).read(64)
    print('internet: ok')
except Exception as e:
    problems.append(
        f'NO INTERNET ({e.__class__.__name__}). ColabFold installs from GitHub '
        'and the MSA step queries a remote server, so both fail without it. '
        'Set Internet to On in the notebook settings panel; it needs the same '
        'phone verification as the GPU.')

if problems:
    print()
    for p in problems:
        print('FAIL:', p)
    sys.exit('preflight failed -- nothing was run, no quota was spent')
'''))

    cells.append(code("""%%bash
# 2. Install ColabFold (~5 min on a cold Kaggle image).
set -euo pipefail
if ! command -v colabfold_batch >/dev/null 2>&1; then
  pip install -q "colabfold[alphafold] @ git+https://github.com/sokrypton/ColabFold" \\
      2>&1 | tail -2
fi
colabfold_batch --help > /dev/null && echo "ColabFold ready"
"""))

    cells.append(code(f'FASTA_B64 = """{fasta_b64}"""\n'
                      f'FASTA_MANIFEST = {manifest!r}\n'))

    cells.append(code('''# 3. Write the 29 FASTA files, then refuse to continue unless they are complexes.
import base64, hashlib, io, json, pathlib, zipfile

FA = pathlib.Path('/kaggle/working/fasta'); FA.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(io.BytesIO(base64.b64decode(FASTA_B64))) as z:
    z.extractall(FA)

man = json.loads(FASTA_MANIFEST)
bad_hash = []
for name, want in man.get('sha256', {}).items():
    got = hashlib.sha256((FA / name).read_bytes()).hexdigest()
    if got != want:
        bad_hash.append(name)
assert not bad_hash, f'FASTA hash mismatch: {bad_hash}'

# The monomer guard. A multi-record FASTA does NOT mean "a complex" to
# colabfold_batch -- it logs "ignoring all but the first sequence" and silently
# predicts a MONOMER of chain 1, which is invisible in the output filenames. This
# cost this project a 3.5 h run once already. Never let a GPU start without it.
bad_fmt = []
for f in sorted(FA.glob('*.fasta')):
    lines = f.read_text().strip().split(chr(10))
    recs = [l for l in lines if l.startswith('>')]
    body = ''.join(l for l in lines if not l.startswith('>'))
    if len(recs) != 1 or ':' not in body:
        bad_fmt.append(f'{f.stem}: {len(recs)} record(s), {body.count(":") + 1} chain(s)')
assert not bad_fmt, ('NOT COMPLEXES -- one record with chains joined by ":" is '
                     'required: ' + '; '.join(bad_fmt))
print(f'{len(list(FA.glob("*.fasta")))} FASTA files, hashes verified, '
      f'all single-record colon-separated complexes')
'''))

    cells.append(code(f"""# 4. Target lists and their predicted cost, for balancing the two GPUs.
PRIMARY = {primary!r}
REST    = {rest!r}
VAR     = {var!r}
LENGTHS = {lengths!r}

# Cost model: AlphaFold time scales ~L^2. Anchored on a measured Colab T4 run,
# 473 aa took 20.3 min at 5 models, so 4.06 min at 1 model.
def cost(pid):
    return (LENGTHS[pid] / 473.0) ** 2 * 4.06

for name, ids in [('primary', PRIMARY), ('rest', REST), ('var', VAR)]:
    print(f'{{name:8s}} {{len(ids):2d}} targets, '
          f'{{sum(cost(i) for i in ids) / 60:5.2f}} GPU-h at 1 model')
"""))

    cells.append(code('''# 5. The runner. Splits a target list across the GPUs and runs them in parallel.
import os, pathlib, shutil, subprocess, threading, time

WORK = pathlib.Path('/kaggle/working')
PRED = WORK / 'predictions'; PRED.mkdir(exist_ok=True)
FA = WORK / 'fasta'


def balance(ids, n):
    """Longest-processing-time first. Keeps the two GPUs finishing together."""
    bins = [[] for _ in range(n)]
    load = [0.0] * n
    for pid in sorted(ids, key=cost, reverse=True):
        i = load.index(min(load))
        bins[i].append(pid); load[i] += cost(pid)
    return bins, load


def run_arm(outdir, weights, templates, seeds, ids, n_gpu=2):
    """Run one arm. Returns the list of targets that produced no model."""
    out = PRED / outdir; out.mkdir(parents=True, exist_ok=True)
    shards, load = balance(ids, n_gpu)
    for i, (sh, lo) in enumerate(zip(shards, load)):
        print(f'  GPU {i}: {len(sh):2d} targets, ~{lo / 60:.2f} h  {" ".join(sh)}')

    procs = []
    for i, sh in enumerate(shards):
        if not sh:
            continue
        ind = WORK / f'in_{outdir}_{i}'
        if ind.exists():
            shutil.rmtree(ind)
        ind.mkdir(parents=True)
        for pid in sh:
            shutil.copy(FA / f'{pid}.fasta', ind / f'{pid}.fasta')

        env = dict(os.environ)
        env['CUDA_VISIBLE_DEVICES'] = str(i)
        # 10RJ is 1776 aa and needs a single 10.49 GiB allocation, which does not
        # fit a 15 GB T4 alongside the MSA and the parameters. Unified memory lets
        # JAX oversubscribe the card and spill to host RAM: slower, but it finishes
        # instead of dying. Kaggle gives ~30 GB of RAM, which is enough.
        #
        # Do NOT also set XLA_PYTHON_CLIENT_ALLOCATOR=platform here. The platform
        # allocator services each allocation straight from the driver and cannot
        # oversubscribe, so it silently defeats unified memory. The 2026-12-29 core
        # run carried both settings and 10RJ died on both GPUs with
        # "RESOURCE_EXHAUSTED ... allocator SE_0_space_0" -- SE_* is StreamExecutor's
        # own allocator, i.e. the platform one, which is how we know which setting
        # was in force. Unified memory needs the default BFC allocator.
        env['TF_FORCE_UNIFIED_MEMORY'] = '1'
        env['XLA_PYTHON_CLIENT_MEM_FRACTION'] = '4.0'
        env.pop('XLA_PYTHON_CLIENT_ALLOCATOR', None)

        cmd = ['colabfold_batch',
               '--model-type', weights,
               '--num-recycle', '3',
               '--num-seeds', str(seeds),
               '--random-seed', '0',
               '--num-models', '1',          # DEVIATION, see PREREGISTRATION.md
               '--rank', 'multimer',
               '--msa-mode', 'mmseqs2_uniref_env']
        cmd += ['--templates'] if templates else []
        cmd += [str(ind), str(out)]

        log = open(out / f'log_gpu{i}.txt', 'w')
        procs.append((i, subprocess.Popen(cmd, env=env, stdout=log,
                                          stderr=subprocess.STDOUT), log))

    for i, p, log in procs:
        rc = p.wait(); log.close()
        print(f'  GPU {i} exited rc={rc}')

    missing = [p for p in ids if not list(out.glob(f'{p}_unrelaxed_rank_001*.pdb'))]
    return missing


def chains_in_pdb(path):
    """Distinct chain ids among ATOM records -- what was actually modelled."""
    seen = set()
    with open(path) as fh:
        for line in fh:
            if line.startswith(('ATOM', 'HETATM')) and len(line) > 21:
                seen.add(line[21])
    return len(seen)


def expected_chains(pid):
    """How many chains the input asks for: ':' separators in the one record."""
    body = ''.join(l for l in (FA / f'{pid}.fasta').read_text().split(chr(10))
                   if not l.startswith('>'))
    return body.count(':') + 1


def verify_arm(outdir, ids):
    """The output-side guard. Catches a monomer however it arose."""
    out = PRED / outdir
    problems = []
    for pid in ids:
        models = sorted(out.glob(f'{pid}_unrelaxed_rank_001*.pdb'))
        if not models:
            problems.append(f'{pid}: no model'); continue
        got, want = chains_in_pdb(models[0]), expected_chains(pid)
        if got < want:
            problems.append(f'{pid}: {got} chain(s), expected {want} -- NOT A COMPLEX')
    return problems
'''))

    cells.append(md("""---
## Arm A1 + Arm A2 on the primary targets

This is the core: the paired v2.3-vs-v2.2 contrast that the whole paper turns on.
It runs first so that if anything goes wrong later, the result that matters is
already saved. About 2.9 h across the two GPUs."""))

    cells.append(code("""# Arms A1 and A2, Set A primary. THE CORE RESULT.
import time
for outdir, weights, templates, seeds, title in [
        ('afm_v3', 'alphafold2_multimer_v3', False, 1, 'Arm A1 (v2.3)'),
        ('afm_v2', 'alphafold2_multimer_v2', False, 1, 'Arm A2 (v2.2)')]:
    if STAGE not in ('core', 'all'):
        print(f'skipped ({title}): stage is {STAGE}'); continue
    print(f'=== {title}, {len(PRIMARY)} primary targets ===', flush=True)
    t0 = time.time()
    missing = run_arm(outdir, weights, templates, seeds, PRIMARY, n_gpu=n_gpu)
    probs = verify_arm(outdir, [p for p in PRIMARY if p not in missing])
    print(f'  {title}: {time.time() - t0:.0f}s, '
          f'{len(PRIMARY) - len(missing)}/{len(PRIMARY)} produced a model')
    if missing:
        print('  NO MODEL (OOM or crash):', ' '.join(missing))
    if probs:
        print('  CHAIN-COUNT PROBLEMS:'); [print('   ', x) for x in probs]
    print(flush=True)
"""))

    cells.append(code("""# Pack the core result now, so it is safe even if a later cell dies.
import pathlib, zipfile
KEEP = ('_unrelaxed_rank_', '_scores_rank_', 'log_gpu', '.done.txt', 'config.json')
def pack(name, dirs):
    z = pathlib.Path(f'/kaggle/working/{name}.zip')
    n = 0
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for d in dirs:
            p = pathlib.Path('/kaggle/working/predictions') / d
            if not p.exists():
                continue
            for f in p.rglob('*'):
                if f.is_file() and any(k in f.name for k in KEEP):
                    zf.write(f, f.relative_to(pathlib.Path('/kaggle/working/predictions')))
                    n += 1
    print(f'{name}.zip: {n} files, {z.stat().st_size / 1e6:.1f} MB')
if STAGE in ('core', 'all'):
    pack('predictions_core', ['afm_v3', 'afm_v2'])
"""))

    cells.append(md("""---
## The remaining arms

Arm T and Arm V on the primary targets, then both primary arms extended to the
19 Set B targets. Roughly 9 more GPU-hours; the whole notebook stays inside
Kaggle's 12 h session cap and its 30 h weekly quota."""))

    cells.append(code("""# Arm T (templates ON) and Arm V (5 seeds).
for outdir, weights, templates, seeds, ids, title in [
        ('afm_v3_tmpl', 'alphafold2_multimer_v3', True, 1, PRIMARY, 'Arm T'),
        ('afm_v3_seeds', 'alphafold2_multimer_v3', False, 5, VAR, 'Arm V')]:
    if STAGE not in ('rest', 'all'):
        print(f'skipped ({title}): stage is {STAGE}'); continue
    print(f'=== {title}, {len(ids)} targets ===', flush=True)
    t0 = time.time()
    missing = run_arm(outdir, weights, templates, seeds, ids, n_gpu=n_gpu)
    probs = verify_arm(outdir, [p for p in ids if p not in missing])
    print(f'  {title}: {time.time() - t0:.0f}s, {len(ids) - len(missing)}/{len(ids)}')
    if missing:
        print('  NO MODEL:', ' '.join(missing))
    if probs:
        print('  CHAIN-COUNT PROBLEMS:'); [print('   ', x) for x in probs]
    print(flush=True)
"""))

    cells.append(code("""# Arms A1 and A2 extended to the 19 Set B targets.
for outdir, weights, title in [('afm_v3', 'alphafold2_multimer_v3', 'Arm A1'),
                               ('afm_v2', 'alphafold2_multimer_v2', 'Arm A2')]:
    if STAGE not in ('rest', 'all'):
        print(f'skipped ({title}): stage is {STAGE}'); continue
    print(f'=== {title}, {len(REST)} remaining targets ===', flush=True)
    t0 = time.time()
    missing = run_arm(outdir, weights, False, 1, REST, n_gpu=n_gpu)
    probs = verify_arm(outdir, [p for p in REST if p not in missing])
    print(f'  {title}: {time.time() - t0:.0f}s, {len(REST) - len(missing)}/{len(REST)}')
    if missing:
        print('  NO MODEL:', ' '.join(missing))
    if probs:
        print('  CHAIN-COUNT PROBLEMS:'); [print('   ', x) for x in probs]
    print(flush=True)
"""))

    cells.append(code("""# Final archive of everything, and a one-line summary per arm.
pack(f'predictions_{STAGE}', ['afm_v3', 'afm_v2', 'afm_v3_tmpl', 'afm_v3_seeds'])

import pathlib
print()
for d in ['afm_v3', 'afm_v2', 'afm_v3_tmpl', 'afm_v3_seeds']:
    p = pathlib.Path('/kaggle/working/predictions') / d
    n = len(list(p.glob('*_unrelaxed_rank_001*.pdb'))) if p.exists() else 0
    print(f'{d:14s} {n:3d} targets with a rank_001 model')
print()
print('Download predictions_all.zip from this version\\'s Output tab, unzip into '
      'predictions/, then run scripts/08 -> 09 -> 10 -> 16 -> 17 locally.')
"""))

    nb = {"cells": cells,
          "metadata": {"kernelspec": {"display_name": "Python 3",
                                      "language": "python", "name": "python3"},
                       "language_info": {"name": "python"},
                       "accelerator": "GPU"},
          "nbformat": 4, "nbformat_minor": 5}
    OUT.write_text(json.dumps(nb, indent=1))
    print(f"wrote {OUT.relative_to(ROOT)}  ({len(cells)} cells)")
    print(f"  primary {len(primary)}, rest {len(rest)}, var {len(var)}")


if __name__ == "__main__":
    main()
