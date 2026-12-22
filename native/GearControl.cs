using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

// The installed GearNT 0.46 SDK is x86 and uses cdecl. Compile this helper as x86.
internal static class GearControl
{
    private const int DoubleSpeed = 10; // GearNT uses 2^(code / 10).
    private const string GearLibrary = "GearNtKe.dll";

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern IntPtr OpenProcess(uint access, bool inherit, int pid);

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    private static extern bool QueryFullProcessImageName(IntPtr process, int flags, StringBuilder path, ref int size);

    [DllImport("kernel32.dll")]
    private static extern bool CloseHandle(IntPtr handle);

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    private static extern IntPtr LoadLibraryEx(string filename, IntPtr reserved, uint flags);

    [DllImport(GearLibrary, CallingConvention = CallingConvention.Cdecl)]
    private static extern int AddProcess(IntPtr process);

    [DllImport(GearLibrary, CallingConvention = CallingConvention.Cdecl)]
    private static extern int GetSpeed();

    [DllImport(GearLibrary, CallingConvention = CallingConvention.Cdecl)]
    private static extern void SetSpeed(int code);

    private static bool SamePath(string first, string second)
    {
        return String.Equals(first, second, StringComparison.OrdinalIgnoreCase);
    }

    private static void RequireImage(IntPtr handle, string expected)
    {
        var path = new StringBuilder(32768);
        int size = path.Capacity;
        if (!QueryFullProcessImageName(handle, 0, path, ref size))
            throw new Win32Exception();
        if (!SamePath(path.ToString(), expected))
            throw new InvalidOperationException("检测到进程路径变化，已取消变速。");
    }

    private static string ModulePath(Process process)
    {
        process.Refresh();
        foreach (ProcessModule module in process.Modules)
            if (SamePath(module.ModuleName, GearLibrary))
                return module.FileName;
        return null;
    }

    private static bool UsesGear(Process process, string expected)
    {
        string path = ModulePath(process);
        if (path == null)
            return false;
        if (!SamePath(path, expected))
            throw new InvalidOperationException("进程已加载另一个位置的变速齿轮。");
        return true;
    }

    private static bool OtherTargets(int gameId, int managerId)
    {
        int ownId = Process.GetCurrentProcess().Id;
        foreach (Process process in Process.GetProcesses())
        using (process)
        {
            if (process.Id == 0 || process.Id == gameId || process.Id == managerId || process.Id == ownId)
                continue;
            try
            {
                if (ModulePath(process) != null)
                    return true;
            }
            catch (Win32Exception error)
            {
                // Protected, exited, or native 64-bit processes cannot be enumerated here.
                if (error.NativeErrorCode != 5 && error.NativeErrorCode != 87 &&
                    error.NativeErrorCode != 299 && error.NativeErrorCode != 1168)
                    throw;
            }
            catch (InvalidOperationException) { } // Process exited during enumeration.
        }
        return false;
    }

    private static void CheckSharedSpeed(int gameId, int managerId)
    {
        if (GetSpeed() != DoubleSpeed && OtherTargets(gameId, managerId))
            throw new InvalidOperationException("其他程序正在使用变速齿轮，已保留共享倍率。");
    }

    private static void WaitForModule(Process process, string dll, string failure, int timeoutMs)
    {
        Stopwatch elapsed = Stopwatch.StartNew();
        while (!UsesGear(process, dll))
        {
            if (elapsed.ElapsedMilliseconds >= timeoutMs)
                throw new InvalidOperationException(failure);
            Thread.Sleep(150);
        }
    }

    internal static void Configure(int gameId, int managerId, string directory)
    {
        string optimizedGame = Path.Combine(directory, "jshyl5_game.exe");
        string game = File.Exists(optimizedGame) ? optimizedGame : Path.Combine(directory, "jshyl5.exe");
        string gear = Path.Combine(directory, "biansuchilun.com");
        string dll = Path.Combine(gear, GearLibrary);
        IntPtr managerHandle = OpenProcess(0x1000, false, managerId);
        if (managerHandle == IntPtr.Zero)
            throw new Win32Exception();
        try { RequireImage(managerHandle, Path.Combine(gear, "GearNT.exe")); }
        finally { CloseHandle(managerHandle); }

        // GearNT's AddProcess expects a handle to the specified game.
        IntPtr handle = OpenProcess(0x43a, false, gameId);
        if (handle == IntPtr.Zero)
            throw new Win32Exception();
        try
        {
            RequireImage(handle, game);
            using (Process manager = Process.GetProcessById(managerId))
            using (Process target = Process.GetProcessById(gameId))
            {
                WaitForModule(manager, dll, "变速齿轮未完成初始化。", 6500);
                if (LoadLibraryEx(dll, IntPtr.Zero, 0x8) == IntPtr.Zero)
                    throw new Win32Exception();
                CheckSharedSpeed(gameId, managerId);
                if (!UsesGear(target, dll))
                {
                    if (AddProcess(handle) == 0)
                        throw new InvalidOperationException("变速齿轮未能加入游戏进程。");
                    WaitForModule(target, dll, "游戏未加载变速齿轮。", 5500);
                }
                CheckSharedSpeed(gameId, managerId);
                if (GetSpeed() != DoubleSpeed)
                    SetSpeed(DoubleSpeed);
                if (GetSpeed() != DoubleSpeed || !UsesGear(target, dll))
                    throw new InvalidOperationException("无法读回游戏的两倍速设置。");
            }
        }
        finally { CloseHandle(handle); }
    }

    public static int Main(string[] args)
    {
        Console.OutputEncoding = new UTF8Encoding(false);
        try
        {
            if (args.Length != 3)
                throw new ArgumentException("未指定群战游戏与变速齿轮进程。");
            Configure(Int32.Parse(args[0]), Int32.Parse(args[1]), Path.GetFullPath(args[2]));
            // The native SDK can also write diagnostics to stdout.
            Console.WriteLine("JINSHU_GEAR_SPEED=2");
            return 0;
        }
        catch (Exception error)
        {
            Console.Error.WriteLine(error.Message.Trim());
            return 1;
        }
    }
}
