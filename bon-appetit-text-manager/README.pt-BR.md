# SENRAN KAGURA Bon Appétit! — Gerenciador de Textos V1.0 Beta

**Compatibilidade experimental.** Testado dentro do jogo apenas na primeira versão para PC. O teste do menu em russo foi confirmado pelo criador. Outros idiomas e as versões atuais da Steam não foram validados; o gerenciador, ModLoad e traduções existentes podem ser incompatíveis.

[English](README.md)

Gerenciador independente de textos para o jogo de PC, com filtros específicos, seleção múltipla, CSV e geração automática de glifos. Importe mods compatíveis ou arquivos completos modificados e exporte ZIPs diferenciais ou recursos completos sem modificar os originais.

## Instalação
Windows e Python 3.10+ com Tkinter. Marque Add Python to PATH ao instalar Python. Extraia a release fora do jogo, execute `INSTALL_DEPENDENCIES.bat` uma vez (Pillow, fontTools e NumPy) e depois `START.bat`. Inglês é o padrão; clique em Português para alterar.

## Utilização
1. Leia os arquivos do jogo selecionando a pasta original que contém o executável. Utilize originais intactos, não o cache nem uma instalação modificada.
2. Escolha o idioma e a categoria. Edite diretamente ou selecione registros com Shift+clique, Ctrl+clique e Ctrl+A. Exporte CSV dos selecionados ou do filtro atual. Altere a coluna de tradução e importe novamente. Consulte `AI_CSV_GUIDE.txt` para IA local.
3. Glifos são gerados automaticamente na exportação a partir de fontes instaladas. Alfabeto completo inclui o preset escolhido; desmarcado, inclui apenas os caracteres ausentes usados na tradução.
4. Abra ModLoad ou importe arquivos modificados compatíveis para recuperar textos, fontes e recursos suportados. Patches diferenciais exigem hashes originais correspondentes. Ver mod permite revisar as alterações.
5. Exporte ModLoad ZIP ou arquivos completos em pasta/ZIP separado. Os originais são protegidos. ModLoad compatível é necessário apenas para ZIPs diferenciais. Novo projeto limpa alterações mantendo a base original; salvar/carregar usa `.senproj`.

## Compatibilidade e limitações
- Bancos MRSC/MRDB: ScriptData_EN.bin, TextDB.bin e SignalCtrlSubtitlesDB.bin. ScriptData.bin é necessário para alinhamento japonês. Somente o par inglês `en_font00.mft/mib` reconhecido permite escrita. ModLoad utiliza Resource; arquivos completos preservam Resource ou DeploymentRoot/Resource.
- 25 presets. A geração precisa de fontes instaladas com os caracteres necessários; ausências são informadas. Prefira NFC. Escritas complexas, RTL, marcas combinantes e expansões grandes são experimentais. O tradutor deve verificar comprimento e encaixe visual dos textos.
- Testes offline com 5.701 registros, 3.531 alterações históricas recuperadas e 264 glifos originais preservados. O teste russo de menu, com 103 textos e 66 glifos adicionais, foi gerado na V001 e o criador confirmou a renderização do russo no jogo. O pacote limpo altera somente o título da janela e a documentação; não foi retestado no Windows. Compatibilidade com a Steam atual e demais idiomas ainda experimental. A preservação de recursos não textuais foi validada com recurso sintético, não todos os manifestos de textura.

Não inclui arquivos originais, traduções, fontes externas ou executáveis ModLoad. Código Python incluído. Consulte [LICENSE](LICENSE) e [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Projeto não oficial da comunidade.
