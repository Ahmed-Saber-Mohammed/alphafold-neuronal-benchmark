#!/usr/bin/env python3
"""
21_kaggle_launch.py

Push run_kaggle.ipynb to Kaggle as a server-side batch run, watch it, bring the
results home.

Why this exists. A Kaggle "commit" runs on Kaggle's machines, not in a browser tab:
once pushed it survives a closed laptop, which is the whole reason this project
moved off Colab (see PROTOCOL_RUNS.md for the three runtime losses that prompted it).
Driving it through the API rather than the web UI means no browser has to stay open
and no popup has to be clicked.

Authentication is yours to do, once:

    .venv/bin/kaggle auth login

That opens a browser, you approve, and the credentials cache locally. This script
never handles your token.

Usage:
    .venv/bin/python scripts/21_kaggle_launch.py push core   # A1+A2 primary, ~2.9 h
    .venv/bin/python scripts/21_kaggle_launch.py push rest   # arms T, V and Set B, ~9.3 h
    .venv/bin/python scripts/21_kaggle_launch.py status   # one status line
    .venv/bin/python scripts/21_kaggle_launch.py watch    # poll until it ends
    .venv/bin/python scripts/21_kaggle_launch.py fetch    # download into predictions/
"""
import json
import shutil
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KDIR = ROOT / "kaggle_run"
NB = ROOT / "run_kaggle.ipynb"
SLUG = "axon-guidance-colabfold-arms"
KAGGLE = ROOT / ".venv" / "bin" / "kaggle"
ACCEL = "NvidiaTeslaT4"          # the CLI's name for GPU T4 x2


def kag(*args, check=True):
    r = subprocess.run([str(KAGGLE), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.exit(f"kaggle {' '.join(args)} failed:\n{r.stdout}\n{r.stderr}")
    return (r.stdout + r.stderr).strip()


def username():
    """Whoever is logged in. Needed for the kernel id, which is <user>/<slug>."""
    out = kag("config", "view", check=False)
    for line in out.splitlines():
        if "username" in line.lower():
            return line.split(":")[-1].strip().strip("'\"")
    out = kag("auth", "whoami", check=False)
    if out and "not" not in out.lower() and " " not in out.strip():
        return out.strip()
    sys.exit("Could not determine the Kaggle username. Run:  "
             f"{KAGGLE} auth login")


def kid():
    return f"{username()}/{SLUG}"


def set_stage(stage):
    """Rewrite the STAGE line in the notebook copy that gets pushed."""
    nb = json.loads((KDIR / NB.name).read_text())
    hits = 0
    for c in nb["cells"]:
        if c["cell_type"] != "code":
            continue
        for i, line in enumerate(c["source"]):
            if line.startswith("STAGE = "):
                c["source"][i] = f"STAGE = {stage!r}\n"
                hits += 1
    if hits != 1:
        sys.exit(f"expected exactly one STAGE line, found {hits}")
    (KDIR / NB.name).write_text(json.dumps(nb, indent=1))


def cmd_push(stage="core"):
    if not NB.exists():
        sys.exit(f"{NB} missing -- run scripts/20_make_kaggle_notebook.py first")
    KDIR.mkdir(exist_ok=True)
    shutil.copy(NB, KDIR / NB.name)
    set_stage(stage)
    print(f"stage: {stage}")
    meta = {
        "id": kid(),
        "title": "Axon-guidance ColabFold arms",
        "code_file": NB.name,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": True,
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
    }
    (KDIR / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
    print(f"pushing {kid()} with accelerator {ACCEL} ...")
    print(kag("kernels", "push", "-p", str(KDIR), "--accelerator", ACCEL))
    print("\nIt is now running on Kaggle's machines. You can close everything.")
    print(f"  watch:  .venv/bin/python {Path(__file__).name} watch")


def cmd_status():
    print(kag("kernels", "status", kid(), check=False))


STATUS_RE = re.compile(r'status\s+"?KernelWorkerStatus\.([A-Z_]+)', re.I)
TERMINAL = {"COMPLETE", "ERROR", "CANCEL", "CANCELLED", "CANCELED", "KERNELWORKERDONE"}


def cmd_watch(poll=300, max_consecutive_failures=24):
    """Poll until the kernel reaches a terminal state.

    Only the parsed KernelWorkerStatus decides anything. The previous version
    searched the whole reply for the substrings "complete", "error" and "cancel",
    so any message merely CONTAINING one of them ended the watch -- and on
    2026-12-29 a DNS failure ("NameResolutionError ... Max retries exceeded")
    did exactly that: the watcher exited 0 and reported the run finished while
    it was still QUEUED. A transient network fault must never be mistaken for
    the run's outcome.

    An unparseable reply is therefore treated as "ask again later", with
    exponential backoff, and only gives up after max_consecutive_failures in a
    row -- which it reports as an unknown outcome, never as success.
    """
    t0, fails, state = time.time(), 0, None
    while True:
        raw = kag("kernels", "status", kid(), check=False)
        m = STATUS_RE.search(raw)
        h = (time.time() - t0) / 3600
        if not m:
            fails += 1
            wait = min(poll, 20 * 2 ** min(fails, 4))
            print(f"[{h:5.2f} h] no status in reply ({fails}/"
                  f"{max_consecutive_failures}), retrying in {wait}s: "
                  f"{raw.splitlines()[0][:120] if raw else '(empty)'}", flush=True)
            if fails >= max_consecutive_failures:
                print(f"[{h:5.2f} h] giving up: could not read the status "
                      f"{fails} times running. The run's outcome is UNKNOWN -- "
                      f"check the notebook page before assuming anything.",
                      flush=True)
                return 2
            time.sleep(wait)
            continue
        fails = 0
        state = m.group(1).upper()
        print(f"[{h:5.2f} h] {state}", flush=True)
        if state in TERMINAL:
            return 0 if state == "COMPLETE" else 1
        time.sleep(poll)


def cmd_fetch():
    out = ROOT / "kaggle_output"
    out.mkdir(exist_ok=True)
    print(kag("kernels", "output", kid(), "-p", str(out)))
    zips = sorted(out.glob("predictions_*.zip"))
    if not zips:
        sys.exit(f"no predictions zip in {out} -- check the run's log there")
    best = max(zips, key=lambda p: p.stat().st_size)
    dest = ROOT / "predictions"
    dest.mkdir(exist_ok=True)
    subprocess.run(["unzip", "-q", "-o", str(best), "-d", str(dest)], check=True)
    n = len(list(dest.rglob("*_unrelaxed_rank_001*.pdb")))
    print(f"unpacked {best.name} -> predictions/  ({n} rank_001 models)")
    print("next:  .venv/bin/python scripts/08_check_predictions.py")


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "status"
    if c == "push":
        cmd_push(sys.argv[2] if len(sys.argv) > 2 else "core")
    else:
        {"status": cmd_status, "watch": cmd_watch,
         "fetch": cmd_fetch}.get(c, cmd_status)()
