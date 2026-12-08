// The targets: every place NativePanel/*.cs reaches Capture One by name (reflection, string type names, delegate
// targets read by method name, compiler-generated closures). Each check reads one host and returns what it found
// ("OK ..."), or why the target is missing or different ("MISSING ..." / "CHANGED ..."). A target with
// Only = "16" is used only by code that the Capture One 22 build leaves out (it is still reported for 15.4).
using System.Text.Json;

internal static class ReflectionAudit
{
    private sealed record Target(string Id, string Site, string What, Func<HostModel, string> Check, string? Only = null);

    private const string Program = "P1.C1.Program";
    private const string DocumentManager = "P1.C1.Components.Document.Manager.DocumentManager";
    private const string Document = "P1.C1.Core.ModelEntities.ICaptureOneDocument";
    private const string MainForm = "P1.C1.MainForm";
    // Between the parts of one result (member signatures contain "; " themselves).
    private const string Sep = " || ";

    private static readonly Target[] Targets =
    {
        new("program", "StartupHook.FindProgram, ExportHook, HostProfile, HostImageSource, NativeGrain, ViewerPreview",
            "type P1.C1.Program in CaptureOne.dll (found from CaptureOne, ImageCoreScheduler and InspectorToolWpf assemblies)",
            h => TypeIn(h, Program, "CaptureOne") + Sep + TypeIn(h, "P1.C1.Components.IcScheduler.ImageCoreScheduler", "CaptureOne")
                + Sep + TypeIn(h, "P1.C1.Components.InspectorTools.InspectorToolWpf", "CaptureOne")),
        new("document-manager", "StartupHook, ExportHook, HostProfile, HostImageSource, NativeGrain, ViewerPreview",
            "Program.DocumentManager (public static property)",
            h => Property(h, Program, "DocumentManager", isStatic: true, publicOnly: true, type: DocumentManager)),
        new("active-document", "StartupHook, ExportHook, HostProfile, NativeGrain, ViewerPreview (CreateDelegate<Func<ICaptureOneDocument?>>)",
            "DocumentManager.ActiveDocument (public instance, readable, ICaptureOneDocument)",
            h => Property(h, DocumentManager, "ActiveDocument", isStatic: false, publicOnly: true, type: Document, readable: true)),
        new("active-document-path", "StartupHook, ExportHook, HostProfile",
            "DocumentManager.ActiveDocumentPath (public instance string)",
            h => Property(h, DocumentManager, "ActiveDocumentPath", isStatic: false, publicOnly: true, type: "System.String", readable: true)),
        new("main-form", "StartupHook.GetMainForm, HostProfile.SelectionAccess",
            "Program.GetMainForm(ICaptureOneDocument) (public static, returns a Windows Forms Form)",
            h => Method(h, Program, "GetMainForm", isStatic: true, publicOnly: true, new[] { Document }, returns: "System.Windows.Forms.Form")),
        new("palette", "StartupHook.OnTick",
            "MainForm.InspectorPaletteViewModel (public property)",
            h => Property(h, MainForm, "InspectorPaletteViewModel", isStatic: false, publicOnly: true,
                type: "P1.C1.Controls.Inspector.WPF.InspectorPaletteViewModel", readable: true)),
        new("palette-current", "StartupHook.SelectTab (PropertyInfo.SetValue)",
            "InspectorPaletteViewModel.Current (public, with a setter)",
            h => Property(h, "P1.C1.Controls.Inspector.WPF.InspectorPaletteViewModel", "Current", isStatic: false, publicOnly: true,
                type: "P1.C1.ViewModels.Controls.Inspector.IInspectorPaletteTabViewModel", writable: true)),
        new("form-document", "ExportHook constructor",
            "MainForm.Document (instance property, ICaptureOneDocument)",
            h => Property(h, MainForm, "Document", isStatic: false, publicOnly: false, type: Document, readable: true)),
        new("document-commands", "ExportHook constructor",
            "DocumentManager.GetDocumentCommands(ICaptureOneDocument) returns Commands",
            h => Method(h, DocumentManager, "GetDocumentCommands", isStatic: false, publicOnly: false, new[] { Document },
                returns: "P1.C1.Components.CommandsLogic.Commands")),
        new("destination-manager", "ExportHook (CreateDelegate, any visibility), HostImageSource and BatchExportSupport (public GetMethod)",
            "DocumentManager.GetDestinationDocumentManager(ICaptureOneDocument) (public) returns IDestinationDocumentManager",
            h => Method(h, DocumentManager, "GetDestinationDocumentManager", isStatic: false, publicOnly: true, new[] { Document },
                returns: "P1.C1.Core.Interfaces.IDestinationDocumentManager")),
        new("proxy-manager", "HostImageSource.GetProxyManager (optional: null leaves the proxy out)",
            "DocumentManager.GetDocumentProxyManager(ICaptureOneDocument) (public) returns IProxyManager",
            h => Method(h, DocumentManager, "GetDocumentProxyManager", isStatic: false, publicOnly: true, new[] { Document },
                returns: "P1.C1.ViewModels.ProxyProcessing.IProxyManager")),
        new("export-callbacks", "ExportHook.CommandBinding.Callbacks",
            "EditMultipleCommand.OnExecuteMultiple (instance field, EditMultipleCommandEventHandler)",
            h => Field(h, "P1.C1.Components.EditMultipleCommand", "OnExecuteMultiple", "P1.C1.ViewModels.Commands.EditMultipleCommandEventHandler")),
        new("export-handlers", "ExportHook constructor and CommandBinding (handler found by method name and target)",
            "Capture One's handlers of Export and Export with previous settings, and the object they are bound to",
            ExportHandlers),
        new("export-dialog", "ExportHook.GetDialogWindow",
            "the export dialog window kept by ExportDialogFactory (16.9: field m_exportDialogWindow by reflection; 15.4: public field ExportDialogWindow, compiled)",
            ExportDialog),
        new("export-confirm", "ExportHook.ConfirmationBinding",
            "ExportDialogViewModel.ExportCommand: a SimpleCommand whose m_actionToExecute closure holds argExportAction (16.9: Func<Action, Task<bool>>, 15.4: Func<bool>)",
            ExportConfirmation),
        new("tool-lifecycle", "SpektraFilmTool.Create",
            "InspectorToolWpf.LifeCycleEventRegistration (non-public instance, ILifeCycleRegistrationService)",
            h => Property(h, "P1.C1.Components.InspectorTools.InspectorToolWpf", "LifeCycleEventRegistration", isStatic: false, publicOnly: false,
                type: "P1.C1.ViewModels.Notification.ILifeCycleRegistrationService", readable: true, nonPublic: true)),
        new("tool-initialize", "SpektraFilmTool.Create",
            "InspectorToolWpf.Initialize(UserControl, IInspectorToolContentViewModel, InspectorToolHeaderViewModel) (non-public instance)",
            h => Method(h, "P1.C1.Components.InspectorTools.InspectorToolWpf", "Initialize", isStatic: false, publicOnly: false,
                new[] { "System.Windows.Controls.UserControl", "P1.C1.ViewModels.Tools.InspectorTool.IInspectorToolContentViewModel",
                    "P1.C1.ViewModels.Tools.InspectorTool.InspectorToolHeaderViewModel" }, nonPublic: true)),
        new("style", "SpektraFilmTool.HostedTool.CaptureOneStyle, NativeSlider.StyleSource (pack URI)",
            "WPF resource /CaptureOne;component/WPF/Styles/DefaultStyle.xaml (wpf/styles/defaultstyle.baml in CaptureOne.g.resources)",
            h => HostResources.Contains(h.Folder, "CaptureOne", "CaptureOne.g.resources", "wpf/styles/defaultstyle.baml")
                ? "OK wpf/styles/defaultstyle.baml" : "MISSING wpf/styles/defaultstyle.baml"),
        new("image-scheduler", "HostImageSource.SchedulerProperty",
            "Program.ImageCoreScheduler (public static, ImageCoreScheduler)",
            h => Property(h, Program, "ImageCoreScheduler", isStatic: true, publicOnly: true, type: "P1.C1.Components.IcScheduler.ImageCoreScheduler")),
        new("profile-library", "HostImageSource.ColorProfilesProperty",
            "Program.ColorProfileLibrary (public static, ColorProfileLibrary)",
            h => Property(h, Program, "ColorProfileLibrary", isStatic: true, publicOnly: true, type: "P1.C1.Common.ColorProfiles.ColorProfileLibrary")),
        new("grain", "NativeGrain.ReadValues/SetValues (typeof(ICoreVariant).GetProperty)",
            "ICoreVariant.FilmGrainType (enum, 0..5), FilmGrainAmount and FilmGrainGranularity (float), all public read/write",
            Grain),
        new("undo", "NativeGrain.BeginUndoScope",
            "IUndo.UndoManager on the active document; IGroupingUndoManager.UndoGroupingKeepAllScope(string) and EndScope()",
            Undo),
        new("viewer", "ViewerPreview.Show (Get(window, \"Viewer\"), Get(viewer, \"VariantGridView\"))",
            "MainForm.Viewer, then VariantGridView (a WPF FrameworkElement)",
            h => Property(h, MainForm, "Viewer", isStatic: false, publicOnly: false, type: "P1.C1.Tools.Viewer.ViewerToolMainForm", readable: true)
                + Sep + Property(h, "P1.C1.Tools.Viewer.ViewerToolMainForm", "VariantGridView", isStatic: false, publicOnly: false,
                    type: "P1.C1.Tools.Viewer.WPFViewing.VariantGridViewWpf", readable: true)
                + Sep + Derives(h, "P1.C1.Tools.Viewer.WPFViewing.VariantGridViewWpf", "System.Windows.FrameworkElement")),
        new("viewer-item", "ViewerPreview.Show (Field(item, \"Viewer\") as VariantViewWpf)",
            "CompareCapableVariantGridItem.Viewer (instance field, a VariantViewWpf)",
            h => Field(h, "P1.C1.Tools.Viewer.WPFViewing.CompareCapableVariantGridItem", "Viewer", "P1.C1.Tools.Viewer.WPFViewing.VariantGridItemWpf")
                + Sep + Derives(h, "P1.C1.Tools.Viewer.WPFViewing.VariantGridItemWpf", "P1.C1.Tools.Viewer.WPFViewing.VariantViewWpf")),
        new("viewer-list", "ViewerPreview.Show (Field(grid, \"m_viewModel\"), Get(model, \"ViewedVariants\"))",
            "VariantGridViewWpf.m_viewModel, then ViewedVariants (a list of GridViewItemData)",
            h => Field(h, "P1.C1.Tools.Viewer.WPFViewing.VariantGridViewWpf", "m_viewModel", "P1.C1.Tools.Viewer.WPFViewing.VariantGridViewViewModel")
                + Sep + Property(h, "P1.C1.Tools.Viewer.WPFViewing.VariantGridViewViewModel", "ViewedVariants", isStatic: false, publicOnly: false,
                    type: "System.Collections.ObjectModel.ObservableCollection`1<P1.C1.Tools.Viewer.WPFViewing.GridViewItemData>", readable: true)),
        new("viewer-invalidate", "ViewerPreview.Invalidate (Call(view, \"InvalidateImage\"))",
            "InvalidateImage() on VariantViewWpf or a base type (instance, no parameters)",
            h => Inherited(h, "P1.C1.Tools.Viewer.WPFViewing.VariantViewWpf", t => t.Methods.FirstOrDefault(m => m.Name == "InvalidateImage" && !m.IsStatic && m.Parameters.Count == 0)?.ToString())),
        // Recipe export (HostRecipeWriter): left out of the Capture One 22 build; listed to show what 15.4 lacks.
        new("recipe-list", "HostRecipeWriter.RecipesFor", "DeveloperManager.GetDestinationProcessingSettings(document, image, geometry, settings) (static)",
            h => MethodShape(h, "P1.C1.Components.DestinationProcessing.DeveloperManager", "GetDestinationProcessingSettings", isStatic: true,
                new[] { Document, "P1.C1.Core.IImage", "P1.C1.Core.IVariantGeometryTransformer", "P1.C1.ImageCoreWrapper.ICProcessSettings" }), Only: "16"),
        new("recipe-path", "HostRecipeWriter.PlannedPath", "DeveloperManager.GetFullPath (static, 10 parameters)",
            h => MethodShape(h, "P1.C1.Components.DestinationProcessing.DeveloperManager", "GetFullPath", isStatic: true, count: 10), Only: "16"),
        new("recipe-temporary-image", "HostRecipeWriter.Intermediate.Open", "TemporaryImageProvider.CreateTemporaryImage (static, 7 parameters; engine from ProcessingEngineHelper.CurrentVersionEngine)",
            h => MethodShape(h, "P1.C1.Core.ModelEntities.Internals.Collections.TemporaryImageProvider", "CreateTemporaryImage", isStatic: true, count: 7)
                + Sep + (h.Type("P1.C1.Core.ProcessingEngineHelper")?.Fields.FirstOrDefault(f => f.Name == "CurrentVersionEngine")?.ToString() is { } engine
                    ? "OK " + engine : "MISSING P1.C1.Core.ProcessingEngineHelper.CurrentVersionEngine"), Only: "16"),
        new("recipe-image-members", "HostRecipeWriter.Intermediate", "CaptureOneImage.CoreVariants, Handle, ReleaseManagedResources()",
            h => Property(h, "P1.C1.Core.ModelEntities.Internals.CaptureOneImage", "CoreVariants", isStatic: false, publicOnly: false, type: null, readable: true)
                + Sep + Property(h, "P1.C1.Core.ModelEntities.Internals.CaptureOneImage", "Handle", isStatic: false, publicOnly: false, type: null, readable: true)
                + Sep + Inherited(h, "P1.C1.Core.ModelEntities.Internals.CaptureOneImage", t => t.Methods.FirstOrDefault(m => m.Name == "ReleaseManagedResources" && m.Parameters.Count == 0)?.ToString()),
            Only: "16"),
        new("recipe-variant-image", "HostRecipeWriter.VariantImage", "the variant's Image property (CaptureOneVariant)",
            h => Inherited(h, "P1.C1.Core.ModelEntities.Internals.CaptureOneVariant", t => t.Properties.FirstOrDefault(p => p.Name == "Image")?.ToString()), Only: "16"),
        new("recipe-watermark", "HostRecipeWriter.WatermarkText", "VariantProcessSettingsFactory.ResolveWatermarkText(variant, recipe, document) (static)",
            h => MethodShape(h, "P1.C1.Components.VariantProcessSettingsFactory", "ResolveWatermarkText", isStatic: true, count: 3), Only: "16"),
        new("recipe-copy", "HostRecipeWriter.Detached", "DestinationProcessingSettings.m_capabilities and its copy constructor",
            h => (h.Type("P1.C1.Core.DestinationProcessing.DestinationProcessingSettings")?.Fields.FirstOrDefault(f => f.Name == "m_capabilities")?.ToString() is { } field
                ? "OK " + field : "MISSING DestinationProcessingSettings.m_capabilities"), Only: "16"),
        new("recipe-keywords", "HostRecipeWriter.Metadata (optional)", "DeveloperTaskBuilder.GetKeywordLibraryWhiteList(recipe) (static)",
            h => MethodShape(h, "P1.C1.Components.DestinationProcessing.DeveloperTaskBuilder", "GetKeywordLibraryWhiteList", isStatic: true, count: 1), Only: "16"),
        new("recipe-xmp", "HostRecipeWriter.Metadata (compiled)", "ICoreVariant.SerializeVariantInfoAsXmp (the recipe's metadata choices)",
            h => MethodShape(h, "P1.C1.Core.ICoreVariant", "SerializeVariantInfoAsXmp", isStatic: false, count: 7), Only: "16"),
        new("recipe-counter", "HostRecipeWriter.ExportCounter/SetExportCounter", "NamingManager.GetCounterValue(T?) : int and SetCounterValue(int, T?)",
            h => Counter(h), Only: "16"),
        new("recipe-naming", "HostRecipeWriter.PlannedPath, WithSharedTokens", "DocumentManager.GetExportNamingManager/GetOutputRecipeSubFolderNamingManager(document); NamingManager.TokenNameRepresentation, GetDestinationNameWithSubNamingManagerTokensInserted(string)",
            h => MethodShape(h, DocumentManager, "GetExportNamingManager", isStatic: false, count: 1) + Sep
                + MethodShape(h, DocumentManager, "GetOutputRecipeSubFolderNamingManager", isStatic: false, count: 1) + Sep
                + Property(h, "P1.C1.Components.DestinationNaming.NamingManager", "TokenNameRepresentation", isStatic: false, publicOnly: false, type: "System.String", writable: true) + Sep
                + MethodShape(h, "P1.C1.Components.DestinationNaming.NamingManager", "GetDestinationNameWithSubNamingManagerTokensInserted", isStatic: false, count: 1), Only: "16"),
        new("content-credentials", "HostRecipeWriter.RequestsContentCredentials (by interface name; 15.4 build: always false)",
            "IContentCredentialsProcessSettings.IncludeContentCredentials (bool)",
            h => Property(h, "P1.C1.Core.DestinationProcessing.IContentCredentialsProcessSettings", "IncludeContentCredentials", isStatic: false, publicOnly: true, type: "System.Boolean", readable: true), Only: "16"),
        new("denoise", "HostImageSource.EnhancedDenoiseStamp (enum name compared as text; 15.4 build: no stamp)",
            "DenoiseMethod enum has a member named AI",
            h => h.Type("P1.C1.Core.ICoreVariant")?.Properties.FirstOrDefault(p => p.Name == "DenoiseMethod")?.Type is { } name && h.Type(name) is { IsEnum: true } e
                ? (e.EnumValues.ContainsValue("AI") ? $"OK {e.Name}.AI" : $"CHANGED {e.Name} has no AI member") : "MISSING ICoreVariant.DenoiseMethod", Only: "16"),
    };

