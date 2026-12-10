# SENRAN KAGURA Peach Ball — Gerenciador de Textos V1.0 Beta

[English](README.md)

Ferramenta independente de modding para PC. Permite editar textos, gerar glifos ausentes, importar traduções existentes e converter ZIPs ModLoad compatíveis em arquivos completos modificados, preservando os arquivos originais do jogo. Não faz tradução automática.

## Instalação

- Windows com Python 3.10 ou superior e Tkinter (instalador padrão: https://www.python.org/downloads/). Marque Add Python to PATH durante a instalação.
- Instalação compatível de SENRAN KAGURA Peach Ball para PC, com os arquivos originais.
- Pillow, NumPy e fontTools, instalados pelo `INSTALL_DEPENDENCIES.bat`. É necessário acesso à internet para baixar as dependências que ainda não estiverem instaladas.
- ModLoad compatível com Peach Ball é opcional e necessário somente para utilizar os ZIPs diferenciais no jogo.

Extraia o ZIP da release fora da instalação do jogo. Execute `INSTALL_DEPENDENCIES.bat` e depois `START.bat`. A interface inicia em inglês; clique em **Português** para mudar o idioma. O pacote de código-fonte pode ser iniciado da mesma forma.

## Como utilizar

1. Clique em **Ler arquivos do jogo** e escolha a pasta que contém `SKPeachBall.exe`. Os CATs de texto e os pares de fontes são identificados automaticamente. Utilize uma instalação original limpa.
2. Escolha o idioma da tradução. Use as categorias e a busca para localizar menus, história, gameplay, tutoriais, vozes e outros textos. O inglês original e a referência japonesa, quando encontrada, ficam protegidos contra edição.
3. Selecione um registro, escreva a tradução e clique em **Aplicar**. **Restaurar** volta ao texto original.
4. Use **Importar CSV** e **Exportar CSV**. Shift+clique seleciona um intervalo, Ctrl+clique alterna linhas individuais, Ctrl+A seleciona as linhas visíveis e Esc limpa a seleção. O CSV contém os registros selecionados ou todo o filtro atual quando não há seleção. Veja o [guia de CSV e IA](AI_CSV_GUIDE.txt).
5. **Ver mod** permite revisar e excluir alterações de texto da exportação. A seleção de CSV é independente da seleção de alterações do mod.
6. **Gerar ModLoad** cria um ZIP diferencial que pode ser salvo diretamente em `modload`. Não extraia esse ZIP; utilize o carregador compatível. **Exportar arquivos modificados** gera os recursos completos com a estrutura `GameData`, em uma nova pasta ou ZIP. A pasta GameData original e o cache do carregador ficam protegidos.
7. O menu **Projeto** permite salvar e abrir arquivos `.senproj`. **Novo projeto** limpa as alterações e os recursos importados após confirmação, mantendo o catálogo original e as preferências de idioma.

## Traduções existentes e conversão

Leia primeiro os arquivos originais correspondentes. **Abrir ModLoad** importa um ZIP diferencial compatível, inclusive um ZIP de distribuição que contenha um único ZIP ModLoad interno. **Importar arquivos modificados** aceita recursos completos em ZIP, pasta ou arquivos avulsos. Os textos importados podem ser revisados ou exportados para CSV.

Fontes e demais recursos importados, incluindo patches de textura, são preservados. A exportação inclui esses recursos e as alterações de texto selecionadas. Para reconstruir arquivos completos, é necessário possuir os originais compatíveis: texturas ausentes ou incompatíveis bloqueiam a reconstrução, sem descarte silencioso. A exportação ModLoad pode manter patches de textura não verificados sem alterações, somente após confirmação explícita; o funcionamento desses patches no jogo não é garantido.

## Glifos multilíngues automáticos

São 52 presets de idiomas e 14 grupos experimentais de caracteres. O programa gera glifos ausentes nos seis pares BIN/LDS ingleses usando fontes instaladas no computador. As fontes japonesas são inventariadas, mas não modificadas. O resultado é destinado à localização inglesa do jogo.

- Desmarque **Alfabeto completo** para gerar apenas os caracteres usados nas alterações de texto selecionadas. Isso reduz o tamanho do cache.
- Marque a opção para incluir também o preset escolhido. O limite conservador é de 3.000 caracteres visíveis distintos por exportação. Grupos grandes podem aumentar muito o cache reconstruído.
- Caso faltem letras, instale uma fonte adequada cuja licença permita o uso desejado. Não distribuímos fontes externas ou atlas. Arquivos opcionais compatíveis do laboratório de glifos podem ser reaproveitados localmente, mas não são necessários.
- A presença dos glifos não garante ligaduras, direção de escrita, marcas combinantes, espaçamento ou encaixe na engine. Prefira caracteres Unicode precompostos (NFC). Escritas complexas e presets de amostra são experimentais, não suporte integral ao idioma.

## Compatibilidade e validação

Os CATs de texto suportados são `EN.cat`, `AdvText.cat` e `Sub.cat`. Duas variantes originais verificadas de EN.cat são reconhecidas; outras versões podem não ter classificação semântica ou falhar nas verificações. `KeyAssignSpt.cat` não é suportado. Pares de fontes inglesas ausentes ou incompatíveis bloqueiam a exportação de mods, mas a edição e CSV continuam disponíveis. Apenas mods compatíveis com Peach Ball são suportados.

A versão de desenvolvimento foi testada dentro do jogo com frases multilíngues nos menus. A versão limpa de publicação foi retestada offline em Linux/Tk com textos e fontes reais e um CAT de textura sintético. A reconstrução integral dos 38 CATs de textura da tradução completa testada não pôde ser confirmada sem seus originais. Consulte os [resultados dos testes](TEST_RESULTS.txt). O pacote final de publicação ainda não foi retestado no Windows nem dentro do jogo.

## Licença e independência

A [licença MIT](LICENSE) aplica-se somente ao código que os colaboradores têm direito de licenciar. Não inclui arquivos originais, fontes do jogo, mods de terceiros, binários do ModLoad ou fontes externas. Consulte os [avisos de terceiros](THIRD_PARTY_NOTICES.md), incluindo a declaração de desenvolvimento assistido por IA. Os nomes dos jogos indicam compatibilidade. Respeite os direitos de autores dos jogos, fontes e mods ao distribuir traduções.
