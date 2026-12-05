# Senran ModLoader V5.25 Beta — código-fonte do motor

- GK — desenvolvimento com auxílio do GPT-6.2.
- Contém motor C#, scripts PowerShell e gerenciador HTML. O código-fonte nativo do ASI não está incluído.
- `prefer_game_body_scales` é opt-in: preserva o `plbodyscl.bin` do jogo no caso de conflito, sem mesclar arquivos BIN.
- USM AnchorFinder: procura ±512 bytes, valida SHA-256 e usa fallback de ±2 MiB.
- Os nomes dos scripts, namespaces e esquemas de cache são identificadores internos de compatibilidade.
- Para instalar e jogar, baixe o pacote principal, que inclui o ASI e o Ultimate ASI Loader de ThirteenAG.
- Licença MIT: LICENSE.txt. A execução no Windows não foi verificada nesta revisão.
