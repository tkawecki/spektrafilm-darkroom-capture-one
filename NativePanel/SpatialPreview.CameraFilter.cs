using System.Linq;
using System.Windows;
using System.Windows.Controls;

// Camera (taking) colour filters (2026-12-04, after the experimental branch of the Python spektrafilm reference,
// b85bbfb "camera color filters", Andrea Volpato, GPL-3.0). The renderer option --camera-filter takes these ids; their
// spectral curves are generated into upstream-ofx/src/SpektraCameraFilters.generated.h
// (upstream-ofx/tools/generate_camera_filters.py; sources and licences in upstream-ofx/Resources/data-filters/SOURCE.md).
// Decamired values: mean mired shift of 3200 K and 5500 K blackbodies through the curve; a Wratten equivalent is named
// only when that mean lies within 4 mired of the Wratten value. A look without the key has no filter ("none").
internal sealed partial class SpatialPreview
{
    internal const string CameraFilterKey = "camera-filter";
    internal const string NoCameraFilter = "none";

    // Ordered for the panel: none, warming, cooling, fluorescent, skylight, black-and-white contrast filters.
    private static readonly Choice[] CameraFilterChoices =
    {
        new(NoCameraFilter, "None"),
        new("hoya_w2", "Hoya W2 warming (+2.4 decamired, ≈81B)"),
        new("hoya_w4", "Hoya W4 warming (+4.1 decamired, ≈81D)"),
        new("hoya_w10", "Hoya W10 warming (+9.6 decamired)"),
        new("hoya_w12", "Hoya W12 warming (+11.3 decamired, ≈85)"),
        new("hoya_c2", "Hoya C2 cooling (−2.0 decamired, ≈82A)"),
        new("hoya_c4", "Hoya C4 cooling (−4.2 decamired, ≈82C)"),
        new("hoya_c8", "Hoya C8 cooling (−7.9 decamired, ≈80C)"),
        new("hoya_c12", "Hoya C12 cooling (−9.3 decamired)"),
        new("hoya_82a", "Hoya 82A cooling (−2.0 decamired, measured)"),
        new("hoya_fl_day", "Hoya FL-Day fluorescent correction (magenta)"),
        new("hoya_fl_w", "Hoya FL-W fluorescent correction (strong magenta)"),
        new("hoya_skylight_1b", "Hoya Skylight 1B (+0.9 decamired, measured)"),
        new("hoya_x0", "Hoya X0 yellow-green (B&W contrast)"),
        new("hoya_x1", "Hoya X1 green (B&W contrast)"),
        new("hoya_y2", "Hoya Y2 yellow (B&W contrast)"),
        new("hoya_ya3", "Hoya YA3 deep yellow (B&W contrast)"),
        new("hoya_r1", "Hoya R1 red (B&W contrast)"),
    };

    private const string CameraFilterToolTip =
        "A colour filter in front of the lens. Its spectral transmittance multiplies the light that reaches the film, in "
        + "every film model and spectral reconstruction. With Automatic film exposure the light the filter absorbs is "
        + "metered away, so brightness stays about the same, but its colour stays: warming filters warm and cooling "
        + "filters cool the whole picture. Without automatic exposure the film simply gets less light (in print, the "
        + "print is still timed for the filtered mid grey). B&W contrast filters (yellow, green, red) are made for "
        + "black-and-white film and give a strong colour cast on colour film.\n"
        + "With the reflectance reconstructions (Arctic, Athanor, Mallett 2019 reflectance) and with Mallett 2019 in "
        + "film model 5, each film layer is balanced on its own grey, so neutral greys stay neutral and only colours "
        + "change, as in the Python reference.\n"
        + "Sources: B&W contrast filters from spektrafilm (Andrea Volpato); warming, cooling and fluorescent curves "
        + "digitized from Hoya's catalogue, and the 82A and Skylight 1B spectrophotometer measurements, from "
        + "photobiologyFilters (Pedro J. Aphalo). Decamired values are for 3200–5500 K light; ≈ names the nearest "
        + "Wratten filter only where it matches.";

    /// <summary>The ids the panel offers (none first); CapabilitiesTests renders each one.</summary>
    internal static string[] CameraFilterIds => CameraFilterChoices.Select(choice => choice.Id).ToArray();

    private Expander MakeCameraFilter()
    {
        var section = new StackPanel();
        AddChoice(section, CameraFilterKey, "Filter in front of the lens", CameraFilterChoices);
        choices[CameraFilterKey].ToolTip = CameraFilterToolTip;
        ToolTipService.SetShowDuration(choices[CameraFilterKey], 60000);
        section.Children.Add(new TextBlock
        {
            Text = "Changes the light reaching the film. Automatic film exposure compensates its brightness, not its colour.",
            TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 3, 0, 3),
        });
        return Section("Camera filter", section);
    }
}
