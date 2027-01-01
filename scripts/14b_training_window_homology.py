#!/usr/bin/env python3
"""
14b_training_window_homology.py

Measure how much homologous information about each benchmark complex was already in
the PDB when each model was trained.

This answers the reviewer objection that release-date partitioning proves only that
a given structure was absent from training, not that its fold was unseen. Two
quantities per target, per training window:

  1. max per-chain sequence identity to any chain in the window
     -> "had this protein been seen?"
  2. whether a SINGLE entry in the window contains homologues of ALL partners
     -> "had this COMPLEX been seen?"   (the stronger leakage proxy)

The query entry itself is always excluded from its own evidence.

Inputs : data/pdbseq/window_*.fasta, window_*_members.tsv  (scripts/14a)
         data/sequences.csv, data/benchmark_set.csv
Outputs: data/training_window_homology.csv   one row per target x window
         data/training_window_hits.csv       every hit, expanded to PDB entries

Usage:
    .venv/bin/python scripts/14b_training_window_homology.py
"""
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SEQ = DATA / "pdbseq"
WORK = SEQ / "work"
WORK.mkdir(parents=True, exist_ok=True)

MMSEQS = shutil.which("mmseqs") or "/opt/homebrew/bin/mmseqs"
WINDOWS = {"pre2018": "2018-04-30", "pre2021": "2021-09-30"}

# Stringency at which a hit counts as a "homologue". Raw maximum identity is also
# reported so a reader can apply a different threshold.
HOMOLOG_PIDENT = 0.30
HOMOLOG_QCOV = 0.50


def load_members(win):
    m = {}
    with open(SEQ / f"window_{win}_members.tsv") as fh:
        for line in fh:
            h, ms = line.rstrip("\n").split("\t")
            m[h] = ms.split(",")
    return m


def search(query_fa, target_fa, out_tsv):
    if out_tsv.exists():
        print(f"  reusing {out_tsv.name}")
        return
    tmp = Path(tempfile.mkdtemp(dir=WORK))
    cmd = [MMSEQS, "easy-search", str(query_fa), str(target_fa), str(out_tsv), str(tmp),
           "-s", "7.5", "--max-seqs", "5000", "-e", "1e-3", "--threads", "4",
           "--format-output", "query,target,fident,alnlen,qlen,tlen,qcov,tcov,evalue,bits"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    shutil.rmtree(tmp, ignore_errors=True)
    if p.returncode != 0:
        print(p.stdout[-2500:], file=sys.stderr)
        print(p.stderr[-2500:], file=sys.stderr)
        raise RuntimeError("mmseqs easy-search failed")


def main():
    sq = pd.read_csv(DATA / "sequences.csv")
    sq["ent"] = sq.entity_id.astype(str).str.split("_").str[-1]
    qfa = WORK / "benchmark_queries.fasta"
    with open(qfa, "w") as fh:
        for r in sq.itertuples():
            fh.write(f">{r.pdb_id}|{r.ent}\n{r.sequence}\n")
    print(f"{len(sq)} query chains from {sq.pdb_id.nunique()} complexes")

    rows, allhits = [], []
    for win, cut in WINDOWS.items():
        print(f"\n--- window {win} (<= {cut}) ---")
        tsv = WORK / f"hits_{win}.tsv"
        search(qfa, SEQ / f"window_{win}.fasta", tsv)
        H = pd.read_csv(tsv, sep="\t", header=None,
                        names=["query", "target", "fident", "alnlen", "qlen",
                               "tlen", "qcov", "tcov", "evalue", "bits"])
        members = load_members(win)
        H["q_pdb"] = H["query"].str.split("|").str[0]
        H["q_ent"] = H["query"].str.split("|").str[1]
        print(f"  {len(H)} raw hits against unique sequences")

        # expand each hit sequence to the PDB entries that contain it,
        # dropping the query's own entry
        exp = []
        for r in H.itertuples():
            for m in members.get(r.target, []):
                tp = m.split("_")[0]
                if tp == r.q_pdb:
                    continue          # a target is never its own evidence
                exp.append((r.q_pdb, r.q_ent, tp, m, r.fident, r.qcov, r.evalue))
        E = pd.DataFrame(exp, columns=["q_pdb", "q_ent", "t_pdb", "t_chain",
                                       "fident", "qcov", "evalue"])
        E["window"] = win
        allhits.append(E)
        print(f"  {len(E)} hits after expansion to entries and self-exclusion "
              f"({E.t_pdb.nunique()} distinct entries)")

        strong = E[(E.fident >= HOMOLOG_PIDENT) & (E.qcov >= HOMOLOG_QCOV)]

        for pid in sorted(sq.pdb_id.unique()):
            ents = sorted(sq[sq.pdb_id == pid].ent.unique())
            g = E[E.q_pdb == pid]
            per_max, per_best = {}, {}
            for e in ents:
                ge = g[g.q_ent == e]
                if len(ge):
                    i = ge.fident.idxmax()
                    per_max[e] = float(ge.loc[i, "fident"])
                    per_best[e] = f"{ge.loc[i,'t_chain']}({ge.loc[i,'qcov']:.2f}cov)"
                else:
                    per_max[e], per_best[e] = 0.0, "none"

            se = strong[strong.q_pdb == pid]
            by_entry = defaultdict(set)
            for r in se.itertuples():
                by_entry[r.t_pdb].add(r.q_ent)
            full = sorted(p for p, es in by_entry.items() if len(es) == len(ents))

            rows.append({
                "pdb_id": pid, "window": win, "cutoff_date": cut,
                "n_entities": len(ents),
                "max_ident_any_chain": round(max(per_max.values()), 4),
                "min_over_entities_max_ident": round(min(per_max.values()), 4),
                "max_ident_per_entity": ";".join(f"{e}:{per_max[e]:.3f}" for e in ents),
                "best_hit_per_entity": ";".join(f"{e}:{per_best[e]}" for e in ents),
                "homologous_complex_in_window": int(bool(full)),
                "n_entries_with_all_partners": len(full),
                "example_homologous_complexes": ";".join(full[:5]),
            })

    R = pd.DataFrame(rows)
    bs = pd.read_csv(DATA / "benchmark_set.csv")
    R = R.merge(bs[["pdb_id", "set", "tier", "family", "release_date"]],
                on="pdb_id", how="left").sort_values(["window", "set", "tier", "pdb_id"])
    R.to_csv(DATA / "training_window_homology.csv", index=False)
    pd.concat(allhits).to_csv(DATA / "training_window_hits.csv.gz",
                              index=False, compression="gzip")

    print("\n================ SUMMARY ================")
    for win, cut in WINDOWS.items():
        s = R[R.window == win]
        print(f"\nwindow {win} (<= {cut})")
        for setname in ["A_leakage_free", "B_training_overlap"]:
            t = s[s["set"] == setname]
            if not len(t):
                continue
            k = int(t.homologous_complex_in_window.sum())
            print(f"  {setname} (n={len(t)}): homologous COMPLEX already present in "
                  f"{k}/{len(t)} targets")
            print(f"     median max per-chain identity      : {t.max_ident_any_chain.median():.3f}")
            print(f"     median identity of least-known chain: {t.min_over_entities_max_ident.median():.3f}")
    print(f"\n-> {DATA/'training_window_homology.csv'}")


if __name__ == "__main__":
    main()
