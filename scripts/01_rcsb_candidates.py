#!/usr/bin/env python3
"""
01_rcsb_candidates.py

Query the RCSB PDB Search + Data APIs for experimentally determined structures of
extracellular neuronal recognition complexes (axon guidance + synaptic adhesion).

Produces: data/rcsb_candidates_raw.csv  (one row per PDB entry)

No numbers in this file are hand-entered: everything comes from the RCSB API.

Usage:
    .venv/bin/python scripts/01_rcsb_candidates.py
"""
import json
import time
import sys
import csv
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data"
OUT.mkdir(exist_ok=True)

SEARCH_URL = "https://search.rcsb.org/rcsbsearch/v2/query"
GRAPHQL_URL = "https://data.rcsb.org/graphql"

# ---------------------------------------------------------------------------
# Search terms. Grouped so we can tag each hit with a family.
# These are *search* terms only; family assignment is re-checked later against
# the entity names returned by the Data API.
# ---------------------------------------------------------------------------
FAMILIES = {
    "netrin-DCC/neogenin/UNC5": ["netrin", "DCC netrin receptor", "neogenin", "UNC5"],
    "Slit-Robo":                ["slit roundabout", "roundabout homolog", "Slit homolog"],
    "semaphorin-plexin":        ["semaphorin", "plexin"],
    "ephrin-Eph":               ["ephrin", "ephrin type-A receptor", "ephrin type-B receptor"],
    "neurexin-partner":         ["neurexin", "neuroligin", "LRRTM", "cerebellin", "calsyntenin"],
    "teneurin-latrophilin":     ["teneurin", "latrophilin", "adhesion G protein-coupled receptor L"],
    "LAR-RPTP-partner":         ["receptor-type tyrosine-protein phosphatase delta",
                                 "receptor-type tyrosine-protein phosphatase sigma",
                                 "SALM", "LRFN", "IL1RAPL", "Slitrk"],
    "contactin/IgSF":           ["contactin", "Dscam", "sidekick", "neurofascin",
                                 "L1 cell adhesion molecule", "NrCAM"],
    "GluD-partner":             ["glutamate receptor delta", "GluD2"],
    "Nogo/RTN4-receptor":       ["reticulon-4 receptor", "Nogo receptor", "LINGO"],
}

# Release-date floor used only to keep the raw pull manageable.
# The real leakage cutoff is applied downstream in 02_build_dataset.py.
RELEASE_FROM = "2015-01-01"


def search_term(term):
    """Full-text search for one term, restricted to protein entries with >=2 distinct
    polymer entities and an experimental structure."""
    query = {
        "query": {
            "type": "group",
            "logical_operator": "and",
            "nodes": [
                {"type": "terminal", "service": "full_text",
                 "parameters": {"value": f'"{term}"'}},
                {"type": "terminal", "service": "text",
                 "parameters": {
                     "attribute": "rcsb_entry_info.polymer_entity_count_protein",
                     "operator": "greater_or_equal", "value": 2}},
                {"type": "terminal", "service": "text",
                 "parameters": {
                     "attribute": "rcsb_accession_info.initial_release_date",
                     "operator": "greater", "value": RELEASE_FROM}},
            ],
        },
        "return_type": "entry",
        "request_options": {"paginate": {"start": 0, "rows": 500},
                            "results_verbosity": "compact"},
    }
    r = requests.post(SEARCH_URL, json=query, timeout=60)
    if r.status_code == 204:
        return []
    r.raise_for_status()
    return r.json().get("result_set", [])


GQL = """
query($ids:[String!]!){
  entries(entry_ids:$ids){
    rcsb_id
    struct { title }
    rcsb_accession_info { initial_release_date }
    exptl { method }
    rcsb_entry_info {
      resolution_combined
      polymer_entity_count_protein
      deposited_polymer_entity_instance_count
      selected_polymer_entity_types
      nonpolymer_entity_count
      branched_entity_count
    }
    polymer_entities {
      rcsb_id
      entity_poly { rcsb_sample_sequence_length pdbx_strand_id }
      rcsb_polymer_entity { pdbx_description }
      rcsb_entity_source_organism { ncbi_scientific_name }
      uniprots { rcsb_id }
    }
    nonpolymer_entities { nonpolymer_comp { chem_comp { id name } } }
    branched_entities { pdbx_entity_branch { type } rcsb_branched_entity { pdbx_description } }
  }
}
"""


