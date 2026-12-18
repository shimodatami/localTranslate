using System;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;
using System.Collections.Generic;
using LocalTranslate;
class Check {
    public static void Want(bool ok,string name){if(!ok) throw new Exception(name);Console.WriteLine("PASS "+name);}
    static async Task Main(){
        var engine=new Engine();
        var log=new List<Entry>();
        var watch=Stopwatch.StartNew();
        void Show(Entry e){log.Add(e);Console.WriteLine($"{watch.ElapsedMilliseconds} ms: {e}");}
        await engine.Lookup("apple",false,Show,default);
        Want(log.Count==1 && !log[0].Japanese && log[0].English=="apple" && System.Text.RegularExpressions.Regex.IsMatch(log[0].Text,"りんご|リンゴ|林檎|アップル"),"English -> Japanese / no supplement");
        log.Clear();watch.Restart();
        await engine.Lookup("猫",false,Show,default);
        Want(log.Count==1 && log[0].Japanese && log[0].English.Contains("cat",StringComparison.OrdinalIgnoreCase),"Japanese -> English / speaker target");
        log.Clear();watch.Restart();
        await engine.Lookup("break the ice",true,Show,default);
        Want(log.Count==3 && log[0].Ipa==null && log[0].Text==log[1].Text && log[1].Pending && log[1].Trivia.Contains("氷") && !log[2].Pending && log[2].Ipa?.Length>2 && log[2].Origin?.Length>0 && log[2].Usage?.Length>0,"translation first, then dictionary, then model");
        Want(log[2].Example!.Contains("ice",StringComparison.OrdinalIgnoreCase) && !Engine.IsJapanese(log[2].Example!),"example sentence for phrase");
        var exampleJa="";
        await engine.Lookup(log[2].Example!,false,x=>exampleJa=x.Text,default);
        Want(Engine.IsJapanese(log[2].Usage!) && exampleJa==log[2].Usage!,"example translation follows English sentence");
        log.Clear();watch.Restart();await engine.Lookup("telephone",true,Show,default);
        Want(log[1].Reference!.Contains("tele-") && log[1].Reference!.Contains("-phone") && log[1].Ipa!.Contains("tɛ") && Engine.IsJapanese(log[1].Origin!),"single word etymology");
        log.Clear();await engine.Lookup("salary",true,Show,default,"missing:cloud");
        Want(log.Count==3 && log[2].Trivia.Contains("証拠") && log[2].Error!="" && log[2].Example=="","unavailable helper preserves translation and story");
        using var cancel=new CancellationTokenSource();log.Clear();
        try{await engine.Lookup("朝",true,e=>{Show(e); cancel.Cancel();},cancel.Token);}catch(OperationCanceledException){}
        Want(log.Count==1,"cancel after translation suppresses notes");
        foreach(var input in new[]{"  ",new string('a',513),"<|plamo:tag|>"}) {
            try{await engine.Lookup(input,false,Show,default);throw new Exception("accepted invalid source");}catch(ArgumentException){}
        }
        Console.WriteLine("PASS invalid input");
        string file=System.IO.Path.Combine(Environment.GetEnvironmentVariable("TMPDIR") ?? System.IO.Path.GetTempPath(),Guid.NewGuid()+".json");
        var setting=new Preferences(6,75,false,"gemma3:12b");
        setting.Save(file);
        Want(Preferences.Load(file)==setting && Preferences.Load(file).Label=="Ctrl + Shift + K","changed shortcut + notes persisted");
        System.IO.File.WriteAllText(file,"{\"Mods\":0,\"Vk\":65}");
        Want(Preferences.Load(file)==new Preferences(),"invalid hotkey defaults to Ctrl+J");
        using var audio=new System.IO.MemoryStream();
        using(var speech=Speaker.English()){speech.SetOutputToWaveStream(audio);speech.Speak("break the ice");Console.WriteLine(speech.Voice.Name);}
        var wav=audio.ToArray();
        Want(wav.Length>4000 && System.Linq.Enumerable.Any(wav[100..],b=>b>20),"English WAV has audio");
    }
}
