// Compile-time helpers for the experimental Capture One 22 (15.4) build, which runs on .NET 6: the few .NET 7/8
// library members the panel uses, written with the same behaviour. The net10 builds for Capture One 16.9 compile
// none of this (the file is empty for them), so their output does not change.
#if !NET8_0_OR_GREATER
using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text.Json.Nodes;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Interop;
using Forms = System.Windows.Forms;

internal static class Net6Compat
{
    extension(ArgumentOutOfRangeException)
    {
        internal static void ThrowIfNegativeOrZero(int value, [CallerArgumentExpression(nameof(value))] string? paramName = null)
        {
            if (value <= 0)
                throw new ArgumentOutOfRangeException(paramName, value, $"{paramName} ('{value}') must be a non-negative and non-zero value.");
        }
    }

    extension(ObjectDisposedException)
    {
        internal static void ThrowIf(bool condition, object instance)
        {
            if (condition)
                throw new ObjectDisposedException(instance.GetType().FullName);
        }
    }

    extension(char)
    {
        internal static bool IsAsciiDigit(char c) => c is >= '0' and <= '9';
    }

    extension(Stopwatch)
    {
        internal static TimeSpan GetElapsedTime(long startingTimestamp) =>
            new((long)((Stopwatch.GetTimestamp() - startingTimestamp) * ((double)TimeSpan.TicksPerSecond / Stopwatch.Frequency)));
    }

    extension(SHA256)
    {
        internal static byte[] HashData(Stream source)
        {
            using var sha = SHA256.Create();
            return sha.ComputeHash(source);
        }
    }

    extension(Stream stream)
    {
        internal void ReadExactly(Span<byte> buffer)
        {
            while (!buffer.IsEmpty)
            {
                var read = stream.Read(buffer);
                if (read == 0) throw new EndOfStreamException();
                buffer = buffer[read..];
            }
        }

        internal async ValueTask ReadExactlyAsync(Memory<byte> buffer, CancellationToken cancellationToken = default)
        {
            while (!buffer.IsEmpty)
            {
                var read = await stream.ReadAsync(buffer, cancellationToken).ConfigureAwait(false);
                if (read == 0) throw new EndOfStreamException();
                buffer = buffer[read..];
            }
        }
    }

    // .NET 6 readers and writers take no token: the wait for them ends on cancellation (the caller then stops the
    // process on the other end of the stream, as it does on .NET 10).
    extension(TextWriter writer)
    {
        internal Task FlushAsync(CancellationToken cancellationToken) =>
            cancellationToken.IsCancellationRequested ? Task.FromCanceled(cancellationToken) : writer.FlushAsync().WaitAsync(cancellationToken);
    }

    extension(TextReader reader)
    {
        internal ValueTask<string?> ReadLineAsync(CancellationToken cancellationToken) =>
            cancellationToken.IsCancellationRequested
                ? ValueTask.FromCanceled<string?>(cancellationToken)
                : new(reader.ReadLineAsync().WaitAsync(cancellationToken));
    }

    extension(JsonNode node)
    {
        internal JsonNode DeepClone() => JsonNode.Parse(node.ToJsonString(), node.Options)!;
    }
}

/// <summary>The WPF folder picker of .NET 8, on .NET 6 through the Windows Forms folder dialog.</summary>
internal sealed class OpenFolderDialog
{
    public string Title { get; set; } = string.Empty;
    public string FolderName { get; private set; } = string.Empty;

    public bool? ShowDialog() => ShowDialog(null);

    public bool? ShowDialog(Window? owner)
    {
        using var dialog = new Forms.FolderBrowserDialog { Description = Title, UseDescriptionForTitle = true, ShowNewFolderButton = true };
        var handle = owner is null ? IntPtr.Zero : new WindowInteropHelper(owner).Handle;
        var result = handle == IntPtr.Zero ? dialog.ShowDialog() : dialog.ShowDialog(new Owner(handle));
        if (result != Forms.DialogResult.OK || string.IsNullOrEmpty(dialog.SelectedPath))
            return false;
        FolderName = dialog.SelectedPath;
        return true;
    }

    private sealed class Owner(IntPtr handle) : Forms.IWin32Window
    {
        public IntPtr Handle { get; } = handle;
    }
}
#endif

#if !NET7_0_OR_GREATER
namespace System.Runtime.CompilerServices
{
    // C# 11 `required` members: the compiler needs these attribute types, which .NET 7 added to the runtime.
    [AttributeUsage(AttributeTargets.Class | AttributeTargets.Struct | AttributeTargets.Field | AttributeTargets.Property, AllowMultiple = false, Inherited = false)]
    internal sealed class RequiredMemberAttribute : Attribute { }

    [AttributeUsage(AttributeTargets.All, AllowMultiple = true, Inherited = false)]
    internal sealed class CompilerFeatureRequiredAttribute(string featureName) : Attribute
    {
        public string FeatureName { get; } = featureName;
        public bool IsOptional { get; init; }
    }
}

namespace System.Diagnostics.CodeAnalysis
{
    [AttributeUsage(AttributeTargets.Constructor, AllowMultiple = false, Inherited = false)]
    internal sealed class SetsRequiredMembersAttribute : Attribute { }
}
#endif
