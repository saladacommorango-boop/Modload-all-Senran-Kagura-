# Senran ModLoader V5.25 - GK. Preparacao local de legendas USM, cache e diagnosticos.
# O ZIP contem SOMENTE as legendas; os videos completos sao obtidos da instalacao do usuario.
# Nao altera nenhum arquivo em GameData, Movie ou Movies.
param(
    [string]$GameRoot = '',
    [switch]$WarmOnly,
    [switch]$FailOnError
)
$ErrorActionPreference = 'Stop'
# Por padrao, deduz o caminho do proprio script: <jogo>\modload\USM_PREPARAR_V5_10.ps1.
# Nao passa GameRoot com barra final via CMD: PowerShell pode receber aspas literais.
$scriptFolder = Split-Path -Parent $MyInvocation.MyCommand.Path
$detectedRoot = Split-Path -Parent $scriptFolder
$rootArg = if ([string]::IsNullOrWhiteSpace($GameRoot)) { $detectedRoot } else { $GameRoot.Trim().Trim('"') }
try {
    $root = [IO.Path]::GetFullPath($rootArg).TrimEnd([char[]]@('\','/'))
} catch {
    throw ('Pasta do jogo invalida: '+$_.Exception.Message+'. Execute o CMD na pasta do SKEstivalVersus.exe.')
}
$modRoot = Join-Path $root 'modload'
$logPath = Join-Path $modRoot 'SenranModLoad_USM.log'
$cacheRoot = Join-Path $modRoot '_usm_cache'
$overlayRoot = Join-Path $modRoot '_override'

function Log-USM([string]$line) {
    $message = (Get-Date).ToString('s') + ' | ' + $line + [Environment]::NewLine
    [IO.File]::AppendAllText($logPath, $message, [Text.UTF8Encoding]::new($false))
}
function Assert-USM([bool]$condition, [string]$message) {
    if (-not $condition) { throw $message }
}
function Hash-USM([byte[]]$bytes) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-', '').ToLowerInvariant() }
    finally { $sha.Dispose() }
}
function Read-Exact-USM([IO.FileStream]$stream, [long]$position, [int]$length) {
    [void]$stream.Seek($position, [IO.SeekOrigin]::Begin)
    $buffer = New-Object byte[] $length
    $n = 0
    while ($n -lt $length) {
        $got = $stream.Read($buffer, $n, $length - $n)
        if ($got -le 0) { throw 'Leitura incompleta do video original' }
        $n += $got
    }
    return ,$buffer
}
function Read-VideoManifest([string]$zipPath) {
    $zip = [IO.Compression.ZipFile]::OpenRead($zipPath)
    try {
        $entry = $zip.GetEntry('Extras/USM_LEGENDAS.json')
        Assert-USM ($null -ne $entry) 'O ZIP nao possui Extras/USM_LEGENDAS.json'
        Assert-USM ($entry.Length -gt 16 -and $entry.Length -lt 1048576) 'Tamanho invalido do manifesto USM'
        $stream = $entry.Open()
        try {
            $mem = [IO.MemoryStream]::new()
            try { $stream.CopyTo($mem); $bytes = $mem.ToArray() }
            finally { $mem.Dispose() }
        } finally { $stream.Dispose() }
        $jsonHash = Hash-USM $bytes
        $json = [Text.Encoding]::UTF8.GetString($bytes) | ConvertFrom-Json
        Assert-USM ($null -ne $json.video_files -and $json.encoding -eq 'UTF-16LE') 'Manifesto USM invalido ou codificacao inesperada'
        return @{ Manifest = $json; Sha256 = $jsonHash }
    } finally { $zip.Dispose() }
}
function Find-Original-USM([string]$filename) {
    $possibilities = @(
        'GameData/Movies', 'GameData/Movie', 'Movies', 'Movie'
    )
    foreach ($dir in $possibilities) {
        $candidate = Join-Path $root (($dir + '/' + $filename).Replace('/', [IO.Path]::DirectorySeparatorChar))
        if ([IO.File]::Exists($candidate)) {
            return @{ Original = $candidate; Relative = $dir + '/' + $filename }
        }
    }
    return $null
}
function Video-Segments-USM($video, [IO.FileInfo]$sourceInfo) {
    $segments = @($video.segments | Sort-Object -Property @{Expression={[long]$_.block_offset}})
    Assert-USM ($segments.Count -gt 0 -and $segments.Count -le 2048) 'Quantidade de blocos fora do limite'
    $normalized = New-Object 'System.Collections.Generic.List[object]'
    $source = [IO.FileStream]::new($sourceInfo.FullName, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
    try {
        [long]$lastEnd = 0
        foreach ($item in $segments) {
            [long]$offset = $item.block_offset
            [int]$cap = $item.capacity
            Assert-USM ($offset -ge $lastEnd -and $cap -gt 0 -and $cap -le 65536 -and ($cap % 2) -eq 0) 'Bloco de legenda fora de ordem ou invalido'
            Assert-USM ($offset -ge 0 -and $offset -le ($source.Length - $cap)) 'Offset de legenda fora dos limites do USM'
            $hash = [string]$item.original_sha256
            Assert-USM ($hash -match '^[a-fA-F0-9]{64}$') 'Hash de origem invalido'
            $data = [Convert]::FromBase64String([string]$item.translated_b64)
            Assert-USM ($data.Length -eq $cap) 'Traducao nao cabe no bloco original; recusando alteracao'
            $raw = Read-Exact-USM $source $offset $cap
            $actualHash = Hash-USM $raw
            if ($actualHash -ne $hash.ToLowerInvariant()) {
                Log-USM ('HASH_DIVERGENTE | ' + $sourceInfo.Name + ' | esperado_offset=0x' + $offset.ToString('X') + ' | SHA_esperado=' + $hash + ' | SHA_real=' + $actualHash)
                # Uma versao diferente do USM pode mudar os offsets; procurar a ANCORA inteira.
                # O limite de 2 MiB por lado impede busca demorada no video completo.
                [long]$found = [SenranModLoadV510.AnchorFinder]::Find($sourceInfo.FullName, $offset, $cap, $hash, 2097152)
                if ($found -lt 0) {
                    throw ('Bloco original incompativel: ' + $sourceInfo.Name + ' | offset 0x' + $offset.ToString('X') + ' | nao encontrado num raio de 2 MiB; sem modificacoes')
                }
                Log-USM ('ANCORA_RELOCALIZADA | ' + $sourceInfo.Name + ' | de=0x' + $offset.ToString('X') + ' | para=0x' + $found.ToString('X'))
                $offset = $found
            }
            Assert-USM ($offset -ge $lastEnd) 'Relocalizacao ambigua: blocos fora de ordem; video ignorado'
            $normalized.Add(@{ Offset = $offset; Data = $data; Capacity = $cap })
            $lastEnd = $offset + $cap
        }
    } finally { $source.Dispose() }
    return $normalized.ToArray()
}
function Check-Patched-USM([string]$cachePath, $segments, [long]$expectedSize) {
    if (-not [IO.File]::Exists($cachePath)) { return $false }
    $s = [IO.FileStream]::new($cachePath, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
    try {
        if ($s.Length -ne $expectedSize) { return $false }
        foreach ($seg in $segments) {
            $existing = Read-Exact-USM $s ([long]$seg.Offset) ([int]$seg.Capacity)
            if ((Hash-USM $existing) -ne (Hash-USM ([byte[]]$seg.Data))) { return $false }
        }
        return $true
    } finally { $s.Dispose() }
}

# Hard link evita manter duas copias gigantes no mesmo disco NTFS.
# Se o sistema nao suportar hard links, cai para copia normal.
$hardlinkSource = @'
using System;
using System.Runtime.InteropServices;
namespace SenranModLoadV510 {
 public static class Win32 {
  [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
  [return: MarshalAs(UnmanagedType.Bool)]
  public static extern bool CreateHardLink(string newFileName, string existingFileName, IntPtr securityAttributes);
 }
}
'@

# Metodo de busca limitada: nao assume que o USM Steam tenha os mesmos offsets do manifesto.
# Os offsets detectados so sao aceitos se o SHA-256 do bloco original coincidir integralmente.
$anchorFinderSource = @'
using System;
using System.IO;
using System.Security.Cryptography;
namespace SenranModLoadV510 {
 public static class AnchorFinder {
  static bool Equal(byte[] a, byte[] b) {
   if (a.Length != b.Length) return false;
   for (int i=0;i<a.Length;i++) if (a[i]!=b[i]) return false;
   return true;
  }
  static byte[] FromHex(string hex) {
   byte[] result=new byte[hex.Length/2];
   for(int i=0;i<result.Length;i++) result[i]=Convert.ToByte(hex.Substring(i*2,2),16);
   return result;
  }
  public static long Find(string path, long expected, int capacity, string sha, int radius) {
   byte[] wanted=FromHex(sha);
   using (FileStream f=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read)) {
    long start=Math.Max(0L,expected-radius);
    long end=Math.Min(f.Length-capacity,expected+radius);
    if (end<start) return -1L;
    using(SHA256 h=SHA256.Create()) {
     // Fast, SHA-verified near search. Observed Steam USM anchors are often
     // displaced by 0x34 bytes; probe that first but NEVER trust the offset
     // without verifying its original SHA-256. Other shifts also work.
     long nearStart=Math.Max(start,expected-512L);
     long nearEnd=Math.Min(end,expected+512L);
     if(nearEnd>=nearStart) {
      int nearCount=checked((int)(nearEnd-nearStart+capacity));
      byte[] local=new byte[nearCount];
      f.Position=nearStart;int used=0;
      while(used<nearCount) {
       int n=f.Read(local,used,nearCount-used);
       if(n==0) throw new IOException("Leitura curta de ancora USM (local)");
       used+=n;
      }
      long[] preferred=new long[]{expected+52L,expected-52L,expected+32L,expected-32L,
                                    expected+64L,expected-64L};
      foreach(long off in preferred) {
       if(off<nearStart || off>nearEnd)continue;
       if(Equal(h.ComputeHash(local,checked((int)(off-nearStart)),capacity),wanted))return off;
      }
      for(long diff=2L;diff<=512L;diff+=2L) {
       long a=expected+diff,b=expected-diff;
       if(a>=nearStart&&a<=nearEnd&&Equal(h.ComputeHash(local,checked((int)(a-nearStart)),capacity),wanted))return a;
       if(b>=nearStart&&b<=nearEnd&&Equal(h.ComputeHash(local,checked((int)(b-nearStart)),capacity),wanted))return b;
      }
     }
     // Conservative fallback: preserve the original wide-range search.
     int count=checked((int)(end-start+capacity));
     byte[] buffer=new byte[count];
     f.Position=start;int largeUsed=0;
     while(largeUsed<count) {
      int n=f.Read(buffer,largeUsed,count-largeUsed);
      if(n==0) throw new IOException("Leitura incompleta durante busca de bloco USM");
      largeUsed+=n;
     }
     long aligned=((start+31L)/32L)*32L;
     for(long off=aligned;off<=end;off+=32L) {
      if(Equal(h.ComputeHash(buffer,checked((int)(off-start)),capacity),wanted))return off;
     }
     long lower=Math.Max(start,expected-8192L);
     long upper=Math.Min(end,expected+8192L);
     if((lower&1L)!=0L) lower++;
     for(long off=lower;off<=upper;off+=2L) {
      if((off&31L)==0L) continue;
      if(Equal(h.ComputeHash(buffer,checked((int)(off-start)),capacity),wanted))return off;
     }
    }
    return -1L;
   }
  }
 }
}
'@

[IO.Directory]::CreateDirectory($modRoot) | Out-Null
Log-USM ('INICIO_V5.25 | warm_only=' + $WarmOnly.ToString() + ' | estrito=' + $FailOnError.ToString())
Log-USM ('RAIZ_DETECTADA | ' + $root)
try {
    Assert-USM ([IO.File]::Exists((Join-Path $root 'SKEstivalVersus.exe'))) 'SKEstivalVersus.exe nao encontrado na pasta detectada'
    Assert-USM ([IO.Directory]::Exists((Join-Path $root 'GameData'))) 'GameData nao encontrada na pasta detectada'
    Add-Type -AssemblyName System.IO.Compression
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    if (-not ('SenranModLoadV510.Win32' -as [type])) {
        Add-Type -TypeDefinition $hardlinkSource -Language CSharp -ErrorAction Stop
    }
    if (-not ('SenranModLoadV510.AnchorFinder' -as [type])) {
        Add-Type -TypeDefinition $anchorFinderSource -Language CSharp -ErrorAction Stop
    }
    # Pacotes públicos da tradução agora são ZIPs DIRETOS, sem ZIP aninhado:
    # é necessário selecionar a variante ativa antes de montar legendas USM.
    $resourceZip = Join-Path $modRoot 'SENRAN_ESTIVAL_PTBR_1.0.8_MODLOAD_RECURSOS.zip'
    if (-not [IO.File]::Exists($resourceZip)) {
        $variantNames = @(
            'SENRAN_ESTIVAL_PTBR_108_01_COMPLETA_ROUPAS_GRAFICOS.zip',
            'SENRAN_ESTIVAL_PTBR_108_02_NOMES_ORIGINAIS_GRAFICOS.zip',
            'SENRAN_ESTIVAL_PTBR_108_03_TEXTOS_ROUPAS_PTBR.zip'
        )
        # Prioridades também podem desativar uma das variantes.
        $orderRules = @()
        $orderFile = Join-Path $modRoot 'modload_order.json'
        if ([IO.File]::Exists($orderFile)) {
            try {
                $orderData = [IO.File]::ReadAllText($orderFile) | ConvertFrom-Json
                $orderRules = @($orderData.mods)
            }
            catch { Log-USM ('USM_ORDEM_INVALIDA | ' + $_.Exception.Message) }
        }
        $present = @()
        foreach ($variantName in $variantNames) {
            $candidate = Join-Path $modRoot $variantName
            $enabled = $true
            foreach ($r in $orderRules) {
                if ([string]$r.path -ieq $variantName) {
                    if ($null -ne $r.enabled) { $enabled = [bool]$r.enabled }
                    break
                }
            }
            if ($enabled -and [IO.File]::Exists($candidate)) { $present += $candidate }
        }
        if ($present.Count -eq 1) {
            $resourceZip = [string]$present[0]
            Log-USM ('USM_VARIANTE_PUBLICA | ' + [IO.Path]::GetFileName($resourceZip))
        }
        elseif ($present.Count -gt 1) {
            # Falha restrita às legendas: não escolher uma variante arbitrariamente.
            Log-USM ('USM_VARIANTES_MULTIPLAS | arquivos=' + $present.Count + ' | mantenha apenas 1 ZIP de textos')
            if ($FailOnError) { throw 'Variantes PT-BR duplicadas na pasta modload' }
            return
        }
    }
    if (-not [IO.File]::Exists($resourceZip)) {
        Log-USM 'USM_SEM_PACOTE | ZIP diferencial PT-BR ausente; os textos continuam funcionando'
        if ($FailOnError) { throw 'ZIP de recursos PT-BR ausente em modload' }
        return
    }
    $read = Read-VideoManifest $resourceZip
    $json = $read.Manifest
    $manifestHash = $read.Sha256
    Log-USM ('MANIFESTO_OK | videos=' + @($json.video_files).Count + ' | segmentos=' + $json.translated_segments)
    $done = 0
    $fail = 0
    foreach ($video in $json.video_files) {
        $name = [string]$video.name
        try {
            Assert-USM ($name -cmatch '^[A-Za-z0-9][A-Za-z0-9_.-]*\.usm$' -and $name -notmatch '\.\.') 'Nome USM inseguro'
            $found = Find-Original-USM $name
            if ($null -eq $found) {
                Log-USM ('ORIGINAL_AUSENTE | ' + $name + ' | procure em GameData/Movies')
                $fail++
                continue
            }
            $original = [string]$found.Original
            $rel = [string]$found.Relative
            $info = [IO.FileInfo]::new($original)
            Write-Host ('USM | ' + $name + ' | original=' + $info.Length + ' bytes')
            $segments = @(Video-Segments-USM $video $info)
            Log-USM ('ORIGINAL_VALIDADO | ' + $rel + ' | blocos=' + $segments.Count)
            $cacheFile = Join-Path $cacheRoot ($rel.Replace('/', [IO.Path]::DirectorySeparatorChar))
            $statePath = $cacheFile + '.v510.state.json'
            $anchorSignatureText = [string]::Join('|', [string[]]@($segments | ForEach-Object { ([string]$_.Offset) + ':' + ([string]$_.Capacity) }))
            $anchorSignature = Hash-USM ([Text.Encoding]::UTF8.GetBytes($anchorSignatureText))
            $stateText = (@{
                manifest_sha256 = $manifestHash;
                video = $name;
                source_relative = $rel;
                original_length = $info.Length;
                original_mtime_utc_ticks = $info.LastWriteTimeUtc.Ticks;
                segment_count = $segments.Count;
                anchor_sha256 = $anchorSignature
            } | ConvertTo-Json -Compress)
            $fresh = $false
            if ([IO.File]::Exists($cacheFile) -and [IO.File]::Exists($statePath)) {
                try {
                    $old = [IO.File]::ReadAllText($statePath, [Text.Encoding]::UTF8) | ConvertFrom-Json
                    if (($old.manifest_sha256 -eq $manifestHash) -and
                        ($old.source_relative -eq $rel) -and
                        ([long]$old.original_length -eq $info.Length) -and
                        ([long]$old.original_mtime_utc_ticks -eq $info.LastWriteTimeUtc.Ticks) -and
                        ([int]$old.segment_count -eq $segments.Count) -and
                        ($old.anchor_sha256 -eq $anchorSignature)) {
                        $fresh = Check-Patched-USM $cacheFile $segments $info.Length
                    }
                } catch { $fresh = $false }
            }
            if (-not $fresh) {
                [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($cacheFile)) | Out-Null
                $tmp = $cacheFile + '.part'
                if ([IO.File]::Exists($tmp)) { [IO.File]::Delete($tmp) }
                try {
                    [IO.File]::Copy($original, $tmp, $true)
                    $dest = [IO.FileStream]::new($tmp, [IO.FileMode]::Open, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
                    try {
                        foreach ($seg in $segments) {
                            [void]$dest.Seek([long]$seg.Offset, [IO.SeekOrigin]::Begin)
                            [byte[]]$data = $seg.Data
                            $dest.Write($data, 0, $data.Length)
                        }
                        $dest.Flush($true)
                    } finally { $dest.Dispose() }
                    Assert-USM (Check-Patched-USM $tmp $segments $info.Length) 'Falha na conferencia do USM reconstruido'
                    if ([IO.File]::Exists($cacheFile)) { [IO.File]::Delete($cacheFile) }
                    [IO.File]::Move($tmp, $cacheFile)
                    [IO.File]::WriteAllText($statePath, $stateText, [Text.UTF8Encoding]::new($false))
                    Log-USM ('VIDEO_RECONSTRUIDO | ' + $rel + ' | blocos=' + $segments.Count + ' | bytes=' + $info.Length)
                    Write-Host ('USM | cache reconstruido: ' + $name)
                } finally {
                    if ([IO.File]::Exists($tmp)) { [IO.File]::Delete($tmp) }
                }
            } else {
                Log-USM ('VIDEO_CACHE_REUTILIZADO | ' + $rel + ' | blocos=' + $segments.Count)
                Write-Host ('USM | cache ja pronto: ' + $name)
            }
            if (-not $WarmOnly) {
                $overlayFile = Join-Path $overlayRoot ($rel.Replace('/', [IO.Path]::DirectorySeparatorChar))
                [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($overlayFile)) | Out-Null
                if ([IO.File]::Exists($overlayFile)) { [IO.File]::Delete($overlayFile) }
                if ([SenranModLoadV510.Win32]::CreateHardLink($overlayFile, $cacheFile, [IntPtr]::Zero)) {
                    Log-USM ('USM_OVERLAY_HARDLINK_OK | ' + $rel)
                    Write-Host ('USM | redirecionamento preparado: ' + $name)
                } else {
                    [IO.File]::Copy($cacheFile, $overlayFile, $false)
                    Log-USM ('USM_OVERLAY_COPIA_OK | ' + $rel + ' | hardlink nao suportado')
                    Write-Host ('USM | redirecionamento preparado por copia: ' + $name)
                }
            }
            $done++
        } catch {
            $fail++
            Log-USM ('USM_IGNORADO | ' + $name + ' | ' + $_.Exception.Message)
            Write-Warning ('USM ignorado: ' + $name + ': ' + $_.Exception.Message)
        }
    }
    Log-USM ('FIM_V5.25 | videos_ok=' + $done + ' | videos_ignorados=' + $fail)
    Write-Host ('USM | videos preparados=' + $done + ' | ignorados=' + $fail)
    if ($FailOnError -and ($fail -gt 0 -or $done -eq 0)) { throw ('Preparo USM incompleto: ' + $done + ' OK, ' + $fail + ' ignorados. Verifique o log.') }
} catch {
    Log-USM ('USM_FALHA_GERAL | ' + $_.Exception.ToString())
    # Nunca inutilizar CATs e fontes por causa de um USM.
    if ($FailOnError) { throw }
}

