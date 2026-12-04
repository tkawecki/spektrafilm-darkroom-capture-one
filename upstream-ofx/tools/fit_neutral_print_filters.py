"""Neutral print filters for film model 3, fitted with the still renderer (Spektrafilm C1, 2026-11-23).

Project decision: the neutral print filters are computed by this renderer
for each film/paper pair and film model version, not copied from upstream tables. For every negative film and paper
the magenta and yellow filters (Kodak CC) are adjusted until a scene mid grey (0.184, linear) prints neutral: equal
linear R, G and B in the output, with the panel's defaults (Hanatos 2026, colour adaptation on, no exposure offsets,
TH-KG3 enlarger). The cyan filter stays as in the starting table. Slide films are scanned directly and keep the
starting values.

Usage: python fit_neutral_print_filters.py <SpektraStillRenderer.exe> <start.json> <output.json> --profiles <dir> [--model 3]
The renderer must have been generated with <start.json> as its model 3 table (generate_profile_curves.py
--model3-neutral-filters), because its --magenta-filter/--yellow-filter options shift that table.
The output has the structure of neutral_print_filters.json; profiles and therefore these filters derive from
spektrafilm by Andrea Volpato (CC BY-SA 4.0).

Community stocks (2026-12-03): --community fits only the pairs with a community film or paper (Negs profiles,
upstream-ofx/Resources/data-community) and copies every other pair from <start.json> unchanged; with
--community-pairs-only the output holds only the community pairs (the film model 1/2 overlay
Resources/data-community/neutral_print_filters_model2.json, fitted with --model 2). Community profiles are read from
their own folder whatever --profiles says. Filters for community pairs derive from Negs profiles (CC BY-SA 4.0: Noah
Haasis, Fotufilm by MUAStudio Inc., Andrea Volpato; see SOURCE.md there).

Film model 5 (2026-12-04): --model 5 --profiles upstream-ofx/Resources/data-model5/profiles --fallback-profiles
upstream-spektrafilm/src/spektrafilm/data/profiles, all pairs (community included), start table = the model 3 table;
the renderer must have been generated with that start table as its model 5 table (--model5-neutral-filters).
Output: upstream-ofx/Resources/data-model5/neutral_print_filters.json.

Film model 5 reflectance methods (stage 5, 2026-12-04): --model 5 --spectral-method arctic2026beta04, start table =
the model 5 table; output upstream-ofx/Resources/data-model5/neutral_print_filters_reflectance.json, one table for
Arctic, Athanor and Mallett 2019 reflectance (each exposes an 18.4% grey at exactly (1, 1, 1)).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests" / "GrainMeanTests"))
from ofx_stock_lists import FILMS, PAPERS, community_profile_path, is_community  # noqa: E402
from compare_renderers import Worker  # noqa: E402

GREY = 0.184
BASE = {"input-color": "linear_rec709", "output-color": "linear_rec709", "spectral-method": "hanatos2026",
        "color-adaptation": "true", "auto-exposure": "false", "film-exposure": "0", "print-exposure": "0",
        "mode": "print", "grain-model": "off", "halation-amount": "0", "scatter-amount": "0",
        "camera-diffusion-family": "off", "print-diffusion-family": "off", "scanner-enabled": "false", "dir-amount": "0"}


def imbalance(worker: Worker, opts: dict, magenta: float, yellow: float) -> np.ndarray:
    image = np.ones((8, 8, 4), np.float32)
    image[..., :3] = GREY
    rgb = worker.render(image, dict(opts, **{"magenta-filter": f"{magenta:.6f}", "yellow-filter": f"{yellow:.6f}"}))
    r, g, b = (float(v) for v in rgb[..., :3].reshape(-1, 3).mean(axis=0))
    return np.array([np.log(r / g), np.log(b / g)])


def fit(worker: Worker, opts: dict, tolerance: float = 2e-5, step: float = 0.5) -> "tuple[float, float, float, int]":
    x = np.zeros(2)
    f = imbalance(worker, opts, *x)
    for iteration in range(12):
        if np.abs(f).max() < tolerance:
            return float(x[0]), float(x[1]), float(np.abs(f).max()), iteration
        jacobian = np.column_stack([(imbalance(worker, opts, *(x + step * e)) - f) / step for e in np.eye(2)])
        x = x - np.linalg.solve(jacobian, f)
        f = imbalance(worker, opts, *x)
    raise RuntimeError(f"no convergence for {opts['stock']} on {opts['paper']}: {f}")


FALLBACK_PROFILES: Path | None = None  # --fallback-profiles: stocks the --profiles folder does not ship


def film_type(profiles: Path, film: str) -> str:
    path = community_profile_path(film) if is_community(film) else profiles / f"{film}.json"
    if not path.is_file() and FALLBACK_PROFILES is not None:
        path = FALLBACK_PROFILES / f"{film}.json"
    return json.loads(path.read_text(encoding="utf-8"))["info"]["type"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("start", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--model", default="3")
    ap.add_argument("--profiles", type=Path, required=True, help="the profiles the model's tables were generated from")
    ap.add_argument("--community", action="store_true", help="fit only pairs with a community film or paper")
    ap.add_argument("--community-pairs-only", action="store_true", help="with --community: write only those pairs")
    ap.add_argument("--spectral-method", help="film model 5 reflectance methods: fit with this method (e.g. "
                    "arctic2026beta04); the renderer must have been generated with <start.json> as its reflectance table "
                    "(--model5-reflectance-neutral-filters, or none: then the model 5 table stands in)")
    ap.add_argument("--fallback-profiles", type=Path, help="film model 5: the model 3 profiles, for the six films the "
                    "experimental branch does not ship")
    a = ap.parse_args()
    global FALLBACK_PROFILES
    FALLBACK_PROFILES = a.fallback_profiles
    if a.community_pairs_only and not a.community:
        ap.error("--community-pairs-only needs --community")
    start = json.loads(a.start.read_text(encoding="utf-8"))
    out = {"_about": "Neutral print filters (Kodak CC, TH-KG3) of film model " + a.model + ", fitted with "
                     "SpektraStillRenderer by upstream-ofx/tools/fit_neutral_print_filters.py: a scene mid grey prints "
                     "neutral. Derived from spektrafilm profiles by Andrea Volpato, "
                     "https://github.com/andreavolpato/spektrafilm, CC BY-SA 4.0; modified by Spektrafilm C1."}
    if a.community:
        out["_about"] += (" Pairs with a community film or paper derive from the Negs profiles (CC BY-SA 4.0; Noah Haasis, "
                          "Fotufilm by MUAStudio Inc., Andrea Volpato), see upstream-ofx/Resources/data-community/SOURCE.md.")
    worker = Worker(a.exe)
    worst = 0.0
    try:
        for paper in PAPERS:
            table = {}
            for film in FILMS:
                community_pair = is_community(film) or is_community(paper)
                if a.community and not community_pair:
                    if not a.community_pairs_only:
                        table[film] = start[paper]["TH-KG3"][film]  # earlier pairs stay exactly as they were
                    continue
                c, m, y = start[paper]["TH-KG3"][film]
                if film_type(a.profiles, film) == "positive":
                    table[film] = [c, m, y]  # slides are scanned, never printed
                    continue
                opts = dict(BASE, stock=film, paper=paper, **{"film-model": a.model})
                if a.spectral_method:
                    opts["spectral-method"] = a.spectral_method
                dm, dy, residual, iterations = fit(worker, opts)
                worst = max(worst, residual)
                if m + dm < 0.0 or y + dy < 0.0:
                    # The renderer clamps a filter at 0 CC, so a negative solution would not be the neutral one.
                    raise RuntimeError(f"negative filter for {film} on {paper}: M {m + dm:.2f}, Y {y + dy:.2f}")
                table[film] = [c, m + dm, y + dy]
                print(f"{paper:28s} {film:26s} M {m:7.2f} -> {m + dm:7.2f}  Y {y:7.2f} -> {y + dy:7.2f}  ({iterations} it)")
            if table:
                out[paper] = {"TH-KG3": table}
    finally:
        worker.close()
    a.output.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {a.output}; worst remaining log imbalance {worst:.1e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
