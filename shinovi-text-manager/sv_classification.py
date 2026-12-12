"""Native categories: mapped only on verified original hashes. No game text embedded."""
from pathlib import Path
import json
LABELS={'MENUS_INTERFACE': ('Menus e interface', 'Menus & interface'), 'PERSONAGENS_E_EQUIPES': ('Personagens e equipes', 'Characters & teams'), 'ACESSORIOS': ('Acessórios', 'Accessories'), 'ROUPAS': ('Roupas', 'Outfits'), 'CABELOS': ('Cabelos', 'Hairstyles'), 'GALERIA_COLECIONAVEIS': ('Galeria e colecionáveis', 'Gallery & collectibles'), 'PERFIS': ('Perfis', 'Profiles'), 'APRESENTACOES': ('Apresentações', 'Introductions'), 'HISTORIA_DIALOGOS': ('História e diálogos', 'Story & dialogue'), 'LEGENDAS': ('Legendas', 'Subtitles'), 'MUSICAS': ('Músicas', 'Music'), 'CREDITOS': ('Créditos', 'Credits'), 'DEBUG_TESTE': ('Debug e testes', 'Debug & tests'), 'TECNICOS': ('Marcadores e técnicos', 'Markers & technical'), 'SEM_EN': ('Sem texto inglês', 'No English text'), 'other': ('Outros / revisar', 'Other / review')}
LABELS.update({'MENUS':('Menus','Menus'),'ITEMS':('Itens','Items'),'STORY':('Historia e dialogos','Story & dialogue'),'TUTORIAL':('Tutoriais','Tutorials'),'SUBS':('Legendas','Subtitles'),'ARCADE':('Vozes arcade','Arcade voices'),'OTHER':('Outros / revisar','Other / review')})
MAP=json.loads(Path(__file__).with_name('category_ids.json').read_text(encoding='utf8'))
def label(key,english=False):return LABELS.get(key,('Todos os textos','All records'))[int(english)]
def classify(kind,digest,row):return MAP.get(digest,{}).get(row.id,kind if kind in LABELS else 'OTHER')
