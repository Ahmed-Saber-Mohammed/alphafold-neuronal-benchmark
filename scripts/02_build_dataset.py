#!/usr/bin/env python3
"""
02_build_dataset.py

Apply the pre-registered inclusion / exclusion criteria to the RCSB candidate pull
and emit the benchmark shortlist.

Inputs : data/rcsb_candidates_all.csv  (from 01 + 01b)
Outputs: data/dataset_shortlist.csv        -- entries passing all filters
         data/dataset_exclusion_log.csv    -- every candidate + the reason it was dropped

INCLUSION / EXCLUSION CRITERIA  (pre-registered -- do not change after seeing results)
--------------------------------------------------------------------------------------
I1  Experimental structure in the PDB, X-ray or cryo-EM.
I2  >= 2 distinct protein polymer entities.
I3  At least one entity is a neuronal cell-surface recognition receptor OR its
    cognate extracellular ligand (keyword list TARGET_KW, checked against the
    RCSB entity description).
I4  The complex contains >= 2 entities drawn from the target class, OR one target
    entity plus one non-immunoglobulin physiological partner.
I5  Resolution <= RES_MAX (4.0 A). Entries 4.0-5.5 A are retained in a separate
    'low_resolution_reserve' tier and are NOT used for the primary DockQ analysis.
E1  Any entity matching CRYSTALLISATION_AID_KW (Fab, nanobody, VHH, megabody,
    DARPin, maltose-binding protein, lysozyme fusion, ...) -> excluded. Antibody
    complexes are a different, already-benchmarked problem.
E2  Any entity matching PATHOGEN_KW (viral glycoprotein, bacterial toxin/adhesin)
    -> excluded. These are receptor-hijacking, not endogenous recognition.
E3  Intracellular-domain-only complexes (SAM/SH3/kinase/phosphatase catalytic)
    -> excluded; the paper is about ectodomain recognition.
E4  Redundancy: for each unique set of UniProt accessions, keep only the single
    best entry (highest resolution; ties broken by most recent release).
I6  Every protein entity >= MIN_ENTITY_LEN (80 aa). This removes peptide-in-groove
    complexes (short motif bound in a receptor pocket), which are a distinct and
    separately benchmarked problem, and keeps the set to folded-domain/folded-domain
    recognition.
I7  Source organism must be a metazoan with a nervous system. Bacterial, algal and
    plant homologues of these folds are excluded even when annotated with a
    target-class name.
--------------------------------------------------------------------------------------
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

RES_MAX = 4.0
RES_RESERVE_MAX = 5.5
MIN_ENTITY_LEN = 80

# Non-metazoan genera / species that carry target-class fold names but have no
# nervous system. Checked against the RCSB source-organism annotation.
NON_METAZOAN_KW = [
    "bacillus", "escherichia", "chlamydomonas", "arabidopsis", "saccharomyces",
    "streptococcus", "staphylococcus", "fusobacterium", "leiurus",
    "synthetic construct",
]

# Training-data cutoff shared by AlphaFold-Multimer v2.3 and AlphaFold 3.
# VERIFY against each tool's own documentation before the paper is written.
TRAINING_CUTOFF = "2021-09-30"

TARGET_KW = [
    # --- classic axon guidance ---
    "netrin", "neogenin", "unc5", "dcc", "draxin",
    "robo", "roundabout", "slit homolog", "slit protein",
    "semaphorin", "plexin", "neuropilin",
    "ephrin", "ephrin type-a receptor", "ephrin type-b receptor",
    "repulsive guidance molecule", "rgm domain",
    "flrt", "leucine-rich repeat transmembrane",
    "reticulon-4 receptor",
    # --- synaptic / neuronal adhesion ---
    "neurexin", "neuroligin", "lrrtm", "cerebellin",
    "glutamate receptor ionotropic, delta", "glutamate receptor delta",
    "teneurin", "latrophilin", "adgrl",
    "contactin", "neurofascin", "nrcam",
    "receptor-type tyrosine-protein phosphatase delta",
    "receptor-type tyrosine-protein phosphatase sigma",
    "il1rapl", "slitrk", "mdga",
    "leucine rich repeat and fibronectin type iii",
    "neuropilin and tolloid-like",
    "protocadherin", "cadherin-23",
    "calsyntenin", "glypican",
    "lhfpl tetraspan",
]

CRYSTALLISATION_AID_KW = [
    "fab", "nanobody", "vhh", "megabody", "macrobody", "darpin", "affibody",
    "monobody", "heavy chain", "light chain", "immunoglobulin heavy",
    "immunoglobulin light", "mab", "antibody", "scfv", "single-chain variable",
    "maltose-binding", "lysozyme", "thermostabilised apocytochrome",
    "designed ankyrin", "legobody", "sybody", "constrained b-hairpin",
    "uteroglobin",            # scaffold used to present grafted peptides
]

PATHOGEN_KW = [
    "envelopment polyprotein", "structural polyprotein", "capsid",
    "e1 glycoprotein", "e2 glycoprotein", "spike glycoprotein", "glycoprotein,",
    "tetanus toxin", "botulinum", "surface protein r28", "cbpf",
    "hemagglutinin", "measles", "nipah", "hendra",
    "attachment glycoprotein", "envelope glycoprotein", "envelope protein",
    "semaphorin-like protein",          # poxvirus semaphorin mimic
    "ul131", "ul130", "ul128",
]

# I8: any viral source organism disqualifies the entry (receptor hijacking, not
# endogenous recognition).
VIRAL_ORGANISM_KW = [
    "virus", "viridae", "henipavirus", "mammarenavirus", "herpesvirus",
    "betaherpesvirus", "gammaherpesvirus", "phage",
]

INTRACELLULAR_KW = [
    "sam and sh3 domain", "sh3 domain-containing", "liprin",
    "growth factor receptor-bound protein", "protein themis",
    "tir domain-containing",
    "o-mannosyl-transferase",   # biosynthetic enzyme complex, not recognition
    "aldolase",
    "rho-related gtp-binding", "rho guanine nucleotide exchange",
    "pdz domain-containing", "focal adhesion kinase",
    "guanylate kinase", "peripheral plasma membrane protein cask",
    "t-lymphoma invasion", "sterile alpha motif domain-containing",
    "gtp-binding protein",
]


def any_kw(text, kws):
    t = text.lower()
    return [k for k in kws if k in t]


def main():
    src = DATA / "rcsb_candidates_all.csv"
    if not src.exists():
        sys.exit(f"missing {src} -- run 01_rcsb_candidates.py and 01b first")
    d = pd.read_csv(src)
    d["release_date"] = pd.to_datetime(d["release_date"])
    d["entity_descriptions"] = d["entity_descriptions"].fillna("")
    d["resolution_A"] = pd.to_numeric(d["resolution_A"], errors="coerce")

    log = []
    for _, r in d.iterrows():
        ents = [e.strip() for e in r["entity_descriptions"].split("|") if e.strip()]
        joined = " | ".join(ents)
        rec = {"pdb_id": r["pdb_id"], "release_date": r["release_date"].date(),
               "resolution_A": r["resolution_A"], "method": r["method"],
               "entity_descriptions": joined, "verdict": "", "reason": ""}

        tgt = any_kw(joined, TARGET_KW)
        aid = any_kw(joined, CRYSTALLISATION_AID_KW)
        pat = any_kw(joined, PATHOGEN_KW)
        inr = any_kw(joined, INTRACELLULAR_KW)
        viral_org = any_kw(str(r.get("organisms", "") or ""), VIRAL_ORGANISM_KW)

        n_target_entities = sum(1 for e in ents if any_kw(e, TARGET_KW))

        lens = [int(x) for x in str(r.get("entity_lengths", "")).split(";")
                if str(x).strip().isdigit()]
        min_len = min(lens) if lens else None
        orgs = str(r.get("organisms", "") or "")
        non_metazoan = any_kw(orgs, NON_METAZOAN_KW)
        # "synthetic construct" alone is fine if a real metazoan is also listed
        if non_metazoan == ["synthetic construct"] and len(set(orgs.split(";"))) > 1:
            non_metazoan = []

        if not tgt:
            rec.update(verdict="exclude", reason="I3: no target-class entity")
        elif aid:
            rec.update(verdict="exclude", reason=f"E1: crystallisation aid / antibody ({aid[0]})")
        elif pat:
            rec.update(verdict="exclude", reason=f"E2: pathogen protein ({pat[0]})")
        elif viral_org:
            rec.update(verdict="exclude", reason=f"I8: viral source organism ({viral_org[0]})")
        elif inr:
            rec.update(verdict="exclude", reason=f"E3: intracellular / enzyme partner ({inr[0]})")
        elif len(ents) < 2:
            rec.update(verdict="exclude", reason="I2: fewer than 2 protein entities")
        elif n_target_entities < 1:
            rec.update(verdict="exclude", reason="I4: no target entity after parsing")
        elif non_metazoan:
            rec.update(verdict="exclude", reason=f"I7: non-metazoan source ({non_metazoan[0]})")
        elif min_len is None:
            rec.update(verdict="exclude", reason="I6: no entity lengths reported")
        elif min_len < MIN_ENTITY_LEN:
            rec.update(verdict="exclude",
                       reason=f"I6: shortest entity {min_len} aa < {MIN_ENTITY_LEN} (peptide-in-groove)")
        elif pd.isna(r["resolution_A"]):
            rec.update(verdict="exclude", reason="I5: no reported resolution")
        elif r["resolution_A"] > RES_RESERVE_MAX:
            rec.update(verdict="exclude", reason=f"I5: resolution {r['resolution_A']} > {RES_RESERVE_MAX} A")
        elif r["resolution_A"] > RES_MAX:
            rec.update(verdict="reserve", reason=f"I5: {r['resolution_A']} A -> low-resolution reserve tier")
        else:
            rec.update(verdict="include", reason="passes I1-I5")

        rec["n_target_entities"] = n_target_entities
        rec["target_kw_hits"] = ";".join(sorted(set(tgt)))
        rec["uniprot_ids"] = r.get("uniprot_ids", "")
        rec["organisms"] = r.get("organisms", "")
        rec["n_branched_glycan_entities"] = r.get("n_branched_glycan_entities", 0)
        rec["nonpolymer_ids"] = r.get("nonpolymer_ids", "")
        rec["n_protein_entities"] = r.get("n_protein_entities", "")
        rec["chain_ids"] = r.get("chain_ids", "")
        rec["entity_lengths"] = r.get("entity_lengths", "")
        rec["min_entity_len"] = min_len
        rec["title"] = r.get("title", "")
        rec["post_training_cutoff"] = r["release_date"] > pd.Timestamp(TRAINING_CUTOFF)
        log.append(rec)

    L = pd.DataFrame(log)
    L.to_csv(DATA / "dataset_exclusion_log.csv", index=False)

    keep = L[L.verdict.isin(["include", "reserve"])].copy()

    # ---- E4 redundancy reduction: one entry per unique UniProt accession set ----
    def key(u):
        if not isinstance(u, str) or not u.strip():
            return ""
        return ";".join(sorted(set(u.split(";"))))
    keep["uniprot_key"] = keep["uniprot_ids"].map(key)
    keep = keep.sort_values(["resolution_A", "release_date"], ascending=[True, False])
    dedup = keep.drop_duplicates(subset="uniprot_key", keep="first")
    dropped = keep[~keep.pdb_id.isin(dedup.pdb_id)]

    dedup = dedup.sort_values(["post_training_cutoff", "resolution_A"],
                              ascending=[False, True])
    dedup.to_csv(DATA / "dataset_shortlist.csv", index=False)

    print(f"candidates screened        : {len(L)}")
    print(f"  excluded                 : {(L.verdict=='exclude').sum()}")
    print(f"  include (<= {RES_MAX} A)      : {(L.verdict=='include').sum()}")
    print(f"  reserve ({RES_MAX}-{RES_RESERVE_MAX} A)      : {(L.verdict=='reserve').sum()}")
    print(f"  redundancy-dropped (E4)  : {len(dropped)}")
    print(f"SHORTLIST                  : {len(dedup)}")
    print(f"  post-cutoff (leak-free)  : {dedup.post_training_cutoff.sum()}")
    print(f"  pre-cutoff (in training) : {(~dedup.post_training_cutoff).sum()}")
    print(f"\n-> {DATA/'dataset_shortlist.csv'}")


if __name__ == "__main__":
    main()
