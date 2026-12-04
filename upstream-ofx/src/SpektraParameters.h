#pragma once

#include <cstdint>

namespace spektrafilm {

enum class ProcessMode : int32_t {
  PrintSimulation = 0,
  ScanNegative = 1,
  ProcessNegative = 2,
};

//Outdated
enum class RenderOutputMode : int32_t {
  FinalPreview = 0,
  FilmDensityCmy = 1,
  FilmDensityCmyWithGrain = 2,
  FilmLogRaw = 3,
  PrintLogRaw = 4,
  PrintDensityCmy = 5,
};

// Spektrafilm C1 stage taps (2026-11-23, diagnostics only): the still renderer returns the image at a stage boundary
// instead of the output, for stage-by-stage comparison with the Python reference (tests/ParityTests). Untiled
// print-simulation and scan renders only; units in the comments name the matching Python tap.
enum class DebugTap : int32_t {
  None = 0,
  FilmLog = 1,             // log10 film exposure after camera diffusion and halation (Python log_e_film)
  FilmDensityPreGrain = 2, // CMY film density after development and DIR couplers, without grain
  FilmDensity = 3,         // CMY film density with grain (Python cmy_film)
  PrintLog = 4,            // log10 print exposure after print diffusion (Python log_e_print), print simulation only
  PrintDensity = 5,        // CMY print density (Python cmy_print), print simulation only
};

enum class RgbToRawMethod : int32_t {
  Hanatos2025 = 0,
  Mallett2019 = 1,
  Hanatos2026 = 2,
  // Spektrafilm C1 film model 5 (2026-12-04): reflectance spectral-upsampling tables of the reference's experimental
  // branch (spektrafilm.utils.spectral_upsampling.compute_reflectance_tc_lut): Arctic 2026 beta 04 (Andrea Volpato)
  // and Athanor 2026 beta 2.1 (Paulo Cunha Martins - Alchemy Color), and Mallett 2019 through that branch's
  // reflectance table (mallett2019_reflectance_xy_tc; Mallett2019 itself keeps its matrix in every model, so looks
  // saved with it do not change). Film model 5 only; the renderer refuses them for models 1-4.
  Arctic2026Beta04 = 3,
  Athanor2026Beta21 = 4,
  Mallett2019Reflectance = 5,
};

inline bool isReflectanceRgbToRawMethod(RgbToRawMethod method) {
  return method == RgbToRawMethod::Arctic2026Beta04 || method == RgbToRawMethod::Athanor2026Beta21 ||
         method == RgbToRawMethod::Mallett2019Reflectance;
}

enum class AutoExposureMethod : int32_t {
  CenterWeighted = 0,
  Median = 1,
  // Spektrafilm C1 2026-11-24: the other metering methods of the Python reference (SpektraAutoExposure.h).
  Average = 2,
  Partial = 3,
  Matrix = 4,
  MultiZone = 5,
  HighlightWeighted = 6,
};

enum class PushPullMode : int32_t {
  Standard = 0,
  Experimental = 1,
};

enum class FilmAgeStorage : int32_t { Frozen = 0, Cold = 1, Room = 2, HotHumid = 3 };

enum class PrintTimingMode : int32_t {
  FilteredEnlarger = 0,
  ApdPrinterDensity = 1,
};

enum class OutputRole : int32_t {
  DisplaySdr = 0,
  DisplayHdr = 1,
  Rcm = 2,
};

enum class HdrPreset : int32_t {
  Pq1000 = 0,
  Pq4000 = 1,
  Hlg1000 = 2,
  Custom = 3,
};

enum class HdrTransfer : int32_t {
  Pq = 0,
  Hlg = 1,
};

enum class HdrToneMapping : int32_t {
  SoftRolloff = 0,
  HardClip = 1,
};

enum class GrainModel : int32_t {
  Preview = 0,
  Production = 1,
  GrainSynthesis = 2,
  RmsCalibrated = 3,
};

enum class GpuRenderTilingMode : int32_t {
  LegacyFullFrame = 0,
  Tiled = 1,
};

enum class FilmFormat : int32_t {
  Standard8 = 0,
  Super8 = 1,
  Standard16 = 2,
  Super16 = 3,
  Standard35 = 4,
  Super35 = 5,
  Standard65 = 6,
  Imax70 = 7,
};

enum class DiffusionFilterFamily : int32_t {
  Glimmerglass = 0,
  BlackProMist = 1,
  ProMist = 2,
  CineBloom = 3,
};

enum class ColorSpace : int32_t {
  ArriLogC4 = 0,
  ArriLogC3Ei800 = 1,
  BmdFilmWideGamutGen5 = 2,
  DavinciIntermediateWideGamut = 3,
  RedLog3G10RedWideGamutRgb = 4,
  SonySLog3SGamut3 = 5,
  SonySLog3SGamut3Cine = 6,
  CanonLog2CinemaGamutD55 = 7,
  CanonLog3CinemaGamutD55 = 8,
  PanasonicVLogVGamut = 9,
  Aces2065_1 = 10,
  AcesCg = 11,
  AcesCct = 12,
  AcesCc = 13,
  LinearRec2020 = 14,
  LinearRec709 = 15,
  LinearP3D65 = 16,
  Srgb = 17,
  DisplayP3 = 18,
  ProPhotoRgb = 19,
  AdobeRgb1998 = 20,
  DciP3 = 21,
  P3D65Gamma22 = 22,
  P3D65Gamma26 = 23,
  Rec709Gamma22 = 24,
  Rec709Gamma24 = 25,
};

// Spektrafilm C1 Viewer window (2026-11-23): render only this rectangle of the render window (frame coordinates),
// with every full-frame step (auto exposure, halation boost milestone, spatial-effect context, grain positions)
// taken from the whole frame, so the pixels equal the same pixels of a full render. Uses the tiled path.
struct ViewWindow {
  bool enabled = false;
  int32_t x = 0;
  int32_t y = 0;
  int32_t width = 0;
  int32_t height = 0;
};

struct RenderParams {
  ProcessMode process = ProcessMode::PrintSimulation;
  bool scanNegativeInvert = false;
  RenderOutputMode renderOutput = RenderOutputMode::FinalPreview;
  RgbToRawMethod rgbToRawMethod = RgbToRawMethod::Hanatos2026;
  // Spektrafilm C1 film model saved in each look: 1 = the model looks were made with until 2026-11-23 (CAT02 input
  // adaptation), 2 = Python-reference parity fixes (CAT16 input adaptation, grain), 3 = model 2 with the stock
  // profiles of the Python reference (profileDataSet), 4 = model 3 with the Python reference defaults of 2026-11-24
  // (CAM16-UCS output gamut compression, auto exposure metering, DIR curve guard), 5 = model 4 with selected look
  // changes of the reference's experimental branch 28bf883 (docs/MODEL5-PLAN-20261204.md). Old looks keep their model.
  int32_t filmModel = 1;
  // Spektrafilm C1 Viewer stream: set by the still renderer when only print, scan or output options changed since
  // the previous render of the same source, so the developed negative of that render may be reused. Never parsed
  // from options; the renderer still checks that its cached negative belongs to this source, size and layout.
  bool reuseFilmStage = false;
  // Spektrafilm C1 Viewer stream: set by the still renderer when, since the previous render of the same source, only
  // scanner glare, scanner MTF or the scanner unsharp mask changed, so the linear print of that render may be reused.
  // Never parsed from options; the renderer still checks source, size, buffers and which scanner steps changed.
  bool reuseScannerStage = false;
  DebugTap debugTap = DebugTap::None;
  ViewWindow viewWindow;
  ColorSpace inputColorSpace = ColorSpace::ArriLogC4;
  ColorSpace outputColorSpace = ColorSpace::Rec709Gamma24;
  OutputRole outputRole = OutputRole::DisplaySdr;
  HdrPreset hdrPreset = HdrPreset::Pq1000;
  HdrTransfer hdrTransfer = HdrTransfer::Pq;
  float hdrReferenceWhiteNits = 203.0f;
  float hdrPeakNits = 1000.0f;
  float hdrExposureEv = 0.0f;
  HdrToneMapping hdrToneMapping = HdrToneMapping::HardClip;
  bool colorAdaptation = false;
  bool colorAdaptationInputCompression = true;
  bool colorAdaptationCurveSmoothing = true;
  bool colorAdaptationOutputLightnessCompression = true;
  bool colorAdaptationOutputChromaCompression = true;
  int32_t film = 2;
  int32_t paper = 3;
  PrintTimingMode printTiming = PrintTimingMode::FilteredEnlarger;

