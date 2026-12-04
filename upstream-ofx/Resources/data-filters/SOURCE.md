# Camera (taking) colour filter data

A taking filter sits in front of the lens; its spectral transmittance multiplies the light reaching the film. The
feature follows the experimental branch of spektrafilm by Andrea Volpato (https://github.com/andreavolpato/spektrafilm,
commit `b85bbfb` "camera color filters", reference point `28bf883e1672e884307edc75852549376e13644e`):
`spektrafilm.model.color_filters` and `runtime/stages/filming.py::_rgb_to_film_raw`.

All files below are copied unchanged. The renderer does not read them at run time: `upstream-ofx/tools/
generate_camera_filters.py` resamples them into `upstream-ofx/src/SpektraCameraFilters.generated.h` (17 curves,
380–780 nm in 5 nm steps, float32).

## `spektrafilm/` — Hoya black-and-white contrast filters

- `hoya/x0.csv`, `x1.csv`, `y2.csv`, `ya3.csv`, `r1.csv` (Hoya X0 yellow-green, X1 green, Y2 yellow, YA3 deep yellow,
  R1 red) from `src/spektrafilm/data/filters/colored/hoya/` of spektrafilm `experimental` at `28bf883` (added in
  `b85bbfb`, 2026-06-02, Andrea Volpato). Two columns: wavelength (nm), transmittance (fraction).
- `LICENSE`: the spektrafilm repository's licence (GPL-3.0), copied unchanged. The repository's README places only
  its JSON profiles and LUTs under CC BY-SA 4.0; these CSV files are part of the GPL-3.0 code repository.

## `photobiologyFilters/` — Hoya colour-correction filters

From the R package photobiologyFilters by Pedro J. Aphalo, https://github.com/aphalo/photobiologyfilters, branch
`master` at commit `f881fb1786ac5492d472f46477055af1736687a6` (2026-07-06, version 0.6.1.9004), fetched read-only
with `gh api` on 2026-12-04. Licence: GPL (>= 2) (`DESCRIPTION`; notice in `LICENSE-NOTICE.md`).

- `data-raw/Hoya/Hoya-W2-Tfr.csv`, `-W4-`, `-W10-`, `-W12-` (warming), `Hoya-C2-Tfr.csv`, `-C4-`, `-C8-`, `-C12-`
  (cooling), `Hoya-FL-DAY-Tfr.csv`, `Hoya-FL-W-Tfr.csv` (fluorescent correction): digitized by Pedro J. Aphalo from
  plots in Hoya's catalogue (supplier web site, visited 2025-03-10, per `make-hoya-photo-filters-spct.R`). Columns
  `Line N x, Line N y`: wavelength (nm, irregular), transmittance as a fraction (the package reads them as `Tfr`).
- `data-raw/photo-filters/Hoya-82A-HMC-2.1mm-52mm-ABS.CSV`, `Hoya-Skylight-1B-3.0mm-67mm-ABS.CSV`: measured "with an
  Agilent 8453 array spectrophotometer by P. J. Aphalo" (`read-photo-filter-csv-files.r`). Semicolon-separated:
  wavelength (nm, 1 nm steps, 190–1100), total transmittance in percent, standard deviation. "ABS" is the package's
  attenuation mode (absorption), not absorbance.
- `data-raw/Hoya/make-hoya-photo-filters-spct.R`, `data-raw/photo-filters/read-photo-filter-csv-files.r`: the
  package's own reading scripts, kept to document the units.
- `DESCRIPTION`: the package metadata (authors, contributors, licence).

## Conversion (`generate_camera_filters.py`)

1. Read the two columns; the measured files are converted as the package does: `round(percent, 3) / 100`.
2. As the reference's `GenericFilter` (`spektrafilm.utils.io.load_filter`): the first row of each repeated wavelength
   is kept (`np.unique`), then `scipy.interpolate.Akima1DInterpolator` evaluates the curve on 380–780 nm, 5 nm.
   (The package itself averages repeated wavelengths; the difference on the 5 nm grid is at most 0.011 transmittance,
   in FL-Day at 570 nm and FL-W at 735 nm, and ≤ 0.002 for the reference's YA3 and R1.)
3. Beyond the last measured wavelength the end value is held (only FL-Day, which ends at 744.6 nm, and FL-W, at
   749.4 nm), and every value is clamped to [0, 1] (W12 has one interpolated value of −0.0003).

For the five reference filters the result equals the reference's `color_filter_transmittance()` exactly (float32).

## Labels (panel)

Mired shift of a 3200 K and a 5500 K blackbody through each curve (CIE 1931 2°, CCT by Ohno 2013), mean of the two
given in decamired. A Wratten equivalent is named only when the mean lies within 4 mired of its nominal value (81B
+27, 81D +42, 85 +112, 82A −21, 82C −45, 80C −81).

| id | label | 3200 K | 5500 K | light lost (5500 K) |
|---|---|---|---|---|
| `hoya_w2` | Hoya W2 warming (+2.4 decamired, ≈81B) | +22.0 | +26.1 | 0.26 EV |
| `hoya_w4` | Hoya W4 warming (+4.1 decamired, ≈81D) | +41.8 | +40.6 | 0.38 EV |
| `hoya_w10` | Hoya W10 warming (+9.6 decamired) | +96.3 | +94.8 | 0.90 EV |
| `hoya_w12` | Hoya W12 warming (+11.3 decamired, ≈85) | +113.3 | +112.7 | 1.06 EV |
| `hoya_c2` | Hoya C2 cooling (−2.0 decamired, ≈82A) | −19.5 | −20.9 | 0.34 EV |
| `hoya_c4` | Hoya C4 cooling (−4.2 decamired, ≈82C) | −40.1 | −43.9 | 0.57 EV |
| `hoya_c8` | Hoya C8 cooling (−7.9 decamired, ≈80C) | −74.0 | −84.5 | 1.17 EV |
| `hoya_c12` | Hoya C12 cooling (−9.3 decamired) | −89.2 | −96.3 | 2.33 EV |
| `hoya_82a` | Hoya 82A cooling (−2.0 decamired, measured) | −21.0 | −18.1 | 0.35 EV |
| `hoya_fl_day` | Hoya FL-Day fluorescent correction (magenta) | +54.7 | +39.0 | 0.74 EV |
| `hoya_fl_w` | Hoya FL-W fluorescent correction (strong magenta) | +66.7 | +4.3 | 1.27 EV |
| `hoya_skylight_1b` | Hoya Skylight 1B (+0.9 decamired, measured) | +10.9 | +6.9 | 0.14 EV |
| `hoya_x0` | Hoya X0 yellow-green (B&W contrast) | — | — | 0.42 EV |
| `hoya_x1` | Hoya X1 green (B&W contrast) | — | — | 1.28 EV |
| `hoya_y2` | Hoya Y2 yellow (B&W contrast) | — | — | 0.10 EV |
| `hoya_ya3` | Hoya YA3 deep yellow (B&W contrast) | — | — | 1.14 EV |
| `hoya_r1` | Hoya R1 red (B&W contrast) | — | — | 2.77 EV |

The FL filters shift the colour mainly off the blackbody line towards magenta (Duv −0.0085 and −0.027 at 5500 K),
so a mired value describes them poorly; the B&W contrast filters are far off the blackbody line (no mired value).
The digitized C12 curve passes at most 73% and loses 2.3 EV, more than its decamired value suggests.
