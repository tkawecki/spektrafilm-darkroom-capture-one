// Checks that a built panel asks of the .NET framework only what a given set of reference assemblies (for example
// the .NET 6 and Windows Desktop 6 reference packs) declares: every type it refers to by framework assembly, and
// every member of such a type it calls or reads. Metadata only; the panel is not loaded.
using System.Reflection.Metadata;
using System.Reflection.PortableExecutable;

internal static class FrameworkCheck
{
    public static int Run(string panel, IReadOnlyList<string> referenceFolders)
    {
        var framework = new HostModel("reference packs", referenceFolders.SelectMany(folder => Directory.GetFiles(folder, "*.dll")));
        using var pe = new PEReader(File.OpenRead(panel));
        var reader = pe.GetMetadataReader();
        var names = new SignatureNames(reader);
        var frameworkAssemblies = reader.AssemblyReferences.Select(h => reader.GetString(reader.GetAssemblyReference(h).Name))
            .Where(name => framework.AssemblyVersions.ContainsKey(name)).ToHashSet(StringComparer.OrdinalIgnoreCase);
        var missing = new SortedSet<string>(StringComparer.Ordinal);
        int types = 0, members = 0;
        foreach (var handle in reader.TypeReferences)
        {
            if (!FromFramework(reader, handle, frameworkAssemblies)) continue;
            types++;
            var name = names.Name(handle);
            if (framework.Type(name) is null) missing.Add("type " + name);
        }
        foreach (var handle in reader.MemberReferences)
        {
            var member = reader.GetMemberReference(handle);
            var parent = member.Parent;
            if (parent.Kind == HandleKind.TypeSpecification)
            {
                var generic = names.Name(parent);
                var open = HostModel.StripGeneric(generic);
                if (framework.Type(open) is null) continue; // an instantiation of a panel or Capture One type
                members++;
                if (!Declares(framework, open, reader.GetString(member.Name))) missing.Add($"member {open}::{reader.GetString(member.Name)}");
                continue;
            }
            if (parent.Kind != HandleKind.TypeReference || !FromFramework(reader, (TypeReferenceHandle)parent, frameworkAssemblies)) continue;
            members++;
            var type = names.Name(parent);
            if (!Declares(framework, type, reader.GetString(member.Name))) missing.Add($"member {type}::{reader.GetString(member.Name)}");
        }
        Console.WriteLine($"{panel}: {types} framework type references and {members} member references checked against "
            + $"{framework.AssemblyVersions.Count} reference assemblies; {missing.Count} not declared there.");
        foreach (var item in missing) Console.WriteLine("  " + item);
        return missing.Count == 0 ? 0 : 1;
    }

    private static bool FromFramework(MetadataReader reader, TypeReferenceHandle handle, HashSet<string> frameworkAssemblies)
    {
        var scope = reader.GetTypeReference(handle).ResolutionScope;
        while (scope.Kind == HandleKind.TypeReference) scope = reader.GetTypeReference((TypeReferenceHandle)scope).ResolutionScope;
        return scope.Kind == HandleKind.AssemblyReference
            && frameworkAssemblies.Contains(reader.GetString(reader.GetAssemblyReference((AssemblyReferenceHandle)scope).Name));
    }

    // Declared on the type or a base type; constructors and accessors included. Interfaces count for interface types.
    private static bool Declares(HostModel framework, string type, string member)
    {
        foreach (var level in framework.Hierarchy(type))
            if (level.Methods.Any(m => m.Name == member) || level.Fields.Any(f => f.Name == member)) return true;
        return framework.Type(type) is { IsInterface: true } && framework.AllInterfaces(type)
            .Any(i => framework.Type(HostModel.StripGeneric(i))?.Methods.Any(m => m.Name == member) == true);
    }
}
