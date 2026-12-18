using System;
using System.Speech.Synthesis;
namespace LocalTranslate;
public record Preferences(uint Mods=2,uint Vk=74,bool Notes=true,string Helper=Engine.Helper){
    [System.Text.Json.Serialization.JsonIgnore]
    public string Label=>((Mods&2)!=0?"Ctrl + ":"")+((Mods&1)!=0?"Alt + ":"")+((Mods&4)!=0?"Shift + ":"")+(Vk>=112?$"F{Vk-111}":((char)Vk).ToString());
    public bool Valid()=>Mods<=7 && (Mods&3)!=0 && Vk is >=48 and <=57 or >=65 and <=90 or >=112 and <=122 && !(Mods==2 && Vk==67);
    public static Preferences Load(string path){
        try{var p=System.Text.Json.JsonSerializer.Deserialize<Preferences>(System.IO.File.ReadAllText(path));if(p?.Valid()==true)return p;}
        catch(Exception ex) when(ex is System.IO.IOException or UnauthorizedAccessException or System.Text.Json.JsonException){}
        return new();
    }
    public void Save(string path){
        if(!Valid())throw new ArgumentException();
        System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(path)!);
        var tmp=path+".tmp";
        System.IO.File.WriteAllText(tmp,System.Text.Json.JsonSerializer.Serialize(this));
        System.IO.File.Move(tmp,path,true);
    }
}
public static class Speaker {
    public static SpeechSynthesizer English(){
        var speaker=new SpeechSynthesizer();
        foreach(var voice in speaker.GetInstalledVoices()){
            if(voice.Enabled && voice.VoiceInfo.Culture.TwoLetterISOLanguageName=="en"){
                speaker.SelectVoice(voice.VoiceInfo.Name);
                speaker.Rate=-1;
                return speaker;
            }
        }
        speaker.Dispose();throw new InvalidOperationException("Windows の英語音声を追加してください");
    }
}
