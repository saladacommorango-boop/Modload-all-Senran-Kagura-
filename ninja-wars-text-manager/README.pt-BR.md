# Neptunia x SENRAN KAGURA Ninja Wars - Gerenciador de Textos V1.0 Experimental

**Compatibilidade / validação:** Validação offline com os recursos de PC fornecidos. A expansão das fontes BIN/LDS A8/SDF e o suporte a TTB são experimentais. Renderização no jogo, Windows e outras versões ainda não foram verificados.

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
GameData/Text/text.ttb (alvo ingles enUS e referencia japonesa). Preserva todas as outras tabelas de idiomas e identidades nativas de grupos/registros. Selecione a raiz do jogo ou GameData.

Pares BIN/LDS ingleses 00-04, A8/SDF nativo. A fonte 05 e apenas numerica e nunca e alterada. As quatro fontes principais ja possuem o alfabeto russo completo; a fonte 04 precisa de 66 glifos e uma pagina adicional de atlas. Expansao de paginas e novas metricas estimadas sao experimentais.

## Validacao
9462 registros totais, 6042 registros ingleses editaveis. CSV de menu em russo: 162 edicoes. 66 novos glifos cirilicos na fonte auxiliar 04, preservando os 105 glifos e metadados originais. Os quatro pares principais ja com russo e o par numerico permaneceram intactos. TTB PT-BR anterior reimportado: 5.435 edicoes. Testados ida e volta CSV, ZIP ModLoad diferencial, ZIP completo e projeto. Interface Tkinter conferida no Linux/Xvfb; falta testar no Windows e a renderizacao dentro do jogo. A renderizacao nativa, encaixe visual e compatibilidade entre versoes precisam de testes. CSV deve corresponder ao hash dos originais. Nao inclui arquivos dos jogos ou fontes do sistema.

Consulte LICENSE e THIRD_PARTY_NOTICES.md.
