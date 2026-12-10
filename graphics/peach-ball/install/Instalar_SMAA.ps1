# Optional SMAA 1x dependencies. Downloads only the shader and two lookup-table headers.
# Upstream: https://github.com/iryoku/smaa (MIT; original notices retained).
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$root = $PSScriptRoot
$base = 'https://raw.githubusercontent.com/iryoku/smaa/master'
$tmp = Join-Path ([IO.Path]::GetTempPath()) ('GkarielSMAA_' + [Guid]::NewGuid().ToString('N'))
function Convert-Lut([string]$path, [string]$name, [int]$expected) {
    $source = [IO.File]::ReadAllText($path)
    $rx = '(?s)static\s+const\s+unsigned\s+char\s+' + [regex]::Escape($name) + '\s*\[\s*\]\s*=\s*\{(?<data>.*?)\}\s*;'
    $m = [regex]::Match($source, $rx)
    if (!$m.Success) { throw "Tabela ausente: $name" }
    $values = [regex]::Matches($m.Groups['data'].Value, '0x([0-9a-fA-F]{2})\b')
    if ($values.Count -ne $expected) { throw "Tamanho invalido de $name : $($values.Count)" }
    $bytes = New-Object byte[] $expected
    for ($i = 0; $i -lt $expected; $i++) { $bytes[$i] = [Convert]::ToByte($values[$i].Groups[1].Value, 16) }
    return ,$bytes
}
try {
    New-Item -ItemType Directory -Path $tmp | Out-Null
    Write-Host 'Baixando SMAA original (GitHub iryoku/smaa)...'
    foreach ($file in @('SMAA.hlsl','Textures/AreaTex.h','Textures/SearchTex.h')) {
        $name = Split-Path $file -Leaf
        Invoke-WebRequest -UseBasicParsing -Uri "$base/$file" -OutFile (Join-Path $tmp $name) -TimeoutSec 60
    }
    $hlsl = [IO.File]::ReadAllText((Join-Path $tmp 'SMAA.hlsl'))
    if ($hlsl.Length -lt 1000 -or $hlsl.Length -gt 180000 -or !$hlsl.Contains('SMAABlendingWeightCalculationPS')) { throw 'Shader original invalido.' }
    # Replace only effect-style sampler initializers with explicit slots.
    foreach ($pair in @(@('LinearSampler','s0'),@('PointSampler','s1'))) {
        $rx = [regex]::new(('(?s)\bSamplerState\s+' + $pair[0] + '\s*\{[^}]*\}\s*;'))
        if ($rx.Matches($hlsl).Count -ne 1) { throw ('Declaracao de sampler inesperada: ' + $pair[0]) }
        $hlsl = $rx.Replace($hlsl, ('SamplerState ' + $pair[0] + ' : register(' + $pair[1] + ');'), 1)
    }
    $area = Convert-Lut (Join-Path $tmp 'AreaTex.h') 'areaTexBytes' 179200
    $search = Convert-Lut (Join-Path $tmp 'SearchTex.h') 'searchTexBytes' 1024
    [IO.File]::WriteAllText((Join-Path $tmp 'GkarielSMAA.hlsl'), $hlsl, (New-Object System.Text.UTF8Encoding($false)))
    [IO.File]::WriteAllBytes((Join-Path $tmp 'GkarielSMAA_Area.bin'), $area)
    [IO.File]::WriteAllBytes((Join-Path $tmp 'GkarielSMAA_Search.bin'), $search)
    $sourceDir = Join-Path $root 'GkarielSMAA_Source'
    New-Item -ItemType Directory -Path $sourceDir -Force | Out-Null
    foreach ($name in @('SMAA.hlsl','AreaTex.h','SearchTex.h')) { Copy-Item -LiteralPath (Join-Path $tmp $name) -Destination $sourceDir -Force }
    Get-ChildItem -LiteralPath $sourceDir -File | Where-Object { $_.Extension -in '.h','.hlsl' } | Get-FileHash -Algorithm SHA256 | Format-List | Out-File (Join-Path $sourceDir 'SHA256.txt')
    foreach ($name in @('GkarielSMAA.hlsl','GkarielSMAA_Area.bin','GkarielSMAA_Search.bin')) { Copy-Item -LiteralPath (Join-Path $tmp $name) -Destination $root -Force }
    Write-Host 'SMAA instalado. Abra o jogo e use F7 ate o modo SMAA (2).'
    exit 0
} catch {
    Write-Host ('Falha na instalacao SMAA: ' + $_.Exception.Message) -ForegroundColor Red
    Write-Host 'FXAA, MSAA e o modo temporal nao dependem destes arquivos.'
    exit 1
} finally {
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
}
