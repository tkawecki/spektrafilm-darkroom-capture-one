"""Generate the camera (taking) colour filter table of the renderer: SpektraCameraFilters.generated.h.

A taking filter sits in front of the lens; its spectral transmittance multiplies the light reaching the film (the
reference's experimental branch, spektrafilm 28bf883, b85bbfb "camera color filters", Andrea Volpato, GPLv3:
spektrafilm.model.color_filters). Every curve is resampled to the renderer's spectral grid (380-780 nm, 5 nm, the
reference's SPECTRAL_SHAPE) as the reference's GenericFilter loads its CSV files (spektrafilm.utils.io.load_filter):
duplicate wavelengths keep their first row (np.unique), then scipy.interpolate.Akima1DInterpolator. Unlike the
reference, values beyond a curve's last measured wavelength hold its end value (two digitized curves end at 745 and
749 nm; the reference's own Hoya curves cover 380-780 nm, so this never applies to them), and every value is clamped
to [0, 1] (a no-op for the reference's curves).

Sources (upstream-ofx/Resources/data-filters, copied unchanged; SOURCE.md there):
- spektrafilm/hoya/*.csv: Hoya B&W contrast filters of the reference (fractions).
- photobiologyFilters (Pedro J. Aphalo, GPL >= 2): Hoya colour-correction curves digitized from Hoya's catalogue
  (data-raw/Hoya/*-Tfr.csv, fractions) and two spectrophotometer measurements (data-raw/photo-filters/*-ABS.CSV,
  percent; converted as the package's read-photo-filter-csv-files.r does: round(percent, 3) / 100).

Usage: python generate_camera_filters.py [--data-dir DIR] [--output FILE] [--report]
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import scipy.interpolate

ROOT = Path(__file__).resolve().parents[1]
WAVELENGTHS = np.arange(380.0, 781.0, 5.0)  # SPECTRAL_SHAPE of the reference: 380-780 nm, 5 nm


@dataclass(frozen=True)
class FilterSource:
    key: str        # renderer/panel id (the reference's camera.color_filter key for its own filters)
    path: str       # relative to the data directory
    kind: str       # "fraction" (two comma-separated columns) or "percent_agilent" (semicolon, percent, std dev)
    header_rows: int


# Panel order: warming, cooling, fluorescent, skylight, B&W contrast. Ids are stable once released.
FILTERS: tuple[FilterSource, ...] = (
    FilterSource("hoya_w2", "photobiologyFilters/data-raw/Hoya/Hoya-W2-Tfr.csv", "fraction", 1),
    FilterSource("hoya_w4", "photobiologyFilters/data-raw/Hoya/Hoya-W4-Tfr.csv", "fraction", 1),
    FilterSource("hoya_w10", "photobiologyFilters/data-raw/Hoya/Hoya-W10-Tfr.csv", "fraction", 1),
    FilterSource("hoya_w12", "photobiologyFilters/data-raw/Hoya/Hoya-W12-Tfr.csv", "fraction", 1),
    FilterSource("hoya_c2", "photobiologyFilters/data-raw/Hoya/Hoya-C2-Tfr.csv", "fraction", 1),
    FilterSource("hoya_c4", "photobiologyFilters/data-raw/Hoya/Hoya-C4-Tfr.csv", "fraction", 1),
    FilterSource("hoya_c8", "photobiologyFilters/data-raw/Hoya/Hoya-C8-Tfr.csv", "fraction", 1),
    FilterSource("hoya_c12", "photobiologyFilters/data-raw/Hoya/Hoya-C12-Tfr.csv", "fraction", 1),
    FilterSource("hoya_82a", "photobiologyFilters/data-raw/photo-filters/Hoya-82A-HMC-2.1mm-52mm-ABS.CSV",
                 "percent_agilent", 1),
    FilterSource("hoya_fl_day", "photobiologyFilters/data-raw/Hoya/Hoya-FL-DAY-Tfr.csv", "fraction", 1),
    FilterSource("hoya_fl_w", "photobiologyFilters/data-raw/Hoya/Hoya-FL-W-Tfr.csv", "fraction", 1),
    FilterSource("hoya_skylight_1b", "photobiologyFilters/data-raw/photo-filters/Hoya-Skylight-1B-3.0mm-67mm-ABS.CSV",
                 "percent_agilent", 1),
    FilterSource("hoya_x0", "spektrafilm/hoya/x0.csv", "fraction", 0),
    FilterSource("hoya_x1", "spektrafilm/hoya/x1.csv", "fraction", 0),
    FilterSource("hoya_y2", "spektrafilm/hoya/y2.csv", "fraction", 0),
    FilterSource("hoya_ya3", "spektrafilm/hoya/ya3.csv", "fraction", 0),
    FilterSource("hoya_r1", "spektrafilm/hoya/r1.csv", "fraction", 0),
)


def read_curve(path: Path, kind: str, header_rows: int) -> np.ndarray:
    """(N, 2) wavelength, transmittance fraction, in file order."""
    separator = ";" if kind == "percent_agilent" else ","
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines()[header_rows:]:
        if not line.strip():
            continue
        parts = line.split(separator)
        if len(parts) < 2:
            raise ValueError(f"{path}: malformed row {line!r}")
        rows.append((float(parts[0]), float(parts[1])))
    data = np.array(rows, dtype=np.float64)
    if kind == "percent_agilent":
        data[:, 1] = np.round(data[:, 1], 3) / 100.0
    elif kind != "fraction":
        raise ValueError(f"unknown kind {kind}")
    if not np.isfinite(data).all() or data.shape[0] < 4:
        raise ValueError(f"{path}: non-finite values or too few rows")
    return data


def resample(data: np.ndarray) -> np.ndarray:
    """The reference's load_filter: first row of each wavelength, Akima on the grid; then end values held, [0, 1]."""
    unique_index = np.unique(data[:, 0], return_index=True)[1]
    data = data[unique_index, :]
    transmittance = scipy.interpolate.Akima1DInterpolator(data[:, 0], data[:, 1])(WAVELENGTHS)
    first, last = data[0], data[-1]
    transmittance = np.where(WAVELENGTHS < first[0], first[1], transmittance)
    transmittance = np.where(WAVELENGTHS > last[0], last[1], transmittance)
    if not np.isfinite(transmittance).all():
        raise ValueError("non-finite transmittance after resampling")
    return np.clip(transmittance, 0.0, 1.0)


