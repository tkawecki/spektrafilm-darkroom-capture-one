using System.Globalization;

// Strong DIR couplers make the coupler model fold: more exposure produces more inhibition and less
// effective exposure, so darker tones can print brighter. Measured 2026-11-18 on all 26 films with a
// neutral -10..+4 EV ramp through the renderer (docs/FLX-REVIEW-20261118.md): every setting with an
// effective strength up to 1.5 was monotonic, and every reversing setting was at 1.56 or more.
// The panel warns; it does not change the values or the render.
internal static class DirToneGuard
{
    internal const double Limit = 1.5;
    // Film model 5 (2026-12-04): saturating (Langmuir) DIR couplers with the stronger coupler presets of the reference's
    // experimental branch. Measured on all 71 films with tests/ParityTests/model5_dir_limit.py (inhibitions 1): the
    // guard starts to hold the reference films from amount 1.15 (Portra 800 push 2) to 1.75 (Vision3 500T); a few
    // stocks the experimental presets were not made for (Velvia 100F, community slides and Harman Phoenix 200) are
    // held already at the default amount 1, where the reference's own curves fold.
    internal const double LangmuirLimit = 1.1;

    /// <summary>DIR coupler amount weighted by both inhibitions; equal to the amount at the default 1 / 1.</summary>
    internal static double EffectiveStrength(double amount, double sameLayer, double interlayer) =>
        amount * (0.4 * sameLayer + 0.6 * interlayer);

    /// <summary>The warning to show, or null when tones stay in order.</summary>
    internal static string? Warning(double amount, double sameLayer, double interlayer, bool guardedModel = false,
        bool langmuirModel = false)
    {
        var strength = EffectiveStrength(amount, sameLayer, interlayer);
        if (langmuirModel)
            return strength > LangmuirLimit
                ? string.Format(CultureInfo.InvariantCulture,
                    "Strong DIR couplers (effective strength {0:0.00}, above {1:0.0}). Film model 5 uses saturating couplers with stronger "
                    + "per-film strengths, so tones reach the point where they would start to reverse sooner: from about 1.15 to 1.75 "
                    + "depending on the film (a few slide films and Harman Phoenix 200 already at 1). Film model 5 holds each film there, "
                    + "so beyond it these sliders change little or nothing on that film.",
                    strength, LangmuirLimit)
                : null;
        if (!(strength > Limit))
            return null;
        // Film model 4 (2026-11-24): the renderer holds the strength at each film's limit (dirStrengthGuard).
        if (guardedModel)
            return string.Format(CultureInfo.InvariantCulture,
                "Strong DIR couplers (effective strength {0:0.00}, above {1:0.0}). Film model 4 holds each film at the strength where its tones "
                + "would start to reverse, so beyond that point these sliders change little or nothing on that film.", strength, Limit);
        return string.Format(CultureInfo.InvariantCulture,
            "Strong DIR couplers (effective strength {0:0.00}, above {1:0.0}) can reverse tones: on some films darker areas print brighter, "
            + "most visibly on slide films (Velvia, Provia) and Fujifilm C200 / X-Tra 400 or pushed Portra 800. "
            + "Lower DIR coupler amount or the inhibitions to keep tones in order.", strength, Limit);
    }
}
