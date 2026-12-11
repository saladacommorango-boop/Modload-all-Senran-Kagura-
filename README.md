# SENRAN KAGURA — ModLoad & Modding Tools

## English

A collection of mod loaders, graphics enhancements and modding tools for SENRAN KAGURA games on PC.

This project aims to improve visual quality and make translations, texture modifications and community mods easier to create, install and manage.

## Downloads

| Game | ModLoad | Status | Text Manager | Graphics |
| --- | --- | --- | --- | --- |
| Estival Versus | [V1](../../releases/tag/v1.0) | Available — Beta | [Source — V1.0 Beta](estival-text-manager) (release pending) | In development |
| Burst Re:Newal | [V1](../../releases/tag/burst-v1) | Available — Beta | In development | In development |
| Peach Ball | [V1](../../releases/tag/peach-ball-v1.0) | Available — Beta | [V1.0 Beta](../../releases/tag/peach-ball-text-manager-v1.0-beta) | [V028 RC1](../../releases/tag/graphics-peach-ball-v028) |
| Shinovi Versus | [V1.3](../../releases/tag/shinovi-v1.3-beta) | Available — Beta | Coming soon | Coming soon |
| Reflexions | Coming soon | Experimental | [Source — V1.0 Beta](reflexions-text-manager) (experimental; release pending) | Coming soon |
| Bon Appétit! | Coming soon | Experimental | Coming soon | Coming soon |
| Ninja Wars | Coming soon | Experimental | Coming soon | Coming soon |

Each game requires its own compatible ModLoad and Graphics version.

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
- **Estival Versus — In development**
- **Burst Re:Newal — In development**

Graphics is distributed separately from ModLoad and does not require a translation mod.

## Modding Tools

- **Texture Manager — Available:** [Download V1.13 Beta](../../releases/tag/texture-manager-v1.13-beta) | [Source code](SENRAN_KAGURA_TEXTURE_MANAGER_V1_13_CODE/texture-manager)

Texture Manager supports texture extraction, replacement, cross-game adaptation, manual mod export and ModLoad export.

**Text Manager** provides game-specific tools for extracting, editing and reinserting text, helping users create translations and modify game text.

## Installation

Download the ModLoad or Graphics package corresponding to your game and follow the instructions provided on its release page.

Translations, texture mods and graphics enhancements are distributed separately.

Always back up existing files before installing a mod.

---

## Português — Brasil

Uma coleção de ModLoaders, melhorias gráficas e ferramentas de modding para os jogos da franquia SENRAN KAGURA no PC.

O objetivo deste projeto é melhorar a qualidade visual dos jogos e facilitar a criação, instalação e gerenciamento de traduções, modificações de texturas e outros mods da comunidade.

## Downloads

| Jogo | ModLoad | Situação | Gerenciador de Textos | Melhorias Gráficas |
| --- | --- | --- | --- | --- |
| Estival Versus | [V1](../../releases/tag/v1.0) | Disponível — Beta | [Código — V1.0 Beta](estival-text-manager) (release pendente) | Em desenvolvimento |
| Burst Re:Newal | [V1](../../releases/tag/burst-v1) | Disponível — Beta | Em desenvolvimento | Em desenvolvimento |
| Peach Ball | [V1](../../releases/tag/peach-ball-v1.0) | Disponível — Beta | [V1.0 Beta](../../releases/tag/peach-ball-text-manager-v1.0-beta) | [V028 RC1](../../releases/tag/graphics-peach-ball-v028) |
| Shinovi Versus | [V1.3](../../releases/tag/shinovi-v1.3-beta) | Disponível — Beta | Em breve | Em breve |
| Reflexions | Em breve | Experimental | [Código — V1.0 Beta](reflexions-text-manager) (experimental; release pendente) | Em breve |
| Bon Appétit! | Em breve | Experimental | Em breve | Em breve |
| Ninja Wars | Em breve | Experimental | Em breve | Em breve |

Cada jogo necessita de sua própria versão compatível do ModLoad e do Graphics.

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
- **Estival Versus — Em desenvolvimento**
- **Burst Re:Newal — Em desenvolvimento**

O Graphics é distribuído separadamente do ModLoad e não necessita de uma tradução instalada.

## Ferramentas de modding

- **Gerenciador de Texturas — Disponível:** [Baixar V1.13 Beta](../../releases/tag/texture-manager-v1.13-beta) | [Código-fonte](SENRAN_KAGURA_TEXTURE_MANAGER_V1_13_CODE/texture-manager)

O Gerenciador de Texturas permite extrair, substituir e adaptar texturas entre jogos, além de exportar mods para instalação manual ou via ModLoad.

O **Gerenciador de Textos** oferece ferramentas específicas para cada jogo, permitindo extrair, editar e reinserir textos, facilitando a criação de traduções e modificações textuais.

## Instalação

Baixe o pacote do ModLoad ou Graphics correspondente ao seu jogo e siga as instruções disponíveis na página da versão.

Traduções, mods de texturas e melhorias gráficas são distribuídos separadamente.

Sempre faça backup dos arquivos existentes antes de instalar um mod.

---

## Disclaimer / Aviso

This is an unofficial community project and is not affiliated with the original developers or publishers.

Este é um projeto não oficial da comunidade, sem vínculo com os desenvolvedores ou distribuidores originais.

Third-party components retain their respective licenses and credits.

Componentes de terceiros mantêm suas respectivas licenças e créditos.
