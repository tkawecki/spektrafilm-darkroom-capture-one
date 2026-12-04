#pragma once

// Port of resolve_grain_model from The Dyeworks 2.2.3 model/grain.py.
// Celian Le Bolloch / Andrea Volpato, GPL-3.0-or-later. Port modified 2026-11-16.
// See THIRD-PARTY.md. This only calibrates the NEW RMS
// model; it never changes the existing Production/Preview/Synthesis parameters.
#include "SpektraParameters.h"
#include "SpektraProfileCurves.h"
#include "SpektraGrainRmsPresets.generated.h"
#include "SpektraGrainPresetsModel5.generated.h"
#include <cstring>
#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>
#include <vector>

namespace spektrafilm {

// Spektrafilm C1 film model 2 (2026-11-23): fraction of the grain variance seen through the 48 um aperture that
// is left after the final grain blur (Gaussian, sigma in film micrometres). White noise blurred by a Gaussian has the
// autocovariance of a Gaussian with sigma*sqrt(2); the fraction is the mean, over the aperture disc, of the chance
// that such a displacement stays inside the disc (lens area of two discs at that distance). Checked against a blurred
// white-noise simulation and the rendered grain (tests/GrainRmsTests/closed_loop_rms.py).
inline double apertureVarianceAfterBlur(double sigmaUm) {
  constexpr double radius = 24.0;
  constexpr double pi = 3.14159265358979323846;
  if (!(sigmaUm > 1e-6) || !std::isfinite(sigmaUm)) return 1.0;
  const double sd = sigmaUm * std::sqrt(2.0);
  const double dMax = std::min(2.0 * radius, 12.0 * sd);  // lens area is zero beyond 2R; Rayleigh tail beyond 12 sd
  constexpr int steps = 2048;
  double sum = 0.0;
  for (int i = 0; i <= steps; ++i) {
    const double d = dMax * i / steps;
    const double pdf = d / (sd * sd) * std::exp(-d * d / (2.0 * sd * sd));
    const double lens = 2.0 * radius * radius * std::acos(std::min(d / (2.0 * radius), 1.0))
      - 0.5 * d * std::sqrt(std::max(4.0 * radius * radius - d * d, 0.0));
    sum += (i == 0 || i == steps ? 0.5 : 1.0) * pdf * lens;
  }
  return std::clamp(sum * (dMax / steps) / (pi * radius * radius), 1e-6, 1.0);
}

// Inputs are the same effective net-density curves uploaded to the renderer,
// including any explicit aging transform. Output is the per-channel particle
// area in square micrometres (Production area=1, channel scales=these values).
// finalBlurSigmaUm (film model 2 only, 0 = none): the final grain blur the renderer applies; the areas are raised so
// that the RMS of the blurred grain, not of the grain before the blur, meets the target.
inline std::array<double, 3> resolveGrainRms(const RenderParams &p, const ProfileCurveSet &curves,
                                             double finalBlurSigmaUm = 0.0) {
  if (!curves.densityCurves || curves.exposureCount == 0)
    throw std::invalid_argument("RMS grain requires sampled density curves");
  const auto targets = p.grainRmsUseStock ? stockGrainRms(curves.stock)
    : std::array<double, 3>{p.grainRmsR, p.grainRmsG, p.grainRmsB};
  const double mins[] = {p.grainDensityMinR, p.grainDensityMinG, p.grainDensityMinB};
  const double uniformity[] = {p.grainUniformityR, p.grainUniformityG, p.grainUniformityB};
  const double layerScale[] = {p.grainParticleScaleLayer0, p.grainParticleScaleLayer1, p.grainParticleScaleLayer2};
  constexpr double apertureArea = 3.14159265358979323846 * 24.0 * 24.0;
  const bool useLayers = p.grainSublayersEnabled && curves.densityCurveLayers;
  std::array<double, 3> areas{};
  for (unsigned ch = 0; ch < 3; ++ch) {
    std::vector<unsigned> order;
    for (unsigned i = 0; i < curves.exposureCount; ++i)
      if (std::isfinite(curves.densityCurves[i * 3 + ch])) order.push_back(i);
    if (order.empty()) throw std::invalid_argument("RMS grain requires finite density curves");
    std::stable_sort(order.begin(), order.end(), [&](unsigned a, unsigned b) {
      return curves.densityCurves[a * 3 + ch] < curves.densityCurves[b * 3 + ch];
    });
    double denom = 0.0;
    if (useLayers) {
      double maxima[3] = {};
      for (unsigned layer = 0; layer < 3; ++layer) {
        maxima[layer] = -INFINITY;
        for (unsigned i = 0; i < curves.exposureCount; ++i) {
          const double value = curves.densityCurveLayers[i * 9 + layer * 3 + ch];
          if (!std::isnan(value)) maxima[layer] = std::max(maxima[layer], value);
        }
      }
      const double totalMax = std::max(maxima[0] + maxima[1] + maxima[2], 1e-9);
      for (unsigned layer = 0; layer < 3; ++layer) {
        const double fraction = maxima[layer] / totalMax;
        const double layerMin = fraction * mins[ch];
        const double adjustedMax = maxima[layer] + layerMin;
        if (!(adjustedMax > 0) || !std::isfinite(adjustedMax))
          throw std::invalid_argument("RMS grain requires positive finite layer maxima");
        const auto layerAt = [&](unsigned i) { return double(curves.densityCurveLayers[i * 9 + layer * 3 + ch]); };
        // np.interp(1, sorted total, corresponding layer), including endpoints
        // and the last sample of a duplicate total-density value.
        const auto upper = std::upper_bound(order.begin(), order.end(), 1.0,
          [&](double value, unsigned i) { return value < curves.densityCurves[i * 3 + ch]; });
        double layerDensity;
        if (upper == order.begin()) layerDensity = layerAt(order.front());
        else if (upper == order.end()) layerDensity = layerAt(order.back());
        else {
          const unsigned hi = *upper, lo = *(upper - 1);
          const double x0 = curves.densityCurves[lo * 3 + ch], x1 = curves.densityCurves[hi * 3 + ch];
          layerDensity = layerAt(lo) + (1.0 - x0) * (layerAt(hi) - layerAt(lo)) / (x1 - x0);
        }
        const double probability = std::clamp((layerDensity + layerMin) / adjustedMax, 1e-6, 1.0 - 1e-6);
        denom += adjustedMax * adjustedMax * layerScale[layer] * probability
          * (1.0 - probability * uniformity[ch]) / std::max(fraction, 1e-9);
      }
    } else {
      const double maximum = curves.densityCurves[order.back() * 3 + ch] + mins[ch];
      if (!(maximum > 0)) throw std::invalid_argument("RMS grain requires positive density maxima");
      const double probability = std::clamp((1.0 + mins[ch]) / maximum, 1e-6, 1.0 - 1e-6);
      denom = maximum * maximum * probability * (1.0 - probability * uniformity[ch]);
    }
    const double target = std::max(targets[ch], 0.1) / 1000.0 * std::max(double(p.grainRmsStrength), 1e-3);
    areas[ch] = target * target * apertureArea / std::max(denom, 1e-12) / apertureVarianceAfterBlur(finalBlurSigmaUm);
    if (!std::isfinite(areas[ch])) throw std::invalid_argument("RMS grain calibration is not finite");
  }
  return areas;
}
// Spektrafilm C1 film model 5 (2026-12-04): the grain of the reference's experimental branch (28bf883; model/grain.py,
// runtime/params_builder.py; commits 437c8e6, a9299ce, ffbee22, b3e65de; GPLv3 code, CC BY-SA presets, Andrea
// Volpato). The RMS calibration sizes the coarsest sub-layer from the PEAK over the curve of the per-pixel variance
// S(x) = sum_sl (scale_sl / frac_sl) D_sl(x) (Dmax_sl - u D_sl(x)) (absolute sub-layer densities, floor included),
// a1 = sigma^2 A48 / max_x S(x) (_coarsest_area_from_curves), instead of evaluating it at net density 1.0. With
// "Use stock RMS granularity" the stock's preset sets the RMS, the uniformity, the density floor and the sub-layer
// particle scales (coarsest 1), as _apply_grain_preset does.
constexpr double kModel5GrainUsmSigmaToBlur = 0.7 / 0.8;  // mult_usm_sigma 0.7 px tuned with grain blur 0.8 px
constexpr double kModel5GrainUsmAmount = 1.5;              // mult_usm_amount

struct GrainSettingsModel5 {
  std::array<double, 3> rms{};
  std::array<double, 3> uniformity{};
  std::array<double, 3> densityMin{};
  std::array<double, 3> layerScale{};
};

inline GrainSettingsModel5 grainSettingsModel5(const RenderParams &p, const ProfileCurveSet &curves) {
  if (p.grainRmsUseStock) {
    const bool positive = curves.type && std::strcmp(curves.type, "positive") == 0;
    const GrainPresetModel5 preset = stockGrainPresetModel5(curves.stock, positive);
    return {preset.rms, preset.uniformity, preset.densityMin, preset.layerScale};
  }
  return {{p.grainRmsR, p.grainRmsG, p.grainRmsB},
          {p.grainUniformityR, p.grainUniformityG, p.grainUniformityB},
          {p.grainDensityMinR, p.grainDensityMinG, p.grainDensityMinB},
          {p.grainParticleScaleLayer0, p.grainParticleScaleLayer1, p.grainParticleScaleLayer2}};
}

// Fraction of the grain variance through the 48 um aperture left after the final Gaussian blur (sigma b) and the
// multiplicative unsharp mask (sigma u, amount a), linearised: the white grain noise passes h = (1 + a) g_b - a g_c
// with c = sqrt(b^2 + u^2); its autocorrelation is a sum of three Gaussians, each weighted like
// apertureVarianceAfterBlur (whose argument s means an autocorrelation of width s sqrt(2)).
inline double apertureVarianceAfterBlurAndSharpen(double blurUm, double usmUm, double amount) {
  if (!(usmUm > 1e-6) || !(amount > 0.0)) return apertureVarianceAfterBlur(blurUm);
  const double c = std::sqrt(blurUm * blurUm + usmUm * usmUm);
  const double c1 = 1.0 + amount;
  const double c2 = -amount;
  const double value = c1 * c1 * apertureVarianceAfterBlur(blurUm)
    + 2.0 * c1 * c2 * apertureVarianceAfterBlur(std::sqrt(0.5 * (blurUm * blurUm + c * c)))
    + c2 * c2 * apertureVarianceAfterBlur(c);
  return std::max(value, 1e-6);
}

inline std::array<double, 3> resolveGrainRmsModel5(const RenderParams &p, const ProfileCurveSet &curves,
                                                   const GrainSettingsModel5 &settings, double finalBlurSigmaUm,
                                                   double usmSigmaUm, double usmAmount) {
  if (!curves.densityCurves || curves.exposureCount == 0)
    throw std::invalid_argument("RMS grain requires sampled density curves");
  constexpr double apertureArea = 3.14159265358979323846 * 24.0 * 24.0;
  const bool useLayers = p.grainSublayersEnabled && curves.densityCurveLayers;
  const unsigned layers = useLayers ? 3u : 1u;
  const double strength = std::max(double(p.grainRmsStrength), 1e-3);
  const double variance = apertureVarianceAfterBlurAndSharpen(finalBlurSigmaUm, usmSigmaUm, usmAmount);
  std::array<double, 3> areas{};
  for (unsigned ch = 0; ch < 3; ++ch) {
    const auto layerValue = [&](unsigned i, unsigned layer) {
      const double value = useLayers ? double(curves.densityCurveLayers[i * 9 + layer * 3 + ch])
                                     : double(curves.densityCurves[i * 3 + ch]);
      return std::isnan(value) ? 0.0 : value;  // np.nan_to_num
    };
    double maxima[3] = {0.0, 0.0, 0.0};
    for (unsigned layer = 0; layer < layers; ++layer) {
      maxima[layer] = -INFINITY;
      for (unsigned i = 0; i < curves.exposureCount; ++i) {
        const double value = useLayers ? double(curves.densityCurveLayers[i * 9 + layer * 3 + ch])
                                       : double(curves.densityCurves[i * 3 + ch]);
        if (!std::isnan(value)) maxima[layer] = std::max(maxima[layer], value);
      }
    }
    const double total = std::max(maxima[0] + (layers > 1 ? maxima[1] + maxima[2] : 0.0), 1e-9);
    double peak = 0.0;
    for (unsigned i = 0; i < curves.exposureCount; ++i) {
      double sum = 0.0;
      for (unsigned layer = 0; layer < layers; ++layer) {
        const double fraction = maxima[layer] / total;
        const double layerMin = fraction * settings.densityMin[ch];
        const double layerMax = maxima[layer] + layerMin;
        const double density = layerValue(i, layer) + layerMin;
        const double scale = useLayers ? settings.layerScale[layer] : 1.0;
        sum += scale / std::max(fraction, 1e-9) * density * (layerMax - settings.uniformity[ch] * density);
      }
      peak = std::max(peak, sum);
    }
    const double target = std::max(settings.rms[ch], 0.1) / 1000.0 * strength;
    areas[ch] = target * target * apertureArea / std::max(peak, 1e-9) / variance;
    if (!std::isfinite(areas[ch])) throw std::invalid_argument("RMS grain calibration is not finite");
  }
  return areas;
}
} // namespace spektrafilm
