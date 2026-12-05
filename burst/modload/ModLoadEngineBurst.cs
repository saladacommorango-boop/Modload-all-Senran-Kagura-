// Senran ModLoad V5.19: corrige streaming RAR5 do tar do Windows usando leitores WinRAR/7-Zip instalados; preserva fusao de TEXT.
// Preserva o arquivo do mod mais completo como base, incluindo layout e metadados,
// e incorpora apenas os registros nao conflitantes dos demais mods.
// ASI V5.10 preservado, sem alteracoes nativas.
// Built by Windows PowerShell Add-Type. Uses .NET Framework 4.x, no Python/manager.
// Never writes GameData or the game executable. Fails closed on unknown CAT layouts.
using System;
using System.IO;
using System.IO.Compression;
using System.Collections;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using System.Linq;
using System.Diagnostics;
using System.Reflection;
using System.Threading;

namespace SenranModLoad {
 public class ModError : Exception { public ModError(string t):base(t){} }
 public class Dds { public string Key; public int At, Len, Span, W, H, Mips; public string Fmt; public int Leaf; }
 public class Leaf { public int At, End, Table, Data, Stop; public List<Dds> Tex = new List<Dds>(); }
 public class TextEntry { public string Key,Label,Value; public int Section,Capacity,TextAt,PointerAt; }
 public class TextSection { public int Start,Used,End; public List<TextEntry> Entries = new List<TextEntry>(); }
 public class TextCatalog { public int Base,Table,SizeTable,Align; public byte[] Prefix; public List<TextSection> Sections = new List<TextSection>(); public Dictionary<string,TextEntry> Entries = new Dictionary<string,TextEntry>(); }
 public class Change { public string Rel,Kind,Key,Owner; public byte[] Data; public byte[] TextDocument; }
 public class ModRule { public string Path; public int Priority; public bool Enabled; }
 public static class Engine {
  public static string BuildId(){return "BURST_V0.2_RAR_FALLBACK_CAT_OVERLAY";}
  static string Root, Mods, Cache, LogPath;
  static Dictionary<string,List<Change>> edits = new Dictionary<string,List<Change>>(StringComparer.OrdinalIgnoreCase);
  static Dictionary<string,byte[]> baselines = new Dictionary<string,byte[]>(StringComparer.OrdinalIgnoreCase);
  static Dictionary<string,List<string>> index = new Dictionary<string,List<string>>(StringComparer.OrdinalIgnoreCase);
  static JavaScriptSerializer js = new JavaScriptSerializer { MaxJsonLength = 100000000, RecursionLimit = 150 };
  static int totalMods, resourceEdits, ignoredAssets, ignoredOptional;
  // Complete GameData files (.bin/.acb/.awb) are copied as streams to _override.
  // They are not parsed or executed, and can be much larger than CAT buffers.
  public class RawAsset { public string Rel, Owner, Archive, Entry, Source; public long Size; public int Order; }
  static Dictionary<string,RawAsset> rawAssets = new Dictionary<string,RawAsset>(StringComparer.OrdinalIgnoreCase);
  static List<RawAsset> pendingRaw = new List<RawAsset>();
  static Dictionary<string,int> editOrder = new Dictionary<string,int>(StringComparer.OrdinalIgnoreCase);
  static int currentOrder = 0;
  static string textPriorityMode="changes";
  // Opt-in: respect the game-side plbodyscl.bin edited by the original
  // SKEV Body Scales utility, even when a Nexus archive includes its own.
  // Never edits or runs the tool, nor edits GameData.
  const string BodyScalesRel="GameData/Binary/Param/Player/plbodyscl.bin";
  static bool preferGameBodyScales=false;
  static bool UseGameBodyScales(string rel){
    return false && preferGameBodyScales && rel.Equals(BodyScalesRel,StringComparison.OrdinalIgnoreCase)
      && File.Exists(Path.Combine(Root,BodyScalesRel.Replace('/',Path.DirectorySeparatorChar)));
  }