def fetch_entries(ids):
    out = []
    for i in range(0, len(ids), 40):
        chunk = ids[i:i + 40]
        r = requests.post(GRAPHQL_URL, json={"query": GQL, "variables": {"ids": chunk}},
                          timeout=120)
        r.raise_for_status()
        payload = r.json()
        if "errors" in payload:
            print("GraphQL errors:", payload["errors"][:2], file=sys.stderr)
        out.extend([e for e in payload["data"]["entries"] if e])
        time.sleep(0.3)
        print(f"  fetched {min(i+40, len(ids))}/{len(ids)}", file=sys.stderr)
    return out


def main():
    hits = {}          # pdb_id -> set of families
    for fam, terms in FAMILIES.items():
        for t in terms:
            ids = search_term(t)
            for pid in ids:
                hits.setdefault(pid.upper(), set()).add(fam)
            print(f"[{fam}] '{t}': {len(ids)} entries", file=sys.stderr)
            time.sleep(0.25)

    ids = sorted(hits)
    print(f"\nTotal unique entries: {len(ids)}", file=sys.stderr)
    entries = fetch_entries(ids)

    rows = []
    for e in entries:
        pid = e["rcsb_id"]
        info = e.get("rcsb_entry_info") or {}
        res = info.get("resolution_combined") or []
        pes = e.get("polymer_entities") or []
        descs, orgs, unis, lens, chains = [], [], [], [], []
        for pe in pes:
            d = (pe.get("rcsb_polymer_entity") or {}).get("pdbx_description") or ""
            descs.append(d)
            for o in (pe.get("rcsb_entity_source_organism") or []):
                if o.get("ncbi_scientific_name"):
                    orgs.append(o["ncbi_scientific_name"])
            for u in (pe.get("uniprots") or []):
                if u and u.get("rcsb_id"):
                    unis.append(u["rcsb_id"])
            ep = pe.get("entity_poly") or {}
            if ep.get("rcsb_sample_sequence_length"):
                lens.append(str(ep["rcsb_sample_sequence_length"]))
            if ep.get("pdbx_strand_id"):
                chains.append(ep["pdbx_strand_id"])
        glyc = [(b.get("rcsb_branched_entity") or {}).get("pdbx_description") or ""
                for b in (e.get("branched_entities") or [])]
        hetero = [((n.get("nonpolymer_comp") or {}).get("chem_comp") or {}).get("id") or ""
                  for n in (e.get("nonpolymer_entities") or [])]

        rows.append({
            "pdb_id": pid,
            "families_searched": ";".join(sorted(hits.get(pid, []))),
            "title": (e.get("struct") or {}).get("title", ""),
            "release_date": (e.get("rcsb_accession_info") or {}).get("initial_release_date", "")[:10],
            "method": ";".join(sorted({m["method"] for m in (e.get("exptl") or []) if m.get("method")})),
            "resolution_A": res[0] if res else "",
            "n_protein_entities": info.get("polymer_entity_count_protein", ""),
            "n_polymer_instances": info.get("deposited_polymer_entity_instance_count", ""),
            "entity_descriptions": " | ".join(descs),
            "chain_ids": " | ".join(chains),
            "entity_lengths": ";".join(lens),
            "organisms": ";".join(sorted(set(orgs))),
            "uniprot_ids": ";".join(sorted(set(unis))),
            "n_branched_glycan_entities": info.get("branched_entity_count", 0),
            "glycan_descriptions": ";".join(sorted({g for g in glyc if g})),
            "n_nonpolymer_entities": info.get("nonpolymer_entity_count", 0),
            "nonpolymer_ids": ";".join(sorted({h for h in hetero if h})),
        })

    rows.sort(key=lambda r: (r["release_date"], r["pdb_id"]), reverse=True)
    out = OUT / "rcsb_candidates_raw.csv"
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nWrote {len(rows)} rows -> {out}")


if __name__ == "__main__":
    main()
