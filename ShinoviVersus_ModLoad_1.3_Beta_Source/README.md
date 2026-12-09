# SENRAN KAGURA SHINOVI VERSUS — ModLoad 1.3 Beta

Carregador de mods de recursos para a versão PC (Windows, jogo x86).
Projeto comunitário não oficial. A tradução e os mods são distribuídos separadamente.

## Instalação

1. Feche o jogo. Faça backup de qualquer `dinput8.dll` e `modload/shinovi_prepare.exe` existentes, fora da pasta do jogo. Não misture carregadores diferentes que usem `dinput8.dll`.
2. Extraia o ZIP de instalação diretamente na pasta que contém `SKShinoviVersus.exe`. A DLL deve ficar ao lado do executável; o preparador em `modload/`.
3. Coloque os mods compatíveis dentro de `modload/`. ZIPs de mods não precisam ser extraídos. Para a tradução PT-BR, use apenas uma variante e selecione inglês no jogo.
4. Abra o jogo normalmente. O cache é preparado automaticamente na primeira leitura de recurso.

```
SKShinoviVersus.exe           (seu jogo; não fornecido)
dinput8.dll
modload/
  shinovi_prepare.exe
  MeuMod.zip
  OutroMod/
    model/...
  loose/
```

## Formatos e prioridade

- Patches com manifesto `modload.json` (deltas SKD2) e substituição de arquivos completos, como CAT, GXT, BIN, DDS, ACB e AWB, além de outros formatos de recursos aceitos pelo carregador.
- ZIPs, ZIPs com pastas de embalagem e ZIPs aninhados (até quatro níveis); pastas independentes, caminhos relativos ao jogo e arquivos soltos cujo nome seja inequívoco.
- A tradução oficial é aplicada primeiro. Nos demais mods, o último em ordem alfabética vence os conflitos; `modload/loose/` vence por último. Não há fusão automática de conteúdos internos de CAT.
- O destino deve existir como recurso solto no jogo. CPK inteiro é experimental (somente redirecionamento; não permite alterar entradas internas de CPK). RAR e 7z devem ser extraídos antes.
- Limites: até 8 GiB por arquivo completo, 16 GiB no cache final e 512 MiB por recurso de delta. Reserve espaço para cache e arquivos temporários.
- Não carrega DLL, ASI, EXE ou scripts executáveis de terceiros. Não substitui saves, configurações ou executáveis do jogo. Compatibilidade com outros carregadores não garantida.

## Diagnóstico e remoção

`PREPARAR_MODS.bat` permite preparar manualmente, com o jogo fechado. Mods opcionais inválidos são recusados isoladamente; falhas críticas ou tradução oficial incompatível podem desativar o cache. Consulte `modload/preparacao_sv_v001.log` e `modload/runtime_sv_v002.log`.

`DIAGNOSTICO_MODLOAD.bat` é opcional: opções 1/2 isolam uma variante da tradução PT-BR 1.2; opção 3 volta a todos os mods. O modo permanece ativo entre sessões. Se você veio de uma versão de teste, selecione 3 para voltar ao modo normal.

`COLETAR_LOGS.bat` gera `DIAGNOSTICO_SV.txt` localmente. Revise o relatório antes de compartilhar: ele pode conter caminhos de instalação, nomes de usuário e nomes dos mods. Não existe envio automático.

Para desativar um mod, feche o jogo e mova o ZIP ou a pasta para fora de `modload/`. O cache será reconstruído na próxima execução. Para remover o carregador, feche o jogo, remova apenas a DLL e o preparador fornecidos por este pacote e restaure a DLL anterior, se houver. Não apague seus mods ou os arquivos originais do jogo. O cache gerado `modload/cache_sv_v001/` pode ser apagado com o jogo fechado.

## Limitações desta beta

O preparador foi testado no Linux com 19 testes automatizados e com recursos reais da tradução (58/58 e 15/15); a integração com o gerenciador de texturas também passou (60 recursos). A compilação pública é PE32/x86. A DLL recompilada para esta publicação ainda precisa de validação em Windows no jogo. A compatibilidade com todo mod de terceiros não é garantida.

O ajuste do rótulo FILE para ARQ. em memória é condicionado à tradução e à assinatura do executável; NONE permanece original por padrão. Nenhum executável do jogo é modificado no disco. O redirecionamento de CPK inteiro foi testado apenas com dados simulados.

## Licenças

Código do projeto: MIT (mesma licença do repositório). Consulte `LICENSE.txt` e os avisos do Go em `avisos/`. A DLL de redirecionamento é própria deste projeto; a DLL DirectInput do sistema é carregada do Windows em tempo de execução. Não há Ultimate ASI Loader nem arquivos originais do jogo incluídos.
