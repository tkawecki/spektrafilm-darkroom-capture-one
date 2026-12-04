"""Film model 5, stage 3: nonlinear (Langmuir) DIR couplers on grey ramps against the reference's experimental branch.

A ROMM-encoded grey ramp (-10 to +3 EV around mid grey, at film exposure 0 and +4 EV) is developed by the renderer
(film model 5, film-density tap, the renderer's own model 5 coupler gammas) and by the Python reference at
experimental 28bf883 (cmy_film tap, its couplers.toml presets), spatial and stochastic effects off, for several films
and DIR settings. Reported: the largest film density difference, and whether the renderer's DIR guard (film model 4
idea, recomputed for the Langmuir model) limits the setting; where it does, Python's curve folds and the difference
is expected.

Usage (Python with the reference's dependencies, e.g. artifacts/model5/venv-exp):
  python model5_dir_ramp.py <SpektraStillRenderer.exe> <experimental src> [--json out]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage_parity as sp  # noqa: E402
from dir_guard_sweep import ramp, wrong_way  # noqa: E402

FILMS = ["kodak_portra_400", "kodak_ektar_100", "kodak_gold_200", "fujifilm_c200", "kodak_vision3_500t",
         "kodak_vision3_250d", "fujifilm_velvia_100", "fujifilm_provia_100f", "kodak_ektachrome_100"]
SETTINGS = {"default (1, 1, 1)": (1.0, 1.0, 1.0), "amount 1.5": (1.5, 1.0, 1.0),
            "inhibition 1.5 / 1.2": (1.0, 1.5, 1.2), "strong (2, 2, 2)": (2.0, 2.0, 2.0)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("reference_src")
    ap.add_argument("--json")
    a = ap.parse_args()
    sys.path.insert(0, a.reference_src)
    sp.EXPERIMENTAL = True
    sp.patch_experimental()
    from spektrafilm.runtime.pipeline import SimulationPipeline
    from spektrafilm.runtime.topology import Tap

    image = ramp(1024)
    worker = sp.Worker(a.exe)
    report = {}
    try:
        for film in FILMS:
            from spektrafilm.runtime.params_builder import init_params
            positive = init_params(film_profile=film).film.is_positive
            case = dict(stock=film, paper="kodak_portra_endura", mode="scan" if positive else "print", model="5", dir=True)
            report[film] = {}
            for label, (amount, same, inter) in SETTINGS.items():
                worst = 0.0
                folds_python = folds_ours = 0
                for ev in (0.0, 4.0):
                    params = sp.python_params(dict(case, film_ev=ev))
                    d = params.film_render.dir_couplers
                    d.amount, d.inhibition_samelayer, d.inhibition_interlayer = amount, same, inter
                    ref = SimulationPipeline(params).process(image[..., :3].astype(np.float64), collect=Tap.CMY_FILM)[1]
                    opts = sp.our_options(dict(case, film_ev=ev), params)
                    ours = worker.render(image, dict(opts, **{"debug-tap": "film-density"}))[1, :, :3].astype(np.float64)
                    worst = max(worst, float(np.abs(ours - ref).max()))
                    folds_python += wrong_way(ref, positive)[0]
                    folds_ours += wrong_way(ours, positive)[0]
                report[film][label] = {"max density difference": worst, "python fold steps": folds_python,
                                       "renderer fold steps": folds_ours}
                print(f"{film:24s} {label:22s} max diff {worst:.5f}  folds python {folds_python:4d}  renderer {folds_ours}",
                      flush=True)
    finally:
        worker.close()
    if a.json:
        Path(a.json).write_text(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
