using System;
using System.Text;
using System.Windows.Forms;
namespace LocalTranslate;
public static class Program {
    [STAThread] public static void Main(string[] args) {
        if(args.Length!=1 || args[0]!="--stdio" || !Console.IsInputRedirected || !Console.IsOutputRedirected)return;
        Console.OutputEncoding=new UTF8Encoding(false);
        Console.InputEncoding=new UTF8Encoding(false);
        Application.SetHighDpiMode(HighDpiMode.PerMonitorV2);
        using var host=new Host();
        host.Start();Application.Run();
    }
}
public record Entry(string Text, bool Japanese, string English, string? Ipa=null, string? Origin=null, string? Usage=null,string? Example=null,string? Reference=null,
    string Trivia="",bool Generated=false,string Tip="",string Error="",string Helper="",bool Pending=false,
    string TriviaSource="",string Evidence="");
