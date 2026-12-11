# SENRAN KAGURA Reflexions — Gerenciador de Textos V1.0 Beta

**Compatibilidade experimental — apenas as primeiras versões para PC.** O desenvolvimento e os testes anteriores dentro do jogo utilizaram cópias não oficiais (piratas) das primeiras versões lançadas para PC. As versões atuais da Steam não foram testadas. O gerenciador, o ModLoad correspondente e traduções feitas para as versões iniciais podem não funcionar nas versões atuais; incompatibilidades são prováveis. Utilize sua própria instalação legítima e arquivos originais intactos. Nenhum arquivo original ou cópia do jogo é distribuído.

[English](README.md)

Gerenciador independente de textos para SENRAN KAGURA Reflexions no PC. Permite editar textos, criar traduções com geração automática de glifos e converter mods compatíveis entre ZIPs diferenciais do ModLoad e arquivos completos modificados. Não inclui arquivos do jogo, traduções, fontes externas nem binários do ModLoad.

## Instalação

- Windows e Python 3.10 ou superior com Tkinter (https://www.python.org/downloads/). Marque Add Python to PATH na instalação.
- Extraia o ZIP da release em uma pasta separada. Execute `INSTALL_DEPENDENCIES.bat` uma vez para instalar Pillow, fontTools e NumPy. Depois, execute `START.bat`.
- O idioma padrão da interface é inglês. Clique em Português para alterar.

## Utilização

1. Leia os arquivos do jogo selecionando a pasta da instalação ou GameData. Não é necessário o executável. Use originais intactos, não o cache do ModLoad nem uma instalação modificada.
2. Escolha o idioma da tradução, utilize os filtros e a busca. A referência japonesa é apresentada quando disponível.
3. Edite diretamente ou exporte CSV. Shift+clique seleciona intervalos; Ctrl+clique seleciona registros separados; Ctrl+A seleciona todos os visíveis. Sem seleção, exporta-se o filtro atual. Importe o CSV traduzido. Consulte `AI_CSV_GUIDE.txt` para traduções com IA local.
4. Os glifos são gerados automaticamente na exportação, utilizando fontes instaladas no computador. Com Alfabeto completo desmarcado, são gerados apenas os caracteres ausentes necessários; marcado, inclui também o preset escolhido.
5. Ver mod permite revisar alterações. Abra um ModLoad ou importe arquivos modificados para recuperar traduções e outros recursos compatíveis. Patches diferenciais exigem originais correspondentes.
6. Exporte um ZIP ModLoad ou os arquivos completos modificados em uma pasta/ZIP separado. É necessário um ModLoad compatível com Reflexions para instalar ZIPs diferenciais. Os originais são protegidos. Novo projeto limpa alterações e recursos importados, mantendo a base original; salve ou carregue projetos `.senproj`.

## Compatibilidade e limitações

- Leitura dos CATs ingleses EN.cat, AdvText.cat e Sub.cat e dos três pares BIN/LDS reconhecidos. Versões alternativas compatíveis são descobertas pela estrutura dos arquivos, sem exigir versão específica ou hash do executável. Registros desconhecidos podem receber categorias genéricas.
- ZIPs ModLoad, CSVs e projetos continuam verificando a identidade dos originais. A conversão para arquivos completos exige originais correspondentes. Nem todo manifesto de texturas de terceiros é suportado.
- 25 presets de idiomas. A geração automática usa fontes instaladas; glifos indisponíveis geram avisos. Prefira texto NFC. Escritas complexas, direção direita-esquerda, marcas combinantes e limites da engine para alfabetos grandes não são garantidos.
- Os testes offline utilizaram 14.422 registros reais, três pares de fontes e uma versão alternativa simulada de 15.917 registros. Os 1.602 glifos originais foram preservados. O criador do projeto confirmou o funcionamento do teste em russo dentro do jogo na V002, base desta release. Isso não certifica todos os idiomas, menus ou versões Steam. A compatibilidade com a versão Steam mais recente não foi estabelecida. O pacote limpo em si não foi retestado no Windows.
- A preservação de texturas foi testada com um recurso sintético, não com todos os contêineres reais. Ferramenta beta, sem garantia de compatibilidade universal.

## Código e licença

Código Python, leitores específicos e metadados de categorias incluídos. Consulte [LICENSE](LICENSE) e [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) para o escopo da licença e os créditos de assistência por IA. Projeto não oficial da comunidade.
