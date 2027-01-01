#!/usr/bin/env python3
"""
04_download_structures.py

Download reference structures for the frozen benchmark set.

For each PDB ID we fetch:
  data/pdb/<ID>.cif            asymmetric unit  (mmCIF)
  data/pdb/<ID>-assembly1.cif  first biological assembly (mmCIF)

The biological assembly is the reference used for scoring, because that is what
AlphaFold-Multimer / AlphaFold 3 are asked to predict.
"""
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
PDBDIR = ROOT / "data" / "pdb"
PDBDIR.mkdir(parents=True, exist_ok=True)

BASE = "https://files.rcsb.org/download"


def get(url, dest):
    if dest.exists() and dest.stat().st_size > 0:
        return "cached"
    r = requests.get(url, timeout=120)
    if r.status_code != 200:
        return f"HTTP {r.status_code}"
    dest.write_bytes(r.content)
    return f"{len(r.content)//1024} KiB"


def main():
    ids = pd.read_csv(ROOT / "data" / "benchmark_set.csv")["pdb_id"].tolist()
    for pid in ids:
        a = get(f"{BASE}/{pid}.cif", PDBDIR / f"{pid}.cif")
        b = get(f"{BASE}/{pid}-assembly1.cif", PDBDIR / f"{pid}-assembly1.cif")
        print(f"{pid}: AU={a}  assembly1={b}")
        time.sleep(0.2)
    print(f"\n-> {PDBDIR}")


if __name__ == "__main__":
    main()
