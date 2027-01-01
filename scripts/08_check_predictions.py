#!/usr/bin/env python3
"""
08_check_predictions.py

Integrity gate. Run this BEFORE any scoring. A target that silently failed to run
and is then quietly missing from the results table is a selection bias, so this
script refuses to pass until every expected file is present or explicitly logged
as not attempted.

Usage:
    .venv/bin/python scripts/08_check_predictions.py
    .venv/bin/python scripts/08_check_predictions.py --arms afm_v3 af3

Output: data/prediction_inventory.csv  and a non-zero exit code if anything is wrong.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PRED = ROOT / "predictions"

# How many structures each target should produce. These mirror the flags the runs
# actually used, in run_kaggle.ipynb: --num-models 1, --num-seeds 1 (primary arms)
# or 5 (arm V). The model count is 1 rather than the tool default of 5 because of a
# compute-driven deviation recorded, dated, in PREREGISTRATION.md.
#
# Keep these in step with the notebook. They are a gate, not a formality: an arm run
# with the wrong settings produces files that look right and scores that are not
# comparable with the other arms, and the filename does not say so.
NUM_MODELS = 1
NUM_SEEDS_PRIMARY = 1
NUM_SEEDS_VAR = 5

ARMS = {
    "afm_v3":       {"kind": "colabfold", "tag": "multimer_v3"},
    "afm_v2":       {"kind": "colabfold", "tag": "multimer_v2"},
    "af3":          {"kind": "af3",       "tag": ""},
    "afm_v3_seeds": {"kind": "colabfold", "tag": "multimer_v3"},
    "afm_v3_tmpl":  {"kind": "colabfold", "tag": "multimer_v3"},
}

NOT_ATTEMPTED = DATA / "not_attempted.csv"   # columns: pdb_id,arm,reason


def arm_dir(arm, pid):
    """Where this target's files are.

    colabfold_batch given one output directory writes EVERY target's files into it,
    flat, each named with the job id: predictions/<arm>/<PID>_unrelaxed_rank_001...
    Earlier versions of this script assumed predictions/<arm>/<PID>/, a layout the
    run notebooks never produce, so every target reported "directory absent". Both
    are accepted now: a per-target subdirectory wins if it exists, otherwise the arm
    directory is searched with the target id as a filename prefix.
    """
    sub = PRED / arm / pid
    return (sub, "") if sub.is_dir() else (PRED / arm, f"{pid}_")


def find_colabfold(d, tag, pre=""):
    """Top-ranked model + its score JSON from a colabfold_batch output dir."""
    pdbs = sorted(d.glob(f"{pre}*unrelaxed_rank_001*{tag}*.pdb"))
    if not pdbs:
        pdbs = sorted(d.glob(f"{pre}*unrelaxed_rank_001*.pdb"))
    jsons = sorted(d.glob(f"{pre}*scores_rank_001*.json"))
    return (pdbs[0] if pdbs else None), (jsons[0] if jsons else None)


def chains_in_pdb(path):
    """Distinct chain ids among ATOM records. Counts what was actually modelled."""
    seen = set()
    try:
        with open(path) as fh:
            for line in fh:
                if line.startswith(("ATOM", "HETATM")) and len(line) > 21:
                    seen.add(line[21])
    except OSError:
        return 0
    return len(seen)


def find_af3(d):
    cifs = sorted(list(d.glob("*model_0.cif")) + list(d.glob("*model.cif")))
    summ = sorted(d.glob("*summary_confidences*.json"))
    conf = sorted(d.glob("*confidences_0.json"))
    conf = [c for c in conf if "summary" not in c.name]
    return (cifs[0] if cifs else None), (summ[0] if summ else None), (conf[0] if conf else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arms", nargs="*", default=list(ARMS))
    a = ap.parse_args()

    bs = pd.read_csv(DATA / "benchmark_set.csv")
    # read the subset rather than re-deriving the rule: scripts/07 owns it
    vfile = DATA / "variability_subset.csv"
    if vfile.exists():
        var = set(pd.read_csv(vfile).pdb_id)
    else:
        sys.exit(f"missing {vfile.name} -- run scripts/07_variability_subset.py first")

    # How many chains SHOULD each prediction have? Taken from the entity list, the
    # same source the input FASTA is written from.
    sq = pd.read_csv(DATA / "sequences.csv")
    expected_chains = sq.groupby("pdb_id").size().to_dict()

    skip = set()
    if NOT_ATTEMPTED.exists():
        na = pd.read_csv(NOT_ATTEMPTED)
        skip = {(r.pdb_id, r.arm) for r in na.itertuples()}
        print(f"{len(skip)} target/arm pair(s) declared not-attempted in "
              f"{NOT_ATTEMPTED.name}")

    rows, problems = [], []
    for arm in a.arms:
        kind = ARMS[arm]["kind"]
        tag = ARMS[arm]["tag"]
        if arm == "afm_v3_seeds":
            targets = sorted(var)
        elif arm == "afm_v3_tmpl":
            targets = sorted(bs[(bs["set"] == "A_leakage_free")
                                & (bs.tier == "primary")].pdb_id)
        else:
            targets = sorted(bs.pdb_id)
        for pid in targets:
            d, pre = arm_dir(arm, pid)
            # "present" means this target's files are there, not merely that the arm
            # directory exists -- flat layout shares one directory for all targets.
            present = d.is_dir() and bool(list(d.glob(f"{pre}*"))) if pre else d.is_dir()
            rec = {"arm": arm, "pdb_id": pid, "dir_exists": present}
            if (pid, arm) in skip:
                rec["status"] = "not_attempted"
                rows.append(rec)
                continue
            if not present:
                rec["status"] = "MISSING_DIR"
                problems.append(f"{arm}/{pid}: no output found in {d}")
                rows.append(rec)
                continue

            if kind == "colabfold":
                model, scores = find_colabfold(d, tag, pre)
                rec["model_file"] = model.name if model else ""
                rec["score_file"] = scores.name if scores else ""
                n_models = len(list(d.glob(f"{pre}*unrelaxed_rank_*.pdb")))
                rec["n_models"] = n_models
                if model is None:
                    problems.append(f"{arm}/{pid}: no rank_001 PDB")
                if scores is None:
                    problems.append(f"{arm}/{pid}: no rank_001 scores JSON")
                want_models = NUM_MODELS * (NUM_SEEDS_VAR if arm == "afm_v3_seeds"
                                            else NUM_SEEDS_PRIMARY)
                if n_models and n_models < want_models:
                    problems.append(
                        f"{arm}/{pid}: {n_models} structure file(s), expected "
                        f"{want_models} ({NUM_MODELS} model(s) x "
                        f"{NUM_SEEDS_VAR if arm == 'afm_v3_seeds' else NUM_SEEDS_PRIMARY}"
                        f" seed(s)). If the run used different settings, change the "
                        f"constants at the top of this script and say so in "
                        f"PREREGISTRATION.md -- do not silently relax the check.")
                if model and tag and tag not in model.name:
                    problems.append(f"{arm}/{pid}: model file is '{model.name}' "
                                    f"but arm expects '{tag}' -- WRONG WEIGHTS?")
                # Did we actually predict a COMPLEX? A multi-record FASTA makes
                # colabfold_batch log "ignoring all but the first sequence" and
                # predict a MONOMER of chain 1, while still naming the output
                # "multimer_v3". The filename cannot be trusted; count the chains.
                if model is not None:
                    want = expected_chains.get(pid)
                    got = chains_in_pdb(model)
                    rec["n_chains"] = got
                    rec["n_chains_expected"] = want or ""
                    if want and got < want:
                        problems.append(
                            f"{arm}/{pid}: model has {got} chain(s), expected {want} "
                            f"-- NOT A COMPLEX. A monomer cannot be scored with DockQ; "
                            f"check the input FASTA is ONE record with ':' between chains.")
            else:
                model, summ, conf = find_af3(d)
                rec["model_file"] = model.name if model else ""
                rec["score_file"] = summ.name if summ else ""
                rec["conf_file"] = conf.name if conf else ""
                for nm, f in (("model CIF", model), ("summary JSON", summ)):
                    if f is None:
                        problems.append(f"{arm}/{pid}: no {nm}")
                if summ:
                    try:
                        j = json.loads(summ.read_text())
                        if "iptm" not in j:
                            problems.append(f"{arm}/{pid}: summary JSON lacks 'iptm'")
                    except Exception as e:
                        problems.append(f"{arm}/{pid}: summary JSON unreadable ({e})")

            rec["status"] = "ok" if rec.get("model_file") else "INCOMPLETE"
            rows.append(rec)

    inv = pd.DataFrame(rows)
    inv.to_csv(DATA / "prediction_inventory.csv", index=False)

    print("\n--- inventory ---")
    print(inv.groupby(["arm", "status"]).size().to_string())
    if problems:
        print(f"\n{len(problems)} PROBLEM(S):")
        for p in problems:
            print("  " + p)
        print("\nFix these, or record the target in data/not_attempted.csv with a "
              "reason, before running 09_score_predictions.py.")
        sys.exit(1)
    print("\nAll expected prediction files present. Safe to score.")


if __name__ == "__main__":
    main()