  bool cameraUvFilterEnabled = false;
  float cameraUvCutNm = 410.0f;
  bool cameraIrFilterEnabled = false;
  float cameraIrCutNm = 675.0f;
  // Spektrafilm C1 camera (taking) colour filter (2026-12-04, after the reference's experimental branch, b85bbfb):
  // 0 = none, otherwise 1 + the index in kSpektraCameraFilterIds (SpektraCameraFilters.generated.h). Its spectral
  // transmittance multiplies the film sensitivity of every spectral reconstruction in every film model.
  int32_t cameraColorFilter = 0;
  // Set when the film exposure is auto exposed although autoExposure is false: the tiled path meters once and clears
  // autoExposure, and the panel's colour-only LUT bakes without metering a look that meters. With a camera filter,
  // auto exposure lands the filtered mid grey at the unfiltered exposure (cameraColorFilterCompensated).
  bool cameraColorFilterAutoExposure = false;

  float filmExposureEv = 0.0f;
  bool autoExposure = false;
  AutoExposureMethod autoExposureMethod = AutoExposureMethod::CenterWeighted;
  float printExposureEv = 0.0f;
  PushPullMode filmPushPullMode = PushPullMode::Standard;
  float filmPushPullStops = 0.0f;
  float printPushPullStops = 0.0f;
  float negativeBleachBypassAmount = 0.0f;
  float negativeLeucoCyanCoupling = 1.0f;
  float printBleachBypassAmount = 0.0f;
  float filmGamma = 1.0f;
  float printGamma = 1.0f;
  float printDeveloperExhaustion = 0.0f;
  float printShadowShape = 0.0f;
  float printHighlightShape = 0.0f;

