# SENRAN KAGURA Estival Versus — Gerenciador de Textos V1.0 Beta

[English](README.md)

A release pública V1.0 Beta utiliza o código V001 aprovado, sem alterações funcionais. A janela pode continuar mostrando V001. O criador confirmou o funcionamento em seu teste; a cobertura de todos os idiomas, versões do jogo e a reconstrução integral de CATs reais de textura ainda não foram verificadas.

## Instalação e uso
1. Instale Python 3.10+ para Windows, com Tkinter e Python no PATH.
2. Extraia o ZIP fora da pasta do jogo. Execute `INSTALL_DEPENDENCIES.bat` (Pillow e fontTools) e `START.bat`.
3. Leia a instalação original que contém `GameData`. Selecione idioma e categoria, edite os textos ou importe CSV. A referência japonesa é opcional. Inglês é o padrão; português é opcional.
4. Shift+clique, Ctrl+clique e Ctrl+A permitem exportar lotes CSV para tradução manual ou por IA externa. Edite somente a coluna `translation`. Veja `AI_CSV_GUIDE.txt`.
5. Use Novo projeto, Salvar e Carregar, importe um ModLoad compatível ou arquivos completos, e exporte um ZIP diferencial ou arquivos completos modificados. Os originais não são sobrescritos. ZIPs diferenciais precisam de ModLoad compatível e dos originais correspondentes.

## Compatibilidade
- Leitura de `TEXT_E.cat`, `AdvTextE.cat`, `tutorialE.cat` e três pares ingleses BIN/LDS. Filtros estruturais/heurísticos; registros não reconhecidos ficam em Outros / revisar.
- 25 presets, geração automática de glifos ausentes com fontes instaladas. Alfabeto completo é opcional. Prefira caracteres pré-compostos NFC; escritas complexas e ligaduras não têm funcionamento garantido.
- Patches de textura DDS compatíveis são preservados sem recompressão. A reconstrução de CATs completos exige os originais correspondentes. Patches não verificados só podem ser mantidos no ZIP diferencial com confirmação. `Extras/USM_LEGENDAS.json` é preservado separadamente, sem conversão ou instalação automática.
- Testes offline: 27.462 registros, 517 glifos originais preservados, 44 novos glifos, 21.064 alterações recuperadas da tradução histórica, 249 patches DDS em 35 CATs e um extra USM. Não foi confirmada a reconstrução integral dos CATs de textura reais. O gerenciador não inclui tradução automática por IA; apenas facilita o fluxo externo via CSV.

Não inclui arquivos originais do jogo, traduções, fontes externas ou binários ModLoad. Projeto não oficial, com código-fonte, licença MIT e avisos de IA/terceiros. Consulte [LICENSE](LICENSE) e [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
