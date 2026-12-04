"""Community stocks (Negs profiles, 2026-12-03): renders and neutral greys; earlier stock pairs unchanged.

1. With --baseline: every earlier film on every earlier paper (print; slides in scan) renders bit for bit as with the
   baseline renderer, in each listed film model (the stock tables and the neutral filter table grew; indices moved).
2. Every community film renders a grey ramp and a ColorChecker chart (negatives in print on the default paper, slides
   in scan) with a typical look (auto exposure, DIR, grain, halation); every community print film prints the chart
   from three reference negatives and every community negative. The output must be finite, not black and not flat.
3. Neutral grey: a scene mid grey (0.184) printed with the panel's defaults as in fit_neutral_print_filters.py prints
   neutral; reports the worst |log(R/G)|, |log(B/G)| per film model over every pair with a community film or paper.

Usage: python community_stocks.py <candidate SpektraStillRenderer.exe> [--baseline <exe>] [--models 3 4 5]

Film model 5 (2026-12-04): included by default; the identity check (1.) covers only the models the baseline knows
(--identity-models, default 1-4); in model 5 the ramp is also rendered with RMS grain from the stock presets.
Exit code 1 on a failure.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "upstream-ofx" / "tools"))
sys.path.insert(0, str(ROOT / "tests" / "GrainMeanTests"))
import ofx_stock_lists as stocks  # noqa: E402
from compare_renderers import Worker, scene  # noqa: E402

GREY = 0.184
# Neutral fit conditions (fit_neutral_print_filters.py BASE).
NEUTRAL = {"input-color": "linear_rec709", "output-color": "linear_rec709", "spectral-method": "hanatos2026",
           "color-adaptation": "true", "auto-exposure": "false", "film-exposure": "0", "print-exposure": "0",
           "grain-model": "off", "halation-amount": "0", "scatter-amount": "0", "camera-diffusion-family": "off",
           "print-diffusion-family": "off", "scanner-enabled": "false", "dir-amount": "0"}
# A look as the panel makes it (auto exposure, DIR, grain, halation, scanner left at the renderer's defaults).
LOOK = {"input-color": "linear_rec709", "output-color": "srgb", "spectral-method": "hanatos2026",
        "color-adaptation": "true", "auto-exposure": "true", "grain-model": "production", "grain-seed": "7",
        "dir-amount": "1", "halation-amount": "1", "film-format": "35"}
REFERENCE_NEGATIVES = ("kodak_portra_400", "kodak_vision3_250d", "fujifilm_c200")
OLD_FILMS = [*stocks._LEGACY_FILM_ORDER, *stocks._ADDED_COLOR_FILMS]
OLD_PAPERS = list(stocks._LEGACY_PAPER_ORDER)
PYTHON_PROFILES = ROOT / "upstream-spektrafilm" / "src" / "spektrafilm" / "data" / "profiles"


def film_type(film: str) -> str:
    path = stocks.community_profile_path(film) if stocks.is_community(film) else PYTHON_PROFILES / f"{film}.json"
    return json.loads(path.read_text(encoding="utf-8"))["info"]["type"]


def colour_chart(width: int = 192, height: int = 128) -> np.ndarray:
    """24 ColorChecker 2005 patches (D50 xyY, adapted to D65 linear Rec.709) and a 12-step grey ramp below."""
    import colour

    data = colour.CCS_COLOURCHECKERS["ColorChecker 2005"]
    xyz = colour.xyY_to_XYZ(np.array(list(data.data.values())))
    rgb = colour.XYZ_to_RGB(xyz, "ITU-R BT.709", illuminant=data.illuminant,
                            chromatic_adaptation_transform="Bradford")
    image = np.ones((height, width, 4), np.float32)
    patch_w, patch_h = width // 6, (height * 3 // 4) // 4
    for index, value in enumerate(np.clip(rgb, 0.0, None)):
        row, column = divmod(index, 6)
        image[row * patch_h:(row + 1) * patch_h, column * patch_w:(column + 1) * patch_w, :3] = value
    ramp = np.geomspace(0.005, 1.6, 12)
    step = width // 12
    for index, value in enumerate(ramp):
        image[4 * patch_h:, index * step:(index + 1) * step, :3] = value
    return image


def grey_ramp(width: int = 192, height: int = 32) -> np.ndarray:
    image = np.ones((height, width, 4), np.float32)
    image[..., :3] = np.geomspace(0.002, 4.0, width, dtype=np.float32)[None, :, None]
    return image


def check_output(rgb: np.ndarray, label: str, failures: list[str]) -> None:
    values = rgb[..., :3]
    if not np.isfinite(values).all():
        failures.append(f"{label}: non-finite output")
    elif float(values.max()) <= 1e-4:
        failures.append(f"{label}: black output")
    elif float(np.ptp(values.mean(axis=2))) < 1e-3:
        failures.append(f"{label}: flat output")


def grey_imbalance(worker: Worker, options: dict) -> float:
    image = np.ones((8, 8, 4), np.float32)
    image[..., :3] = GREY
    r, g, b = (float(v) for v in worker.render(image, options)[..., :3].reshape(-1, 3).mean(axis=0))
    return max(abs(np.log(r / g)), abs(np.log(b / g)))


def identity(baseline: Worker, candidate: Worker, models: list[str]) -> int:
    image = scene(48, 32)
    differing = checked = 0
    for model in models:
        for paper in OLD_PAPERS:
            for film in OLD_FILMS:
                slide = film_type(film) == "positive"
                if slide and paper != OLD_PAPERS[0]:
                    continue  # scan mode does not read the paper
                options = {"stock": film, "paper": paper, "mode": "scan" if slide else "print", "input-color": "srgb",
                           "output-color": "srgb", "auto-exposure": "true", "grain-model": "off",
                           "color-adaptation": "true", "film-model": model}
                a = hashlib.sha256(baseline.render(image, options).tobytes()).hexdigest()
                b = hashlib.sha256(candidate.render(image, options).tobytes()).hexdigest()
                checked += 1
                if a != b:
                    differing += 1
                    print(f"DIFFERS model {model} {film} on {paper}")
    print(f"earlier stock pairs: {checked} renders compared, {differing} differing")
    return differing


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate")
    parser.add_argument("--baseline")
    parser.add_argument("--models", nargs="+", default=["1", "2", "3", "4", "5"])
    parser.add_argument("--identity-models", nargs="+", default=["1", "2", "3", "4"])
    args = parser.parse_args()
    failures: list[str] = []
    candidate = Worker(args.candidate)
    try:
        if args.baseline:
            baseline = Worker(args.baseline)
            try:
                if identity(baseline, candidate, [m for m in args.models if m in args.identity_models]):
                    failures.append("earlier stock pairs differ")
            finally:
                baseline.close()
        chart, ramp = colour_chart(), grey_ramp()
        renders = 0
        for model in args.models:
            for film in stocks.COMMUNITY_FILMS:
                slide = film_type(film) == "positive"
                options = dict(LOOK, stock=film, paper=stocks.DEFAULT_PAPER_STOCK, mode="scan" if slide else "print",
                               **{"film-model": model})
                for name, image in (("chart", chart), ("ramp", ramp)):
                    check_output(candidate.render(image, options), f"model {model} {film} {name}", failures)
                    renders += 1
                if model == "5":
                    rms = dict(options, **{"grain-model": "rms", "grain-rms-stock": "true"})
                    check_output(candidate.render(ramp, rms), f"model {model} {film} ramp, RMS grain", failures)
                    renders += 1
            for paper in stocks.COMMUNITY_PAPERS:
                negatives = [*REFERENCE_NEGATIVES, *(f for f in stocks.COMMUNITY_FILMS if film_type(f) == "negative")]
                for film in negatives:
                    options = dict(LOOK, stock=film, paper=paper, mode="print", **{"film-model": model})
                    check_output(candidate.render(chart, options), f"model {model} {film} on {paper}", failures)
                    renders += 1
        print(f"community renders: {renders}, failures so far: {len(failures)}")
        for model in args.models:
            worst = (0.0, "", "")
            pairs = 0
            for paper in stocks.PAPERS:
                for film in stocks.FILMS:
                    if not (stocks.is_community(film) or stocks.is_community(paper)) or film_type(film) == "positive":
                        continue
                    value = grey_imbalance(candidate, dict(NEUTRAL, stock=film, paper=paper, mode="print",
                                                           **{"film-model": model}))
                    pairs += 1
                    if not np.isfinite(value):
                        failures.append(f"model {model} {film} on {paper}: non-finite grey")
                    elif value > worst[0]:
                        worst = (value, film, paper)
            print(f"model {model}: mid grey over {pairs} community pairs, worst log imbalance {worst[0]:.2e}"
                  f" ({worst[1]} on {worst[2]})")
            if worst[0] > 5e-3:
                failures.append(f"model {model}: mid grey not neutral ({worst[0]:.2e})")
    finally:
        candidate.close()
    for failure in failures:
        print("FAIL", failure)
    print("PASS" if not failures else f"{len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
