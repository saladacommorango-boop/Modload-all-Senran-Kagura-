# SENRAN KAGURA 2: Deep Crimson — PT-BR V022 para Azahar

Tradução de texto, fontes e interface na resolução original. **Sem HD Pack.**
Edição USA CTR-P-BNUE; Title ID `0004000000165000`. Windows x64.
Este pacote não contém o jogo, ROM, saves nem executável do porte para PC.

## Instalar no Azahar (Windows)

1. Adicione sua cópia USA descriptografada do jogo ao Azahar.
2. Clique com o botão direito no jogo e abra **Open Mods Location**. Copie o
   endereço da pasta que termina em `0004000000165000`.
3. Feche o jogo e o Azahar. Extraia este ZIP numa pasta à parte.
4. Abra `Aplicar_Mod_PTBR.exe`. Selecione sua imagem USA compatível
   (`.3ds`, `.cci` ou `.cxi`) e, como destino, escolha a pasta do ID aberta
   no passo 2. **Não escolha a subpasta `romfs`.**
5. Confira o endereço na confirmação do instalador. Aguarde a validação e
   a geração dos 83 arquivos modificados.
6. Confirme que o resultado está em
   `load/mods/0004000000165000/romfs/`. No Azahar, deixe **Enable Game Patching**
   ligado e abra o jogo. Teste primeiro sem outros mods conflitantes.

A ROM e os saves ficam intactos. Se já houver arquivos nos mesmos caminhos,
o instalador cria backup fora da pasta `romfs` ativa.

## Conferir e desfazer

- `VALIDAR_ROM.cmd`: verifica a ROM e reconstrói a tradução em memória sem
  instalar nada.
- `RESTAURAR_MOD.cmd`: com o jogo fechado, escolha o `backup.json` criado
  na instalação. A restauração não sobrescreve arquivos alterados depois.
- Se a tradução não carregar, confirme a edição USA, o ID da pasta,
  **Enable Game Patching** e a conclusão da validação do instalador.

## Estado

A reconstrução e os destinos passaram por testes automatizados do projeto;
a instalação real e a apresentação em jogo no Azahar ainda precisam ser
confirmadas pelo usuário. CIA, imagem criptografada, edição JP/EUR e formatos
comprimidos não são aceitos pelo instalador V022. Updates ou mods que alterem
os mesmos arquivos podem causar conflito. Este pacote não inclui texturas HD.

Para Android/Linux, este EXE não funciona diretamente; a edição universal V022
inclui uma opção de exportar `romfs` a partir do Windows.
