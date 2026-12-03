using System.Collections.Generic;

/// <summary>
/// Reads a development value of a saved look. A key the look does not store renders with the renderer's own
/// default (the panel sends only stored keys), so the panel shows that value too: otherwise the first edit would
/// save the panel's default and change how the look renders. Only DIR coupler amount differs: the renderer
/// leaves DIR off (0), new looks start at 1. Looks saved before DIR existed, and looks from other Capture One
/// integrations sharing the settings folder (cf. nothing-complex/spektrafilm-for-capture-one 006ad3d), omit it.
/// </summary>
internal static class LookDevelopment
{
    internal const double MissingDirAmount = 0;

    internal static double Value(IReadOnlyDictionary<string, double>? development, string key, double panelDefault) =>
        development is not null && development.TryGetValue(key, out var stored) ? stored : Missing(key, panelDefault);

    internal static double Missing(string key, double panelDefault) =>
        key == "dir_amount" ? MissingDirAmount : panelDefault;
}
