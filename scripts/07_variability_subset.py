#!/usr/bin/env python3
"""
07_variability_subset.py

Write the sampling-variability subset to data/variability_subset.csv. The rule is fixed in PREREGISTRATION.md §7:
sort Set A by PDB ID (lexicographic) and take every third entry. The rule is
mechanical so the choice cannot depend on the results.

It is WRITTEN, not just printed, so that scripts/08 and the Colab notebook read one
file instead of each re-deriving the rule. Three independent derivations of the same
subset agree only until the dataset changes.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
bs = pd.read_csv(ROOT / "data" / "benchmark_set.csv")
A = sorted(bs.loc[bs["set"] == "A_leakage_free", "pdb_id"])
subset = A[::3]
print("Set A, sorted:", " ".join(A))
print(f"\nVariability subset (every third, n={len(subset)}):")
print(" ".join(subset))
out = ROOT / "data" / "variability_subset.csv"
pd.DataFrame({"pdb_id": subset}).to_csv(out, index=False)
print(f"\nwrote {out.relative_to(ROOT)}  ({len(subset)} targets)")
print("\nbash loop for the protocol:")
print(f"for f in {' '.join(subset)}; do cp /content/fasta/$f.fasta /content/varfa/; done")
