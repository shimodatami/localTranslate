using System;
using System.IO;
using System.IO.Compression;
namespace LocalTranslate;
internal static class Lexicon {
    public static string Key(string term)=>term.Trim(' ','.','!',',','?',':',';','"').ToLowerInvariant();
    public static (string ipa,string origin,string[] senses) Find(string term){
        var key=Key(term);
        if(key.Length<2 || key.Contains('\t'))return ("","",[]);
        var entry=FindRow("lexicon.zip",key);
        var meanings=FindRow("wordnet.zip",key);
        return (entry?[1]??"",entry?[2]??"",meanings?[1..]??[]);
    }
    static string[]? FindRow(string resource,string key){
        using var file=typeof(Lexicon).Assembly.GetManifestResourceStream(resource)!;
        using var zip=new ZipArchive(file,ZipArchiveMode.Read);
        var bucket=zip.GetEntry(key[..2]);if(bucket==null)return null;
        using var reader=new StreamReader(bucket.Open());var prefix=key+"\t";
        while(reader.ReadLine() is string row){
            if(!row.StartsWith(prefix,StringComparison.Ordinal))continue;
            return row.Split('\t');
        }
        return null;
    }
}
