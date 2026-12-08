// The managed surface of one Capture One application folder, read from metadata only (System.Reflection.Metadata):
// nothing of Capture One is loaded or run, so mixed-mode assemblies (C++/CLI) are read as well as the others.
using System.Collections.Immutable;
using System.Reflection;
using System.Reflection.Metadata;
using System.Reflection.PortableExecutable;

internal sealed record MethodModel(string Name, bool IsStatic, bool IsPublic, string Return, IReadOnlyList<string> Parameters)
{
    public IReadOnlyList<string> ParameterNames { get; init; } = Array.Empty<string>();
    public override string ToString() =>
        $"{(IsPublic ? "public" : "non-public")}{(IsStatic ? " static" : "")} {Return} {Name}({string.Join(", ", Parameters.Select((p, i) => i < ParameterNames.Count && ParameterNames[i].Length > 0 ? p + " " + ParameterNames[i] : p))})";
}

internal sealed record PropertyModel(string Name, string Type, MethodModel? Getter, MethodModel? Setter, int IndexParameters)
{
    public bool IsStatic => (Getter ?? Setter)?.IsStatic ?? false;
    public bool IsPublic => Getter?.IsPublic == true || Setter?.IsPublic == true;
    public override string ToString() =>
        $"{(IsPublic ? "public" : "non-public")}{(IsStatic ? " static" : "")} {Type} {Name} {{{(Getter is null ? "" : Getter.IsPublic ? " get;" : " non-public get;")}{(Setter is null ? "" : Setter.IsPublic ? " set;" : " non-public set;")} }}";
}

internal sealed record FieldModel(string Name, string Type, bool IsStatic, bool IsPublic)
{
    public override string ToString() => $"{(IsPublic ? "public" : "non-public")}{(IsStatic ? " static" : "")} {Type} {Name}";
}

internal sealed class TypeModel
{
    public required string Name { get; init; }
    public required string Assembly { get; init; }
    public string? BaseType { get; set; }
    public bool IsInterface { get; init; }
    public bool IsEnum { get; init; }
    public List<string> Interfaces { get; } = new();
    public List<FieldModel> Fields { get; } = new();
    public List<PropertyModel> Properties { get; } = new();
    public List<MethodModel> Methods { get; } = new();
    public List<string> Events { get; } = new();
    // Enum members with their values.
    public SortedDictionary<long, string> EnumValues { get; } = new();
}

internal sealed class HostModel
{
    public string Folder { get; }
    public string Version { get; }
    public Dictionary<string, TypeModel> Types { get; } = new(StringComparer.Ordinal);
    public Dictionary<string, string> AssemblyVersions { get; } = new(StringComparer.OrdinalIgnoreCase);

    public HostModel(string folder)
        : this(folder, Directory.GetFiles(folder, "P1.*.dll").Prepend(Path.Combine(folder, "CaptureOne.dll")))
    {
    }

    /// <summary>The types of the given assembly files (for example a reference pack).</summary>
    public HostModel(string label, IEnumerable<string> files)
    {
        Folder = label;
        foreach (var file in files)
        {
            using var stream = File.OpenRead(file);
            using var pe = new PEReader(stream);
            if (!pe.HasMetadata) continue;
            var reader = pe.GetMetadataReader();
            if (!reader.IsAssembly) continue;
            var assembly = reader.GetAssemblyDefinition();
            var name = reader.GetString(assembly.Name);
            AssemblyVersions[name] = assembly.Version.ToString();
            Read(reader, name);
        }
        Version = AssemblyVersions.TryGetValue("CaptureOne", out var version) ? version : "?";
    }