    public static int Run(IReadOnlyList<HostModel> hosts, string reportPath)
    {
        var rows = new List<object>();
        var problems = 0;
        foreach (var target in Targets)
        {
            var results = new Dictionary<string, string>();
            foreach (var host in hosts)
            {
                string result;
                try { result = target.Check(host); }
                catch (Exception error) { result = "MISSING (" + error.Message + ")"; }
                results[host.Version] = result;
            }
            var verdict = Verdict(target, hosts, results);
            if (verdict.StartsWith("PROBLEM", StringComparison.Ordinal)) problems++;
            rows.Add(new { target.Id, target.Site, target.What, results, verdict, usedBy = target.Only is null ? "all builds" : "16.9 builds only" });
            Console.WriteLine($"{target.Id,-24} {verdict}");
            foreach (var (version, result) in results) Console.WriteLine($"    {version,-12} {result}");
        }
        File.WriteAllText(reportPath, JsonSerializer.Serialize(new
        {
            hosts = hosts.Select(h => new { h.Version, h.Folder }), targets = rows.Count, problems, rows,
        }, new JsonSerializerOptions { WriteIndented = true }));
        Console.WriteLine($"{rows.Count} targets, {problems} problems");
        return problems == 0 ? 0 : 1;
    }

    // A target used by a build must be present (OK) in the hosts that build serves. Capture One 22 code paths read
    // what 15.x has; 16.x paths what 16.x has.
    private static string Verdict(Target target, IReadOnlyList<HostModel> hosts, Dictionary<string, string> results)
    {
        var bad = hosts.Where(h => !results[h.Version].Split(Sep).All(part => part.StartsWith("OK", StringComparison.Ordinal))
            && (target.Only is null || h.Version.StartsWith(target.Only, StringComparison.Ordinal))).Select(h => h.Version).ToList();
        if (bad.Count > 0) return "PROBLEM in " + string.Join(", ", bad);
        var unused = hosts.Where(h => target.Only is not null && !h.Version.StartsWith(target.Only, StringComparison.Ordinal)
            && !results[h.Version].Split(Sep).All(part => part.StartsWith("OK", StringComparison.Ordinal))).Select(h => h.Version).ToList();
        return unused.Count > 0 ? "OK where used (absent or different in " + string.Join(", ", unused) + ": code left out there)" : "OK";
    }