  bool filmBaseEnabled = true;
  float filmBaseScale = 1.0f;
  float filmBaseTilt = 0.0f;
  float filmBaseCyan = 1.0f;
  float filmBaseMagenta = 1.0f;
  float filmBaseYellow = 1.0f;
  bool printBaseEnabled = true;
  float printBaseScale = 1.0f;
  float printBaseCyan = 1.0f;
  float printBaseMagenta = 1.0f;
  float printBaseYellow = 1.0f;

  bool filmAgingEnabled = false;
  float filmAgeYears = 0.0f;
  FilmAgeStorage filmAgeStorage = FilmAgeStorage::Room;
  float filmAgeFogR = 0.0f;
  float filmAgeFogG = 0.0f;
  float filmAgeFogB = 0.0f;
  float filmAgeGamma = 1.0f;
  float filmAgeGammaR = 1.0f;
  float filmAgeGammaG = 1.0f;
  float filmAgeGammaB = 1.0f;
  float filmAgeDensityScale = 1.0f;
  float filmAgeGrainGain = 1.0f;
  float filmAgeSpeedLossEv = 0.0f;

  float filterC = 0.0f;
  float filterMShift = 0.0f;
  float filterYShift = 0.0f;
  float enlargerScale = 1.0f;
  float enlargerOffsetXPercent = 0.0f;
  float enlargerOffsetYPercent = 0.0f;
  float preflashExposure = 0.0f;
  float preflashMFilterShift = 0.0f;
  float preflashYFilterShift = 0.0f;
  float printerLightsR = 0.0f;
  float printerLightsG = 0.0f;
  float printerLightsB = 0.0f;
  bool printerLightsGang = false;
  bool printerLightCalibration = true;

