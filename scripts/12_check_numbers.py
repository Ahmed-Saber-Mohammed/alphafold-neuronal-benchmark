#!/usr/bin/env python3
"""
12_check_numbers.py

Phase 5 quality control, part 2: verify that the numbers asserted in the manuscript
still match the data files, and that no placeholder survives.

    .venv/bin/python scripts/12_check_numbers.py

Exit code is non-zero if anything disagrees, so this can gate submission.
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MS = ROOT / "paper" / "MANUSCRIPT.md"
DATA = ROOT / "data"

fail = []


def check(label, claimed, actual):
    ok = claimed == actual
    print(f"{'ok  ' if ok else 'FAIL'} {label}: manuscript says {claimed}, data says {actual}")
    if not ok:
        fail.append(label)


def main():
    text = MS.read_text()

    # ---- placeholders ----
    # MANUSCRIPT.md is the superseded Markdown draft; paper/tex/paper.tex is the
    # submission document. An archived draft is EXPECTED to still carry {{...}}
    # placeholders, so failing on them reports a problem that does not exist --
    # and, worse, it implies this script is guarding the real manuscript. It is
    # not: the .tex numbers are checked by scripts/17_check_tex.py, whose
    # patterns are LaTeX-aware. Say that plainly rather than emit a false FAIL.
    superseded = bool(re.search(r"^\s*>\s*\*\*SUPERSEDED", text, re.M))
    ph = re.findall(r"\{\{[^}]*\}\}", text)
    if ph and superseded:
        print(f"note {len(ph)} placeholder(s) remain in {MS.name}, which is marked "
              f"SUPERSEDED -- expected for an archived draft, not a failure.")
        print("     The submission document is paper/tex/paper.tex; its numbers are "
              "checked by scripts/17_check_tex.py.")
    elif ph:
        print(f"FAIL {len(ph)} unresolved placeholder(s) remain:")
        for p_ in sorted(set(ph)):
            print("       " + p_)
        fail.append("placeholders")
    else:
        print("ok   no {{...}} placeholders remain")

    # ---- dataset numbers ----
    log = pd.read_csv(DATA / "dataset_exclusion_log.csv")
    bs = pd.read_csv(DATA / "benchmark_set.csv")
    feat = pd.read_csv(DATA / "interface_features.csv")
    m = bs.merge(feat, on="pdb_id")

    def claim(pattern):
        hit = re.search(pattern, text)
        return int(hit.group(1).replace(",", "")) if hit else None

    check("candidates screened", claim(r"\*\*([\d,]+) unique candidate entries\*\*"),
          len(log))
    check("candidates excluded", claim(r"\*\*([\d,]+) were excluded\*\*"),
          int((log.verdict == "exclude").sum()))
    check("final set size", claim(r"\*\*(\d+) complexes\*\*"), len(bs))
    check("Set A size", claim(r"Set A \(leakage-free\), n = (\d+)"),
          int((bs["set"] == "A_leakage_free").sum()))
    check("Set B size", claim(r"Set B \(training-overlap control\), n = (\d+)"),
          int((bs["set"] == "B_training_overlap").sum()))
    check("families", claim(r"spanning (\d+) receptor families"), int(bs.family.nunique()))
    WORDS = {"Ten": 10, "Eleven": 11, "Twelve": 12, "Thirteen": 13, "Fourteen": 14}

    def claim_word(pattern):
        hit = re.search(pattern, text)
        if not hit:
            return None
        v = hit.group(1)
        return WORDS.get(v, int(v) if v.isdigit() else None)

    n_higher = int((m.n_chains_in_assembly > 2).sum())
    check("higher-order assemblies (Methods)",
          claim_word(r"(\w+) of 29 targets have a\nhigher-order"), n_higher)
    check("higher-order assemblies (Results)",
          claim_word(r"(\w+) of 29 have a higher-order"), n_higher)

    # word-form checks
    pairs = [
        ("X-ray count", r"(\d+) X-ray and", int((m.method == "X-RAY DIFFRACTION").sum())),
        ("cryo-EM count", r"and (\d+) cryo-EM structures", int((m.method == "ELECTRON MICROSCOPY").sum())),
        ("interface glycan refs", r"interface in only (\d+) references", int(m.glycan_at_interface.sum())),
        ("glycan bridging refs", r"bridge\nboth partners in (\d+)", int(m.glycan_bridging_interface.sum())),
        ("Set A primary n", r"primary tier \(n = (\d+)\)",
         int(((bs["set"] == "A_leakage_free") & (bs.tier == "primary")).sum())),
    ]
    for label, pat, actual in pairs:
        hit = re.search(pat, text)
        check(label, int(hit.group(1)) if hit else None, actual)

    # ---- training-window homology (scripts/14b) ----
    hp = DATA / "training_window_homology.csv"
    if hp.exists():
        H = pd.read_csv(hp)
        h21 = H[H.window == "pre2021"]
        for label, pat, setname in [
            ("Set A homologous complexes", r"\*\*(\d+) of 14 Set A targets\*\*", "A_leakage_free"),
            ("Set B homologous complexes", r"for \*\*(\d+) of 15 Set B targets\*\*", "B_training_overlap")]:
            t = h21[h21["set"] == setname]
            hit = re.search(pat, text)
            check(label, int(hit.group(1)) if hit else None,
                  int(t.homologous_complex_in_window.sum()))
        for label, pat, setname in [
            ("Set A least-known-chain median", r"\*\*([\d.]+)\*\* in Set A", "A_leakage_free"),
            ("Set B least-known-chain median", r"and \*\*([\d.]+)\*\* in Set B", "B_training_overlap")]:
            t = h21[h21["set"] == setname]
            hit = re.search(pat, text)
            check(label, float(hit.group(1)) if hit else None,
                  round(float(t.min_over_entities_max_ident.median()), 3))
        for label, pat, actual in [
            ("release dates fetched", r"\*\*([\d,]+)\*\* PDB entries released",
             len(pd.read_csv(DATA / "pdbseq" / "entry_release_dates.csv"))),
        ]:
            hit = re.search(pat, text)
            check(label, int(hit.group(1).replace(",", "")) if hit else None, actual)

    # ---- ranges ----
    rng = re.search(r"resolution\n([\d.]+)–([\d.]+) Å", text)
    if rng:
        check("min resolution", float(rng.group(1)), float(m.resolution_A.min()))
        check("max resolution", float(rng.group(2)), float(m.resolution_A.max()))

    # ---- results-section numbers must trace to stats_report ----
    sr = ROOT / "results" / "stats_report.md"
    if not sr.exists():
        print("\nnote: results/stats_report.md absent -- Results numbers cannot be "
              "checked yet. This is expected until predictions are run and scored.")
    else:
        print("\nok   results/stats_report.md present; spot-check Results numbers "
              "against it by hand (automated matching of prose to stats is not reliable)")

    print(f"\n{len(fail)} problem(s)")
    for f in fail:
        print("  - " + f)
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