  // V5.21 - exact exclusions only, configured in the manager; never guesses ZIP paths.
  static HashSet<string> disabledFiles=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
  static Dictionary<string,HashSet<string>> disabledMembers=new Dictionary<string,HashSet<string>>(StringComparer.OrdinalIgnoreCase);
  static bool DisabledMember(string owner,string entry){
    HashSet<string> entries;
    return disabledMembers.TryGetValue(owner,out entries)&&entries.Contains(entry);
  }
  static void ReadPreferences(){
    disabledFiles.Clear();disabledMembers.Clear();
    string cfg=Path.Combine(Mods,"modload_preferences.json");
    if(!File.Exists(cfg))return;
    try {
      var data=Obj(js.DeserializeObject(File.ReadAllText(cfg,Encoding.UTF8)));
      object list;
      if(data.TryGetValue("excluded_files",out list))foreach(var v in Arr(list))disabledFiles.Add(Safe(S(v)));
      if(data.TryGetValue("excluded_entries",out list))foreach(var v in Arr(list)){
        var row=Obj(v);string arch=Safe(S(Get(row,"archive"))),entry=Safe(S(Get(row,"entry")));
        HashSet<string> entries;
        if(!disabledMembers.TryGetValue(arch,out entries)){
          entries=new HashSet<string>(StringComparer.OrdinalIgnoreCase);disabledMembers[arch]=entries;
        }
        entries.Add(entry);
      }
      Log("OPCOES_CARREGADAS | arquivos_desativados="+disabledFiles.Count+" | entradas_desativadas="+disabledMembers.Values.Sum(x=>x.Count));
    } catch(Exception ex){
      disabledFiles.Clear();disabledMembers.Clear();
      Log("OPCOES_INVALIDAS | filtros ignorados; "+ex.Message);
    }
  }
  static string ArchiveTemp;
  static void Require(bool ok,string message){if(!ok)throw new ModError(message);}
  public static string Sha(byte[] b) { using(var s=SHA256.Create()) return BitConverter.ToString(s.ComputeHash(b)).Replace("-","").ToLowerInvariant(); }
  static byte[] Cut(byte[] b,int p,int len){Require(p>=0&&len>=0&&p<=b.Length-len,"Limites de arquivo invalidos");var x=new byte[len];Buffer.BlockCopy(b,p,x,0,len);return x;}
  static bool Eq(byte[]a,byte[]b){return a.Length==b.Length&&a.SequenceEqual(b);}
  static int U(byte[]b,int o){Require(o>=0&&o<=b.Length-4,"Campo u32 invalido");uint u=BitConverter.ToUInt32(b,o);Require(u<=int.MaxValue,"Campo u32 acima de 2GiB");return (int)u;}
  static ulong U64(byte[] b,int o){Require(o>=0&&o<=b.Length-8,"Campo u64 invalido");return BitConverter.ToUInt64(b,o);}
  static void Set(byte[]b,int o,int n){Require(n>=0&&o>=0&&o<=b.Length-4,"Gravacao u32 invalida");Buffer.BlockCopy(BitConverter.GetBytes(n),0,b,o,4);}
  static void AddBytes(Stream stream,byte[]b){stream.Write(b,0,b.Length);}
  static byte[] Concat(byte[] a,byte[]b){var c=new byte[a.Length+b.Length];Buffer.BlockCopy(a,0,c,0,a.Length);Buffer.BlockCopy(b,0,c,a.Length,b.Length);return c;}
  static string S(object x){return Convert.ToString(x,System.Globalization.CultureInfo.InvariantCulture);}
  static int I(object x){return Convert.ToInt32(x,System.Globalization.CultureInfo.InvariantCulture);}
  static Dictionary<string,object> Obj(object x){var o=x as Dictionary<string,object>;Require(o!=null,"Objeto JSON invalido");return o;}
  static object[] Arr(object x){var a=x as object[];Require(a!=null,"Array JSON invalido");return a;}
  static object Get(Dictionary<string,object> d,string k){Require(d.ContainsKey(k),"Campo ausente no JSON: "+k);return d[k];}
  static string Safe(string rel){
    Require(!String.IsNullOrWhiteSpace(rel),"Caminho vazio");string p=rel.Replace('\\','/');
    Require(!p.StartsWith("/")&&!p.Contains(":")&&!p.Contains("//")&&!p.Contains("\0"),"Caminho perigoso: "+rel);
    foreach(string x in p.Split('/'))Require(x!=""&&x!="."&&x!="..","Caminho relativo inseguro: "+rel);
    return p;
  }
  static bool RawExtension(string p){
    return p.EndsWith(".bin",StringComparison.OrdinalIgnoreCase)||
      p.EndsWith(".awb",StringComparison.OrdinalIgnoreCase)||
      p.EndsWith(".acb",StringComparison.OrdinalIgnoreCase);
  }
  static string ResolveRawTarget(string hint){
    // For Nexus drag/drop ZIPs, retain the path under the LAST GameData folder,
    // even when the archive has wrapper folders (e.g. SuperSonico/GameData/Sound/x.awb).
    string p=Safe(hint),g=p,mark="GameData/";
    int at=-1,seek=0;
    while(seek<p.Length){
      int next=p.IndexOf(mark,seek,StringComparison.OrdinalIgnoreCase);
      if(next<0)break;
      if(next==0||p[next-1]=='/')at=next;
      seek=next+mark.Length;
    }
    if(at>=0){
      g=p.Substring(at);
      string full=Path.GetFullPath(Path.Combine(Root,g.Replace('/',Path.DirectorySeparatorChar)));
      Require(full.StartsWith(Path.Combine(Root,"GameData")+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)
         &&File.Exists(full),"Arquivo de GameData nao encontrado: "+g);
      return full.Substring(Root.Length+1).Replace('\\','/');
    }
    // Accept archives rooted at Sound/... and similar if the suffix identifies
    // exactly one ORIGINAL game file. Never guess among ambiguous basenames.
    var matches=new List<string>();
    string suffix="/"+p;
    foreach(var rows in index.Values)foreach(string rel in rows)
      if(rel.Equals("GameData/"+p,StringComparison.OrdinalIgnoreCase)||
          rel.EndsWith(suffix,StringComparison.OrdinalIgnoreCase))matches.Add(rel);
    matches=matches.Distinct(StringComparer.OrdinalIgnoreCase).ToList();
    if(matches.Count==1)return matches[0];
    string name=Path.GetFileName(p);
    Require(index.ContainsKey(name)&&index[name].Count==1,
      "Destino binario ausente/ambiguo: "+p+" (inclua GameData/... no ZIP)");
    return index[name][0];
  }
  static void QueueRaw(string hint,string source,string entry,long size,string owner){
    Require(RawExtension(hint),"Extensao binaria inesperada: "+hint);
    Require(size>=0 && size<=8L*1024*1024*1024,"Arquivo grande demais (limite 8GiB): "+hint);
    string rel=ResolveRawTarget(hint);
    Require(RawExtension(rel),"Destino nao e bin/acb/awb: "+rel);
    pendingRaw.Add(new RawAsset{Rel=rel,Source=source,Archive=entry==null?null:source,
      Entry=entry,Size=size,Owner=owner,Order=currentOrder});
    Log("RAW_ENCONTRADO | "+owner+" | "+hint+" => "+rel+" | "+size+" bytes");
  }
  static void CommitRaw(){
    foreach(var raw in pendingRaw){
      RawAsset prior;
      if(rawAssets.TryGetValue(raw.Rel,out prior))
        Log("CONFLITO_PRIORIDADE_ARQUIVO | "+raw.Rel+" | perdedor="+prior.Owner+" | vencedor="+raw.Owner);
      rawAssets[raw.Rel]=raw;
    }
    pendingRaw.Clear();
  }
  static void WriteRaw(RawAsset raw,string dest){
    long copied=0;
    using(var output=new FileStream(dest,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
      if(raw.Entry==null){
        using(var input=File.OpenRead(raw.Source))copied=StreamTo(input,output,raw.Size);
      }else{
        using(var input=File.OpenRead(raw.Archive))using(var zip=new ZipArchive(input,ZipArchiveMode.Read)){
          ZipArchiveEntry item;
          var entries=ZipIndex(zip);
          Require(entries.TryGetValue(raw.Entry,out item),"Arquivo interno ZIP ausente: "+raw.Entry);
          Require(item.Length==raw.Size,"Arquivo ZIP mudou apos analise: "+raw.Entry);
          using(var body=item.Open())copied=StreamTo(body,output,raw.Size);
        }
      }
    }
    Require(copied==raw.Size,"Arquivo mod truncado: "+raw.Rel);
  }
  static long StreamTo(Stream input,Stream output,long expected){
    byte[] b=new byte[1024*1024];long total=0;int n;
    while((n=input.Read(b,0,b.Length))>0){
      total+=n;Require(total<=expected,"Arquivo binario excede o tamanho declarado");
      output.Write(b,0,n);
    }
    return total;
  }
  // Recognize wrapped Nexus archives with a complete GameData path.
  // Never guess a CAT's destination by basename when its GameData path is present.
  static string Target(string hint){
    hint=Safe(hint);string test=hint,mark="GameData/";
    int at=-1,seek=0;
    while(seek<test.Length){
      int next=test.IndexOf(mark,seek,StringComparison.OrdinalIgnoreCase);
      if(next<0)break;
      if(next==0||test[next-1]=='/')at=next;
      seek=next+mark.Length;
    }
    if(at>=0)test=test.Substring(at);
    if(test.StartsWith("GameData/",StringComparison.OrdinalIgnoreCase)){
      string full=Path.GetFullPath(Path.Combine(Root,test.Replace('/',Path.DirectorySeparatorChar)));
      Require(full.StartsWith(Path.Combine(Root,"GameData")+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)&&File.Exists(full),"CAT original nao encontrado: "+hint);
      return full.Substring(Root.Length+1).Replace('\\','/');
    }
    string name=Path.GetFileName(test);
    Require(index.ContainsKey(name)&&index[name].Count==1,"Nome CAT ambiguo ou ausente: "+name+" (use GameData/...)");
    return index[name][0];
  }
  static byte[] Base(string rel){byte[] b;if(!baselines.TryGetValue(rel,out b)){
    string path=Path.Combine(Root,rel.Replace('/',Path.DirectorySeparatorChar));
    Require(File.Exists(path),"Original ausente: "+rel);
    var n=new FileInfo(path).Length;Require(n<=1024L*1024*1024,"CAT original grande demais: "+rel);
    b=File.ReadAllBytes(path);baselines[rel]=b;
  }return b;}
  static string KeyN(int i){return "#"+i.ToString("D4");}
  static bool ParseDDS(byte[]b,int p,out Dds info){
    info=null;if(p<0||p>b.Length-128||b[p]!='D'||b[p+1]!='D'||b[p+2]!='S'||b[p+3]!=' '||U(b,p+4)!=124||U(b,p+76)!=32)return false;
    int h=U(b,p+12),w=U(b,p+16),m=U(b,p+28);if(m==0)m=1;
    if(h<1||w<1||h>16384||w>16384||m>15)return false;
    string f=Encoding.ASCII.GetString(b,p+84,4);int blk=(f=="DXT1")?8:(f=="DXT3"||f=="DXT5")?16:0;
    if(blk==0)return false;long length=128;
    for(int l=0;l<m;l++){long ww=Math.Max(1,w>>l),hh=Math.Max(1,h>>l);length+=((ww+3)/4)*((hh+3)/4)*blk;}
    if(length>b.Length-p||length>int.MaxValue)return false;
    info=new Dds{At=p,Len=(int)length,W=w,H=h,Mips=m,Fmt=f};return true;
  }
  static List<Dds> Scan(byte[]b){var a=new List<Dds>();for(int p=0;p<=b.Length-128;){
    if(b[p]=='D'&&b[p+1]=='D'&&b[p+2]=='S'&&b[p+3]==' '){Dds x;if(ParseDDS(b,p,out x)){x.Key=KeyN(a.Count);a.Add(x);p+=x.Len;Require(a.Count<2048,"DDS demais");continue;}}
    p++;
  }return a;}
  static List<Leaf> Hier(byte[]b){
    var leaves=new List<Leaf>();
    for(int a=0;a<=b.Length-0x400;a+=4){
      if(U(b,a)!=1||U(b,a+4)!=1||U(b,a+8)!=0||U(b,a+12)!=0x100)continue;
      int sub=a+0x100;
      if(U(b,sub)!=0||U(b,sub+4)!=2||U(b,sub+12)!=0x100)continue;
      int pad=U(b,sub+0x18),exact=U(b,sub+0x1c),stop=U(b,sub+0x20);
      if(exact<3||exact>65536||pad<0x100||pad>65536||exact>pad||sub+pad>b.Length-12)continue;
      int t=sub+pad;if(U(b,t+4)>1024||U(b,t+4)<1)continue;
      int n=U(b,t+4),tlen=U(b,t),stop2=U(b,t+8);
      if(stop!=stop2||tlen<12+4*n||tlen>12+4*n+4096)continue;
      int data=t+tlen,ext=a+0x100+U(b,a+0x10);
      if(data+stop>ext||ext>b.Length||a+0x200+exact>t||a+0x200+exact>b.Length)continue;
      byte[] namesraw=Cut(b,a+0x200,exact);
      string names=Encoding.ASCII.GetString(namesraw);
      if(!names.EndsWith(",\r\n"))continue;
      string[] keys=names.Substring(0,names.Length-3).Split(new[]{",\r\n"},StringSplitOptions.None);
      if(keys.Length!=n||keys.Distinct().Count()!=n)continue;
      var leaf=new Leaf{At=a,End=ext,Table=t,Data=data,Stop=stop};bool valid=true;int prev=-1;
      for(int i=0;i<n;i++){
        int off=U(b,t+12+4*i),next=i+1<n?U(b,t+12+4*(i+1)):stop;
        if(off<0||off<=prev||next<=off||next>stop){valid=false;break;}
        int st=data+off;Dds d;if(!ParseDDS(b,st,out d)||d.Len>next-off){valid=false;break;}
        for(int j=st+d.Len;j<data+next;j++)if(b[j]!=0){valid=false;break;}
        if(!valid)break;d.Key=keys[i];d.Span=next-off;d.Leaf=leaves.Count;leaf.Tex.Add(d);prev=off;
      }
      if(!valid)continue;
      for(int j=data+stop;j<ext;j++)if(b[j]!=0){valid=false;break;}
      if(!valid)continue;
      leaves.Add(leaf);a=ext-4;
    }
    if(leaves.Count!=2||leaves[0].Tex.Count!=4||leaves[1].Tex.Count!=16||leaves[0].End!=leaves[1].At)throw new ModError("CAT Playable nao e hierarquia 4+16 validada");
    int par=leaves[0].At-0x200;Require(par>=0x400&&leaves[0].At>=0x200,"Pai CAT nao identificado");
    var face=leaves[0];var skin=leaves[1];
    var check=new Dictionary<int,int>{{0x10,b.Length-0x100},{0x128,b.Length-par},{par+0x10,b.Length-(par+0x100)},
      {par+0x118,skin.At-(par+0x100)},{par+0x11c,skin.At-(par+0x200)},{par+0x120,b.Length-skin.At},
      {face.At+0x10,skin.At-(face.At+0x100)},{face.At+0x120,face.Stop},
      {skin.At+0x10,b.Length-(skin.At+0x100)},{skin.At+0x120,skin.Stop}};
    foreach(var kv in check)Require(U(b,kv.Key)==kv.Value,"Campo de hierarquia divergente em 0x"+kv.Key.ToString("X"));
    var all=leaves.SelectMany(x=>x.Tex).ToList();Require(all.Select(x=>x.Key).Distinct().Count()==20,"Nomes duplicados");
    var scans=Scan(b);Require(scans.Count==20&&scans.Select(x=>x.At).SequenceEqual(all.Select(x=>x.At)),"DDS fora do indice");
    return leaves;
  }
  static byte[] RebuildHier(byte[]src,Dictionary<string,byte[]> changes){
    var leaves=Hier(src);var all=leaves.SelectMany(x=>x.Tex).ToDictionary(x=>x.Key);
    foreach(var kv in changes){
      Require(all.ContainsKey(kv.Key),"Nome DDS inexistente: "+kv.Key);var old=all[kv.Key];Dds d;
      Require(ParseDDS(kv.Value,0,out d)&&d.Len==kv.Value.Length&&d.Fmt==old.Fmt&&d.Mips==old.Mips&&
        d.W>=old.W&&d.H>=old.H&&(long)d.W*old.H==(long)d.H*old.W,"DDS incompatível: "+kv.Key);
    }
    var parts=new List<byte[]>();var deltas=new List<int>();
    foreach(Leaf leaf in leaves){
      byte[] hdr=Cut(src,leaf.At,leaf.Data-leaf.At);
      var body=new MemoryStream();int i=0;
      foreach(Dds d in leaf.Tex){
        Set(hdr,leaf.Table-leaf.At+12+4*i,(int)body.Length);i++;
        byte[] replacement=changes.ContainsKey(d.Key)?changes[d.Key]:Cut(src,d.At,d.Len);
        AddBytes(body,replacement);
        if(d.Span>d.Len)AddBytes(body,Cut(src,d.At+d.Len,d.Span-d.Len));
      }
      int delta=(int)body.Length-leaf.Stop;deltas.Add(delta);
      Set(hdr,0x10,U(src,leaf.At+0x10)+delta);Set(hdr,0x120,U(src,leaf.At+0x120)+delta);
      Set(hdr,leaf.Table-leaf.At+8,(int)body.Length);
      var member=Concat(hdr,body.ToArray());
      if(leaf.End>leaf.Data+leaf.Stop)member=Concat(member,Cut(src,leaf.Data+leaf.Stop,leaf.End-leaf.Data-leaf.Stop));
      parts.Add(member);
    }
    byte[] head=Cut(src,0,leaves[0].At);int parent=leaves[0].At-0x200,total=deltas.Sum();
    foreach(var kv in new[]{new[]{0x10,total},new[]{0x128,total},new[]{parent+0x10,total},
        new[]{parent+0x118,deltas[0]},new[]{parent+0x11c,deltas[0]},new[]{parent+0x120,deltas[1]}})
        Set(head,kv[0],U(src,kv[0])+kv[1]);
    byte[] result=Concat(Concat(head,parts[0]),parts[1]);Require(result.Length<1024*1024*1024,"CAT reconstruido acima de 1GiB");
    var check=Hier(result);var outmap=check.SelectMany(x=>x.Tex).ToDictionary(x=>x.Key);
    foreach(var d in all.Values){var dst=outmap[d.Key];byte[] want=changes.ContainsKey(d.Key)?changes[d.Key]:Cut(src,d.At,d.Len);
      Require(Eq(Cut(result,dst.At,dst.Len),want),"DDS reconstruida divergiu: "+d.Key);}
    return result;
  }
  static byte[] RebuildFixed(byte[]src,Dictionary<string,byte[]> changes){
    var t=Scan(src);byte[] dst=Cut(src,0,src.Length);
    foreach(var c in changes){
      int n = -1;
      bool parsedIndex = c.Key.StartsWith("#") && Int32.TryParse(c.Key.Substring(1),out n);
      Require(parsedIndex && n>=0 && n<t.Count,"Indice DDS invalido");
      Dds orig=t[n],meta;Require(ParseDDS(c.Value,0,out meta)&&meta.Len==c.Value.Length&&orig.Len==meta.Len&&orig.Fmt==meta.Fmt&&orig.W==meta.W&&orig.H==meta.H&&orig.Mips==meta.Mips,"DDS fixa incompatível "+c.Key);
      Buffer.BlockCopy(c.Value,0,dst,orig.At,c.Value.Length);
    }return dst;
  }
  static TextCatalog ReadText(byte[]b,bool adv,int[] known){
    int bas=U(b,12);Require(b.Length>112&&U(b,0)==1&&U(b,4)==1&&bas==(adv?0x20:0x40),"CAT de texto desconhecido");
    int n=U(b,bas+4);Require(n==(adv?7:47),"Numero de secoes do CAT divergente");
    int tab=bas+0x14,sizes=tab+4*n;
    int header=bas+U(b,tab);Require(header<=b.Length&&sizes+4*n<=header,"Cabecalho textual invalido");
    var ret=new TextCatalog{Base=bas,Table=tab,SizeTable=sizes,Prefix=Cut(b,0,header),Align=adv?16:64};
    for(int i=0;i<n;i++){
      int st=bas+U(b,tab+4*i),en=i+1<n?bas+U(b,tab+4*(i+1)):b.Length,used=U(b,sizes+4*i);
      Require(st>=header&&en>st&&en<=b.Length&&used<=en-st,"Secao de texto fora dos limites");
      if(i>0)Require(st>=ret.Sections[i-1].End,"Secoes sobrepostas");
      var section=new TextSection{Start=st,End=en,Used=used};ret.Sections.Add(section);
      if(!adv){
        int count=0,min=used;
        if(known!=null)count=known[i];
        else {while(count*12<min){
          int pos=st+12*count;Require(pos+12<=st+used,"Tabela TEXT truncada");
          int off=U(b,pos+8);
          if(off<12||off>=used||off<count*12+12)break;
          min=Math.Min(min,off);count++;
          Require(count<40000,"Textos demais");
        }}
        Require(count>0&&count<40000,"TEXT sem registros");
        for(int k=0;k<count;k++){
          int p=st+k*12;ulong uid=U64(b,p);int rel=U(b,p+8);
          Require(rel>=count*12&&rel<used,"Ponteiro TEXT invalido");
          AddTextEntry(b,ret,section,i,k,p+8,st+rel,uid.ToString("X16"));
        }
      } else {
        byte[] part=Cut(b,st,used);string latin=Encoding.GetEncoding(28591).GetString(part);
        var matches=Regex.Matches(latin,@"(?:[a-z]{2}[0-9]{2}|[0-9]{2})_(?:dm|nv|tk)_[0-9]{5}\x00");
        Require(matches.Count>0,"ADV sem IDs");int j=0;
        foreach(Match m in matches){int pointer=st+m.Index-4;Require(pointer>=st,"ID ADV inválido");int rel=U(b,pointer);
          Require(rel>m.Index+m.Length&&rel<used,"Ponteiro ADV invalido");
          AddTextEntry(b,ret,section,i,j++,pointer,st+rel,m.Value.TrimEnd('\0'));
        }
      }
    }
    return ret;
  }
  static void AddTextEntry(byte[]b,TextCatalog cat,TextSection sec,int section,int ordinal,int ptr,int text,string label){
    int end=text;while(end<sec.Start+sec.Used&&b[end]!=0)end++;
    Require(end<sec.Start+sec.Used,"Texto sem NUL");string value=new UTF8Encoding(false,true).GetString(b,text,end-text).TrimEnd(' ');
    string key=section.ToString("D2")+":"+ordinal.ToString("D5");
    var e=new TextEntry{Key=key,Label=label,Value=value,Section=section,Capacity=end-text,TextAt=text,PointerAt=ptr};
    Require(!cat.Entries.ContainsKey(key),"Chave de texto duplicada");cat.Entries[key]=e;sec.Entries.Add(e);
  }
  static int[] Counts(TextCatalog c){return c.Sections.Select(x=>x.Entries.Count).ToArray();}
  static void ValidateText(string old,string value){
    Require(value.IndexOf('\0')<0&&value.IndexOf('\r')<0,"Texto com caracteres proibidos");
    var regex=new Regex(@"<[^<>\r\n]{1,180}>|\[[▽◇]\]");
    var a=regex.Matches(old).Cast<Match>().Select(x=>x.Value);
    var b=regex.Matches(value).Cast<Match>().Select(x=>x.Value);
    Require(a.SequenceEqual(b),"Comandos internos do texto divergentes");
  }
  static byte[] RebuildText(byte[]src,bool adv,Dictionary<string,byte[]> changes,int[] known=null){
    var cat=ReadText(src,adv,known);var converted=new Dictionary<string,string>();
    foreach(var kv in changes){Require(cat.Entries.ContainsKey(kv.Key),"Registro nao existe: "+kv.Key);
      string v=new UTF8Encoding(false,true).GetString(kv.Value);ValidateText(cat.Entries[kv.Key].Value,v);converted[kv.Key]=v;}
    var pieces=new List<byte[]>();var lengths=new List<int>();
    foreach(var sec in cat.Sections){
      var part=new List<byte>(Cut(src,sec.Start,sec.Used));
      foreach(var e in sec.Entries){string v;if(!converted.TryGetValue(e.Key,out v)||v==e.Value)continue;
        byte[] data=Encoding.UTF8.GetBytes(v);int t=e.TextAt-sec.Start;
        if(data.Length<=e.Capacity){
          for(int j=0;j<data.Length;j++)part[t+j]=data[j];
          for(int j=data.Length;j<e.Capacity;j++)part[t+j]=32;
        }else{
          int newptr=part.Count;part.AddRange(data);part.Add(0);
          byte[] num=BitConverter.GetBytes(newptr);int ptr=e.PointerAt-sec.Start;
          for(int j=0;j<4;j++)part[ptr+j]=num[j];
        }
      }
      int used=part.Count; // old used when unchanged
      while(part.Count%cat.Align!=0)part.Add(0);
      pieces.Add(part.ToArray());lengths.Add(used);
    }
    byte[] head=Cut(cat.Prefix,0,cat.Prefix.Length);int pos=head.Length;
    for(int i=0;i<cat.Sections.Count;i++){
      Set(head,cat.Table+4*i,pos-cat.Base);Set(head,cat.SizeTable+4*i,lengths[i]);pos+=pieces[i].Length;
    }
    Set(head,0x10,pos-cat.Base);
    using(var m=new MemoryStream()){AddBytes(m,head);foreach(var x in pieces)AddBytes(m,x);byte[] outb=m.ToArray();
      var verify=ReadText(outb,adv,adv?null:Counts(cat));
      Require(verify.Entries.Count==cat.Entries.Count,"Registros perdidos na remontagem");
      foreach(var e in cat.Entries){string want=converted.ContainsKey(e.Key)?converted[e.Key]:e.Value.Value;
        Require(verify.Entries.ContainsKey(e.Key)&&verify.Entries[e.Key].Label==e.Value.Label&&verify.Entries[e.Key].Value==want,"Texto reconstruido divergente: "+e.Key);}
      return outb;
    }
  }
  static string DetectKind(string rel,byte[] original,byte[] modified){
    if(rel.EndsWith("TEXT_E.cat",StringComparison.OrdinalIgnoreCase))return "estival-text";
    if(rel.EndsWith("AdvTextE.cat",StringComparison.OrdinalIgnoreCase))return "estival-adv";
    try{Hier(original);Hier(modified);return "estival-dds";}catch{}
    return "fixed-dds";
  }
  static void DiffCatKnown(string rel,byte[] modified,string owner){
    byte[] original=Base(rel);if(Eq(original,modified))return;
    string kind=DetectKind(rel,original,modified);
    if(kind=="estival-text"||kind=="estival-adv"){
      bool adv=kind=="estival-adv";var a=ReadText(original,adv,null);var b=ReadText(modified,adv,adv?null:Counts(a));
      Require(a.Entries.Count==b.Entries.Count,"IDs textuais divergentes: "+rel);
      var delta=new Dictionary<string,byte[]>();
      foreach(var x in a.Entries){Require(b.Entries.ContainsKey(x.Key)&&x.Value.Label==b.Entries[x.Key].Label,"ID de texto divergente: "+x.Key);
        if(x.Value.Value!=b.Entries[x.Key].Value)delta[x.Key]=Encoding.UTF8.GetBytes(b.Entries[x.Key].Value);}
      // Mods terceiros podem reconstruir a tabela de strings com outro padding,
      // tamanho e offsets. Nao exigir igualdade byte a byte com nosso serializador.
      // Comparar IDs e conteudo por registro; manter o CAT original do proprio mod
      // disponivel como base de composicao para preservar seu layout.
      if(delta.Count==0){Log("TEXT_SEM_ALTERACOES_REGISTROS | "+rel+" | "+owner);return;}
      int first=edits.ContainsKey(rel)?edits[rel].Count:0;
      foreach(var v in delta)Push(rel,kind,v.Key,v.Value,owner);
      edits[rel][first].TextDocument=modified;
      Log("TEXT_SEMANTICO | "+rel+" | "+owner+" | registros_modificados="+delta.Count+
          " | tamanho_original="+original.Length+" | tamanho_modificado="+modified.Length);
      return;
    }
    if(kind=="estival-dds"){
      var a=Hier(original).SelectMany(x=>x.Tex).ToDictionary(x=>x.Key);
      var b=Hier(modified).SelectMany(x=>x.Tex).ToDictionary(x=>x.Key);
      Require(a.Keys.OrderBy(x=>x).SequenceEqual(b.Keys.OrderBy(x=>x)),"Nomes DDS divergentes");
      var delta=new Dictionary<string,byte[]>();
      foreach(var x in a){byte[] old=Cut(original,x.Value.At,x.Value.Len),newb=Cut(modified,b[x.Key].At,b[x.Key].Len);
        if(!Eq(old,newb))delta[x.Key]=newb;}
      Require(delta.Count>0&&Eq(RebuildHier(original,delta),modified),"CAT com mudanças desconhecidas fora das DDS indexadas: "+rel);
      foreach(var v in delta)Push(rel,kind,v.Key,v.Value,owner);return;
    }
    var oldscan=Scan(original);var newscan=Scan(modified);
    Require(oldscan.Count>0&&oldscan.Count==newscan.Count&&original.Length==modified.Length,"CAT desconhecido ou alterações de tamanho não suportadas: "+rel);
    var changes=new Dictionary<string,byte[]>();
    for(int i=0;i<oldscan.Count;i++){
      Dds o=oldscan[i],n=newscan[i];Require(o.At==n.At&&o.Len==n.Len&&o.Fmt==n.Fmt&&o.W==n.W&&o.H==n.H&&o.Mips==n.Mips,"DDS incompatíveis: "+rel);
      byte[] old=Cut(original,o.At,o.Len),now=Cut(modified,n.At,n.Len);
      if(!Eq(old,now))changes[KeyN(i)]=now;
    }
    Require(changes.Count>0&&Eq(RebuildFixed(original,changes),modified),"CAT com alterações fora de DDS validadas: "+rel);
    foreach(var x in changes)Push(rel,"fixed-dds",x.Key,x.Value,owner);
  }
  // Aceita CAT de qualquer familia sem supor a estrutura dos indices.
  // Prioridade: semantica conhecida > alteracoes byte a byte (tamanho igual) > overlay exclusivo (tamanho diferente).
  static bool IsBurstText(string rel){
    string p=rel.Replace('\\','/');
    return p.Equals("GameData/Localize/EN/Binary/Adv/AdvText.cat",StringComparison.OrdinalIgnoreCase)||
      p.Equals("GameData/Localize/EN/Binary/Text/EN.cat",StringComparison.OrdinalIgnoreCase)||
      p.Equals("GameData/Localize/EN/Binary/Text/Sub.cat",StringComparison.OrdinalIgnoreCase);
  }
  static void DiffCat(string rel,byte[] modified,string owner){
    byte[] original=Base(rel);
    if(Eq(original,modified)){Log("IDENTICO | "+owner+" => "+rel);return;}
    if(IsBurstText(rel)){
      Push(rel,"file","$file",modified,owner);
      Log("BURST_TEXT_INTEGRAL | "+rel+" | sem mesclagem de registros nesta versao | prioridade por pacote "+owner);
      return;
    }
    try { DiffCatKnown(rel,modified,owner);return; }
    catch(ModError e){
      Log("PERFIL_NAO_APLICAVEL | "+rel+" | "+e.Message);
      // Nunca substituir um TEXT completo por fallback de bytes: isso apagaria
      // a traducao e as alteracoes semanticas de outros mods.
      if(rel.EndsWith("TEXT_E.cat",StringComparison.OrdinalIgnoreCase)||
         rel.EndsWith("AdvTextE.cat",StringComparison.OrdinalIgnoreCase))
        throw new ModError("TEXT_NAO_MESCLAVEL: "+rel+" | "+e.Message);
    }
    if(original.Length==modified.Length){
      int diffs=0;for(int i=0;i<original.Length;i++)if(original[i]!=modified[i])diffs++;
      Require(diffs>0,"Sem alteracoes binárias");
      // O CAT completo ja veio do mod do usuario; somente bytes realmente diferentes vao para o resultado.
      Push(rel,"binary-diff","$bytes",modified,owner);
      Log("FALLBACK_BYTES | "+rel+" | "+diffs+" bytes alterados; estrutura desconhecida, mescla experimental");
    } else {
      // Nao tentar recalcular offsets de formatos desconhecidos: o arquivo do mod e redirecionado como esta.
      // Dois mods distintos para esse CAT serao bloqueados por conflito na fase de composicao.
      Push(rel,"file","$file",modified,owner);
      Log("FALLBACK_INTEGRAL | "+rel+" | base="+original.Length+" mod="+modified.Length+
          " | formato/tamanho nao suportado; apenas um mod diferente por CAT");
    }
  }
  static void Push(string rel,string kind,string key,byte[]data,string owner){
    if(!edits.ContainsKey(rel))edits[rel]=new List<Change>();
    edits[rel].Add(new Change{Rel=rel,Kind=kind,Key=key,Data=data,Owner=owner});
    editOrder[rel]=currentOrder;resourceEdits++;
  }
  static byte[] SourceResource(string rel,string kind,string key){
    byte[] src=Base(rel);
    if(kind=="file")return src;
    if(kind=="estival-text"||kind=="estival-adv"){
      var t=ReadText(src,kind=="estival-adv"||rel.EndsWith("AdvTextE.cat",StringComparison.OrdinalIgnoreCase),null);
      Require(t.Entries.ContainsKey(key),"Texto original nao encontrado: "+key);
      return Encoding.UTF8.GetBytes(t.Entries[key].Value);
    }
    if(kind=="estival-dds"){
      Dds d=Hier(src).SelectMany(x=>x.Tex).FirstOrDefault(x=>x.Key==key);
      Require(d!=null,"DDS interna ausente: "+key);return Cut(src,d.At,d.Len);
    }
    if(kind=="fixed-dds"){
      int n = -1;
      bool parsedIndex = key.StartsWith("#") && Int32.TryParse(key.Substring(1),out n);
      Require(parsedIndex,"Indice DDS invalido");
      var a=Scan(src);Require(n>=0&&n<a.Count,"Indice DDS fora do CAT");return Cut(src,a[n].At,a[n].Len);
    }
    throw new ModError("Tipo desconhecido: "+kind);
  }
  static byte[] DecodePatch(byte[]src,byte[] patch){
    Require(patch.Length>=13&&Encoding.ASCII.GetString(patch,0,4)=="SKD2","Patch SDP invalido");
    char mode=(char)patch[4];ulong outputLength=BitConverter.ToUInt64(patch,5);
    Require(outputLength<=1024UL*1024*1024,"Patch excede 1GiB");int expected=(int)outputLength,p=13;
    if(mode=='X'){
      Require(src.Length==expected,"SDP XOR tem tamanho divergente");byte[] output=Cut(src,0,src.Length);
      while(p<patch.Length){Require(p+13<=patch.Length&&patch[p++]=='X',"SDP XOR truncado");
        long off=BitConverter.ToInt64(patch,p);p+=8;int count=BitConverter.ToInt32(patch,p);p+=4;
        Require(off>=0&&count>=0&&off+count<=output.Length&&p+count<=patch.Length,"SDP XOR fora dos limites");
        for(int i=0;i<count;i++)output[(int)off+i]^=patch[p+i];p+=count;
      }return output;
    }
    Require(mode=='C',"Modo SDP desconhecido");using(var dst=new MemoryStream()){
      while(p<patch.Length){byte op=patch[p++];
        if(op=='C'){
          Require(p+12<=patch.Length,"SDP COPY truncado");long from=BitConverter.ToInt64(patch,p);p+=8;int size=BitConverter.ToInt32(patch,p);p+=4;
          Require(from>=0&&size>=0&&from+size<=src.Length&&dst.Length+size<=expected,"SDP COPY inválido");dst.Write(src,(int)from,size);
        } else if(op=='A'){
          Require(p+4<=patch.Length,"SDP ADD truncado");int size=BitConverter.ToInt32(patch,p);p+=4;
          Require(size>=0&&p+size<=patch.Length&&dst.Length+size<=expected,"SDP ADD invalido");dst.Write(patch,p,size);p+=size;
        } else throw new ModError("Operacao SDP desconhecida");
      }
      Require(dst.Length==expected,"SDP tamanho final errado");return dst.ToArray();
    }
  }
  static Dictionary<string,ZipArchiveEntry> ZipIndex(ZipArchive zip){
    var d=new Dictionary<string,ZipArchiveEntry>(StringComparer.OrdinalIgnoreCase);long total=0;
    foreach(var x in zip.Entries){if(String.IsNullOrEmpty(x.Name))continue;
      string name=Safe(x.FullName);Require(!d.ContainsKey(name),"ZIP com arquivos repetidos");
      Require(x.Length<=8L*1024*1024*1024&&x.CompressedLength<=8L*1024*1024*1024,"ZIP com entrada excessiva (>8GiB)");
      total+=x.Length;Require(total<=16L*1024*1024*1024,"ZIP expandido acima de 16GiB");d[name]=x;
    }Require(d.Count<=20000,"ZIP com entradas demais");return d;
  }
  static byte[] ReadZip(Dictionary<string,ZipArchiveEntry> entries,string path){
    string p=Safe(path);Require(entries.ContainsKey(p),"Arquivo ZIP ausente: "+p);
    using(var f=entries[p].Open())using(var mem=new MemoryStream()){
      byte[] buf=new byte[65536];long total=0;int n;
      while((n=f.Read(buf,0,buf.Length))>0){total+=n;Require(total<=1024L*1024*1024,"ZIP extraiu dados acima do limite");mem.Write(buf,0,n);}
      Require(total==entries[p].Length,"Entrada ZIP truncada");return mem.ToArray();
    }
  }
  static void DiffCandidate(string path,byte[] blob,string owner){
    string rel=Target(path);Require(rel.EndsWith(".cat",StringComparison.OrdinalIgnoreCase),"Somente CATs em mod bruto");
    DiffCat(rel,blob,owner);
  }
  static void ZipModload(Dictionary<string,ZipArchiveEntry> entries,string manifest,string owner){
    var m=Obj(js.DeserializeObject(Encoding.UTF8.GetString(ReadZip(entries,manifest))));
    Require(S(Get(m,"schema"))=="senran-modload-v1"&&S(Get(m,"game"))=="Burst Re:Newal","Manifesto ModLoad incorreto");
    foreach(object item in Arr(Get(m,"assets"))){var asset=Obj(item);string rel=Target(S(Get(asset,"path")));
      byte[] baseline=Base(rel);Require(Sha(baseline)==S(Get(asset,"cat_sha256")),"CAT original diferente para "+rel);
      string kind=S(Get(asset,"kind"));var changes=Obj(Get(asset,"changes"));
      foreach(var pair in changes){var val=Obj(pair.Value);string key=pair.Key;
        byte[] source=SourceResource(rel,kind,key);
        Require(Sha(source)==S(Get(val,"original_sha256")),"SHA de recurso original divergente: "+key);
        byte[] target=DecodePatch(source,ReadZip(entries,S(Get(val,"patch"))));
        Require(Sha(target)==S(Get(val,"target_sha256")),"SHA final divergente: "+key);
        if(!Eq(source,target))Push(rel,kind,key,target,owner);
      }
    }
  }

  // Novo formato publico: senran-modload-recursos-v1. Cada patch aponta a
  // uma entrada individual (DDS) ou a um delta completo (CAT de texto/fonte).
  // Nao contem CATs originais. Montamos arquivos completos SOMENTE em _override.
  static bool Yes(Dictionary<string,object> row,string key,bool fallback){
    object raw;
    if(!row.TryGetValue(key,out raw)||raw==null)return fallback;
    return Convert.ToBoolean(raw,System.Globalization.CultureInfo.InvariantCulture);
  }
  static void VerifyHash(byte[] data,string expected,string context){
    Require(!String.IsNullOrWhiteSpace(expected)&&Sha(data).Equals(expected,StringComparison.OrdinalIgnoreCase),
      "SHA256 divergente: "+context);
  }
  static string ResolveWholeOriginal(Dictionary<string,object> asset){
    string sourceHash=S(Get(asset,"source_sha256"));
    int sourceSize=I(Get(asset,"source_size"));
    foreach(object raw in Arr(Get(asset,"target_candidates"))){
      string rel=Safe(S(raw));
      if(!rel.StartsWith("GameData/",StringComparison.OrdinalIgnoreCase))continue;
      string full=Path.Combine(Root,rel.Replace('/',Path.DirectorySeparatorChar));
      if(!File.Exists(full))continue;
      byte[] candidate=Base(rel);
      if(candidate.Length==sourceSize&&Sha(candidate).Equals(sourceHash,StringComparison.OrdinalIgnoreCase))return rel;
    }
    // Localizacoes alternativas somente pelo nome *e* hash original exato.
    string name=Path.GetFileName(S(Get(asset,"target_name")));
    var found=new List<string>();
    if(index.ContainsKey(name))foreach(string rel in index[name]){
      byte[] candidate=Base(rel);
      if(candidate.Length==sourceSize&&Sha(candidate).Equals(sourceHash,StringComparison.OrdinalIgnoreCase))found.Add(rel);
    }
    Require(found.Count==1,"Base original ausente/divergente/ambigua para "+name+
      " (arquivo ja traduzido? restaure o GameData original e mantenha a traducao no modload)");
    return found[0];
  }
  static void ResourcesWholeFile(Dictionary<string,ZipArchiveEntry> entries,Dictionary<string,object> row,string owner){
    string rel=ResolveWholeOriginal(row);
    byte[] source=Base(rel);
    string patchName=S(Get(row,"patch"));
    byte[] patch=ReadZip(entries,patchName);
    VerifyHash(patch,S(Get(row,"patch_sha256")),patchName);
    Require(patch.Length>=5&&S(Get(row,"patch_mode")).Equals(((char)patch[4]).ToString(),StringComparison.Ordinal),
      "Modo SDP inesperado: "+patchName);
    byte[] newData=DecodePatch(source,patch);
    Require(newData.Length==I(Get(row,"target_size")),"Tamanho final divergente: "+rel);
    VerifyHash(newData,S(Get(row,"target_sha256")),rel);
    if(Eq(source,newData))return;
    if(rel.EndsWith(".cat",StringComparison.OrdinalIgnoreCase)&&
       !rel.EndsWith("tutorialE.cat",StringComparison.OrdinalIgnoreCase)){
      DiffCat(rel,newData,owner);
    }else{
      // Fontes e tutorial: delta aplicado a base com SHA exato.
      Push(rel,"file","$file",newData,owner);
    }
    Log("RECURSOS_ARQUIVO | "+rel+" | "+source.Length+" => "+newData.Length);
  }
  static void ResourcesDDS(Dictionary<string,ZipArchiveEntry> entries,Dictionary<string,object> asset,string owner){
    string rel=Safe(S(Get(asset,"target")));
    Require(rel.StartsWith("GameData/",StringComparison.OrdinalIgnoreCase)&&
      rel.EndsWith(".cat",StringComparison.OrdinalIgnoreCase),"Destino DDS nao e CAT de GameData: "+rel);
    Require(S(Get(asset,"rebuild"))=="fixed-dds","Reconstrucao DDS ainda nao suportada: "+rel);
    string full=Path.Combine(Root,rel.Replace('/',Path.DirectorySeparatorChar));
    var patches=Arr(Get(asset,"patches"));
    if(!File.Exists(full)){
      bool allOptional=true;
      foreach(object item in patches)if(!Yes(Obj(item),"optional",false))allOptional=false;
      if(allOptional){ignoredOptional+=patches.Length;Log("DDS_OPCIONAL_AUSENTE | "+rel);return;}
      throw new ModError("CAT de interface original ausente: "+rel);
    }
    byte[] original=Base(rel);List<Dds> scan=Scan(original);
    Require(scan.Count>0,"CAT sem DDS suportada: "+rel);
    int prepared=0;
    foreach(object item in patches){
      var row=Obj(item);bool optional=Yes(row,"optional",false);
      try {
        string kind=S(Get(row,"resource_type"));Require(kind=="dds","Recurso desconhecido: "+kind);
        int idx=I(Get(row,"dds_index"));
        Require(idx>=0&&idx<scan.Count,"Indice DDS fora do CAT: "+rel+" #"+idx);
        Dds old=scan[idx];
        Require(old.Len==I(Get(row,"original_size")),"Tamanho de DDS original divergente: "+rel+" #"+idx);
        byte[] source=Cut(original,old.At,old.Len);
        VerifyHash(source,S(Get(row,"source_sha256")),rel+" #"+idx);
        string patchName=S(Get(row,"patch"));byte[] patch=ReadZip(entries,patchName);
        VerifyHash(patch,S(Get(row,"patch_sha256")),patchName);
        Require(patch.Length>=5&&S(Get(row,"patch_mode"))==((char)patch[4]).ToString(),
          "Modo SDP divergente: "+patchName);
        byte[] newer=DecodePatch(source,patch);
        VerifyHash(newer,S(Get(row,"target_sha256")),rel+" #"+idx);
        Dds info;
        Require(ParseDDS(newer,0,out info)&&info.Len==newer.Length&&info.Len==old.Len&&
          info.W==old.W&&info.H==old.H&&info.Fmt==old.Fmt&&info.Mips==old.Mips,
          "DDS reconstruida incompatível: "+rel+" #"+idx);
        if(!Eq(source,newer)){Push(rel,"fixed-dds",KeyN(idx),newer,owner);prepared++;}
      }catch(Exception ex){
        if(!optional)throw;
        ignoredOptional++;Log("DDS_OPCIONAL_IGNORADA | "+rel+" | "+ex.Message);
      }
    }
    Log("RECURSOS_DDS | "+rel+" | "+prepared+" alteracoes de "+patches.Length);
  }
  static void ZipResources(Dictionary<string,ZipArchiveEntry> entries,string manifest,string owner){
    var m=Obj(js.DeserializeObject(Encoding.UTF8.GetString(ReadZip(entries,manifest))));
    Require(S(Get(m,"schema"))=="senran-modload-recursos-v1"&&
      S(Get(m,"game"))=="Burst Re:Newal","Manifesto recursos-v1 incorreto");
    int declared=0,ignored=0;
    foreach(object item in Arr(Get(m,"assets"))){
      var row=Obj(item);
      if(!Yes(row,"enabled_by_default",true))continue;
      string type=S(Get(row,"type"));
      string display=(type=="whole-file-delta")?S(Get(row,"target_name")):
         (type=="cat-resource-deltas")?S(Get(row,"target")):type;
      // Um CAT/arquivo falho nao descarta os outros 43 conjuntos de recursos.
      var before=edits.ToDictionary(x=>x.Key,x=>x.Value.Count,StringComparer.OrdinalIgnoreCase);
      int previous=resourceEdits;
      try {
        if(type=="whole-file-delta")ResourcesWholeFile(entries,row,owner);
        else if(type=="cat-resource-deltas")ResourcesDDS(entries,row,owner);
        else throw new ModError("Tipo de asset desconhecido: "+type);
        declared++;
      }catch(Exception ex){
        foreach(string key in edits.Keys.ToList()){
          if(!before.ContainsKey(key))edits.Remove(key);
          else if(edits[key].Count>before[key])edits[key].RemoveRange(before[key],edits[key].Count-before[key]);
        }
        resourceEdits=previous;ignored++;ignoredAssets++;
        Log("RECURSO_IGNORADO | "+display+" | "+ex.Message);
      }
    }
    Log("PACOTE_RECURSOS | "+owner+" | aceitos="+declared+" | ignorados="+ignored+
      " | DDS_opcionais_ignoradas="+ignoredOptional);
    // Extras USM nao integram a traducao automaticamente nesta versao.
    Log("AVISO_USM | Extras/USM_LEGENDAS.json nao eh carregado pelo ModLoad V5.6");
  }

  static void ZipMaps(Dictionary<string,ZipArchiveEntry> entries,string owner){
    foreach(string path in entries.Keys.Where(x=>x.EndsWith("_MAPA.json",StringComparison.OrdinalIgnoreCase))){
      var m=Obj(js.DeserializeObject(Encoding.UTF8.GetString(ReadZip(entries,path))));
      string rel=Target(S(Get(m,"arquivo_cat")));int idx=I(Get(m,"indice_dds"));var scan=Scan(Base(rel));
      Require(idx>=0&&idx<scan.Count,"Indice DDS do mapa invalido");var x=scan[idx];byte[] source=Cut(Base(rel),x.At,x.Len);
      Require(Sha(source)==S(Get(m,"sha256_dds_extraido"))&&x.Len==I(Get(m,"bytes")),"Original do mapa nao coincide: "+path);
      string name=path.Substring(0,path.Length-"_MAPA.json".Length)+"_NO_CAT.dds";
      byte[] newblob=ReadZip(entries,name);Dds meta;Require(ParseDDS(newblob,0,out meta)&&meta.Len==newblob.Length&&meta.Fmt==x.Fmt&&meta.Mips==x.Mips,"DDS do ZIP incompatível");
      string kind="fixed-dds",key=KeyN(idx);
      try{var hier=Hier(Base(rel));Dds match=hier.SelectMany(xl=>xl.Tex).FirstOrDefault(y=>y.At==x.At);
        Require(match!=null,"DDS fora do indice CAT");kind="estival-dds";key=match.Key;
      }catch(ModError){Require(newblob.Length==source.Length,"CAT desconhecido: tamanho diferente bloqueado");}
      if(!Eq(source,newblob))Push(rel,kind,key,newblob,owner);
    }
  }
  static void LegacyEstival(Dictionary<string,ZipArchiveEntry> entries,string manifest,string owner){
    var man=Obj(js.DeserializeObject(Encoding.UTF8.GetString(ReadZip(entries,manifest))));
    Require(S(Get(man,"schema"))=="senran-differential-v1","Manifesto legacy inválido");
    string prefix=manifest.Substring(0,manifest.Length-"DELTA/MANIFESTO.json".Length);
    var files=Obj(Get(man,"files"));
    foreach(var entry in files){string basename=entry.Key;
      if(basename.Equals("TEXT_E_NOMES_PT.cat",StringComparison.OrdinalIgnoreCase))continue;
      var val=Obj(entry.Value);string srcHash=S(Get(val,"source_sha256"));
      string rel=null;foreach(var candidate in index.ContainsKey(basename)?index[basename]:new List<string>())
        if(Sha(Base(candidate))==srcHash){Require(rel==null,"Varios originais com mesmo nome/hash");rel=candidate;}
      Require(rel!=null,"Fonte não encontrada para "+basename);byte[] old=Base(rel);
      byte[] patch=ReadZip(entries,prefix+S(Get(val,"file")));
      Require(Sha(patch)==S(Get(val,"patch_sha256")),"Hash do patch inválido: "+basename);
      byte[] modified=DecodePatch(old,patch);
      Require(Sha(modified)==S(Get(val,"target_sha256")),"Hash destino inválido: "+basename);
      if(rel.EndsWith(".cat",StringComparison.OrdinalIgnoreCase) &&
         rel.IndexOf("tutorial",StringComparison.OrdinalIgnoreCase)<0)
          DiffCat(rel,modified,owner);
      else if(!Eq(old,modified))Push(rel,"file","$file",modified,owner);
    }
    string uipath=prefix+"UI_PATCH/MANIFESTO_UI.json";
    if(entries.ContainsKey(uipath)){
      var ui=Obj(js.DeserializeObject(Encoding.UTF8.GetString(ReadZip(entries,uipath))));
      var patchmap=Obj(Get(man,"ui"));
      foreach(object cc in Arr(Get(ui,"cats"))){
        var c=Obj(cc);string name=S(Get(c,"name"));string rel=null;
        foreach(var x in index.ContainsKey(name)?index[name]:new List<string>())
          if(x.StartsWith("GameData/Ui/",StringComparison.OrdinalIgnoreCase)){Require(rel==null,"UI CAT ambiguo: "+name);rel=x;}
        Require(rel!=null,"UI CAT nao encontrado: "+name);
        byte[] old=Base(rel);var scan=Scan(old);
        foreach(object ii in Arr(Get(c,"patches"))){var row=Obj(ii);int idx=I(Get(row,"index"));
          if(S(Get(row,"ptbr_sha"))==S(Get(row,"original_sha")))continue;
          bool optional=row.ContainsKey("optional")&&Convert.ToBoolean(row["optional"]);
          if(idx<0||idx>=scan.Count){if(optional)continue;throw new ModError("DDS UI ausente: "+name+" #"+idx);}
          byte[] source=Cut(old,scan[idx].At,scan[idx].Len);
          if(Sha(source)!=S(Get(row,"original_sha"))||source.Length!=I(Get(row,"size"))){if(optional)continue;throw new ModError("DDS UI original divergente: "+name+" #"+idx);}
          string id=S(Get(row,"file"));Require(patchmap.ContainsKey(id),"Patch UI faltando no manifesto");var pd=Obj(patchmap[id]);
          byte[] patch=ReadZip(entries,prefix+S(Get(pd,"file")));
          Require(Sha(patch)==S(Get(pd,"patch_sha256")),"Patch UI invalido");
          byte[] newer=DecodePatch(source,patch);Dds meta;
          Require(Sha(newer)==S(Get(row,"ptbr_sha"))&&ParseDDS(newer,0,out meta)&&newer.Length==source.Length&&meta.Len==newer.Length&&meta.W==scan[idx].W&&meta.H==scan[idx].H&&meta.Fmt==scan[idx].Fmt,"DDS UI invalidada");
          Push(rel,"fixed-dds",KeyN(idx),newer,owner);
        }
      }
    }
  }
  static bool IsOptional(string path){
    return Safe(path).Split('/').Any(x=>x.TrimStart().StartsWith("(OPTIONAL)",StringComparison.OrdinalIgnoreCase));
  }
  static void ProcessZip(string zipPath,string owner){
    using(var fd=File.OpenRead(zipPath))using(var zip=new ZipArchive(fd,ZipArchiveMode.Read)){
      var entries=ZipIndex(zip);var man=entries.Keys.FirstOrDefault(x=>x.Equals("modload.json",StringComparison.OrdinalIgnoreCase));
      if(man!=null){
        var probe=Obj(js.DeserializeObject(Encoding.UTF8.GetString(ReadZip(entries,man))));
        string schema=S(Get(probe,"schema"));
        if(schema=="senran-modload-recursos-v1")ZipResources(entries,man,owner);
        else if(schema=="senran-modload-v1")ZipModload(entries,man,owner);
        else throw new ModError("Schema ModLoad nao suportado: "+schema);
        return;
      }
      var legacy=entries.Keys.FirstOrDefault(x=>x.EndsWith("DELTA/MANIFESTO.json",StringComparison.OrdinalIgnoreCase));
      if(legacy!=null)throw new ModError("Pacote diferencial Estival nao e compativel com Burst: "+owner);
      if(entries.Keys.Any(x=>x.EndsWith("_MAPA.json",StringComparison.OrdinalIgnoreCase)))
        throw new ModError("Pacote legado Estival nao e compativel com Burst: "+owner);
      var cats=entries.Keys.Where(x=>x.EndsWith(".cat",StringComparison.OrdinalIgnoreCase)&&!IsOptional(x)&&!DisabledMember(owner,x)).ToList();
      var raw=entries.Keys.Where(x=>RawExtension(x)&&!IsOptional(x)&&!DisabledMember(owner,x)).ToList();
      int optional=entries.Keys.Count(x=>(x.EndsWith(".cat",StringComparison.OrdinalIgnoreCase)||RawExtension(x))&&IsOptional(x));
      if(optional>0)Log("VARIANTES_OPCIONAIS_NAO_ATIVADAS | "+owner+" | recursos="+optional);
      if(cats.Count==0&&raw.Count==0&&entries.Keys.Any(x=>DisabledMember(owner,x))){
        Log("ZIP_RECURSOS_DESATIVADOS | "+owner);return;
      }
      Require(cats.Count>0||raw.Count>0,"ZIP nao reconhecido (CAT/BIN/ACB/AWB/MAPA/ModLoad/DELTA)");
      int good=0;
      foreach(string cat in cats){
        try {DiffCandidate(cat,ReadZip(entries,cat),owner);good++;}
        catch(Exception ex){ignoredAssets++;Log("CAT_IGNORADO_NO_ZIP | "+owner+" / "+cat+" | "+ex.Message);}
      }
      foreach(string item in raw){
        try {QueueRaw(item,zipPath,item,entries[item].Length,owner);good++;}
        catch(Exception ex){ignoredAssets++;Log("ARQUIVO_IGNORADO_NO_ZIP | "+owner+" / "+item+" | "+ex.Message);}
      }
      Require(good>0,"Nenhum arquivo GameData compativel neste ZIP");
    }
  }

  // RAR/7z: try a bounded, isolated bulk extraction with Windows built-in bsdtar; retain proven external readers as fallback.
  // The native Explorer method is only available on Windows versions that mount RAR.
  // Use an isolated temporary directory; never extract to the game folder.
  // Only CAT/BIN/ACB/AWB are consumed. Scripts and executables are ignored.
  // Windows 11 (23H2+) exposes RAR/7z as Shell.Namespace virtual folders.
  // COM calls are reflective to avoid depending on an external DLL or SDK.
  // This is deliberately optional: older Windows versions may not expose RAR here.
  static object ShellCall(object obj,string member,params object[] args){
    return obj.GetType().InvokeMember(member,BindingFlags.InvokeMethod|BindingFlags.GetProperty,
      null,obj,args);
  }
  static object ShellOpen(string archive){
    Type t=Type.GetTypeFromProgID("Shell.Application");
    if(t==null)return null;
    object app=Activator.CreateInstance(t);
    object folder=ShellCall(app,"NameSpace",archive);
    return folder;
  }
  static object ShellChild(object folder,int at){
    object items=ShellCall(folder,"Items");
    return ShellCall(items,"Item",at);
  }
  static object ShellFind(object folder,string target,string prefix,int depth){
    Require(depth<24,"Arquivo compactado com profundidade excessiva");
    int count=Convert.ToInt32(ShellCall(ShellCall(folder,"Items"),"Count"));
    Require(count<=20000,"Numero excessivo de arquivos no RAR");
    for(int i=0;i<count;i++){
      object item=ShellChild(folder,i);
      string name=Convert.ToString(ShellCall(item,"Name"));
      if(String.IsNullOrWhiteSpace(name))continue;
      string rel=Safe(prefix+name);
      if(rel.Equals(target,StringComparison.OrdinalIgnoreCase))return item;
      if(Convert.ToBoolean(ShellCall(item,"IsFolder"))&&
         target.StartsWith(rel+"/",StringComparison.OrdinalIgnoreCase)){
        object sub=ShellCall(item,"GetFolder");
        object found=ShellFind(sub,target,rel+"/",depth+1);
        if(found!=null)return found;
      }
    }
    return null;
  }
  static void ShellEnum(object folder,string prefix,List<string> entries,
        HashSet<string> seen,int depth){
    Require(depth<24,"Caminhos compactados excessivamente profundos");
    int count=Convert.ToInt32(ShellCall(ShellCall(folder,"Items"),"Count"));
    Require(count<=20000,"RAR possui entradas demais");
    for(int i=0;i<count;i++){
      object item=ShellChild(folder,i);
      string name=Convert.ToString(ShellCall(item,"Name"));
      if(String.IsNullOrWhiteSpace(name))continue;
      string rel=Safe(prefix+name);
      if(Convert.ToBoolean(ShellCall(item,"IsFolder"))){
        ShellEnum(ShellCall(item,"GetFolder"),rel+"/",entries,seen,depth+1);
      }else{
        Require(seen.Add(rel),"RAR tem nomes de arquivos duplicados: "+rel);
        entries.Add(rel);
        Require(entries.Count<=20000,"RAR possui arquivos demais");
      }
    }
  }
  static bool TryShellList(string archive,out List<string> entries){
    entries=new List<string>();
    try{
      object folder=ShellOpen(archive);
      if(folder==null)return false;
      ShellEnum(folder,"",entries,new HashSet<string>(StringComparer.OrdinalIgnoreCase),0);
      return entries.Count>0;
    }catch(Exception ex){
      Log("RAR_SHELL_INDISPONIVEL | "+Path.GetFileName(archive)+" | "+ex.GetBaseException().Message);
      entries.Clear();return false;
    }
  }
  static long CopyShellEntry(string archive,string entry,Stream output,long limit){
    object src=ShellOpen(archive);
    Require(src!=null,"Windows nao possui leitura nativa deste RAR/7z");
    object file=ShellFind(src,entry,"",0);
    Require(file!=null,"Windows Explorer nao encontrou entrada: "+entry);
    long expected=Convert.ToInt64(ShellCall(file,"Size"));
    Require(expected>0 && expected<=limit,"RAR: tamanho de entrada invalido/maior que o limite: "+entry);
    string scratch=Path.Combine(ArchiveTemp,"win_shell_"+Guid.NewGuid().ToString("N"));
    Directory.CreateDirectory(scratch);
    string result=Path.Combine(scratch,Path.GetFileName(entry));
    try {
      Type t=Type.GetTypeFromProgID("Shell.Application");
      object app=Activator.CreateInstance(t);
      object dest=ShellCall(app,"NameSpace",scratch);
      Require(dest!=null,"Windows Shell nao conseguiu acessar diretorio temporario");
      // CopyHere is asynchronous. Flag 4 hides progress, 16 confirms yes-to-all;
      // no scripts from the archive are ever launched or copied into GameData.
      ShellCall(dest,"CopyHere",file,20);
      DateTime until=DateTime.UtcNow.AddMinutes(10);
      long prev=-1;int stable=0;
      while(DateTime.UtcNow<until){
        if(File.Exists(result)){
          long now=new FileInfo(result).Length;
          Require(now<=expected && now<=limit,"RAR excedeu tamanho anunciado: "+entry);
          if(now==expected){
            stable=now==prev ? stable+1 : 0;
            if(stable>=4)break;
          }
          prev=now;
        }
        Thread.Sleep(250);
      }
      Require(File.Exists(result)&&new FileInfo(result).Length==expected && stable>=4,
        "Windows Shell nao completou extracao do RAR em 10 minutos: "+entry);
      long copied;
      using(var input=new FileStream(result,FileMode.Open,FileAccess.Read,FileShare.Read))
        copied=StreamTo(input,output,expected);
      Require(copied==expected,"RAR: copia incompleta: "+entry);
      return copied;
    }finally {
      try { Directory.Delete(scratch,true); }
      catch(Exception ex){Log("RAR_LIMPEZA_TEMP_PENDENTE | "+scratch+" | "+ex.Message);}
    }
  }
  static string TarBinary(){
    string w=Environment.GetFolderPath(Environment.SpecialFolder.Windows);
    string binary=Path.Combine(w,"System32\\tar.exe");
    Require(File.Exists(binary),"tar.exe do Windows nao encontrado. Extraia o RAR/7z manualmente em modload ou converta para ZIP.");
    return binary;
  }
  static string TarArg(string value){
    Require(!value.Contains("\"") && !value.Contains("\r") && !value.Contains("\n"),"Argumento invalido para leitor de arquivos compactados");
    return "\""+value+"\"";
  }
  static Process TarStart(string arguments){
    var info=new ProcessStartInfo();
    info.FileName=TarBinary();info.Arguments=arguments;
    info.RedirectStandardOutput=true;info.UseShellExecute=false;
    info.CreateNoWindow=true;info.WorkingDirectory=Mods;
    var p=new Process();p.StartInfo=info;
    Require(p.Start(),"Nao foi possivel iniciar tar.exe");
    return p;
  }
  // RAR/7z listing must not depend exclusively on tar.exe. Some Windows
  // installations can extract a RAR with installed 7-Zip or UnRAR even when
  // the bundled tar.exe cannot list its index. Try each reader in isolation.
  static List<string> ArchiveListExternal(string archive,string binary,bool seven){
    string kind=seven?"7ZIP":"UNRAR";
    string args=seven?"l -slt -p- -y "+TarArg(archive):"lb -p- "+TarArg(archive);
    var info=new ProcessStartInfo{FileName=binary,Arguments=args,
      RedirectStandardOutput=true,UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=Mods};
    var list=new List<string>();
    var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    using(var p=new Process()){
      p.StartInfo=info;
      Require(p.Start(),"Nao foi possivel executar leitor "+kind);
      try {
        bool content=!seven;
        using(var reader=p.StandardOutput){
          string line;int lines=0;
          while((line=reader.ReadLine())!=null){
            Require(++lines<=300000,"Listagem compactada muito extensa via "+kind);
            string entry=null;
            if(seven){
              if(line.StartsWith("----------",StringComparison.Ordinal)){
                content=true;continue;
              }
              if(content&&line.StartsWith("Path = ",StringComparison.Ordinal))
                entry=line.Substring(7);
            }else entry=line.TrimEnd('\r');
            if(String.IsNullOrWhiteSpace(entry))continue;
            entry=entry.Replace('\\','/');
            if(entry.EndsWith("/",StringComparison.Ordinal))continue;
            // Never trust an external list: apply the same directory traversal
            // and duplicate checks as the Windows tar reader.
            entry=Safe(entry);
            Require(entry.IndexOfAny(new char[]{'*','?','[',']','\"'})<0,
              "Entrada nao segura via "+kind+": "+entry);
            Require(seen.Add(entry),"Arquivo compactado com entrada duplicada: "+entry);
            list.Add(entry);
            Require(list.Count<=20000,"RAR/7z possui mais de 20000 arquivos");
          }
        }
        Require(p.WaitForExit(30000),"Listagem "+kind+" excedeu 30 segundos");
        Require(p.ExitCode==0,"Leitor "+kind+" falhou na listagem (codigo "+p.ExitCode+")");
        Require(list.Count>0,"Leitor "+kind+" nao encontrou entradas");
      }finally{if(!p.HasExited){try{p.Kill();}catch{}}}
    }
    Log("ARQUIVO_LISTAGEM | "+kind+" | "+Path.GetFileName(archive)+" | "+list.Count+" entradas");
    return list;
  }
  static List<string> ArchiveList(string archive){
    List<string> shell;
    if(TryShellList(archive,out shell)){
      Log("ARQUIVO_LISTAGEM | WINDOWS_SHELL | "+Path.GetFileName(archive)+" | "+shell.Count+" entradas");
      return shell;
    }
    string tarProblem="";
    try {
      var items=new List<string>();
      var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
      using(var p=TarStart("-tf "+TarArg(archive))){
        try {
          using(var stdout=p.StandardOutput){
            string line;int count=0;
            while((line=stdout.ReadLine())!=null){
              count++;Require(count<=20000,"RAR/7z tem mais de 20000 entradas");
              string path=line.TrimEnd('\r').Replace('\\','/');
              if(path.EndsWith("/",StringComparison.Ordinal))continue;
              Require(path.IndexOfAny(new char[]{'*','?','[',']','\"'})<0,
                "Entrada com caracteres nao suportados: "+path);
              path=Safe(path);
              Require(seen.Add(path),"Arquivo compactado com entradas duplicadas: "+path);
              items.Add(path);
            }
          }
          Require(p.WaitForExit(30000),"Listagem tar.exe excedeu 30 segundos");
          Require(p.ExitCode==0,"tar.exe nao conseguiu listar RAR/7z (codigo "+p.ExitCode+")");
          Require(items.Count>0,"tar.exe nao encontrou entradas");
        }finally{if(!p.HasExited){try{p.Kill();}catch{}}}
      }
      Log("ARQUIVO_LISTAGEM | WINDOWS_TAR | "+Path.GetFileName(archive)+" | "+items.Count+" entradas");
      return items;
    }catch(Exception ex){
      tarProblem=ex.GetBaseException().Message;
      Log("RAR_LISTAGEM_TAR_FALHOU | "+Path.GetFileName(archive)+" | "+tarProblem);
    }
    string seven=FindExecutable("7z.exe","7zz.exe");
    if(seven!=null){
      try{return ArchiveListExternal(archive,seven,true);}
      catch(Exception ex){Log("RAR_LISTAGEM_7ZIP_FALHOU | "+Path.GetFileName(archive)+" | "+ex.GetBaseException().Message);}
    }
    string rar=FindExecutable("UnRAR.exe","Rar.exe","WinRAR.exe");
    if(rar!=null){
      try{return ArchiveListExternal(archive,rar,false);}
      catch(Exception ex){Log("RAR_LISTAGEM_UNRAR_FALHOU | "+Path.GetFileName(archive)+" | "+ex.GetBaseException().Message);}
    }
    throw new ModError("RAR/7z nao pode ser listado: "+Path.GetFileName(archive)+
      " | Windows tar.exe: "+tarProblem+
      " | 7-Zip/WinRAR: indisponivel ou falhou. Como alternativa, extraia os CATs do RAR diretamente em modload.");
  }
  // Windows 10/11 normally includes bsdtar. Streaming `tar -xOf` for RAR5
  // produced runaway output on some Windows builds, so NEVER use it as our
  // primary RAR reader. Instead extract once into a private sandbox, monitor
  // growth, validate paths and sizes, then stream individual staged files.
  // No third-party application or installer is required for this attempt.
  // A failed builtin extraction never changes GameData or the existing cache.
  static void CheckTarEntryNames(List<string> entries){
    Require(entries.Count<=20000,"RAR possui entradas demais");
    foreach(string x in entries){
      string p=Safe(x);
      Require(p.Length<600,"Caminho longo demais: "+p);
      Require(p.IndexOfAny(new char[]{'"','<','>','|','?','*','\r','\n'})<0,
        "Caminho nao compativel com Windows: "+p);
      foreach(string part in p.Split('/')){
        Require(!part.EndsWith(".")&&!part.EndsWith(" "),"Nome inseguro no arquivo: "+p);
        string stem=part.Split('.')[0].ToUpperInvariant();
        Require(!new[]{"CON","PRN","AUX","NUL","COM1","COM2","COM3","COM4","COM5","COM6","COM7","COM8","COM9",
          "LPT1","LPT2","LPT3","LPT4","LPT5","LPT6","LPT7","LPT8","LPT9"}.Contains(stem),"Nome reservado: "+p);
      }
    }
  }
  static long AuditTarTree(string root,long maxBytes){
    var dirs=new Queue<string>();dirs.Enqueue(root);long total=0;int seen=0;
    while(dirs.Count>0){
      string dir=dirs.Dequeue();
      foreach(string sub in Directory.GetDirectories(dir)){
        Require((File.GetAttributes(sub)&FileAttributes.ReparsePoint)==0,
          "RAR contem link de diretorio nao permitido: "+sub);
        dirs.Enqueue(sub);
        Require(++seen<=22000,"RAR extraiu arquivos/pastas demais");
      }
      foreach(string file in Directory.GetFiles(dir)){
        Require((File.GetAttributes(file)&FileAttributes.ReparsePoint)==0,
          "RAR contem link de arquivo nao permitido: "+file);
        long size=new FileInfo(file).Length;
        Require(size>=0 && size<=8L*1024*1024*1024,"Entrada RAR muito grande: "+file);
        total+=size;
        Require(total<=maxBytes,"RAR descompactado excedeu limite seguro de "+maxBytes+" bytes");
        Require(++seen<=22000,"RAR extraiu arquivos/pastas demais");
      }
    }
    return total;
  }
  static void CheckTarEntryTypes(string archive){
    // Reject symlinks, hardlinks and other special entries BEFORE any extraction.
    // A normal BSD tar verbose listing begins with '-' for files or 'd' for dirs.
    using(var p=TarStart("-tvf "+TarArg(archive))){
      try{
        using(var output=p.StandardOutput){
          string line;int count=0;
          while((line=output.ReadLine())!=null){
            if(String.IsNullOrWhiteSpace(line))continue;
            Require(++count<=22000,"RAR possui entradas demais");
            Require(line[0]=='-' || line[0]=='d',
              "RAR contem link ou entrada especial nao permitido (tipo "+line[0]+")");
          }
        }
        Require(p.WaitForExit(30000),"Listagem detalhada RAR excedeu limite de 30 segundos");
        Require(p.ExitCode==0,"tar.exe nao conseguiu examinar tipos das entradas");
      }finally{if(!p.HasExited){try{p.Kill();}catch{}}}
    }
  }
  static Decoder TryBuiltinTarBulk(string archive,List<string> entries,List<string> active){
    string scratch=null;
    try {
      CheckTarEntryNames(entries);
      string tar=TarBinary();
      CheckTarEntryTypes(archive);
      if(ArchiveTemp==null){
        ArchiveTemp=Path.Combine(Mods,"_sistema","archive_stream_v518");
        if(Directory.Exists(ArchiveTemp))Directory.Delete(ArchiveTemp,true);
        Directory.CreateDirectory(ArchiveTemp);
      }
      scratch=Path.Combine(ArchiveTemp,"windows_tar_"+Guid.NewGuid().ToString("N"));
      Directory.CreateDirectory(scratch);
      long compressed=new FileInfo(archive).Length;
      // Limit archive bombs without rejecting legitimate, moderately compressed mods.
      long limit=Math.Min(8L*1024*1024*1024,Math.Max(512L*1024*1024,compressed<=long.MaxValue/100?compressed*100:8L*1024*1024*1024));
      var info=new ProcessStartInfo{FileName=tar,Arguments="-xf "+TarArg(archive)+" -C "+TarArg(scratch),
        RedirectStandardOutput=false,RedirectStandardError=false,
        UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=scratch};
      using(var p=new Process()){
        p.StartInfo=info;
        Require(p.Start(),"Falha ao iniciar tar.exe nativo");
        try {
          var deadline=DateTime.UtcNow.AddMinutes(5);
          while(!p.WaitForExit(300)){
            Require(DateTime.UtcNow<deadline,"Extracao RAR nativa excedeu 5 minutos");
            AuditTarTree(scratch,limit);
          }
          Require(p.ExitCode==0,"tar.exe nao extraiu o arquivo (codigo "+p.ExitCode+")");
        }finally {if(!p.HasExited){try{p.Kill();p.WaitForExit(4000);}catch{}}}
      }
      long extracted=AuditTarTree(scratch,limit);
      foreach(string entry in active){
        string candidate=Path.GetFullPath(Path.Combine(scratch,entry.Replace('/',Path.DirectorySeparatorChar)));
        Require(candidate.StartsWith(scratch+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),"Entrada RAR escaparia da area temporaria: "+entry);
        Require(File.Exists(candidate),"tar.exe nao extraiu entrada: "+entry);
      }
      Log("RAR_TAR_NATIVO_OK | "+Path.GetFileName(archive)+" | arquivos="+entries.Count+" | bytes="+extracted);
      return new Decoder{Path=tar,Kind="WINDOWS_TAR_BULK",TempPath=scratch};
    }catch(Exception ex){
      Log("RAR_TAR_NATIVO_FALHOU | "+Path.GetFileName(archive)+" | "+ex.GetBaseException().Message);
      if(scratch!=null){try{Directory.Delete(scratch,true);}catch{}}
      return null;
    }
  }
  // Windows tar.exe is reliable for listing the sample RAR5 but some builds
  // produce excessive output while streaming member data. Prefer a purpose-built
  // installed extractor. No additional binary is shipped, and no script from
  // an untrusted mod is executed.
  class Decoder { public string Path, Kind, TempPath; }
  static string FindExecutable(params string[] names){
    var dirs=new List<string>();
    foreach(var d in new[]{
      Environment.GetEnvironmentVariable("ProgramFiles"),
      Environment.GetEnvironmentVariable("ProgramFiles(x86)"),
      Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
      Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86)}){
      if(String.IsNullOrWhiteSpace(d))continue;
      dirs.Add(Path.Combine(d,"7-Zip"));
      dirs.Add(Path.Combine(d,"WinRAR"));
    }
    string local=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
    if(!String.IsNullOrWhiteSpace(local)){
      dirs.Add(Path.Combine(local,"Programs","7-Zip"));
      dirs.Add(Path.Combine(local,"Programs","WinRAR"));
    }
    // The reader may be bundled by the user as a portable tool in a controlled
    // folder. Never execute an arbitrary executable inside a mod archive.
    dirs.Add(Path.Combine(Mods,"_sistema","leitores"));
    string pathenv=Environment.GetEnvironmentVariable("PATH")??"";
    foreach(string d in pathenv.Split(Path.PathSeparator))
      if(!String.IsNullOrWhiteSpace(d))dirs.Add(d.Trim().Trim('"'));
    foreach(string n in names)foreach(string d in dirs){
      try {
        string full=Path.Combine(d,n);
        if(File.Exists(full))return full;
      }catch{}
    }
    return null;
  }
  static Decoder ReaderForArchive(string archive){
    string ext=Path.GetExtension(archive);
    string seven=FindExecutable("7z.exe","7zz.exe");
    if(seven!=null)return new Decoder{Path=seven,Kind="7ZIP"};
    if(ext.Equals(".rar",StringComparison.OrdinalIgnoreCase)){
      string rar=FindExecutable("UnRAR.exe","Rar.exe","WinRAR.exe");
      if(rar!=null)return new Decoder{Path=rar,Kind="UNRAR"};
    }
    List<string> shell;
    if(TryShellList(archive,out shell))return new Decoder{Kind="SHELL",Path="WINDOWS_SHELL"};
    // The native Windows bsdtar streaming bug caused the previous false 1GiB
    // RAR errors. Do not retry it for RAR5. Report a clear problem instead.
    if(ext.Equals(".rar",StringComparison.OrdinalIgnoreCase))
      throw new ModError("RAR reconhecido, mas Windows sem suporte Shell RAR e sem 7-Zip/WinRAR CLI. Nao e erro de DLC. Os outros mods permanecem ativos.");
    return new Decoder{Path=TarBinary(),Kind="BSDTAR"};
  }
  static long CopyArchiveEntry(Decoder reader,string archive,string item,Stream output,long limit){
    if(reader.Kind=="WINDOWS_TAR_BULK"){
      string source=Path.GetFullPath(Path.Combine(reader.TempPath,item.Replace('/',Path.DirectorySeparatorChar)));
      Require(source.StartsWith(reader.TempPath+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),
        "Caminho RAR saiu da pasta temporaria: "+item);
      Require(File.Exists(source),"Entrada RAR ausente: "+item);
      Require((File.GetAttributes(source)&FileAttributes.ReparsePoint)==0,"RAR contem link nao permitido: "+item);
      long expected=new FileInfo(source).Length;
      Require(expected<=limit,"Entrada RAR excede limite: "+item);
      using(var input=new FileStream(source,FileMode.Open,FileAccess.Read,FileShare.Read)){
        long got=StreamTo(input,output,limit);
        Require(got==expected,"RAR teve leitura parcial: "+item);
        return got;
      }
    }
    if(reader.Kind=="SHELL")return CopyShellEntry(archive,item,output,limit);
    string args;
    if(reader.Kind=="7ZIP"){
      // The -so switch emits only the selected member's raw bytes.
      args="x -so -y -bd -bb0 "+TarArg(archive)+" "+TarArg(item);
    }else if(reader.Kind=="UNRAR"){
      // -inul suppresses banners/messages in the binary output stream.
      // -p- prevents a password dialog for locked archives.
      args="p -inul -p- "+TarArg(archive)+" "+TarArg(item);
    }else{
      args="-xOf "+TarArg(archive)+" "+TarArg(item);
    }
    var info=new ProcessStartInfo{FileName=reader.Path,Arguments=args,
      RedirectStandardOutput=true,UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=Mods};
    long total=0;
    using(var p=new Process()){
      p.StartInfo=info;
      Require(p.Start(),"Nao foi possivel iniciar leitor "+reader.Kind);
      try {
        using(var stdout=p.StandardOutput.BaseStream){
          var buffer=new byte[65536];int n;
          while((n=stdout.Read(buffer,0,buffer.Length))>0){
            total+=n;
            if(total>limit){try{p.Kill();}catch{}
              throw new ModError("Extracao excede limite de "+limit+" bytes via "+reader.Kind+": "+item);}
            output.Write(buffer,0,n);
          }
        }
        p.WaitForExit();
        Require(p.ExitCode==0,"Leitor "+reader.Kind+" falhou (codigo "+p.ExitCode+"): "+item);
        Require(total>0,"Entrada compactada vazia: "+item);
      }finally{if(!p.HasExited){try{p.Kill();}catch{}}}
    }
    return total;
  }
  static void ProcessTarArchive(string archive,string owner){
    string ext=Path.GetExtension(archive).ToUpperInvariant();
    Log("RAR_PROCESSANDO | "+owner+" | "+ext);
    var entries=ArchiveList(archive);
    var active=entries.Where(x=>!IsOptional(x)&&!DisabledMember(owner,x)&&(x.EndsWith(".cat",StringComparison.OrdinalIgnoreCase)||RawExtension(x))).ToList();
    int optional=entries.Count(x=>IsOptional(x)&&(x.EndsWith(".cat",StringComparison.OrdinalIgnoreCase)||RawExtension(x)));
    if(optional>0)Log("VARIANTES_OPCIONAIS_NAO_ATIVADAS | "+owner+" | recursos="+optional);
    Log("ARQUIVO_COMPACTADO_RECONHECIDO | "+owner+" | "+ext+" | entradas="+entries.Count+" | recursos="+active.Count);
    if(active.Count==0&&entries.Any(x=>DisabledMember(owner,x))){
      Log("ARQUIVO_RECURSOS_DESATIVADOS | "+owner);return;
    }
    Require(active.Count>0,"RAR/7z abriu, mas nao contem CAT/BIN/ACB/AWB aplicavel: "+owner);
    // Test Windows' bundled reader first: no 7-Zip/WinRAR installation needed.
    Decoder reader=TryBuiltinTarBulk(archive,entries,active);
    if(reader==null)reader=ReaderForArchive(archive);
    Log("LEITOR_ARQUIVO_COMPACTADO | "+owner+" | "+reader.Kind+" | "+Path.GetFileName(reader.Path));
    if(ArchiveTemp==null){
      ArchiveTemp=Path.Combine(Mods,"_sistema","archive_stream_v518");
      if(Directory.Exists(ArchiveTemp))Directory.Delete(ArchiveTemp,true);
      Directory.CreateDirectory(ArchiveTemp);
    }
    int good=0;
    try {
    foreach(string entry in active){
      try {
        if(entry.EndsWith(".cat",StringComparison.OrdinalIgnoreCase)){
          byte[] blob;
          using(var mem=new MemoryStream()){
            CopyArchiveEntry(reader,archive,entry,mem,1024L*1024*1024);
            blob=mem.ToArray();
          }
          DiffCandidate(entry,blob,owner);
        } else {
          string temp=Path.Combine(ArchiveTemp,currentOrder.ToString("D6")+"_"+good.ToString("D6")+"_"+System.Guid.NewGuid().ToString("N")+".dat");
          long size;
          using(var stream=new FileStream(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None))
            size=CopyArchiveEntry(reader,archive,entry,stream,8L*1024*1024*1024);
          QueueRaw(entry,temp,null,size,owner);
        }
        good++;
      } catch(Exception e){
        ignoredAssets++;
        string cause=e.Message;
        if(cause.IndexOf("CAT original nao encontrado",StringComparison.OrdinalIgnoreCase)>=0 ||
           cause.IndexOf("Nome CAT ambiguo ou ausente",StringComparison.OrdinalIgnoreCase)>=0 ||
           cause.IndexOf("Original ausente",StringComparison.OrdinalIgnoreCase)>=0)
          cause+=" | Possivel DLC ausente ou caminho de GameData diferente";
        Log("RECURSO_IGNORADO_ARQUIVO | "+owner+" / "+entry+" | "+cause);
      }
    }
    if(good==0)Log("MOD_RECONHECIDO_SEM_RECURSOS_APLICAVEIS | "+owner+
      " | arquivo carregado corretamente, mas nenhum alvo compativel foi encontrado (DLC ou versao diferente?)");
    else Log("MOD_ARQUIVO_PROCESSADO | "+owner+" | recursos_aceitos="+good+" | recusados="+(active.Count-good));
    } finally {
      if(reader.Kind=="WINDOWS_TAR_BULK" && reader.TempPath!=null){
        try{Directory.Delete(reader.TempPath,true);}catch(Exception e){Log("RAR_TEMP_PENDENTE | "+e.Message);}
      }
    }
  }

