# -*- coding: utf-8 -*-
"""Editable, data-only language alphabets for Estival Versus.

A preset is an inventory of glyphs, not a text translation, a keyboard layout,
or a promise that the game's text engine handles the script.
"""
from __future__ import annotations
import json
from pathlib import Path
import unicodedata as ud

USER_PRESETS=Path(__file__).with_name('PRESETS_USUARIO.json')
MAX_CHARACTERS=500

# The alphabet inventories focus on characters beyond basic ASCII.  Basic ASCII
# is already in English fonts; including it is helpful only for a full audit.
_PRESETS = [
 ('Português (Brasil)', 'Latim', 'áàâãéêíóôõúüçÁÀÂÃÉÊÍÓÔÕÚÜÇ'),
 ('Português (Portugal)', 'Latim', 'áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ'),
 ('Espanhol', 'Latim', 'áéíóúüñÁÉÍÓÚÜÑ¡¿'),
 ('Francês', 'Latim', 'àâæçéèêëîïôœùûüÿÀÂÆÇÉÈÊËÎÏÔŒÙÛÜŸ'),
 ('Alemão', 'Latim', 'äöüßẞÄÖÜ'),
 ('Italiano', 'Latim', 'àèéìíîòóùúÀÈÉÌÍÎÒÓÙÚ'),
 ('Holandês', 'Latim', 'áéèëïíóöúüÁÉÈËÏÍÓÖÚÜĳĲ'),
 ('Polonês', 'Latim', 'ąćęłńóśźżĄĆĘŁŃÓŚŹŻ'),
 ('Tcheco', 'Latim', 'áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ'),
 ('Eslovaco', 'Latim', 'áäčďéíĺľňóôŕšťúýžÁÄČĎÉÍĹĽŇÓÔŔŠŤÚÝŽ'),
 ('Romeno', 'Latim', 'ăâîșțĂÂÎȘȚşţŞŢ'),
 ('Húngaro', 'Latim', 'áéíóöőúüűÁÉÍÓÖŐÚÜŰ'),
 ('Turco', 'Latim', 'çğıöşüÇĞİÖŞÜ'),
 ('Sueco', 'Latim', 'åäöÅÄÖ'),
 ('Norueguês', 'Latim', 'æøåÆØÅ'),
 ('Dinamarquês', 'Latim', 'æøåÆØÅ'),
 ('Finlandês', 'Latim', 'äöåÄÖÅ'),
 ('Islandês', 'Latim', 'áðéíóúýþæöÁÐÉÍÓÚÝÞÆÖ'),
 ('Catalão', 'Latim', 'àçéèíïóòúüÀÇÉÈÍÏÓÒÚÜŀĿ·'),
 ('Croata', 'Latim', 'čćđšžČĆĐŠŽ'),
 ('Esloveno', 'Latim', 'čšžČŠŽ'),
 ('Letão', 'Latim', 'āčēģīķļņšūžĀČĒĢĪĶĻŅŠŪŽ'),
 ('Lituano', 'Latim', 'ąčęėįšųūžĄČĘĖĮŠŲŪŽ'),
 ('Estoniano', 'Latim', 'äöõüšžÄÖÕÜŠŽ'),
 ('Esperanto', 'Latim', 'ĉĝĥĵŝŭĈĜĤĴŜŬ'),
 ('Vietnamita [experimental]', 'Latim',
    ''.join(chr(i) for i in range(0x1EA0,0x1EFA))+'ăâđêôơưĂÂĐÊÔƠƯÀÁÈÉÌÍÒÓÙÚÝàáèéìíòóùúýÃÕãõ'),
 ('Russo [experimental]', 'Cirílico',
    ''.join(chr(i) for i in range(0x410,0x450))+'Ёё'),
 ('Ucraniano [experimental]', 'Cirílico',
    'АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯабвгґдеєжзиіїйклмнопрстуфхцчшщьюя'),
 ('Búlgaro [experimental]', 'Cirílico', 'АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЬЮЯабвгдежзийклмнопрстуфхцчшщъьюяЍѝ'),
 ('Sérvio — cirílico [experimental]', 'Cirílico', 'АБВГДЂЕЖЗИЈКЛЉМНЊОПРСТЋУФХЦЧЏШабвгдђежзијклљмнњопрстћуфхцчџш'),
 ('Sérvio — latino', 'Latim', 'ČĆĐŠŽčćđšž'),
 ('Bielorrusso [experimental]', 'Cirílico', 'АБВГДЕЁЖЗІЙКЛМНОПРСТУЎФХЦЧШЫЬЭЮЯабвгдеёжзійклмнопрстуўфхцчшыьэюя'),
 ('Macedônio [experimental]', 'Cirílico', 'АБВГДЃЕЖЗЅИЈКЛЉМНЊОПРСТЌУФХЦЧЏШабвгдѓежзѕијклљмнњопрстќуфхцчџш'),
 ('Cazaque — cirílico [experimental]', 'Cirílico', 'АӘБВГҒДЕЁЖЗИЙКҚЛМНҢОӨПРСТУҰҮФХҺЦЧШЩЪЫІЬЭЮЯаәбвгғдеёжзийкқлмнңоөпрстуұүфхһцчшщъыіьэюя'),
 ('Indonésio / Malaio', 'Latim', 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'),
 ('Inglês', 'Latim', 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'),
 ('Filipino', 'Latim', 'Ññ'),
 ('Galês', 'Latim', 'ÂÊÎÔÛŴŶâêîôûŵŷÀÈÌÒÙẀỲàèìòùẁỳÁÉÍÓÚẂÝáéíóúẃýÄËÏÖÜẄŸäëïöüẅÿ'),
 ('Irlandês', 'Latim', 'ÁÉÍÓÚáéíóú'),
 ('Azerbaijano — latino', 'Latim', 'ÇƏĞİÖŞÜçəğıöşü'),
 ('Maltês', 'Latim', 'ĊĠĦŻċġħż'),
 ('Grego [experimental]', 'Grego',
    ''.join(chr(i) for i in range(0x391,0x3AA) if ud.category(chr(i)).startswith('L'))+
    ''.join(chr(i) for i in range(0x3B1,0x3CA) if ud.category(chr(i)).startswith('L'))+
    'ΆΈΉΊΌΎΏάέήίόύώΐΰϊϋΪΫς'),
 ('Hebraico [experimental]', 'Hebraico/RTL',
    ''.join(chr(i) for i in range(0x5D0,0x5EB))+'ךםןףץ'),
 ('Árabe [experimental]', 'Árabe/RTL',
    ''.join(chr(i) for i in range(0x621,0x64B) if ud.category(chr(i)).startswith('L'))),
 ('Georgiano [experimental]', 'Georgiano',
    ''.join(chr(i) for i in range(0x10D0,0x10FF) if ud.category(chr(i)).startswith('L'))),
 ('Armênio [experimental]', 'Armênio',
    ''.join(chr(i) for i in range(0x0531,0x0557) if ud.category(chr(i)).startswith('L'))+
    ''.join(chr(i) for i in range(0x0561,0x0587) if ud.category(chr(i)).startswith('L'))),
 ('Hindi / Devanágari [amostra]', 'Devanágari/composição',
    ''.join(chr(i) for i in range(0x0905,0x093A) if ud.category(chr(i)).startswith('L'))),
 ('Tailandês [amostra]', 'Tailandês/marcas',
    ''.join(chr(i) for i in range(0x0E01,0x0E47) if ud.category(chr(i)).startswith('L'))),
 ('Japonês — hiragana [amostra]', 'Japonês/kana',
    ''.join(chr(i) for i in range(0x3041,0x3097) if ud.category(chr(i)).startswith('L'))),
 ('Japonês — katakana [amostra]', 'Japonês/kana',
    ''.join(chr(i) for i in range(0x30A1,0x30FB) if ud.category(chr(i)).startswith('L'))+'ー'),
 ('Coreano — hangul [amostra]', 'Hangul/amostra',
    '가각간갈감갑갓강개객갠갤거건걸검것게겨고곡곤골공과괜구국군굴궁그기김나내너노누니다라러로루마머모무바버보부사서소수아어오우자저조주차카타파하한글한국어'),
 ('Chinês — ideogramas [amostra]', 'Ideogramas/amostra',
    '你好世界中文简体繁體漢字日本語学习游戏開始結束設定選擇任務角色故事保存載入'),
]


def clean_chars(raw):
    """Unique, NFC encoded, non-control characters suitable for single glyphs."""
    if not isinstance(raw,str):raise ValueError('Caracteres devem ser texto Unicode.')
    chars=[];seen=set()
    for ch in ud.normalize('NFC',raw):
        if ch.isspace() or ud.category(ch).startswith('C') or ud.category(ch).startswith('M'):
            continue
        if ch not in seen:
            seen.add(ch);chars.append(ch)
    if not chars:raise ValueError('Nenhuma letra ou sinal válido no preset.')
    if len(chars)>MAX_CHARACTERS:raise ValueError('Preset excede o limite de 500 caracteres.')
    return ''.join(chars)


def builtin_presets():
    return {name:{'script':script,'chars':clean_chars(chars),'custom':False} for name,script,chars in _PRESETS}


def read_custom(path=USER_PRESETS):
    path=Path(path)
    if not path.is_file():return {}
    obj=json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(obj,dict) or obj.get('format')!='senran-burst-language-presets-v1':
        raise ValueError('Formato de presets não reconhecido.')
    entries=obj.get('presets',[])
    if not isinstance(entries,list) or len(entries)>60:raise ValueError('Arquivo com quantidade inválida de presets.')
    out={}
    for p in entries:
        if not isinstance(p,dict):raise ValueError('Preset inválido.')
        name=p.get('name','')
        if not isinstance(name,str) or not 1<=len(name.strip())<=65:raise ValueError('Nome de preset inválido.')
        script=p.get('script','Personalizado')
        if not isinstance(script,str) or len(script)>30:raise ValueError('Script inválido.')
        out[name]={'script':script,'chars':clean_chars(p.get('chars','')),'custom':True}
    return out


def all_presets(path=USER_PRESETS):
    out=builtin_presets();out.update(read_custom(path));return out


def save_custom(presets,path=USER_PRESETS):
    clean=[]
    for name,entry in presets.items():
        if not isinstance(name,str) or not 1<=len(name.strip())<=65:raise ValueError('Nome de preset inválido.')
        clean.append({'name':name.strip(),'script':str(entry.get('script','Personalizado'))[:30],
                      'chars':clean_chars(entry['chars'])})
    if len(clean)>60:raise ValueError('Limite de 60 presets pessoais.')
    path=Path(path);path.write_text(json.dumps({'format':'senran-burst-language-presets-v1',
            'presets':clean},ensure_ascii=False,indent=2),encoding='utf-8')
    return path


def missing(font,preset):
    chars=preset['chars'];return ''.join(ch for ch in chars if ch not in font.lookup)


def report(font,preset):
    absent=missing(font,preset)
    return {'total':len(preset['chars']),'present':len(preset['chars'])-len(absent),
            'missing':len(absent),'missing_chars':absent}
