// Names inside a managed resource (.resources) of a host assembly, read from the file without loading it.
using System.Reflection.Metadata;
using System.Reflection.PortableExecutable;
using System.Resources;

internal static class HostResources
{
    public static bool Contains(string folder, string assembly, string resource, string entry)
    {
        using var pe = new PEReader(File.OpenRead(Path.Combine(folder, assembly + ".dll")));
        var reader = pe.GetMetadataReader();
        foreach (var handle in reader.ManifestResources)
        {
            var manifest = reader.GetManifestResource(handle);
            if (reader.GetString(manifest.Name) != resource || !manifest.Implementation.IsNil) continue;
            var directory = pe.PEHeaders.CorHeader!.ResourcesDirectory;
            var block = pe.GetSectionData(directory.RelativeVirtualAddress);
            var blob = block.GetReader((int)manifest.Offset, block.Length - (int)manifest.Offset);
            var length = blob.ReadInt32();
            using var stream = new MemoryStream(blob.ReadBytes(length));
            using var resources = new ResourceReader(stream);
            var names = resources.GetEnumerator();
            while (names.MoveNext())
                if (string.Equals(names.Key as string, entry, StringComparison.OrdinalIgnoreCase)) return true;
            return false;
        }
        return false;
    }
}
