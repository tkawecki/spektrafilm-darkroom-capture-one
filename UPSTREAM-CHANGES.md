# Changes from the upstream projects

Spektrafilm Darkroom for Capture One is a **modified version** of three GPL-3.0 projects. This file states what was changed, as the licence requires. Authors and licences are listed in [THIRD-PARTY.md](THIRD-PARTY.md).

| Part | Upstream | Starting point |
|---|---|---|
| Capture One panel, launcher, installer | [Spektrafilm for Capture One](https://github.com/nothing-complex/spektrafilm-for-capture-one) by Luka Kauzlaric | branch `experimental/unchecked-capture-one`, commit `0607311` (2026-11-14) |
| Vulkan renderer (`upstream-ofx`) | spektrafilm OFX by Aedan Diez | commit `86476afc5b077de77e2278e3658d1ba9309892a1` |
| Python reference and film profiles (`upstream-spektrafilm`) | [spektrafilm](https://github.com/andreavolpato/spektrafilm) by Andrea Volpato | commit `3bb2c2d2801ff68b92019cf1dbcbb133d60832bc` |

The changes below were made between 2026-11-15 and 2026-12-04 by tkawecki. Two sets of fixes were ported from the original panel's commit `285f0aa` ("Harden saved looks, rendering, exports and installer upgrades"); the files concerned say so in their headers. On 2026-11-22 further fixes were ported from the original panel's v0.2.0 (commits after `285f0aa` up to `e7dd26f`), with the author's invitation; each changed place names the upstream commit, and they are listed in the section below. On 2026-12-03 more were ported from the original panel's 1.0 (commits from 2026-11-28 to 11-30).

## Camera colour filters (2026-12-04)

- A new per-look choice, "Filter in front of the lens" (Spektrafilm optics › Camera filter, default None): a taking filter whose spectral transmittance multiplies the film's spectral sensitivity before any spectral reconstruction, in every film model, as the Python reference's `experimental` branch does it (commit `b85bbfb`). Looks saved without it have no filter and render exactly as before.
- Filters: Hoya B&W contrast filters X0, X1, Y2, YA3, R1 (the curves of the reference's branch); Hoya warming W2, W4, W10, W12, cooling C2, C4, C8, C12 and fluorescent FL-Day, FL-W filters digitized by Pedro J. Aphalo from Hoya's catalogue, and the Hoya 82A and Skylight 1B filters he measured, from [photobiologyFilters](https://github.com/aphalo/photobiologyfilters) (GPL ≥ 2). Labels give the mired shift in decamired and name a Wratten equivalent only where the curve matches it.
- With automatic exposure the filter sits before the meter, as in the reference: the print is timed on the filtered, metered mid grey, and the change the filter makes to the reference's raw metering is applied on top of the panel's luminance metering. Without automatic exposure the film gets less light.
- As in the reference, the reflectance reconstructions and Mallett 2019 in film model 5 balance each film layer on its own filtered grey, so there a filter changes colours but not neutral greys.
- Checks: renders without a filter identical to the previous renderer; against the Python branch with its filters, the largest output difference stays at the level without a filter.

## Film model 5 and reflectance spectral reconstructions (2026-12-04)

- Film model 5 follows selected changes of the Python reference's unreleased `experimental` branch at commit `28bf883` (2026-07-08). It is a manual choice ("Model 5 (preview: experimental reference)"); new looks stay on model 4, and looks saved with models 1-4 render bit for bit as before.
- Gamut compression: output knees (0.95, 1, 1.6) in CAM16-UCS; input compression toward a smooth hull inscribed in the spectral locus with knee (0.815, 1, 1.2), centred on D65.
- White normalization: the Hanatos 2026 window is normalized on the white its spectra table reconstructs, so a neutral stays neutral; Mallett 2019 normalizes each channel.
- The film profiles of that branch (`upstream-ofx/Resources/data-model5`, CC BY-SA 4.0) with curves sampled from each profile's density model; the six films it no longer ships keep their model 3 profiles. Neutral print filters fitted by this renderer for every film/paper pair.
- Nonlinear (Langmuir) DIR couplers with the branch's coupler presets; the model 4 guard against reversed tones is recomputed for them.
- Grain: the branch's mass-conserving unsharp mask after the final grain blur, and RMS calibrated at the peak of the grain variance with the branch's grain presets.
- Three reflectance spectral reconstructions, film model 5 only: Arctic 2026 beta 04 by Andrea Volpato (the branch's default), Athanor 2026 beta 2.1 by Paulo Cunha Martins - Alchemy Color ([alchemy-color/athanor](https://github.com/alchemy-color/athanor), commit `e64c7c0`) and Mallett 2019 through its reflectance table. The tables (CC BY-SA 4.0) are kept unchanged in `upstream-ofx/Resources/data-model5/luts` and converted exactly to float32 for the renderer; their notices are packaged in `licenses/model5`. They are used as in the branch (projection under D65 with CAT16, relit by the film's reference illuminant, normalized on the table's own neutral, input compression centred on D65), with one difference: an 18.4% grey exposes the film at (1, 1, 1) as with Hanatos, so with automatic exposure the result equals the reference and without it the film gets 0.84 stop more. They have their own fitted neutral print filters. The renderer refuses them for models 1-4; the panel explains this and switches nothing.
- Checks against the Python branch for its 26 reference films (spatial and stochastic effects off): grey film exposure equal, largest output difference median about 2.3/255 for model 5 with Hanatos 2026 and 2.1-3.4/255 with the reflectance tables.

## Community stocks from Negs (2026-12-03)

- 45 colour films and 5 colour print films from [Negs](https://github.com/noahhaasis/negs) by Noah Haasis (commit `91bf26d`; CC BY-SA 4.0, partly adapted from Fotufilm by MUAStudio Inc., partly from manufacturers' datasheets) are offered as a separate group: in the film and paper lists they follow the other stocks, labelled "Community · …", and the eight profiles Negs marks approximate end in "· approx.". Slides are offered in Scan mode, print films in the paper list. The profiles are kept unchanged in `upstream-ofx/Resources/data-community`; black-and-white stocks are not included.
- They work in every film model (one set of tables for all). Neutral print filters for every pair with a community film or print film are fitted by this renderer, as for model 3; RMS grain targets come from Negs' grain presets; DIR couplers use the class defaults of the Python reference.
- Earlier stocks are unchanged: the new stocks are appended, so looks keep their stock, and renders of all earlier films and papers in models 1-4 are identical bit for bit.

## Experimental panel for Capture One 22 (2026-12-08)

- A third panel is built against Capture One 22 15.4.2.10, whose application files were extracted from the official, signed installer without installing it. Capture One 22 runs on .NET 6, so this panel targets .NET 6; the build picks the .NET of the Capture One it is built against, and the panels for 16.9 are unchanged. It has not been tested in a running Capture One 22.
- The panel adapts to the places where Capture One 15.4 differs (tool palette, Export commands and dialog, a few image settings). Every internal member it reads by name was checked against the 15.4.2.10 assemblies with a metadata-only tool (`tests/HostReflectionAudit`).
- Writing through export recipes is not available in Capture One 22, because it lacks parts of the export machinery this uses: Export saves Spektrafilm files with a save dialog at the selected recipe's size and format, and the panel says so. The launcher warns before starting Capture One 22 and also finds it in its own installation folder.

## Experimental panel for Capture One 16.9.2 (2026-12-03)

- A second panel is built against Capture One 16.9.2.3976, whose application files were extracted from the official, signed installer without installing it. It compiles without changes; a comparison of the two builds' managed interfaces (`tests/HostApiDiff`) found no change in anything the panel uses, including the members it reads by reflection. It has not been tested in a running Capture One 16.9.2.
- The launcher picks the panel for the installed Capture One (`panel\NativePanel.dll` for 16.9.0.3894, `panel\16.9.2.3976\NativePanel.dll` for 16.9.2.3976), says when it is experimental, and keeps the panel off on any other build. `Build-Windows.ps1 -ExtraCaptureOneDirectories` builds and stages panels for further builds; the installer and package include them. (Idea of a panel per host build: Spektrafilm for Capture One, bca8819.)

## Fixes from Spektrafilm for Capture One 1.0 and faster scanner edits (2026-12-03)

Adapted from Luka Kauzlaric's panel (upstream commits in brackets); each changed place names the commit.

- **Exact Capture One build:** the panel attaches only to the Capture One build it was compiled against (16.9.0.3894) and stays off on another one with a message, instead of failing later on changed internal parts; Capture One itself works normally (idea of bca8819).
- **Saved looks without a DIR amount** (saved before DIR existed, or by another integration sharing the settings folder) render with DIR off; the panel now shows and keeps 0 for them instead of showing 1 and saving it on the first edit, which changed the look (006ad3d, fixed the other way round).
- **Input spectral gamut compression** is greyed out when the look uses Mallett 2019, which never reads it (8aee5b9).
- **A saved look briefly held by another process** (a second window, a backup, an indexer) is read again after a short wait instead of being reported as unreadable (38b2d35).
- **Content Credentials:** a recipe that asks Capture One to sign the file is shown as not supported, with the reason, instead of being written unsigned; Spektrafilm cannot sign its rendered files (84d0804).
- **Shared export tokens:** Capture One's Job Name and shared subfolder, set once for all recipes, now reach the file name and folder of Spektrafilm exports (9081069).
- **Faster scanner edits in the Viewer:** when only scanner glare, MTF or sharpening change, the Viewer starts from the previous print instead of rendering film and print again; a sharpening change takes about 8 ms instead of 11 ms at 3000×2000. Pixels are identical with and without this (after 0c01fee and 5b5718e).
- Not ported: pausing the Viewer for a named proof profile (8d19e34). In Capture One 16.9.0 a named profile is always selected, so the Viewer would stay paused.

## Film model 4 and the Viewer at high zoom (2026-11-24)

New looks use film model 4; looks saved with models 1-3 render exactly as before (checked bit for bit, `tests/ParityTests/model_identity.py`).

- **Output gamut compression in CAM16-UCS**, the Python reference's default, instead of OkLch. The table of the largest in-gamut chroma per output colour space is built by the generator exactly as the reference builds it (new runtime file `renderer/SpektraOutputGamutCam16.f32`). Over all 26 films the largest output difference to the reference fell from 14-22/255 to 1.8-6.7/255.
- **Auto exposure measured as in the reference:** the photo is reduced to 256 px with the reference's anti-aliasing filter before metering (point sampling differed by up to 0.11 EV), and the reference's seven metering methods are available: center weighted, median, average, partial, matrix, multi-zone and highlight weighted (`upstream-ofx/src/SpektraAutoExposure.h`; within 0.0001 EV of the reference).
- **DIR curve guard:** strong DIR coupler settings no longer fold the corrected density curves (reversed tones); each film is held at the strength where its exposure axis would stop rising. The idea comes from darktable's spektrafilm module (`spektra_sim.c`, GPL-3.0); the limit is computed exactly. The reference's default DIR settings are below it for every film.
- **Scanner order as in the reference:** with the scanner blur or unsharp mask on, the output gamut is compressed before them, not after the sharpening.
- **Viewer at high zoom:** when less than half of the photo is visible, only the visible part (with a margin) is rendered at full resolution, by a second renderer process that keeps the source; the window's pixels equal those of a full-resolution frame. While a slider is dragged at high zoom the window follows it, instead of a low-resolution draft of the whole photo.

## Film models and parity with the Python reference (2026-11-23)

Each look records the version of the simulation it uses (`film-model`), so an update never changes a saved look: a look without the key renders exactly as before (model 1). New looks used model 3 until model 4 (above).

- **Model 2:** input chromatic adaptation with CAT16 instead of CAT02, as in the Python reference; exact Poisson counts where few grain particles develop; no cap at the expected seed count for nearly developed sublayers; the RMS grain model includes the final grain blur, so the RMS target holds for the finished grain.
- **Model 3:** model 2 with stock tables generated from the Python reference's film and paper profiles at the commit above (the OFX plug-in shipped older profiles), and neutral print filters fitted by this renderer so that a mid grey prints neutral (`upstream-ofx/tools/fit_neutral_print_filters.py`). Profile-derived data stays CC BY-SA 4.0.
- **Measured:** a stage-by-stage comparison with the Python reference (`tests/ParityTests`, the renderer's diagnostic `--debug-tap`) gives an output difference of 0.7-1.4/255 on average for all 26 films with model 3; a closed-loop test (`tests/GrainRmsTests/closed_loop_rms.py`) gives 1.00-1.04 of the RMS target with models 2 and 3.
- New looks use the spectral reconstruction Hanatos 2026, which is the reference's default method (its `hanatos2025` with the fitted adaptation window).
- A cache of the developed negative makes print, scan and output changes in the Viewer faster (identical output).

## Fixes ported from Spektrafilm for Capture One v0.2.0 (Luka Kauzlaric)

Adapted to this fork's code, which writes exports through Capture One's engine; upstream commits in brackets.

- Exports read Capture One's image settings again right before each image develops and wait for the Viewer's development; a timed-out request keeps Capture One's scheduler until its native callback has ended (3c90b88, 4370ebe).
- TIFF, PNG and JPEG writing stops at once when an export is cancelled (ab4d569). A recipe exporting chosen keyword libraries is refused when Capture One does not provide the library list, instead of exporting all keywords (a00f9d7).
- Looks of a catalog that was moved or renamed can be copied to its new place (14f1d5b and related); closing Capture One warns when an edit could be saved nowhere (bb5aa9b); "Restore grain" works after a restart (c1a0218).
- The panel's tab is selected only on its first attach (3acf354); empty tabs left in saved workspaces are reused (d34b6bc); a workspace change waits for a running export (479b709); the catalog check no longer touches the disk several times a second (dc9308b); the panel log is written in the background and kept to 16 MB (cd39774).
- The Viewer recovers when an offline original is connected (a4e59ba), does not save or compare a stale frame (fc97f9d), steps aside during Recipe Proofing (8a0ffea) and attaches only to the view of the selected image (5e51d76).
- Renderer: the tile overlap counts the halation scatter and bounce separately (3988f61, b748984).
- Not ported: the recipe sharpening override (ef1c4e5), which changes no RAW sharpening setting in Capture One 16.9.

## Panel (`NativePanel`, launcher, installer)

**Host**
- Works with Capture One 16.9.0.3894 (export dialog, selection, Viewer overlay). The launcher warns when another version is installed.
- Several catalogs and sessions in one Capture One process; settings stay separate per document and per variant.
- Own product name, installation folder and installer marker, so it does not replace or modify an installation of the original project.

**Looks and data safety**
- Undo and redo, named look versions, automatic versions before actions that replace a whole look, copy and apply between variants, presets.
- Saved looks keep fields this version does not know; unreadable looks are protected instead of overwritten; looks are backed up at start.
- Looks made with a second processing engine, which was removed again, are recognised and refused instead of being reinterpreted.

**Input from Capture One**
- "Neutral for film" input: the image is developed for the simulation with the camera's Linear Response curve and without sharpening, Clarity and Structure. Input colour spaces sRGB, Adobe RGB, ProPhoto RGB and Linear Rec.2020.
- Capture One's Enhanced Denoise is followed: the image is developed again when Capture One has finished its denoise file.
- New looks start with ProPhoto input, automatic film exposure and colour adaptation.

**Viewer**
- Native-resolution Viewer frames and "Auto", which renders at the on-screen size and at full size when zoomed in.
- Quick frames from Capture One's own preview after selecting an image or adjusting it in Capture One; drag previews that are not dropped while a slider moves; an adaptive wait before a full develop.
- Monitor colour management off the UI thread with an exact colour table per monitor profile.
- Scopes, pinned reference comparison, exposure strips.

**Export**
- Capture One's own Export writes the Spektrafilm image through Capture One's recipes. The render is opened by Capture One as a temporary image outside the catalog and written by its image core, so the recipe's location, token file names, format (including PSD and PSB), ICC profile, size, resolution, metadata, watermark, output sharpening and crop-as-path apply as in an ordinary Capture One export. Several recipes at once, one render per group of recipes with the same size, crop and colour space; a list of all files before the export; Capture One's collision rules, never replacing an original or a file next to the originals; an export journal so an interrupted export can be resumed; the look described in the file's XMP. Counters in file names follow Capture One's export: one number per image, shared by all its recipes. In a catalog, which has no output location, a recipe that writes there is refused with a note instead of being written to the program's folder. JPEG sources that were not shown yet no longer fail their first batch or recipe export. The image settings are read again for every file, as Capture One's own export does, which removes a crash in Capture One's image library seen while it rebuilt thumbnails. Capture One 16.9 writes 16-bit PNG samples in the wrong byte order; the panel repairs such files.
- Up to 100 megapixels and 16,384 px per side, tiled above 32 MP; batch export of selected variants with each variant's own settings; a progress window with cancel.
- TIFF and PNG (16-bit), JPEG, linear DNG; export colour spaces with generated ICC profiles.
- Colour-only LUT export from the native renderer (.cube, Hald CLUT, OCIO bundle).

**Controls**
- Post-scan finishing (exposure, contrast, micro contrast, levels, curves, hue/saturation, split toning), scan geometry, paper textures and border.
- Film and paper base density, emulsion aging, print developer exhaustion, RMS grain, Grain synthesis options, highlight boost for halation, scanner white and black levels.
- Controls that cannot affect the current mode are disabled and keep their values; a warning when DIR coupler settings change tone strongly.
- Automatic film exposure and metering under Defaults, look versions directly below, full slider names.

## Renderer (`upstream-ofx`, `ofx-still-renderer`)

- Input reuse on the GPU across render requests (from the original panel, 2026-11-14).
- A still-image wrapper with a streaming protocol, a version handshake, serialised requests and a shared-memory output for native Viewer frames; tile sizes for native previews.
- Viewer frames packed by the renderer, including look strength, identical to the managed conversion.
- Grain: mean-colour restore, an RMS grain model, and for Grain synthesis aperture integration, noise matching, a final blur in transmission and a GPU watchdog guard.
- Diffusion blur that is exact and the same in Viewer and export; halation highlight boost measured from the brightest value; scanner white and black levels that keep mid-grey.
- Emulsion aging, film and paper base density, six additional colour-film profiles appended without changing existing profile indices.
- With the new options off, output is bit-identical to the renderer before each change; the tests in `tests/` check this.

## Python reference (`upstream-spektrafilm`)

A source subset without examples, screenshots and unrelated tests. The profile reader accepts the schema additions of the six added profiles. It is used only for the optional LUT export and as a reference in tests.
