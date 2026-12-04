"""Film model 5, stage 1: input and output gamut compression knees against the reference's experimental branch.

Renders the synthetic chart of stage_parity.py with the renderer at film model 5 (and model 4 for comparison) and
with the Python reference at experimental 28bf883 (CAM16-UCS output as in model 4/5), and reports for the
saturated regions of the chart (hue sweeps at saturation 0.7 and 1.0, primaries and secondaries, which include
colours outside the spectral locus):

- film log exposure after removing each channel's mean offset on the neutral ramp (a per-channel constant in log
  exposure is the white normalization, stage 2, not the gamut compression), max and mean absolute difference;
- output (x255), max and mean absolute difference;
- non-finite values in an extreme input (ProPhoto primaries and secondaries up to 4x white, ROMM-encoded, and
  near-black), for the renderer at model 5.

Usage (Python with the reference's dependencies, e.g. artifacts/model5/venv-exp):
  python model5_gamut_check.py <SpektraStillRenderer.exe> <experimental src> [--our-filters json] [--json out]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage_parity as sp  # noqa: E402

SATURATED = ("hues, saturation 0.7", "hues, saturation 1.0", "primaries and secondaries")
CASES = {
    "portra400-endura": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print"),
    "vision3-500t-endura": dict(stock="kodak_vision3_500t", paper="kodak_portra_endura", mode="print"),
    "velvia100-scan": dict(stock="fujifilm_velvia_100", paper="kodak_portra_endura", mode="scan"),
}


def extreme_input(size: int = 64) -> np.ndarray:
    """ROMM-encoded ProPhoto primaries/secondaries from near black to 4x white (beyond the decoding table's 1.5)."""
    colours = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 1, 1], [1, 0, 1], [1, 1, 0], [1, 1, 1]], np.float32)
    levels = np.geomspace(1e-4, 4.0, size)
    img = np.ones((len(colours) * 4, size, 4), np.float32)
    for i, c in enumerate(colours):
        img[i * 4:(i + 1) * 4, :, :3] = (c[None, :] * levels[:, None]) ** (1 / 1.8)
    return img


def region_rows(regions: dict, names) -> np.ndarray:
    return np.concatenate([np.arange(*regions[name]) for name in names])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("reference_src")
    ap.add_argument("--our-filters", type=Path)
    ap.add_argument("--json")
    a = ap.parse_args()
    sys.argv = [sys.argv[0], a.exe, a.reference_src, "--reference", "experimental"] + (
        ["--our-filters", str(a.our_filters)] if a.our_filters else [])
    sys.path.insert(0, a.reference_src)
    sp.EXPERIMENTAL = True
    sp.OUR_FILTERS = json.loads(a.our_filters.read_text(encoding="utf-8")) if a.our_filters else None
    sp.patch_experimental()
    from spektrafilm.runtime.pipeline import SimulationPipeline
    from spektrafilm.runtime.topology import Tap

    img, regions = sp.chart()
    rows = region_rows(regions, SATURATED)
    neutral = np.arange(*regions["neutral ramp"])
    worker = sp.Worker(a.exe)
    report = {}
    try:
        for name, case in CASES.items():
            params = sp.python_params(dict(case, model="5"))
            pipeline = SimulationPipeline(params)
            ref_log = pipeline.process(img[..., :3].astype(np.float64), collect=Tap.LOG_E_FILM)
            ref_out = pipeline.process(img[..., :3].astype(np.float64), collect=Tap.RGB_OUT)
            report[name] = {}
            for model in ("4", "5"):
                opts = sp.our_options(dict(case, model=model), params)
                log = worker.render(img, dict(opts, **{"debug-tap": "film-log"}))[..., :3].astype(np.float64)
                out = worker.render(img, opts)[..., :3].astype(np.float64)
                offset = (log[neutral] - ref_log[neutral]).reshape(-1, 3).mean(axis=0)
                residual = np.abs(log[rows] - ref_log[rows] - offset)
                out_diff = np.abs(out[rows] - ref_out[rows]) * 255.0
                report[name][f"model {model}"] = {
                    "neutral log offset": [round(float(v), 5) for v in offset],
                    "saturated log max": float(residual.max()), "saturated log mean": float(residual.mean()),
                    "saturated output max": float(out_diff.max()), "saturated output mean": float(out_diff.mean()),
                }
            extreme = extreme_input()
            opts5 = sp.our_options(dict(case, model="5"), params)
            nonfinite = 0
            for tap in ("film-log", "film-density", "output"):
                o = dict(opts5) if tap == "output" else dict(opts5, **{"debug-tap": tap})
                nonfinite += int((~np.isfinite(worker.render(extreme, o))).sum())
            report[name]["model 5 non-finite (extreme input)"] = nonfinite
            print(name)
            for key, value in report[name].items():
                print(f"  {key}: {value}")
    finally:
        worker.close()
    if a.json:
        Path(a.json).write_text(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
