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
    t=row.en.strip();s=t.casefold();g=int(row.group)
    if not row.editable:return 'technical'
    if kind=='adv':return 'story' if g<4 else 'talk'
    if kind=='sub':return 'voices'
    if g in (4,5):return 'missions'
    if g in (6,8,9):return 'gallery'
    if g not in (0,1,2,3):return 'other'
    for key,rx in [('online',r'\b(?:online|multiplayer|ranked|lobby|matchmaking|network)\b'),('dressing',r'\b(?:dressing room|diorama|accessory|accessories|outfit|costume)\b'),('controls',r'\b(?:keyboard|gamepad|controller|input|key assign|button|press)\b'),('options',r'\b(?:resolution|graphics|vsync|v-sync|anti-alias|shadow|display|screen mode|volume|brightness|sound|language)\b'),('system',r'\b(?:save data|failed|error|cannot|loading|overwrite)\b'),('missions',r'\b(?:mission|objective|quest)\b'),('shop',r'\b(?:shop|purchase|buy|sell|price)\b'),('gallery',r'\b(?:gallery|music|soundtrack|collection|library)\b'),('gameplay',r'\b(?:attack|damage|combo|battle|health|gauge|score|defeat)\b')]:
        if re.search(rx,s):return key
    return 'menu' if g in (0,1) else 'other'
