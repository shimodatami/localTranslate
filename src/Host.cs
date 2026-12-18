using System;
using System.IO;
using System.Speech.Synthesis;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using static LocalTranslate.Native;
namespace LocalTranslate;

// Invisible message target for the tray, global hotkey and selection capture. The only UI is GPUI.
internal sealed class Host : Control {
    static readonly string FileName=Path.Combine(Environment.GetEnvironmentVariable("LOCALTRANSLATE_PROFILE") ??
        Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"localTranslate"),"settings.json");
    readonly Engine engine=new();
    readonly NotifyIcon tray=new();
    Preferences prefs=Preferences.Load(FileName);
    SpeechSynthesizer? voice;
    CancellationTokenSource? pending;
    IntPtr panel;
    uint gui;
    int registered;
    bool busy,closing;
    string english="";
    long active;
    public void Start(){
        _=Handle;
        new Thread(()=>{
            try{while(Console.ReadLine() is string line)BeginInvoke(()=>Receive(line));}catch(Exception){}
            if(!IsDisposed)try{BeginInvoke(Exit);}catch(InvalidOperationException){}
        }){IsBackground=true}.Start();
    }
    void Send(object data){
        if(closing)return;
        try{Console.WriteLine(JsonSerializer.Serialize(data));Console.Out.Flush();}catch(IOException){Exit();}
    }
    void Exit(){
        if(closing)return;
        closing=true;pending?.Cancel();
        if(registered!=0)UnregisterHotKey(Handle,registered);
        tray.Visible=false;tray.Dispose();voice?.Dispose();Application.ExitThread();
    }
    void Reveal(bool settings){AllowSetForegroundWindow(gui);Send(new{kind="show",settings});}
    void Initialize(){
        var menu=new ContextMenuStrip();
        menu.Items.Add("開く",null,(_,_)=>Reveal(false));
        menu.Items.Add("設定",null,(_,_)=>Reveal(true));
        menu.Items.Add("終了",null,(_,_)=>{Send(new {kind="quit"});Exit();});
        tray.Icon=System.Drawing.Icon.ExtractAssociatedIcon(Environment.ProcessPath!);
        tray.ContextMenuStrip=menu;tray.MouseClick+=(_,e)=>{if(e.Button==MouseButtons.Left)Reveal(false);};
        tray.Visible=true;
        if(RegisterHotKey(Handle,1,prefs.Mods|0x4000,prefs.Vk))registered=1;
        Report(registered==0?"使用中です。別のキーを指定してください":"");
        _=Warm();
    }
    async Task Warm(){try{await engine.Lookup("hello",false,_=>{},default);}catch(Exception){}}
    void Report(string error=""){
        tray.Text="localTranslate"+(registered!=0?"  ·  "+prefs.Label:"");
        Send(new{kind="ready",registered=registered!=0,label=prefs.Label,notes=prefs.Notes,helper=prefs.Helper,error});
    }
    async Task Models(string? choose=null){
        try{
            var models=await Engine.Models(default);
            if(closing)return;
            if(choose==null)Send(new{kind="models",models,error=models.Length==0?"ローカルモデルがありません":""});
            else if(Array.Exists(models,m=>m==choose))Save(prefs with{Helper=choose});
            else Report("モデルが見つかりません。選び直してください");
        }catch(Exception){Send(new{kind="models",models=Array.Empty<string>(),error="Ollama のモデル一覧を取得できません"});}
    }
    protected override void WndProc(ref Message m){
        if(m.Msg==0x312 && (int)m.WParam==registered && registered!=0){
            var source=GetForegroundWindow();BeginInvoke(()=>Shortcut(source));return;
        }
        base.WndProc(ref m);
    }
    async void Shortcut(IntPtr source){
        if(busy||closing)return;
        if(source==panel){Send(new {kind="submit"});return;}
        busy=true;string text;
        try{text=await Selection.Read(source,Handle);}catch(Exception){text="";}finally{busy=false;}
        if(closing || GetForegroundWindow()!=source)return;
        AllowSetForegroundWindow(gui);Send(new{kind="selection",text,source=source.ToInt64()});
    }
    void Save(Preferences next){
        if(!next.Valid()){Report("Ctrl または Alt と、英数字・F1〜F11 を指定");return;}
        bool change=next.Mods!=prefs.Mods || next.Vk!=prefs.Vk || (registered==0 && next==prefs);
        int id=registered==1?2:1;
        if(change && !RegisterHotKey(Handle,id,next.Mods|0x4000,next.Vk)){Report("使用中です。別のキーを指定してください");return;}
        try{next.Save(FileName);}catch(Exception){if(change)UnregisterHotKey(Handle,id);Report("設定を保存できません");return;}
        if(change){if(registered!=0)UnregisterHotKey(Handle,registered);registered=id;}
        prefs=next;Report();
    }
    void Cancel(){pending?.Cancel();pending?.Dispose();pending=null;english="";voice?.SpeakAsyncCancelAll();}
    void Receive(string line){
        if(closing)return;
        try{
            var data=JsonSerializer.Deserialize<JsonElement>(line);
            switch(data.GetProperty("cmd").GetString()){
                case "init" when gui==0:gui=data.GetProperty("pid").GetUInt32();panel=(IntPtr)data.GetProperty("hwnd").GetInt64();Initialize();break;
                case "key":Save(prefs with{Mods=data.GetProperty("mods").GetUInt32(),Vk=data.GetProperty("vk").GetUInt32()});break;
                case "toggle":Save(prefs with{Notes=!prefs.Notes});break;
                case "models":_=Models();break;
                case "helper":_=Models(data.GetProperty("name").GetString()??"");break;
                case "lookup":Cancel();active=data.GetProperty("id").GetInt64();pending=new();_=Translate(active,data.GetProperty("text").GetString()!,pending.Token);break;
                case "cancel":Cancel();break;
                case "speak" when english.Length>0:
                    if(voice==null){voice=Speaker.English();voice.SetOutputToDefaultAudioDevice();voice.SpeakCompleted+=(_,e)=>{if(!e.Cancelled)Send(new {kind="spoken",id=active,ok=e.Error==null});};}
                    voice.SpeakAsyncCancelAll();voice.SpeakAsync(english);break;
                case "quit":Exit();break;
            }
        }catch(Exception){Send(new{kind="error",id=active,error="操作できません。設定か音声出力をご確認ください"});}
    }
    async Task Translate(long id,string source,CancellationToken token){
        bool notes=prefs.Notes && source.Length<=100;
        try{await engine.Lookup(source,notes,e=>{
            if(token.IsCancellationRequested)return;
            english=e.English;
            Send(new {kind=e.Ipa==null?"result":e.Pending?"dictionary":"notes",id,notes,text=e.Text,ja=e.Japanese,ipa=e.Ipa,origin=e.Origin,usage=e.Usage,example=e.Example,reference=e.Reference,
                trivia=e.Trivia,generated=e.Generated,triviaSource=e.TriviaSource,evidence=e.Evidence,tip=e.Tip,error=e.Error,helper=e.Helper});
        },token,prefs.Helper);}catch(Exception ex){
            if(token.IsCancellationRequested)return;
            var error=english.Length>0?"補足を取得できませんでした":ex is ArgumentException or InvalidOperationException?ex.Message:"Ollama を起動して Enter で再試行";
            Send(new {kind="error",id,error});
        }
    }
}