def load_all(data_dir: Path) -> list[tuple[FilterSource, np.ndarray]]:
    keys = [source.key for source in FILTERS]
    if len(keys) != len(set(keys)) or "none" in keys:
        raise ValueError("filter ids must be unique and must not be 'none'")
    return [(source, resample(read_curve(data_dir / source.path, source.kind, source.header_rows)))
            for source in FILTERS]


def render_header(filters: list[tuple[FilterSource, np.ndarray]]) -> str:
    lines = [
        "// Generated by upstream-ofx/tools/generate_camera_filters.py. Do not edit.",
        "// Camera (taking) colour filters: spectral transmittance on 380-780 nm in 5 nm steps. Sources and licences:",
        "// upstream-ofx/Resources/data-filters/SOURCE.md (spektrafilm Hoya B&W filters, Andrea Volpato, GPL-3.0;",
        "// photobiologyFilters Hoya colour-correction curves, Pedro J. Aphalo, GPL >= 2).",
        "#pragma once",
        "",
        "#include <cstdint>",
        "",
        "namespace spektrafilm {",
        "",
        f"constexpr uint32_t kSpektraCameraFilterCount = {len(filters)}u;",
        f"constexpr uint32_t kSpektraCameraFilterWavelengthCount = {WAVELENGTHS.size}u;",
        f"constexpr float kSpektraCameraFilterFirstWavelengthNm = {WAVELENGTHS[0]:.1f}f;",
        f"constexpr float kSpektraCameraFilterWavelengthStepNm = {WAVELENGTHS[1] - WAVELENGTHS[0]:.1f}f;",
        "",
        "// Renderer option values (--camera-filter); \"none\" (index 0 of RenderParams::cameraColorFilter) is not listed.",
        "inline constexpr const char *kSpektraCameraFilterIds[kSpektraCameraFilterCount] = {",
    ]
    lines += [f'  "{source.key}",' for source, _ in filters]
    lines += ["};", "", "inline constexpr float kSpektraCameraFilterTransmittance[kSpektraCameraFilterCount]"
              "[kSpektraCameraFilterWavelengthCount] = {"]
    for source, values in filters:
        lines.append(f"  // {source.key}: {source.path}")
        lines.append("  {")
        for start in range(0, values.size, 6):
            chunk = ", ".join(float_literal(value) + "f" for value in values[start:start + 6])
            lines.append(f"    {chunk},")
        lines.append("  },")
    lines += ["};", "", "}  // namespace spektrafilm", ""]
    return "\n".join(lines)


def float_literal(value: float) -> str:
    text = repr(float(np.float32(value)))
    return text if ("e" in text or "." in text) else text + ".0"


def report(filters: list[tuple[FilterSource, np.ndarray]]) -> None:
    """Mired shift, Duv shift and luminous attenuation for 3200 K and 5500 K blackbodies (CIE 1931 2 degree)."""
    import colour
    shape = colour.SpectralShape(380, 780, 5)
    cmfs = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(shape).values

    def cct_duv(spectrum: np.ndarray) -> tuple[float, float]:
        xyz = spectrum @ cmfs
        uv = colour.UCS_to_uv(colour.XYZ_to_UCS(xyz))
        cct, duv = colour.temperature.uv_to_CCT_Ohno2013(uv)
        return float(cct), float(duv)

    for source, values in filters:
        cells = []
        for kelvin in (3200, 5500):
            blackbody = colour.sd_blackbody(kelvin, shape).values
            cct0, duv0 = cct_duv(blackbody)
            cct1, duv1 = cct_duv(blackbody * values)
            luminance = (blackbody * values) @ cmfs[:, 1] / (blackbody @ cmfs[:, 1])
            cells.append(f"{kelvin} K: {1e6 / cct1 - 1e6 / cct0:+7.1f} mired, dDuv {duv1 - duv0:+.4f}, "
                         f"{np.log2(luminance):+.2f} EV")
        print(f"{source.key:18s} " + " | ".join(cells))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=ROOT / "Resources" / "data-filters")
    parser.add_argument("--output", type=Path, default=ROOT / "src" / "SpektraCameraFilters.generated.h")
    parser.add_argument("--report", action="store_true", help="print mired/Duv/EV shifts (needs colour-science)")
    args = parser.parse_args()
    filters = load_all(args.data_dir)
    text = render_header(filters).replace("\r\n", "\n")
    args.output.write_bytes(text.encode("utf-8"))
    print(f"Wrote {args.output} ({len(filters)} filters)")
    if args.report:
        report(filters)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
