#!/usr/bin/env python3
"""
03_finalize_set.py

Turn the shortlist into the final, frozen benchmark set and write the exact FASTA
files to submit to ColabFold / AlphaFold Server.

Inputs : data/dataset_shortlist.csv
Outputs: data/benchmark_set.csv      -- the frozen set, one row per complex
         fasta/<PDBID>.fasta         -- one FASTA per complex, chains in fixed order
         data/sequences.csv          -- entity -> sequence provenance table

SET DEFINITION (frozen before any prediction is run)
----------------------------------------------------
Set A  "leakage-free"  : every shortlist entry released AFTER 2021-09-30.
                          Primary analysis uses verdict == include (<= 4.0 A);
                          verdict == reserve (4.0-5.5 A) is a secondary tier.
Set B  "training-overlap": pre-cutoff entries, used only as the overlap-control arm.
                          Selection rule, applied mechanically, no hand-picking:
                            - verdict == include (<= 4.0 A)
                            - total modelled length <= MAX_TOTAL_LEN (compute budget)
                            - at most MAX_PER_FAMILY (2) distinct cognate pairs per
                              receptor family, highest resolution first.

CONSTRUCT POLICY
----------------
We model the *deposited construct* (the SEQRES of each polymer entity), not the
full-length UniProt sequence. Rationale: the reference structure only contains
that construct, so modelling anything longer introduces residues with no
experimental counterpart and makes global RMSD uninterpretable. Consequence:
these results describe accuracy for ectodomain-fragment inputs, which is how a
structural biologist would actually run the tool. This is stated as a limitation.
"""
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FASTA = ROOT / "fasta"
FASTA.mkdir(exist_ok=True)

MAX_TOTAL_LEN = 1500
MAX_PER_FAMILY = 2
TRAINING_CUTOFF = "2021-09-30"

# Receptor-family assignment for Set B de-duplication. First pattern that matches
# any entity description wins. Order matters.
FAMILY_PATTERNS = [
    ("netrin-DCC/neogenin/UNC5", r"netrin|neogenin|unc5|\bdcc\b|draxin"),
    ("semaphorin-plexin",        r"semaphorin|plexin|mip07328p"),
    ("ephrin-Eph",               r"ephrin"),
    ("Slit/NELL-Robo",           r"roundabout|slit homolog|nell"),
    ("RGM-BMP/neogenin",         r"repulsive guidance|rgm domain|bone morphogenetic|growth/differentiation factor"),
    ("teneurin-latrophilin",     r"teneurin|latrophilin|adhesion g protein-coupled receptor l"),
    ("FLRT-latrophilin/UNC5",    r"flrt|fibronectin leucine rich|leucine-rich repeat transmembrane protein flrt"),
    ("neurexin-partner",         r"neurexin|neuroligin|lrrtm|leucine-rich repeat transmembrane neuronal|neurexophilin|mdga|mam domain-containing glycosylphosphatidylinositol"),
    ("LAR-RPTP-partner",         r"phosphatase delta|phosphatase sigma|phosphatase gamma|il1rapl|interleukin-1 receptor accessory|slitrk|slit and ntrk|leucine rich repeat and fibronectin|leucine-rich repeat and fibronectin"),
    ("contactin/IgSF",           r"contactin|neurofascin|amyloid-beta a4|n-app"),
    ("cadherin/protocadherin",   r"protocadherin|cadherin-23|lhfpl tetraspan"),
    ("GluK-Neto",                r"neuropilin and tolloid-like|glutamate receptor ionotropic"),
    ("neuropilin-VEGF",          r"neuropilin|vascular endothelial growth factor"),
    ("glypican-UNC5",            r"glypican"),
    ("laminin-netrin",           r"laminin"),
]


def assign_family(desc):
    t = desc.lower()
    for fam, pat in FAMILY_PATTERNS:
        if re.search(pat, t):
            return fam
    return "other"


GQL = """
query($ids:[String!]!){
  entries(entry_ids:$ids){
    rcsb_id
    polymer_entities {
      rcsb_id
      entity_poly { pdbx_seq_one_letter_code_can rcsb_sample_sequence_length pdbx_strand_id type }
      rcsb_polymer_entity { pdbx_description }
      rcsb_entity_source_organism { ncbi_scientific_name }
      uniprots { rcsb_id }
    }
  }
}
"""


def fetch_sequences(ids):
    out = {}
    for i in range(0, len(ids), 25):
        chunk = ids[i:i + 25]
        r = requests.post("https://data.rcsb.org/graphql",
                          json={"query": GQL, "variables": {"ids": chunk}}, timeout=120)
        r.raise_for_status()
        for e in r.json()["data"]["entries"]:
            if e:
                out[e["rcsb_id"]] = e["polymer_entities"] or []
        time.sleep(0.3)
    return out