  float dirCouplersAmount = 0.0f;
  float dirCouplersDiffusionUm = 20.0f;
  float dirCouplersDiffusionTailUm = 200.0f;
  float dirCouplersDiffusionTailWeight = 0.06f;
  float dirCouplersInhibitionSameLayer = 1.0f;
  float dirCouplersInhibitionInterlayer = 1.0f;
  float dirCouplersGammaSameLayerR = 0.336f;
  float dirCouplersGammaSameLayerG = 0.319f;
  float dirCouplersGammaSameLayerB = 0.273f;
  float dirCouplersGammaRToG = 0.353f;
  float dirCouplersGammaRToB = 0.302f;
  float dirCouplersGammaGToR = 0.154f;
  float dirCouplersGammaGToB = 0.353f;
  float dirCouplersGammaBToR = 0.168f;
  float dirCouplersGammaBToG = 0.226f;

  bool grainEnabled = false;
  GrainModel grainModel = GrainModel::Preview;
  // RMS is an additional Production-calibrated model; old grain fields retain
  // their defaults and saved meaning. Stock targets do not overwrite controls.
  bool grainRmsUseStock = true;
  float grainRmsR = 7.0f;
  float grainRmsG = 7.0f;
  float grainRmsB = 12.0f;
  float grainRmsStrength = 1.0f;
  FilmFormat filmFormat = FilmFormat::Standard35;
  float grainAmount = 1.0f;
  float grainSaturation = 1.0f;
  bool grainSublayersEnabled = true;
  int32_t grainSubLayerCount = 1;
  float grainParticleAreaUm2 = 0.1f;
  float grainParticleScaleR = 1.2f;
  float grainParticleScaleG = 1.0f;
  float grainParticleScaleB = 2.5f;
  float grainParticleScaleLayer0 = 6.0f;
  float grainParticleScaleLayer1 = 1.0f;
  float grainParticleScaleLayer2 = 0.4f;
  float grainDensityMinR = 0.04f;
  float grainDensityMinG = 0.05f;
  float grainDensityMinB = 0.06f;
  float grainUniformityR = 0.99f;
  float grainUniformityG = 0.97f;
  float grainUniformityB = 0.98f;
  float grainFinalBlurUm = 11.8f;
  float grainBlurDyeCloudsUm = 1.0f;
  float grainMicroStructureScale = 0.2f;
  float grainMicroStructureSigmaNm = 30.0f;
  uint32_t grainSeed = 1;
  bool grainAnimate = false;
  float grainSynthesisSize = 1.0f;
  float grainSynthesisAmount = 1.0f;
  float grainSynthesisSharpness = 1.0f;
  float grainSynthesisQuality = 1.0f;
  int32_t grainSynthesisSamples = 128;
  float grainSynthesisMeanRadiusUm = 0.25f;
  float grainSynthesisRadiusStdDevRatio = 0.0f;
  float grainSynthesisObservationSigmaUm = 1.0f;
  float grainSynthesisCellSizeRatio = 1.0f;
  float grainSynthesisMaxRadiusQuantile = 0.999f;
  float grainSynthesisCoverageEpsilon = 0.0001f;
  int32_t grainSynthesisMaxGrainsPerCell = 32;
  float grainSynthesisRadiusScaleR = 1.2f;
  float grainSynthesisRadiusScaleG = 1.0f;
  float grainSynthesisRadiusScaleB = 2.5f;
  float grainSynthesisLayerScale0 = 6.0f;
  float grainSynthesisLayerScale1 = 1.0f;
  float grainSynthesisLayerScale2 = 0.4f;
  bool grainSynthesisLayered = true;
  // Spektrafilm C1: scale the grainy print so its local mean matches the grain-free print
  // (mean-colour restore after flx-film-lab). Off keeps the reference behaviour.
  bool grainMeanRestore = false;
  // Spektrafilm C1: Grain synthesis aperture integration. The observation window grows with the film
  // footprint of an output pixel above a 6 um reference pixel (24 MP on 35 mm), so smaller renders average
  // grain like a downscaled export instead of point-sampling it. Off keeps the reference behaviour.
  bool grainSynthesisAperture = false;
  // Spektrafilm C1: with aperture integration above the reference pixel, scale each pixel's sampled coverage
  // around its expected value so its variance equals the Boolean-model variance of the observation window,
  // removing the extra Monte Carlo noise of a finite sample count. Needs grainSynthesisAperture.
  bool grainSynthesisNoiseMatch = false;
  // Spektrafilm C1: Grain synthesis final blur averages transmitted light (10^-D) instead of density, as an
  // optical blur does. Off keeps the original density-domain blur.
  bool grainSynthesisTransmissionBlur = false;

