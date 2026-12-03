// Compares the managed API of two Capture One builds (no Capture One window is opened):
//   HostApiDiff <old application folder> <new application folder> <reflected-names.json> <report.json>
// Loads CaptureOne.dll and P1.*.dll of each folder into its own load context, lists every type and declared member
// (public and non-public) and reports what the new build removed or changed. Members whose name the panel reads by
// reflection (reflected-names.json, collected from NativePanel/*.cs) are reported separately: the compiler does not
// check those, so a removal there fails only at run time.
using System.IO;
using System.Reflection;
using System.Runtime.Loader;
using System.Text.Json;

if (args.Length != 4) { Console.Error.WriteLine("usage: HostApiDiff <old> <new> <reflected-names.json> <report.json>"); return 2; }
const BindingFlags All = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly;

static string Name(Type? type) => type is null ? "?" : type.IsGenericParameter ? type.Name : (type.FullName ?? type.Name);

static (Dictionary<string, HashSet<string>> Types, string Version) Surface(string folder)
{
    var context = new AssemblyLoadContext("host-" + Path.GetFileName(folder.TrimEnd('\\', '/')), isCollectible: true);
    context.Resolving += (ctx, name) =>
    {
        var path = Path.Combine(folder, name.Name + ".dll");
        return File.Exists(path) ? ctx.LoadFromAssemblyPath(path) : null;
    };
    var result = new Dictionary<string, HashSet<string>>();
    var main = context.LoadFromAssemblyPath(Path.Combine(folder, "CaptureOne.dll"));
    var files = Directory.GetFiles(folder, "P1.*.dll").Append(Path.Combine(folder, "CaptureOne.dll"));
    foreach (var file in files)
    {
        Assembly assembly;
        try { assembly = context.LoadFromAssemblyPath(file); } catch { continue; }
        Type[] types;
        try { types = assembly.GetTypes(); } catch (ReflectionTypeLoadException error) { types = error.Types.OfType<Type>().ToArray(); }
        foreach (var type in types)
        {
            var members = new HashSet<string>();
            MemberInfo[] declared;
            try { declared = type.GetMembers(All); } catch { continue; }
            foreach (var member in declared)
            {
                try
                {
                    members.Add(member switch
                    {
                        MethodBase method => $"{method.MemberType} {method.Name}({string.Join(", ", method.GetParameters().Select(p => Name(p.ParameterType)))})",
                        PropertyInfo property => $"Property {property.Name}: {Name(property.PropertyType)}",
                        FieldInfo field => $"Field {field.Name}: {Name(field.FieldType)}",
                        EventInfo e => $"Event {e.Name}: {Name(e.EventHandlerType)}",
                        _ => $"{member.MemberType} {member.Name}",
                    });
                }
                catch (Exception error) { members.Add($"{member.MemberType} {member.Name} (unresolved: {error.GetType().Name})"); }
            }
            result[Name(type)] = members;
        }
    }
    return (result, main.GetName().Version?.ToString() ?? "?");
}

static string MemberName(string signature)
{
    var text = signature[(signature.IndexOf(' ') + 1)..];
    var end = text.IndexOfAny(new[] { '(', ':', ' ' });
    return end < 0 ? text : text[..end];
}

var (before, oldVersion) = Surface(args[0]);
var (after, newVersion) = Surface(args[1]);
var reflected = JsonDocument.Parse(File.ReadAllText(args[2])).RootElement;
var reflectedMembers = reflected.GetProperty("members").EnumerateArray().Select(x => x.GetString()!).ToHashSet();
var reflectedTypes = reflected.GetProperty("types").EnumerateArray().Select(x => x.GetString()!).ToArray();

var removedTypes = before.Keys.Except(after.Keys).OrderBy(x => x).ToArray();
var changed = new List<object>();
var reflectedHits = new List<object>();
foreach (var (type, members) in before)
{
    if (!after.TryGetValue(type, out var now)) continue;
    var gone = members.Except(now).OrderBy(x => x).ToArray();
    if (gone.Length == 0) continue;
    var added = now.Except(members).OrderBy(x => x).ToArray();
    changed.Add(new { type, removedOrChanged = gone, added });
    foreach (var signature in gone)
    {
        var name = MemberName(signature);
        if (reflectedMembers.Contains(name))
            reflectedHits.Add(new { type, member = signature, stillDeclaredByName = now.Any(m => MemberName(m) == name), newForms = now.Where(m => MemberName(m) == name).ToArray() });
    }
}
var missingReflectedTypes = reflectedTypes.Where(t => before.ContainsKey(t) && !after.ContainsKey(t)).ToArray();
var report = new
{
    oldVersion, newVersion, oldTypes = before.Count, newTypes = after.Count,
    removedTypes = removedTypes.Length, typesWithRemovedOrChangedMembers = changed.Count,
    missingReflectedTypes, reflectedMembersRemovedOrChanged = reflectedHits,
    removedTypeNames = removedTypes, changed,
};
File.WriteAllText(args[3], JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine($"{oldVersion} -> {newVersion}: {before.Count} -> {after.Count} types, {removedTypes.Length} removed, "
    + $"{changed.Count} with removed or changed members; reflected by the panel: {missingReflectedTypes.Length} types missing, "
    + $"{reflectedHits.Count} members removed or changed");
return 0;
