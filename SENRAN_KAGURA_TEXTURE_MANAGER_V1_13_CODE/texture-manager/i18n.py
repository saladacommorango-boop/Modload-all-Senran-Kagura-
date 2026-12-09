"""UI localization; canonical game names and engine settings never change."""
import tkinter as tk
from tkinter import ttk as _ttk, messagebox as _mb, filedialog as _fd, simpledialog as _sd

LANG='pt'
EN={
'Remover adaptação':'Remove adaptation',
'Selecione uma textura do alvo ou arraste sobre a linha de destino. Para montar um mod livre, limpe o alvo.':'Select a target texture or drop onto its row. To build a free-form mod, clear the target.',
'Substituir alvo':'Replace target',
'Carregar novos arquivos no alvo apagará as texturas do mod em montagem. Deseja continuar?':'Loading new target files will discard the textures in the mod being built. Continue?',
'Leitura cancelada. Alvo anterior preservado.':'Scan cancelled. Previous target preserved.',
'Nenhuma textura encontrada. Alvo anterior preservado.':'No textures found. Previous target preserved.',
'Leitura':'Scan',

'Nenhuma textura':'No textures','Arquivos / ZIP':'Files / ZIP','Pasta':'Folder','Limpar':'Clear','Buscar:':'Search:','Extrair...':'Extract...','Extrair PNG':'Extract PNG','Extrair original':'Extract original','Falhas (primeiras 5):':'Failures (first 5):','Marcar alteradas':'Select modified','Formato:':'Format:','Tipo:':'Type:','Limpar seleção':'Clear selection','Contêiner / arquivo':'Container / file','Textura':'Texture','Res.':'Res.','Formato':'Format','Tipo':'Type','Conteúdo do mod (0)':'Mod contents (0)','Referências opcionais':'Optional references','Arraste texturas da origem para cá.':'Drag source textures here.','Remover':'Remove','Esvaziar mod':'Clear mod','Contêiner':'Container','Origem / modo':'Source / mode','Todos':'All','Outros':'Other','Indexado':'Indexed','Avulsa':'Standalone','Manual':'Manual','Manual*':'Manual*','Original do alvo':'Target original','Preservar origem (até 4K)':'Keep source (up to 4K)','Enquadrar (sem cortar)':'Fit (no crop)','Proporção exata':'Exact aspect ratio','Esticar para alvo':'Stretch to target','Recortar para preencher':'Crop to fill','Recursos de textura':'Texture resources','Todos os arquivos':'All files','Substituir referências':'Replace references','Recarregar referências remove as associações manuais; os itens arrastados ao mod permanecem. Continuar?':'Reloading references removes manual mappings; dragged mod items remain. Continue?','Escolher pasta de recursos':'Choose resource folder','Escolher CAT, ZIP ou imagens':'Choose CAT, ZIP or images','Extração':'Extraction','Selecione as texturas que deseja extrair.':'Select the textures to extract.','Extrair imagens selecionadas':'Extract selected images','Pasta de extração':'Extraction folder','Extrair formato original (DDS / PNG)':'Extract original format (DDS / PNG)','Extrair como PNG':'Extract as PNG','Cancelar':'Cancel','Relatório de leitura':'Scan log','Base do alvo: não escolhida':'Target base: not selected','Abra a origem, escolha o jogo no alvo e arraste as texturas para montar o mod.':'Open the source, select the target game and drag textures to build a mod.','Selecione na origem; o alvo pode ficar vazio.':'Select source textures; the target can remain empty.','0 destinos na fila':'0 mod items','GERENCIADOR DE TEXTURAS':'TEXTURE MANAGER','Edição e ModLoad • originais intactos':'Editing and ModLoad • originals intact','ORIGEM — qualquer textura':'SOURCE — any texture','ALVO — conteúdo do mod':'TARGET — mod contents','Localizar no alvo':'Find in target','Ver prévias':'View previews','Simular':'Simulate','Origem':'Source','Alvo atual':'Current target','Resultado adaptado':'Adapted result','Enviar ao alvo →':'Send to target →','Ver mod':'View mod','Gerar ModLoad':'Build ModLoad','Exportar adaptadas':'Export adapted','Abrir saída':'Open output','Base original do alvo...':'Target original base...','Incluir demais recursos das referências':'Include other reference resources','Ajuste:':'Fit:','Resolução de saída:':'Output resolution:','HD: risco':'HD: risk','Cancelar leitura':'Cancel scan','Operação em curso':'Operation in progress','Conclua ou cancele a leitura antes de fechar.':'Finish or cancel the scan before closing.','Operação não concluída.':'Operation failed.','Erro':'Error','Abra um ModLoad por vez neste lado.':'Open one ModLoad at a time on this side.','Indexando sem gerar miniaturas...':'Indexing without generating thumbnails...','Jogo':'Game','Alteradas':'Modified','Abra os recursos na origem primeiro.':'Open source resources first.','Sem perfil de comparação para esse jogo.':'No comparison profile for this game.','Comparação':'Comparison','Localizar':'Find','Selecione uma única textura de origem.':'Select exactly one source texture.','Esta textura não tem nome interno confiável. Use a busca por arquivo/resolução e confira as prévias.':'This texture has no reliable internal name. Search by file/resolution and check previews.','Nenhum nome interno igual no alvo. A associação manual continua disponível.':'No matching internal name in target. Manual mapping is available.','Fila':'Queue','Arraste uma textura da origem para o conteúdo do mod.':'Drag a source texture into the mod contents.','Base original':'Original base','A base do ModLoad aberto está ausente ou pertence a outro jogo. Recarregue o alvo.':'The open ModLoad base is missing or belongs to another game. Reload the target.','Nome do mod':'Mod name','Nome:':'Name:','Mod de texturas':'Texture mod','Versão':'Version','Versão:':'Version:','Salvar novo ModLoad':'Save new ModLoad','Risco experimental':'Experimental risk','HD, MIB, CAT com tamanho variável e recursos por assinatura podem falhar no jogo. Continuar?':'HD, MIB, variable-size CAT and signature-based resources may fail in game. Continue?','ModLoad gerado':'ModLoad created','Destino repetido na fila. Remova a associação duplicada.':'Duplicate target in queue. Remove the duplicate mapping.','Preparando ModLoad...':'Preparing ModLoad...','Prévia':'Preview','Selecione uma textura.':'Select a texture.','Selecione uma origem e um destino.':'Select a source and a target.','Destino':'Target','DDS derivado do MIB; reinserção experimental.':'DDS derived from MIB; experimental reinsertion.','Prévia pronta.':'Preview ready.','Decodificando somente os itens selecionados...':'Decoding selected items only...','Prévia ampliada':'Large preview','Referência':'Reference','Adaptada':'Adapted','Selecione uma ou mais texturas na origem.':'Select one or more source textures.','Limite':'Limit','Entrada máxima: 8192 pixels por eixo e 64 MP.':'Maximum input: 8192 pixels per axis and 64 MP.','Para substituir uma referência específica, arraste uma textura por vez.':'To replace a specific reference, drag one texture at a time.','Substituir textura':'Replace texture','Remover todas as texturas do mod em montagem?':'Remove all textures from the mod being built?','Alvo / fila de mod':'Target / mod queue','Resolução':'Resolution','Remover selecionadas':'Remove selected','Fechar':'Close','Exportação':'Export','Preparando exportação...':'Preparing export...','Exportar adaptadas exige referências manuais. Para extrair imagens sem alvo, use Extrair PNG ou Extrair original no painel.':'Exporting adapted images requires manual references. To extract without a target, use Extract PNG or Extract original in the panel.','Pasta de saída das texturas adaptadas':'Output folder for adapted textures','Saída':'Output','Nenhuma exportação realizada.':'No export yet.','Idioma:':'Language:', 'Leitura experimental':'Experimental reading','Experimental / sem suporte':'Experimental / unsupported','Limpar origem':'Clear source','Origem limpa. Conteúdo do mod preservado.':'Source cleared. Mod contents preserved.',
' | Gerenciador de Texturas — Beta':' | Texture Manager — Beta',
'Não foi possível localizar o destino de algumas texturas. Abra referências opcionais apenas para esses itens e arraste sobre o membro correto. Nenhum ZIP parcial foi gerado:\n':'Some texture destinations could not be resolved. Open optional references for those items and drop onto the correct member. No partial ZIP was created:\n',
}
# These fragments occur only in authored status/dialog text. Paths and actual engine
# arguments are never passed through localization for processing.
PARTS={
'Conteúdo do mod (':'Mod contents (',' sel. | pág. ':' selected | page ',' textura(s) selecionada(s). Escolha o formato:':' texture(s) selected. Choose format:',' imagens identificadas.':' images found.',' (pendente)':' (pending)','Base original — ':'Original base — ','Use a ferramenta correspondente a ':'Use the tool for ','Lendo ':'Reading ',' arquivos, ':' files, ',' texturas: ':' textures: ',' texturas em ':' textures in ',' recursos. ':' resources. ',' avisos; consulte Log.':' warnings; see Log.','Perfil de exportação ainda não validado para ':'Export profile not validated for ','O ModLoad aberto pertence a ':'The open ModLoad belongs to ','. Recarregue o alvo.':'. Reload the target.','Base original de ':'Original base for ','Comparando ':'Comparing ',' alteradas selecionadas; ':' modified selected; ',' sem comparação. Consulte Log.':' unmatched. See Log.','Comparação: ':'Comparison: ',' textura(s) com bytes diferentes selecionada(s). ':' texture(s) with different bytes selected. ',' sem correspondência segura (Log).':' without safe matches (Log).',' textura(s) com nome igual no alvo. Escolha os destinos e confira as prévias; nada foi aplicado.':' texture(s) with matching names in target. Choose destinations and check previews; nothing applied.','A fila pertence a ':'The queue belongs to ','. Volte a esse jogo ou remova os itens da fila.':'. Return to that game or remove queue items.','Não há perfil de ModLoad validado para ':'No validated ModLoad profile for ','. A extração e a adaptação de imagens continuam disponíveis.':'. Extraction and image adaptation remain available.','ModLoad pronto: ':'ModLoad ready: ',' recurso(s).':' resource(s).',' recurso(s) validados por hashes.\nOriginais intactos. Teste no jogo.':' resource(s) verified by hashes.\nOriginals intact. Test in game.','Referência modificada sem membro original identificável: ':'Modified reference without an identifiable original member: ','Origem: ':'Source: ','Destino: ':'Target: ',' selecionada(s)':' selected','Conversão: ':'Conversion: ','O mod atual pertence a ':'The current mod belongs to ','. Esvazie-o ou volte ao jogo anterior.':'. Clear it or return to the previous game.','Sem perfil de ModLoad para ':'No ModLoad profile for ',' destinos já têm outra origem. Substituir?':' targets already have another source. Replace?',' textura(s) no mod de ':' texture(s) in the mod for ','. Arraste mais ou gere o ZIP.':'. Drag more or build the ZIP.',' no mod':' in mod',' — automático':' — automatic','Exportando ':'Exporting ',' concluídas. ':' completed. ',' arquivos gerados.\n':' files created.\n','\nConfira RELATORIO.json. Nenhum CAT/MIB original foi alterado.':'\nSee RELATORIO.json. No original CAT/MIB was changed.','Escolha a pasta de ':'Choose the folder for ',' ou sua pasta GameData.':' or its GameData folder.',' ou DeploymentRoot.':' or DeploymentRoot.',' ou a raiz que contem Text/text.ttb.':' or the root containing Text/text.ttb.',
}
EN.update({'Localizar original':'Locate original','Escolher arquivo original':'Choose original file','Indique o arquivo original correspondente. O mod em montagem sera preservado.':'Select the matching original file. Your mod contents will be preserved.','Nenhum arquivo com esse nome foi encontrado na base selecionada.':'No file with that name was found in the selected base.','Arquivo original':'Original file','Todos os arquivos':'All files'})
EN.update({'Base: não escolhida':'Base: not selected'})
EN.update({'Exportar arquivos modificados':'Export modified files','Pasta para arquivos modificados':'Folder for modified files','Arquivos modificados exportados':'Modified files exported','Preparando arquivos modificados...':'Preparing modified files...','Somente os arquivos alterados foram exportados. Originais intactos.':'Only changed files were exported. Originals intact.'})
PARTS.update({'Arquivos modificados exportados: ':'Modified files exported: '})
EN.update({'Somente alterações enfileiradas; o catálogo permanece intacto.':'Only queued changes; the catalog remains intact.','Jogo de origem':'Source game','Textura de origem':'Source texture','Contêiner de destino':'Target container','Textura de destino':'Target texture','Res. origem / referência':'Source / reference size','Texturas no mod':'Textures in mod','Jogo de destino':'Target game','Automático (a resolver na exportação)':'Automatic (resolved at export)'})
REVERSE={v:k for k,v in EN.items()}
def tr(value):
    if LANG!='en' or not isinstance(value,str):return value
    if value in EN:return EN[value]
    # Translate fragments in generated text, using a single pass to avoid cascading.
    import re
    if not value:return value
    return _PART_RE.sub(lambda m:PARTS[m.group()],value)