  bool halationEnabled = false;
  float scatterAmount = 1.0f;
  float scatterScale = 1.0f;
  float halationAmount = 1.0f;
  float halationScale = 1.0f;
  float halationStrengthR = 0.05f;
  float halationStrengthG = 0.015f;
  float halationStrengthB = 0.0f;
  float halationFirstSigmaUmR = 65.0f;
  float halationFirstSigmaUmG = 65.0f;
  float halationFirstSigmaUmB = 65.0f;
  float halationBoostEv = 0.0f;
  float halationBoostRange = 0.3f;
  float halationProtectEv = 4.0f;
  // Spektrafilm C1: measure protection down from the frame's brightest raw value instead of up from
  // mid grey. Clipped sources (Capture One ends 2-3 EV above mid grey) otherwise never reach a 4 EV threshold.
  bool halationProtectRelative = false;

  bool cameraDiffusionEnabled = false;
  DiffusionFilterFamily cameraDiffusionFamily = DiffusionFilterFamily::BlackProMist;
  float cameraDiffusionStrength = 0.5f;
  float cameraDiffusionSpatialScale = 1.0f;
  float cameraDiffusionHaloWarmth = 0.0f;
  float cameraDiffusionCoreIntensity = 1.0f;
  float cameraDiffusionCoreSize = 1.0f;
  float cameraDiffusionHaloIntensity = 1.0f;
  float cameraDiffusionHaloSize = 1.0f;
  float cameraDiffusionBloomIntensity = 1.0f;
  float cameraDiffusionBloomSize = 1.0f;

  bool printDiffusionEnabled = false;
  DiffusionFilterFamily printDiffusionFamily = DiffusionFilterFamily::BlackProMist;
  float printDiffusionStrength = 0.5f;
  float printDiffusionSpatialScale = 1.0f;
  float printDiffusionHaloWarmth = 0.0f;
  float printDiffusionCoreIntensity = 1.0f;
  float printDiffusionCoreSize = 1.0f;
  float printDiffusionHaloIntensity = 1.0f;
  float printDiffusionHaloSize = 1.0f;
  float printDiffusionBloomIntensity = 1.0f;
  float printDiffusionBloomSize = 1.0f;

  bool scannerEnabled = false;
  bool scannerWhiteCorrection = false;
  bool scannerBlackCorrection = false;
  float scannerWhiteLevel = 0.98f;
  float scannerBlackLevel = 0.01f;
  float glarePercent = 0.03f;
  float glareRoughness = 0.7f;
  float glareBlur = 0.5f;
  float scannerMtf50LpMm = 60.0f;
  float scannerUnsharpRadiusUm = 5.0f;
  float scannerUnsharpAmount = 0.7f;

