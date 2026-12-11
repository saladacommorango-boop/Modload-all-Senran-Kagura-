"""Conservative categories from native sections plus interface keywords.
Uncertain mixed groups remain mixed; no positional guesses for unseen builds.
"""
import re
LABELS={
 'menu':('Menus e interface','Menus & interface'),
 'options':('Opções e gráficos','Options & graphics'),
 'controls':('Controles e teclas','Controls & keys'),
 'story':('História e eventos','Story & events'),
 'arcade':('Arcade','Arcade'),
 'talk':('Conversas','Conversations'),
 'pair_battle':('Pair Battle','Pair Battle'),
 'pair_talk':('Pair Talk','Pair Talk'),
 'gameplay':('Gameplay e HUD','Gameplay & HUD'),
 'missions':('Missões e objetivos','Missions & objectives'),
 'tutorial':('Tutoriais','Tutorials'),
 'dressing':('Vestiário e diorama','Dressing room & diorama'),
 'shop':('Loja e compras','Shop & purchases'),
 'items':('Itens, locais e nomes','Items, locations & names'),
 'gallery':('Galeria e música','Gallery & music'),
 'profiles':('Perfis de personagens','Character profiles'),
 'voices':('Vozes e reações','Voices & reactions'),
 'system':('Avisos e sistema','System & notices'),
 'online':('Multiplayer e online','Multiplayer & online'),
 'technical':('Marcadores e reservados','Markers & reserved'),
 'other':('Outros / revisar','Other / review'),
}
EN_SHA_VARIANTS=frozenset() # Strict identity; no Peach Ball variants.
def label(key,english=False):return LABELS.get(key,('Todos os textos','All records'))[int(english)]
def classify(kind,digest,row):
    t=row.en.strip(); s=t.casefold();g=int(row.group)
    if not t or t in ('NU','ND','[ND]','-','NG') or re.fullmatch(r'[\d\s+%.,-]+',t) or 'additional text buffer' in s or '(not used)' in s:return 'technical'
    if kind=='tutorial':return 'tutorial'
    if kind=='adv':return ('story','arcade','talk','pair_battle','pair_talk','other','talk')[g] if 0<=g<7 else 'other'
    if kind!='text':return 'other'
    if 11<=g<=46:return 'voices'
    if g in (4,5):return 'missions'
    if g==6:return 'gallery'
    if g==7:return 'profiles'
    if g==8:return 'system'
    if g==9:return 'shop'
    if g==10:return 'gameplay'
    if g==2:return 'items'
    if g==3:return 'tutorial' if re.search(r'\b(?:press|button|tutorial|attack|guard|dodge|training)\b',s) else 'other'
    if g in (0,1):
        if re.search(r'\b(?:online|multiplayer|ranked|lobby|matchmaking|network|player match)\b',s):return 'online'
        if re.search(r'\b(?:dressing room|diorama|accessor(?:y|ies)|outfit|costume|changing view)\b',s):return 'dressing'
        if re.search(r'\b(?:keyboard|gamepad|controller|input|key assign|d-pad|button|press|key binding|numpad)\b',s) or re.search('[①-⑳]',t):return 'controls'
        if re.search(r'\b(?:resolution|graphics|vsync|v-sync|anti-alias|shading|shadow|display|screen mode|volume|brightness|frame rate|sound|language)\b',s):return 'options'
        if re.search(r'\b(?:save data|failed|error|cannot|loading|overwrite)\b',s):return 'system'
        if re.search(r'\b(?:mission|objective|quest)\b',s):return 'missions'
        if re.search(r'\b(?:shop|purchase|buy|sell|price)\b',s):return 'shop'
        if re.search(r'\b(?:gallery|music|soundtrack|collection|library)\b',s):return 'gallery'
        if re.search(r'\b(?:attack|damage|combo|battle|health|gauge|score|defeat)\b',s):return 'gameplay'
        return 'menu'
    return 'other'