def main():
    d = pd.read_csv(DATA / "dataset_shortlist.csv")
    d["release_date"] = pd.to_datetime(d["release_date"])
    d["total_len"] = d.entity_lengths.fillna("").apply(
        lambda s: sum(int(x) for x in str(s).split(";") if str(x).strip().isdigit()))
    d["family"] = d.entity_descriptions.fillna("").map(assign_family)

    # ---------------- Set A ----------------
    A = d[d.post_training_cutoff].copy()
    A["set"] = "A_leakage_free"
    A["tier"] = A.verdict.map({"include": "primary", "reserve": "secondary_lowres"})

    # ---------------- Set B ----------------
    B = d[(~d.post_training_cutoff) & (d.verdict == "include") &
          (d.total_len <= MAX_TOTAL_LEN)].copy()
    B = B.sort_values(["resolution_A", "release_date"], ascending=[True, False])
    # keep up to MAX_PER_FAMILY distinct cognate pairs per family (already
    # de-duplicated by UniProt set upstream), best resolution first
    B = B.groupby("family", group_keys=False).head(MAX_PER_FAMILY)
    B["set"] = "B_training_overlap"
    B["tier"] = "control"

    S = pd.concat([A, B], ignore_index=True)

    # ---- per-model leakage status (see PREREGISTRATION.md section 3) ----
    CUTOFFS = {"afm_v2_2": "2018-04-30", "afm_v2_3": "2021-09-30", "af3": "2021-09-30"}
    for model, cut in CUTOFFS.items():
        S[f"leakfree_{model}"] = S.release_date > pd.Timestamp(cut)
    S = S.sort_values(["set", "tier", "resolution_A"])

    cols = ["pdb_id", "set", "tier", "family", "release_date", "post_training_cutoff",
            "leakfree_afm_v2_2", "leakfree_afm_v2_3", "leakfree_af3",
            "method", "resolution_A", "n_protein_entities", "total_len",
            "entity_lengths", "chain_ids", "organisms", "uniprot_ids",
            "n_branched_glycan_entities", "glycan_descriptions", "nonpolymer_ids",
            "entity_descriptions", "title"]
    cols = [c for c in cols if c in S.columns]
    S[cols].to_csv(DATA / "benchmark_set.csv", index=False)

    # ---------------- sequences + FASTA ----------------
    seqs = fetch_sequences(sorted(S.pdb_id))
    rows = []
    for pid in sorted(S.pdb_id):
        ents = seqs.get(pid, [])
        lines = []
        for pe in ents:
            ep = pe.get("entity_poly") or {}
            if (ep.get("type") or "").find("polypeptide") < 0:
                continue
            seq = (ep.get("pdbx_seq_one_letter_code_can") or "").replace("\n", "").strip()
            if not seq:
                continue
            desc = (pe.get("rcsb_polymer_entity") or {}).get("pdbx_description") or ""
            strand = ep.get("pdbx_strand_id") or ""
            uni = ";".join(sorted({u["rcsb_id"] for u in (pe.get("uniprots") or []) if u}))
            org = ";".join(sorted({o["ncbi_scientific_name"]
                                   for o in (pe.get("rcsb_entity_source_organism") or [])
                                   if o.get("ncbi_scientific_name")}))
            eid = pe["rcsb_id"]
            lines.append((eid, strand, desc, uni, org, seq))

        # Deterministic chain order: by entity id, so every tool gets the same order.
        lines.sort(key=lambda x: x[0])
        # ColabFold multimer format: ONE record per complex, chains joined by ':'.
        # A multi-record FASTA does NOT mean "a complex" to colabfold_batch -- it
        # logs "ignoring all but the first sequence" and silently predicts a
        # MONOMER of chain 1. That failure is invisible in the output filenames,
        # which still say "multimer_v3", so it must be prevented here and asserted
        # against the expected length downstream.
        chains = [l[1] for l in lines]
        seqs = [l[5] for l in lines]
        joined = ":".join(seqs)
        hdr = (f">{pid}|chains={','.join(chains)}"
               f"|n_chains={len(seqs)}|lengths={'+'.join(str(len(q)) for q in seqs)}"
               f"|total={sum(len(q) for q in seqs)}aa")
        with open(FASTA / f"{pid}.fasta", "w") as fh:
            fh.write(hdr + "\n")
            for i in range(0, len(joined), 60):
                fh.write(joined[i:i + 60] + "\n")
        for eid, strand, desc, uni, org, seq in lines:
            rows.append({"pdb_id": pid, "entity_id": eid, "strand_ids": strand,
                         "description": desc, "uniprot": uni, "organism": org,
                         "length": len(seq), "sequence": seq})

    pd.DataFrame(rows).to_csv(DATA / "sequences.csv", index=False)

    print(f"FINAL BENCHMARK SET: {len(S)} complexes")
    print(S.groupby(["set", "tier"]).size().to_string())
    print(f"\nmedian total modelled length: {S.total_len.median():.0f} aa "
          f"(min {S.total_len.min()}, max {S.total_len.max()})")
    print(f"\nFASTA  -> {FASTA}")
    print(f"table  -> {DATA/'benchmark_set.csv'}")


if __name__ == "__main__":
    main()
