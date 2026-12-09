# SENRAN KAGURA — Gerenciador de Texturas

**V1.13 Beta | PC | Português (Brasil) / English**

[English](README.md)

Ferramenta independente para navegar, extrair, adaptar e montar mods seletivos de texturas da franquia SENRAN KAGURA. Gera ZIPs para ModLoad ou arquivos completos modificados, sem sobrescrever os originais. Não inclui recursos dos jogos nem executáveis de ModLoad.

## Jogos

| Jogo | Leitura / extração | Exportação ModLoad |
|---|---|---|
| Estival Versus | Formatos suportados | Perfil Beta |
| Burst Re:Newal | Formatos suportados | Perfil Beta |
| Peach Ball | Formatos suportados | Perfil Beta |
| Reflexions | Formatos suportados | Perfil experimental |
| Bon Appétit! | Formatos suportados | Perfil experimental |
| Shinovi Versus | CAT/GXT PC reconhecidos | Perfil Beta (ModLoad x86 V1.1) |
| Peach Beach Splash | Somente leitura genérica experimental, sem suporte | Indisponível |

Ninja Wars possui uma ferramenta separada. Reflexions e Bon Appétit! foram testados nas primeiras versões para PC, não nas versões atuais da Steam. A existência de um perfil não garante compatibilidade com todos os formatos ou versões dos jogos.

## Iniciar no Windows

1. Instale Python 3.10 ou superior com Tkinter e marque Add Python to PATH. Python: https://www.python.org/downloads/
2. Extraia o ZIP fora da pasta do jogo. Execute `INSTALL_DEPENDENCIES.bat` para instalar o Pillow 12.x.
3. Execute `START.bat`. A interface inicia em inglês. Clique em **Português** para mudar para português brasileiro e em **English** para voltar. As seleções e o mod em montagem são preservados. Alguns diagnósticos internos continuam em português.

## Como usar

**Limpar origem** esvazia apenas o catálogo da origem. Abrir outro arquivo, pasta ou ZIP substitui o catálogo anterior, sem acumular recursos. As texturas já enviadas ao mod (inclusive associações manuais) permanecem disponíveis para exportação. Mantenha os arquivos de origem no disco até concluir a exportação. Peach Beach Splash permanece na lista somente para leitura genérica experimental, sem suporte dedicado a texturas ou ModLoad previsto.

- **Origem:** abra a pasta do jogo, uma subpasta, CAT/MIB, ZIP comum ou imagem avulsa. Aceita recursos originais e modificados. ZIPs diferenciais do ModLoad devem ser abertos diretamente e precisam dos originais correspondentes para reconstrução.
- **Alvo (vazio):** escolha o jogo de destino e arraste texturas para **Conteúdo do mod**. Selecione ou remova itens conforme desejado. Esta aba aparece somente quando nenhum recurso de destino foi carregado.
- **Substituir alvo:** abrir arquivos, pastas ou mods exige confirmação somente quando existem texturas no mod em montagem (Não é o padrão). Recarregar somente referências não exige confirmação. Sim substitui o alvo e limpa todas as texturas do mod em montagem somente após uma leitura bem-sucedida. Não, leitura cancelada ou sem texturas preserva o alvo anterior. Busca e filtros são redefinidos ao substituir.
- **Referências opcionais:** carregue recursos de destino quando precisar de uma associação manual. Arraste a textura sobre a referência desejada. Escolha enquadramento e resolução e confira a prévia. Nomes iguais não garantem UVs ou layouts iguais.
- **Extrair PNG / Extrair original:** selecione as imagens de qualquer painel, clique no botão desejado e escolha uma pasta. Não precisa de alvo. As imagens ficam diretamente dentro de uma nova pasta EXTRACAO_; use Abrir saída para encontrá-la. Erros aparecem no aviso final e no RELATORIO.json. **Marcar alteradas** compara os recursos com os originais de origem e seleciona diferenças binárias.
- **Gerar ModLoad:** indique a base original do jogo de destino quando solicitada. Se um CAT avulso tiver caminho original ambíguo, a ferramenta lista os caminhos correspondentes e solicita o arquivo original exato dentro do jogo de destino. Cancelar preserva o mod. Associações automáticas entre membros precisam ser inequívocas; se não forem, use referências manuais. Por padrão, somente as alterações selecionadas entram no mod. Os ModLoaders atuais exigem hashes originais correspondentes; recursos idênticos aos originais não geram alterações. Instale o ZIP pelo ModLoad específico do jogo.

- **Exportar arquivos modificados:** exporta contêineres completos CAT/MIB/GXT/DDS/PNG e outros formatos suportados para instalação manual, sem exigir ModLoad. Somente os arquivos efetivamente alterados pelas associações são gravados, em uma nova pasta `Modified_files_`. Os demais membros de cada contêiner são preservados, inclusive alterações anteriores quando a referência de destino já é modificada. Não copia CATs não editados da pasta carregada. Preserva os caminhos relativos da pasta ou ZIP carregado; arquivos avulsos conservam o nome. Associações manuais não exigem base original do jogo; associações automáticas com alvo vazio precisam dos originais correspondentes para preservar membros não selecionados. A opção de incluir demais recursos das referências só se aplica ao ZIP ModLoad. As limitações de formatos e HD são as mesmas nos dois modos. Escolha uma saída fora do jogo e faça backup antes de instalar manualmente.

