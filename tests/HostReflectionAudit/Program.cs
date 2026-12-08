// Checks, against the managed assemblies of Capture One application folders, every internal member the panel
// reaches by reflection (by name, which the compiler does not check). Reads metadata only; nothing is loaded or run.
//   HostReflectionAudit audit <report.json> <folder> [<folder> ...]   one row per target and folder, with a verdict
//   HostReflectionAudit show <folder> <type name or text> [member]     declared members of matching types
//   HostReflectionAudit find <folder> <member name>                   types declaring a member of that name
//   HostReflectionAudit search <folder> <text>                        members whose name contains the text
//   HostReflectionAudit il <folder> <type> <method>                   fields, methods and strings a method body uses
//   HostReflectionAudit refs <assembly.dll>                           assembly references and target framework
//   HostReflectionAudit framework <assembly.dll> <ref folder>...       framework types and members it uses exist there
if (args.Length >= 3 && args[0] == "show")
{
    var host = new HostModel(args[1]);
    var matches = host.Types.Values.Where(t => t.Name == args[2]).ToList();
    if (matches.Count == 0) matches = host.Types.Values.Where(t => t.Name.Contains(args[2], StringComparison.Ordinal)).Take(40).ToList();
    foreach (var type in matches)
    {
        Console.WriteLine($"{type.Name} [{type.Assembly}] : {type.BaseType} {(type.Interfaces.Count > 0 ? "| " + string.Join(", ", type.Interfaces) : "")}");
        bool Wanted(string name) => args.Length < 4 || name.Contains(args[3], StringComparison.Ordinal);
        foreach (var f in type.Fields.Where(f => Wanted(f.Name))) Console.WriteLine("  field    " + f);
        foreach (var p in type.Properties.Where(p => Wanted(p.Name))) Console.WriteLine("  property " + p);
        foreach (var m in type.Methods.Where(m => Wanted(m.Name))) Console.WriteLine("  method   " + m);
        foreach (var e in type.Events.Where(Wanted)) Console.WriteLine("  event    " + e);
        foreach (var (value, name) in type.EnumValues) Console.WriteLine($"  enum     {name} = {value}");
    }
    return 0;
}
if (args.Length == 3 && args[0] is "find" or "search")
{
    var host = new HostModel(args[1]);
    var exact = args[0] == "find";
    bool Match(string name) => exact ? name == args[2] : name.Contains(args[2], StringComparison.OrdinalIgnoreCase);
    foreach (var type in host.Types.Values)
    {
        var hits = type.Fields.Where(f => Match(f.Name)).Select(f => "field " + f)
            .Concat(type.Properties.Where(p => Match(p.Name)).Select(p => "property " + p))
            .Concat(type.Methods.Where(m => Match(m.Name)).Select(m => "method " + m));
        foreach (var hit in hits) Console.WriteLine($"{type.Name} [{type.Assembly}]: {hit}");
    }
    return 0;
}
if (args.Length >= 3 && args[0] == "framework")
    return FrameworkCheck.Run(args[1], args.Skip(2).ToList());
if (args.Length == 2 && args[0] == "refs")
{
    // The assemblies a built panel refers to, and the framework it was compiled for.
    using var pe = new System.Reflection.PortableExecutable.PEReader(File.OpenRead(args[1]));
    var reader = System.Reflection.Metadata.PEReaderExtensions.GetMetadataReader(pe);
    foreach (var handle in reader.AssemblyReferences)
    {
        var reference = reader.GetAssemblyReference(handle);
        Console.WriteLine($"{reader.GetString(reference.Name)} {reference.Version}");
    }
    foreach (var handle in reader.GetAssemblyDefinition().GetCustomAttributes())
    {
        var attribute = reader.GetCustomAttribute(handle);
        if (attribute.Constructor.Kind != System.Reflection.Metadata.HandleKind.MemberReference) continue;
        var constructor = reader.GetMemberReference((System.Reflection.Metadata.MemberReferenceHandle)attribute.Constructor);
        var type = reader.GetTypeReference((System.Reflection.Metadata.TypeReferenceHandle)constructor.Parent);
        if (reader.GetString(type.Name) != "TargetFrameworkAttribute") continue;
        var value = reader.GetBlobReader(attribute.Value);
        value.ReadUInt16();
        Console.WriteLine("TargetFramework " + value.ReadSerializedString());
    }
    return 0;
}
if (args.Length == 4 && args[0] == "il")
{
    foreach (var line in IlReader.References(args[1], args[2], args[3])) Console.WriteLine(line);
    return 0;
}
if (args.Length >= 3 && args[0] == "audit")
{
    var hosts = args.Skip(2).Select(folder => new HostModel(folder)).ToList();
    return ReflectionAudit.Run(hosts, args[1]);
}
Console.Error.WriteLine("usage: HostReflectionAudit audit <report.json> <folder>... | show <folder> <type> [member] | find <folder> <member>");
return 2;
