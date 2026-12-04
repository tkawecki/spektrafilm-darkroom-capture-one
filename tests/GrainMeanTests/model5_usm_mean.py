"""Film model 5: the multiplicative grain unsharp mask conserves the density (mean preservation).

Renders flat grey patches (negative, scan mode, film-density tap, grain mean restore off) at film model 5 with the
unsharp mask on and off (SPEKTRAFILM_VULKAN_MODEL5_GRAIN_USM=0) and the same seed, for production and RMS grain, and
reports per channel: the frame's total density on / off (the reference renormalizes each channel's total exactly,
so this must be 1 within float rounding), the largest patch mean shift on / off (relative), and the pixel grain
standard deviation on / off (the sharpening). Also checks the output stays finite.

Usage: python model5_usm_mean.py <SpektraStillRenderer.exe> [--size 3000x2000] [--json out]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare_renderers import Worker  # noqa: E402

LEVELS = [0.01, 0.03, 0.08, 0.18, 0.4, 0.9, 2.0]
BASE = {"stock": "kodak_portra_400", "paper": "kodak_portra_endura", "mode": "scan", "input-color": "linear_rec709",
        "output-color": "srgb", "film-model": "5", "auto-exposure": "false", "film-exposure": "0",
        "halation-amount": "0", "scatter-amount": "0", "camera-diffusion-family": "off", "dir-amount": "0",
        "grain-mean-restore": "false", "grain-seed": "11", "debug-tap": "film-density"}
CONFIGS = {"production": {"grain-model": "production"}, "rms (stock)": {"grain-model": "rms", "grain-rms-stock": "true"},
           "rms, Vision3 500T": {"grain-model": "rms", "grain-rms-stock": "true", "stock": "kodak_vision3_500t"}}


def patches(width: int, height: int) -> np.ndarray:
    image = np.ones((height, width, 4), np.float32)
    step = width // len(LEVELS)
    for i, level in enumerate(LEVELS):
        image[:, i * step:(i + 1) * step, :3] = level
    return image


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("--size", default="3000x2000")
    ap.add_argument("--json")
    a = ap.parse_args()
    width, height = map(int, a.size.split("x"))
    image = patches(width, height)
    step = width // len(LEVELS)
    on, off = Worker(a.exe), Worker(a.exe, env_extra={"SPEKTRAFILM_VULKAN_MODEL5_GRAIN_USM": "0"})
    report = {}
    failures = 0
    try:
        for name, extra in CONFIGS.items():
            options = dict(BASE, **extra)
            a_on = on.render(image, options)[..., :3].astype(np.float64)
            a_off = off.render(image, options)[..., :3].astype(np.float64)
            finite = bool(np.isfinite(a_on).all())
            total = a_on.sum(axis=(0, 1)) / a_off.sum(axis=(0, 1))
            shifts, sharpen = [], []
            for i in range(len(LEVELS)):
                part_on = a_on[8:-8, i * step + 8:(i + 1) * step - 8]
                part_off = a_off[8:-8, i * step + 8:(i + 1) * step - 8]
                mean_off = part_off.mean(axis=(0, 1))
                shifts.append((part_on.mean(axis=(0, 1)) - mean_off) / np.maximum(mean_off, 1e-6))
                sharpen.append(part_on.std(axis=(0, 1)) / np.maximum(part_off.std(axis=(0, 1)), 1e-12))
            shifts, sharpen = np.array(shifts), np.array(sharpen)
            # The frame total is renormalized on the absolute density (floor included); the net density differs from
            # it by the constant floor, so its ratio stays within 1e-4.
            bad = not finite or np.abs(total - 1.0).max() > 1e-4
            failures += bad
            report[name] = {"finite": finite, "total density on/off": total.tolist(),
                            "largest patch mean shift": float(np.abs(shifts).max()),
                            "patch mean shift": shifts.tolist(), "grain std on/off": sharpen.tolist()}
            print(f"{'FAIL' if bad else 'ok  '} {name:20s} total on/off {np.round(total, 7)}  largest patch shift "
                  f"{np.abs(shifts).max():.5f}  grain std on/off {sharpen.min():.2f}-{sharpen.max():.2f}  finite {finite}")
    finally:
        on.close()
        off.close()
    if a.json:
        Path(a.json).write_text(json.dumps(report, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