    private void Read(MetadataReader reader, string assembly)
    {
        var names = new SignatureNames(reader);
        foreach (var handle in reader.TypeDefinitions)
        {
            var definition = reader.GetTypeDefinition(handle);
            var name = SignatureNames.DefinitionName(reader, handle);
            var baseType = definition.BaseType.IsNil ? null : names.Name(definition.BaseType);
            var type = new TypeModel
            {
                Name = name, Assembly = assembly, BaseType = baseType,
                IsInterface = (definition.Attributes & TypeAttributes.Interface) != 0,
                IsEnum = baseType == "System.Enum",
            };
            foreach (var implementation in definition.GetInterfaceImplementations())
                type.Interfaces.Add(names.Name(reader.GetInterfaceImplementation(implementation).Interface));
            var methods = new Dictionary<MethodDefinitionHandle, MethodModel>();
            foreach (var methodHandle in definition.GetMethods())
            {
                var method = reader.GetMethodDefinition(methodHandle);
                MethodModel model;
                try
                {
                    var signature = method.DecodeSignature(names, null);
                    model = new MethodModel(reader.GetString(method.Name), (method.Attributes & MethodAttributes.Static) != 0,
                        (method.Attributes & MethodAttributes.MemberAccessMask) == MethodAttributes.Public,
                        signature.ReturnType, signature.ParameterTypes)
                    {
                        ParameterNames = ParameterNames(reader, method, signature.ParameterTypes.Length),
                    };
                }
                catch (BadImageFormatException) { continue; }
                methods[methodHandle] = model;
                type.Methods.Add(model);
            }
            foreach (var fieldHandle in definition.GetFields())
            {
                var field = reader.GetFieldDefinition(fieldHandle);
                var fieldName = reader.GetString(field.Name);
                var fieldType = field.DecodeSignature(names, null);
                type.Fields.Add(new FieldModel(fieldName, fieldType, (field.Attributes & FieldAttributes.Static) != 0,
                    (field.Attributes & FieldAttributes.FieldAccessMask) == FieldAttributes.Public));
                if (type.IsEnum && (field.Attributes & FieldAttributes.Literal) != 0 && !field.GetDefaultValue().IsNil)
                    type.EnumValues[EnumValue(reader, field.GetDefaultValue())] = fieldName;
            }
            foreach (var propertyHandle in definition.GetProperties())
            {
                var property = reader.GetPropertyDefinition(propertyHandle);
                var signature = property.DecodeSignature(names, null);
                var accessors = property.GetAccessors();
                type.Properties.Add(new PropertyModel(reader.GetString(property.Name), signature.ReturnType,
                    accessors.Getter.IsNil ? null : methods.GetValueOrDefault(accessors.Getter),
                    accessors.Setter.IsNil ? null : methods.GetValueOrDefault(accessors.Setter), signature.ParameterTypes.Length));
            }
            foreach (var eventHandle in definition.GetEvents())
            {
                var e = reader.GetEventDefinition(eventHandle);
                type.Events.Add($"{names.Name(e.Type)} {reader.GetString(e.Name)}");
            }
            Types[name] = type;
        }
    }

    private static string[] ParameterNames(MetadataReader reader, MethodDefinition method, int count)
    {
        var result = Enumerable.Repeat(string.Empty, count).ToArray();
        foreach (var handle in method.GetParameters())
        {
            var parameter = reader.GetParameter(handle);
            if (parameter.SequenceNumber >= 1 && parameter.SequenceNumber <= count)
                result[parameter.SequenceNumber - 1] = reader.GetString(parameter.Name);
        }
        return result;
    }

    private static long EnumValue(MetadataReader reader, ConstantHandle handle)
    {
        var constant = reader.GetConstant(handle);
        var blob = reader.GetBlobReader(constant.Value);
        return constant.TypeCode switch
        {
            ConstantTypeCode.Byte => blob.ReadByte(), ConstantTypeCode.SByte => blob.ReadSByte(),
            ConstantTypeCode.Int16 => blob.ReadInt16(), ConstantTypeCode.UInt16 => blob.ReadUInt16(),
            ConstantTypeCode.Int32 => blob.ReadInt32(), ConstantTypeCode.UInt32 => blob.ReadUInt32(),
            ConstantTypeCode.Int64 => blob.ReadInt64(), ConstantTypeCode.UInt64 => (long)blob.ReadUInt64(),
            _ => 0,
        };
    }

    public TypeModel? Type(string name) => Types.GetValueOrDefault(name);

    /// <summary>The type and its base types that the folder defines, nearest first.</summary>
    public IEnumerable<TypeModel> Hierarchy(string name)
    {
        for (var current = Type(name); current is not null; current = current.BaseType is { } next ? Type(StripGeneric(next)) : null)
            yield return current;
    }

    /// <summary>Every interface the type implements, through its base types and other interfaces (by name).</summary>
    public HashSet<string> AllInterfaces(string name)
    {
        var result = new HashSet<string>(StringComparer.Ordinal);
        var pending = new Stack<string>(Hierarchy(name).SelectMany(t => t.Interfaces));
        while (pending.Count > 0)
        {
            var next = pending.Pop();
            if (!result.Add(next)) continue;
            foreach (var inherited in Type(StripGeneric(next))?.Interfaces ?? new List<string>()) pending.Push(inherited);
        }
        return result;
    }

    /// <summary>True when a value of type <paramref name="actual"/> can be used as <paramref name="expected"/> (by name).</summary>
    public bool IsAssignable(string actual, string expected) =>
        actual == expected || Hierarchy(StripGeneric(actual)).Any(t => t.Name == expected || t.BaseType == expected)
        || AllInterfaces(StripGeneric(actual)).Contains(expected);