    private static string TypeIn(HostModel h, string name, string assembly) =>
        h.Type(name) is { } type ? (type.Assembly == assembly ? $"OK {name} [{assembly}]" : $"CHANGED {name} is in {type.Assembly}") : $"MISSING {name}";

    private static string Derives(HostModel h, string name, string baseName) =>
        h.Hierarchy(name).Any() ? (IsOrDerives(h, name, baseName) ? $"OK {name} : {baseName}" : $"CHANGED {name} does not derive from {baseName}") : $"MISSING {name}";

    private static bool IsOrDerives(HostModel h, string name, string baseName)
    {
        for (var current = name; current is not null; current = h.Type(HostModel.StripGeneric(current))?.BaseType)
            if (current == baseName) return true;
        // Outside Capture One (WPF, Windows Forms): known framework bases.
        return h.Hierarchy(name).Last().BaseType is { } top && FrameworkBases.TryGetValue(top, out var more) && (top == baseName || more.Contains(baseName));
    }

    private static readonly Dictionary<string, string[]> FrameworkBases = new()
    {
        ["System.Windows.Controls.UserControl"] = new[] { "System.Windows.Controls.ContentControl", "System.Windows.Controls.Control", "System.Windows.FrameworkElement" },
        ["System.Windows.Controls.Control"] = new[] { "System.Windows.FrameworkElement" },
        ["System.Windows.Controls.Grid"] = new[] { "System.Windows.Controls.Panel", "System.Windows.FrameworkElement" },
        ["System.Windows.Controls.Panel"] = new[] { "System.Windows.FrameworkElement" },
        ["System.Windows.Controls.ContentControl"] = new[] { "System.Windows.Controls.Control", "System.Windows.FrameworkElement" },
        ["System.Windows.Forms.Form"] = new[] { "System.Windows.Forms.Form" },
    };

