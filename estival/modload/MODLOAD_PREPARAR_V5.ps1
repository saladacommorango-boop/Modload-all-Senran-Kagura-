# Senran ModLoader V5.25 - GK. Preparacao de mods e extracao temporaria monitorada.
# Sem BAT: ASI executa este preparador automaticamente pelo PowerShell do Windows.
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Split-Path -Parent $here
$logfile = Join-Path $here 'SenranModLoad_Prepare.log'
$stateDir = Join-Path $here '_sistema'
$stampFile = Join-Path $stateDir 'cache_v521.json'
$forceFile = Join-Path $stateDir 'REBUILD_REQUIRED.flag'
$utf8 = New-Object System.Text.UTF8Encoding($false)
function Write-Log([string]$s) {
    [IO.File]::AppendAllText($logfile, $s + [Environment]::NewLine, $utf8)
}
function File-Stamp([string]$path, [string]$prefix) {
    if (-not [IO.File]::Exists($path)) { return $prefix+'|AUSENTE' }
    $f = New-Object IO.FileInfo($path)
    return $prefix+'|'+$f.Length+'|'+$f.LastWriteTimeUtc.Ticks
}
function Get-InputRows {
    $rows = New-Object 'System.Collections.Generic.List[string]'
    foreach ($item in @('ModLoadEngineV5.cs','ENGINE_SHA256.txt','MODLOAD_PREPARAR_V5.ps1',
                         'USM_PREPARAR_V5_10.ps1','modload_order.json','modload_preferences.json')) {
        $rows.Add((File-Stamp (Join-Path $here $item) ('CONFIG/'+$item)))
    }
    $rows.Add((File-Stamp (Join-Path $root 'SKEstivalVersus.exe') 'GAME/EXE'))
    # Only game-installed mods; skip caches, backups, disabled files and hidden directories.
    $queue = New-Object 'System.Collections.Generic.Queue[string]'
    $queue.Enqueue($here)
    while($queue.Count -gt 0) {
        $dir = $queue.Dequeue()
        foreach($sub in [IO.Directory]::GetDirectories($dir)) {
            $entry = New-Object IO.DirectoryInfo($sub)
            if (($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { continue }
            if($entry.Name.StartsWith('.') -or @('_override','_sistema','_desativados','_v5_work','_usm_cache') -contains $entry.Name.ToLowerInvariant()) { continue }
            $queue.Enqueue($sub)
        }
        foreach($f in [IO.Directory]::GetFiles($dir)) {
            if (@('.cat','.zip','.rar','.7z','.bin','.acb','.awb') -notcontains [IO.Path]::GetExtension($f).ToLowerInvariant()) { continue }
            $rel = $f.Substring($here.Length+1).Replace('\','/')
            $rows.Add((File-Stamp $f ('MOD/'+$rel)))
        }
    }
    $a = $rows.ToArray()
    [Array]::Sort($a, [StringComparer]::OrdinalIgnoreCase)
    return $a
}
function Digest-Rows([string[]]$rows) {
    $raw = [Text.Encoding]::UTF8.GetBytes([String]::Join("`n", $rows))
    $sha = [Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($sha.ComputeHash($raw)).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
}
function Get-OutputRows {
    $overlay = Join-Path $here '_override'
    $rows = New-Object 'System.Collections.Generic.List[string]'
    if (![IO.Directory]::Exists($overlay)) { return $rows.ToArray() }
    foreach($f in [IO.Directory]::GetFiles($overlay,'*',[IO.SearchOption]::AllDirectories)) {
        $rel = $f.Substring($overlay.Length+1).Replace('\','/')
        $rows.Add((File-Stamp $f $rel))
    }
    $a = $rows.ToArray()
    [Array]::Sort($a, [StringComparer]::OrdinalIgnoreCase)
    return $a
}
function Get-OriginalRows([string[]]$outputs) {
    $rows = New-Object 'System.Collections.Generic.List[string]'
    foreach($entry in $outputs) {
        $rel = ($entry -split '\|',2)[0]
        if (!$rel.StartsWith('GameData/',[StringComparison]::OrdinalIgnoreCase)) { continue }
        $src = Join-Path $root ($rel.Replace('/',[IO.Path]::DirectorySeparatorChar))
        $rows.Add((File-Stamp $src $rel))
    }
    $a = $rows.ToArray()
    [Array]::Sort($a, [StringComparer]::OrdinalIgnoreCase)
    return $a
}
function Get-Settings {
    $f = Join-Path $here 'modload_preferences.json'
    $opt = @{ fast_start=$true; verify='metadata' }
    if([IO.File]::Exists($f)) {
        try {
            $json = [IO.File]::ReadAllText($f) | ConvertFrom-Json
            if($null -ne $json.fast_start) { $opt.fast_start = [bool]$json.fast_start }
            if($json.verify -eq 'strict') { $opt.verify = 'strict' }
        } catch { Write-Log 'OPCOES_FAST_INVALIDAS | modo seguro: reconstruir'; $opt.fast_start=$false }
    }
    return $opt
}
function Get-StrictDigest([string[]]$inputs) {
    # Strict mode: read the entire contents of enabled archives (slow by design).
    $all = New-Object 'System.Collections.Generic.List[string]'
    foreach($entry in $inputs) {
        if($entry.StartsWith('MOD/')) {
            $rel = ($entry.Substring(4) -split '\|',2)[0]
            $p = Join-Path $here ($rel.Replace('/',[IO.Path]::DirectorySeparatorChar))
            $h = (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash
            $all.Add($rel+'|'+$h)
        }
    }
    return (Digest-Rows ($all.ToArray()))
}
# Always verify the small engine source hash, even for a fast-cache hit.
[IO.File]::WriteAllText($logfile,'MODLOAD_PREPARE_V5.25 | INICIO | '+(Get-Date).ToString('s')+[Environment]::NewLine,$utf8)
try {
    [IO.Directory]::CreateDirectory($stateDir) | Out-Null
    $code = Join-Path $here 'ModLoadEngineV5.cs'
    $shaFile = Join-Path $here 'ENGINE_SHA256.txt'
    if(![IO.File]::Exists($code) -or ![IO.File]::Exists($shaFile)) { throw 'Engine/SHA ausente: instalacao incompleta' }
    $expected = [IO.File]::ReadAllText($shaFile).Trim().ToLowerInvariant()
    $actual = (Get-FileHash -LiteralPath $code -Algorithm SHA256).Hash.ToLowerInvariant()
    if($expected -ne $actual) { throw 'Engine SHA256 divergente: reinstale a V5.25' }
    $settings = Get-Settings
    $inputs = @(Get-InputRows)
    $signature = Digest-Rows $inputs
    $strict = if($settings.verify -eq 'strict') { Get-StrictDigest $inputs } else { '' }
    $forced = [IO.File]::Exists($forceFile)
    if($settings.fast_start -and !$forced -and [IO.File]::Exists($stampFile)) {
        try {
            $state = [IO.File]::ReadAllText($stampFile) | ConvertFrom-Json
            if($state.schema -eq 'senran-cache-v521' -and $state.signature -eq $signature -and
               $state.strict -eq $strict -and @($state.outputs).Count -gt 0) {
                $outNow = @(Get-OutputRows)
                $origNow = @(Get-OriginalRows $outNow)
                if(([String]::Join("`n",@($state.outputs))) -ceq ([String]::Join("`n",$outNow)) -and
                   ([String]::Join("`n",@($state.originals))) -ceq ([String]::Join("`n",$origNow))) {
                    Write-Log ('CACHE_REUTILIZADO | arquivos='+$outNow.Count+' | nenhum CAT/ZIP/RAR reprocessado')
                    exit 0
                }
            }
        } catch { Write-Log ('CACHE_VERIFICACAO_INVALIDA | '+$_.Exception.Message) }
    }
    Write-Log ('CACHE_RECONSTRUIR | '+$(if($forced){'solicitado pelo gerenciador'}else{'mod/config/original/arquivo de cache alterado'}))
    Add-Type -Path $code -ReferencedAssemblies @('System.Core.dll','System.IO.Compression.dll',
      'System.IO.Compression.FileSystem.dll','System.Web.Extensions.dll') -IgnoreWarnings -ErrorAction Stop
    Write-Log ('COMPILACAO_OK | '+[SenranModLoad.Engine]::BuildId())
    $ret = [SenranModLoad.Engine]::Run($root)
    if($ret -ne 0) { throw ('Preparador retornou '+$ret) }
    $usmScript = Join-Path $here 'USM_PREPARAR_V5_10.ps1'
    if([IO.File]::Exists($usmScript)) {
        try { & $usmScript }
        catch { Write-Log ('USM_FALHA_NAO_FATAL | '+$_.Exception.Message) }
    }
    $outputs = @(Get-OutputRows)
    if($outputs.Count -gt 0) {
        $originals = @(Get-OriginalRows $outputs)
        $state = [ordered]@{schema='senran-cache-v521'; signature=$signature; strict=$strict;
            outputs=$outputs; originals=$originals; created=(Get-Date).ToString('s') }
        $tmp = $stampFile+'.new'
        [IO.File]::WriteAllText($tmp,($state | ConvertTo-Json -Depth 5),$utf8)
        if([IO.File]::Exists($stampFile)) { [IO.File]::Delete($stampFile) }
        [IO.File]::Move($tmp,$stampFile)
        Write-Log ('CACHE_SALVO | arquivos='+$outputs.Count)
    } else { Write-Log 'CACHE_VAZIO | nao ha recursos para memorizar' }
    if([IO.File]::Exists($forceFile)) { [IO.File]::Delete($forceFile) }
    exit 0
} catch {
    Write-Log ('[FALHA_V5.25] '+$_.Exception.ToString())
    exit 42
}
