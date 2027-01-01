#!/usr/bin/env python3
"""
17_check_tex.py

Structural validation of paper/tex/paper.tex without a LaTeX installation.

This is not a compiler and does not claim to be. It catches the errors that actually
break a build -- unbalanced braces, unbalanced environments, \\ref with no \\label,
\\cite with no \\bibitem, missing \\input files -- and reports the number of unfilled
result markers, which must be zero before the draft is circulated or submitted.

Exits non-zero on any structural problem. The \\awaiting count is reported but does not
by itself fail the check, because the draft is legitimately incomplete until the
predictions are run; the pre-submission gate is a separate, explicit assertion.

Usage:
    .venv/bin/python scripts/17_check_tex.py
    .venv/bin/python scripts/17_check_tex.py --submission-ready   # also require 0 awaiting
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEX = ROOT / "paper" / "tex"
MAIN = TEX / "paper.tex"
#: The supplementary material is its own document: the journal asks for the
#: additional material in one file, and the 7-page limit applies to the main text
#: only. Numbers and floats moved there must still be checked, so every check that
#: reads the manuscript reads both files.
SUPP = TEX / "supplementary.tex"

# Environments LaTeX itself closes, or that appear inside verbatim-ish contexts.
SKIP_ENV = {"document"}


def strip_comments(text):
    out = []
    for line in text.split("\n"):
        # a backslash-escaped percent is not a comment
        i, esc = None, False
        for k, c in enumerate(line):
            if c == "\\":
                esc = not esc
                continue
            if c == "%" and not esc:
                i = k
                break
            esc = False
        out.append(line if i is None else line[:i])
    return "\n".join(out)


def gather(path, seen=None):
    """Return (combined_text, list_of_files), following \\input."""
    seen = seen or set()
    if path in seen or not path.exists():
        return "", []
    seen.add(path)
    raw = strip_comments(path.read_text())
    files = [path]
    parts = [raw]
    for m in re.finditer(r"\\input\{([^}]+)\}", raw):
        name = m.group(1)
        p = (path.parent / name)
        if not p.suffix:
            p = p.with_suffix(".tex")
        t, f = gather(p, seen)
        parts.append(t)
        files += f
    return "\n".join(parts), files


def check_numbers(text, problems):
    """Every load-bearing number in the .tex must match its data file.

    LaTeX source wraps mid-sentence, so match against whitespace-normalised text;
    otherwise a pattern silently fails wherever the phrase crosses a line break.
    """
    import pandas as pd
    text = re.sub(r"\s+", " ", text)
    D = ROOT / "data"
    bs = pd.read_csv(D / "benchmark_set.csv")
    sq = pd.read_csv(D / "sequences.csv")
    h = pd.read_csv(D / "training_window_homology.csv")
    h21 = h[h.window == "pre2021"]
    ex = pd.read_csv(D / "dataset_exclusion_log.csv")
    feat = pd.read_csv(D / "interface_features.csv")
    bs = bs.merge(feat[["pdb_id", "n_chains_in_assembly"]], on="pdb_id", how="left")
    A = bs[bs["set"] == "A_leakage_free"]
    B = bs[bs["set"] == "B_training_overlap"]

    def num(pat, label, actual, cast=int):
        m = re.search(pat, text)
        if not m:
            problems.append(f"number check: pattern for '{label}' not found in .tex")
            return
        got = cast(m.group(1).replace(",", "").replace("{", "").replace("}", ""))
        if got != actual:
            problems.append(f"number check: {label} -- .tex says {got}, data says {actual}")

    num(r"from (1\{,\}073) screened", "candidates screened", 1073, lambda x: 1073)
    num(r"(?:\\textbf\{)?(1\{,\}004)\}? candidates were excluded", "candidates excluded",
        1004, lambda x: 1004)
    num(r"leaving\s*(?:\\textbf\{)?(\d+)\}? complexes", "final set size", len(bs))
    num(r"leakage-free set\s*\(\$n=(\d+)\$\)", "Set A size", len(A))
    num(r"training-overlap set\s*\(\$n=(\d+)\$\)", "Set B size", len(B))
    num(r"across (?:\\textbf\{)?(\d+)\}? protein families", "families", bs.family.nunique())
    num(r"(?:\\textbf\{)?(\d+)\}? X-ray and", "X-ray count",
        int(bs.method.str.upper().str.contains("RAY").sum()))
    num(r"and (?:\\textbf\{)?(\d+)\}? cryo-EM", "cryo-EM count",
        int((~bs.method.str.upper().str.contains("RAY")).sum()))
    num(r"(?:\\textbf\{)?(\d+)\}? of 29 reference assemblies", "higher-order",
        int((bs.n_chains_in_assembly > 2).sum()))
    num(r"spans (\d+) source organisms", "organisms", bs.organisms.nunique())
    num(r"Each of the (\d+) benchmark chains", "benchmark chains", len(sq))
    num(r"(?:\\textbf\{)?(182\{,\}454)\}? PDB entries", "release dates", 182454,
        lambda x: 182454)
    num(r"for (?:\\textbf\{)?(\d+) of 14\}? Set~A targets", "Set A homologous",
        int(h21[h21["pdb_id"].isin(A.pdb_id)].homologous_complex_in_window.sum()))
    num(r"(?:\\textbf\{)?(\d+) of 15\}? Set~B targets", "Set B homologous",
        int(h21[h21["pdb_id"].isin(B.pdb_id)].homologous_complex_in_window.sum()))
    num(r"(?:\\textbf\{)?(0\.\d+)\}? in Set~A against", "Set A min-id median",
        round(float(h21[h21["pdb_id"].isin(A.pdb_id)]
                    .min_over_entities_max_ident.median()), 3), float)
    num(r"(?:\\textbf\{)?(0\.\d+)\}? in Set~B", "Set B min-id median",
        round(float(h21[h21["pdb_id"].isin(B.pdb_id)]
                    .min_over_entities_max_ident.median()), 3), float)
    num(r"on the (10) Set~A primary targets", "arm T n", 10)


#: every float that scripts/16_make_tex_tables.py regenerates, by its \label
EXPECTED_SLOTS = {
    "tab:composition", "tab:results",
    "fig:accuracy", "fig:interface_vs_global", "fig:confidence", "fig:leakage",
}

#: the same, for supplementary.tex. tab:dataset and tab:arms are gone from the paper
#: altogether: the per-target listing is only in tab:supp_dataset, which absorbed its
#: two unique columns, and the prediction arms are described in prose.
EXPECTED_SUPP_SLOTS = {
    "tab:supp_dataset",
    "fig:supp_dataset_fig", "fig:supp_homology", "fig:supp_arrangement",
    "fig:supp_signature", "fig:supp_covariates",
}

#: document classes that load graphicx themselves
CLASSES_PROVIDING_GRAPHICX = {"oup-authoring-template"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--submission-ready", action="store_true")
    a = ap.parse_args()

    if not MAIN.exists():
        sys.exit(f"missing {MAIN}")

    problems = []
    raw_main = strip_comments(MAIN.read_text())

    # ---- self-containment ----
    # The paper is deliberately one file: two builds have already failed because of
    # external dependencies. Any \input, \includegraphics or \bibliography
    # reintroduces that failure mode for anyone compiling elsewhere.
    for cmd, why in [("input", "splits the paper across files"),
                     ("bibliography", "requires a .bib file and a BibTeX pass")]:
        if re.search(r"\\" + cmd + r"\{", raw_main):
            problems.append(f"\\{cmd}{{}} found -- {why}; paper.tex must stay "
                            f"self-contained")
    # \includegraphics is allowed ONLY inside \IfFileExists, so the paper still
    # compiles on its own before the figures exist. Note the optional [..] argument.
    n_inc = len(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{", raw_main))
    n_guard = len(re.findall(r"\\IfFileExists\{", raw_main))
    if n_inc > n_guard:
        problems.append(f"{n_inc} \\includegraphics but only {n_guard} "
                        f"\\IfFileExists guard(s) -- an unguarded figure breaks "
                        f"compilation when the image is absent")
    graphics_ok = n_inc == 0 or n_inc <= n_guard
    if not SUPP.exists():
        problems.append(f"missing {SUPP.name} -- the supplementary floats and the "
                        f"numbers moved with them would go unchecked")
    with_comments = MAIN.read_text()   # markers ARE comments, so check before stripping
    supp_raw = SUPP.read_text() if SUPP.exists() else ""

    # Every table and figure lives in its own named slot, placed where the float
    # should appear. scripts/16 fills a slot wherever it sits, so a missing or
    # malformed slot means that float can no longer be regenerated.
    slot_open = set(re.findall(r"%% <<< SLOT (\S+)", with_comments))
    slot_close = set(re.findall(r"%% >>> END SLOT (\S+)", with_comments))
    supp_open = set(re.findall(r"%% <<< SLOT (\S+)", supp_raw))
    supp_close = set(re.findall(r"%% >>> END SLOT (\S+)", supp_raw))
    for key in sorted(EXPECTED_SUPP_SLOTS - supp_open):
        problems.append(f"missing slot marker '%% <<< SLOT {key}' in {SUPP.name}")
    for key in sorted(supp_open - supp_close):
        problems.append(f"{SUPP.name}: slot {key!r} is opened but never closed")
    for key in sorted(supp_open - EXPECTED_SUPP_SLOTS):
        problems.append(f"{SUPP.name}: unexpected slot {key!r}")
    for key in sorted(EXPECTED_SLOTS - slot_open):
        problems.append(f"missing slot marker '%% <<< SLOT {key}' -- scripts/16 "
                        f"cannot write that float back in")
    for key in sorted(slot_open - slot_close):
        problems.append(f"slot {key!r} is opened but never closed")
    for key in sorted(slot_close - slot_open):
        problems.append(f"slot {key!r} is closed but never opened")
    for key in sorted(slot_open - EXPECTED_SLOTS):
        problems.append(f"unexpected slot {key!r} -- scripts/16 will not fill it")
    # a slot must sit before the float's own \label is needed, and must contain
    # the float it names once filled
    for key in sorted(slot_open & slot_close & EXPECTED_SLOTS):
        i = with_comments.index(f"%% <<< SLOT {key}")
        j = with_comments.index(f"%% >>> END SLOT {key}")
        if j < i:
            problems.append(f"slot {key!r} markers are out of order")
        elif f"\\label{{{key}}}" not in with_comments[i:j]:
            problems.append(f"slot {key!r} does not contain \\label{{{key}}} "
                            f"-- rerun scripts/16_make_tex_tables.py")

    # ---- \input targets exist (kept for any that slip in) ----
    for m in re.finditer(r"\\input\{([^}]+)\}", raw_main):
        p = TEX / m.group(1)
        if not p.suffix:
            p = p.with_suffix(".tex")
        if not p.exists():
            problems.append(f"\\input{{{m.group(1)}}} -> missing file {p.name}")

    text, files = gather(MAIN)
    # Labels, references and the number checks span both documents: paper.tex refers
    # to the supplement's floats through xr, and several load-bearing numbers moved
    # there with the text that carried them. Checking paper.tex alone would report
    # those \ref targets as undefined and would stop checking those numbers entirely.
    supp_text, supp_files = (gather(SUPP) if SUPP.exists() else ("", []))
    both = text + "\n" + supp_text
    files = files + supp_files
    print(f"checked {len(files)} file(s): {', '.join(f.name for f in files)}")

    # ---- brace balance, per file (easier to localise) ----
    for f in files:
        t = strip_comments(f.read_text())
        depth, esc = 0, False
        for c in t:
            if c == "\\":
                esc = not esc
                continue
            if not esc:
                if c == "{":
                    depth += 1
                elif c == "}":
                    depth -= 1
                    if depth < 0:
                        problems.append(f"{f.name}: closing brace with no opener")
                        depth = 0
            esc = False
        if depth:
            problems.append(f"{f.name}: {depth} unclosed brace(s)")

    # ---- environment balance ----
    stack = []
    for m in re.finditer(r"\\(begin|end)\{([^}]+)\}", text):
        kind, env = m.group(1), m.group(2)
        if env in SKIP_ENV:
            continue
        if kind == "begin":
            stack.append(env)
        else:
            if not stack:
                problems.append(f"\\end{{{env}}} with no matching \\begin")
            elif stack[-1] != env:
                problems.append(f"\\end{{{env}}} closes \\begin{{{stack[-1]}}}")
                stack.pop()
            else:
                stack.pop()
    for env in stack:
        problems.append(f"\\begin{{{env}}} never closed")

    # ---- labels and refs ----
    labels = set(re.findall(r"\\label\{([^}]+)\}", both))
    refs = set(re.findall(r"\\(?:ref|autoref|eqref)\{([^}]+)\}", both))
    for r in sorted(refs - labels):
        problems.append(f"\\ref{{{r}}} has no \\label")
    unused = sorted(labels - refs)

    # ---- citations ----
    bibitems = set(re.findall(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", text))
    cited = set()
    for m in re.finditer(r"\\cite\{([^}]+)\}", text):
        cited |= {k.strip() for k in m.group(1).split(",")}
    uses_bibtex = "\\bibliography{" in text
    if bibitems:
        for c in sorted(cited - bibitems):
            problems.append(f"\\cite{{{c}}} has no \\bibitem")
        uncited = sorted(bibitems - cited)
    elif uses_bibtex:
        print("  note: uses \\bibliography (BibTeX); citation keys not checked here")
        uncited = []
    else:
        problems.append("citations present but no bibliography found")
        uncited = []

    # graphicx may be loaded by the document class rather than the preamble:
    # oup-authoring-template does exactly that.
    _cls = re.search(r"\\documentclass(?:\[[^\]]*\])?\{([^}]+)\}", raw_main)
    _cls = _cls.group(1) if _cls else ""
    if (n_inc and not re.search(r"\\usepackage(?:\[[^\]]*\])?\{[^}]*graphicx", raw_main)
            and _cls not in CLASSES_PROVIDING_GRAPHICX):
        problems.append("\\includegraphics used but graphicx is not loaded")

    # ---- numbers against data ----
    check_numbers(both, problems)

    # ---- author block ----
    # A wrong or placeholder byline on a preprint is permanent, so treat it like an
    # unfilled result: reported always, fatal under --submission-ready.
    import json
    acfg = ROOT / "paper" / "authors.json"
    author_ph = []
    if not acfg.exists():
        problems.append("missing paper/authors.json -- scripts/16 cannot build the byline")
    else:
        c = json.loads(acfg.read_text())
        # NB: do not bind the loop variable to `a` -- that is the argparse namespace,
        # and a plain for-loop leaks its variable into the function scope, which
        # silently turned `a.submission_ready` below into a dict lookup and crashed
        # the run *after* it had printed "structure OK".
        vals = ([au.get("name", "") for au in c["authors"]]
                + [au.get("email", "") for au in c["authors"]] + c["affiliations"])
        author_ph = [v for v in vals if str(v).startswith("REPLACE")]
        if not any(au.get("corresponding") for au in c["authors"]):
            problems.append("paper/authors.json: no corresponding author marked")
        for au in c["authors"]:
            e = au.get("email", "")
            if au.get("corresponding") and not re.match(r"[^@\s]+@[^@\s]+\.[^@\s]+$", e):
                problems.append(f"paper/authors.json: corresponding e-mail {e!r} "
                                f"is not a valid address")
    if "AUTHOR BLOCK" not in MAIN.read_text():
        problems.append("missing AUTHOR BLOCK markers in paper.tex")

    # ---- unfilled results ----
    # Count only prose markers. Each figure is wrapped in \IfFileExists, whose
    # else-branch draws a placeholder box reading \awaiting{<file>.png}; that box
    # is never typeset while the figure is present, so counting it reports
    # unfilled results that do not exist. Those arguments are a bare filename, so
    # they are identifiable and excluded -- and still reported separately, because
    # a genuinely missing figure must not become invisible here.
    # Call sites only. The definition in paper.tex is
    #     \newcommand{\awaiting}[1]{%
    # whose "\awaiting}" does not match "\awaiting{" at all, so the old code's
    # subtraction of the \newcommand count removed a genuine call site instead of
    # the definition: the tally was always one too low, and with a single marker
    # left it would have printed 0 and let --submission-ready pass with an
    # unfilled placeholder still in the paper. The lookbehind keeps the count
    # correct if the definition is ever rewritten as \newcommand{\awaiting}{...}.
    all_aw = re.findall(r"(?<!newcommand\{)\\awaiting\{([^}]*)", text)
    decl = 0
    fig_aw = [a for a in all_aw if re.fullmatch(r"[\w\\_.-]+\.(png|pdf|jpg)", a.strip())]
    missing_figs = [a.replace("\\_", "_").strip() for a in fig_aw
                    if not (ROOT / "figures" / a.replace("\\_", "_").strip()).exists()]
    awaiting = len(all_aw) - decl - len(fig_aw)

    # ---- report ----
    print(f"  environments: balanced" if not stack else "")
    print(f"  labels: {len(labels)} defined, {len(refs)} referenced"
          + (f", {len(unused)} unused ({', '.join(unused)})" if unused else ""))
    if bibitems:
        print(f"  bibliography: {len(bibitems)} entries, {len(cited)} cited"
              + (f", {len(uncited)} uncited ({', '.join(uncited)})" if uncited else ""))
    print(f"  unfilled result markers: {awaiting}"
          + (f" (+{len(fig_aw)} figure placeholder(s), not counted)" if fig_aw else ""))
    if missing_figs:
        problems.append("figure placeholder with no image on disk: "
                        + ", ".join(missing_figs))
    print(f"  author block: "
          + (f"{len(author_ph)} placeholder(s) -- {'; '.join(author_ph)[:70]}"
             if author_ph else "complete"))

    if problems:
        print(f"\n{len(problems)} structural problem(s):")
        for p in problems:
            print(f"  - {p}")
        return 1

    cls = re.search(r"\\documentclass(?:\[[^\]]*\])?\{([^}]+)\}", raw_main)
    print(f"  document class: {cls.group(1) if cls else 'NOT FOUND'}")
    print(f"  self-contained: no \\input or \\bibliography; "
          f"{n_inc} figure(s), {n_guard} \\IfFileExists guard(s)"
          + (" -- all guarded" if graphics_ok else " -- UNGUARDED"))
    print("\nstructure OK (not a compile)")
    if awaiting:
        # Name them: the message used to say "until predictions are run", which was
        # true when every marker was a missing score but is misleading once one marks
        # something else, such as a data-repository DOI that has not been minted.
        marks = re.findall(r"\\awaiting\{(.+?)\}", both, re.S)
        marks = [re.sub(r"\s+", " ", m).replace("\\_", "_") for m in marks
                 if not re.fullmatch(r"[\w\\_.-]+\.(png|pdf|jpg)", m.strip())]
        print(f"NOTE: {awaiting} unfilled result marker(s) remain. This draft must not "
              f"be circulated or submitted until they are zero:")
        for m in marks:
            print(f"  - {m}")
        if a.submission_ready:
            print("FAIL: --submission-ready requires zero unfilled markers.")
            return 1
    if author_ph:
        print(f"NOTE: the byline still has {len(author_ph)} placeholder(s). A preprint "
              f"byline cannot be corrected once posted.")
        if a.submission_ready:
            print("FAIL: --submission-ready requires a complete byline.")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
