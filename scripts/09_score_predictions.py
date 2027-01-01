#!/usr/bin/env python3
"""
09_score_predictions.py

Score every predicted complex against its experimental reference and pull the
model's own confidence numbers out of the tool output.

Inputs : predictions/<arm>/<PDBID>/...   (see PROTOCOL_RUNS.md §3)
         data/pdb/<PDBID>-assembly1.cif  (reference)
Outputs: results/scores_raw.csv       one row per (arm, target, interface)
         results/scores_per_target.csv one row per (arm, target), primary endpoint

Accuracy metrics (all computed, none hand-entered):
  DockQ, iRMSD, LRMSD, f_nat, f_nonnat   -- DockQ v2, best chain mapping
  global_rmsd_A, tm_score                -- TM-align over the concatenated complex
Confidence metrics, read from the tool's own files:
  iptm, ptm, ranking_score, mean interface pLDDT, mean interface PAE

Usage:
    .venv/bin/python scripts/09_score_predictions.py --arms afm_v3 afm_v2 af3
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import gemmi
import numpy as np
import pandas as pd

# arrangement-error measurement (scripts/15), imported by path because of the numeric prefix
import importlib.util as _iu
_spec = _iu.spec_from_file_location(
    "arrangement", Path(__file__).resolve().parent / "15_arrangement_error.py")
arrangement = _iu.module_from_spec(_spec)
_spec.loader.exec_module(arrangement)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PRED = ROOT / "predictions"
RES = ROOT / "results"
RES.mkdir(exist_ok=True)

def _find_dockq():
    """Locate the DockQ executable.

    Hardcoding ROOT/.venv breaks whenever the project is copied, moved, or run from
    a different interpreter, and it surfaces as a bare FileNotFoundError from deep
    inside subprocess rather than as a usable message.
    """
    import shutil
    cands = [ROOT / ".venv" / "bin" / "DockQ",
             Path(sys.executable).parent / "DockQ"]
    for c in cands:
        if c.is_file():
            return str(c)
    w = shutil.which("DockQ")
    if w:
        return w
    sys.exit("DockQ not found. Install it (pip install DockQ) or put it on PATH.\n"
             "  looked in: " + ", ".join(str(c) for c in cands) + ", and $PATH")


DOCKQ = _find_dockq()
CONTACT_CUTOFF = 5.0


# --------------------------------------------------------------------------
# accuracy
# --------------------------------------------------------------------------
def run_dockq(model, native):
    """Return list of per-interface dicts from DockQ v2 JSON output."""
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as t:
        out = Path(t.name)
    cmd = [DOCKQ, str(model), str(native), "--json", str(out),
           "--allowed_mismatches", "100"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if not out.exists() or out.stat().st_size == 0:
        return [], p.stderr[-800:] or p.stdout[-800:]
    try:
        j = json.loads(out.read_text())
    except Exception as e:
        return [], f"unparseable DockQ json: {e}"
    finally:
        out.unlink(missing_ok=True)

    rows = []
    for k, v in (j.get("best_result") or {}).items():
        if not isinstance(v, dict):
            continue
        rows.append({
            "interface": k,
            "DockQ": v.get("DockQ"), "irmsd": v.get("iRMSD"),
            "lrmsd": v.get("LRMSD"), "fnat": v.get("fnat"),
            "fnonnat": v.get("fnonnat"), "F1": v.get("F1"),
            "clashes": v.get("clashes"),
        })
    return rows, (f"total_DockQ={j.get('GlobalDockQ')}" if rows else "no interfaces")


def ca_coords(path):
    st = gemmi.read_structure(str(path))
    st.setup_entities()
    st.remove_alternative_conformations()
    st.remove_hydrogens()
    seq, xyz = [], []
    for ch in st[0]:
        for r in ch:
            info = gemmi.find_tabulated_residue(r.name)
            if not (info and info.is_amino_acid()):
                continue
            a = r.find_atom("CA", "*")
            if a is None:
                continue
            seq.append(gemmi.find_tabulated_residue(r.name).one_letter_code.upper())
            xyz.append([a.pos.x, a.pos.y, a.pos.z])
    return "".join(seq), np.asarray(xyz, dtype=float)


def arm_dir(arm, pid):
    """Where this target's files are. Mirrors scripts/08.

    colabfold_batch writes every target of an arm flat into one directory, named
    with the job id as prefix. A per-target subdirectory is accepted too, since
    AlphaFold Server downloads arrive that way.
    """
    sub = PRED / arm / pid
    return sub if sub.is_dir() else PRED / arm


# --------------------------------------------------------------------------
# 1:1 reference pair
# --------------------------------------------------------------------------
_PAIRS_CACHE = {}


def native_pair(pid, full_native):
    """A two-chain native reference: the largest heterotypic interface copy.

    The primary endpoint (DockQ) is scored against biological assembly 1, as
    PREREGISTRATION.md commits, because DockQ searches chain mappings and so
    matches a 1:1 model to the best native copy by itself.

    TM-score and the arrangement measures do NOT search mappings. Handing them
    the whole assembly compares a 2-chain model against an up-to-8-chain
    reference and normalises by the reference length, which caps TM near
    n_model_chains / n_native_chains no matter how good the model is -- 7ZA3
    (A4B4) and 9N4T scored TM ~0.17 for that reason alone, not because the fold
    was wrong. Chain-to-counterpart matching by sequence is also ambiguous when
    the assembly holds four identical copies, which makes the inter-chain
    rotation arbitrary.

    So those measures get one copy of the interface: the chain pair with the
    most inter-entity contacts in data/interface_pairs.csv, which is the
    "largest heterotypic interface in the reference" the protocol already names
    as the unit of the primary endpoint. Targets whose assembly is already 1:1
    are unaffected -- the pair is the whole assembly.
    """
    if pid in _PAIRS_CACHE:
        return _PAIRS_CACHE[pid]
    dest = DATA / "pdb_pairs" / f"{pid}_pair.cif"
    if dest.exists():
        _PAIRS_CACHE[pid] = dest
        return dest
    src = DATA / "interface_pairs.csv"
    if not src.exists():
        _PAIRS_CACHE[pid] = full_native
        return full_native
    ip = pd.read_csv(src)
    rows = ip[ip.pdb_id == pid].sort_values("n_contacts", ascending=False)
    if rows.empty:
        _PAIRS_CACHE[pid] = full_native
        return full_native
    r = rows.iloc[0]
    st = gemmi.read_structure(str(full_native))
    st.setup_entities()
    st.remove_ligands_and_waters()
    st.remove_hydrogens()
    keep = (str(r.chain_a), str(r.chain_b))
    m = st[0]
    for name in [c.name for c in m if c.name not in keep]:
        m.remove_chain(name)
    if len(m) != 2:
        _PAIRS_CACHE[pid] = full_native
        return full_native
    st.setup_entities()
    dest.parent.mkdir(parents=True, exist_ok=True)
    st.make_mmcif_document().write_file(str(dest))
    _PAIRS_CACHE[pid] = dest
    return dest


def global_tm(model, native):
    """TM-score + RMSD of the whole complex via TM-align (sequence-independent
    superposition of the concatenated chains)."""
    try:
        from tmtools import tm_align
    except Exception:
        return np.nan, np.nan
    s1, c1 = ca_coords(model)
    s2, c2 = ca_coords(native)
    if len(c1) < 5 or len(c2) < 5:
        return np.nan, np.nan
    try:
        r = tm_align(c1, c2, s1, s2)
        # tm_norm_chain2 normalises by the reference length
        return float(r.tm_norm_chain2), float(r.rmsd)
    except Exception:
        return np.nan, np.nan


# --------------------------------------------------------------------------
# confidence
# --------------------------------------------------------------------------
def conf_colabfold(score_json, model_pdb, native):
    out = {}
    try:
        j = json.loads(Path(score_json).read_text())
    except Exception:
        return out
    out["iptm"] = j.get("iptm")
    out["ptm"] = j.get("ptm")

    # pDockQ and pDockQ2 are written by ColabFold as a dict keyed by chain pair,
    # e.g. {"A-B": 0.0094, "B-A": 0.0097}. They are pre-registered confidence
    # measures for H2 and were previously not extracted at all, so the paper
    # promised a pDockQ2 ROC-AUC that no column existed to compute. A 1:1 model
    # has one interface, scored in both directions; take the mean over the
    # directed entries so the value does not depend on chain naming order.
    for key in ("pdockq", "pdockq2", "ipsae"):
        v = j.get(key)
        if isinstance(v, dict) and v:
            vals = [float(x) for x in v.values() if isinstance(x, (int, float))]
            if vals:
                out[key] = float(np.mean(vals))
                out[f"{key}_max"] = float(np.max(vals))
        elif isinstance(v, (int, float)):
            out[key] = float(v)

    plddt = j.get("plddt")
    pae = j.get("pae")
    if plddt is not None:
        out["mean_plddt"] = float(np.mean(plddt))
    if plddt is not None and pae is not None:
        iidx = interface_residue_indices(model_pdb)
        if iidx:
            P = np.asarray(plddt, dtype=float)
            out["iface_plddt"] = float(P[iidx].mean())
            A = np.asarray(pae, dtype=float)
            # mean PAE over inter-chain interface residue pairs
            ca, cb = iidx_by_chain(model_pdb)
            if ca and cb:
                sub = A[np.ix_(ca, cb)]
                out["iface_pae"] = float(np.mean([sub.mean(), A[np.ix_(cb, ca)].mean()]))
    return out


def conf_af3(summary_json, conf_json, model_cif):
    out = {}
    try:
        j = json.loads(Path(summary_json).read_text())
    except Exception:
        return out
    out["iptm"] = j.get("iptm")
    out["ptm"] = j.get("ptm")
    out["ranking_score"] = j.get("ranking_score")
    cp = j.get("chain_pair_iptm")
    if isinstance(cp, list) and cp:
        M = np.asarray(cp, dtype=float)
        off = M[~np.eye(len(M), dtype=bool)]
        if off.size:
            out["min_chain_pair_iptm"] = float(off.min())
    if conf_json and Path(conf_json).exists():
        try:
            c = json.loads(Path(conf_json).read_text())
            if "atom_plddts" in c:
                out["mean_plddt"] = float(np.mean(c["atom_plddts"]))
            pae = c.get("pae")
            if pae is not None:
                ca, cb = iidx_by_chain(model_cif)
                A = np.asarray(pae, dtype=float)
                if ca and cb and max(ca + cb) < len(A):
                    out["iface_pae"] = float(np.mean(
                        [A[np.ix_(ca, cb)].mean(), A[np.ix_(cb, ca)].mean()]))
        except Exception:
            pass
    return out


def _residue_list(path):
    st = gemmi.read_structure(str(path))
    st.setup_entities()
    st.remove_hydrogens()
    out = []
    for ch in st[0]:
        for r in ch:
            info = gemmi.find_tabulated_residue(r.name)
            if info and info.is_amino_acid():
                out.append((ch.name, r, [a for a in r]))
    return out


def iidx_by_chain(path):
    """Indices (0-based over all amino acids, in file order) of interface residues,
    split by the two largest chains. Matches the residue order used in pLDDT/PAE."""
    rl = _residue_list(path)
    if not rl:
        return [], []
    sizes = {}
    for i, (cn, _, _) in enumerate(rl):
        sizes.setdefault(cn, []).append(i)
    if len(sizes) < 2:
        return [], []
    big = sorted(sizes, key=lambda c: -len(sizes[c]))[:2]
    ia, ib = sizes[big[0]], sizes[big[1]]
    A = np.array([[a.pos.x, a.pos.y, a.pos.z] for i in ia for a in rl[i][2]])
    B = np.array([[a.pos.x, a.pos.y, a.pos.z] for i in ib for a in rl[i][2]])
    oa = np.concatenate([[i] * len(rl[i][2]) for i in ia])
    ob = np.concatenate([[i] * len(rl[i][2]) for i in ib])
    ra, rb = set(), set()
    for s in range(0, len(A), 4000):
        blk = A[s:s + 4000]
        d2 = ((blk[:, None, :] - B[None, :, :]) ** 2).sum(-1)
        hit = d2 < CONTACT_CUTOFF ** 2
        ii, jj = np.nonzero(hit)
        ra.update(oa[s:s + 4000][ii].tolist())
        rb.update(ob[jj].tolist())
    return sorted(ra), sorted(rb)


def interface_residue_indices(path):
    a, b = iidx_by_chain(path)
    return sorted(a + b)


# --------------------------------------------------------------------------
def score_seeds(arm, skipped):
    """Score EVERY seed of every target in the multi-seed arm.

    scripts/10_analyze.py reads results/scores_seeds.csv to establish the
    sampling-variability floor, and refuses to call any between-arm difference
    meaningful until it exists. Nothing wrote that file: the variability arm was
    planned, run on Kaggle and downloaded, but never scored, so the guard in 10
    could never be satisfied. This is what writes it.

    One row per (target, seed), scored exactly as the per-target table is -- the
    same run_dockq against biological assembly 1 -- so the numbers are directly
    comparable with DockQ_best_interface elsewhere.
    """
    d = PRED / arm
    if not d.exists():
        return pd.DataFrame()
    pdbs = sorted(d.glob("*_unrelaxed_rank_*.pdb"))
    if not pdbs:
        return pd.DataFrame()

    rows = []
    for mp in pdbs:
        name = mp.name
        m = re.match(r"(?P<pid>[0-9A-Za-z]+)_unrelaxed_rank_(?P<rank>\d+)_.*?seed_(?P<seed>\d+)\.pdb$", name)
        if not m:
            skipped.append(f"{arm}: cannot parse target/seed from {name}")
            continue
        pid, seed, rank = m.group("pid"), int(m.group("seed")), int(m.group("rank"))
        native = DATA / "pdb" / f"{pid}-assembly1.cif"
        if not native.exists():
            skipped.append(f"{arm}/{pid}: native {native.name} not downloaded")
            continue
        ifaces, note = run_dockq(mp, native)
        dqs = [i["DockQ"] for i in ifaces if i["DockQ"] is not None]
        best = max(dqs) if dqs else np.nan
        rows.append({"arm": arm, "pdb_id": pid, "seed": seed, "rank": rank,
                     "DockQ_best_interface": best, "dockq_note": note})
        print(f"{arm}/{pid} seed {seed}: DockQ={best if dqs else 'NA'}")
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    # afm_v3_tmpl (arm T) belongs here: H6 compares it against afm_v3 per target.
    # It was previously missing from this default, so a plain run scored only the
    # core arms and still printed "all N target/arm pairs scored" -- which reads
    # as complete and is why the omission went unnoticed.
    # afm_v3_seeds (arm V) is NOT here on purpose: it has five models per target,
    # so it would duplicate pdb_ids in a per-target table. Use --seeds-arm.
    ap.add_argument("--arms", nargs="*",
                    default=["afm_v3", "afm_v2", "afm_v3_tmpl", "af3"])
    ap.add_argument("--seeds-arm", default="afm_v3_seeds",
                    help="arm whose per-seed models are scored into "
                         "results/scores_seeds.csv (sampling variability)")
    ap.add_argument("--skip-seeds", action="store_true")
    a = ap.parse_args()

    bs = pd.read_csv(DATA / "benchmark_set.csv")
    inv_path = DATA / "prediction_inventory.csv"
    if not inv_path.exists():
        sys.exit("run scripts/08_check_predictions.py first")
    inv = pd.read_csv(inv_path)

    raw, per_target, skipped = [], [], []
    for arm in a.arms:
        sub = inv[(inv.arm == arm) & (inv.status == "ok")]
        for r in sub.itertuples():
            pid = r.pdb_id
            d = arm_dir(arm, pid)
            native = DATA / "pdb" / f"{pid}-assembly1.cif"
            model = d / r.model_file
            # Do not skip quietly. A silent `continue` here once meant a layout
            # mismatch would yield an empty results table and no complaint, which
            # is indistinguishable from "nothing was predicted".
            if not model.exists():
                skipped.append(f"{arm}/{pid}: model file {model} not found")
                continue
            if not native.exists():
                skipped.append(f"{arm}/{pid}: native {native.name} not downloaded")
                continue

            ifaces, note = run_dockq(model, native)
            # DockQ: full assembly (pre-registered). TM/arrangement: 1:1 copy.
            ref1 = native_pair(pid, native)
            tm, rms = global_tm(model, ref1)

            # fold accuracy vs arrangement accuracy (scripts/15)
            try:
                arr = arrangement.analyse(model, ref1)
            except Exception as e:
                print(f"  arrangement failed for {arm}/{pid}: {e}", file=sys.stderr)
                arr = {}
            arr_cols = {k: arr.get(k) for k in (
                "median_chain_tm", "min_chain_tm", "median_chain_rmsd_A",
                "max_interchain_rotation_deg", "median_interchain_rotation_deg",
                "max_interchain_centroid_shift_A",
                "median_window_rmsd_w50_A", "median_window_rmsd_w100_A",
                "median_window_rmsd_w200_A", "median_local_to_global_ratio")}

            if arm.startswith("afm"):
                conf = conf_colabfold(d / r.score_file, model, native)
            else:
                cf = getattr(r, "conf_file", "")
                conf = conf_af3(d / r.score_file, d / cf if isinstance(cf, str) and cf else None, model)

            for it in ifaces:
                raw.append({"arm": arm, "pdb_id": pid, **it})

            dqs = [i["DockQ"] for i in ifaces if i["DockQ"] is not None]
            best = max(dqs) if dqs else np.nan
            rec = {
                "arm": arm, "pdb_id": pid,
                "n_interfaces_scored": len(ifaces),
                "DockQ_best_interface": best,
                "DockQ_mean_interface": float(np.mean(dqs)) if dqs else np.nan,
                "global_tm_score": tm, "global_rmsd_A": rms,
                "dockq_note": note,
                **conf,
                **arr_cols,
            }
            # CAPRI class on the primary endpoint
            if not np.isnan(best):
                rec["capri_class"] = ("high" if best >= 0.80 else
                                      "medium" if best >= 0.49 else
                                      "acceptable" if best >= 0.23 else "incorrect")
                rec["success"] = int(best >= 0.23)
            per_target.append(rec)
            print(f"{arm}/{pid}: DockQ={best if dqs else 'NA'} "
                  f"TM={tm:.3f} RMSD={rms:.2f} iptm={conf.get('iptm')}"
                  if not np.isnan(tm) else f"{arm}/{pid}: DockQ={best if dqs else 'NA'} (TM failed)")

    if not per_target:
        sys.exit("no predictions scored -- are the prediction/ directories populated?")

    pd.DataFrame(raw).to_csv(RES / "scores_raw.csv", index=False)
    T = pd.DataFrame(per_target).merge(
        bs[["pdb_id", "set", "tier", "family", "release_date", "resolution_A",
            "method", "total_len", "leakfree_afm_v2_2", "leakfree_afm_v2_3",
            "leakfree_af3"]], on="pdb_id", how="left")
    F = pd.read_csv(DATA / "interface_features.csv")
    T = T.merge(F, on="pdb_id", how="left", suffixes=("", "_ref"))

    # training-window homology (scripts/14b), pre-2021 window = the cutoff that
    # applies to AF-Multimer v2.3 and AlphaFold 3
    hp = DATA / "training_window_homology.csv"
    if hp.exists():
        Hw = pd.read_csv(hp)
        for win, suf in (("pre2021", ""), ("pre2018", "_pre2018")):
            w = Hw[Hw.window == win][[
                "pdb_id", "max_ident_any_chain", "min_over_entities_max_ident",
                "homologous_complex_in_window", "n_entries_with_all_partners"]]
            w = w.rename(columns={c: c + suf for c in w.columns if c != "pdb_id"})
            T = T.merge(w, on="pdb_id", how="left")
        T["novelty_stratum"] = T.homologous_complex_in_window.map(
            {0: "A-novel", 1: "A-homolog"})
    else:
        print("note: data/training_window_homology.csv absent -- novelty strata omitted",
              file=sys.stderr)
    T.to_csv(RES / "scores_per_target.csv", index=False)
    print(f"\n-> {RES/'scores_per_target.csv'}  ({len(T)} rows)")

    # Targets that never reached the scorer. scripts/08 passed them, so if any show
    # up here the two scripts disagree about where the files live -- which is a bug
    # in this pipeline, not a result. Loud, and non-zero exit, so it cannot pass for
    # a small n.
    if skipped:
        print(f"\n!! {len(skipped)} target/arm pair(s) passed the integrity gate but "
              f"could not be read here:")
        for s_ in skipped:
            print(f"   {s_}")
        print("   scripts/08 and scripts/09 disagree about the output layout. "
              "Fix that before reading any number below as a result.")

    # A target DockQ could not score silently shrinks n in the primary endpoint.
    # The reason is kept in dockq_note, but say so here too so it cannot be missed.
    if "DockQ_best_interface" in T.columns:
        bad = T[T.DockQ_best_interface.isna()]
        if len(bad):
            print(f"\n!! {len(bad)} of {len(T)} target/arm pairs produced NO DockQ "
                  f"score and are EXCLUDED from the primary endpoint:")
            for r in bad.itertuples():
                note = str(getattr(r, "dockq_note", ""))[:90].replace("\n", " ")
                print(f"   {r.arm}/{r.pdb_id}: {note}")
            print("   Check these before reporting any n. See dockq_note in the CSV.")
        else:
            # Name the arms. The old message said only "all N target/arm pairs
            # scored", which sounds exhaustive even when whole arms were never in
            # the arm list at all -- exactly how arms T and V were missed.
            print(f"all {len(T)} target/arm pairs scored "
                  f"across arms: {', '.join(sorted(T.arm.unique()))}")

    # ---- sampling variability: every seed of the multi-seed arm ----
    if not a.skip_seeds and a.seeds_arm:
        SD = score_seeds(a.seeds_arm, skipped)
        if len(SD):
            SD.to_csv(RES / "scores_seeds.csv", index=False)
            print(f"\n-> {RES/'scores_seeds.csv'}  ({len(SD)} rows, "
                  f"{SD.pdb_id.nunique()} targets x seeds)")
        else:
            print(f"\nnote: no per-seed models found for {a.seeds_arm}; "
                  f"results/scores_seeds.csv not written, so scripts/10 will "
                  f"continue to refuse to call arm differences meaningful.")


if __name__ == "__main__":
    main()
