#!/usr/bin/env python3
"""
15_arrangement_error.py

Separate *fold accuracy* from *arrangement accuracy*.

The H1 claim -- "the interface is right but the molecule is wrong" -- is open to the
objection that DockQ is interface-local by construction and so will always exceed a
global measure when domains are misplaced, making the dissociation definitional rather
than observed. This script removes that objection by measuring arrangement directly.

For a model and its reference:

  per-chain fold accuracy
      superpose each model chain onto its native counterpart ALONE
      -> chain_rmsd, chain_tm.  High values mean the fold itself is right.

  inter-chain arrangement error
      superpose on chain A only, apply that transform to the whole model, then ask
      what rigid-body motion still remains to bring model chain B onto native chain B
      -> rotation in degrees and centroid displacement in Angstrom.
      Zero means the relative placement is perfect. This is independent of how well
      either chain is folded.

  within-chain multi-scale fit
      the same question inside one chain, which is the mechanism the paper
      hypothesises (compact domains strung on flexible linkers). Rather than commit to
      a domain definition, each chain is fitted in sliding windows of several lengths:
      if short windows superpose well while the whole chain does not, the local
      structure is right and its internal arrangement is wrong. This needs no domain
      assignment and no tunable quality threshold -- the window lengths are declared,
      not fitted, and the full sweep is reported.

      (A recursive spectral domain parser is retained in `spectral_domains` but is NOT
      used for any reported quantity. On this benchmark it behaved inconsistently --
      it left 8G81's 539-residue multi-LNS-domain ectodomain unsplit while splitting
      other chains asymmetrically -- and the only way to improve it was to tune its
      split-quality threshold, which would make the result a function of the chosen
      parameter. It is kept for transparency, and the window analysis replaces it.)

The headline quantity for H1 is the pair (median per-chain TM, median inter-chain
rotation). "Folds right, arrangement wrong" is then a statement about two independent
measurements, not about one metric being more local than another.

Usage (standalone, for validation):
    .venv/bin/python scripts/15_arrangement_error.py --self-test

Normally imported by scripts/09_score_predictions.py.
"""
import argparse
import sys
from itertools import combinations
from pathlib import Path

import gemmi
import numpy as np

ROOT = Path(__file__).resolve().parent.parent

CONTACT_A = 8.0          # Calpha contact cutoff for the domain graph
MIN_DOMAIN = 40          # residues; below this a fragment is not called a domain
MAX_DOMAINS = 6
SPLIT_QUALITY = 0.08     # (spectral parser only; not used for reported quantities)

# Declared, not fitted. Chosen to bracket a typical Ig/LNS/FN3 domain (~90-180 aa)
# from below and above; the whole sweep is reported so the conclusion can be checked
# at every scale rather than at one chosen one.
WINDOWS = (50, 100, 200)


# --------------------------------------------------------------------- geometry
def kabsch(P, Q):
    """Rotation R and translation t minimising |R@P.T + t - Q.T|. P,Q are (N,3)."""
    pc, qc = P.mean(0), Q.mean(0)
    H = (P - pc).T @ (Q - qc)
    U, S, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    D = np.diag([1.0, 1.0, d])
    R = Vt.T @ D @ U.T
    t = qc - R @ pc
    return R, t


def apply_rt(X, R, t):
    return (R @ X.T).T + t


def rmsd(A, B):
    return float(np.sqrt(((A - B) ** 2).sum(1).mean()))


def rot_angle_deg(R):
    c = (np.trace(R) - 1.0) / 2.0
    return float(np.degrees(np.arccos(np.clip(c, -1.0, 1.0))))


def tm_score(model_xyz, native_xyz):
    """TM-score of an already-corresponding pair, normalised by native length."""
    L = len(native_xyz)
    if L < 3:
        return float("nan")
    d0 = 1.24 * (L - 15) ** (1 / 3) - 1.8 if L > 15 else 0.5
    d0 = max(d0, 0.5)
    R, t = kabsch(model_xyz, native_xyz)
    d = np.linalg.norm(apply_rt(model_xyz, R, t) - native_xyz, axis=1)
    return float((1.0 / (1.0 + (d / d0) ** 2)).sum() / L)


# --------------------------------------------------------------- structure input
AA3 = None


def chain_ca(path):
    """{chain_name: (sequence_str, {seqid: xyz}, [ordered seqids])} for amino acids."""
    st = gemmi.read_structure(str(path))
    st.setup_entities()
    st.remove_alternative_conformations()
    st.remove_hydrogens()
    out = {}
    for ch in st[0]:
        seq, pos, ids = [], {}, []
        for r in ch:
            info = gemmi.find_tabulated_residue(r.name)
            if not (info and info.is_amino_acid()):
                continue
            a = r.find_atom("CA", "*")
            if a is None:
                continue
            seq.append(info.one_letter_code.upper())
            pos[r.seqid.num] = np.array([a.pos.x, a.pos.y, a.pos.z])
            ids.append(r.seqid.num)
        if len(ids) >= 10:
            out[ch.name] = ("".join(seq), pos, ids)
    return out


