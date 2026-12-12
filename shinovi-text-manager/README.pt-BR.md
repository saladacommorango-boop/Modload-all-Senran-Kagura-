# SENRAN KAGURA Shinovi Versus - Gerenciador de Textos V1.0 Experimental

**Compatibilidade / validação:** Validação offline com os recursos originais de PC. A renderização dos glifos no jogo e a compatibilidade com outras versões ainda não foram confirmadas. O atlas GXT inglês tem células livres limitadas; fontes CUF separadas e páginas adicionais não são suportadas.

[English](README.md)

Ferramenta independente especifica do jogo. Versao inicial experimental. Validacao offline com os recursos originais de PC fornecidos; as novas fontes ainda nao foram testadas no jogo nem no Windows. Outras versoes e escritas nao sao garantidas. Nao inclui recursos originais dos jogos.

## Inicio
1. Instale Python 3.10+ com Tkinter para Windows. Habilite Add Python to PATH e o launcher Python.
2. Execute INSTALL_DEPENDENCIES.bat uma vez e START.bat.
3. Leia os arquivos do jogo. Use originais intactos, nao o cache do ModLoad ou instalacao modificada.
4. Escolha o idioma, edite textos ou importe CSV. Para o CSV russo separado, selecione Russo [experimental] e marque Alfabeto completo.
5. Gere ModLoad ou exporte arquivos completos modificados. Teste um mod por vez. ZIPs diferenciais exigem ModLoad compativel; arquivos completos nao. Preserve backups dos originais.

## Recursos
Categorias, busca, selecao multipla (Shift+clique, Ctrl+clique, Ctrl+A), edicao direta, CSV com verificacao de hash do original, salvar/carregar projetos, importacao/exportacao de ModLoad compativel e arquivos completos. Geracao automatica de glifos ausentes com fontes do sistema. Alfabeto completo tambem adiciona o preset escolhido. Interface em ingles por padrao e portugues opcional. Consulte AI_CSV_GUIDE.txt. Mods de arquivo completo compativeis sao suportados; variantes de arquivo e patches de textura nao reconhecidos podem ser rejeitados. Nao inclui IA de traducao integrada.

## Formatos
14 recursos CAT reconhecidos (text_unicode, JimakuData, tutorial, vozes arcade e CATs de historia). Selecione a raiz que contem text/text_unicode.cat. Referencias japonesas quando o alinhamento e verificavel.

Fonte Unicode inglesa em font_unicode2/en: font_filter_data.bin, font_unicode_01.gxt (DXT5) e font_size_data.bin. Adiciona glifos somente em celulas vazias verificadas; nao expande paginas. Fontes CUF/GXT separadas, outros idiomas e fontes numericas nao sao alterados. O original testado possui 115 celulas vazias verificadas. Alfabetos grandes podem exceder a capacidade.

## Validacao
18867 registros totais, 16740 registros ingleses editaveis. CSV de menu em russo: 126 edicoes. 66 novos glifos cirilicos no atlas ingles; entradas mapeadas, metricas e blocos comprimidos originais preservados fora das novas celulas. ModLoad PT-BR V1.2 sem texturas reimportado: 14.335 edicoes de texto e um arquivo de fonte. Testados ida e volta CSV, ZIP ModLoad diferencial, ZIP completo e projeto. Interface Tkinter conferida no Linux/Xvfb; falta testar no Windows e a renderizacao dentro do jogo. A renderizacao nativa, encaixe visual e compatibilidade entre versoes precisam de testes. CSV deve corresponder ao hash dos originais. Nao inclui arquivos dos jogos ou fontes do sistema.

Consulte LICENSE e THIRD_PARTY_NOTICES.md.
