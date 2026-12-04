# Film model 5 data

Source: spektrafilm by Andrea Volpato, https://github.com/andreavolpato/spektrafilm, branch `experimental` at
commit `28bf883e1672e884307edc75852549376e13644e` (2026-07-08; not released). Copied unchanged:

- `profiles/*.json` — the colour film and print profiles of `src/spektrafilm/data/profiles` (black-and-white
  `kodak_2302`, `kodak_doublex`, `kodak_trix` left out: the renderer is colour only). CC BY-SA 4.0
  (`SPEKTRAFILM_LICENSE.txt`, copied unchanged).
- `presets/couplers.toml`, `presets/grain.toml` — DIR-coupler gamma presets and grain presets of
  `src/spektrafilm/data/presets` (CC BY-SA 4.0 like the profiles).

How the renderer uses them (film model 5 only; models 1–4 keep their own tables):
`upstream-ofx/tools/generate_profile_curves.py --model5-profile-dir` builds the `*_m5` stock tables. As the
reference runtime does (`refresh_density_curves_from_model`), the density curves and sub-layer curves are sampled
from each profile's `density_curves_model` instead of the stored `density_curves` arrays (they differ by up to
0.006 density). The community stocks (`Resources/data-community`, profiles unchanged) are sampled from their
`density_curves_model` the same way (for most of them identical to the stored curves; up to 0.09 density for a few
slides). The six colour films that `experimental` no longer ships (`fujifilm_eterna_250d`, `fujifilm_velvia_100f`,
`kodak_ultramax_800`, `kodak_vision2_*`) keep their model 3/4 profiles and stored curves. `neutral_print_filters.json` here is fitted by this project (`fit_neutral_print_filters.py --model 5`),
not copied.

## Reflectance spectral-upsampling tables (`luts/`, stage 5, 2026-12-04)

Each table is a (192, 192, 81) float16 array of surface reflectance per tc chromaticity (380–780 nm in 5 nm steps),
recovered under the scene illuminant D65, with its `.toml` descriptor; all copied unchanged.

- `arctic2026beta04_reflectance_xy_tc.{npy,toml}` — Arctic 2026 (beta 04) by Andrea Volpato, from spektrafilm
  `experimental` at `28bf883` (file last changed in `d8933a9`, 2026-06-22; the branch's default method since
  `a1c0bb0`). CC BY-SA 4.0 like the reference's profiles and LUTs (its README: "JSON profiles and LUTs are CC BY-SA
  4.0"; `SPEKTRAFILM_LICENSE.txt`). Empty (zero) cells outside the spectral locus: colours beyond it need input gamut
  compression, as in the reference.
- `mallett2019_reflectance_xy_tc.{npy,toml}` — the Mallett & Yuksel 2019 sRGB basis baked to the same format by
  Andrea Volpato (spektrafilm `experimental` at `28bf883`, file from `f4ffe5c`, 2026-06-09), CC BY-SA 4.0 like the
  other tables of the reference. Offered as the separate method "Mallett 2019 reflectance"; "Mallett 2019" keeps its
  matrix in every film model, so looks saved with it do not change.
- `athanor2026beta2_1_reflectance_xy_tc.{npy,toml}` — Athanor 2026 beta 2.1 by Paulo Cunha Martins - Alchemy Color,
  https://github.com/alchemy-color/athanor, `tables/` at commit `e64c7c05ec7ade0f3e7d301b51e4463082103c53`
  (2026-12-04). CC BY-SA 4.0 (`ATHANOR_LICENSE-DATA.md`, the repository's `LICENSE-DATA.md` copied unchanged;
  the code of that repository is GPL-3.0 and is not used here). Credits and the data the table was built from:
  `ATHANOR_CREDITS.md` (the repository's `CREDITS.md`, copied unchanged).

SHA-256 of the copied tables: Arctic `cf5b3dafad6470cd…`, Athanor `10494aea443b4fed…`, Mallett `c1ea8a0c3e164a56…`.

How the renderer uses them (film model 5 only): `upstream-ofx/tools/generate_profile_curves.py --reflectance-lut-dir`
checks each descriptor (reflectance, scene illuminant D65, 192 × 192 × 81) and writes the values unchanged as
little-endian float32 (`SpektraReflectanceArctic2026Beta04.f32`, `SpektraReflectanceAthanor2026Beta21.f32`,
`SpektraReflectanceMallett2019.f32` next to the renderer). The renderer relights each cell with the film's reference
illuminant, integrates it against the film sensitivity, divides each channel by the response to the table's own
neutral at D65 and bakes in input gamut compression, as `compute_reflectance_tc_lut` of the experimental branch does;
unlike the reference it scales the result so an 18.4% grey exposes the film at 1 (like Hanatos), not at 0.184 / y_D65.
Nothing in the tables is changed. `neutral_print_filters_reflectance.json` is fitted by this project for these
methods (`fit_neutral_print_filters.py --model 5 --spectral-method arctic2026beta04`, start = `neutral_print_filters.json`),
not copied.