def align_chains(seq_a, ids_a, seq_b, ids_b):
    """Global alignment of two chain sequences; returns paired (idA, idB) lists."""
    from Bio import Align
    al = Align.PairwiseAligner()
    al.mode = "global"
    al.open_gap_score = -11
    al.extend_gap_score = -1
    al.substitution_matrix = Align.substitution_matrices.load("BLOSUM62")
    try:
        aln = al.align(seq_a, seq_b)[0]
    except Exception:
        return [], []
    pa, pb = [], []
    for (s1, e1), (s2, e2) in zip(aln.aligned[0], aln.aligned[1]):
        for k in range(e1 - s1):
            pa.append(ids_a[s1 + k])
            pb.append(ids_b[s2 + k])
    return pa, pb


def match_chains(model, native):
    """Greedy best-identity pairing of model chains to native chains."""
    from Bio import Align
    al = Align.PairwiseAligner()
    al.mode = "global"
    al.open_gap_score = -11
    al.extend_gap_score = -1
    al.substitution_matrix = Align.substitution_matrices.load("BLOSUM62")

    scores = {}
    for mc, (ms, _, _) in model.items():
        for nc, (ns, _, _) in native.items():
            try:
                scores[(mc, nc)] = al.score(ms, ns) / max(len(ms), len(ns))
            except Exception:
                scores[(mc, nc)] = -1e9
    pairs, used_m, used_n = [], set(), set()
    for (mc, nc), _ in sorted(scores.items(), key=lambda kv: -kv[1]):
        if mc in used_m or nc in used_n:
            continue
        pairs.append((mc, nc))
        used_m.add(mc)
        used_n.add(nc)
    return pairs


# ----------------------------------------------------------------- domain parsing
def spectral_domains(xyz, ids):
    """Recursive spectral partition of the Calpha contact graph.

    Reproducible and self-contained; it is an approximation to a curated domain
    assignment (CATH/SCOP) and is reported as such. Returns a list of id-lists.
    """
    def split(idx):
        if len(idx) < 2 * MIN_DOMAIN:
            return None
        X = xyz[idx]
        D = np.linalg.norm(X[:, None, :] - X[None, :, :], axis=-1)
        seq_sep = np.abs(np.subtract.outer(np.arange(len(idx)), np.arange(len(idx))))
        A = ((D < CONTACT_A) & (seq_sep > 2)).astype(float)
        if A.sum() == 0:
            return None
        d = A.sum(1)
        d[d == 0] = 1e-9
        L = np.diag(d) - A
        Dm = np.diag(1.0 / np.sqrt(d))
        try:
            w, v = np.linalg.eigh(Dm @ L @ Dm)
        except np.linalg.LinAlgError:
            return None
        f = v[:, 1] if v.shape[1] > 1 else None
        if f is None:
            return None
        order = np.argsort(f)
        best = None
        # contiguous-in-Fiedler-order cut, which for chains yields compact domains
        for c in range(MIN_DOMAIN, len(idx) - MIN_DOMAIN):
            g1, g2 = order[:c], order[c:]
            inter = A[np.ix_(g1, g2)].sum()
            intra = min(A[np.ix_(g1, g1)].sum(), A[np.ix_(g2, g2)].sum()) / 2 + 1e-9
            q = inter / intra
            if best is None or q < best[0]:
                best = (q, g1, g2)
        if best is None or best[0] > SPLIT_QUALITY:
            return None
        return [idx[best[1]], idx[best[2]]]

    groups = [np.arange(len(ids))]
    changed = True
    while changed and len(groups) < MAX_DOMAINS:
        changed = False
        for i, g in enumerate(groups):
            s = split(g)
            if s:
                groups = groups[:i] + s + groups[i + 1:]
                changed = True
                break
    return [[ids[j] for j in sorted(g)] for g in groups]


