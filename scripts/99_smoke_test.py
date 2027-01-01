#!/usr/bin/env python3
"""
99_smoke_test.py

End-to-end test of the scoring pipeline using the reference structures themselves
as stand-in "predictions". Expected result: DockQ = 1.0, TM-score = 1.0,
RMSD = 0.0 for every target. Anything else means the pipeline is broken, not that
AlphaFold is good.

This creates predictions/_smoketest_* and leaves the real predictions/ alone.

    .venv/bin/python scripts/99_smoke_test.py            # build + score
    .venv/bin/python scripts/99_smoke_test.py --clean    # remove
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import gemmi
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PRED = ROOT / "predictions"
ARM = "_smoketest_afm_v3"
TARGETS = ["7MRK", "8E51", "6POL"]


def n_residues(cif):
    st = gemmi.read_structure(str(cif))
    st.setup_entities()
    st.remove_hydrogens()
    return sum(1 for ch in st[0] for r in ch
               if (gemmi.find_tabulated_residue(r.name) or None)
               and gemmi.find_tabulated_residue(r.name).is_amino_acid())


def build():
    for pid in TARGETS:
        src = DATA / "pdb" / f"{pid}-assembly1.cif"
        d = PRED / ARM / pid
        d.mkdir(parents=True, exist_ok=True)

        st = gemmi.read_structure(str(src))
        st.setup_entities()
        st.remove_ligands_and_waters()
        st.remove_hydrogens()
        n = n_residues(src)

        for rank in range(1, 6):
            stem = f"{pid}_unrelaxed_rank_{rank:03d}_alphafold2_multimer_v3_model_{rank}"
            st.write_pdb(str(d / f"{stem}.pdb"))
            scores = {
                "plddt": list(np.full(n, 90.0)),
                "pae": np.full((n, n), 3.0).tolist(),
                "ptm": 0.9, "iptm": 0.85,
                "max_pae": 3.0,
            }
            (d / f"{pid}_scores_rank_{rank:03d}_alphafold2_multimer_v3_model_{rank}.json"
             ).write_text(json.dumps(scores))
        print(f"built {ARM}/{pid}  ({n} residues)")


def score():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "sc", ROOT / "scripts" / "09_score_predictions.py")
    sc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sc)

    ok = True
    for pid in TARGETS:
        d = PRED / ARM / pid
        model = sorted(d.glob("*rank_001*.pdb"))[0]
        sjson = sorted(d.glob("*scores_rank_001*.json"))[0]
        native = DATA / "pdb" / f"{pid}-assembly1.cif"

        ifaces, note = sc.run_dockq(model, native)
        tm, rms = sc.global_tm(model, native)
        conf = sc.conf_colabfold(sjson, model, native)
        dq = max([i["DockQ"] for i in ifaces if i["DockQ"] is not None], default=float("nan"))
        arr = sc.arrangement.analyse(model, native)

        # a perfect prediction must also show zero arrangement error
        ctm = arr.get("median_chain_tm", 0.0)
        rot = arr.get("max_interchain_rotation_deg", 999.0)
        shift = arr.get("max_interchain_centroid_shift_A", 999.0)
        w50 = arr.get("median_window_rmsd_w50_A", 999.0)

        good = (abs(dq - 1.0) < 1e-3 and abs(tm - 1.0) < 1e-3 and rms < 0.1
                and conf.get("iptm") == 0.85 and abs(conf.get("iface_plddt", 0) - 90.0) < 1e-6
                and abs(conf.get("iface_pae", 0) - 3.0) < 1e-6
                and abs(ctm - 1.0) < 1e-3 and rot < 0.5 and shift < 0.1 and w50 < 0.1)
        ok &= good
        print(f"{'PASS' if good else 'FAIL'}  {pid}: DockQ={dq:.4f} TM={tm:.4f} "
              f"RMSD={rms:.3f} n_iface={len(ifaces)} "
              f"iptm={conf.get('iptm')} iface_plddt={conf.get('iface_plddt')} "
              f"iface_pae={conf.get('iface_pae')}")
        print(f"      arrangement: chainTM={ctm:.4f} rotation={rot:.2f}deg "
              f"shift={shift:.2f}A w50_rmsd={w50:.2f}A")
    print("\nSMOKE TEST " + ("PASSED" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--clean", action="store_true")
    a = ap.parse_args()
    if a.clean:
        shutil.rmtree(PRED / ARM, ignore_errors=True)
        print("cleaned")
        sys.exit(0)
    build()
    print()
    sys.exit(score())
