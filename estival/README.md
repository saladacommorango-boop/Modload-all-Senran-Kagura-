# Gkariel ModLoad — SENRAN KAGURA Estival Versus

**Português (Brasil)** | [English](README.en.md)

ModLoader independente para **SENRAN KAGURA ESTIVAL VERSUS (PC / Windows x64)**, voltado a traduções, texturas e mods da comunidade. Esta publicação é a versão pública **V1**, com o motor interno **V5.25 Beta**. Não é uma versão universal para os outros jogos da franquia.

[Todos os jogos / All games](../README.md)

## Download

Acesse a seção [Releases](../../../releases/tag/v1.0-beta) deste repositório e baixe **`Senran_Estival_ModLoader_V1.zip`**. Esse é o pacote para jogadores. A tradução PT-BR é distribuída separadamente e não faz parte deste download.

O arquivo `Senran_Estival_ModLoader_V5.25_Engine_Source.zip` é o pacote de código-fonte do motor; ele não funciona sozinho como ModLoader instalado. Os arquivos automáticos “Source code” do GitHub também não substituem o ZIP para jogadores.

## Requisitos

- SENRAN KAGURA ESTIVAL VERSUS para PC, edição Steam, com `SKEstivalVersus.exe`.
- Windows x64, Windows PowerShell e .NET Framework; Windows 7/8.1 não validados.
- Chrome ou Edge para o gerenciador HTML (opcional para ordenar mods, após configurar as prioridades).

Não é necessário instalar Python. O pacote de jogadores contém o Ultimate ASI Loader x64 de ThirteenAG.

## Instalação

1. Feche o jogo. Na Steam, localize os arquivos instalados do Estival Versus.
2. Faça backup de qualquer `dinput8.dll` existente e evite instalar carregadores conflitantes.
3. Extraia o **conteúdo** do ZIP principal na pasta que contém `SKEstivalVersus.exe`, sem substituir a pasta `GameData`.
4. Coloque os ZIPs de mods compatíveis dentro da pasta `modload`, sem extrair. Se um RAR/7z não for reconhecido, extraia seu conteúdo em uma subpasta separada de `modload`.
5. Inicie o jogo pela Steam. A primeira execução pode levar mais tempo por causa da preparação do cache. Se a tela preta persistir, consulte os logs.
6. Para ativar, desativar e organizar mods, abra `GERENCIADOR_MODLOAD.html` em Chrome/Edge e autorize a pasta `modload`. O gerenciador salva `modload_order.json`.

```text
Pasta do jogo/
├── SKEstivalVersus.exe         (já instalado pela Steam)
├── GameData/                   (preservar)
├── dinput8.dll
├── SenranModLoad_V5.asi
├── GERENCIADOR_MODLOAD.html
└── modload/
    ├── ModLoadEngineV5.cs
    ├── ENGINE_SHA256.txt
    ├── MODLOAD_PREPARAR_V5.ps1
    ├── USM_PREPARAR_V5_10.ps1
    └── SeuMod.zip              (exemplo)
```

## Recursos e compatibilidade

| Recurso | Funcionamento |
| --- | --- |
| CAT | Substituição integral ou mesclagem de recursos reconhecidos. CATs de modelo substituídos integralmente têm um único vencedor. |
| ZIP | Mods compactados e patches diferenciais com manifesto `modload.json`. |
| RAR / 7z | Depende do suporte do `tar.exe` do Windows; há alternativa de extração manual. |
| BIN / ACB / AWB | Substituição integral de arquivos existentes do jogo. |
| LDS | Patches diferenciais de fontes com manifesto. |
| DDS / SDP | Dentro de CATs ou manifestos compatíveis; não avulsos. |
| USM | Preparação específica das legendas dos vídeos da tradução; não é um carregador de USM avulso. |
| Patches de EXE | Somente os reconhecidos e quando as verificações de versão/bytes correspondem. |

O ModLoader não instala automaticamente ASIs de terceiros que estejam dentro dos mods e não executa arquivos EXE, BAT ou PS1 presentes nesses mods. O próprio preparador usa PowerShell e compilação C# local.

No gerenciador, o mod mais acima possui maior prioridade; no JSON, o número maior vence. O modo de texto `changes` favorece o mod com mais registros modificados em colisões; `manual` segue a ordem escolhida. Prefixos numéricos nos nomes dos ZIPs não definem prioridade.

## Tradução PT-BR 1.0.8

Os arquivos da tradução são downloads separados. Escolha somente uma das três primeiras versões; a quarta é um complemento opcional para a terceira.

| Arquivo | Conteúdo |
| --- | --- |
| `SENRAN_ESTIVAL_PTBR_108_01_COMPLETA_ROUPAS_GRAFICOS.zip` | Textos, nomes de roupas e interface em PT-BR. |
| `SENRAN_ESTIVAL_PTBR_108_02_NOMES_ORIGINAIS_GRAFICOS.zip` | Textos e interface em PT-BR, nomes de roupas originais. |
| `SENRAN_ESTIVAL_PTBR_108_03_TEXTOS_ROUPAS_PTBR.zip` | Textos e nomes de roupas em PT-BR, sem interface gráfica traduzida. |
| `SENRAN_ESTIVAL_PTBR_108_04_TEXTURAS_PTBR_AVULSAS.zip` | Somente texturas da interface; pode complementar a opção 3. |

Coloque os ZIPs diretamente em `modload` sem extrair. Preserve seus nomes exatos (remova sufixos adicionados pelo site de download), pois o script de legendas USM os utiliza.

## Diagnóstico e desinstalação

A versão é **Beta**. A compatibilidade depende da edição do jogo, formato do mod e conflitos entre recursos. AspectMOD e SKEV Body Scales são ferramentas externas, não incluídas. Consulte o [manual completo em português](LEIA_ESSE.txt) para prioridades, conflitos e a preferência opcional pelo `plbodyscl.bin` já editado no jogo.

Logs de diagnóstico em `modload/`:

- `SenranModLoad_Prepare.log`
- `SenranModLoad_USM.log`
- `SenranModLoad_NexusCompat.log`

Para desativar, feche o jogo e retire `SenranModLoad_V5.asi` da raiz. Faça backup dos mods antes de remover os arquivos do pacote. Mantenha `dinput8.dll` se outro mod depender dela; caso contrário, remova-a ou restaure seu backup. **Não apague `GameData`.**

## Código-fonte, licenças e créditos

Este repositório disponibiliza o motor C#, os scripts PowerShell e o gerenciador HTML. O código-fonte nativo do `SenranModLoad_V5.asi` **não está incluído**; portanto não é possível reconstruir o pacote completo apenas com os arquivos publicados aqui. Veja [BUILD.md](BUILD.md) para compilar e verificar somente o motor.

- [Licença MIT do ModLoader](LICENSE.txt).
- [Ultimate ASI Loader](https://github.com/ThirteenAG/Ultimate-ASI-Loader), de ThirteenAG e colaboradores, com [licença MIT própria](LICENSE_Ultimate_ASI_Loader.txt). Veja [avisos de terceiros e hash da DLL](THIRD_PARTY_NOTICES.txt).
- GK — desenvolvimento do Senran ModLoader; GPT-6.2 — auxílio de IA no desenvolvimento. [Créditos](CREDITS.txt).

O pacote não inclui traduções, mods de terceiros ou arquivos integrais originais do jogo. Projeto independente, sem afiliação oficial aos desenvolvedores do jogo.
