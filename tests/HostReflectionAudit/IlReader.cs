// Lists what a method body refers to (fields, methods, types, strings), for checking how Capture One wires a member
// the panel relies on. Metadata only; nothing is loaded or run.
using System.Reflection.Emit;
using System.Reflection.Metadata;
using System.Reflection.Metadata.Ecma335;
using System.Reflection.PortableExecutable;

internal static class IlReader
{
    private static readonly Dictionary<short, OpCode> Codes = typeof(OpCodes).GetFields()
        .Select(f => (OpCode)f.GetValue(null)!).ToDictionary(c => c.Value);

    /// <summary>"opcode target" lines for every method of <paramref name="typeName"/> named <paramref name="methodName"/>.</summary>
    public static IEnumerable<string> References(string folder, string typeName, string methodName)
    {
        var files = Directory.GetFiles(folder, "P1.*.dll").Prepend(Path.Combine(folder, "CaptureOne.dll"));
        foreach (var file in files)
        {
            using var pe = new PEReader(File.OpenRead(file));
            if (!pe.HasMetadata) continue;
            var reader = pe.GetMetadataReader();
            var names = new SignatureNames(reader);
            foreach (var typeHandle in reader.TypeDefinitions)
            {
                if (SignatureNames.DefinitionName(reader, typeHandle) != typeName) continue;
                foreach (var methodHandle in reader.GetTypeDefinition(typeHandle).GetMethods())
                {
                    var method = reader.GetMethodDefinition(methodHandle);
                    if (reader.GetString(method.Name) != methodName || method.RelativeVirtualAddress == 0) continue;
                    yield return $"-- {typeName}::{methodName} ({Path.GetFileName(file)})";
                    var il = pe.GetMethodBody(method.RelativeVirtualAddress).GetILBytes()!;
                    foreach (var line in Walk(reader, names, il)) yield return line;
                }
            }
        }
    }

    private static IEnumerable<string> Walk(MetadataReader reader, SignatureNames names, byte[] il)
    {
        var offset = 0;
        while (offset < il.Length)
        {
            short value = il[offset] == 0xFE && offset + 1 < il.Length ? (short)(0xFE00 | il[offset + 1]) : il[offset];
            offset += value > 0xFF || value < 0 ? 2 : 1;
            if (!Codes.TryGetValue(value, out var code)) yield break;
            var size = code.OperandType switch
            {
                OperandType.InlineNone => 0,
                OperandType.ShortInlineBrTarget or OperandType.ShortInlineI or OperandType.ShortInlineVar => 1,
                OperandType.InlineVar => 2,
                OperandType.InlineI8 or OperandType.InlineR => 8,
                OperandType.InlineSwitch => 4 + 4 * BitConverter.ToInt32(il, offset),
                _ => 4,
            };
            if (code.OperandType is OperandType.InlineField or OperandType.InlineMethod or OperandType.InlineTok or OperandType.InlineType)
                yield return $"{code.Name} {Describe(reader, names, MetadataTokens.EntityHandle(BitConverter.ToInt32(il, offset)))}";
            else if (code.OperandType == OperandType.InlineString)
                yield return $"{code.Name} \"{reader.GetUserString(MetadataTokens.UserStringHandle(BitConverter.ToInt32(il, offset) & 0xFFFFFF))}\"";
            offset += size;
        }
    }

    private static string Describe(MetadataReader reader, SignatureNames names, EntityHandle handle)
    {
        try
        {
            switch (handle.Kind)
            {
                case HandleKind.FieldDefinition:
                    var field = reader.GetFieldDefinition((FieldDefinitionHandle)handle);
                    return $"{SignatureNames.DefinitionName(reader, field.GetDeclaringType())}::{reader.GetString(field.Name)}";
                case HandleKind.MethodDefinition:
                    var method = reader.GetMethodDefinition((MethodDefinitionHandle)handle);
                    return $"{SignatureNames.DefinitionName(reader, method.GetDeclaringType())}::{reader.GetString(method.Name)}";
                case HandleKind.MemberReference:
                    var member = reader.GetMemberReference((MemberReferenceHandle)handle);
                    return $"{names.Name(member.Parent)}::{reader.GetString(member.Name)}";
                case HandleKind.MethodSpecification:
                    return Describe(reader, names, reader.GetMethodSpecification((MethodSpecificationHandle)handle).Method);
                default:
                    return names.Name(handle);
            }
        }
        catch (BadImageFormatException) { return "?"; }
    }
}
