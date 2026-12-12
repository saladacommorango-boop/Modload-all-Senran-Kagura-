import re
CTRL=re.compile(r'<[^<>\r\n]{1,180}>|\[[▽◇]\]|%(?:[0-9]+\$)?[-+#0]*(?:\d+|\*)?(?:\.\d+)?[diuoxXfFeEgGaAcspn%]')
def validate(old,new):
    issues=[]
    if [c for c in old if ord(c)<32 and c not in '\n\r\t'] != [c for c in new if ord(c)<32 and c not in '\n\r\t']:issues.append('Internal control character changed')
    if CTRL.findall(old)!=CTRL.findall(new):issues.append('Internal control or format placeholder changed')
    try:new.encode('utf8')
    except UnicodeError:issues.append('Invalid UTF-8')
    return issues