# ----------------------------------------------------------------------- analysis
def analyse(model_path, native_path, want_domains=True):
    model, native = chain_ca(model_path), chain_ca(native_path)
    if not model or not native:
        return {}
    pairs = match_chains(model, native)
    if len(pairs) < 1:
        return {}

    per_chain, corr = [], {}
    for mc, nc in pairs:
        ms, mpos, mids = model[mc]
        ns, npos, nids = native[nc]
        raw_a, raw_b = align_chains(ms, mids, ns, nids)
        kept = [(a, b) for a, b in zip(raw_a, raw_b) if a in mpos and b in npos]
        pa = [a for a, _ in kept]
        pb = [b for _, b in kept]
        if len(pa) < 10:
            continue
        M = np.array([mpos[i] for i in pa])
        N = np.array([npos[i] for i in pb])
        R, t = kabsch(M, N)
        per_chain.append({
            "model_chain": mc, "native_chain": nc, "n_aligned": len(pa),
            "chain_rmsd_A": round(rmsd(apply_rt(M, R, t), N), 3),
            "chain_tm": round(tm_score(M, N), 4),
        })
        corr[(mc, nc)] = (M, N)

    res = {"per_chain": per_chain}
    if not per_chain:
        return res

    res["median_chain_tm"] = float(np.median([c["chain_tm"] for c in per_chain]))
    res["median_chain_rmsd_A"] = float(np.median([c["chain_rmsd_A"] for c in per_chain]))
    res["min_chain_tm"] = float(min(c["chain_tm"] for c in per_chain))

    # ---- inter-chain arrangement ----
    inter = []
    keys = list(corr)
    for (a, b) in combinations(range(len(keys)), 2):
        (Ma, Na), (Mb, Nb) = corr[keys[a]], corr[keys[b]]
        Ra, ta = kabsch(Ma, Na)                 # superpose on chain a only
        Mb2 = apply_rt(Mb, Ra, ta)              # move the whole model with it
        Rb, tb = kabsch(Mb2, Nb)                # what motion is still needed for b
        inter.append({
            "chain_pair": f"{keys[a][0]}/{keys[b][0]}",
            "rotation_deg": round(rot_angle_deg(Rb), 2),
            "centroid_shift_A": round(float(np.linalg.norm(Mb2.mean(0) - Nb.mean(0))), 2),
            "rmsd_after_partner_superposition_A": round(rmsd(Mb2, Nb), 2),
        })
    if inter:
        res["interchain"] = inter
        res["max_interchain_rotation_deg"] = max(i["rotation_deg"] for i in inter)
        res["median_interchain_rotation_deg"] = float(
            np.median([i["rotation_deg"] for i in inter]))
        res["max_interchain_centroid_shift_A"] = max(i["centroid_shift_A"] for i in inter)

    # ---- within-chain multi-scale fit ----
    if want_domains:
        win_rows = []
        for (mc, nc), (M, N) in corr.items():
            L = len(N)
            whole = rmsd(apply_rt(M, *kabsch(M, N)), N)
            row = {"chain": mc, "length": L, "whole_chain_rmsd_A": round(whole, 2)}
            for w in WINDOWS:
                if L < w + 10:
                    continue
                step = max(1, w // 2)
                vals = []
                for s in range(0, L - w + 1, step):
                    Mi, Ni = M[s:s + w], N[s:s + w]
                    vals.append(rmsd(apply_rt(Mi, *kabsch(Mi, Ni)), Ni))
                if vals:
                    row[f"median_rmsd_w{w}_A"] = round(float(np.median(vals)), 2)
                    row[f"n_windows_w{w}"] = len(vals)
            # how much of the chain's misfit is internal arrangement rather than fold:
            # the smallest window that still fits well tells you the scale of the error
            smallest = min(WINDOWS)
            k = f"median_rmsd_w{smallest}_A"
            if k in row and whole > 0:
                row["local_to_global_rmsd_ratio"] = round(row[k] / whole, 3)
            win_rows.append(row)
        if win_rows:
            res["windows"] = win_rows
            for w in WINDOWS:
                ks = [r[f"median_rmsd_w{w}_A"] for r in win_rows
                      if f"median_rmsd_w{w}_A" in r]
                if ks:
                    res[f"median_window_rmsd_w{w}_A"] = float(np.median(ks))
            rs = [r["local_to_global_rmsd_ratio"] for r in win_rows
                  if "local_to_global_rmsd_ratio" in r]
            if rs:
                res["median_local_to_global_ratio"] = float(np.median(rs))
    return res


# --------------------------------------------------------------------- self test
def self_test(collect=None):
    """Rotate one chain of a reference by a known angle and check we recover it.

    If `collect` is a dict it is filled with the computed rows, so a figure can be
    drawn from the same numbers this test asserts on rather than from values typed
    in by hand somewhere else.
    """
    if collect is not None:
        collect.setdefault("rotation", [])
        collect.setdefault("bend", [])
    import tempfile
    native = ROOT / "data" / "pdb" / "7MRK-assembly1.cif"
    if not native.exists():
        sys.exit("need data/pdb/7MRK-assembly1.cif -- run scripts/04 first")

    print("inter-chain arrangement recovery (chain B rotated about its own centroid)\n")
    print(f"{'applied':>9} {'recovered':>10} {'err':>7} {'chainTM A':>10} {'chainTM B':>10}")
    ok = True
    for deg in [0, 5, 15, 45, 90]:
        st = gemmi.read_structure(str(native))
        st.setup_entities()
        st.remove_ligands_and_waters()
        st.remove_hydrogens()
        ch = st[0][1]
        pts = [a.pos for r in ch for a in r]
        c = np.mean([[p.x, p.y, p.z] for p in pts], axis=0)
        th = np.radians(deg)
        R = np.array([[np.cos(th), -np.sin(th), 0],
                      [np.sin(th), np.cos(th), 0],
                      [0, 0, 1.0]])
        for r in ch:
            for a in r:
                v = np.array([a.pos.x, a.pos.y, a.pos.z]) - c
                v = R @ v + c
                a.pos = gemmi.Position(*v)
        with tempfile.NamedTemporaryFile(suffix=".pdb", delete=False) as t:
            p = Path(t.name)
        st.write_pdb(str(p))

        r = analyse(p, native, want_domains=False)
        rec = r.get("max_interchain_rotation_deg", float("nan"))
        tms = sorted(c["chain_tm"] for c in r["per_chain"])
        err = abs(rec - deg)
        ok &= err < 1.0
        print(f"{deg:>9}° {rec:>9.2f}° {err:>6.2f}° {tms[-1]:>10.4f} {tms[0]:>10.4f}")
        if collect is not None:
            collect["rotation"].append({"applied_deg": deg, "recovered_deg": rec,
                                        "err_deg": err, "chain_tm_max": tms[-1],
                                        "chain_tm_min": tms[0]})
        p.unlink(missing_ok=True)

    print(f"\nrotation recovery: {'PASS' if ok else 'FAIL'} "
          f"(per-chain TM stays ~1.0 throughout, which is the point: "
          f"the folds are perfect while the arrangement is wrong)")

    # ---- hinge test: bend one chain in the middle, check the window analysis ----
    nat2 = ROOT / "data" / "pdb" / "9OUA-assembly1.cif"
    ok2 = True
    if nat2.exists():
        print("\n\nwithin-chain hinge bend (C-terminal half rotated about the hinge)\n")
        print(f"{'bend':>6} {'whole-chain':>12} {'w50':>8} {'w100':>8} {'w200':>8} "
              f"{'local/global':>13}")
        for deg in [0, 10, 30, 60]:
            st = gemmi.read_structure(str(nat2))
            st.setup_entities()
            st.remove_ligands_and_waters()
            st.remove_hydrogens()
            ch = st[0][0]
            res = [r for r in ch]
            half = len(res) // 2
            hinge = res[half].find_atom("CA", "*")
            if hinge is None:
                break
            h = np.array([hinge.pos.x, hinge.pos.y, hinge.pos.z])
            th = np.radians(deg)
            R = np.array([[1.0, 0, 0],
                          [0, np.cos(th), -np.sin(th)],
                          [0, np.sin(th), np.cos(th)]])
            for r in res[half:]:
                for a in r:
                    v = R @ (np.array([a.pos.x, a.pos.y, a.pos.z]) - h) + h
                    a.pos = gemmi.Position(*v)
            with tempfile.NamedTemporaryFile(suffix=".pdb", delete=False) as t:
                p = Path(t.name)
            st.write_pdb(str(p))
            r = analyse(p, nat2, want_domains=True)
            w = next((x for x in r.get("windows", []) if x["length"] > 300), None)
            if w:
                print(f"{deg:>5}° {w['whole_chain_rmsd_A']:>11.2f}A "
                      f"{w.get('median_rmsd_w50_A', float('nan')):>7.2f}A "
                      f"{w.get('median_rmsd_w100_A', float('nan')):>7.2f}A "
                      f"{w.get('median_rmsd_w200_A', float('nan')):>7.2f}A "
                      f"{w.get('local_to_global_rmsd_ratio', float('nan')):>13.3f}")
                if collect is not None:
                    collect["bend"].append({
                        "bend_deg": deg,
                        "whole_chain_rmsd_A": w["whole_chain_rmsd_A"],
                        "w50": w.get("median_rmsd_w50_A", float("nan")),
                        "w100": w.get("median_rmsd_w100_A", float("nan")),
                        "w200": w.get("median_rmsd_w200_A", float("nan"))})
                if deg >= 30 and not (w.get("median_rmsd_w50_A", 9) < 0.5
                                     and w["whole_chain_rmsd_A"] > 3):
                    ok2 = False
            p.unlink(missing_ok=True)
        print(f"\nhinge detection: {'PASS' if ok2 else 'FAIL'} "
              f"(50-residue windows keep fitting at ~0 A while the whole chain does "
              f"not: local structure right, internal arrangement wrong)")
    return 0 if (ok and ok2) else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--model")
    ap.add_argument("--native")
    a = ap.parse_args()
    if a.self_test:
        sys.exit(self_test())
    if a.model and a.native:
        import json
        print(json.dumps(analyse(Path(a.model), Path(a.native)), indent=2))
    else:
        ap.print_help()
