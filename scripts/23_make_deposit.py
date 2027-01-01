#!/usr/bin/env python3
"""
23_make_deposit.py -- assemble the data-and-code deposit the paper promises.

The Data and Code Availability section names, item by item, what is released:
the scripts, the frozen pre-registration with its dated deviations, the complete
exclusion log for all 1,073 screened candidates, the benchmark set, the computed
interface features, the training-window homology measurement, the arrangement-error
measurement with its self-tests, and the prepared AlphaFold Server inputs for the
unrun AlphaFold 3 arm. This script collects exactly those, so that what is deposited
and what the paper claims is deposited cannot drift apart. Any file named below that
is missing is a hard error, not a warning.

WHAT IT DOES NOT DO

It does not upload anything, and it does not mint a DOI. That needs an account in
the authors' names and publishes their data under it, which is theirs to do.

It also does not copy the predicted structures. They are 3.4 GB in kaggle_output/
and this machine has had under 2 GB free throughout; a copy would fill the disk and
a zip would fill it twice. They are listed in PREDICTIONS_MANIFEST.csv with their
real paths and sizes, to be added to the deposit straight from where they are.

OUTPUT

  deposit/                  the files, laid out as they should appear in the record
  deposit/README.md         what each file is, written from the paper's own wording
  deposit/.zenodo.json      the record's metadata, from paper/authors.json
  deposit/PREDICTIONS_MANIFEST.csv   the large files to attach, with paths and sizes

Usage:  .venv/bin/python scripts/23_make_deposit.py
"""
from __future__ import annotations

import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "deposit"

#: (source, destination, what the paper calls it). The third column is written into
#: the README so the record describes itself in the paper's own terms.
ITEMS: list[tuple[str, str, str]] = [
    ("PREREGISTRATION.md", "PREREGISTRATION.md",
     "the frozen pre-registration, with every deviation recorded as a dated entry"),
    ("PROTOCOL_RUNS.md", "PROTOCOL_RUNS.md",
     "the exact commands and settings each prediction arm was run with"),
    ("README.md", "PROJECT_README.md",
     "the project's own README, describing how to reproduce the analysis"),
    ("data/dataset_exclusion_log.csv", "data/dataset_exclusion_log.csv",
     "the complete exclusion log: every one of the 1,073 screened candidates with "
     "the reason it was kept or dropped"),
    ("data/benchmark_set.csv", "data/benchmark_set.csv",
     "the benchmark set: the 29 complexes, their sets and tiers"),
    ("data/interface_features.csv", "data/interface_features.csv",
     "the computed interface features, from the deposited coordinates"),
    ("data/interface_pairs.csv", "data/interface_pairs.csv",
     "the heterotypic chain pairs scored for each target"),
    ("data/training_window_homology.csv", "data/training_window_homology.csv",
     "the training-window homology measurement, per chain and per cutoff"),
    ("data/training_window_hits.csv.gz", "data/training_window_hits.csv.gz",
     "every MMseqs2 hit behind that measurement"),
    ("data/sequences.csv", "data/sequences.csv",
     "the deposited SEQRES sequence used as each prediction's input"),
    ("data/not_attempted.csv", "data/not_attempted.csv",
     "every target not run, with the reason -- a compute failure is recorded here "
     "and is not scored as a prediction failure"),
    ("data/variability_subset.csv", "data/variability_subset.csv",
     "the targets re-run across five seeds for the variability bound"),
    ("data/prediction_inventory.csv", "data/prediction_inventory.csv",
     "what was produced by each arm, used by the integrity gate"),
    ("results/scores_per_target.csv", "results/scores_per_target.csv",
     "the per-target scores every number in the paper is computed from"),
    ("results/scores_raw.csv", "results/scores_raw.csv",
     "the per-interface scores, before summarising to targets"),
    ("results/scores_seeds.csv", "results/scores_seeds.csv",
     "the five-seed scores behind the variability bound"),
    ("results/stats_report.md", "results/stats_report.md",
     "the generated statistical report: every confidence interval in the paper "
     "traces to a line of this file"),
    ("results/table1_dataset.csv", "results/table1_dataset.csv", "dataset summary"),
    ("results/table2_per_target.csv", "results/table2_per_target.csv",
     "per-target results"),
    ("results/table3_summary_by_arm.csv", "results/table3_summary_by_arm.csv",
     "accuracy by arm, the source of Table 2"),
    ("results/table4_covariates.csv", "results/table4_covariates.csv",
     "the exploratory H4 covariate screen, with the multiple-testing correction"),
]

#: Copied whole.
TREES: list[tuple[str, str, str]] = [
    ("scripts", "scripts",
     "all analysis code, including the arrangement-error measurement "
     "(15_arrangement_error.py) and its self-tests (99_smoke_test.py)"),
    ("af3_jobs", "af3_jobs",
     "the prepared AlphaFold Server inputs for the AlphaFold 3 arm. These were "
     "prepared and are released, but were NOT run: the service requires a person to "
     "accept its terms interactively, which the automated protocol could not do. No "
     "AlphaFold 3 result is reported anywhere in the paper."),
    ("figures", "figures", "the figures, exactly as the paper prints them"),
]

