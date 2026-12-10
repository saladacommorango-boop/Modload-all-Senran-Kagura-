"""Semantic filters for the recovered PC CATs. Native IDs never change.
Ranges in EN.cat are tied to its verified SHA-256. Unknown builds are not
classified by positional guesses. ADV/SUB use recognizable internal keys.
"""
import re
from collections import Counter

LABELS={
 'menu':('Menus e navegação','Menus & navigation'),
 'options':('Opções e gráficos','Options & graphics'),
 'controls':('Controles e teclas','Controls & keys'),
 'story':('História e eventos','Story & events'),
 'gameplay':('Gameplay e HUD','Gameplay & HUD'),
 'missions':('Missões e objetivos','Missions & objectives'),
 'tutorial':('Tutoriais','Tutorials'),
 'dressing':('Vestiário e diorama','Dressing room & diorama'),
 'shop':('Loja e compras','Shop & purchases'),
 'items':('Roupas, acessórios e itens','Outfits, accessories & items'),
 'gallery':('Galeria, música e coleção','Gallery, music & collection'),
 'voices':('Vozes e reações','Voices & reactions'),
 'system_voice':('Vozes do sistema','System voices'),
 'system':('Avisos e sistema','System & notices'),
 'credits':('Créditos','Credits'),
 'technical':('Marcadores e reservados','Markers & reserved'),
 'other':('Outros / revisar','Other / review'),
}
EN_SHA='bfbcc308430c3572844fa195018644048b3f351bdc34d380695c761fec2bb5d5'
EN_SHA_STEAM='a62f96b340dad68aa3ccb0fe992b6487d0e94549d7f1e92f7771acfab79f184b'
# Both recovered bases have identical IDs and native identities for all 6729 rows.
# Only text 0:606 differs: %Dd BONUS vs %d BONUS.
EN_SHA_VARIANTS=frozenset((EN_SHA, EN_SHA_STEAM))

def label(key,english=False):
    return LABELS.get(key,('Todos os textos','All records'))[int(english)]

def classify(kind,digest,row):
    t=row.en.strip(); b=int(row.group)
    if not t or t=='-' or re.fullmatch(r'\[Tu\d+\]',t,re.I):return 'technical'
    if kind=='adv':
        key=row.identity[1]
        if re.match(r'(?:ep\d+|at\d+)_',key,re.I):return 'story'
        if re.match(r'an\d+_',key,re.I):return 'voices'
        return 'other'
    if kind=='sub':
        key=row.identity[1]
        if re.search(r'_sys_',key,re.I):return 'system_voice'
        if re.search(r'_act_',key,re.I):return 'voices'
        return 'other'
    if kind!='en' or digest not in EN_SHA_VARIANTS:return 'other'
    i=row.identity[1]
    if (b==2 and t=='0') or (b==6 and t.casefold()=='none') or (b==0 and (12<=i<=32 or i in (498,640,641))) or (b==3 and i in (66,67)) or (b==7 and i in (14,15)):
        return 'technical'
    if b==0:
        if i in (90,91,92,93,94,95,538,539,540,541,542,653,654,655,656,657,658,659,697,698,699,700,701,702):return 'menu'
        if i in (714,715,717,718,719,720,721,722,755):return 'controls'
        if 105<=i<=353 or 395<=i<=488 or 676<=i<=678 or 694<=i<=696 or 705<=i<=726 or i in (728,732):return 'dressing'
        if 565<=i<=580 or i in (605,628):return 'shop'
        if 506<=i<=535 or 666<=i<=669 or i in (727,729,730) or 756<=i<=781 or 802<=i<=824 and i not in (815,822,824):return 'options'
        if 784<=i<=801 or 825<=i<=998 or i==824 or i in (355,663,664,665,714,715,717,718,719,720,721,722,755):return 'controls'
        if 545<=i<=556 or 679<=i<=680:return 'story'
        if 491<=i<=503 or 670<=i<=672 or i in (681,682,686,688,731,611,815):return 'gallery'
        if i in (600,601,602,603,606,607,609,634,635,636,637,638,639,644,645,646,647,648,649,650,683,684,685,687,689,690):return 'gameplay'
        if i in (597,598,604,608,610,631,782,783,822):return 'system'
        if i in (35,36,37,46,72,359,360,362,368,575):return 'menu'
        return 'other'
    if b==1:
        if i<110 or 110<=i<=1766 or 3085<=i<=3236:return 'items'
        if 1821<=i<=1916 or 3599<=i<=3623:return 'story'
        if 1973<=i<=2022 or 2211<=i<=2309 or i==2408 or 2460<=i<=2551 or 3954<=i<=3998:return 'gallery'
        if 2107<=i<=2189:return 'dressing'
        if 3292<=i<=3502:return 'gallery' # voice collection labels, not actual subtitles
        if 3515<=i<=3520:return 'items'
        if 3671<=i<=3745:return 'missions'
        if 3883<=i<=3906:return 'tutorial'
        return 'other'
    if b==2:
        if 34<=i<=132 or i in (339,441):return 'gallery'
        if 333<=i<=336:return 'system'
        return 'other'
    if b==3:
        if i==27:return 'system'
        if 35<=i<=60 or 155<=i<=179:return 'missions'
        if 70<=i<=79:return 'gameplay'
        if 83<=i<=107:return 'story'
        return 'other'
    if b==5:return 'tutorial'
    if b==6:return 'credits'
    if b==7:
        if 2<=i<=6:return 'menu'
        if 8<=i<=30:return 'gameplay'
        if 31<=i<=45:return 'items'
    return 'other'

def inventory(resources):
    return Counter(c for r in resources.values() for c in r.categories.values())
