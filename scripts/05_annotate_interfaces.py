#!/usr/bin/env python3
"""
05_annotate_interfaces.py

Compute, from the real reference coordinates, the structural covariates that the
paper tests as predictors of prediction failure. Nothing here is hand-entered.

Input  : data/benchmark_set.csv, data/pdb/<ID>-assembly1.cif, data/sequences.csv
Output : data/interface_features.csv   -- one row per complex
         data/interface_pairs.csv      -- one row per inter-entity chain pair

Per complex we report, for the LARGEST inter-entity interface in biological
assembly 1:
  n_interface_residues     heavy-atom contact < CONTACT_CUTOFF across the pair
  n_contacts               heavy-atom pairs < CONTACT_CUTOFF
  interface_area_A2        BSA = (SASA_a + SASA_b - SASA_ab) / 2, Shrake-Rupley
  glycan_at_interface      a sugar residue contacting >=1 interface residue
  glycan_bridging          a sugar residue contacting interface residues on BOTH chains
  frac_unresolved_*        SEQRES residues with no coordinates (disorder proxy)
  n_chain_breaks_*         gaps in the resolved residue numbering (linker proxy)
  n_chains_in_assembly     assembly 1 chain count (higher-order assembly proxy)
  stoichiometry            entity_id:copies, sorted
"""
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import gemmi
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PDBDIR = DATA / "pdb"

CONTACT_CUTOFF = 5.0     # A, heavy atom
SASA_PROBE = 1.4

GLYCANS = {
    "NAG", "NDG", "BMA", "MAN", "BGC", "GLC", "GAL", "GLA", "FUC", "FUL",
    "SIA", "NGA", "XYS", "XYP", "A2G", "RIB", "GCU", "IDS", "SGN", "MBG",
}
WATER = {"HOH", "DOD", "WAT"}


def load(pid):
    p = PDBDIR / f"{pid}-assembly1.cif"
    if not p.exists():
        p = PDBDIR / f"{pid}.cif"
    st = gemmi.read_structure(str(p))
    st.setup_entities()
    st.remove_alternative_conformations()
    st.remove_hydrogens()
    return st


def subchain_entity_map(st):
    """chain-name -> entity id, using gemmi's subchain/entity bookkeeping."""
    m = {}
    for ent in st.entities:
        for sub in ent.subchains:
            m[sub] = ent.name
    return m


def heavy_atoms(res):
    return [a for a in res if a.element != gemmi.Element("H")]


def chain_tables(model, ent_map):
    """Return dict: chain_key -> {'polymer':[(res, atoms)], 'sugars':[...], 'entity':id}"""
    out = {}
    for ch in model:
        poly, sugars = [], []
        ents = set()
        for res in ch:
            if res.name in WATER:
                continue
            ats = heavy_atoms(res)
            if not ats:
                continue
            info = gemmi.find_tabulated_residue(res.name)
            is_aa = info.is_amino_acid() if info else False
            if is_aa:
                poly.append((res, ats))
            elif res.name in GLYCANS:
                sugars.append((res, ats))
            sub = res.subchain
            if sub in ent_map:
                ents.add(ent_map[sub])
        if poly or sugars:
            out[ch.name] = {"polymer": poly, "sugars": sugars,
                            "entity": sorted(ents)[0] if ents else "?"}
    return out


def contacts(atoms_a, atoms_b, cutoff=CONTACT_CUTOFF):
    """Return (n_contacts, set of residue keys on a, set on b)."""
    if not atoms_a or not atoms_b:
        return 0, set(), set()
    A = np.array([[a.pos.x, a.pos.y, a.pos.z] for _, ats in atoms_a for a in ats])
    B = np.array([[a.pos.x, a.pos.y, a.pos.z] for _, ats in atoms_b for a in ats])
    ia = np.concatenate([[i] * len(ats) for i, (_, ats) in enumerate(atoms_a)])
    ib = np.concatenate([[i] * len(ats) for i, (_, ats) in enumerate(atoms_b)])
    n, ra, rb = 0, set(), set()
    # block the distance matrix so memory stays bounded for large assemblies
    for s in range(0, len(A), 4000):
        blk = A[s:s + 4000]
        d2 = ((blk[:, None, :] - B[None, :, :]) ** 2).sum(-1)
        hit = d2 < cutoff ** 2
        n += int(hit.sum())
        ii, jj = np.nonzero(hit)
        ra.update(ia[s:s + 4000][ii].tolist())
        rb.update(ib[jj].tolist())
    return n, ra, rb




def shrake_rupley(atom_lists, n_points=200):
    """Self-contained Shrake-Rupley; avoids depending on gemmi API specifics."""
    radii = {"C": 1.70, "N": 1.55, "O": 1.52, "S": 1.80, "P": 1.80,
             "SE": 1.90, "F": 1.47, "CL": 1.75, "BR": 1.85, "I": 1.98,
             "MG": 1.73, "ZN": 1.39, "CA": 1.95, "NA": 2.27, "K": 2.75}
    coords, rads = [], []
    for lst in atom_lists:
        for _, ats in lst:
            for a in ats:
                coords.append([a.pos.x, a.pos.y, a.pos.z])
                rads.append(radii.get(a.element.name.upper(), 1.70))
    if not coords:
        return 0.0
    X = np.asarray(coords)
    R = np.asarray(rads) + SASA_PROBE

    # golden-spiral sphere points
    k = np.arange(n_points) + 0.5
    phi = np.arccos(1 - 2 * k / n_points)
    theta = np.pi * (1 + 5 ** 0.5) * k
    S = np.stack([np.cos(theta) * np.sin(phi),
                  np.sin(theta) * np.sin(phi),
                  np.cos(phi)], axis=1)

    total = 0.0
    maxr = R.max()
    for i in range(len(X)):
        d = np.linalg.norm(X - X[i], axis=1)
        nb = np.nonzero((d < R[i] + maxr) & (d > 0))[0]
        pts = X[i] + R[i] * S
        if len(nb):
            dd = np.linalg.norm(pts[:, None, :] - X[nb][None, :, :], axis=-1)
            acc = (dd >= R[nb][None, :]).all(axis=1)
        else:
            acc = np.ones(n_points, bool)
        total += 4 * np.pi * R[i] ** 2 * acc.mean()
    return float(total)


