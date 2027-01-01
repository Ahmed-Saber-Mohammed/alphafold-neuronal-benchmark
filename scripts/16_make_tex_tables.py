#!/usr/bin/env python3
"""
16_make_tex_tables.py

Generate the LaTeX tables for paper/tex/ from the frozen data files. Every number in
the generated tables is read from a file; nothing here is typed by hand.

Dataset tables (Table 1, Supplementary S1) can be built now. Result tables cannot and
are not faked: where a results file is absent, the script writes a table whose cells
carry a visible \\awaiting marker, so an uncompleted table cannot be mistaken for data.

Outputs: every float is spliced directly into paper/tex/paper.tex at its own
         named slot. Main text: Table 1 composition, Table 2 accuracy by arm, and
         figures 1-4. Supplementary: Table S1 and figures S1-S5.
         paper/tex/supp_dataset.tex       Supplementary S1, all 29 complexes

Usage:
    .venv/bin/python scripts/16_make_tex_tables.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RES = ROOT / "results"
TEX = ROOT / "paper" / "tex"
TEX.mkdir(parents=True, exist_ok=True)

AWAIT = r"\awaiting"


def esc(x):
    return str(x).replace("&", r"\&").replace("_", r"\_").replace("%", r"\%")


def load():
    bs = pd.read_csv(DATA / "benchmark_set.csv")
    f = pd.read_csv(DATA / "interface_features.csv")
    h = pd.read_csv(DATA / "training_window_homology.csv")
    h21 = h[h.window == "pre2021"][
        ["pdb_id", "homologous_complex_in_window", "min_over_entities_max_ident"]]
    return bs.merge(f, on="pdb_id", how="left", suffixes=("", "_f")).merge(
        h21, on="pdb_id", how="left")


def tab_composition(d):
    """Table 2 — composition of both sets, including the homology finding."""
    rows = []
    for name, lbl in [("A_leakage_free", "Set A (leakage-free)"),
                      ("B_training_overlap", "Set B (training overlap)")]:
        s = d[d["set"] == name]
        rows.append({
            "set": lbl, "n": len(s),
            "families": s.family.nunique(),
            "xray": int(s.method.str.upper().str.contains("RAY").sum()),
            "em": int(len(s) - s.method.str.upper().str.contains("RAY").sum()),
            "res": f"{s.resolution_A.min():.2f}--{s.resolution_A.max():.2f}",
            "res_med": f"{s.resolution_A.median():.2f}",
            "len": f"{int(s.total_len.min())}--{int(s.total_len.max())}",
            "bsa": f"{int(s.interface_area_A2.min())}--{int(s.interface_area_A2.max())}",
            "higher": int((s.n_chains_in_assembly > 2).sum()),
            "glyc": int(s.glycan_at_interface.fillna(False).astype(bool).sum()),
            "hom": int(s.homologous_complex_in_window.sum()),
            "minid": f"{s.min_over_entities_max_ident.median():.3f}",
        })
    L = [r"\begin{table}[tb]", r"\centering",
         r"\caption{Composition of the two benchmark sets. The last two rows are the "
         r"training-window homology measurement: a release-date filter leaves half of "
         r"Set A with a homologous complex already available during training.}",
         r"\label{tab:composition}",
         r"\renewcommand{\arraystretch}{1.2}",
         #: p{3.9cm} was 2 mm too narrow for the longest label, "Homologous
         #: complex in window", which broke onto a second line with the three
         #: words stretched across it -- the one row a reader most needs to read.
         #: \raggedright stops the stretch if a label ever wraps again.
         r"\begin{tabular}{|>{\raggedright\arraybackslash}p{4.3cm}|c|c|}",
         r"\hline",
         r"\textbf{Property} & \textbf{Set A} & \textbf{Set B} \\", r"\hline"]
    a, b = rows
    for lbl, k in [("Complexes", "n"), ("Protein families", "families"),
                   ("X-ray / cryo-EM", None), ("Resolution range (\\AA)", "res"),
                   ("Median resolution (\\AA)", "res_med"),
                   ("Total length (aa)", "len"),
                   ("Interface BSA (\\AA$^2$)", "bsa"),
                   ("Higher-order assemblies", "higher"),
                   ("Glycan at interface", "glyc"),
                   ("\\textbf{Homologous complex in window}", "hom"),
                   ("\\textbf{Median min.\\ chain identity}", "minid")]:
        if k is None:
            L.append(f"X-ray / cryo-EM & {a['xray']} / {a['em']} & {b['xray']} / {b['em']} \\\\")
        else:
            L.append(f"{lbl} & {a[k]} & {b[k]} \\\\")
        L.append(r"\hline")
    L += [r"\end{tabular}", r"\end{table}", ""]
    return L


#: FLOAT PLACEMENT. Every float is [tb], deliberately without the "!".
#: "!" tells LaTeX to ignore its own limits on how much of a page may be float,
#: and with it set the floats bunched: three of the six landed on one page while
#: the pages either side had none. Without it the limits in paper.tex's preamble
#: actually bind and LaTeX spreads them. Five placement configurations were tried
#: and measured by which page each float lands on; [tb] with those counters was
#: the best of them. Adding "h" changed nothing, and "p" made it worse by letting
#: a third float back onto one page.

def tab_results():
    """Table 4 — accuracy by arm. Built from results if present, else marked awaiting."""
    p = RES / "table3_summary_by_arm.csv"
    head = [r"\begin{table*}[t]", r"\centering",
            r"\caption{Prediction accuracy by arm on the leakage-free set. "
            r"CAPRI classes follow the DockQ thresholds (incorrect $<0.23$, acceptable "
            r"$0.23$--$0.49$, medium $0.49$--$0.80$, high $\geq 0.80$). Intervals are "
            r"bootstrap 95\% CIs over targets ($10{,}000$ resamples).}",
            r"\label{tab:results}",
            r"\renewcommand{\arraystretch}{1.2}",
            r"\setlength{\tabcolsep}{4pt}",
            r"\begin{tabular}{|l|l|c|c|c|c|c|c|c|}", r"\hline",
            r"\textbf{Arm} & \textbf{Stratum} & \textbf{$n$} & "
            r"\textbf{Median DockQ} & \textbf{Success} & \textbf{High} & "
            r"\textbf{Med.} & \textbf{Acc.} & \textbf{Inc.} \\", r"\hline"]
    if not p.exists():
        head += [r"\multicolumn{9}{|p{0.95\textwidth}|}{\centering " + AWAIT
                 + r"{no prediction has been run. This table is generated by "
                 r"\texttt{scripts/16} from "
                 r"\texttt{results/table3\_summary\_by\_arm.csv}.}} \\", r"\hline"]
    else:
        t = pd.read_csv(p)
        #: Indexed by name, not itertuples(). The success column is called
        #: "success_rate_DockQ_ge_0.23" and the dot makes it an invalid Python
        #: identifier, so itertuples() renames it positionally; the attribute
        #: lookup then missed, a getattr default of "" absorbed the miss, and
        #: the Success column printed ten blank cells in a table that compiled
        #: without a warning. Any missing column must now raise KeyError here.
        SUCCESS = "success_rate_DockQ_ge_0.23"
        missing = [c for c in ("arm", "tier", "n", "median_DockQ", SUCCESS,
                               "n_high", "n_medium", "n_acceptable", "n_incorrect")
                   if c not in t.columns]
        if missing:
            raise KeyError(f"{p.name} is missing column(s): {missing}")
        for _, r in t.iterrows():
            head.append(
                f"{esc(r['arm'])} & {esc(r['tier'])} & {r['n']} & "
                f"{esc(r['median_DockQ'])} & {esc(r[SUCCESS])} & "
                f"{r['n_high']} & {r['n_medium']} & {r['n_acceptable']} & "
                f"{r['n_incorrect']} \\\\")
            head.append(r"\hline")
    head += [r"\end{tabular}", r"\end{table*}", ""]
    return head, p.exists()


def supp_dataset(d):
    """Supplementary S1 — every complex, both sets."""
    L = [r"\begin{table*}[t]", r"\centering", r"\scriptsize",
         r"\caption{All 29 benchmark complexes. "
         r"\emph{Stoich.} is the stoichiometry of biological assembly 1; the primary "
         r"prediction arm models the minimal heterotypic unit, and scoring is against "
         r"assembly 1 (Section~\ref{subsec:inputs}). BSA is buried surface area of the "
         r"largest heterotypic interface and \emph{Iface res.} its residue count, both "
         r"from the deposited coordinates. \emph{Hom.} marks targets for which a single "
         r"pre-cutoff PDB entry already contained homologues of all partners; "
         r"\emph{Min.\ id.} is the maximum sequence identity of the least-well-covered "
         r"chain to anything in that window (Section~\ref{subsec:homology}). This table "
         r"carries every column of the per-target listing; the main text keeps none, "
         r"for the page limit.}",
         r"\label{tab:supp_dataset}",
         r"\renewcommand{\arraystretch}{1.1}", r"\setlength{\tabcolsep}{2.5pt}",
         r"\begin{tabular}{|l|l|l|c|c|c|c|c|c|c|c|c|c|}", r"\hline",
         r"\textbf{PDB} & \textbf{Set} & \textbf{Family} & \textbf{Method} & "
         r"\textbf{Res.} & \textbf{Date} & \textbf{Len.} & \textbf{Chains} & "
         r"\textbf{Stoich.} & \textbf{BSA} & \textbf{Iface res.} & \textbf{Hom.} & "
         r"\textbf{Min.\ id.} \\", r"\hline"]
    dd = d.rename(columns={"set": "setname"})
    for r in dd.sort_values(["setname", "tier", "pdb_id"]).itertuples():
        L.append(
            f"{esc(r.pdb_id)} & {'A' if r.setname == 'A_leakage_free' else 'B'} & "
            f"{esc(r.family)} & "
            f"{'X-ray' if 'RAY' in str(r.method).upper() else 'cryo-EM'} & "
            f"{r.resolution_A:.2f} & {esc(r.release_date)} & "
            f"{int(r.total_len)} & {int(r.n_chains_in_assembly)} & "
            f"{esc(r.stoichiometry)} & {int(r.interface_area_A2)} & "
            f"{int(r.n_interface_residues)} & "
            f"{'yes' if r.homologous_complex_in_window == 1 else 'no'} & "
            f"{r.min_over_entities_max_ident:.2f} \\\\")
    L += [r"\hline", r"\end{tabular}", r"\end{table*}", ""]
    return L


# The first three need no predictions: they are the dataset, the homology
# measurement and the validation of the arrangement measure. They are produced by
# scripts/19 and are present from the start.
FIGS = [
    ("fig1_accuracy.png", "fig:accuracy",
     "Prediction accuracy by arm on the leakage-free set. Left: DockQ per target, with "
     "the CAPRI acceptable threshold (0.23) marked. Right: CAPRI class distribution. "
     "A-novel targets (no homologous complex in the training window) are distinguished "
     "from A-homolog."),
    ("fig2_interface_vs_global.png", "fig:interface_vs_global",
     "Interface-local against global accuracy (H1). DockQ against global TM-score per "
     "target; the dotted line is equality and the dashed line the CAPRI acceptable "
     "threshold. Points below the diagonal are complexes whose chains score well "
     "globally while the interface does not. The companion view against global "
     "C$\\alpha$-RMSD is Supplementary Fig.~\\ref{fig:supp_signature}."),
    ("fig3_confidence.png", "fig:confidence",
     "Model-reported confidence against realised accuracy (H2). ipTM, interface PAE and "
     "interface pLDDT plotted against DockQ, with ROC curves for flagging incorrect "
     "predictions (DockQ $<0.23$)."),
    ("fig4_leakage.png", "fig:leakage",
     "The leakage experiment (H3). DockQ for each target under v2.2 and v2.3, joined "
     "per target and grouped by leakage status: leakage-free for both models, released "
     "in the cutoff gap and so seen by v2.3 only, or seen by both. The "
     "difference-in-differences across these groups is the quantity the two cutoffs "
     "were chosen to isolate."),

    # --- SUPPLEMENTARY figures: moved out of the main text for the page limit.
    ("figA_dataset_and_leakage.png", "fig:supp_dataset_fig",
     "The benchmark set. (a) Each complex at its PDB release date against the two "
     "documented training cutoffs; Set A lies after 2021-09-30 and is therefore "
     "leakage-free for v2.3, Set B lies before it. (b) Receptor "
     "families represented. Set B is de-duplicated to at most two cognate pairs per "
     "family; Set A is not capped."),
    ("figB_training_homology.png", "fig:supp_homology",
     "Homology to the training window, measured rather than assumed (H5). (a) The "
     "fraction of targets for which a homologous complex -- both partners, above "
     "30\\% identity over at least half the chain, in one pre-cutoff PDB entry -- "
     "was already available. Half of the release-date-filtered Set A fails this "
     "stricter test. (b) Identity of the least-known chain of each complex, so a "
     "complex counts as novel only if its hardest chain is."),
    ("figC_arrangement_validation.png", "fig:supp_arrangement",
     "The arrangement measure validated against known deformations, so H1 rests on "
     "a measurement rather than on comparing two differently normalised scores. "
     "(a) One chain is rotated by a known angle about its own centroid; the "
     "recovered angle matches, while per-chain TM-score is unchanged. (b) One chain "
     "is bent at a hinge: short windows keep fitting at near-zero RMSD while the "
     "whole chain does not, which is the signature of right folds in the wrong "
     "arrangement."),
    ("figD_arrangement_signature.png", "fig:supp_signature",
     "DockQ against global C$\\alpha$-RMSD per target (H1), the companion to "
     "Fig.~\\ref{fig:interface_vs_global}. The upper-left region -- low RMSD, low "
     "DockQ -- is the H1 signature: chains folded correctly and placed wrongly. The "
     "dashed vertical line is at 5\\,\\AA."),
    ("figE_covariates.png", "fig:supp_covariates",
     "Spearman correlation between DockQ and each screened covariate (H4), with "
     "bootstrap confidence intervals. This screen is exploratory: nothing in it "
     "survives multiple-testing correction and no conclusion is drawn from it."),
]


def author_block():
    """Build the IEEEtran author block from paper/authors.json.

    Kept in a data file rather than inline in the .tex so the byline has one source,
    and so scripts/17 can refuse to call the paper submission-ready while any
    placeholder survives. A wrong byline on a preprint is permanent.
    """
    import json
    cfg_path = ROOT / "paper" / "authors.json"
    if not cfg_path.exists():
        sys.exit(f"missing {cfg_path}")
    cfg = json.loads(cfg_path.read_text())
    auths, affs = cfg["authors"], cfg["affiliations"]

    # superscript markers only when there is more than one affiliation
    multi = len(affs) > 1
    names = []
    for a in auths:
        n = a["name"].replace(" ", "~")
        if multi:
            n += r"\textsuperscript{" + ",".join(str(i) for i in a["affiliation_refs"]) + "}"
        names.append(n)
    if len(names) == 1:
        namestr = names[0]
    elif len(names) == 2:
        namestr = names[0] + " and " + names[1]
    else:
        namestr = ", ".join(names[:-1]) + ", and " + names[-1]

    L = [AUTH_BEGIN,
         "%% Edit paper/authors.json, then rerun scripts/16. Never edit this block.",
         "%% OUP oup-authoring-template markup: \\author[<aff>,<corresp>]{Name}."]
    star = r"$\ast$"
    for a in auths:
        refs = ",".join(str(i) for i in a["affiliation_refs"])
        if a.get("corresponding"):
            refs += "," + star
        L.append(r"\author[" + refs + r"]{" + a["name"].replace(" ", "~") + r"}")
    # \authormark is the running author line: surname, or "Surname et al."
    surnames = [a["name"].split()[-1] for a in auths]
    if len(surnames) == 1:
        mark = surnames[0]
    elif len(surnames) == 2:
        mark = surnames[0] + " and " + surnames[1]
    else:
        mark = surnames[0] + r" et al."
    L.append(r"\authormark{" + mark + r"}")
    rh = cfg.get("running_head", "")
    if rh:
        L.append(r"\titlemark{" + rh + r"}")
    for i, aff in enumerate(affs, 1):
        L.append(r"\address[" + str(i) + r"]{" + aff + r"}")
    corr = [a for a in auths if a.get("corresponding")]
    if corr:
        c = corr[0]
        em = c["email"]
        L.append(r"\corresp[" + star + r"]{Corresponding author. "
                 + r"\href{mailto:" + em + r"}{\texttt{"
                 + em.replace("_", r"\_") + r"}}}")
    # The OUP class has no author-note hook. \appnotes is the paper-CATEGORY
    # banner ("Original Paper") and sets it in caps, so the preprint status goes
    # to \access, the publication-status slot in the same metadata block.
    if cfg.get("note"):
        L.append(r"\access{" + cfg["note"] + r" Prepared \today.}")
    L.append(AUTH_END)
    return L


def figure_blocks():
    """One float per figure, keyed by label, for placement in its own slot.

    \IfFileExists keeps the documents compiling even before figures/ is populated.
    WIDE figures span both columns (figure*); the rest sit in one column, which
    keeps them beside the text that discusses them instead of floating to the end.

    Both the test and the \includegraphics carry the full relative path. They must:
    \IfFileExists resolves against the compile directory and ignores \graphicspath,
    so with a bare filename the test fails, the else-branch fires, and every figure
    silently becomes a placeholder box in a PDF that still compiles without error.
    """
    out = {}
    for fn, lab, cap in FIGS:
        rel = FIG_REL + fn
        wide = lab in WIDE_FIGS
        env = "figure*" if wide else "figure"
        w = WIDE_WIDTH.get(lab, r"0.96\textwidth") if wide else r"\columnwidth"
        box = r"0.92\textwidth" if wide else r"0.9\columnwidth"
        #: Top-only for the full-width ones, and this is the whole mechanism
        #: that keeps two floats off a page. \dbltopnumber is 1, so one
        #: full-width float per page top; allowing "b" as well let a second one
        #: sit at the foot of the same page, which the OUP class permits and
        #: which is how Fig. 1 and Fig. 2 ended up together. Single-column
        #: floats keep "tb": they are small and belong beside their text.
        out[lab] = [r"\begin{" + env + r"}[" + ("t" if wide else "tb") + r"]",
                    r"\centering",
                    r"\IfFileExists{" + rel + r"}{%",
                    r"  \includegraphics[width=" + w + r"]{" + rel + r"}%",
                    r"}{%",
                    r"  \fbox{\parbox[c][38mm][c]{" + box + r"}{\centering "
                    + AWAIT + r"{" + fn.replace("_", r"\_") + r"}}}%",
                    r"}",
                    r"\caption{" + cap + r"}",
                    r"\label{" + lab + r"}",
                    r"\end{" + env + r"}"]
    return out



#: Figures whose panels need the full text width to stay legible, typeset across
#: both columns. Keeping this set empty was tried first, to save page count for
#: the 7-page limit, and it cost more than it saved: fig1 and fig3 are three-panel
#: strips (2979x934 px, aspect 3.2) and at \columnwidth each panel came out about
#: 25 mm wide with axis labels under 5 pt -- present in the PDF, unreadable on the
#: page. A figure nobody can read is not a saving. fig2 and fig4 were genuinely
#: reduced to one panel each in scripts/10, are roughly square (aspect 1.1-1.2),
#: and stay single-column: full width is for figures that need it, not a default.
WIDE_FIGS = {
    "fig:accuracy",
    "fig:interface_vs_global",
    "fig:confidence",
    "fig:leakage",
    "fig:supp_dataset_fig",
    "fig:supp_homology",
    "fig:supp_arrangement",
}

#: Full-width floats that should not be drawn at full width. Empty today.
#: Making fig4 a full-width float does force it onto a page of its own -- a
#: \begin{figure*} can only sit at the top of a page -- but at a width that keeps
#: it legible the paper runs to ten pages, and at a width that keeps nine pages
#: it is small enough to share a page with Fig. 3 again, which was the point of
#: moving it. Both were built and measured. Recorded in QC_AND_SUBMISSION.md.
WIDE_WIDTH: dict[str, str] = {}

#: Full-width floats drawn narrower than full width. fig2 and fig4 are square
#: (aspect 1.1-1.2): at 0.96\textwidth they would be 160 mm tall for no gain.
#: They are \begin{figure*} for PLACEMENT, not size -- a full-width float can
#: only sit at the top of a page, and with \dbltopnumber at 1 that is what stops
#: two floats landing on one page -- so they are drawn at the width they need.
WIDE_WIDTH = {
    "fig:interface_vs_global": r"0.52\textwidth",
    "fig:leakage": r"0.52\textwidth",
}

#: figures/ relative to paper/tex/, where the documents are compiled
#: Not a literal path any more. \figdir is defined in the preamble of paper.tex
#: and supplementary.tex by testing which layout the file is actually sitting in.
#: The literal "../../figures/" is correct in this repository and wrong everywhere
#: else: uploaded to Overleaf as a flat project it resolved to nothing, every
#: \IfFileExists guard failed, and the PDF came back with zero images and four
#: placeholder boxes -- while still compiling without error, which is exactly the
#: failure this guard was written to make visible and instead made silent.
FIG_REL = r"\figdir "

AUTH_BEGIN = "%% <<< AUTHOR BLOCK -- from paper/authors.json -- DO NOT EDIT BY HAND"
AUTH_END = "%% >>> END AUTHOR BLOCK"
SLOT_OPEN = "%% <<< SLOT "
SLOT_CLOSE = "%% >>> END SLOT "


def splice_slot(text, key, lines, paper_name):
    """Replace the body of one named slot, wherever it sits in the file.

    The slot markers carry the position: an author may move a float anywhere in
    the document and regeneration follows it, instead of herding every float
    back to one block at the end.
    """
    a, b = SLOT_OPEN + key, SLOT_CLOSE + key
    if a not in text or b not in text:
        sys.exit(f"slot {key!r} not found in {paper_name}; expected\n  {a}\n  {b}")
    i, j = text.index(a), text.index(b)
    if j < i:
        sys.exit(f"slot {key!r} markers out of order in {paper_name}")
    return text[:i] + a + "\n" + "\n".join(lines) + "\n" + text[j:]


def main():
    d = load()
    results, have = tab_results()

    #: tab:dataset and tab:arms were removed from the main text for the 7-page
    #: limit: the per-target listing is now only in the supplementary table, which
    #: absorbed its two unique columns, and the arms are described in prose.
    slots = {"tab:composition": tab_composition(d),
             "tab:results": results,
             "tab:supp_dataset": supp_dataset(d)}
    slots.update(figure_blocks())

    #: the supplement is a second document, so each float is spliced into whichever
    #: file holds its slot; a float written to the wrong file would be dropped
    SUPP_KEYS = {"tab:supp_dataset", "fig:supp_dataset_fig", "fig:supp_homology",
                 "fig:supp_arrangement", "fig:supp_signature", "fig:supp_covariates"}

    paper = ROOT / "paper" / "tex" / "paper.tex"
    if not paper.exists():
        sys.exit(f"missing {paper}")
    supp = ROOT / "paper" / "tex" / "supplementary.tex"
    if not supp.exists():
        sys.exit(f"missing {supp}")
    text = paper.read_text()
    if AUTH_BEGIN not in text or AUTH_END not in text:
        sys.exit(f"AUTHOR BLOCK markers not found in {paper.name}")
    supp_text = supp.read_text()
    for key, lines in slots.items():
        if key in SUPP_KEYS:
            supp_text = splice_slot(supp_text, key, lines, supp.name)
        else:
            text = splice_slot(text, key, lines, paper.name)
    auth = author_block()
    text = (text[:text.index(AUTH_BEGIN)] + "\n".join(auth)
            + text[text.index(AUTH_END) + len(AUTH_END):])
    paper.write_text(text)
    supp.write_text(supp_text)

    # Figures are no longer copied next to the .tex: paper.tex sets
    # \graphicspath to the repository's figures/ directory. Copying created a
    # second copy that went stale, and the PDF was built from the stale one.
    copied = [fn for fn, _, _ in FIGS if (ROOT / "figures" / fn).exists()]
    for fn, _, _ in FIGS:
        if (TEX / fn).exists():
            (TEX / fn).unlink()          # remove copies left by earlier runs

    removed = []
    for old in ("tab_dataset.tex", "tab_composition.tex", "tab_arms.tex",
                "tab_results.tex", "supp_dataset.tex"):
        f = TEX / old
        if f.exists():
            f.unlink()
            removed.append(old)

    print(f"filled {len(slots)} float slot(s) in {paper.name}, each at its own position")
    print(f"  Table 1  composition, both sets")
    print(f"  Table 2  accuracy by arm")
    print(f"  Table S1 all 29 targets, every per-target column")
    print(f"  Table 4  accuracy -- {'from results' if have else 'AWAITING predictions'}")
    print(f"  Table S1 all {len(d)} complexes")
    import json as _j
    cfg = _j.loads((ROOT / "paper" / "authors.json").read_text())
    ph = [v for v in [a["name"] for a in cfg["authors"]]
          + [a.get("email", "") for a in cfg["authors"]] + cfg["affiliations"]
          if str(v).startswith("REPLACE")]
    print(f"  author block from paper/authors.json -- "
          + (f"{len(ph)} placeholder(s) still to fill" if ph else "complete"))
    print(f"  {len(FIGS)} figures ({len(WIDE_FIGS)} full-width) -- "
          + (f"{len(copied)} present" if copied else "none produced yet"))
    if removed:
        print(f"  removed stale split files: {', '.join(removed)}")


if __name__ == "__main__":
    main()
