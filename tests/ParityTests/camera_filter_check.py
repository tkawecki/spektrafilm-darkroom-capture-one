"""Sanity of the camera (taking) colour filters in every film model and spectral reconstruction (2026-12-04).

There is no Python reference with camera filters for film models 1-4, so this checks behaviour instead of parity: a
uniform 18.4% grey (linear Rec.709 input) and a colour chart are rendered with every filter, in print and scan (negative,
inverted), with automatic exposure on and off. Checked:
- every output is finite;
- methods that keep the filter's cast on grey (Hanatos 2025/2026 in every model, Mallett 2019 in models 1-4): grey turns
  warmer through every warming filter and cooler through every cooling filter, ordered W2 < W4 < W10 < W12 and
  C2 < C4 < C8 < C12 (warmth = ln(R/B) of the linear output, relative to no filter);
- methods that balance each film layer on its own filtered grey (the reflectance tables, Mallett 2019 in film model 5,
  as the reference's experimental branch does): grey stays neutral (|warmth change| < 0.01);
- with automatic exposure, a warming or cooling filter changes the grey's brightness by less than 0.35 EV.
Prints one line per configuration and a summary; exit code 1 on a failed check.

Usage: python camera_filter_check.py <SpektraStillRenderer.exe> [--json out.json] [--models 1 2 3 4 5]
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "GrainMeanTests"))
from compare_renderers import Worker  # noqa: E402

FILTERS = ["none", "hoya_w2", "hoya_w4", "hoya_w10", "hoya_w12", "hoya_c2", "hoya_c4", "hoya_c8", "hoya_c12",
           "hoya_82a", "hoya_fl_day", "hoya_fl_w", "hoya_skylight_1b", "hoya_x0", "hoya_x1", "hoya_y2", "hoya_ya3",
           "hoya_r1"]
WARMING = ["hoya_w2", "hoya_w4", "hoya_w10", "hoya_w12"]
COOLING = ["hoya_c2", "hoya_c4", "hoya_c8", "hoya_c12"]
BASE = {"stock": "kodak_portra_400", "paper": "kodak_portra_endura", "input-color": "linear_rec709",
        "output-color": "linear_rec709", "film-format": "35", "grain-model": "off", "halation-amount": "0",
        "scatter-amount": "0", "camera-diffusion-family": "off", "print-diffusion-family": "off",
        "color-adaptation": "true", "dir-amount": "0"}
SIZE = 48


def grey_frame() -> np.ndarray:
    img = np.ones((SIZE, SIZE, 4), np.float32)
    img[..., :3] = 0.184
    return img


def chart_frame() -> np.ndarray:
    rng = np.random.default_rng(5)
    img = np.ones((SIZE, SIZE, 4), np.float32)
    img[..., :3] = rng.uniform(0.0, 1.0, (SIZE, SIZE, 3)) ** 2.2
    img[:8, :, :3] = [[1.0, 0.0, 0.0]]  # saturated primaries
    img[8:16, :, :3] = [[0.0, 0.0, 1.0]]
    return img


def methods_for(model: str) -> list[str]:
    methods = ["hanatos2026", "hanatos2025", "mallett2019"]
    return methods + (["arctic2026beta04", "athanor2026beta2_1", "mallett2019_reflectance"] if model == "5" else [])


def balanced_per_layer(model: str, method: str) -> bool:
    return method in ("arctic2026beta04", "athanor2026beta2_1", "mallett2019_reflectance") or \
        (method == "mallett2019" and model == "5")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("exe")
    parser.add_argument("--json")
    parser.add_argument("--models", nargs="+", default=["1", "2", "3", "4", "5"])
    args = parser.parse_args()
    worker = Worker(args.exe)
    grey, chart = grey_frame(), chart_frame()
    failures, report = [], []
    try:
        for model in args.models:
            for method in methods_for(model):
                for mode in ("print", "scan_inverted"):
                    for auto in ("true", "false"):
                        options = dict(BASE, **{"spectral-method": method, "mode": mode, "auto-exposure": auto})
                        if model != "1":
                            options["film-model"] = model
                        rows = {}
                        for key in FILTERS:
                            o = dict(options, **{"camera-filter": key})
                            out = worker.render(grey, o)[..., :3].astype(np.float64)
                            colour = worker.render(chart, o)[..., :3]
                            finite = bool(np.isfinite(out).all() and np.isfinite(colour).all())
                            rgb = out[8:-8, 8:-8].reshape(-1, 3).mean(axis=0)
                            rows[key] = {"rgb": rgb.tolist(), "finite": finite,
                                         "warmth": math.log(max(rgb[0], 1e-9) / max(rgb[2], 1e-9)),
                                         "ev": math.log2(max(float(rgb @ [0.2126, 0.7152, 0.0722]), 1e-12))}
                            if not finite:
                                failures.append(f"model {model} {method} {mode} ae={auto} {key}: non-finite output")
                        none = rows["none"]
                        for row in rows.values():
                            row["dwarmth"] = row["warmth"] - none["warmth"]
                            row["dev"] = row["ev"] - none["ev"]
                        tag = f"model {model} {method:24s} {mode:13s} ae={auto:5s}"
                        warm = [rows[k]["dwarmth"] for k in WARMING]
                        cool = [rows[k]["dwarmth"] for k in COOLING]
                        if balanced_per_layer(model, method):
                            worst = max(abs(r["dwarmth"]) for r in rows.values())
                            if worst >= 0.01:
                                failures.append(f"{tag}: grey not neutral through a filter ({worst:.4f})")
                        else:
                            if not (0 < warm[0] < warm[1] < warm[2] < warm[3]):
                                failures.append(f"{tag}: warming order/direction {warm}")
                            if not (0 > cool[0] > cool[1] > cool[2] > cool[3]):
                                failures.append(f"{tag}: cooling order/direction {cool}")
                        if auto == "true":
                            worst_ev = max(abs(rows[k]["dev"]) for k in WARMING + COOLING)
                            if worst_ev >= 0.35:
                                failures.append(f"{tag}: auto exposure leaves {worst_ev:.2f} EV through a filter")
                        print(f"{tag} warm " + " ".join(f"{v:+.3f}" for v in warm) + " | cool "
                              + " ".join(f"{v:+.3f}" for v in cool) + " | EV W12 "
                              + f"{rows['hoya_w12']['dev']:+.2f} C12 {rows['hoya_c12']['dev']:+.2f} "
                              + f"R1 {rows['hoya_r1']['dev']:+.2f} | dwarmth Y2 {rows['hoya_y2']['dwarmth']:+.3f} "
                              + f"R1 {rows['hoya_r1']['dwarmth']:+.3f}", flush=True)
                        report.append({"model": model, "method": method, "mode": mode, "auto_exposure": auto,
                                       "filters": rows})
    finally:
        worker.close()
    if args.json:
        Path(args.json).write_text(json.dumps({"failures": failures, "report": report}, indent=1))
    for failure in failures:
        print("FAIL " + failure)
    print(f"{len(report)} configurations x {len(FILTERS)} filters; {len(failures)} failed checks")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
