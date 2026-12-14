using System;
using System.IO;
using System.Windows.Forms;
using System.Diagnostics;
using System.Reflection;
[assembly: AssemblyTitle("VIGIL AI")]
[assembly: AssemblyProduct("VIGIL AI")]
[assembly: AssemblyDescription("See beyond. React sooner.")]
[assembly: AssemblyVersion("1.0.0.0")]

static class Vigil {
    [STAThread]
    public static int Main(string[] args) {
        var home = AppDomain.CurrentDomain.BaseDirectory;
        bool check = args.Length == 1 && args[0] == "--check";
        try {
            var exe = Path.Combine(home, "runtime", check ? "python.exe" : "pythonw.exe");
            var script = Path.Combine(home, "app", "boot.py");
            if (!File.Exists(exe) || !File.Exists(script))
                throw new FileNotFoundException("Missing runtime. Restore the entire VIGIL AI folder.");
            var start = new ProcessStartInfo(exe, "-I -B \"" + script + "\"" + (check ? " --check" : ""));
            start.WorkingDirectory = home;
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            start.EnvironmentVariables.Remove("TCL_LIBRARY");
            start.EnvironmentVariables.Remove("TK_LIBRARY");
            using (var process = Process.Start(start)) {
                process.WaitForExit();
                if (process.ExitCode != 0 && !check)
                    MessageBox.Show("VIGIL AI stopped unexpectedly. Check USER_GUIDE.md and restore missing files.", "VIGIL AI");
                return process.ExitCode;
            }
        } catch (Exception error) {
            if (!check) MessageBox.Show(error.Message, "VIGIL AI");
            return 1;
        }
    }
}