def main():
    bs = pd.read_csv(DATA / "benchmark_set.csv")
    seqs = pd.read_csv(DATA / "sequences.csv")
    seqlen = {(r.pdb_id, str(r.entity_id).split("_")[-1]): r.length
              for r in seqs.itertuples()}

    rows, pairs = [], []
    for pid in bs.pdb_id:
        try:
            st = load(pid)
        except Exception as e:
            print(f"{pid}: PARSE FAIL {e}", file=sys.stderr)
            continue
        model = st[0]
        ent_map = subchain_entity_map(st)
        ct = chain_tables(model, ent_map)
        polych = {k: v for k, v in ct.items() if v["polymer"]}

        # ---- all inter-entity chain pairs, pick the largest ----
        best = None
        for a, b in combinations(sorted(polych), 2):
            if polych[a]["entity"] == polych[b]["entity"]:
                continue        # homotypic; the paper scores the heterotypic interface
            n, ra, rb = contacts(polych[a]["polymer"], polych[b]["polymer"])
            if n == 0:
                continue
            pairs.append({"pdb_id": pid, "chain_a": a, "chain_b": b,
                          "entity_a": polych[a]["entity"], "entity_b": polych[b]["entity"],
                          "n_contacts": n,
                          "n_iface_res_a": len(ra), "n_iface_res_b": len(rb)})
            if best is None or n > best["n_contacts"]:
                best = {"chain_a": a, "chain_b": b, "n_contacts": n,
                        "ra": ra, "rb": rb}

        rec = {"pdb_id": pid, "n_chains_in_assembly": len(polych)}
        stoich = defaultdict(int)
        for v in polych.values():
            stoich[v["entity"]] += 1
        rec["stoichiometry"] = ";".join(f"{k}:{v}" for k, v in sorted(stoich.items()))
        rec["n_glycan_residues_total"] = sum(len(v["sugars"]) for v in ct.values())

        if best is None:
            rec.update({"interface_found": False})
            rows.append(rec)
            print(f"{pid}: no hetero interface in assembly 1", file=sys.stderr)
            continue

        A, B = polych[best["chain_a"]], polych[best["chain_b"]]
        n_if = len(best["ra"]) + len(best["rb"])

        # ---- buried surface area ----
        sa = shrake_rupley([A["polymer"]])
        sb = shrake_rupley([B["polymer"]])
        sab = shrake_rupley([A["polymer"], B["polymer"]])
        bsa = (sa + sb - sab) / 2.0

        # ---- glycans at / bridging the interface ----
        iface_a = [A["polymer"][i] for i in sorted(best["ra"])]
        iface_b = [B["polymer"][i] for i in sorted(best["rb"])]
        all_sugars = [s for v in ct.values() for s in v["sugars"]]
        g_at, g_bridge = 0, 0
        for sres, sats in all_sugars:
            na, _, _ = contacts([(sres, sats)], iface_a)
            nb, _, _ = contacts([(sres, sats)], iface_b)
            if na or nb:
                g_at += 1
            if na and nb:
                g_bridge += 1

        # ---- disorder / linker proxies ----
        def gaps(lst):
            nums = sorted(r.seqid.num for r, _ in lst)
            return sum(1 for x, y in zip(nums, nums[1:]) if y - x > 1)

        def unresolved(chain_info, lst):
            full = seqlen.get((pid, chain_info["entity"]))
            if not full:
                return float("nan")
            return max(0.0, 1.0 - len(lst) / full)

        rec.update({
            "interface_found": True,
            "chain_a": best["chain_a"], "chain_b": best["chain_b"],
            "entity_a": A["entity"], "entity_b": B["entity"],
            "n_contacts": best["n_contacts"],
            "n_interface_residues": n_if,
            "n_iface_res_a": len(best["ra"]), "n_iface_res_b": len(best["rb"]),
            "interface_area_A2": round(bsa, 1),
            "sasa_a_A2": round(sa, 1), "sasa_b_A2": round(sb, 1),
            "glycan_at_interface": int(g_at > 0),
            "n_glycan_at_interface": g_at,
            "glycan_bridging_interface": int(g_bridge > 0),
            "n_res_resolved_a": len(A["polymer"]), "n_res_resolved_b": len(B["polymer"]),
            "frac_unresolved_a": round(unresolved(A, A["polymer"]), 3),
            "frac_unresolved_b": round(unresolved(B, B["polymer"]), 3),
            "n_chain_breaks_a": gaps(A["polymer"]), "n_chain_breaks_b": gaps(B["polymer"]),
        })
        rows.append(rec)
        print(f"{pid}: {best['chain_a']}/{best['chain_b']}  "
              f"{n_if} iface res, {rec['interface_area_A2']} A^2, "
              f"glycan_at_iface={g_at}, bridging={g_bridge}")

    F = pd.DataFrame(rows)
    F.to_csv(DATA / "interface_features.csv", index=False)
    pd.DataFrame(pairs).to_csv(DATA / "interface_pairs.csv", index=False)
    print(f"\n-> {DATA/'interface_features.csv'}  ({len(F)} complexes)")


if __name__ == "__main__":
    main()