  // Mods em ordem crescente; o ultimo e o de maior prioridade.
  // Recursos diferentes do mesmo CAT continuam mesclados.
  static byte[] Compose(string rel,List<Change> changes){
    if((rel.EndsWith("TEXT_E.cat",StringComparison.OrdinalIgnoreCase)||
        rel.EndsWith("AdvTextE.cat",StringComparison.OrdinalIgnoreCase)) &&
       changes.Any(x=>x.Kind=="estival-text"||x.Kind=="estival-adv") &&
       changes.Any(x=>x.Kind!="estival-text"&&x.Kind!="estival-adv")){
      foreach(var rejected in changes.Where(x=>x.Kind!="estival-text"&&x.Kind!="estival-adv")
        .Select(x=>x.Owner).Distinct(StringComparer.OrdinalIgnoreCase))
        Log("TEXT_SEM_MESCLAGEM_SEGURA | "+rel+" | overlay ignorado de "+rejected);
      changes=changes.Where(x=>x.Kind=="estival-text"||x.Kind=="estival-adv").ToList();
    }
    string kind=changes[changes.Count-1].Kind;
    if(changes.Any(x=>x.Kind!=kind)){
      var rejected=changes.Where(x=>x.Kind!=kind).Select(x=>x.Owner).Distinct().ToArray();
      Log("FORMATO_PRIORIDADE | "+rel+" | tipo vencedor="+kind+
        " | tipos incompativeis ignorados de "+String.Join(", ",rejected));
      changes=changes.Where(x=>x.Kind==kind).ToList();
    }
    byte[] src=Base(rel),result;
    if(kind=="binary-diff"){
      byte[] dst=Cut(src,0,src.Length),claimed=new byte[src.Length];
      foreach(Change c in changes){
        Require(c.Data.Length==src.Length,"CAT raw com tamanho divergente: "+c.Owner);
        long replaced=0;
        for(int i=0;i<src.Length;i++){
          if(c.Data[i]==src[i])continue;
          if(claimed[i]!=0&&dst[i]!=c.Data[i])replaced++;
          dst[i]=c.Data[i];claimed[i]=1;
        }
        if(replaced>0)Log("CONFLITO_PRIORIDADE | "+rel+" | bytes="+replaced+" | vencedor="+c.Owner);
      }
      return dst;
    }
    if(kind=="estival-text"||kind=="estival-adv")changes=OrderText(rel,changes);
    var merged=new Dictionary<string,byte[]>();var ownersByKey=new Dictionary<string,string>();
    foreach(Change c in changes){
      if(merged.ContainsKey(c.Key)&&!Eq(merged[c.Key],c.Data))
        Log("CONFLITO_PRIORIDADE | "+rel+" / "+c.Key+
          " | perdedor="+ownersByKey[c.Key]+" | vencedor="+c.Owner);
      merged[c.Key]=c.Data;ownersByKey[c.Key]=c.Owner;
    }
    if(kind=="estival-dds")result=RebuildHier(src,merged);
    else if(kind=="fixed-dds")result=RebuildFixed(src,merged);
    else if(kind=="estival-text"||kind=="estival-adv")result=MergeTextDocuments(rel,src,changes,merged);
    else if(kind=="file")result=merged["$file"];
    else throw new ModError("Tipo de mod ainda nao suportado: "+kind);
    Require(result.Length<=1024L*1024*1024,"Resultado CAT excede 1GiB");
    return result;
  }
  // Construcao TEXT sem perder uma traducao completa ja testada em jogo.
  // O CAT com o maior numero de registros editados serve de base fisica,
  // independentemente do modo de prioridade. A ordem de prioridade controla
  // apenas o valor vencedor de cada ID (via 'merged' em Compose).
  static byte[] MergeTextDocuments(string rel,byte[] vanilla,List<Change> changes,
      Dictionary<string,byte[]> merged){
    bool adv=rel.EndsWith("AdvTextE.cat",StringComparison.OrdinalIgnoreCase);
    var original=ReadText(vanilla,adv,null);
    int[] known=adv?null:Counts(original);
    var counts=changes.GroupBy(x=>x.Owner,StringComparer.OrdinalIgnoreCase)
      .ToDictionary(x=>x.Key,x=>x.Select(y=>y.Key).Distinct(StringComparer.Ordinal).Count(),
        StringComparer.OrdinalIgnoreCase);
    var anchors=changes.Where(x=>x.TextDocument!=null).ToList();
    Change chosen=null;
    if(anchors.Count>0)chosen=anchors.OrderBy(x=>counts[x.Owner]).Last();
    byte[] basis=chosen==null?vanilla:chosen.TextDocument;
    string basisOwner=chosen==null?"ORIGINAL":chosen.Owner;
    var catalog=ReadText(basis,adv,known);
    Require(catalog.Entries.Count==original.Entries.Count,"TEXT base sem todos os registros: "+rel);
    foreach(var x in original.Entries)
      Require(catalog.Entries.ContainsKey(x.Key)&&catalog.Entries[x.Key].Label==x.Value.Label,
        "TEXT base tem IDs divergentes: "+x.Key);
    var updates=new Dictionary<string,byte[]>();int unchanged=0,rejected=0;
    foreach(var kv in merged){
      TextEntry current;
      Require(catalog.Entries.TryGetValue(kv.Key,out current),"TEXT sem registro: "+kv.Key);
      string want=new UTF8Encoding(false,true).GetString(kv.Value);
      if(current.Value==want){unchanged++;continue;}
      try {ValidateText(current.Value,want);updates[kv.Key]=kv.Value;}
      catch(ModError e){rejected++;Log("TEXT_REGISTRO_INSEGURO_IGNORADO | "+rel+" / "+kv.Key+" | "+e.Message);}
    }
    // Nao reconstruir os milhares de registros da traducao sem necessidade.
    byte[] result=updates.Count==0?basis:RebuildText(basis,adv,updates,known);
    var final=ReadText(result,adv,known);
    Require(final.Entries.Count==original.Entries.Count,"TEXT final perdeu registros: "+rel);
    foreach(var x in original.Entries)
      Require(final.Entries.ContainsKey(x.Key)&&final.Entries[x.Key].Label==x.Value.Label,
        "TEXT final perdeu ID: "+x.Key);
    foreach(var kv in updates)
      Require(final.Entries[kv.Key].Value==new UTF8Encoding(false,true).GetString(kv.Value),
        "TEXT final diverge em "+kv.Key);
    Log("TEXT_MESCLADO | "+rel+" | base="+basisOwner+
      " | alteracoes_base="+(chosen==null?0:counts[chosen.Owner])+
      " | registros_unicos="+merged.Count+
      " | preservados="+unchanged+" | inseridos="+updates.Count+
      " | inseguros_ignorados="+rejected+
      " | resultado_bytes="+result.Length);
    return result;
  }
  // Distinct changes per TEXT CAT: more actual edited IDs win on overlap,
  // not a larger file size. Uncontested IDs from every mod are preserved.
  static List<Change> OrderText(string rel,List<Change> changes){
    if(textPriorityMode!="changes"||changes.Count<2)return changes;
    var sizes=changes.GroupBy(x=>x.Owner,StringComparer.OrdinalIgnoreCase)
      .ToDictionary(x=>x.Key,x=>x.Select(c=>c.Key).Distinct(StringComparer.Ordinal).Count(),
        StringComparer.OrdinalIgnoreCase);
    Log("TEXT_PRIORIDADES | "+rel+" | "+String.Join(", ",
       sizes.OrderBy(x=>x.Value).Select(x=>x.Key+":"+x.Value)));
    return changes.Select((c,i)=>new {Change=c,Index=i})
      .OrderBy(x=>sizes[x.Change.Owner]).ThenBy(x=>x.Index)
      .Select(x=>x.Change).ToList();
  }
  static List<ModRule> ReadRules(){
    var rules=new List<ModRule>();
    string config=Path.Combine(Mods,"modload_order.json");
    textPriorityMode="changes";preferGameBodyScales=false;
    if(!File.Exists(config))return rules;
    try {
      var man=Obj(js.DeserializeObject(File.ReadAllText(config,Encoding.UTF8)));
      Require(S(Get(man,"schema"))=="senran-modload-order-v1","Schema de prioridades invalido");
      object bodyPreference;
      if(man.TryGetValue("prefer_game_body_scales",out bodyPreference) && bodyPreference!=null)
        preferGameBodyScales=Convert.ToBoolean(bodyPreference);
      if(preferGameBodyScales)
        Log("BODY_SCALES_PREFERIR_GAME | editor externo original | GameData preservado");
      object mode;
      if(man.TryGetValue("text_priority_mode",out mode)&&mode!=null){
        string value=S(mode).Trim().ToLowerInvariant();
        Require(value=="changes"||value=="manual","Modo TEXT invalido");
        textPriorityMode=value;
      }
      var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
      foreach(object x in Arr(Get(man,"mods"))){
        var item=Obj(x);string path=Safe(S(Get(item,"path"))).TrimEnd('/');
        Require(!path.StartsWith("_",StringComparison.OrdinalIgnoreCase)&&seen.Add(path),"Prioridade duplicada/insegura: "+path);
        int priority=I(Get(item,"priority"));
        Require(priority>=0&&priority<1000000,"Prioridade fora dos limites: "+path);
        bool enabled=Convert.ToBoolean(Get(item,"enabled"));
        rules.Add(new ModRule { Path=path, Priority=priority, Enabled=enabled });
      }
      Log("ORDEM_CARREGADA | grupos="+rules.Count+" | prioridade maior vence");
    } catch(Exception ex){
      rules.Clear();textPriorityMode="changes";preferGameBodyScales=false;Log("ORDEM_INVALIDA | "+ex.Message+" | ordem alfabetica original mantida");
    }
    return rules;
  }
  static ModRule ForFile(string relative,List<ModRule> rules){
    ModRule best=null;
    foreach(var r in rules){
      if(relative.Equals(r.Path,StringComparison.OrdinalIgnoreCase)||
         relative.StartsWith(r.Path+"/",StringComparison.OrdinalIgnoreCase)){
        if(best==null||r.Path.Length>best.Path.Length)best=r;
      }
    }
    return best;
  }
  static string ModRelative(string file){return file.Substring(Mods.Length+1).Replace('\\','/');}
  static void Log(string s){File.AppendAllText(LogPath,DateTime.Now.ToString("s")+" | "+s+Environment.NewLine,Encoding.UTF8);}
  // V5.12: ZIPs reconhecidos pelo ASI NexusCompat não são mods CAT.
  // Verificar tamanho e SHA-256; nunca executar os arquivos BAT/PS1 contidos no ZIP.
  static bool NexusExePatchZip(string path){
    long len=new FileInfo(path).Length;
    if(len!=8640L && len!=4321L)return false;
    string sha;
    using(var h=SHA256.Create())using(var fd=File.OpenRead(path)){
      sha=BitConverter.ToString(h.ComputeHash(fd)).Replace("-","");
    }
    return (len==8640L && sha=="FEB44FD1741E251A6452D44EBA1DBE5BD34AA9B13655A998DD9031DA41E30AA3") ||
           (len==4321L && sha=="21B2D4E1F63247AB1B5FDF06EBD3E0E9CAADE844E3C6FF1F8195F1FE7CA0A342");
  }
  public static int Run(string gameRoot){
    Root=Path.GetFullPath(gameRoot).TrimEnd('\\','/');
    Mods=Path.Combine(Root,"modload");Cache=Path.Combine(Mods,"_override");
    Directory.CreateDirectory(Mods);LogPath=Path.Combine(Mods,"SenranBurstModLoad_Prepare.log");
    File.AppendAllText(LogPath,"Senran Burst ModLoader V0.2 RAR FALLBACK | GameData original intocado"+Environment.NewLine,new UTF8Encoding(false));
    Require(File.Exists(Path.Combine(Root,"SKBurstReNewal.exe"))&&Directory.Exists(Path.Combine(Root,"GameData")),"Pasta Burst Re:Newal invalida");
    // The ASI disables redirection if this step fails. Remove stale cache first.
    // Keep the last working override available while preparing this generation.
    foreach(var p in Directory.GetFiles(Path.Combine(Root,"GameData"),"*",SearchOption.AllDirectories)){
      string rel=p.Substring(Root.Length+1).Replace('\\','/');string name=Path.GetFileName(p);
      if(!index.ContainsKey(name))index[name]=new List<string>();index[name].Add(rel);
    }
    ReadPreferences();
    var rules=ReadRules();
    var mods=Directory.GetFiles(Mods,"*",SearchOption.AllDirectories).Where(p=>{
      string r=ModRelative(p);
      string[] dirs=r.Split('/');
      if(dirs.Any(x=>x.Equals("_override",StringComparison.OrdinalIgnoreCase)||x.Equals("_desativados",StringComparison.OrdinalIgnoreCase)||x.Equals("_sistema",StringComparison.OrdinalIgnoreCase)||x.Equals("_v5_work",StringComparison.OrdinalIgnoreCase)||x.StartsWith(".")))return false;
      if(disabledFiles.Contains(r)) { Log("ARQUIVO_DESATIVADO | "+r); return false; }
      if(!r.EndsWith(".cat",StringComparison.OrdinalIgnoreCase)&&
         !r.EndsWith(".zip",StringComparison.OrdinalIgnoreCase)&&
         !r.EndsWith(".rar",StringComparison.OrdinalIgnoreCase)&&
         !r.EndsWith(".7z",StringComparison.OrdinalIgnoreCase)&&!RawExtension(r))return false;
      var rule=ForFile(r,rules);
      if(rule!=null&&!rule.Enabled){Log("MOD_DESATIVADO | "+r+" | grupo="+rule.Path);return false;}
      return true;
    }).OrderBy(p=>{var rule=ForFile(ModRelative(p),rules);return rule==null?1000000:rule.Priority;})
      .ThenBy(p=>ModRelative(p),StringComparer.OrdinalIgnoreCase).ToList();
    totalMods=mods.Count;int skippedMods=0,skippedCats=0;
    foreach(string f in mods){string relative=f.Substring(Mods.Length+1).Replace('\\','/');currentOrder++;Log("LENDO "+relative);
      var oldCounts=edits.ToDictionary(x=>x.Key,x=>x.Value.Count,StringComparer.OrdinalIgnoreCase);
      var oldEditOrder=new Dictionary<string,int>(editOrder,StringComparer.OrdinalIgnoreCase);
      int oldTotal=resourceEdits;
      try {
        Require(new FileInfo(f).Length<=8L*1024*1024*1024,"Mod excede 8 GiB: "+relative);

        if(f.EndsWith(".cat",StringComparison.OrdinalIgnoreCase)){
          Require(new FileInfo(f).Length<1024L*1024*1024,"CAT grande demais para processamento em memoria");
          DiffCandidate(relative,File.ReadAllBytes(f),relative);
        } else if(RawExtension(f))QueueRaw(relative,f,null,new FileInfo(f).Length,relative);
        else if(f.EndsWith(".rar",StringComparison.OrdinalIgnoreCase)||f.EndsWith(".7z",StringComparison.OrdinalIgnoreCase))
          ProcessTarArchive(f,relative);
        else ProcessZip(f,relative);
        CommitRaw();
      } catch(Exception ex) {
        // Um ZIP pode ter adicionado recursos antes de falhar: desfazer inteiramente este mod.
        foreach(string key in edits.Keys.ToList()){
          if(!oldCounts.ContainsKey(key))edits.Remove(key);
          else if(edits[key].Count>oldCounts[key])edits[key].RemoveRange(oldCounts[key],edits[key].Count-oldCounts[key]);
        }
        resourceEdits=oldTotal;pendingRaw.Clear();skippedMods++;
        editOrder=oldEditOrder;
        Log("MOD_IGNORADO | "+relative+" | "+ex.Message);
      }
    }
    // ACB (cue metadata) and AWB (audio) with matching basenames should
    // generally be kept as a pair from the same mod. Warn, do not guess.
    foreach(var acb in rawAssets.Values.Where(x=>x.Rel.EndsWith(".acb",StringComparison.OrdinalIgnoreCase))){
      RawAsset awb;
      string mate=acb.Rel.Substring(0,acb.Rel.Length-4)+".awb";
      if(rawAssets.TryGetValue(mate,out awb)&&!acb.Owner.Equals(awb.Owner,StringComparison.OrdinalIgnoreCase))
        Log("AVISO_PAR_AUDIO_MISTO | "+acb.Rel+"="+acb.Owner+" | "+mate+"="+awb.Owner);
    }
    // All-or-nothing, staging before making redirects visible.
    string staging=Path.Combine(Mods,"_v5_work");if(Directory.Exists(staging))Directory.Delete(staging,true);
    Directory.CreateDirectory(staging);int outputs=0;
    foreach(var pair in edits.OrderBy(x=>x.Key,StringComparer.OrdinalIgnoreCase)){
      try {
        if(UseGameBodyScales(pair.Key)){
          Log("BODY_SCALES_BASE_PRIORITARIA | "+pair.Key+" | ignorado patch para nao sobrescrever editor externo");
          continue;
        }
        RawAsset other;
        if(rawAssets.TryGetValue(pair.Key,out other)&&other.Order>=editOrder[pair.Key]){
          Log("CONFLITO_PRIORIDADE_ARQUIVO | "+pair.Key+" | vencedor="+other.Owner+" (arquivo completo)");
          continue;
        }
        byte[] result=Compose(pair.Key,pair.Value);
        if(Eq(result,Base(pair.Key)))continue;
        string file=Path.Combine(staging,pair.Key.Replace('/',Path.DirectorySeparatorChar));
        Directory.CreateDirectory(Path.GetDirectoryName(file));File.WriteAllBytes(file,result);outputs++;
        Log("PREPARADO "+pair.Key+" | "+pair.Value.Count+" contribuicoes | "+result.Length+" bytes | SHA256 "+Sha(result));
      } catch(Exception ex) {skippedCats++;Log("CAT_IGNORADO | "+pair.Key+" | "+ex.Message);}
    }
    int rawPrepared=0;
    foreach(var raw in rawAssets.Values.OrderBy(x=>x.Rel,StringComparer.OrdinalIgnoreCase)){
      try {
        if(UseGameBodyScales(raw.Rel)){
          Log("BODY_SCALES_BASE_PRIORITARIA | "+raw.Rel+" | mod ignorado="+raw.Owner+" | arquivo em GameData preservado");
          continue;
        }
        int editAt;
        if(editOrder.TryGetValue(raw.Rel,out editAt)&&editAt>raw.Order){
          Log("CONFLITO_PRIORIDADE_ARQUIVO | "+raw.Rel+" | CAT/patch tem prioridade sobre "+raw.Owner);
          continue;
        }
        string path=Path.Combine(staging,raw.Rel.Replace('/',Path.DirectorySeparatorChar));
        Directory.CreateDirectory(Path.GetDirectoryName(path));
        if(File.Exists(path))File.Delete(path);
        WriteRaw(raw,path);
        rawPrepared++;
        Log("ARQUIVO_PREPARADO | "+raw.Rel+" | vencedor="+raw.Owner+" | bytes="+raw.Size);
      }catch(Exception ex){
        skippedCats++;Log("ARQUIVO_IGNORADO | "+raw.Rel+" | "+ex.Message);
        string p=Path.Combine(staging,raw.Rel.Replace('/',Path.DirectorySeparatorChar));
        if(File.Exists(p))File.Delete(p);
      }
    }
    string oldCache=Path.Combine(Mods,"_sistema","cache_pre_v515");
    Directory.CreateDirectory(Path.GetDirectoryName(oldCache));
    if(Directory.Exists(oldCache))Directory.Delete(oldCache,true);
    bool hadCache=Directory.Exists(Cache);
    if(hadCache)Directory.Move(Cache,oldCache);
    try {Directory.Move(staging,Cache);}
    catch {if(hadCache && Directory.Exists(oldCache) && !Directory.Exists(Cache))
      Directory.Move(oldCache,Cache);throw;}
    try {if(Directory.Exists(oldCache))Directory.Delete(oldCache,true);}
    catch(Exception ex){Log("AVISO_CACHE_ANTERIOR_NAO_REMOVIDO | "+ex.Message);}
    if(ArchiveTemp!=null && Directory.Exists(ArchiveTemp)){
      try {Directory.Delete(ArchiveTemp,true);}catch(Exception e){Log("LIMPEZA_CACHE_ARQUIVO_FALHOU | "+e.Message);}
    }
    Log((skippedMods>0||skippedCats>0||ignoredAssets>0||ignoredOptional>0?"OK_PARCIAL":"OK_COMPLETO")+" | mods="+totalMods+" | recursos="+resourceEdits+" | CATs="+outputs+" | bin_acb_awb="+rawPrepared+
      " | mods_ignorados="+skippedMods+" | cats_ignorados="+skippedCats+" | recursos_ignorados="+ignoredAssets+" | DDS_opcionais_ignoradas="+ignoredOptional);
    if(skippedMods>0||skippedCats>0||ignoredAssets>0||ignoredOptional>0)Log("AVISO: alguns mods nao foram aplicados; consulte MOD_IGNORADO/CAT_IGNORADO. GameData nao foi alterada.");
    return 0;
  }
 }
}
