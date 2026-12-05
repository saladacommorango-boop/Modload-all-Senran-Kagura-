# Compilar o motor / Build the engine

## Português

Em uma sessão nova do **Windows PowerShell 5.1**, abra a pasta `burst` do repositório e execute o bloco abaixo. Ele apenas verifica o hash e compila o motor na memória da sessão, usando as mesmas referências do preparador. Não inicia o jogo nem produz o ASI. Não requer administrador.

```powershell
$code = Join-Path (Get-Location).Path 'modload/ModLoadEngineBurst.cs'
$expected = (Get-Content -Raw 'modload/ENGINE_SHA256.txt').Trim()
$actual = (Get-FileHash -LiteralPath $code -Algorithm SHA256).Hash
if ($actual -ne $expected) { throw 'Engine SHA-256 divergente / mismatch' }
Add-Type -Path $code -ReferencedAssemblies @('System.Core.dll','System.IO.Compression.dll','System.IO.Compression.FileSystem.dll','System.Web.Extensions.dll') -IgnoreWarnings -ErrorAction Stop
[SenranModLoad.Engine]::BuildId()
```

Identificador esperado: `BURST_V0.2_RAR_FALLBACK_CAT_OVERLAY`. O preparador `modload/MODLOAD_PREPARAR_BURST.ps1` compila e executa o motor durante o uso normal. Não desative a verificação de integridade. O código-fonte nativo do ASI não foi fornecido.

## English

Run the block above in a fresh **Windows PowerShell 5.1** session from the repository's `burst` directory. It verifies the engine hash and compiles the engine into the session, using the same references as the preparation script. It neither launches the game nor builds the ASI. No administrator rights are required. Expected build ID: `BURST_V0.2_RAR_FALLBACK_CAT_OVERLAY`. Native ASI source was not supplied. Do not bypass integrity checks.

## Limitação / Limitation

Organização e hashes verificados; não houve compilação no Windows nesta revisão. / Packaging and hashes verified; Windows compilation was not run in this review.
