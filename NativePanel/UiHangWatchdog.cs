#if CAPTURE_ONE_15
using System;
using System.Diagnostics;
using System.Reflection;
using System.Threading;
using System.Windows.Threading;
using Microsoft.Win32;
using Forms = System.Windows.Forms;

// Capture One 22 build only (2026-12-08): a tester found Capture One frozen after leaving the computer. This watchdog
// writes to panel.log when Capture One's window stops answering for more than a few seconds, what the WPF dispatcher
// was running at the time (panel code or Capture One's), and Windows sleep, lock and display events, so the next
// freeze shows whether the panel is involved. It only observes: a background thread posts a no-op to the main
// window once a second and measures how long it takes to run; nothing is changed in Capture One.
internal static class UiHangWatchdog
{
    private static readonly TimeSpan Probe = TimeSpan.FromSeconds(1);
    private static readonly TimeSpan HangAfter = TimeSpan.FromSeconds(5);
    private static readonly TimeSpan RepeatEvery = TimeSpan.FromSeconds(60);
    // A probe loop that oversleeps by this much means the whole computer was suspended, not the window.
    private static readonly TimeSpan SuspendGap = TimeSpan.FromSeconds(10);
    private static readonly FieldInfo? OperationMethod =
        typeof(DispatcherOperation).GetField("_method", BindingFlags.Instance | BindingFlags.NonPublic);

    private static int started;
    private static volatile DispatcherOperation? running;
    private static int answered = 1;

    internal static void Start(Forms.Form form, Dispatcher dispatcher)
    {
        if (Interlocked.Exchange(ref started, 1) == 1) return;
        try
        {
            dispatcher.Hooks.OperationStarted += (_, e) => running = e.Operation;
            dispatcher.Hooks.OperationCompleted += (_, e) => { if (ReferenceEquals(running, e.Operation)) running = null; };
            dispatcher.Hooks.OperationAborted += (_, e) => { if (ReferenceEquals(running, e.Operation)) running = null; };
            SystemEvents.PowerModeChanged += (_, e) => StartupHook.Log($"Windows power event: {e.Mode}.");
            SystemEvents.SessionSwitch += (_, e) => StartupHook.Log($"Windows session event: {e.Reason}.");
            SystemEvents.DisplaySettingsChanged += (_, _) => StartupHook.Log("Windows display settings changed.");
        }
        catch (Exception error)
        {
            StartupHook.Log($"UI watchdog: event hooks unavailable ({error.Message}).");
        }
        var thread = new Thread(() => Run(form)) { IsBackground = true, Name = "Spektrafilm UI watchdog", Priority = ThreadPriority.BelowNormal };
        thread.Start();
        StartupHook.Log("UI watchdog started (Capture One 22 build).");
    }

    private static void Run(Forms.Form form)
    {
        var clock = Stopwatch.StartNew();
        TimeSpan sent = TimeSpan.Zero, lastLoop = clock.Elapsed, lastReport = TimeSpan.Zero;
        bool reported = false;
        while (true)
        {
            Thread.Sleep(Probe);
            var now = clock.Elapsed;
            if (now - lastLoop > SuspendGap)
            {
                // The computer slept: the probe's age says nothing about the window. Start over after waking.
                StartupHook.Log($"UI watchdog: paused for {(now - lastLoop).TotalSeconds:0} s (computer asleep or suspended).");
                Volatile.Write(ref answered, 1);
                reported = false;
            }
            lastLoop = now;
            if (form.IsDisposed) return;

            if (Volatile.Read(ref answered) == 1)
            {
                if (reported)
                {
                    StartupHook.Log($"UI watchdog: Capture One responded again after {(now - sent).TotalSeconds:0} s.");
                    reported = false;
                }
                Volatile.Write(ref answered, 0);
                sent = now;
                try { form.BeginInvoke(new Action(() => Volatile.Write(ref answered, 1))); }
                catch (Exception) { return; } // The window is closing.
                continue;
            }

            var waited = now - sent;
            if (waited < HangAfter || (reported && now - lastReport < RepeatEvery)) continue;
            StartupHook.Log($"UI watchdog: Capture One has not responded for {waited.TotalSeconds:0} s "
                + $"(since {DateTime.Now - waited:HH:mm:ss}). WPF work running: {Describe(running)}. {Resources()}");
            reported = true;
            lastReport = now;
        }
    }

    private static string Describe(DispatcherOperation? operation)
    {
        if (operation is null) return "none (Capture One's own window code, a Windows message or native code)";
        try
        {
            if (OperationMethod?.GetValue(operation) is not Delegate method) return "unknown";
            var type = method.Method.DeclaringType;
            var owner = type?.Assembly == typeof(UiHangWatchdog).Assembly ? "Spektrafilm panel" : type?.Assembly.GetName().Name;
            return $"{type?.FullName}.{method.Method.Name} ({owner}, priority {operation.Priority})";
        }
        catch (Exception error)
        {
            return $"unknown ({error.GetType().Name})";
        }
    }

    private static string Resources()
    {
        try
        {
            using var process = Process.GetCurrentProcess();
            int renderers = Process.GetProcessesByName("SpektraStillRenderer").Length;
            return $"Capture One memory {process.WorkingSet64 / (1024 * 1024)} MB, threads {process.Threads.Count}, renderer processes {renderers}.";
        }
        catch (Exception)
        {
            return "";
        }
    }
}
#endif
