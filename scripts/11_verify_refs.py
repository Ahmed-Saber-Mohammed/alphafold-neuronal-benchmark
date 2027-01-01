#!/usr/bin/env python3
"""
11_verify_refs.py

Phase 5 quality control, part 1: re-resolve every DOI in paper/REFERENCES.md against
Crossref, confirm the title matches what we claim, and flag any preprint that has since
been published.

    .venv/bin/python scripts/11_verify_refs.py

Exit code is non-zero if any reference fails, so this can gate submission.
"""
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
REFS = ROOT / "paper" / "REFERENCES.md"
BIB = ROOT / "paper" / "tex" / "references.bib"
PAPER = ROOT / "paper" / "tex" / "paper.tex"
UA = "ref-check/1.0 (academic reference verification; mailto:)"


def norm(s):
    s = re.sub(r"<[^>]+>", "", s or "")
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def crossref(doi, tries=4):
    """Resolve a DOI. Retries on rate-limiting and transient server errors.

    A 429 or a 5xx means WE COULD NOT CHECK, which is a different thing from the
    reference being wrong. The caller must keep the two apart: reporting "could not
    reach Crossref" as a bad reference causes false alarms, and -- worse -- trains
    whoever runs this to ignore the output, which is how a genuinely wrong citation
    gets through.
    """
    delay = 2.0
    for attempt in range(tries):
        try:
            r = requests.get(f"https://api.crossref.org/works/{doi}",
                             headers={"User-Agent": UA}, timeout=45)
        except requests.RequestException as e:
            if attempt == tries - 1:
                return None, f"network error: {type(e).__name__}", True
            time.sleep(delay); delay *= 2
            continue
        if r.status_code == 200:
            break
        if r.status_code in (429, 500, 502, 503, 504) and attempt < tries - 1:
            time.sleep(delay); delay *= 2
            continue
        # 404 and friends are a real answer: this DOI does not resolve.
        transient = r.status_code in (429, 500, 502, 503, 504)
        return None, f"HTTP {r.status_code}", transient
    else:
        return None, "exhausted retries", True
    if r.status_code != 200:
        return None, f"HTTP {r.status_code}", r.status_code in (429, 500, 502, 503, 504)
    m = r.json()["message"]
    return {
        "title": (m.get("title") or [""])[0],
        "container": (m.get("container-title") or [""])[0],
        "year": (m.get("issued", {}).get("date-parts") or [[None]])[0][0],
        "type": m.get("type"),
        "relation": m.get("relation", {}),
    }, None, False


def main():
    text = REFS.read_text()
    rows = [l for l in text.splitlines() if l.startswith("| ") and "10." in l]
    bad, unchecked, checked = [], [], 0

    for line in rows:
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 5:
            continue
        num, cite, doi, pmid, status = cells[0], cells[1], cells[2], cells[3], cells[4]
        if not doi.startswith("10."):
            continue
        checked += 1
        meta, err, transient = crossref(doi)
        time.sleep(0.4)
        if err:
            if transient:
                unchecked.append(f"[{num}] {doi}: could not reach Crossref ({err})")
                print(f"SKIP [{num}] {doi}  {err} -- NOT checked this run")
            else:
                bad.append(f"[{num}] {doi}: NOT RESOLVED ({err})")
                print(f"FAIL [{num}] {doi}  {err}")
            continue

        claimed = re.sub(r"\*", "", cite)
        t_ok = norm(meta["title"])[:45] in norm(claimed) or norm(claimed[:60]) in norm(meta["title"])
        pub = None
        rel = meta.get("relation") or {}
        if "is-preprint-of" in rel:
            pub = rel["is-preprint-of"][0].get("id")

        flag = "ok " if t_ok else "TITLE MISMATCH"
        print(f"{flag} [{num}] {doi}")
        print(f"      crossref: {meta['title'][:95]}")
        print(f"      {meta['container']} ({meta['year']}), type={meta['type']}")
        if pub:
            print(f"      *** this preprint now has a published version: {pub} — UPDATE THE CITATION")
            bad.append(f"[{num}] preprint superseded by {pub}")
        if not t_ok:
            bad.append(f"[{num}] {doi}: title does not match the claimed citation")

    ok_n = checked - len(bad) - len(unchecked)
    print(f"\n{checked} DOI(s): {ok_n} verified, {len(bad)} problem(s), "
          f"{len(unchecked)} NOT CHECKED this run")
    if unchecked:
        print(f"\n!! {len(unchecked)} DOI(s) could not be reached -- usually Crossref "
              f"rate-limiting after repeated runs.")
        for u in unchecked:
            print(f"   {u}")
        print("   These are NOT failures: they are unverified. Re-run later; do not "
              "treat this run as a clean reference check.")
    for b in bad:
        print("  - " + b)
    # ---- the .tex bibliography must agree with REFERENCES.md ----
    import re as _re
    md_dois = {d.lower() for d in _re.findall(r"10\.\d{4,9}/[^\s|]+", REFS.read_text())}
    for src, label in ((PAPER, "paper.tex"), (BIB, "references.bib")):
        if not src.exists():
            continue
        t = src.read_text()
        found = {d.lower().rstrip(".,}") for d in
                 _re.findall(r"10\.\d{4,9}/[^\s,}]+", t)}
        extra = sorted(found - md_dois)
        if extra:
            problems += len(extra)
            print(f"\n{label}: {len(extra)} DOI(s) NOT in the verified list "
                  f"(every citation must be verified first):")
            for d in extra:
                print(f"  - {d}")
        else:
            print(f"{label}: all {len(found)} DOI(s) appear in the verified list")

    # keys in references.bib must match the inline \bibitem keys in paper.tex
    if BIB.exists() and PAPER.exists():
        bib_keys = set(_re.findall(r"^@\w+\{([^,]+),", BIB.read_text(), _re.M))
        tex_keys = set(_re.findall(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", PAPER.read_text()))
        if bib_keys != tex_keys:
            problems += 1
            print(f"\nreferences.bib and paper.tex keys disagree:")
            print(f"  only in .bib: {sorted(bib_keys - tex_keys) or 'none'}")
            print(f"  only in .tex: {sorted(tex_keys - bib_keys) or 'none'}")
        else:
            print(f"references.bib keys match paper.tex: {len(bib_keys)} entries")

    print("\nAlso confirm by hand:")
    print("  - every in-text citation number maps to the right row of REFERENCES.md")
    print("  - no reference is cited for a claim it does not make")
    print("  - held-out references in REFERENCES.md are still absent from the manuscript")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