#: Not deposited, and why. Written into the README so the omissions are explicit
#: rather than silent.
OMITTED = [
    ("data/pdb, data/pdb_pairs, data/pdbseq (194 MB)",
     "mirrors of RCSB PDB content. The paper cites reference structures by "
     "accession code; re-mirroring the PDB into this record would add nothing and "
     "would go stale."),
    ("the project's .venv",
     "a Python environment, not data. scripts/ pins what is needed."),
]


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "data").mkdir(parents=True)
    (OUT / "results").mkdir(parents=True)

    missing = [src for src, _, _ in ITEMS if not (ROOT / src).exists()]
    missing += [src for src, _, _ in TREES if not (ROOT / src).is_dir()]
    if missing:
        print("FAIL: the paper promises these and they are not here:")
        for m in missing:
            print(f"  - {m}")
        return 1

    total = 0
    for src, dst, _ in ITEMS:
        shutil.copy2(ROOT / src, OUT / dst)
        total += (ROOT / src).stat().st_size
    for src, dst, _ in TREES:
        shutil.copytree(ROOT / src, OUT / dst,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        total += sum(f.stat().st_size for f in (OUT / dst).rglob("*") if f.is_file())

    # The predicted structures: listed, not copied. See the module docstring.
    preds = ROOT / "kaggle_output" / "predictions"
    rows = []
    if preds.is_dir():
        for f in sorted(preds.rglob("*")):
            if f.is_file():
                rows.append({"arm": f.relative_to(preds).parts[0],
                             "path": str(f),
                             "relative_to_deposit": "predictions/"
                                                    + str(f.relative_to(preds)),
                             "bytes": f.stat().st_size})
    with (OUT / "PREDICTIONS_MANIFEST.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, ["arm", "path", "relative_to_deposit", "bytes"])
        w.writeheader()
        w.writerows(rows)
    pred_bytes = sum(r["bytes"] for r in rows)

    cfg = json.loads((ROOT / "paper" / "authors.json").read_text())
    creators = []
    for a in cfg["authors"]:
        c = {"name": a["name"], "affiliation": cfg["affiliations"][0]}
        # No ORCID is recorded for either author and one is never guessed: an ORCID
        # is a persistent identifier for a specific human being, and a wrong one
        # attributes this work to somebody else. The key is omitted, not blanked,
        # so Zenodo does not store an empty identifier.
        if a.get("orcid"):
            c["orcid"] = a["orcid"]
        creators.append(c)

    meta = {
        "title": "Data and code for: A Leakage-Controlled Benchmark of "
                 "AlphaFold-Multimer on Neuronal Extracellular Recognition Complexes",
        "upload_type": "dataset",
        "creators": creators,
        "description":
            "Analysis code, the frozen pre-registration, the complete exclusion log "
            "for all 1,073 screened candidates, the 29-complex benchmark set, the "
            "computed interface features, the training-window homology measurement, "
            "the arrangement-error measurement with its self-tests, and the prepared "
            "AlphaFold Server inputs for the AlphaFold 3 arm that was not run. "
            "See README.md in this record.",
        "license": "cc-by-4.0",
        "keywords": ["AlphaFold", "AlphaFold-Multimer", "protein complex prediction",
                     "benchmark", "data leakage", "DockQ", "axon guidance",
                     "synaptic adhesion", "structural bioinformatics",
                     "pre-registration", "reproducibility"],
    }
    # Written twice, on purpose. Zenodo reads .zenodo.json from the ROOT of the
    # archived snapshot, and what it archives is the GitHub repository, so the
    # root copy is the one that actually pre-fills the record -- it is tracked in
    # git. The deposit/ copy travels with the manually uploaded files. Generating
    # both from this one dict is what stops them drifting apart; never hand-edit
    # either, edit paper/authors.json or this script and re-run.
    blob = json.dumps(meta, indent=2) + "\n"
    (OUT / ".zenodo.json").write_text(blob)
    (ROOT / ".zenodo.json").write_text(blob)

    lines = [
        "# Data and code for the leakage-controlled AlphaFold-Multimer benchmark",
        "",
        "This record holds everything the paper's Data and Code Availability section",
        "names. The list below is in that section's own order and wording.",
        "",
        "## Contents", "",
    ]
    for _, dst, what in TREES:
        lines.append(f"- `{dst}/` -- {what}")
    for _, dst, what in ITEMS:
        lines.append(f"- `{dst}` -- {what}")
    lines += [
        "",
        "## Predicted structures", "",
        f"{len(rows)} files, {pred_bytes / 1e9:.1f} GB, listed in",
        "`PREDICTIONS_MANIFEST.csv` with the path each one is held at. They are not",
        "inside this folder: copying them needed more free disk than the machine had.",
        "Upload them from the paths in that manifest, under `predictions/`.",
        "",
        "## Deliberately not included", "",
    ]
    for what, why in OMITTED:
        lines.append(f"- {what} -- {why}")
    lines += [
        "",
        "## Reproducing the analysis", "",
        "`scripts/` runs in numeric order. `scripts/10_analyze.py` regenerates",
        "`results/stats_report.md` and every figure; it is seeded and its output is",
        "byte-reproducible. `scripts/99_smoke_test.py` checks the scoring pipeline",
        "end to end (DockQ = 1.000 for a reference scored against itself).",
        "",
        "## Licence", "",
        "CC BY 4.0, covering the data, the code and the manuscript sources.",
        "The full text is in LICENSE.",
        "Reference structures are from the RCSB PDB under their accession codes and",
        "are not redistributed here.",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(lines))

    print(f"deposit/ assembled -- {total / 1e6:.1f} MB in "
          f"{sum(1 for f in OUT.rglob('*') if f.is_file())} files")
    print(f"  predictions listed, not copied: {len(rows)} files, "
          f"{pred_bytes / 1e9:.1f} GB (see deposit/PREDICTIONS_MANIFEST.csv)")
    print("\nNot done here, and not doable here: creating the record and minting the")
    print("DOI. That needs an account in the authors' names and publishes their data")
    print("under it. Once the DOI exists, put it in paper/tex/paper.tex in place of")
    print("the \\awaiting{} marker in Data and Code Availability.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
