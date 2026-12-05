Senran ModLoader — Burst Re:Newal V0.2 Beta
===========================================

ModLoader não oficial de GK. Prepara uma camada em modload/_override, sem substituir GameData ou o executável do jogo. O carregamento básico foi confirmado pelo usuário na Steam 1.04; nem todos os tipos de mod foram testados.

Requisitos
==========
- Windows x64, Windows PowerShell 5.1 e .NET Framework 4.x (4.8 recomendado).
- Jogo instalado (SKBurstReNewal.exe e GameData).
- ASI Loader x64 compatível. A dinput8.dll inclusa é a mesma do pacote do Estival; este binário exato ainda não foi testado de forma independente no Burst nesta revisão. Se já possui um ASI Loader funcional, mantenha-o e não sobrescreva DLLs sem conferir.
- Chrome ou Edge recente para o gerenciador HTML opcional. Não exige Python nem internet para uso normal.

Instalação
==========
1. Feche o jogo. Faça backup de DLLs/ASI Loader existentes e das configurações de mods. Extraia o ZIP na pasta principal do jogo. Mantenha ASI, DLL e HTML junto ao executável e preserve a estrutura de modload.
2. Coloque os mods compatíveis na pasta modload. Não extraia ZIPs diferenciais que contenham modload.json.
3. Abra GERENCIADOR_MODLOAD.html para organizar prioridades, ativar/desativar mods ou detectar conflitos potenciais. Inglês é o padrão; use o botão PT-BR. Escolha a pasta do jogo, organize e salve. Número menor na lista = maior prioridade. Atualize e salve após incluir mods; itens não registrados podem ter precedência no motor.
4. Inicie o jogo. Uma tela preta temporária pode ocorrer durante a preparação do cache inicial ou após mudanças. Se não terminar, consulte os logs.

Formatos e limitações
=====================
- ZIP, CAT, BIN, ACB e AWB compatíveis são reconhecidos pelo motor. Não há garantia universal.
- RAR falhou em teste real. RAR/7z são experimentais e dependem dos descompactadores disponíveis. Extraia mods convencionais nesses formatos em uma pasta separada dentro de modload, preservando caminhos. Não extraia ZIPs diferenciais. O HTML não inspeciona RAR/7z internamente.
- EN.cat, AdvText.cat e Sub.cat obedecem à prioridade de arquivo inteiro. Não ative as duas variantes da tradução. Ao contrário do Estival, não há mesclagem de registros textuais.
- Alguns CATs de textura compatíveis podem ser mesclados. Recursos incompatíveis podem ser ignorados ou substituídos conforme a prioridade. A detecção de conflitos é indicativa.
- Utilize mods confiáveis. O ModLoader não concede acesso a DLCs. Windows 7/8.1 e outras versões do jogo não foram testados.

Problemas e remoção
===================
- Consulte SenranBurstModLoad.log e modload/SenranBurstModLoad_Prepare.log. RECURSO_IGNORADO, MOD_IGNORADO e CAT_IGNORADO indicam recursos rejeitados. Para a tradução PT-BR RC1.8 Dual Base, espera-se aceitos=11 | ignorados=3 e OK_PARCIAL quando os três recursos ignorados forem exclusivamente os patches de texto da outra base (1.00 ou Steam 1.04). Verifique quais recursos foram ignorados: outras rejeições podem indicar incompatibilidade. Isso não comprova a exibição correta. Pacotes anteriores de base única normalmente apresentam aceitos=11 | ignorados=0.
- Para desativar um mod, retire-o ou desmarque-o e salve. Para desativar o ModLoader, feche o jogo e retire SenranBurstModLoad.asi. Faça backup antes de remover modload. Não retire DLL compartilhada sem verificar dependências.
- Ao relatar problemas, inclua versão do jogo e Windows, formato do mod, passos e logs sem caminhos pessoais.

Créditos/licença
================
GK — desenvolvimento. GPT-6.2 — auxílio de IA. Ultimate ASI Loader por ThirteenAG (licença MIT separada). Código C#, PowerShell e HTML incluído; código nativo do ASI não incluído. Projeto de fãs não oficial, sem arquivos completos do jogo ou executável do jogo. Consulte as licenças e avisos.
