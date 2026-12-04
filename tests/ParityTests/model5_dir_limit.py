"""Film model 5: from which DIR amount does the renderer's DIR guard start to limit a film? (input for DirToneGuard)

For every film of the renderer, DIR amount a (inhibitions 1, so the panel's effective strength equals a) is raised in
steps; the renderer's film density on a grey ramp (film model 5, -10 to +3 EV at film exposure 0 and +4 EV) is
compared with the Python reference at experimental 28bf883, which has no guard. The first amount at which they differ
by more than 0.01 density is where the guard engages for that film (or the reference's own curve folds).

Usage (Python with the reference's dependencies; reference_src must also hold the community profiles):
  python model5_dir_limit.py <SpektraStillRenderer.exe> <experimental src> [--json out]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "upstream-ofx/tools"))
import stage_parity as sp  # noqa: E402
from dir_guard_sweep import ramp  # noqa: E402
from ofx_stock_lists import FILMS  # noqa: E402

AMOUNTS = [round(1.0 + 0.05 * i, 2) for i in range(21)]  # 1.0 .. 2.0
TOLERANCE = 0.01  # default settings agree within 0.0023 (model5_dir_ramp.py)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("reference_src")
    ap.add_argument("--json")
    a = ap.parse_args()
    sys.path.insert(0, a.reference_src)
    sp.EXPERIMENTAL = True
    import warnings
    warnings.filterwarnings("ignore")
    from spektrafilm.runtime.params_builder import init_params
    sp.patch_experimental()
    from spektrafilm.runtime.pipeline import SimulationPipeline
    from spektrafilm.runtime.topology import Tap

    image = ramp(512)
    worker = sp.Worker(a.exe)
    report = {}
    try:
        for film in FILMS:
            positive = init_params(film_profile=film).film.is_positive
            case = dict(stock=film, paper="kodak_portra_endura", mode="scan" if positive else "print", model="5", dir=True)
            first = None
            for amount in AMOUNTS:
                worst = 0.0
                for ev in (0.0, 4.0):
                    params = sp.python_params(dict(case, film_ev=ev))
                    params.film_render.dir_couplers.amount = amount
                    ref = SimulationPipeline(params).process(image[..., :3].astype(np.float64), collect=Tap.CMY_FILM)[1]
                    opts = sp.our_options(dict(case, film_ev=ev), params)
                    ours = worker.render(image, dict(opts, **{"debug-tap": "film-density"}))[1, :, :3]
                    worst = max(worst, float(np.abs(ours - ref).max()))
                if worst > TOLERANCE:
                    first = amount
                    break
            report[film] = first
            print(f"{film:34s} guard from amount {first if first is not None else '> 2.0'}", flush=True)
    finally:
        worker.close()
    limited = [v for v in report.values() if v is not None]
    print(f"lowest amount with a limited film: {min(limited) if limited else None}; films limited at 1.0: "
          f"{sum(1 for v in limited if v <= 1.0)}")
    if a.json:
        Path(a.json).write_text(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