import re
PARTS.update({k:v for k,v in EN.items() if k.endswith('\n')})
_PART_RE=re.compile('|'.join(re.escape(k) for k in sorted(PARTS,key=len,reverse=True)))

class DisplayVar(tk.StringVar):
    def __init__(self,master=None,value='',name=None):
        self.raw=value;super().__init__(master=master,value=tr(value),name=name)
    def set(self,value):self.raw=value;super().set(tr(value))
    def refresh(self):super().set(tr(self.raw))

class ChoiceVar(tk.StringVar):
    def __init__(self,master=None,value='',name=None):super().__init__(master=master,value=tr(value),name=name)
    def get(self):
        v=super().get();return REVERSE.get(v,v)
    def set(self,value):super().set(tr(value))

class Widgets:
    def __getattr__(self,name):
        obj=getattr(_ttk,name)
        if name not in ('Label','LabelFrame','Button','Checkbutton'):return obj
        def make(*a,**kw):
            if 'text' in kw:kw['text']=tr(kw['text'])
            return obj(*a,**kw)
        return make
ttk=Widgets()

class Dialogs:
    def __init__(self,module):self.module=module
    def __getattr__(self,name):
        def call(*a,**kw):
            a=list(a)
            for i in range(min(2,len(a))):
                if isinstance(a[i],str):a[i]=tr(a[i])
            for k in ('title','message','prompt','initialvalue'):
                if k in kw:kw[k]=tr(kw[k])
            if 'filetypes' in kw:kw['filetypes']=[(tr(label),pattern) for label,pattern in kw['filetypes']]
            return getattr(self.module,name)(*a,**kw)
        return call
messagebox=Dialogs(_mb);filedialog=Dialogs(_fd);simpledialog=Dialogs(_sd)

def switch(root,language,choices,displays):
    global LANG
    old=LANG
    if language==old:return
    canonical=[v.get() for v in choices];LANG=language
    def back(s):return REVERSE.get(s,s) if old=='en' else s
    def walk(w):
        for c in w.winfo_children():
            if isinstance(c,_ttk.LabelFrame) or (isinstance(c,(_ttk.Label,_ttk.Button,_ttk.Checkbutton)) and not c.cget('textvariable')):
                try:c.configure(text=tr(back(c.cget('text'))))
                except tk.TclError:pass
            if isinstance(c,_ttk.Combobox):
                c.configure(values=[tr(back(v)) for v in c.cget('values')])
            if isinstance(c,_ttk.Treeview):
                for col in c['columns']:c.heading(col,text=tr(back(c.heading(col,'text'))))
            if isinstance(c,_ttk.Notebook):
                for tab in c.tabs():
                    val=c.tab(tab,'text');c.tab(tab,text=tr(back(val)))
            walk(c)
    walk(root)
    for v,raw in zip(choices,canonical):v.set(raw)
    for v in displays:v.refresh()
