#!/usr/bin/env python3
"""
14a_build_window_db.py

Build date-filtered, de-duplicated sequence databases of the PDB as it stood at each
model's training cutoff.

Designed to be disk-light: pdb_seqres is streamed straight from RCSB through gunzip
and filtered on the fly, so the full file is never written. Only protein chains from
entries inside the window are kept, and identical sequences are stored once with a
membership list.

Inputs : data/pdbseq/entry_release_dates.csv  (scripts/13)
Outputs: data/pdbseq/window_<cut>.fasta        unique sequences in that window
         data/pdbseq/window_<cut>_members.tsv  seq_id -> PDBID_CHAIN,...

Usage:
    .venv/bin/python scripts/14a_build_window_db.py
"""
import gzip
import hashlib
import io
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SEQ = ROOT / "data" / "pdbseq"
SEQ.mkdir(parents=True, exist_ok=True)

URL = "https://files.rcsb.org/pub/pdb/derived_data/pdb_seqres.txt.gz"
CUTOFFS = {"pre2018": "2018-04-30",   # AlphaFold-Multimer v2.2
           "pre2021": "2021-09-30"}   # AlphaFold-Multimer v2.3 and AlphaFold 3
MIN_LEN = 30


def stream_seqres():
    """Yield (pdb_id, chain, seq) for protein chains, streaming from RCSB."""
    p = subprocess.Popen(["curl", "-sL", "--fail", URL], stdout=subprocess.PIPE)
    with gzip.GzipFile(fileobj=p.stdout) as gz:
        text = io.TextIOWrapper(gz, encoding="utf-8", errors="replace")
        hid, is_prot, buf = None, False, []
        for line in text:
            if line.startswith(">"):
                if hid and is_prot and buf:
                    pid, _, ch = hid.partition("_")
                    yield pid.upper(), ch, "".join(buf)
                hid = line[1:].split()[0]
                is_prot = "mol:protein" in line
                buf = []
            else:
                buf.append(line.strip())
        if hid and is_prot and buf:
            pid, _, ch = hid.partition("_")
            yield pid.upper(), ch, "".join(buf)
    rc = p.wait()
    if rc != 0:
        raise RuntimeError(f"curl exited {rc} -- download incomplete, databases not written")


def main():
    dates = dict(pd.read_csv(SEQ / "entry_release_dates.csv").astype(str)
                 .itertuples(index=False, name=None))
    windows = {k: {p for p, d in dates.items() if d and d <= cut}
               for k, cut in CUTOFFS.items()}
    for k, s in windows.items():
        print(f"{k} (<= {CUTOFFS[k]}): {len(s)} entries")

    # seq hash -> (seq, {window: [members]})
    store = {}
    members = {k: defaultdict(list) for k in CUTOFFS}
    n_seen = n_kept = 0

    for pid, ch, seq in stream_seqres():
        n_seen += 1
        if n_seen % 200000 == 0:
            print(f"  streamed {n_seen} chains, kept {n_kept} unique", file=sys.stderr)
        if len(seq) < MIN_LEN:
            continue
        inw = [k for k, s in windows.items() if pid in s]
        if not inw:
            continue
        h = hashlib.sha1(seq.encode()).hexdigest()[:16]
        if h not in store:
            store[h] = seq
            n_kept += 1
        for k in inw:
            members[k][h].append(f"{pid}_{ch}")

    print(f"\nstreamed {n_seen} protein chains total; {n_kept} unique sequences retained")

    for k in CUTOFFS:
        fa = SEQ / f"window_{k}.fasta"
        with open(fa, "w") as fh:
            for h in members[k]:
                fh.write(f">{h}\n{store[h]}\n")
        tsv = SEQ / f"window_{k}_members.tsv"
        with open(tsv, "w") as fh:
            for h, ms in members[k].items():
                fh.write(f"{h}\t{','.join(ms)}\n")
        size = fa.stat().st_size / 1e6
        n_chains = sum(len(v) for v in members[k].values())
        print(f"{k}: {len(members[k])} unique sequences covering {n_chains} chains "
              f"-> {fa.name} ({size:.0f} MB)")


if __name__ == "__main__":
    main()