Busca, ordenação pelas colunas, filtros de formato/tipo e seleção entre páginas. Itens selecionados fora da página continuam ativos; use Limpar seleção quando necessário. ZIPs comuns aceitam até dois níveis de aninhamento. Abra ModLoads diferenciais individualmente. O cache de metadados fica na pasta de cache do usuário. Os arquivos originais não são modificados.

Carregar novos recursos limpa a busca e os filtros, mas mantém a ordenação por coluna. ZIPs comuns inválidos são ignorados e registrados no Log; os recursos válidos da mesma seleção continuam sendo carregados. A busca também filtra a lista do mod sem remover itens. Extrair uma associação manual usa as opções atuais de adaptação e a referência de destino. Itens automáticos são extraídos como estão até a resolução do destino na geração do ModLoad.

## HD e limites

A resolução original do alvo é o padrão. A saída HD experimental aceita até 4096 pixels por eixo nos contêineres reconhecidos. DDS comprimidos são alinhados a blocos de quatro pixels. Entrada limitada a 8192 pixels por eixo e 64 megapixels. Nem todos os CATs/MIBs, formatos ou jogos aceitam HD. Codificação BC4/5/7 não implementada. Não adapta UVs ou modelos automaticamente. Para preservar o trabalho, exporte um ModLoad ou os arquivos modificados; ainda não há projetos persistentes de edição.

Testes automatizados com recursos sintéticos. Validação desta versão no Windows e dentro de todos os jogos ainda pendente. Consulte `TEST_RESULTS.txt`, `RUN_TESTS.bat` e `RUN_UI_TESTS.bat`.

## Licença

Projeto não oficial, sem vínculo com desenvolvedores ou distribuidores. Consulte `LICENSE` e `THIRD_PARTY_NOTICES.txt`. Utilize recursos que você tenha autorização para modificar e distribuir.

A leitura de pastas exibe automaticamente o catálogo de referências. Formatos não reconhecidos podem não aparecer. Tamanho mínimo da janela: 800 x 600.

## Reconhecimento da estrutura CAT

CATs de interface hierarquicos que correspondem ao layout validado do Reflexions passam a exibir os nomes internos. `Indexado` indica nome unico para associacao automatica; `Manual*` indica membro estruturalmente indexado com nome repetido (o grupo diferencia as linhas, mas a associacao automatica fica desativada). As entradas cinzas `Manual` continuam sendo detectadas por assinatura. O novo layout permite substituicao de tamanho fixo; a reconstrucao de tamanho variavel e HD nao foi validada e fica bloqueada. O cache antigo e invalidado automaticamente.

## Catálogos grandes

O leitor deriva os offsets hierárquicos verificados do cabeçalho CAT e evita varrer os dados de imagens já reconhecidas. A busca normaliza o texto de cada item uma única vez. O cache de metadados evita reler recursos inalterados e a interface exibe somente 350 linhas por página. A primeira leitura de pastas muito grandes ainda depende da velocidade do disco, da descompressão de arquivos e da validação dos formatos. O limite de 100.000 texturas permanece.

## Shinovi Versus
Escolha a raiz original do jogo, contendo `2D`, `sfx`, `script` etc. O ModLoad x86 V1.1 usa caminhos exatos relativos ao executável, sem GameData. As duas estruturas CAT validadas e o GXT com DDS única permitem substituição na resolução nativa. Recursos internos de CPK e reconstrução de tamanho variável/HD dessas estruturas CAT/GXT não são suportados. Mods diferenciais existentes podem ser reabertos com os originais correspondentes. O preparador foi testado offline com recursos reais; a DLL Windows e a renderização no jogo não foram testadas.

### Adaptação direta com alvo carregado
Quando há recursos carregados no alvo, apenas **Referências opcionais** fica visível. Arraste uma textura da origem sobre a linha exata do destino (nomes, contêineres e jogos podem ser diferentes). O destino adaptado é destacado em verde, a lista permanece aberta e apenas os destinos associados são exportados por padrão. Soltar em espaço vazio não cria associação automática. **Ver mod** abre uma janela independente com todas as alterações do mod, atualizada em tempo real e sem depender dos filtros ou da paginação; **Remover adaptação** remove as associações selecionadas. **Esvaziar mod** remove as associações e conserva o catálogo. **Limpar** no alvo volta ao modo vazio, com confirmação se houver trabalho montado. Extrair referências associadas usa a imagem convertida.

Shinovi: a revisão 4 do cache força nova indexação. Grupos CSV mistos (GXT conv/conv1 e grupos opacos sem texturas) têm um novo leitor conservador, validado somente com exemplos sintéticos. Os 43 recursos gráficos reais disponíveis (2.176 texturas) continuam indexados. Não recebemos CATs de personagem desta variante. Estruturas desconhecidas continuam cinzas e o Log indica a quantidade. Para novos caminhos de CAT/GXT/DDS soltos, instale o ModLoad x86 V1.1 correspondente (DLL e preparador). O arquivo original solto precisa existir, com caminho e hash exatos. Pastas reservadas (saves, Steam, cache, modload, CPK etc.) e formatos executáveis continuam bloqueados. Caminhos adicionais foram testados com CATs de personagem sintéticos; a estrutura dos CATs de personagem reais e a execução Windows continuam sem validação.

O gerenciador ainda nao le CAT.TZP diretamente, embora o ModLoad do Peach Ball aceite esse conteiner. Variantes de CAT de personagens sem indice reconhecido ficam limitadas as operacoes manuais suportadas.
