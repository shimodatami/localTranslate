using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Automation;
using static LocalTranslate.Native;
namespace LocalTranslate;

internal static class Selection {
    [DllImport("user32")] static extern short GetAsyncKeyState(int key);
    [DllImport("user32")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
    [DllImport("user32")] static extern uint SendInput(uint n,Stroke[] data,int size);
    [StructLayout(LayoutKind.Explicit,Size=40)] struct Stroke {
        [FieldOffset(0)] public uint Type;
        [FieldOffset(8)] public ushort Key;
        [FieldOffset(12)] public uint Flags;
        public Stroke(ushort key,bool up=false){Type=1;Key=key;Flags=up?2u:0u;}
    }
    static bool Held(int key)=>GetAsyncKeyState(key)<0;
    static uint Pid(IntPtr h){GetWindowThreadProcessId(h,out var pid);return pid;}
    static readonly SemaphoreSlim Accessible=new(1);
    static string? FromUia(){
        try{
            var el=AutomationElement.FocusedElement;
            if(el==null)return null;
            if(el.Current.IsPassword)return "";
            if(el.TryGetCurrentPattern(TextPattern.Pattern,out var instance)){
                var ranges=((TextPattern)instance).GetSelection();
                if(ranges.Length>0){var value=ranges[0].GetText(513);if(!string.IsNullOrEmpty(value))return value;}
                if(el.Current.ControlType==ControlType.Edit)return "";
            }
        }catch(Exception){} // Some applications have no accessibility provider.
        return null;
    }
    public static async Task<string> Read(IntPtr source,IntPtr panel){
        if(source==0||source==panel)return "";
        uint owner=Pid(source);
        if(Accessible.Wait(0)){
            var probe=Task.Run(()=>{try{return FromUia();}finally{Accessible.Release();}});
            if(await Task.WhenAny(probe,Task.Delay(125))==probe && await probe is string selected)return selected.Trim();
        }
        // Do not send Ctrl+C to a terminal (interrupt), Explorer or the desktop.
        using var process=Process.GetProcessById((int)owner);
        if(System.Text.RegularExpressions.Regex.IsMatch(process.ProcessName,"^(WindowsTerminal|OpenConsole|conhost|cmd|pwsh|powershell|mintty|explorer|wezterm-gui|alacritty|kitty|Code|Cursor|VSCodium)$",System.Text.RegularExpressions.RegexOptions.IgnoreCase))return "";
        for(int i=0; i<30 && (Held(16)||Held(18)||Held(91)||Held(92));i++)await Task.Delay(10);
        if(Held(16)||Held(18)||Held(91)||Held(92)||Held(67))return "";
        var saved=Snapshot.Take();
        if(saved==null || GetForegroundWindow()!=source || GetClipboardSequenceNumber()!=saved.Sequence)return "";
        var keys=Held(17)?new Stroke[]{new(67),new(67,true)}:new Stroke[]{new(17),new(67),new(67,true),new(17,true)};
        if(SendInput((uint)keys.Length,keys,40)!=keys.Length)return "";
        var clock=Stopwatch.StartNew();
        do{
            await Task.Delay(9);
            if(GetClipboardSequenceNumber()==saved.Sequence || !OpenClipboard(panel))continue;
            try{
                if(Pid(GetClipboardOwner())!=owner)return "";
                var data=GetClipboardData(13);
                string value="";
                if(data!=0){
                    var ptr=GlobalLock(data);
                    if(ptr!=0){
                        try{value=(Marshal.PtrToStringUni(ptr,(int)Math.Min(GlobalSize(data)/2,513))??"").Split('\0')[0];}
                        finally{GlobalUnlock(data);}
                    }
                }
                saved.Restore();
                return value.Trim();
            }finally{CloseClipboard();}
        }while(clock.ElapsedMilliseconds<380);
        return "";
    }
    [DllImport("user32")] static extern uint GetClipboardSequenceNumber();
    [DllImport("user32")] static extern IntPtr GetClipboardOwner();
    [DllImport("user32")] static extern bool OpenClipboard(IntPtr h);
    [DllImport("user32")] static extern bool CloseClipboard();
    [DllImport("user32")] static extern bool EmptyClipboard();
    [DllImport("user32")] static extern uint EnumClipboardFormats(uint format);
    [DllImport("user32",CharSet=CharSet.Unicode)] static extern int GetClipboardFormatName(uint format,StringBuilder name,int n);
    [DllImport("user32")] static extern IntPtr GetClipboardData(uint format);
    [DllImport("user32")] static extern IntPtr SetClipboardData(uint format,IntPtr data);
    [DllImport("kernel32")] static extern IntPtr GlobalAlloc(uint flags,nuint size);
    [DllImport("kernel32")] static extern IntPtr GlobalFree(IntPtr data);
    [DllImport("kernel32")] static extern nuint GlobalSize(IntPtr data);
    [DllImport("kernel32")] static extern IntPtr GlobalLock(IntPtr data);
    [DllImport("kernel32")] static extern bool GlobalUnlock(IntPtr data);
    // Only snapshot flat clipboard data. Never deserialize objects supplied by another app.
    sealed class Snapshot {
        internal uint Sequence;
        readonly Dictionary<uint,byte[]> items=new();
        internal static Snapshot? Take(){
            if(!OpenClipboard(0))return null;
            try{
                var result=new Snapshot();int remaining=32*1024*1024;bool bitmap=false;
                uint f=0;
                while((f=EnumClipboardFormats(f))!=0){
                    if(f==2){bitmap=true;continue;}
                    if(f>=49152){
                        var name=new StringBuilder(256);GetClipboardFormatName(f,name,256);
                        if(name.ToString() is "DataObject" or "Ole Private Data")continue;
                        if(name.ToString() is not ("PNG" or "HTML Format" or "Rich Text Format" or "CanUploadToCloudClipboard" or "CanIncludeInClipboardHistory" or "ExcludeClipboardContentFromMonitorProcessing" or "Chromium Web Custom MIME Data Format" or "text/html" or "text/plain" or "UTF8_STRING" or "Preferred DropEffect" or "UniformResourceLocator" or "UniformResourceLocatorW" or "text/x-moz-url" or "text/_moz_htmlcontext" or "text/_moz_htmlinfo"))return null;
                    }else if(f is not (1 or 7 or 8 or 13 or 15 or 16 or 17))return null;
                    var h=GetClipboardData(f);var n=GlobalSize(h);
                    if(n==0||n>(nuint)remaining)return null;
                    var p=GlobalLock(h);if(p==0)return null;
                    try{var bytes=new byte[(int)n];Marshal.Copy(p,bytes,0,bytes.Length);result.items[f]=bytes;remaining-=bytes.Length;}
                    finally{GlobalUnlock(h);}
                }
                if(bitmap && !result.items.ContainsKey(8) && !result.items.ContainsKey(17))return null;
                result.Sequence=GetClipboardSequenceNumber();return result;
            }finally{CloseClipboard();}
        }
        internal void Restore(){
            var copies=new Dictionary<uint,IntPtr>();
            try{
                foreach(var (key,value) in items){
                    var h=GlobalAlloc(2,(nuint)value.Length);if(h==0)return;
                    copies[key]=h;var p=GlobalLock(h);if(p==0)return;
                    try{Marshal.Copy(value,0,p,value.Length);}finally{GlobalUnlock(h);}
                }
                if(!EmptyClipboard())return;
                foreach(var key in items.Keys)if(SetClipboardData(key,copies[key])!=0)copies.Remove(key);
            }finally{foreach(var h in copies.Values)GlobalFree(h);}
        }
    }
}
