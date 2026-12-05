# Gkariel ModLoad — SENRAN KAGURA

**Português (Brasil)** | [English](README.en.md)

Projeto independente de carregadores de mods para jogos SENRAN KAGURA no PC (Windows x64). Os pacotes são específicos para cada jogo e permitem carregar traduções, texturas e outros recursos compatíveis.

## Escolha seu jogo

| Jogo | Versão do pacote / motor | Download | Documentação |
| --- | --- | --- | --- |
| SENRAN KAGURA ESTIVAL VERSUS | V1 / V5.25 Beta | [Release Estival](../../releases/tag/v1.0-beta) | [Instalação e código](estival/README.md) |
| SENRAN KAGURA Burst Re:Newal | V3 Beta / V0.2 | [Release Burst](../../releases/tag/burst-v3-beta) | [Instalação e código](burst/README.md) |

Os links específicos ficam disponíveis quando as respectivas Releases forem publicadas. Também é possível consultar [todas as Releases](../../releases) pelo menu do GitHub.

## Para jogadores

1. Baixe o ZIP principal correspondente ao **seu jogo** na seção Releases. Não utilize o ZIP Engine Source ou os arquivos automáticos Source code do GitHub como instalador.
2. Feche o jogo, faça backup de DLLs e carregadores existentes e siga o manual específico do jogo.
3. Coloque os mods compatíveis na pasta `modload`. A tradução PT-BR é distribuída separadamente. Não extraia ZIPs diferenciais com manifesto `modload.json`.
4. Consulte os logs e o manual do jogo se houver falhas.

Não misture os arquivos do Estival e do Burst. Ambos são Beta; não existe garantia de compatibilidade universal. Os modos de prioridade, mesclagem de texto e recursos suportados variam por jogo.

## Para desenvolvedores

O código disponível está separado em [`estival/`](estival/) e [`burst/`](burst/). Cada pasta inclui motor C#, preparador PowerShell, gerenciador HTML, manuais, instruções de compilação do motor e avisos de licença. Os fontes nativos dos ASIs não estão disponíveis nestes pacotes; não é possível recompilar o carregador completo somente com este repositório.

Os binários de uso estão nas Releases. Consulte os hashes SHA-256 e as notas de terceiros. O Ultimate ASI Loader distribuído é um componente separado de ThirteenAG; veja a licença e os avisos em cada pasta.

## Créditos e licença

GK — desenvolvimento; GPT-6.2 — auxílio de IA. [Ultimate ASI Loader](https://github.com/ThirteenAG/Ultimate-ASI-Loader) por ThirteenAG e colaboradores, com licença própria. [MIT](LICENSE.txt) para o código publicado do ModLoad. Projeto de fãs não oficial. Nenhum jogo completo, executável do jogo ou tradução é distribuído neste repositório.
