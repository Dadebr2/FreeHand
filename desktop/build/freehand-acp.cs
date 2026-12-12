using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using Microsoft.Win32.SafeHandles;

internal static class FreehandAcp
{
    // installer.nsh reserves the first pipe instance throughout an update. Workers hold ordinary instances.
    private const string PipeName = @"\\.\pipe\Dadebr2.FreeHand.Acp.v1";

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    private static extern SafeFileHandle CreateNamedPipe(string name, uint openMode, uint pipeMode,
        uint maxInstances, uint outputSize, uint inputSize, uint timeout, IntPtr attributes);

    private static int Main(string[] args)
    {
        bool check = args.Length == 1 && args[0] == "--check-idle";
        if (args.Length != 0 && !check) return 2;
        const uint inbound = 1, firstInstance = 0x80000, unlimited = 255;
        // Reject remote pipe clients; this object only coordinates local processes and carries no data.
        using (var lease = CreateNamedPipe(PipeName, check ? inbound | firstInstance : inbound, 8,
            check ? 1u : unlimited, 0, 0, 0, IntPtr.Zero))
        {
            if (lease.IsInvalid)
            {
                Console.Error.WriteLine("Close Freehand conversations in T3 or wait for installation to finish.");
                return 1;
            }
            if (check) return 0;
            try
            {
                return RunAcp();
            }
            catch (Exception error)
            {
                Console.Error.WriteLine("Freehand ACP could not run: " + error.Message);
                return 1;
            }
        }
    }

    private static async Task ForwardInput(Stream input, Stream destination)
    {
        using (destination)
        {
            byte[] buffer = new byte[8192];
            int count;
            while ((count = await input.ReadAsync(buffer, 0, buffer.Length).ConfigureAwait(false)) != 0)
            {
                await destination.WriteAsync(buffer, 0, count).ConfigureAwait(false);
                await destination.FlushAsync().ConfigureAwait(false);
            }
        }
    }

    private static int RunAcp()
    {
        var command = new ProcessStartInfo(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "freehand.exe"), "acp")
        {
            UseShellExecute = false, CreateNoWindow = true,
            RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true,
        };
        if (String.IsNullOrEmpty(Environment.GetEnvironmentVariable("FREEHAND_ACP_JOBS")))
            command.EnvironmentVariables["FREEHAND_ACP_JOBS"] = "1";
        if (String.IsNullOrEmpty(Environment.GetEnvironmentVariable("FREEHAND_ACP_SCHEDULES")))
            command.EnvironmentVariables["FREEHAND_ACP_SCHEDULES"] = "1";
        string home = Environment.GetEnvironmentVariable("USERPROFILE");
        if (!String.IsNullOrEmpty(home) && String.IsNullOrEmpty(Environment.GetEnvironmentVariable("FREEHAND_HOME")))
        {
            string profile = Path.Combine(home, ".t3", "tools", "freehand-native-profile");
            if (Directory.Exists(profile)) command.EnvironmentVariables["FREEHAND_HOME"] = profile;
        }

        using (var child = Process.Start(command))
        {
            // Copy bytes so ACP framing and UTF-8 survive unchanged, including EOF from the client.
            ForwardInput(Console.OpenStandardInput(), child.StandardInput.BaseStream);
            var output = child.StandardOutput.BaseStream.CopyToAsync(Console.OpenStandardOutput());
            var error = child.StandardError.BaseStream.CopyToAsync(Console.OpenStandardError());
            Task.WaitAll(output, error);
            child.WaitForExit();
            return child.ExitCode;
        }
    }
}
