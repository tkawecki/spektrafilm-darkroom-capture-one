// Film model 5 (2026-12-04): the reflectance spectral reconstructions (Arctic 2026, Athanor 2026; stocks.json
// "MinFilmModel": 5) exist only in film model 5; the renderer refuses them for models 1-4. The panel never changes the
// film model or the method on its own: it explains what the look needs and leaves both choices to the user.
internal static class SpectralMethodGuard
{
    /// <summary>The message to show, or null when the selected film model offers the method.</summary>
    internal static string? Warning(Stock? method, int filmModel) =>
        method?.MinFilmModel is int needed && filmModel < needed
            ? $"{method.Label} needs film model {needed}; this look uses film model {filmModel} and cannot be rendered with it. "
              + $"Choose Model {needed} under Film model, or another spectral reconstruction."
            : null;
}
