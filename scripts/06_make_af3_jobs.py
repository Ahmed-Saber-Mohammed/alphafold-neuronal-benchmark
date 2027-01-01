#!/usr/bin/env python3
"""
06_make_af3_jobs.py

Write AlphaFold Server (AF3) job specification files from the frozen benchmark set.

Output: af3_jobs/af3_jobs_batch<N>.json   -- upload one batch at a time
        af3_jobs/MANIFEST.csv             -- job name -> pdb_id -> chain order

The AlphaFold Server accepts a JSON array of job objects. Chain order is the same
ascending-entity order used for the ColabFold FASTA files, so the two tools get
identical inputs.

NOTE: the server enforces a per-account daily job quota and a maximum token
count per job. Those limits are set by Google and change; check the current
limits in the server UI before uploading. Oversized jobs are listed in
af3_jobs/OVERSIZED.csv rather than silently dropped.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "af3_jobs"
OUT.mkdir(exist_ok=True)

BATCH_SIZE = 20          # jobs per uploaded file; adjust to the current quota
TOKEN_WARN = 5000        # warn above this many residues in one job
SEEDS = [1]              # fixed seed for the primary run


def main():
    bs = pd.read_csv(DATA / "benchmark_set.csv")
    sq = pd.read_csv(DATA / "sequences.csv")

    jobs, manifest, oversized = [], [], []
    for pid in bs.pdb_id:
        ents = sq[sq.pdb_id == pid].copy()
        ents["ent_num"] = ents.entity_id.astype(str).str.split("_").str[-1].astype(int)
        ents = ents.sort_values("ent_num")

        seqs = [{"proteinChain": {"sequence": r.sequence, "count": 1}}
                for r in ents.itertuples()]
        total = int(ents.length.sum())
        job = {"name": f"{pid}_af3", "modelSeeds": SEEDS, "sequences": seqs}

        manifest.append({
            "job_name": job["name"], "pdb_id": pid,
            "n_chains": len(seqs), "total_residues": total,
            "chain_order": ";".join(f"{r.ent_num}:{r.description}" for r in ents.itertuples()),
        })
        if total > TOKEN_WARN:
            oversized.append({"pdb_id": pid, "total_residues": total})
        jobs.append(job)

    for i in range(0, len(jobs), BATCH_SIZE):
        batch = jobs[i:i + BATCH_SIZE]
        p = OUT / f"af3_jobs_batch{i // BATCH_SIZE + 1}.json"
        p.write_text(json.dumps(batch, indent=2))
        print(f"{p.name}: {len(batch)} jobs")

    pd.DataFrame(manifest).to_csv(OUT / "MANIFEST.csv", index=False)
    if oversized:
        pd.DataFrame(oversized).to_csv(OUT / "OVERSIZED.csv", index=False)
        print(f"\n{len(oversized)} job(s) above {TOKEN_WARN} residues "
              f"-> af3_jobs/OVERSIZED.csv (check the server's current limit):")
        for o in oversized:
            print(f"  {o['pdb_id']}: {o['total_residues']} aa")
    print(f"\n-> {OUT}")


if __name__ == "__main__":
    main()
