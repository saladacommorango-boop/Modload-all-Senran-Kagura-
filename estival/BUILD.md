# Compilar o motor / Build the engine

[Português](#português) | [English](#english)

## Português

O motor V5.25 é compilado pelo Windows PowerShell com `Add-Type` e .NET Framework. O código nativo do ASI não está disponível neste pacote. Estas instruções verificam **somente o motor C#**, sem iniciar o jogo, preparar mods ou gerar o ASI.

Em uma sessão nova do **Windows PowerShell** (não é necessário executar como administrador), abra a pasta `estival` do repositório e use:

```powershell
$code = Join-Path (Get-Location).Path 'modload/ModLoadEngineV5.cs'
$expected = (Get-Content -Raw 'modload/ENGINE_SHA256.txt').Trim()
$actual = (Get-FileHash -LiteralPath $code -Algorithm SHA256).Hash
if ($actual -ne $expected) { throw 'Engine SHA-256 divergente / mismatch' }
Add-Type -Path $code -ReferencedAssemblies @('System.Core.dll','System.IO.Compression.dll','System.IO.Compression.FileSystem.dll','System.Web.Extensions.dll') -IgnoreWarnings -ErrorAction Stop
[SenranModLoad.Engine]::BuildId()
```

O identificador esperado é `V5.25_BODY_SCALES_PREFER_GAME`. Esse comando compila o motor na sessão; não gera uma DLL distribuível nem um ASI. Na instalação normal, `modload/MODLOAD_PREPARAR_V5.ps1` faz a verificação, compila e chama o motor automaticamente.

Se modificar o código, revise-o, teste-o e atualize `modload/ENGINE_SHA256.txt` para a nova versão. Preserve os nomes e a estrutura dos scripts. Não desative a verificação para contornar uma divergência de integridade. `.gitattributes` protege os bytes dos arquivos originais contra normalização de finais de linha pelo Git.

## English

The V5.25 engine uses Windows PowerShell `Add-Type` and .NET Framework. Native ASI source is not available in this package. The PowerShell block above verifies and compiles **only the C# engine**, without launching the game, preparing mods or producing the ASI. Run it in a fresh Windows PowerShell session from the repository's `estival` directory; administrator rights are not required.

The expected build identifier is `V5.25_BODY_SCALES_PREFER_GAME`. This compiles the engine into the session, not into a distributable DLL or ASI. In a normal installation, `modload/MODLOAD_PREPARAR_V5.ps1` verifies, compiles and invokes the engine automatically.

If you change the engine, review and test your changes, then update `modload/ENGINE_SHA256.txt` for the new build. Preserve script names and layout. Do not bypass integrity checking to work around mismatches. `.gitattributes` prevents Git line-ending normalization of the original files.

## Limitação / Limitation

Esta organização foi verificada por integridade e comparação de bytes. A compilação no Windows não foi executada nesta revisão. / This packaging was checked for integrity and byte equality. Windows compilation was not run in this review.
