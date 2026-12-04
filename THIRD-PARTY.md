# Third-party notices

Spektrafilm Darkroom for Capture One is an unofficial project for a separately installed copy of Capture One. It is not affiliated with Capture One A/S or with the authors of the projects below. The title names the film emulation engine and the host application; trademark rights are outside the scope of the code and data licences below.

## Spektrafilm for Capture One (the original integration)

This project is a modified version of [Spektrafilm for Capture One](https://github.com/nothing-complex/spektrafilm-for-capture-one) by [Luka Kauzlaric](https://www.lukakauzlaric.com), GNU GPL version 3: the Capture One panel, the launcher, the installer and the still-renderer wrapper started from its branch `experimental/unchecked-capture-one` at commit `0607311` (2026-11-14). Later fixes were ported from its commit `285f0aa`. The changes are summarised in [UPSTREAM-CHANGES.md](UPSTREAM-CHANGES.md). If you use Capture One 16.4, use the original project.

## spektrafilm OFX

The Vulkan renderer is built from Aedan Diez’s public [spektrafilm OFX](https://spektrafilm.114c.de/) source ([repository](https://github.com/chaert-s/spektrafilm-ofx)) at commit `86476afc5b077de77e2278e3658d1ba9309892a1`, with the changes recorded in [UPSTREAM-CHANGES.md](UPSTREAM-CHANGES.md). The [OFX source license](upstream-ofx/LICENSE.txt) is GNU GPL version 3. The renderer executable, compiled shaders, and runtime tables in the Windows release are built from the corresponding source and public inputs in this repository. The bundled OFX stock files retain their individual credits and license notices. See the [OFX source](https://github.com/chaert-s/spektrafilm-ofx/tree/86476afc5b077de77e2278e3658d1ba9309892a1) and [upstream third-party notices](upstream-ofx/Legal/THIRD_PARTY_NOTICES.txt).

The upstream [official binary notice](upstream-ofx/Legal/SPEKTRAFILM_OFX_LICENSE.txt) and [OFX-exported LUT license](upstream-ofx/Legal/SPEKTRAFILM_OFX_LUT_LICENSE.txt) are kept for reference. They cover upstream official packages and their exported LUTs. This project builds its own renderer. The package omits the official OFX bundles, their presets, and the licensed SMPTE ST 2065-2 data required by Academy Printer Density.

The spectral reconstruction includes Johannes Hanika’s Hanatos 2025 work and an alternate reconstruction based on Mallett and Yuksel’s 2019 paper. The upstream notices link to the original work. [vkdt](https://github.com/hanatos/vkdt) · [Mallett and Yuksel](https://diglib.eg.org/items/bbffa865-e99c-4c1f-bd33-70102dc8af78)

## spektrafilm Python reference

The optional LUT worker uses the GPLv3 Python reference implementation by Andrea Volpato at commit `3bb2c2d2801ff68b92019cf1dbcbb133d60832bc`. The upstream [source license](upstream-spektrafilm/LICENSE), [citation metadata](upstream-spektrafilm/CITATION.cff), and [profile and LUT license](upstream-spektrafilm/SPEKTRAFILM_LICENSE.txt) accompany it. Its film profile JSONs and direct derivatives, including `.cube` files exported by this project’s optional Python worker, carry CC BY-SA 4.0 attribution to Andrea Volpato. If you share an exported LUT, retain its attribution, source and license links, and indicate changes. [spektrafilm reference source](https://github.com/andreavolpato/spektrafilm/tree/3bb2c2d2801ff68b92019cf1dbcbb133d60832bc) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

Film model 3 (2026-11-23): the renderer contains stock tables generated from the reference's profiles in `upstream-spektrafilm/src/spektrafilm/data/profiles` (same commit), and neutral print filters fitted to them by this project (`upstream-ofx/Resources/data-model3/neutral_print_filters.json`, `upstream-ofx/tools/fit_neutral_print_filters.py`). Both are encodings of spektrafilm profiles by Andrea Volpato, https://github.com/andreavolpato/spektrafilm, licensed CC BY-SA 4.0; the fitted filters are modified by Spektrafilm C1. Models 1 and 2 keep the profiles of the upstream OpenFX plug-in in `upstream-ofx/Resources/data`.

Film model 5 (2026-12-04): stock tables generated from the colour profiles of the reference's unreleased `experimental` branch at commit `28bf883e1672e884307edc75852549376e13644e` (2026-07-08), copied unchanged with their licence into `upstream-ofx/Resources/data-model5` (`SOURCE.md` there), together with that branch's DIR-coupler and grain presets (`presets/couplers.toml`, `presets/grain.toml`), all CC BY-SA 4.0 by Andrea Volpato; the neutral print filters for model 5 (`upstream-ofx/Resources/data-model5/neutral_print_filters.json`) are fitted by this project and so modified by Spektrafilm C1. The model 5 code changes (gamut compression knees and inscribed locus hull, white normalization, Langmuir DIR couplers, multiplicative grain unsharp mask, RMS calibration at the variance peak) are ports of that branch's GPL-3.0 code; each place names the upstream commit.

Film model 5 reflectance spectral reconstructions (2026-12-04): `upstream-ofx/Resources/data-model5/luts` holds three reflectance spectral-upsampling tables, copied unchanged and converted to float32 for the renderer (`renderer\SpektraReflectance*.f32`); origin, hashes and use in [SOURCE.md](upstream-ofx/Resources/data-model5/SOURCE.md).
- Arctic 2026 (beta 04) and the Mallett 2019 reflectance table by Andrea Volpato, from spektrafilm `experimental` at `28bf883`, CC BY-SA 4.0 ([SPEKTRAFILM_LICENSE.txt](upstream-ofx/Resources/data-model5/SPEKTRAFILM_LICENSE.txt)). The way the renderer uses them (relighting, normalization, input gamut compression) is a port of that branch's GPL-3.0 code (`compute_reflectance_tc_lut`).
- Athanor 2026 beta 2.1 by Paulo Cunha Martins - Alchemy Color, [alchemy-color/athanor](https://github.com/alchemy-color/athanor) at commit `e64c7c05ec7ade0f3e7d301b51e4463082103c53`, table CC BY-SA 4.0 ([ATHANOR_LICENSE-DATA.md](upstream-ofx/Resources/data-model5/luts/ATHANOR_LICENSE-DATA.md); credits of the data it was built from: [ATHANOR_CREDITS.md](upstream-ofx/Resources/data-model5/luts/ATHANOR_CREDITS.md)); its GPL-3.0 code is not used. If you share material made with it, credit "Paulo Cunha Martins - Alchemy Color (Athanor 2026 beta 2.1)", link the licence and indicate changes.
The neutral print filters for these methods (`upstream-ofx/Resources/data-model5/neutral_print_filters_reflectance.json`) are fitted by this project to the model 5 profiles, so CC BY-SA 4.0, modified by Spektrafilm C1. The release packages these notices under `licenses\model5\`.

## Camera colour filters

The camera (taking) colour filters (2026-12-04) follow the reference's experimental branch (commit `b85bbfb`, GPL-3.0 code by Andrea Volpato: the filter multiplies the film sensitivity). The renderer's table `upstream-ofx/src/SpektraCameraFilters.generated.h` is generated by `upstream-ofx/tools/generate_camera_filters.py` from curves copied unchanged into `upstream-ofx/Resources/data-filters` (origin, commits, conversion and labels: [SOURCE.md](upstream-ofx/Resources/data-filters/SOURCE.md)):
- Hoya B&W contrast filters X0, X1, Y2, YA3 and R1: the curves of spektrafilm `experimental` at `28bf883` by Andrea Volpato, part of its GPL-3.0 repository ([LICENSE](upstream-ofx/Resources/data-filters/spektrafilm/LICENSE)).
- Hoya warming (W2, W4, W10, W12), cooling (C2, C4, C8, C12) and fluorescent (FL-Day, FL-W) filters: curves digitized by Pedro J. Aphalo from plots in Hoya's catalogue, and the Hoya 82A and Skylight 1B filters measured by him with a spectrophotometer, from the R package [photobiologyFilters](https://github.com/aphalo/photobiologyfilters) (Pedro J. Aphalo, with contributors listed in its [DESCRIPTION](upstream-ofx/Resources/data-filters/photobiologyFilters/DESCRIPTION)) at commit `f881fb1786ac5492d472f46477055af1736687a6`, GPL (>= 2), redistributed here under GPL-3.0 ([LICENSE-NOTICE.md](upstream-ofx/Resources/data-filters/photobiologyFilters/LICENSE-NOTICE.md)). Hoya is a trademark of its owner.
The resampled table is a modified version of these curves (resampled to 380–780 nm, 5 nm; two curves extended beyond 745/749 nm; clamped to [0, 1]). The release packages these notices under `licenses\filters\`.

## Community stocks from Negs

45 colour films and 5 colour print films, shown in the panel as the group "Community", are the film profiles of [Negs](https://github.com/noahhaasis/negs) by Noah Haasis at commit `91bf26d8420ce77f8a6cd957af82519fdc088b91`, copied unchanged with their own metadata into `upstream-ofx/Resources/data-community/profiles` (list, origin and changes: [SOURCE.md](upstream-ofx/Resources/data-community/SOURCE.md)). Profile data: CC BY-SA 4.0; Negs' code (GPL-3.0) is not used.

- 24 profiles are adapted from the Fotufilm film profiles by MUAStudio Inc. ([fotufilm.com](https://fotufilm.com), fotufilm-engine commit `96623ba`), converted for Negs by Noah Haasis; notice: [FOTUFILM_LICENSE.txt](upstream-ofx/Resources/data-community/FOTUFILM_LICENSE.txt). Eight of them are marked approximate (modelled from samples) and labelled "· approx." in the panel.
- 26 profiles were prepared for Negs by Noah Haasis from manufacturers' datasheets (measurement data © FUJIFILM Corporation, Eastman Kodak Company, Agfa-Gevaert, Konica Minolta), with the method and generic dye spectra of spektrafilm by Andrea Volpato ([SPEKTRAFILM_LICENSE.txt](upstream-ofx/Resources/data-community/SPEKTRAFILM_LICENSE.txt)).
- Negs' notes on its changes: [CHANGELOG.txt](upstream-ofx/Resources/data-community/CHANGELOG.txt). The RMS grain targets of these films come from Negs' `presets/grain.toml` (CC BY-SA 4.0).

The renderer's tables for these stocks, their Hanatos 2025 band-pass (derived from the fitted window) and the neutral print filters fitted to them by this project (`upstream-ofx/Resources/data-model3/neutral_print_filters.json`, `upstream-ofx/Resources/data-community/neutral_print_filters_model2.json`) are derived from these profiles, CC BY-SA 4.0, modified by Spektrafilm C1. If you share material made from them, credit Negs (Noah Haasis), Fotufilm (MUAStudio Inc.) and spektrafilm (Andrea Volpato) as above, link the licence and indicate changes.

## Parts adapted from The Dyeworks 2.2.3

Some parts are adapted from The Dyeworks 2.2.3 by Celian Le Bolloch, a GPL-3 fork of Andrea Volpato's spektrafilm ([source](https://github.com/natcelian/spektrafilm.exe)). Code: GPL-3.0; profile data: CC BY-SA 4.0. Each adapted source file names its origin in its header.

- **Profiles:** six colour-film profiles (Eterna 250D, Velvia 100F, Ultramax 800, Vision2 100T/500T/50D) and their TH-KG3 print-filter entries, with their metadata unchanged.
- **Renderer:** RMS grain (`SpektraGrainRms.h`, GPL-3.0-or-later), emulsion aging (`SpektraFilmAging.h`), film and paper base density (`SpektraBaseDensity.h`).
- **Panel:** scan finishing and micro contrast (`Finishing.cs`, `FinishingMicroContrast.cs`), scan geometry (`ScanGeometry.cs`), paper textures and border (`PaperDecoration.cs`), Hald/LUT layout (`ColorLutFiles.cs`), linear DNG (`LinearDngWriter.cs`), exposure strips (`ExposureComparisonModel.cs`) and the export colour-space list.

## Photos

- The panel screenshot (`assets/screenshot.jpg`, Quick start) and the photo of a village with white houses and palms in the user manual are the project author's own photos: © the author, all rights reserved. They are not covered by the GPL or CC BY-SA licences of this repository and may not be reused without the author's permission.
- The other example photos in the user manual are free photos released under CC0 1.0 on discuss.pixls.us: two photos of a heath by Kees Guequierre ([PlayRaw] Heath) and the arcades in Rome by the user shown as anon42681393. Sources are listed in the manual's chapter "Sources and licences".

## External dependencies

Builds use a locally installed Vulkan SDK and Visual Studio C++ toolchain. The panel builds against managed assemblies in the user’s Capture One installation. The distribution excludes those assemblies, Capture One SDK files, and Capture One camera ICC templates. The renderer uses the Vulkan loader supplied by the installed graphics drivers. The optional Python setup obtains Python packages from their package index. Those packages retain their own licenses and notices. No Python wheels, LLVM tools, standalone Vulkan SDK files, or Capture One components are redistributed here.
