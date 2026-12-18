using System;
using System.Runtime.InteropServices;
namespace LocalTranslate;
internal static class Native {
    [DllImport("user32")] internal static extern IntPtr GetForegroundWindow();
    [DllImport("user32")] internal static extern bool AllowSetForegroundWindow(uint pid);
    [DllImport("user32")] internal static extern bool RegisterHotKey(IntPtr h,int id,uint mods,uint key);
    [DllImport("user32")] internal static extern bool UnregisterHotKey(IntPtr h,int id);
}
