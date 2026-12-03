# Community stocks: source, licence and changes

The 45 colour films and 5 colour print films in `profiles/` are the profiles of the **Negs** project by Noah Haasis
(https://github.com/noahhaasis/negs, `data/profiles/<id>.json`), copied **unchanged** (byte for byte) from commit
`91bf26d8420ce77f8a6cd957af82519fdc088b91` (2026-11-30, branch `main`). Spektrafilm C1 added them on 2026-12-03 as a
separate group, "Community", by the user's decision: an exception to this project's rule that film and paper
profiles come only from Andrea Volpato's Python spektrafilm `main`. Black-and-white profiles of Negs are not included
(the renderer simulates colour only).

The same commit is the source of the community stock catalogue https://piratenpanda.github.io/spektrafilm-stock-repo/
(`data/catalog.json`, built 2026-12-03); its `approximate` flags agree with the profiles' metadata for all 50 stocks.

## Licence

Profiles: **CC BY-SA 4.0** (https://creativecommons.org/licenses/by-sa/4.0/). Each file keeps its own `metadata`
(copyright, licence, data source, `approximate`) unchanged. Negs' code is GPL-3.0; no Negs code is used here.

- **Fotufilm ports** (24 profiles): adapted from the Fotufilm film profiles by MUAStudio Inc. (https://fotufilm.com,
  fotufilm-engine commit `96623ba`), converted for Negs by Noah Haasis; spectral data of several stocks follow Andrea
  Volpato's spektrafilm profiles. Notice and changes: `FOTUFILM_LICENSE.txt`.
- **Datasheet preparations** (26 profiles): prepared for Negs by Noah Haasis from manufacturers' datasheets
  (measurement data © their holders), with the method and generic dye spectra of spektrafilm by Andrea Volpato.
  Licence notice of the spektrafilm data: `SPEKTRAFILM_LICENSE.txt`.
- How Negs' copies differ from their sources: `CHANGELOG.txt` (Negs `data/CHANGELOG.txt`, same commit).
- `presets/grain.toml`: Negs `data/presets/grain.toml` (same commit, CC BY-SA 4.0, upstream spektrafilm presets plus
  Negs-only sections), unchanged. Only `rms_granularity` of the community films is used.

`FOTUFILM_LICENSE.txt`, `SPEKTRAFILM_LICENSE.txt` and `CHANGELOG.txt` are Negs' `data/` files from the same commit,
unchanged.

## What Spektrafilm C1 derives from them (modifications)

The JSON files are not edited. Derived data, all CC BY-SA 4.0 like their sources:

- **Renderer tables** (`upstream-ofx/tools/generate_profile_curves.py`): every community stock is compiled into both
  stock data sets (film models 1–2 and 3–4) from the same profile. Fields read as for the Python reference's profiles;
  `density_curves_model`, `midscale_neutral_density`, `hanatos2025_adaptation_surface_params` (null in these files)
  and `development_time` (null) are not used by the renderer. Missing values (`null`) in sensitivities and dye
  densities count as zero, as for the reference profiles.
- **Hanatos 2025 band-pass**: these profiles store only the fitted adaptation window
  (`hanatos2025_adaptation_window_params`), so the Hanatos 2025 method uses the same compatibility adapter as the six
  colour films added earlier (see THIRD-PARTY.md) (window divided by each channel's reference-illuminant weighted mean). It is
  not an archived Hanatos 2025 calibration. Hanatos 2026 uses the fitted window directly.
- **Neutral print filters**, fitted by this renderer (`upstream-ofx/tools/fit_neutral_print_filters.py --community`):
  a scene mid grey (0.184) prints neutral with the panel defaults, for every pair with a community film or print film.
  Film models 3–4: added to `upstream-ofx/Resources/data-model3/neutral_print_filters.json`; film models 1–2:
  `neutral_print_filters_model2.json` here (fitted with `--model 2`; only pairs with a community stock). Earlier pairs
  are unchanged. Negs' own table (upstream solver) was used only as the starting point; the fitted values differ from
  it by 2 CC (median).
- **RMS grain targets** (`upstream-ofx/tools/generate_grain_rms_presets.py`): `rms_granularity` of each community film
  from `presets/grain.toml`. Its other grain fields (uniformity, sublayer scales) are not used.
- **Print developer exhaustion** (`upstream-ofx/tools/generate_print_curve_models.py`): the fitted Gaussian-CDF curve
  model of each community print film (`"model_type": "norm_cdfs"` with `"alphas": null`, the same model as
  `"cdfs"`).
- **DIR couplers**: the renderer's class defaults of the Python reference `main` (negative or positive); Negs'
  per-stock coupler presets are not used. Film model 4 limits the strength where a curve would fold.
- **Academy Printer Density**: no neutral offset for community stocks (they carry no
  `fitted_cmy_midscale_neutral_density`).
- **Panel list** (`stocks.json`, written by `upstream-ofx/tools/community_stocks_json.py`): label
  "Community · <name>", "· approx." for approximate profiles, group `community`.

## Profiles

Origin: **F** Fotufilm port (fotufilm-engine `96623ba`), **D** manufacturer datasheet. Approximate: Fotufilm models
the stock from samples, or (Superia 200) it renders further from Fotufilm than the others (Negs `CHANGELOG.txt`).
Kind: film type; print films go to the printing stage (paper list).

| Id | Name | Kind | Origin | Approx. | Source document (D) |
|---|---|---|---|---|---|
| `agfa_agfachrome_50` | Agfa Agfachrome 50 | slide | F | | |
| `agfa_agfachrome_100` | Agfa Agfachrome 100 | slide | F | | |
| `agfa_agfachrome_200` | Agfa Agfachrome 200 | slide | F | | |
| `agfa_portrait_xps_160` | Agfa Portrait XPS 160 | negative | D | | Agfa Technical Data PF, 09/1998 |
| `cinestill_400d` | CineStill 400D | negative | F | yes | |
| `cinestill_800t` | CineStill 800T | negative | F | | |
| `fotufilm_infrared_color` | Infrared Color (creative) | slide | F | yes | |
| `fujifilm_64t_type_ii` | Fujifilm 64T Type II | slide | D | | Fujifilm Professional Film Data Guide AF3-207U, 2005 |
| `fujifilm_astia_100f` | Fujifilm Astia 100F | slide | F | | |
| `fujifilm_eterna_250` | Fujifilm Eterna 250 | cine negative | D | | Fujifilm KB-0506ER, 2005 |
| `fujifilm_eterna_400` | Fujifilm Eterna 400 | cine negative | D | | Fujifilm KB-0508E, 2005 |
| `fujifilm_eterna_500` | Fujifilm Eterna 500 | cine negative | F | | |
| `fujifilm_eterna_vivid_160` | Fujifilm Eterna Vivid 160 | cine negative | D | | Fujifilm KB-0701E, 2007 |
| `fujifilm_eterna_vivid_250d` | Fujifilm Eterna Vivid 250D | cine negative | D | | Fujifilm KB-1009E, 2010 |
| `fujifilm_eterna_vivid_500` | Fujifilm Eterna Vivid 500 | cine negative | F | | |
| `fujifilm_f64d` | Fujifilm F-64D | cine negative | F | | |
| `fujifilm_pro_160c` | Fujifilm Pro 160C | negative | D | | AF3-207U, 2005 |
| `fujifilm_pro_160ns` | Fujifilm Pro 160NS | negative | F | | |
| `fujifilm_pro_160s` | Fujifilm Pro 160S | negative | D | | AF3-207U, 2005 |
| `fujifilm_pro_800z` | Fujifilm Pro 800Z | negative | D | | AF3-207U, 2005 |
| `fujifilm_provia_400f` | Fujifilm Provia 400F | slide | D | | AF3-207U, 2005 |
| `fujifilm_provia_400x` | Fujifilm Provia 400X | slide | D | | Fujifilm bulletin AF3-0213E |
| `fujifilm_reala_500d` | Fujifilm Reala 500D | cine negative | F | | |
| `fujifilm_reala_ace` | Fujifilm Reala Ace | negative | D | | Fujifilm Japan data sheet 013Ai158A, 1996 |
| `fujifilm_sensia_100` | Fujifilm Sensia 100 | slide | D | | AF3-207U, 2005 |
| `fujifilm_sensia_200` | Fujifilm Sensia 200 | slide | D | | AF3-207U, 2005 |
| `fujifilm_sensia_400` | Fujifilm Sensia 400 | slide | D | | AF3-207U, 2005 |
| `fujifilm_superia_200` | Fujifilm Superia 200 | negative | F | yes | |
| `fujifilm_superia_1600` | Fujifilm Superia 1600 | negative | D | | AF3-207U, 2005 |
| `fujifilm_reala_100` | Fujifilm Superia Reala 100 | negative | F | | |
| `fujifilm_true_definition_400` | Fujifilm True Definition 400 | negative | D | | AF3-207U, 2005 |
| `fujifilm_velvia_50` | Fujifilm Velvia 50 | slide | F | | |
| `harman_phoenix_200` | Harman Phoenix 200 | negative | F | yes | |
| `kodak_aerochrome_1443` | Kodak Aerochrome III 1443 (infrared) | slide | F | yes | |
| `kodak_aerocolor_2460` | Kodak Aerocolor IV 2460 | negative | F | | |
| `kodak_exr_100t` | Kodak EXR 100T | cine negative | D | | Kodak H-1-7248, 1999 |
| `kodak_kodachrome_25` | Kodak Kodachrome 25 | slide | F | | |
| `kodak_kodachrome_200` | Kodak Kodachrome 200 | slide | F | | |
| `kodak_kodacolor_100` | Kodak Kodacolor 100 | negative | F | | |
| `kodak_portra_400nc` | Kodak Portra 400NC | negative | D | | Kodak E-190, 1998 |
| `kodak_portra_400vc` | Kodak Portra 400VC | negative | D | | Kodak E-190, 1998 |
| `konica_professional_160` | Konica Minolta Professional 160 | negative | D | | Konica Minolta AB3 0407T02M6, 2004 |
| `lomography_color_100` | Lomography Color Negative 100 | negative | F | yes | |
| `lomography_lomochrome_metropolis` | LomoChrome Metropolis | negative | F | yes | |
| `lomography_lomochrome_turquoise` | LomoChrome Turquoise | negative | F | yes | |
| `agfa_print_cp30` | Agfa Print CP30 | print film | D | | Agfa CP30 Technical Data, 2003 |
| `fujifilm_eterna_cp_3513di` | Fujifilm Eterna-CP 3513DI | print film | D | | Fujifilm KB-505E, 2005 |
| `fujifilm_eterna_cp_3514di` | Fujifilm Eterna-CP 3514DI | print film | D | | Fujifilm KB-1003E, 2010 |
| `fujifilm_eterna_cp_3521xd` | Fujifilm Eterna-CP 3521XD | print film | D | | Fujifilm KB-0601E, 2006 |
| `fujifilm_eterna_cp_3523xd` | Fujifilm Eterna-CP 3523XD | print film | D | | Fujifilm KB-1004E, 2010 |

Each profile's `metadata.datasource` names its document, pages and file checksum in full.

Not taken: Negs' `fujifilm_eterna_250d` and `fujifilm_velvia_100f` (this project already has stocks with these ids
from the colour films added earlier, see THIRD-PARTY.md; they keep their data), Negs' copies of the Python reference's stocks, and the black-and-white films
and papers.