    public static string StripGeneric(string name) => name.IndexOf('<') is var index and >= 0 ? name[..index] : name;
}

/// <summary>Type names for signatures: namespace-qualified, nested types with '+', generics as Name`n&lt;args&gt;.</summary>
internal sealed class SignatureNames(MetadataReader reader) : ISignatureTypeProvider<string, object?>
{
    public static string DefinitionName(MetadataReader reader, TypeDefinitionHandle handle)
    {
        var definition = reader.GetTypeDefinition(handle);
        var name = reader.GetString(definition.Name);
        var declaring = definition.GetDeclaringType();
        if (!declaring.IsNil) return DefinitionName(reader, declaring) + "+" + name;
        var ns = reader.GetString(definition.Namespace);
        return ns.Length == 0 ? name : ns + "." + name;
    }

    private static string ReferenceName(MetadataReader reader, TypeReferenceHandle handle)
    {
        var reference = reader.GetTypeReference(handle);
        var name = reader.GetString(reference.Name);
        if (reference.ResolutionScope.Kind == HandleKind.TypeReference)
            return ReferenceName(reader, (TypeReferenceHandle)reference.ResolutionScope) + "+" + name;
        var ns = reader.GetString(reference.Namespace);
        return ns.Length == 0 ? name : ns + "." + name;
    }

    public string Name(EntityHandle handle) => handle.Kind switch
    {
        HandleKind.TypeDefinition => DefinitionName(reader, (TypeDefinitionHandle)handle),
        HandleKind.TypeReference => ReferenceName(reader, (TypeReferenceHandle)handle),
        HandleKind.TypeSpecification => reader.GetTypeSpecification((TypeSpecificationHandle)handle).DecodeSignature(this, null),
        _ => "?",
    };

    public string GetPrimitiveType(PrimitiveTypeCode typeCode) => typeCode switch
    {
        PrimitiveTypeCode.Void => "System.Void", PrimitiveTypeCode.Boolean => "System.Boolean", PrimitiveTypeCode.Char => "System.Char",
        PrimitiveTypeCode.SByte => "System.SByte", PrimitiveTypeCode.Byte => "System.Byte", PrimitiveTypeCode.Int16 => "System.Int16",
        PrimitiveTypeCode.UInt16 => "System.UInt16", PrimitiveTypeCode.Int32 => "System.Int32", PrimitiveTypeCode.UInt32 => "System.UInt32",
        PrimitiveTypeCode.Int64 => "System.Int64", PrimitiveTypeCode.UInt64 => "System.UInt64", PrimitiveTypeCode.Single => "System.Single",
        PrimitiveTypeCode.Double => "System.Double", PrimitiveTypeCode.String => "System.String", PrimitiveTypeCode.IntPtr => "System.IntPtr",
        PrimitiveTypeCode.UIntPtr => "System.UIntPtr", PrimitiveTypeCode.Object => "System.Object",
        PrimitiveTypeCode.TypedReference => "System.TypedReference", _ => typeCode.ToString(),
    };
    public string GetTypeFromDefinition(MetadataReader r, TypeDefinitionHandle handle, byte rawTypeKind) => DefinitionName(r, handle);
    public string GetTypeFromReference(MetadataReader r, TypeReferenceHandle handle, byte rawTypeKind) => ReferenceName(r, handle);
    public string GetTypeFromSpecification(MetadataReader r, object? context, TypeSpecificationHandle handle, byte rawTypeKind) =>
        r.GetTypeSpecification(handle).DecodeSignature(this, context);
    public string GetSZArrayType(string elementType) => elementType + "[]";
    public string GetArrayType(string elementType, ArrayShape shape) => elementType + "[" + new string(',', shape.Rank - 1) + "]";
    public string GetByReferenceType(string elementType) => elementType + "&";
    public string GetPointerType(string elementType) => elementType + "*";
    public string GetPinnedType(string elementType) => elementType;
    public string GetGenericInstantiation(string genericType, ImmutableArray<string> typeArguments) =>
        genericType + "<" + string.Join(",", typeArguments) + ">";
    public string GetGenericTypeParameter(object? context, int index) => "!" + index;
    public string GetGenericMethodParameter(object? context, int index) => "!!" + index;
    public string GetModifiedType(string modifier, string unmodifiedType, bool isRequired) => unmodifiedType;
    public string GetFunctionPointerType(MethodSignature<string> signature) => "fnptr";
}