    private static string Inherited(HostModel h, string type, Func<TypeModel, string?> find)
    {
        if (!h.Hierarchy(type).Any()) return $"MISSING type {type}";
        foreach (var level in h.Hierarchy(type))
            if (find(level) is { } found) return $"OK {level.Name}: {found}";
        return $"MISSING on {type} and its base types";
    }

    // A property found on the type or a base type (as Type.GetProperty finds public inherited ones). The expected
    // type, when given, must be the property's type or one of its bases/interfaces.
    private static string Property(HostModel h, string owner, string name, bool isStatic, bool publicOnly, string? type = null,
        bool readable = false, bool writable = false, bool nonPublic = false)
    {
        if (!h.Hierarchy(owner).Any()) return $"MISSING type {owner}";
        foreach (var level in h.Hierarchy(owner))
        {
            var property = level.Properties.FirstOrDefault(p => p.Name == name && p.IndexParameters == 0);
            if (property is null) continue;
            var where = level.Name == owner ? "" : $" (on {level.Name})";
            if (property.IsStatic != isStatic) return $"CHANGED {name} is {(property.IsStatic ? "static" : "instance")}{where}";
            if (publicOnly && !property.IsPublic) return $"CHANGED {name} is not public{where}";
            if (nonPublic && property.IsPublic) return $"CHANGED {name} is public now{where} (looked up as non-public)";
            if (readable && property.Getter is null) return $"CHANGED {name} has no getter{where}";
            if (writable && property.Setter is null) return $"CHANGED {name} has no setter{where}";
            if (type is not null && property.Type != type && !h.IsAssignable(property.Type, type) && !IsOrDerives(h, property.Type, type))
                return $"CHANGED {name}: {property.Type}, expected {type}{where}";
            return $"OK {property}{where}";
        }
        return $"MISSING {owner}.{name}";
    }

