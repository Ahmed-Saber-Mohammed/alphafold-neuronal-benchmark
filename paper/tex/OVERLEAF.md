# Compiling this paper on Overleaf

A first attempt at this produced an eleven-page PDF with a blank title page, no
figures at all and seven `??` cross-references. Three separate causes, all now
fixed in the source — but the upload still has to be right.

## What to upload

Recreate this structure. Overleaf supports folders; use **New Folder**.

```
paper.tex
supplementary.tex
oup-authoring-template.cls
figures/
    fig1_accuracy.png
    fig2_interface_vs_global.png
    fig3_confidence.png
    fig4_leakage.png
    figA_dataset_and_leakage.png
    figB_training_homology.png
    figC_arrangement_validation.png
    figD_arrangement_signature.png
    figE_covariates.png
```

A flat upload with the PNGs beside the `.tex` files also works. What does not
work is uploading `paper.tex` on its own.

## Compile the supplement first

`paper.tex` reads `supplementary.aux` to number its Supplementary Figure and
Table references. Overleaf only compiles the main document, so:

1. **Menu → Main document → `supplementary.tex`**, then Recompile.
2. **Menu → Main document → `paper.tex`**, then Recompile twice.

Step 1 creates `supplementary.aux` in the project; step 2 reads it. Skip step 1
and seven references print as `??`. You will see a warning in the log saying so.

## Why the class file is in this folder

`oup-authoring-template.cls` is vendored here deliberately. TeX Live 2026, which
Overleaf uses, carries **v1.5** of this class; everything here is written against
**v1.0**, and they differ in ways that break the build:

- v1.5 uses `\authormark` inside `\@@title` but never defines it. The resulting
  "Undefined control sequence" took the whole title page down — page 1 came back
  blank apart from a stray "Yousef and Mahmoud".
- v1.5 draws a society logo through `\societylogo`, which on Overleaf resolved to
  `\includegraphics{PNAS-Nexus-Logo-CMYK}` — the PNAS Nexus logo, not this
  journal's, and not a file anyone here has.
- The two versions put the grey title-page block in different macros, so the
  patch in `paper.tex` that removes it silently does nothing against v1.5.

A project-local `.cls` takes precedence over the distribution's, so keeping this
file beside the source makes every environment produce the same PDF. The class is
LPPL 1.2+ and is redistributed here unmodified.

`paper.tex` also carries `\providecommand{\authormark}` and an empty
`\societylogo` as a fallback, so the document still builds if this file is ever
lost — the title page will just look slightly different.

## The ChkTeX warnings are false

Overleaf's linter flags two "errors" on the `\awaiting` definition:

```
Error: `]' expected, found `}'
Error: `}' expected, found `]'
```

`[TO FILL:` and `]` are literal characters sitting in different brace groups.
ChkTeX cannot tell those from mismatched delimiters. The document compiles.

## Expect 10 pages

If you get 11, the supplement was not compiled first. If the figures are missing,
the `figures/` folder is in the wrong place — check the log for
`WARNING: supplementary.aux missing` and for placeholder boxes reading `[TO FILL`.
