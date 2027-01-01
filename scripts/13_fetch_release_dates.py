#!/usr/bin/env python3
"""
13_fetch_release_dates.py

Fetch the initial release date of every PDB entry, so the sequence database can be
filtered to each model's training window.

Output: data/pdbseq/entry_release_dates.csv   (pdb_id, release_date)

Paged through the RCSB Search API. This is the ground truth for "was this structure
available when the model was trained".
"""
import csv
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "pdbseq"
OUT.mkdir(parents=True, exist_ok=True)

URL = "https://search.rcsb.org/rcsbsearch/v2/query"
PAGE = 10000


def page(start, before):
    q = {
        "query": {"type": "terminal", "service": "text",
                  "parameters": {
                      "attribute": "rcsb_accession_info.initial_release_date",
                      "operator": "less_or_equal", "value": before}},
        "return_type": "entry",
        "request_options": {
            "paginate": {"start": start, "rows": PAGE},
            "results_verbosity": "compact",
            "sort": [{"sort_by": "rcsb_accession_info.initial_release_date",
                      "direction": "asc"}],
        },
    }
    for attempt in range(5):
        r = requests.post(URL, json=q, timeout=180)
        if r.status_code == 204:
            return [], 0
        if r.status_code == 200:
            j = r.json()
            return j.get("result_set", []), j.get("total_count", 0)
        time.sleep(2 * (attempt + 1))
    r.raise_for_status()


def collect(before):
    ids, start, total = [], 0, None
    while True:
        got, total = page(start, before)
        if not got:
            break
        ids.extend(got)
        print(f"  {len(ids)}/{total}", file=sys.stderr)
        start += PAGE
        if start >= total:
            break
        time.sleep(0.3)
    return ids, total


def main():
    # One pass at the later cutoff gives every entry we care about; the earlier
    # cutoff is then a subset, identified from the per-entry dates.
    LATE = "2021-09-30"
    print(f"collecting entries released on or before {LATE} ...", file=sys.stderr)
    ids, total = collect(LATE)
    ids = sorted(set(i.upper() for i in ids))
    print(f"got {len(ids)} unique entries (API reported {total})", file=sys.stderr)

    # now fetch the actual dates, so the 2018 subset can be derived
    GQL = """query($ids:[String!]!){ entries(entry_ids:$ids){
        rcsb_id rcsb_accession_info { initial_release_date } } }"""
    rows = []
    for i in range(0, len(ids), 500):
        chunk = ids[i:i + 500]
        for attempt in range(4):
            r = requests.post("https://data.rcsb.org/graphql",
                              json={"query": GQL, "variables": {"ids": chunk}}, timeout=180)
            if r.status_code == 200:
                break
            time.sleep(2 * (attempt + 1))
        r.raise_for_status()
        for e in r.json()["data"]["entries"]:
            if e:
                rows.append((e["rcsb_id"],
                             (e.get("rcsb_accession_info") or {}).get("initial_release_date", "")[:10]))
        if i % 5000 == 0:
            print(f"  dates {i}/{len(ids)}", file=sys.stderr)
        time.sleep(0.1)

    p = OUT / "entry_release_dates.csv"
    with open(p, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["pdb_id", "release_date"])
        w.writerows(sorted(rows))
    print(f"\nwrote {len(rows)} entries -> {p}")


if __name__ == "__main__":
    main()