    private static string Field(HostModel h, string owner, string name, string type)
    {
        if (h.Type(owner) is not { } declaring) return $"MISSING type {owner}";
        var field = declaring.Fields.FirstOrDefault(f => f.Name == name);
        if (field is null) return $"MISSING {owner}.{name}";
        if (field.IsStatic) return $"CHANGED {name} is static";
        return field.Type == type ? $"OK {field}" : $"CHANGED {name}: {field.Type}, expected {type}";
    }

    private static string Method(HostModel h, string owner, string name, bool isStatic, bool publicOnly, string[] parameters,
        string? returns = null, bool nonPublic = false)
    {
        if (!h.Hierarchy(owner).Any()) return $"MISSING type {owner}";
        foreach (var level in h.Hierarchy(owner))
        {
            var method = level.Methods.FirstOrDefault(m => m.Name == name && m.Parameters.SequenceEqual(parameters));
            if (method is null) continue;
            var where = level.Name == owner ? "" : $" (on {level.Name})";
            if (method.IsStatic != isStatic) return $"CHANGED {name} is {(method.IsStatic ? "static" : "instance")}{where}";
            if (publicOnly && !method.IsPublic) return $"CHANGED {name} is not public{where}";
            if (nonPublic && method.IsPublic) return $"CHANGED {name} is public now{where} (looked up as non-public)";
            if (returns is not null && method.Return != returns && !h.IsAssignable(method.Return, returns) && !IsOrDerives(h, method.Return, returns))
                return $"CHANGED {name} returns {method.Return}, expected {returns}{where}";
            return $"OK {method}{where}";
        }
        var other = h.Hierarchy(owner).SelectMany(t => t.Methods).Where(m => m.Name == name).Select(m => m.ToString()).ToList();
        return other.Count > 0 ? $"CHANGED {name}: only {string.Join(" | ", other)}" : $"MISSING {owner}.{name}";
    }

