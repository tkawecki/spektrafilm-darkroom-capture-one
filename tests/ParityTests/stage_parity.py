"""Stage-by-stage comparison of the Vulkan still renderer with the Python reference (spektrafilm).

Both engines render the same synthetic ProPhoto chart (ROMM-encoded, as the panel sends it); the renderer returns each stage through its diagnostic
--debug-tap option, Python through its pipeline taps (process(collect=...)). Spatial and stochastic effects are off
on both sides (Python debug.deactivate_spatial_effects / deactivate_stochastic_effects), so every stage is a per-pixel
transform and should agree up to float32 precision and intended differences (listed in README.md next to this file).

Usage (Python with the reference's dependencies, e.g. artifacts/quality-audit-20261115/venv):
  python stage_parity.py <SpektraStillRenderer.exe> <upstream-spektrafilm/src> [--case NAME ...] [--json out.json]

Taps: film-log = log10 film exposure (Python log_e_film), film-density = CMY film density (cmy_film),
print-log = log10 print exposure (log_e_print), print-density = CMY print density (cmy_print), output = final RGB
(rgb_out, sRGB-encoded). Reported per tap: max, mean and 99th percentile of the absolute difference over all pixels
and channels; densities and logs in their own units, output in 8-bit code values (x255).
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "GrainMeanTests"))
from compare_renderers import Worker  # noqa: E402

TAPS = {  # renderer tap name -> Python Tap attribute
    "film-log": "LOG_E_FILM",
    "film-density": "CMY_FILM",
    "print-log": "LOG_E_PRINT",
    "print-density": "CMY_PRINT",
    "output": "RGB_OUT",
}
PRINT_ONLY = {"print-log", "print-density"}


CHART_SIZE = (288, 192)


def chart(width: int = CHART_SIZE[0], height: int = CHART_SIZE[1]) -> "tuple[np.ndarray, dict]":
    """ProPhoto chart (values as ROMM-encoded, the way the panel sends them): a neutral ramp of 12 stops, a hue sweep at three saturations and three levels, pure
    primaries/secondaries at three levels, and a smooth 2D field. Also returns the row ranges of each region."""
    img = np.ones((height, width, 4), np.float32)
    regions = {}
    band = height // 6
    # neutral ramp 2^-9 .. 2^3 x 0.18
    x = np.linspace(-9, 3, width)
    img[:band, :, :3] = (0.18 * 2.0 ** x)[None, :, None]
    regions["neutral ramp"] = (0, band)
    # hue sweep (HSV-like in linear ProPhoto) at 3 saturations x 3 levels
    hue = np.linspace(0, 1, width, endpoint=False)
    def hsv(h, s, v):
        k = (np.array([5, 3, 1])[None, :] + h[:, None] * 6) % 6
        return v * (1 - s * np.clip(np.minimum(k, 4 - k), 0, 1))
    rows = band
    for s in (0.3, 0.7, 1.0):
        start = rows
        for v in (0.05, 0.2, 0.6):
            h = max(1, (3 * band) // 9)
            img[rows:rows + h, :, :3] = hsv(hue, s, v)[None, :, :]
            rows += h
        regions[f"hues, saturation {s}"] = (start, rows)
    # primaries and secondaries at three levels
    colours = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 1, 1], [1, 0, 1], [1, 1, 0]], np.float32)
    cell = width // 18
    for i, c in enumerate(colours):
        for j, level in enumerate((0.03, 0.15, 0.6)):
            x0 = (i * 3 + j) * cell
            img[rows:rows + band, x0:x0 + cell, :3] = c * level
    regions["primaries and secondaries"] = (rows, rows + band)
    rows += band
    # smooth field
    yy, xx = np.mgrid[0:height - rows, 0:width].astype(np.float32)
    img[rows:, :, 0] = 0.02 + 0.5 * (xx / width) ** 2
    img[rows:, :, 1] = 0.02 + 0.4 * (yy / max(1, height - rows))
    img[rows:, :, 2] = 0.05 + 0.3 * (1 - xx / width)
    regions["smooth field"] = (rows, height)
    return img, regions


# Renderer options that switch off every spatial and stochastic effect and match Python's defaults where the two
# differ. Spectral method: Python "hanatos2025" with its default fitted adaptation window
# (settings.apply_hanatos2025_adaptation_window) is the renderer's "hanatos2026"; the renderer's "hanatos2025" is the
# archived bandpass (the panel's default, compared in the "*-panel-method" case). Colour adaptation: the renderer
# applies its input and output gamut compression only with --color-adaptation true (the panel sends true; the
# renderer default is false), Python has both on by default.
OURS_BASE = {
    "input-color": "prophoto", "output-color": "srgb", "spectral-method": "hanatos2026", "color-adaptation": "true",
    "auto-exposure": "false",
    "film-exposure": "0", "print-exposure": "0", "film-format": "35", "grain-model": "off", "halation-amount": "0",
    "scatter-amount": "0", "camera-diffusion-family": "off", "print-diffusion-family": "off", "dir-amount": "0",
    "dir-diffusion": "0", "scanner-enabled": "false",
}

CASES = {
    "portra400-endura-m1": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="1"),
    "portra400-endura-m2": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="2"),
    "portra400-endura-m2-panel-method": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print",
                                             model="2", ours={"spectral-method": "hanatos2025"}),
    "vision3-500t-endura-m2": dict(stock="kodak_vision3_500t", paper="kodak_portra_endura", mode="print", model="2"),
    "portra400-supra-m2": dict(stock="kodak_portra_400", paper="kodak_supra_endura", mode="print", model="2"),
    "portra400-endura-dir-m2": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="2", dir=True),
    "portra400-endura-ev-m2": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="2",
                                   film_ev=1.0, print_ev=0.5),
    "velvia100-scan-m2": dict(stock="fujifilm_velvia_100", paper="kodak_portra_endura", mode="scan", model="2"),
    "portra400-scan-m2": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="scan", model="2"),
    # Film model 3: the reference's stock profiles; output gamut compression still OkLch (the reference uses CAM16-UCS).
    "portra400-endura-m3": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="3"),
    "velvia100-scan-m3": dict(stock="fujifilm_velvia_100", paper="kodak_portra_endura", mode="scan", model="3"),
    # Film model 4: CAM16-UCS output gamut compression as the reference.
    "portra400-endura-m4": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="4"),
    "vision3-500t-endura-m4": dict(stock="kodak_vision3_500t", paper="kodak_portra_endura", mode="print", model="4"),
    "velvia100-scan-m4": dict(stock="fujifilm_velvia_100", paper="kodak_portra_endura", mode="scan", model="4"),
    "portra400-endura-dir-m3": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="3", dir=True),
    "portra400-endura-dir-m4": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="4", dir=True),
    "velvia100-scan-dir-m3": dict(stock="fujifilm_velvia_100", paper="kodak_portra_endura", mode="scan", model="3", dir=True),
    "velvia100-scan-dir-m4": dict(stock="fujifilm_velvia_100", paper="kodak_portra_endura", mode="scan", model="4", dir=True),
    # Scanner blur and unsharp mask (px, Python's default unsharp mask): model 4 compresses the output gamut before them, as Python does.
    "portra400-endura-scanner-m3": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="3",
                                        scanner=(0.7, 0.7, 0.7)),
    "portra400-endura-scanner-m4": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="4",
                                        scanner=(0.7, 0.7, 0.7)),
    "velvia100-scan-scanner-m4": dict(stock="fujifilm_velvia_100", paper="kodak_portra_endura", mode="scan", model="4",
                                      scanner=(0.7, 0.7, 0.7)),
    # Film model 5 (2026-12-04): against the reference's experimental branch (--reference experimental).
    "portra400-endura-m5": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="5"),
    "vision3-500t-endura-m5": dict(stock="kodak_vision3_500t", paper="kodak_portra_endura", mode="print", model="5"),
    "c200-crystal-m5": dict(stock="fujifilm_c200", paper="fujifilm_crystal_archive_typeii", mode="print", model="5"),
    "velvia100-scan-m5": dict(stock="fujifilm_velvia_100", paper="kodak_portra_endura", mode="scan", model="5"),
    "portra400-scan-m5": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="scan", model="5"),
    "portra400-endura-dir-m5": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="5", dir=True),
    "vision3-500t-endura-dir-m5": dict(stock="kodak_vision3_500t", paper="kodak_portra_endura", mode="print", model="5",
                                       dir=True),
    "velvia100-scan-dir-m5": dict(stock="fujifilm_velvia_100", paper="kodak_portra_endura", mode="scan", model="5", dir=True),
    "portra400-endura-mallett-m4": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="4",
                                        mallett=True),
    "portra400-endura-mallett-m5": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="5",
                                        mallett=True),
    "portra400-endura-scanner-m5": dict(stock="kodak_portra_400", paper="kodak_portra_endura", mode="print", model="5",
                                        scanner=(0.7, 0.7, 0.7)),
}


EXPERIMENTAL = False  # --reference experimental: the reference's experimental branch (film model 5, 28bf883)
OUR_FILTERS: dict | None = None  # --our-filters: give Python the renderer's neutral print filters
METHOD: str | None = None  # --method: spectral reconstruction on both sides (film model 5 reflectance tables)
OUR_METHOD: str | None = None  # --our-method: the renderer's id when it differs (mallett2019 -> mallett2019_reflectance)
AUTO_EXPOSURE = False  # --auto-exposure: automatic exposure on both sides (default metering of each)
# --reflectance-midgray: the renderer's film model 5 reflectance methods expose an 18.4% grey at (1, 1, 1), the
# reference's at 0.184 / y_D65 (unit-brightness tables); Python gets the difference as camera exposure, and times the
# print on that exposure, so only the pipelines are compared.
REFLECTANCE_MIDGRAY_EV = -math.log2(0.184 / 0.32903068500484106)
REFLECTANCE_MIDGRAY = False
# --camera-filter: a camera (taking) colour filter on both sides (experimental b85bbfb, camera.color_filter). The
# reference's own Hoya B&W filters load from its library; the other ids get the renderer's table
# (upstream-ofx/tools/generate_camera_filters.py) through the reference's filter lookup.
CAMERA_FILTER: str | None = None


def patch_camera_filter(key: str) -> None:
    from spektrafilm.model import color_filters
    import spektrafilm.runtime.stages.filming as filming
    if key in color_filters.COLOR_FILTER_SPECS or key == color_filters.NO_COLOR_FILTER:
        return
    tools = Path(__file__).resolve().parents[2] / "upstream-ofx" / "tools"
    sys.path.insert(0, str(tools))
    import generate_camera_filters as generator
    table = {source.key: values for source, values in generator.load_all(tools.parent / "Resources" / "data-filters")}
    if key not in table:
        raise SystemExit(f"unknown camera filter {key}")
    original = filming.color_filter_transmittance
    filming.color_filter_transmittance = lambda k: table[k] if k in table and k == key else original(k)


def patch_experimental() -> None:
    """Profiles experimental does not ship (added to the reference_src copy from the main copy) have no Gaussian
    density model; the renderer uses their stored curves (model 3 data), so Python does the same."""
    import spektrafilm.runtime.pipeline as pipeline_module
    if getattr(pipeline_module, "_spektrafilm_c1_patched", False):
        return
    resample = pipeline_module.refresh_density_curves_from_model

    def refresh_if_modelled(data, profile_type="negative"):
        model = data.density_curves_model
        if model is None or model.model_type != "norm_cdfs" or model.alphas is not None:
            data.density_curves_model = None  # also skips the chemistry morph, which re-evaluates the model
            return data
        return resample(data, profile_type)
    pipeline_module.refresh_density_curves_from_model = refresh_if_modelled
    pipeline_module._spektrafilm_c1_patched = True


def python_params(case: dict):
    from spektrafilm.runtime.params_builder import digest_params, init_params
    p = init_params(film_profile=case["stock"], print_profile=case["paper"])
    p.camera.auto_exposure = AUTO_EXPOSURE
    if CAMERA_FILTER:
        p.camera.color_filter = CAMERA_FILTER
    p.camera.exposure_compensation_ev = case.get("film_ev", 0.0)
    p.enlarger.print_exposure = 2.0 ** case.get("print_ev", 0.0)
    # The renderer times the print for a 0 EV mid grey (SpektraPrintScan.comp printMidgrayExposureFactor), so film
    # exposure also changes print brightness; Python by default re-times the print for the film EV. Intended and
    # documented (docs/PLUGIN-AUDIT-20261117.md, panel tooltip of Film exposure).
    p.enlarger.print_exposure_compensation = False
    if REFLECTANCE_MIDGRAY:
        p.camera.exposure_compensation_ev += REFLECTANCE_MIDGRAY_EV
        p.enlarger.print_exposure_compensation = True
    p.io.input_color_space = "ProPhoto RGB"
    p.io.input_cctf_decoding = True  # the renderer's "prophoto" is ROMM-encoded ProPhoto, as the panel sends it
    p.io.output_color_space = "sRGB"
    p.io.output_cctf_encoding = True
    if EXPERIMENTAL:
        # experimental has no io.scan_film; the route selects scan. Its default output algorithm is OkLch (a speed
        # choice); film model 5 keeps CAM16-UCS of model 4, so the reference runs CAM16-UCS with its own knees.
        from spektrafilm.utils.gamut_compression import OutputGamutCompressSpec
        p.workflow.route = "input > film > scan" if case["mode"] == "scan" else "input > film > print > scan"
        p.io.output_gamut_compress = OutputGamutCompressSpec(algorithm="cam16ucs")
    else:
        p.io.scan_film = case["mode"] == "scan"
    p.settings.rgb_to_raw_method = "mallett2019" if case.get("mallett") else "hanatos2025"
    if METHOD:
        p.settings.rgb_to_raw_method = METHOD
    p.debug.deactivate_spatial_effects = True
    p.debug.deactivate_stochastic_effects = True
    p.film_render.dir_couplers.active = bool(case.get("dir"))
    digested = digest_params(p)
    if OUR_FILTERS is not None and case["mode"] == "print":
        c, m, y = OUR_FILTERS.get(case["paper"], {}).get("TH-KG3", {}).get(case["stock"], (0.0, 65.0, 55.0))
        digested.enlarger.c_filter_neutral, digested.enlarger.m_filter_neutral, digested.enlarger.y_filter_neutral = c, m, y
    if case.get("scanner"):  # after digest_params, which zeroes them for deactivate_spatial_effects
        lens_px, unsharp_px, amount = case["scanner"]
        digested.scanner.lens_blur = lens_px
        digested.scanner.unsharp_mask = (unsharp_px, amount)
    return digested


def our_options(case: dict, params) -> dict:
    o = dict(OURS_BASE, stock=case["stock"], paper=case["paper"], mode=case["mode"])
    if case["model"] != "1":
        o["film-model"] = case["model"]
    o["film-exposure"] = str(case.get("film_ev", 0.0))
    o["print-exposure"] = str(case.get("print_ev", 0.0))
    if case.get("mallett"):
        o["spectral-method"] = "mallett2019"
    if METHOD:
        o["spectral-method"] = OUR_METHOD or METHOD
    if AUTO_EXPOSURE:
        o["auto-exposure"] = "true"
    if CAMERA_FILTER:
        o["camera-filter"] = CAMERA_FILTER
    o.update(case.get("ours", {}))
    if case.get("scanner"):
        # The renderer takes the scanner blur as MTF50 and the unsharp radius in film um; film pixel = 35 mm / long edge.
        lens_px, unsharp_px, amount = case["scanner"]
        pixel_um = 35000.0 / max(CHART_SIZE)
        o.update({"scanner-enabled": "true", "scanner-glare": "0",
                  "scanner-mtf": str(1000.0 * math.sqrt(math.log(2.0) / (2.0 * math.pi ** 2)) / (lens_px * pixel_um)),
                  "scanner-unsharp-radius": str(unsharp_px * pixel_um), "scanner-unsharp-amount": str(amount)})
    if case.get("dir"):
        d = params.film_render.dir_couplers
        (gr, gg, gb), (r2g, r2b), (g2r, g2b), (b2r, b2g) = (d.gamma_samelayer_rgb, d.gamma_interlayer_r_to_gb,
                                                            d.gamma_interlayer_g_to_rb, d.gamma_interlayer_b_to_rg)
        o.update({"dir-amount": str(d.amount), "dir-same-layer": str(d.inhibition_samelayer),
                  "dir-interlayer": str(d.inhibition_interlayer)})
        if case["model"] != "5":
            o.update({"dir-gamma-r": str(gr), "dir-gamma-g": str(gg),
                      "dir-gamma-b": str(gb), "dir-r-to-g": str(r2g), "dir-r-to-b": str(r2b), "dir-g-to-r": str(g2r),
                      "dir-g-to-b": str(g2b), "dir-b-to-r": str(b2r), "dir-b-to-g": str(b2g)})
        # Film model 5: the renderer's own stock gammas (couplers.toml presets in the *_m5 tables) must match Python's.
    return o


def stats(ours: np.ndarray, ref: np.ndarray, scale: float, regions: dict) -> dict:
    """Absolute differences overall and per chart region (max and mean; signed mean per channel for the region)."""
    signed = (ours.astype(np.float64) - ref.astype(np.float64)) * scale
    d = np.abs(signed)
    finite = np.isfinite(d)
    out = {"max": float(d[finite].max()), "mean": float(d[finite].mean()), "p99": float(np.percentile(d[finite], 99)),
           "nonfinite": int((~finite).sum()), "regions": {}}
    for name, (r0, r1) in regions.items():
        part, sgn = d[r0:r1], signed[r0:r1]
        ok = np.isfinite(part).all(axis=-1)
        out["regions"][name] = {"max": float(part[ok].max()), "mean": float(part[ok].mean()),
                                "bias": [round(float(v), 5) for v in sgn[ok].mean(axis=0)]}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("reference_src")
    ap.add_argument("--case", action="append")
    ap.add_argument("--json")
    ap.add_argument("--regions", action="store_true", help="print the per-region breakdown")
    ap.add_argument("--sweep-dir", action="store_true", help="with --sweep: DIR couplers on (non-spatial)")
    ap.add_argument("--reference", choices=("main", "experimental"), default="main",
                    help="experimental: the reference's experimental branch (28bf883) for film model 5")
    ap.add_argument("--our-filters", type=Path, help="neutral_print_filters.json the renderer uses; Python prints "
                    "with the same filters, so only the pipelines are compared")
    ap.add_argument("--sweep", metavar="MODEL", help="every film of the reference at this film model (negatives in "
                    "print on Portra Endura, slides in scan), one summary line each")
    ap.add_argument("--method", help="spectral reconstruction for every case, the same id on both sides (with "
                    "--reference experimental: arctic2026beta04, athanor2026beta2_1 if its table is in the reference's "
                    "luts folder, mallett2019)")
    ap.add_argument("--our-method", help="with --method: the renderer's id for it, when different (the experimental "
                    "branch's mallett2019 is the renderer's mallett2019_reflectance)")
    ap.add_argument("--auto-exposure", action="store_true", help="automatic exposure on both sides (the film model 5 "
                    "reflectance methods expose mid grey 0.2525 log above the reference without it, by design)")
    ap.add_argument("--reflectance-midgray", action="store_true", help="with a film model 5 reflectance --method and "
                    "automatic exposure off: give Python the renderer's mid-grey exposure (+0.838 EV, print timed on it)")
    ap.add_argument("--camera-filter", help="camera (taking) colour filter on both sides (with --reference experimental)")
    a = ap.parse_args()
    sys.path.insert(0, a.reference_src)
    global EXPERIMENTAL, OUR_FILTERS, METHOD, OUR_METHOD, AUTO_EXPOSURE, REFLECTANCE_MIDGRAY, CAMERA_FILTER
    CAMERA_FILTER = a.camera_filter
    METHOD, OUR_METHOD, AUTO_EXPOSURE = a.method, a.our_method, a.auto_exposure
    REFLECTANCE_MIDGRAY = a.reflectance_midgray
    EXPERIMENTAL = a.reference == "experimental"
    OUR_FILTERS = json.loads(a.our_filters.read_text(encoding="utf-8")) if a.our_filters else None
    if EXPERIMENTAL:
        patch_experimental()
    if CAMERA_FILTER:
        if not EXPERIMENTAL:
            raise SystemExit("--camera-filter needs --reference experimental")
        patch_camera_filter(CAMERA_FILTER)
    from spektrafilm.runtime.pipeline import SimulationPipeline
    from spektrafilm.runtime.topology import Tap

    img, regions = chart()
    worker = Worker(a.exe)
    report = {}
    if a.sweep:
        from spektrafilm.runtime.params_builder import init_params
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "upstream-ofx/tools"))
        from ofx_stock_lists import FILMS  # the renderer's films (papers excluded)
        films = sorted(FILMS)
        for stock in films:
            try:
                positive = init_params(film_profile=stock, print_profile="kodak_portra_endura").film.is_positive
            except Exception:
                continue  # print papers
            CASES[f"sweep-{stock}"] = dict(stock=stock, paper="kodak_portra_endura", mode="scan" if positive else "print",
                                           model=a.sweep, dir=a.sweep_dir)
        a.case = [name for name in CASES if name.startswith("sweep-")]
    try:
        for name in a.case or CASES:
            case = CASES[name]
            params = python_params(case)
            pipeline = SimulationPipeline(params)
            opts = our_options(case, params)
            report[name] = {}
            for tap, py_tap in TAPS.items():
                if tap in PRINT_ONLY and case["mode"] != "print":
                    continue
                ref = pipeline.process(img[..., :3].astype(np.float64), collect=getattr(Tap, py_tap))
                ours = worker.render(img, opts if tap == "output" else dict(opts, **{"debug-tap": tap}))[..., :3]
                report[name][tap] = stats(ours, ref, 255.0 if tap == "output" else 1.0, regions)
            print(name)
            for tap, s in report[name].items():
                unit = "x255" if tap == "output" else "    "
                print(f"  {tap:14s} {unit} max {s['max']:9.4f}  mean {s['mean']:9.5f}  p99 {s['p99']:9.5f}"
                      + (f"  non-finite {s['nonfinite']}" if s["nonfinite"] else ""))
                if a.regions:
                    for region, r in s["regions"].items():
                        print(f"      {region:28s} max {r['max']:9.4f}  mean {r['mean']:9.5f}  bias {r['bias']}")
    finally:
        worker.close()
    if a.json:
        Path(a.json).write_text(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