  GpuRenderTilingMode gpuRenderTiling = GpuRenderTilingMode::LegacyFullFrame;
};

enum ColorAdaptationFlag : uint32_t {
  kColorAdaptationInputCompression = 1u << 0u,
  kColorAdaptationCurveSmoothing = 1u << 1u,
  kColorAdaptationOutputLightnessCompression = 1u << 2u,
  kColorAdaptationOutputChromaCompression = 1u << 3u,
  // Spektrafilm C1 film model 4: output compression in CAM16-UCS (the Python reference default) instead of OkLch.
  kColorAdaptationOutputCam16Ucs = 1u << 4u,
  // Spektrafilm C1 film model 5: the output knees of the reference's experimental branch (4260c7b).
  kColorAdaptationOutputModel5Knees = 1u << 5u,
};

// Spektrafilm C1 film model 3 (2026-11-23): the stock tables generated from the Python reference's profiles
// (SpektraProfileCurves.h dataSet 3); models 1 and 2 keep the tables they were made with (dataSet 1).
// Spektrafilm C1 film model 5 (2026-12-04): the tables of the reference's experimental branch (dataSet 5).
// With auto exposure the reference meters the filtered film raw (experimental b85bbfb: the camera filter sits before
// auto exposure), so the filter's light loss is metered away and the print is timed on the filtered, auto-exposed mid
// grey (_midgray_autoexposure_scale). This renderer meters the input luminance, so with a filter and auto exposure
// the film response is scaled once by 1 / mean(raw of the filtered 18.4% grey) (print timing included), and the
// metered EV gets the change the filter makes to the reference's raw metering of the image
// (SpektraVulkanRenderer.cpp, cameraFilterMeteringCorrectionEv). Without auto exposure the film simply gets less
// light, as in the reference.
// The camera filter a render uses: none in Process Negative (no camera).
inline int32_t effectiveCameraColorFilter(const RenderParams &params) {
  return params.process == ProcessMode::ProcessNegative ? 0 : params.cameraColorFilter;
}

inline bool cameraColorFilterCompensated(const RenderParams &params) {
  return effectiveCameraColorFilter(params) != 0 && (params.autoExposure || params.cameraColorFilterAutoExposure);
}

inline int32_t profileDataSet(const RenderParams &params) {
  return params.filmModel >= 5 ? 5 : params.filmModel >= 3 ? 3 : 1;
}

inline uint32_t colorAdaptationFlags(const RenderParams &params) {
  if (!params.colorAdaptation) {
    return 0u;
  }
  uint32_t flags = 0u;
  flags |= params.colorAdaptationInputCompression ? kColorAdaptationInputCompression : 0u;
  flags |= params.colorAdaptationCurveSmoothing ? kColorAdaptationCurveSmoothing : 0u;
  flags |= params.colorAdaptationOutputLightnessCompression ? kColorAdaptationOutputLightnessCompression : 0u;
  flags |= params.colorAdaptationOutputChromaCompression ? kColorAdaptationOutputChromaCompression : 0u;
  if (params.filmModel >= 4 && (flags & (kColorAdaptationOutputLightnessCompression | kColorAdaptationOutputChromaCompression)) != 0u) {
    flags |= kColorAdaptationOutputCam16Ucs;
  }
  if (params.filmModel >= 5 && (flags & (kColorAdaptationOutputLightnessCompression | kColorAdaptationOutputChromaCompression)) != 0u) {
    flags |= kColorAdaptationOutputModel5Knees;
  }
  return flags;
}

struct ImageView {
  const void *data = nullptr;
  int32_t x1 = 0;
  int32_t y1 = 0;
  int32_t width = 0;
  int32_t height = 0;
  int32_t rowBytes = 0;
  int32_t components = 4;
  int32_t bytesPerComponent = 4;
  // Nonzero identifies immutable pixels and layout across calls on this renderer.
  uint64_t immutableRevision = 0;
};

struct MutableImageView {
  void *data = nullptr;
  int32_t x1 = 0;
  int32_t y1 = 0;
  int32_t width = 0;
  int32_t height = 0;
  int32_t rowBytes = 0;
  int32_t components = 4;
  int32_t bytesPerComponent = 4;
};

struct RenderWindow {
  int32_t x1 = 0;
  int32_t y1 = 0;
  int32_t x2 = 0;
  int32_t y2 = 0;
};

} // namespace spektrafilm