    // Methods the panel finds by name and parameter count (it then passes arguments by position).
    private static string MethodShape(HostModel h, string owner, string name, bool isStatic, string[]? parameters = null, int? count = null)
    {
        if (h.Type(owner) is not { } declaring) return $"MISSING type {owner}";
        var methods = declaring.Methods.Where(m => m.Name == name && m.IsStatic == isStatic).ToList();
        if (methods.Count == 0) return $"MISSING {owner}.{name}";
        var match = methods.FirstOrDefault(m => parameters is null ? count is null || m.Parameters.Count == count : m.Parameters.SequenceEqual(parameters));
        return match is not null ? $"OK {match}" : $"CHANGED {name}: only {string.Join(" | ", methods)}";
    }

    private static string ExportHandlers(HostModel h)
    {
        // 16.9: CommandHookerFile.OnExportOnExecuteMultiple with m_mainForm; 15.4: MainForm.OnExportOnOnExecuteMultiple.
        const string handler = "P1.C1.ViewModels.Commands.EditMultipleCommandEventHandler";
        var parameters = h.Type(handler)?.Methods.FirstOrDefault(m => m.Name == "Invoke")?.Parameters.ToArray();
        if (parameters is null) return $"MISSING {handler}.Invoke";
        string Wired(string owner, string method, string hook) =>
            IlReader.References(h.Folder, owner, hook).Contains("ldftn " + owner + "::" + method) ? $"OK {owner}.{hook} subscribes {method}" : $"MISSING {owner}.{hook} subscribing {method}";
        if (h.Type("P1.C1.Components.CommandsLogic.CommandHookerFile") is { } hooker)
            return Method(h, hooker.Name, "OnExportOnExecuteMultiple", false, false, parameters) + Sep
                + Method(h, hooker.Name, "OnExportWithPreviousOnExecuteMultiple", false, false, parameters) + Sep
                + Field(h, hooker.Name, "m_mainForm", MainForm) + Sep
                + Wired(hooker.Name, "OnExportOnExecuteMultiple", "HookFileCommands") + Sep
                + Wired(hooker.Name, "OnExportWithPreviousOnExecuteMultiple", "HookFileCommands");
        return "OK (no CommandHookerFile: handlers on MainForm, 15.4 code path) "
            + Method(h, MainForm, "OnExportOnOnExecuteMultiple", false, false, parameters) + Sep
            + Method(h, MainForm, "OnExportWithPreviousOnOnExecuteMultiple", false, false, parameters) + Sep
            + Wired(MainForm, "OnExportOnOnExecuteMultiple", "HookCommands") + Sep
            + Wired(MainForm, "OnExportWithPreviousOnOnExecuteMultiple", "HookCommands");
    }

