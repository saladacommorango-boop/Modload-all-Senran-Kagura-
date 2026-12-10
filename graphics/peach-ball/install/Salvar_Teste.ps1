# Local-only test archive. Does not change the game or the configuration.
$ErrorActionPreference = 'Stop'
try {
    $root = $PSScriptRoot
    if (!(Test-Path -LiteralPath (Join-Path $root 'SKPeachBall.exe') -PathType Leaf)) { throw 'Run next to SKPeachBall.exe.' }
    if (Get-Process -Name 'SKPeachBall' -ErrorAction SilentlyContinue) { throw 'Close Peach Ball before collecting the log.' }
    $log = Join-Path $root 'GkarielGraphics.log'
    $ini = Join-Path $root 'GkarielGraphics.ini'
    if (!(Test-Path -LiteralPath $log -PathType Leaf) -or !(Test-Path -LiteralPath $ini -PathType Leaf)) { throw 'Log or INI not found. Run the game first.' }
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
    $out = Join-Path $root ('Teste_Gkariel_' + $stamp + '_' + [Guid]::NewGuid().ToString('N').Substring(0,8) + '.zip')
    Compress-Archive -LiteralPath @($log,$ini) -DestinationPath $out -CompressionLevel Optimal -ErrorAction Stop
    Write-Host ('Saved / Salvo: ' + $out)
    Write-Host 'Includes only GkarielGraphics.log and GkarielGraphics.ini.'
    Write-Host 'Save before changing profiles or launching the game again.'
    exit 0
} catch {
    Write-Host ('Error / Erro: ' + $_.Exception.Message) -ForegroundColor Red
    exit 1
}
