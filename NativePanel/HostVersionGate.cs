using System;
using System.Linq;
using System.Reflection;

/// <summary>
/// The panel binds to internal members of the exact Capture One build it was compiled against (its CaptureOne.dll
/// assembly version is the full build number). On another build those members may be renamed or changed, which
/// fails later and partially instead of cleanly. So the panel stays off on any other build and says why; Capture
/// One itself runs normally. Idea after upstream capture-one-hosts.json (bca8819, Spektrafilm for Capture One,
/// Luka Kauzlaric, GPL-3.0); this fork compares assembly versions instead of keeping a host list.
/// </summary>
internal static class HostVersionGate
{
    internal static Version? CompiledFor { get; } = typeof(HostVersionGate).Assembly.GetReferencedAssemblies()
        .FirstOrDefault(name => name.Name == "CaptureOne")?.Version;

    internal static Version? Running(Assembly? captureOne) => captureOne?.GetName().Version;

    /// <summary>The message to show when the running build differs from the compiled one; null to attach.</summary>
    internal static string? Refusal(Version? compiled, Version? running) =>
        compiled is null || running is null || compiled == running
            ? null
            : $"{StartupHook.ProductName} is made for Capture One {compiled}, and this is Capture One {running}. "
              + "The panel relies on internal parts of one Capture One build, so it stays off on other versions. "
              + "Capture One works normally without it. Use Capture One "
              + $"{compiled} for {StartupHook.ProductName}, or check for an update of the panel.";
}
