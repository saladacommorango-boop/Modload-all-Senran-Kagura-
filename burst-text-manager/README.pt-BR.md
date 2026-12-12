# Burst Re:Newal — Gerenciador de Textos V1.0 Experimental

[English](README.md)

**Experimental:** Adaptação independente experimental da interface comum, com leitor CAT nativo do Burst e codec de fontes existente do Burst. A validação estrutural dos textos passou nos três CATs ingleses fornecidos. As fontes originais do Burst não estavam disponíveis neste teste; a geração automática de glifos e a execução nativa no Windows/no jogo não foram verificadas.

Editor específico do jogo, com filtros, seleção múltipla, importação/exportação CSV, geração automática de glifos com fontes instaladas, gerenciamento de projetos e exportação ModLoad ou de arquivos completos. Os originais são protegidos. Um ModLoad compatível é necessário somente para ZIPs diferenciais. Não inclui arquivos do jogo, traduções, fontes ou binários de ModLoad.

## Instalação
Instale Python 3.10+ com Tkinter. Extraia em pasta separada, execute `INSTALL_DEPENDENCIES.bat` e depois `START.bat`. Selecione os originais intactos, escolha o idioma, edite ou importe CSV e exporte. Inglês é o padrão; Português alterna a interface.

## Recursos nativos
CATs ingleses EN.cat, AdvText.cat e Sub.cat em GameData/Localize/EN/Binary; referências japonesas opcionais. Pares de fontes inglesas originais em GameData/Localize/EN/system/font ou Binary/font: binary_win_00, 00a, 01, 02 e os respectivos LDS fontImage_win. Use os originais correspondentes. 25 presets; caracteres compostos NFC e fontes instaladas com cobertura necessária. Escritas complexas, RTL, CATs desconhecidos e formatos antigos de textura não são garantidos.

## Validação
22.465 registros (EN: 8.382; ADV: 4.381; SUB: 9.702), 16.699 editáveis. Identidade dos CATs e três edições de teste verificadas. Reimportação de CSV, ZIP diferencial, ZIP completo e projeto aprovada. Interface aberta em Linux/Xvfb. Quatro pares BIN/LDS ingleses originais (00, 00a, 01, 02) são obrigatórios para exportar mods pela interface; fontes ausentes bloqueiam corretamente a operação. CATs de traduções antigas com empacotamento não canônico podem ser rejeitados. Referências japonesas alinhadas por chaves nativas. Não substitui testes no jogo.

Consulte AI_CSV_GUIDE.txt, LICENSE e THIRD_PARTY_NOTICES.md.
