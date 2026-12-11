"""Locale-aware structural discovery. No release hash is required for reading."""
import re, struct
from pathlib import Path
from reflexions_core import require
EN={'en','e','english','enus','eng','enuk','enbr','engb'}
JP={'jp','j','ja','japanese','jajp'}
OTHER={'zh','ch','kr','ko','cn','tw','zhcn','zhtw','korean','chinese','fr','fre','french','de','ger','german','es','spa','spanish','it','italian','ru','russian','pt','ptbr','ptpt','pl','polish','th','thai'}
def locale(p,base):
    # Use locale components only, never substrings of filenames.
    parts=[re.sub(r'[-_]','',x.casefold()) for x in p.relative_to(base).parts[:-1]]
    for part in reversed(parts):
        if part in EN:return 'en'
        if part in JP:return 'jp'
        if part in OTHER:return 'other'
    return None

def ranked_candidates(paths,base):
    return [[p for p in paths if locale(p,base)==lang] for lang in ('en',None)]

def discover(paths,base,parse,label):
    failures=[]
    for tier in ranked_candidates(paths,base):
        valid=[]
        for p in tier:
            try:valid.append((p,parse(p)))
            except (ValueError,OSError,AssertionError,IndexError,UnicodeError,OverflowError,KeyError,TypeError,RuntimeError, struct.error) as e:failures.append(f'{p.relative_to(base)}: {e}')
        if valid:
            require(len(valid)==1,'Ambiguous '+label+': '+', '.join(str(p.relative_to(base)) for p,_ in valid))
            return valid[0]
    require(False,'Missing or incompatible '+label+(' / '+'; '.join(failures) if failures else ''))
