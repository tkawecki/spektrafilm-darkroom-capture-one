"""Film model 5, stage 5: robustness of the reflectance spectral reconstructions (Arctic 2026, Athanor 2026, Mallett
2019 reflectance), renderer only (Hanatos 2026 for comparison).

For each method and film, with input spectral gamut compression on and off:
- a chromaticity field: every CIE 1931 xy chromaticity on a grid inside the spectral locus (and on it), at two
  luminances, given to the renderer as ROMM-encoded ProPhoto (points ProPhoto cannot hold are left out), checked for
  non-finite values in the film exposure (film-log tap) and the output, and for "black specks": pixels whose
  brightest channel exposure is more than 100x below mid grey although the input has 18% or 50% luminance;
- a neutral ramp (2^-9..2^3 x 18%): largest channel spread of the film log exposure (a neutral must stay neutral).
Also checks that the renderer refuses the reflectance methods for film models 1-4 with a message naming film model 5.

Usage (Python with numpy and colour-science, e.g. artifacts/model5/venv-exp):
  python model5_reflectance_check.py <SpektraStillRenderer.exe> [--json out.json]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "GrainMeanTests"))
from compare_renderers import Worker  # noqa: E402

METHODS = ("arctic2026beta04", "athanor2026beta2_1", "mallett2019_reflectance", "hanatos2026")
FILMS = (("kodak_portra_400", "print"), ("kodak_vision3_500t", "print"), ("fujifilm_velvia_100", "scan"),
         ("kodak_ektar_100", "print"))
BASE = {"paper": "kodak_portra_endura", "input-color": "prophoto", "output-color": "srgb", "film-model": "5",
        "auto-exposure": "false", "film-exposure": "0", "print-exposure": "0", "film-format": "35",
        "grain-model": "off", "halation-amount": "0", "scatter-amount": "0", "camera-diffusion-family": "off",
        "print-diffusion-family": "off", "dir-amount": "0", "dir-diffusion": "0", "scanner-enabled": "false",
        "color-adaptation": "true"}
SPECK_LOG = -2.0  # brightest channel 100x below mid grey


def romm_encode(linear: np.ndarray) -> np.ndarray:
    linear = np.clip(linear, 0.0, None)
    return np.where(linear < 1.0 / 512.0, 16.0 * linear, linear ** (1.0 / 1.8))


def chromaticity_field(step: float = 0.004) -> "tuple[np.ndarray, np.ndarray]":
    """ROMM ProPhoto image of xy chromaticities inside the CIE 1931 locus (rows: Y = 0.18, then Y = 0.5) and the mask
    of valid pixels."""
    import colour
    from matplotlib.path import Path as Polygon

    cmfs = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(colour.SpectralShape(380, 700, 1))
    locus = colour.XYZ_to_xy(cmfs.values)
    polygon = Polygon(np.vstack([locus, locus[:1]]))
    xs, ys = np.arange(0.0, 0.76, step), np.arange(0.0, 0.86, step)
    xx, yy = np.meshgrid(xs, ys)
    inside = polygon.contains_points(np.stack([xx.ravel(), yy.ravel()], -1), radius=1e-6).reshape(xx.shape)
    d65 = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]
    rows, masks = [], []
    for luminance in (0.18, 0.5):
        xyz = np.stack([xx / np.maximum(yy, 1e-9) * luminance, np.full_like(xx, luminance),
                        (1 - xx - yy) / np.maximum(yy, 1e-9) * luminance], -1)
        rgb = colour.XYZ_to_RGB(xyz, "ProPhoto RGB", illuminant=d65, chromatic_adaptation_transform="CAT16",
                                apply_cctf_encoding=False)
        valid = inside & np.all(rgb >= 0.0, axis=-1) & np.all(rgb <= 1.5, axis=-1)
        rows.append(np.where(valid[..., None], rgb, luminance))
        masks.append(valid)
    image = np.ones((2 * xx.shape[0], xx.shape[1], 4), np.float32)
    image[..., :3] = romm_encode(np.concatenate(rows, 0))
    return image, np.concatenate(masks, 0)


def neutral_ramp(width: int = 256) -> np.ndarray:
    image = np.ones((4, width, 4), np.float32)
    image[..., :3] = romm_encode(0.18 * 2.0 ** np.linspace(-9, 3, width))[None, :, None]
    return image


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("--json")
    a = ap.parse_args()
    field, mask = chromaticity_field()
    ramp = neutral_ramp()
    worker = Worker(a.exe)
    report, failures = {}, 0
    try:
        for model in ("1", "4"):
            for method in ("arctic2026beta04", "athanor2026beta2_1", "mallett2019_reflectance"):
                try:
                    worker.render(ramp, dict(BASE, stock="kodak_portra_400", mode="print", **{"film-model": model,
                                                                                            "spectral-method": method}))
                    refused = False
                except RuntimeError as error:
                    refused = "film model 5" in str(error)
                failures += not refused
                print(f"film model {model} {method:20s} {'refused' if refused else 'NOT REFUSED'}")
        print(f"chromaticity field: {int(mask.sum())} chromaticities inside the locus held by ProPhoto")
        for method in METHODS:
            for stock, mode in FILMS:
                for compression in ("true", "false"):
                    options = dict(BASE, stock=stock, mode=mode, **{"spectral-method": method,
                                                                     "color-input-compression": compression})
                    log = worker.render(field, dict(options, **{"debug-tap": "film-log"}))[..., :3]
                    out = worker.render(field, options)[..., :3]
                    ramp_log = worker.render(ramp, dict(options, **{"debug-tap": "film-log"}))[..., :3]
                    nonfinite = int((~np.isfinite(log[mask])).sum() + (~np.isfinite(out[mask])).sum())
                    brightest = np.max(log, axis=-1)[mask]
                    specks = int((brightest < SPECK_LOG).sum())
                    spread = float(np.max(ramp_log.max(-1) - ramp_log.min(-1)))
                    key = f"{method} {stock} compression {compression}"
                    report[key] = {"nonfinite": nonfinite, "specks": specks, "lowest_brightest_log": float(brightest.min()),
                                   "neutral_spread_log": spread}
                    bad = nonfinite or spread > 1e-3 or (specks and method != "arctic2026beta04")
                    failures += bool(bad)
                    print(f"{key:62s} non-finite {nonfinite:4d}  specks {specks:5d}  lowest brightest log "
                          f"{brightest.min():7.3f}  neutral spread {spread:.5f}{'  FAIL' if bad else ''}", flush=True)
    finally:
        worker.close()
    if a.json:
        Path(a.json).write_text(json.dumps(report, indent=2))
    print("FAIL" if failures else "PASS", failures)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
