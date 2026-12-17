# SENRAN KAGURA — Traduções PT-BR, ModLoads e ferramentas

Traduções em português brasileiro para jogos SENRAN KAGURA, ModLoads, gerenciadores de texto e textura e melhorias gráficas. Inclui *Senran Kagura 2: Deep Crimson* para Azahar (3DS) e projetos para PC.

**Encontre o que procura:** [Traduções PT-BR](#traduções-pt-br) · [ModLoads para PC](#downloads-1) · [Ferramentas de modding](#ferramentas-de-modding) · [Melhorias gráficas](#graphics--melhorias-gráficas). As traduções têm páginas próprias de download e instalação; o ModLoad não é necessário para a tradução no Azahar.

## English

A collection of mod loaders, graphics enhancements and modding tools for SENRAN KAGURA games on PC.

This project aims to improve visual quality and make translations, texture modifications and community mods easier to create, install and manage.

## Downloads

| Game | ModLoad | Text Manager | Graphics | Status |
| --- | --- | --- | --- | --- |
| Estival Versus | [V1](../../releases/tag/v1.0) | [V1.0 Beta](../../releases/tag/estival-text-manager-v1.0-beta) · [Source](estival-text-manager) | [V045 RC1](../../releases/tag/estival-graphics) | Available — Beta |
| Burst Re:Newal | [V1](../../releases/tag/burst-v1) | [V1.0 Beta](../../releases/tag/burst-text-manager-v1.0) · [Source](burst-text-manager) | Not needed | Available — Beta |
| Peach Ball | [V1](../../releases/tag/peach-ball-v1.0) | [V1.0 Beta](../../releases/tag/peach-ball-text-manager-v1.0-beta) · [Source](peach-ball-text-manager) | [V028 RC1](../../releases/tag/graphics-peach-ball-v028) | Available — Beta |
| Shinovi Versus | [V1.3](../../releases/tag/shinovi-v1.3-beta) | [V1.0 Beta](../../releases/tag/shinovi-text-manager-v1.0) · [Source](shinovi-text-manager) | Not planned | Available — Beta |
| Reflexions | [V007 Experimental](../../releases/tag/reflexions-v007-experimentall) | [V1.0 Beta](../../releases/tag/reflexions-text-manager-v1.0-beta) · [Source](reflexions-text-manager) — Experimental | [V1.0 Experimental](../../releases/tag/reflexions-graphics-v1.0-experimental) | Available — Experimental (early PC builds) |
| Bon Appétit! | [V007 Experimental](../../releases/tag/bon-appetit-v007-experimental) | [V1.0 Beta — Experimental](../../releases/tag/bon-appetit-text-manager-v1.0-beta) · [Source](bon-appetit-text-manager) | [V1.0 Experimental](../../releases/tag/bon-appetit-graphics-v1.0-experimental) | Available — Experimental (early PC builds) |
| Ninja Wars | [V005 Experimental](../../releases/tag/ninja-wars-v005-experimental) | [V1.0 Experimental](../../releases/tag/ninja-wars-text-manager-v1.0-experimental) · [Source](ninja-wars-text-manager) | Not planned | Available — Experimental (early PC builds) |

Use only the ModLoad and, where applicable, Graphics versions compatible with each game. The Status column refers to ModLoad; Text Managers are released separately.

**Reflexions and Bon Appétit! — Experimental:** In-game testing was performed on the initial PC releases. Current Steam versions have not been tested; ModLoad and existing translations may be incompatible with newer builds. Native Windows validation of V007 is pending. No original game files are distributed. Both Text Managers also have experimental compatibility.

**Ninja Wars — Experimental:** Testing was limited to early PC builds. The project owner reports successful translation loading through ModLoad. The recovered V005 x64 build is available; current Steam compatibility and the exact tested binary revision have not been independently established.

**Source availability:** Reflexions and Bon Appétit! V007 source archives have been prepared but are not yet uploaded to this repository. The exact Ninja Wars V005 source has not been recovered. All three downloadable releases are marked as pre-releases.

## Graphics

Graphics is a collection of rendering enhancements designed specifically for SENRAN KAGURA games.

Unlike simple color filters, Graphics interacts directly with the game's rendering pipeline to improve image quality while preserving its original visual style.

### Features

- **MSAA 2x, 4x and 8x:** reduces jagged edges on 3D models and objects.
- **FXAA and SMAA:** additional anti-aliasing methods.
- **Anisotropic filtering up to 16x:** improves texture clarity at oblique viewing angles.
- **Texture LOD improvements:** provides greater texture detail on eligible materials.
- **Adaptive sharpening:** improves image clarity.
- **Adaptive temporal filtering:** helps reduce flickering during movement.
- **Alpha-to-Coverage:** improves eligible alpha-tested edges.
- **Geometry supersampling:** renders eligible geometry at a higher resolution.
- **HD shadows:** experimental shadow resolution enhancements.
- **Shadow filtering:** experimental smoothing of shadow edges.
- **Quality presets:** allows users to balance performance and visual quality.

Graphics features can be configured individually. The default settings prioritize performance, while advanced presets provide additional visual enhancements.

Some features are experimental, and availability may vary between games.

- **Peach Ball — Available:** [Download V028 RC1](../../releases/tag/graphics-peach-ball-v028) | [Source code and documentation](graphics/peach-ball)
- **Reflexions — Available (Experimental):** [Download V1.0](../../releases/tag/reflexions-graphics-v1.0-experimental) | [Source ZIP](graphics/REFLEXIONS_Graphics_V1.0_Source.zip)
- **Bon Appétit! — Available (Experimental):** [Download V1.0](../../releases/tag/bon-appetit-graphics-v1.0-experimental) | [Source ZIP](graphics/BON_APPETIT_Graphics_V1.0_Source.zip)
- **Estival Versus — Available (V045 RC1, pre-release):** [Download and source code](../../releases/tag/estival-graphics). Six profiles: MSAA 2x/4x/8x with original or optional experimental HD shadows (2304 × 2304). HD shadows may amplify existing game artifacts. V045 includes matching source code and passed offline tests; in-game validation remains unconfirmed.
- **Burst Re:Newal — No graphics mod needed.**
- **Shinovi Versus — No Graphics planned:** an existing third-party graphics mod is available; this project will not develop a competing graphics package. ModLoad, Text Manager and PT-BR translation remain available.
- **Ninja Wars — No Graphics planned.**

Reflexions (x64) and Bon Appétit! (x86) have standalone graphics builds with MSAA, FXAA and optional SMAA, selective anisotropic filtering and sharpening. Both public builds were compiled and tested in simulations, not validated in-game. Current Steam builds and native Windows selectors remain untested. Shadow resolution and internal render scale remain original.

Graphics is distributed separately from ModLoad and does not require a translation mod.

## Modding Tools

- **Texture Manager — Available:** [Download V1.13 Beta](../../releases/tag/texture-manager-v1.13-beta) | [Source code](SENRAN_KAGURA_TEXTURE_MANAGER_V1_13_CODE/texture-manager)

Texture Manager supports texture extraction, replacement, cross-game adaptation, manual mod export and ModLoad export.

**Text Manager** provides game-specific tools for extracting, editing and reinserting text, helping users create translations and modify game text.

## Installation

Download the ModLoad, Graphics or Text Manager package corresponding to your game and follow the instructions provided on its release page. Text Managers can export complete modified files without requiring ModLoad; differential ZIPs require a compatible ModLoad.

Translations, texture mods and graphics enhancements are distributed separately.

Always back up existing files before installing a mod.

---

## Português — Brasil

Este repositório reúne traduções de SENRAN KAGURA para português brasileiro (PT-BR), ModLoads para PC, ferramentas de texto e textura e melhorias gráficas. A tradução de *Senran Kagura 2: Deep Crimson* é para o emulador Azahar (3DS).

O objetivo deste projeto é melhorar a qualidade visual dos jogos e facilitar a criação, instalação e gerenciamento de traduções, modificações de texturas e outros mods da comunidade.

## Downloads

| Jogo | ModLoad | Gerenciador de Textos | Melhorias Gráficas | Situação |
| --- | --- | --- | --- | --- |
| Estival Versus | [V1](../../releases/tag/v1.0) | [V1.0 Beta](../../releases/tag/estival-text-manager-v1.0-beta) · [Código](estival-text-manager) | [V045 RC1](../../releases/tag/estival-graphics) | Disponível — Beta |
| Burst Re:Newal | [V1](../../releases/tag/burst-v1) | [V1.0 Beta](../../releases/tag/burst-text-manager-v1.0) · [Código](burst-text-manager) | Não necessário | Disponível — Beta |
| Peach Ball | [V1](../../releases/tag/peach-ball-v1.0) | [V1.0 Beta](../../releases/tag/peach-ball-text-manager-v1.0-beta) · [Código](peach-ball-text-manager) | [V028 RC1](../../releases/tag/graphics-peach-ball-v028) | Disponível — Beta |
| Shinovi Versus | [V1.3](../../releases/tag/shinovi-v1.3-beta) | [V1.0 Beta](../../releases/tag/shinovi-text-manager-v1.0) · [Código](shinovi-text-manager) | Não planejado | Disponível — Beta |
| Reflexions | [V007 Experimental](../../releases/tag/reflexions-v007-experimentall) | [V1.0 Beta](../../releases/tag/reflexions-text-manager-v1.0-beta) · [Código](reflexions-text-manager) — Experimental | [V1.0 Experimental](../../releases/tag/reflexions-graphics-v1.0-experimental) | Disponível — Experimental (versões iniciais de PC) |
| Bon Appétit! | [V007 Experimental](../../releases/tag/bon-appetit-v007-experimental) | [V1.0 Beta — Experimental](../../releases/tag/bon-appetit-text-manager-v1.0-beta) · [Código](bon-appetit-text-manager) | [V1.0 Experimental](../../releases/tag/bon-appetit-graphics-v1.0-experimental) | Disponível — Experimental (versões iniciais de PC) |
| Ninja Wars | [V005 Experimental](../../releases/tag/ninja-wars-v005-experimental) | [V1.0 Experimental](../../releases/tag/ninja-wars-text-manager-v1.0-experimental) · [Código](ninja-wars-text-manager) | Não planejado | Disponível — Experimental (versões iniciais de PC) |

Utilize apenas as versões do ModLoad e, quando aplicável, do Graphics compatíveis com cada jogo. A coluna Situação refere-se ao ModLoad; os Gerenciadores de Textos são publicados separadamente.

**Reflexions e Bon Appétit! — Experimental:** Os testes dentro do jogo foram realizados nas primeiras versões para PC. As versões atuais da Steam não foram testadas; o ModLoad e as traduções existentes podem ser incompatíveis com versões mais recentes. O teste nativo da V007 no Windows ainda está pendente. Nenhum arquivo original do jogo é distribuído. Os gerenciadores de textos de ambos os jogos também possuem compatibilidade experimental.

**Ninja Wars — Experimental:** Os testes foram limitados às primeiras versões para PC. O autor relata que a tradução funcionou através do ModLoad. A versão V005 x64 recuperada está disponível; a compatibilidade com a Steam atual e a revisão binária exata testada não foram confirmadas independentemente.

**Disponibilidade do código-fonte:** os pacotes de código da V007 de Reflexions e Bon Appétit! foram preparados, mas ainda não foram enviados a este repositório. O código exato da V005 de Ninja Wars não foi recuperado. As três versões disponíveis estão marcadas como pré-lançamentos.

## Traduções PT-BR

| Jogo | Tradução | Situação |
| --- | --- | --- |
| Shinovi Versus | [V1.2 — Completa e sem texturas](../../releases/tag/shinovi-ptbr-v1.2) | Disponível — Beta |
| Reflexions | [V1.0 Experimental](../../releases/tag/reflexions-ptbr-v1.0-experimental) | Disponível — Experimental (versões iniciais de PC) |
| Bon Appétit! | [V1.0 Experimental](../../releases/tag/bon-appetit-ptbr-v1.0-experimental) | Disponível — Experimental (versões iniciais de PC) |
| Ninja Wars | [V1.0 Experimental](../../releases/tag/ninja-wars-ptbr-v1.0-experimental) | Disponível — Experimental (versões iniciais de PC) |
| Senran Kagura 2: Deep Crimson (3DS) | [V022 — Azahar, sem HD](../../releases/tag/deep-crimson-ptbr-v022-azahar) | Disponível — pré-lançamento |

A tradução de *Senran Kagura 2: Deep Crimson* é para o Azahar no Windows x64 e usa a edição USA descriptografada (`CTR-P-BNUE`, Title ID `0004000000165000`). Extraia o ZIP da release e execute `Aplicar_Mod_PTBR.exe`; escolha sua imagem `.3ds`, `.cci` ou `.cxi` e a pasta aberta por **Open Mods Location** no Azahar (não a subpasta `romfs`). Ative **Enable Game Patching**. O instalador gera 83 arquivos modificados, sem alterar a ROM ou os saves. Não inclui HD Pack, jogo ou porte para PC. A instalação no Azahar foi testada pelo autor; confira as instruções completas dentro do ZIP.

A tradução de Shinovi Versus requer o [ModLoad V1.3 Beta](../../releases/tag/shinovi-v1.3-beta). Baixe apenas uma variante e coloque o ZIP na pasta `modload`, sem extrair. Tradução assistida por IA, com o japonês como fonte primária; revisão linguística humana completa ainda pendente.

A tradução de Reflexions requer o [ModLoad V007 Experimental](../../releases/tag/reflexions-v007-experimentall). Coloque o ZIP da tradução na pasta `modload`, sem extrair, e selecione o inglês no jogo. Inclui textos e glifos, sem texturas traduzidas. Tradução assistida por IA, sem revisão linguística humana integral. As versões atuais da Steam não foram testadas. O Graphics é opcional e distribuído separadamente.

A tradução de Bon Appétit! requer o [ModLoad V007 Experimental](../../releases/tag/bon-appetit-v007-experimental). Coloque o ZIP na pasta `modload`, sem extrair, e selecione o inglês no jogo. Inclui textos da história, menus e legendas; não inclui novos glifos nem texturas traduzidas. A exibição dos acentos depende das fontes do jogo. Tradução assistida por IA, sem revisão linguística humana integral. As versões atuais da Steam não foram testadas. O Graphics é independente e opcional.

A tradução de Ninja Wars requer o [ModLoad V005 Experimental](../../releases/tag/ninja-wars-v005-experimental). Coloque o ZIP da tradução na pasta `modload`, sem extrair, e selecione o inglês no jogo. Inclui a tradução de textos V008A preservada em patch diferencial, sem texturas traduzidas. O arquivo-base deve corresponder ao SHA256 indicado na página da versão. Tradução assistida por IA, sem revisão linguística humana integral confirmada. A compatibilidade com a Steam atual não foi testada. Não há Graphics próprio planejado para este jogo.

## Graphics — Melhorias Gráficas

Graphics é um conjunto de melhorias de renderização desenvolvido especificamente para os jogos da franquia SENRAN KAGURA.

Diferentemente de simples filtros de cores, o Graphics atua diretamente no sistema de renderização do jogo para melhorar a qualidade da imagem, preservando seu estilo visual original.

### Recursos

- **MSAA 2x, 4x e 8x:** reduz o serrilhado nas bordas dos modelos e objetos 3D.
- **FXAA e SMAA:** métodos adicionais de antisserrilhamento.
- **Filtragem anisotrópica até 16x:** melhora a nitidez das texturas vistas em ângulos inclinados.
- **Melhorias no LOD de texturas:** aumenta o nível de detalhe dos materiais compatíveis.
- **Nitidez adaptativa:** melhora a definição da imagem.
- **Filtragem temporal adaptativa:** ajuda a reduzir a cintilação durante movimentos.
- **Alpha-to-Coverage:** suaviza bordas de materiais recortados compatíveis.
- **Supersampling de geometria:** renderiza a geometria compatível em uma resolução superior.
- **Sombras HD:** melhorias experimentais na resolução das sombras.
- **Filtragem de sombras:** suavização experimental das bordas das sombras.
- **Perfis de qualidade:** permite equilibrar desempenho e qualidade visual.

Os recursos do Graphics podem ser configurados individualmente. A configuração padrão prioriza o desempenho, enquanto os perfis avançados oferecem melhorias visuais adicionais.

Alguns recursos são experimentais e sua disponibilidade pode variar entre os jogos.

- **Peach Ball — Disponível:** [Baixar V028 RC1](../../releases/tag/graphics-peach-ball-v028) | [Código-fonte e documentação](graphics/peach-ball)
- **Reflexions — Disponível (Experimental):** [Baixar V1.0](../../releases/tag/reflexions-graphics-v1.0-experimental) | [Código-fonte ZIP](graphics/REFLEXIONS_Graphics_V1.0_Source.zip)
- **Bon Appétit! — Disponível (Experimental):** [Baixar V1.0](../../releases/tag/bon-appetit-graphics-v1.0-experimental) | [Código-fonte ZIP](graphics/BON_APPETIT_Graphics_V1.0_Source.zip)
- **Estival Versus — Disponível (V045 RC1, pré-lançamento):** [Download e código-fonte](../../releases/tag/estival-graphics). Seis perfis: MSAA 2x/4x/8x com sombras originais ou sombras HD experimentais opcionais (2304 × 2304). As sombras HD podem intensificar artefatos existentes no jogo. A V045 inclui o código-fonte correspondente e passou nos testes offline; a validação dentro do jogo ainda não foi confirmada.
- **Burst Re:Newal — Não necessita de mod gráfico.**
- **Shinovi Versus — Sem Graphics próprio:** já existe um mod gráfico de terceiros; este projeto não desenvolverá um pacote gráfico concorrente. ModLoad, Gerenciador de Textos e tradução PT-BR continuam disponíveis.
- **Ninja Wars — Sem Graphics próprio.**

Reflexions (x64) e Bon Appétit! (x86) possuem versões independentes do Graphics com MSAA, FXAA e SMAA opcional, filtragem anisotrópica seletiva e nitidez. As duas versões públicas foram compiladas e testadas em simulações, sem validação dentro do jogo. As versões atuais da Steam e os seletores no Windows nativo ainda não foram testados. A resolução das sombras e a escala interna permanecem originais.

O Graphics é distribuído separadamente do ModLoad e não necessita de uma tradução instalada.

## Ferramentas de modding

- **Gerenciador de Texturas — Disponível:** [Baixar V1.13 Beta](../../releases/tag/texture-manager-v1.13-beta) | [Código-fonte](SENRAN_KAGURA_TEXTURE_MANAGER_V1_13_CODE/texture-manager)

O Gerenciador de Texturas permite extrair, substituir e adaptar texturas entre jogos, além de exportar mods para instalação manual ou via ModLoad.

O **Gerenciador de Textos** oferece ferramentas específicas para cada jogo, permitindo extrair, editar e reinserir textos, facilitando a criação de traduções e modificações textuais.

## Instalação

Baixe o pacote do ModLoad, Graphics ou Gerenciador de Textos correspondente ao seu jogo e siga as instruções disponíveis na página da versão. Os Gerenciadores de Textos podem exportar arquivos completos modificados sem exigir ModLoad; ZIPs diferenciais exigem um ModLoad compatível.

Traduções, mods de texturas e melhorias gráficas são distribuídos separadamente.

Sempre faça backup dos arquivos existentes antes de instalar um mod.

---

## Disclaimer / Aviso

This is an unofficial community project and is not affiliated with the original developers or publishers.

Este é um projeto não oficial da comunidade, sem vínculo com os desenvolvedores ou distribuidores originais.

Third-party components retain their respective licenses and credits.

Componentes de terceiros mantêm suas respectivas licenças e créditos.
