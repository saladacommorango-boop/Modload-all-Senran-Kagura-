# Gkariel ModLoad — SENRAN KAGURA Burst Re:Newal

**Português (Brasil)** | [English](README.en.md) | [Todos os jogos](../README.md)

ModLoader não oficial de GK para Burst Re:Newal (PC / Windows x64). Pacote público **V3 Beta**, motor **V0.2 Beta**. Prepara a camada `modload/_override`, sem substituir `GameData` ou o executável. O carregamento básico foi relatado como funcional na Steam 1.04; nem todos os tipos de mod foram testados.

## Download

Na [Release Burst](../../../releases/tag/burst-v3-beta), baixe `Senran_Burst_ModLoader_V3_Beta.zip` para jogar. O pacote `Senran_Burst_ModLoader_V0.2_Engine_Source.zip` contém apenas o código disponível do motor e não é um instalador. A tradução PT-BR é separada.

## Requisitos e instalação

- Windows x64, Windows PowerShell 5.1, .NET Framework 4.x (4.8 recomendado).
- Jogo instalado com `SKBurstReNewal.exe` e `GameData`.
- ASI Loader x64 compatível. A `dinput8.dll` fornecida é a mesma do Estival; o binário exato ainda não foi validado independentemente no Burst nesta revisão. Preserve o carregador funcional existente e faça backup antes de substituir DLLs.
- Chrome ou Edge recente para o gerenciador HTML opcional. Python e internet não são necessários para o uso normal.

1. Feche o jogo. Extraia o conteúdo do ZIP principal na pasta do `SKBurstReNewal.exe`, sem apagar ou substituir `GameData`.
2. Coloque os mods compatíveis em `modload`; mantenha os ZIPs diferenciais com `modload.json` intactos.
3. Abra `GERENCIADOR_MODLOAD.html` para ordenar, ativar ou desativar mods. Inglês é o padrão; o botão PT-BR troca o idioma. Escolha a pasta do jogo, atualize a lista após adicionar mods e salve. Menor posição numérica visível = maior prioridade; mods não cadastrados podem ter precedência.
4. Inicie o jogo. A preparação inicial pode apresentar tela preta temporária. Consulte os logs se persistir.

```text
Pasta do Burst/
├── SKBurstReNewal.exe       (já instalado)
├── GameData/                (preservar)
├── dinput8.dll
├── SenranBurstModLoad.asi
├── GERENCIADOR_MODLOAD.html
└── modload/
    ├── ModLoadEngineBurst.cs
    ├── ENGINE_SHA256.txt
    ├── MODLOAD_PREPARAR_BURST.ps1
    └── SeuMod.zip           (exemplo)
```

## Recursos e limites

- ZIP, CAT, BIN, ACB e AWB compatíveis são reconhecidos. Alguns CATs de textura podem ser mesclados; outros seguem prioridade ou podem ser ignorados.
- **RAR falhou em teste real**. RAR/7z são experimentais. Extraia mods convencionais em uma subpasta de `modload` preservando caminhos; não extraia ZIPs diferenciais.
- `EN.cat`, `AdvText.cat` e `Sub.cat` usam prioridade por arquivo inteiro, **sem mesclagem de registros** como no Estival. Não ative as duas variantes da tradução ao mesmo tempo.
- O ModLoader não libera DLCs. Windows 7/8.1 e outras versões do jogo não foram testados.

## Diagnóstico e remoção

Consulte `SenranBurstModLoad.log` e `modload/SenranBurstModLoad_Prepare.log`. Para a tradução PT-BR RC1.8 Dual Base, `aceitos=11 | ignorados=3` e `OK_PARCIAL` podem ser esperados exclusivamente quando os três ignorados são os patches de texto da outra base (1.00 ou Steam 1.04). Verifique os recursos rejeitados; isso não prova a exibição correta. Pacotes anteriores de base única normalmente apresentam `aceitos=11 | ignorados=0`.

Para desativar um mod, desmarque-o e salve, ou retire-o. Para desativar o ModLoader, feche o jogo e retire `SenranBurstModLoad.asi`. Preserve uma DLL compartilhada se outros mods dependerem dela. Faça backup dos mods e configurações antes de remover `modload`. Não apague `GameData`.

[Manual completo PT-BR](README_PT-BR.txt).

## Código e licenças

[BUILD.md](BUILD.md) explica como verificar e compilar **somente o motor C#**. O fonte nativo do ASI não está incluído. O pacote de código não permite reconstruir todos os binários do ModLoader.

[Licença MIT](LICENSE.txt) · [Créditos](CREDITS.txt) · [Licença do Ultimate ASI Loader](LICENSE_Ultimate_ASI_Loader.txt) · [Avisos de terceiros](THIRD_PARTY_NOTICES.txt).

Projeto de fãs não oficial, sem arquivos completos do jogo, executável do jogo ou tradução incluídos.
