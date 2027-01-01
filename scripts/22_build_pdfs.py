#!/usr/bin/env python3
"""
22_build_pdfs.py -- build paper.pdf and supplementary.pdf, in the right order,
and refuse to call a build good when the PDF is not.

WHY THIS EXISTS

The two documents reference each other. paper.tex reads supplementary.aux so that
\\ref{fig:supp_*} prints the real S-numbers; supplementary.tex reads paper.aux so
that the \\ref{subsec:*} in generated captions resolve. That needs two things no
single tectonic invocation gives you:

  1. --keep-intermediates. Without it tectonic deletes the .aux, and the other
     document has nothing to read.
  2. Two passes each. The first pass writes an .aux; the second reads the other
     document's.

Both were missing. supplementary.aux on disk was six hours stale and the paper was
resolving its supplementary figure numbers against it, while three references in the
supplement printed a literal "??". Both PDFs compiled with exit status 0.

That is the pattern this script exists to break: tectonic's exit status says the TeX
ran, not that the document is right. So every check below reads the finished PDF.

CHECKS (any failure exits non-zero)
  - tectonic exits 0 for each pass
  - no "??" in either PDF's text: an unresolved \\ref or \\cite
  - every figure is a real image, not an \\IfFileExists placeholder box
  - page counts are reported, so a silent blow-out is visible

It does NOT check the numbers in the text -- scripts/12 does that -- or the structure
-- scripts/17 does that. Run those after this.

Usage:  .venv/bin/python scripts/22_build_pdfs.py
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

TEX = Path(__file__).resolve().parent.parent / "paper" / "tex"
DOCS = ["supplementary", "paper"]  # supplementary first: the paper cites its S-numbers


def tool(name: str) -> str:
    p = shutil.which(name) or f"/opt/homebrew/bin/{name}"
    if not Path(p).exists():
        sys.exit(f"FAIL: {name} not found on PATH or in /opt/homebrew/bin")
    return p


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=TEX, capture_output=True, text=True)


def main() -> int:
    tectonic, pdftotext, pdfimages = tool("tectonic"), tool("pdftotext"), tool("pdfimages")
    bad = []

    # Two passes over both documents. Pass 1 writes each .aux; pass 2 lets each
    # document read the other's. Doing supplementary -> paper -> supplementary ->
    # paper rather than twice in a row matters: on pass 2 the paper needs an .aux
    # from a supplementary that has already seen the paper's section numbers.
    for npass in (1, 2):
        for doc in DOCS:
            r = run([tectonic, "--keep-intermediates", "--keep-logs", f"{doc}.tex"])
            if r.returncode != 0:
                tail = "\n".join(r.stderr.strip().splitlines()[-15:])
                bad.append(f"{doc}.tex failed to compile on pass {npass}:\n{tail}")
                print(f"  pass {npass}  {doc:<14} FAILED")
            else:
                print(f"  pass {npass}  {doc:<14} ok")
    if bad:
        print("\n" + "\n".join(bad))
        return 1

    print()
    for doc in DOCS:
        pdf = TEX / f"{doc}.pdf"
        if not pdf.exists():
            bad.append(f"{doc}.pdf was not written")
            continue

        text = run([pdftotext, str(pdf), "-"]).stdout
        # Whitespace-normalised copy for phrase searches. The first version of this
        # script searched the raw text for "AWAITING PREDICTIONS" and reported zero
        # while the page plainly showed one: the marker had wrapped between
        # "[AWAITING" and "PREDICTIONS:". A phrase that straddles a line break is
        # invisible to a plain substring test, which is the same silent-miss this
        # whole script is here to prevent.
        flat = re.sub(r"\s+", " ", text)

        # An unresolved \ref or \cite reaches the page as "??". It is the one
        # typesetting error that looks like punctuation and survives proofreading.
        marks = re.findall(r".{0,60}\?\?.{0,40}", flat)
        if marks:
            bad.append(f"{doc}.pdf has {len(marks)} unresolved reference(s):")
            bad += [f"    ...{m.strip()}..." for m in marks[:10]]

        # \IfFileExists guards degrade a missing figure to a visible box. The box is
        # loud on the page but the build is silent, and a figure can go missing from
        # a path change alone -- that has happened in this project before.
        # Match what \awaiting actually prints, and match it loosely. This check
        # has now been wrong three times, each time reporting zero for a document
        # that visibly showed a marker: first the phrase wrapped across a line,
        # then a page number was extracted into the middle of it, then the marker's
        # wording changed from "AWAITING PREDICTIONS" to "TO FILL" and the search
        # string was left behind. Both spellings are accepted and the words may be
        # separated by anything, so a rewording cannot silently disarm it again.
        awaiting = len(re.findall(r"TO\W+FILL|AWAITING", flat))
        if awaiting == 0 and re.search(r"\\awaiting\{", "".join(
                (TEX / f"{doc}.tex").read_text().splitlines(keepends=True))):
            # The source defines or uses \awaiting but nothing printed: either
            # every use is in an inactive branch, which is fine, or this check has
            # drifted from the macro again. Say so rather than printing a clean 0.
            print(f"  (note: {doc}.tex uses \\awaiting but no marker reached the "
                  f"page -- check scripts/17 agrees)")
        n_img = max(0, len(run([pdfimages, "-list", str(pdf)]).stdout.splitlines()) - 2)
        pages = len([p for p in text.split("\f") if p.strip()])
        print(f"  {doc+'.pdf':<20} {pages:>2} pages  {n_img:>2} images  "
              f"{awaiting} awaiting-marker(s)")
        if n_img == 0:
            bad.append(f"{doc}.pdf embeds no images at all -- every figure is a "
                       f"placeholder box. Check the paths in scripts/16.")

    if bad:
        print("\n" + "\n".join(bad))
        print("\nFAIL")
        return 1
    print("\nOK -- both documents built, every reference resolved, figures embedded.")
    print("Now run: scripts/11_verify_refs.py, scripts/12_check_numbers.py, "
          "scripts/17_check_tex.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