    private static string ExportDialog(HostModel h)
    {
        const string factory = "P1.C1.Components.ExportDialog.ExportDialogFactory";
        if (h.Type(factory) is not { } type) return $"MISSING {factory}";
        var field = type.Fields.FirstOrDefault(f => f.Name is "m_exportDialogWindow" or "ExportDialogWindow" && !f.IsStatic);
        if (field is null) return "MISSING dialog field";
        if (field.Type != "P1.C1.Components.ExportDialog.ExportDialog") return $"CHANGED {field}";
        var set = IlReader.References(h.Folder, factory, ".ctor").Contains($"stfld {factory}::{field.Name}");
        return set ? $"OK {field} (set by the constructor)" : $"CHANGED {field} not set by the constructor";
    }

    private static string ExportConfirmation(HostModel h)
    {
        const string model = "P1.C1.ViewModels.Tools.Export.ExportDialogViewModel";
        var il = IlReader.References(h.Folder, model, ".ctor").ToList();
        var store = il.FindIndex(line => line == $"stfld {model}::<ExportCommand>k__BackingField");
        if (store < 1) return "MISSING ExportCommand assignment in the constructor";
        if (il[store - 1] != "newobj P1.C1.ViewModels.MVVM.Commands.SimpleCommand::.ctor")
            return $"CHANGED ExportCommand is made by {il[store - 1]}";
        var function = il.Take(store).LastOrDefault(line => line.StartsWith("ldftn ", StringComparison.Ordinal))?["ldftn ".Length..];
        if (function is null) return "MISSING the ExportCommand action";
        var closure = function.Split("::")[0];
        var action = h.Type(closure)?.Fields.FirstOrDefault(f => f.Name == "argExportAction");
        var command = Field(h, "P1.C1.ViewModels.MVVM.Commands.SimpleCommand`1", "m_actionToExecute", "System.Action`1<!0>");
        var simple = h.Type("P1.C1.ViewModels.MVVM.Commands.SimpleCommand")?.BaseType;
        var calls = IlReader.References(h.Folder, closure, function.Split("::")[1]).Contains($"ldfld {closure}::argExportAction");
        if (action is null) return $"MISSING {closure}.argExportAction";
        return $"OK ExportCommand = new SimpleCommand({function}) : {simple}" + Sep + command + Sep + $"OK {closure}: {action}" + Sep
            + (calls ? $"OK {function} calls argExportAction" : $"CHANGED {function} does not read argExportAction");
    }

    private static string Grain(HostModel h)
    {
        const string variant = "P1.C1.Core.ICoreVariant";
        var type = Property(h, variant, "FilmGrainType", false, true, readable: true, writable: true);
        var amount = Property(h, variant, "FilmGrainAmount", false, true, "System.Single", readable: true, writable: true);
        var granularity = Property(h, variant, "FilmGrainGranularity", false, true, "System.Single", readable: true, writable: true);
        var enumName = h.Type(variant)?.Properties.FirstOrDefault(p => p.Name == "FilmGrainType")?.Type;
        var values = enumName is null ? null : h.Type(enumName);
        var range = values is { IsEnum: true }
            ? (values.EnumValues.Keys.SequenceEqual(Enumerable.Range(0, 6).Select(v => (long)v))
                ? "OK " + string.Join(", ", values.EnumValues.Select(v => $"{v.Value}={v.Key}"))
                : "CHANGED " + string.Join(", ", values.EnumValues.Select(v => $"{v.Value}={v.Key}")))
            : "CHANGED FilmGrainType is not an enum";
        return string.Join(Sep, type, amount, granularity, range);
    }

    private static string Undo(HostModel h)
    {
        const string undo = "P1.C1.ModelEntities.UndoInterfaces.IUndo";
        const string grouping = "P1.C1.ModelEntities.UndoInterfaces.IGroupingUndoManager";
        var manager = Property(h, undo, "UndoManager", false, true, readable: true);
        var scope = Method(h, grouping, "UndoGroupingKeepAllScope", false, true, new[] { "System.String" });
        var returnType = h.Type(grouping)?.Methods.FirstOrDefault(m => m.Name == "UndoGroupingKeepAllScope")?.Return;
        var end = returnType is null ? "MISSING scope type" : Method(h, returnType, "EndScope", false, true, Array.Empty<string>());
        // The active document (catalog or session) must be an IUndo, and its undo manager an IGroupingUndoManager.
        var documents = new[] { "P1.C1.Core.ModelEntities.Internals.Document.Catalog", "P1.C1.Core.ModelEntities.Internals.Document.Session" }
            .Select(d => h.Type(d) is null ? $"MISSING {d}" : h.AllInterfaces(d).Contains(undo) ? $"OK {d} is IUndo" : $"CHANGED {d} is not IUndo");
        var undoManager = h.AllInterfaces("P1.C1.Core.UndoManager").Contains(grouping) ? $"OK P1.C1.Core.UndoManager is {grouping}" : $"CHANGED P1.C1.Core.UndoManager is not {grouping}";
        return string.Join(Sep, new[] { manager, scope, end, undoManager }.Concat(documents));
    }

    private static string Counter(HostModel h)
    {
        const string naming = "P1.C1.Components.DestinationNaming.NamingManager";
        if (h.Type(naming) is not { } type) return $"MISSING {naming}";
        var read = type.Methods.FirstOrDefault(m => m.Name == "GetCounterValue" && m.Return == "System.Int32" && m.Parameters.Count == 1 && m.Parameters[0].StartsWith("System.Nullable`1<", StringComparison.Ordinal));
        var write = type.Methods.FirstOrDefault(m => m.Name == "SetCounterValue" && m.Parameters.Count == 2 && m.Parameters[0] == "System.Int32" && m.Parameters[1].StartsWith("System.Nullable`1<", StringComparison.Ordinal));
        return (read is null ? "MISSING GetCounterValue(T?)" : "OK " + read) + Sep + (write is null ? "MISSING SetCounterValue(int, T?)" : "OK " + write);
    }
}
