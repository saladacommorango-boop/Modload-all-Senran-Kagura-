from language_presets import builtin_presets

def presets():
    src=builtin_presets();keys=('Inglês','Português (Brasil)','Português (Portugal)','Espanhol','Francês','Alemão','Italiano','Holandês','Polonês','Tcheco','Eslovaco','Romeno','Húngaro','Turco','Sueco','Norueguês','Dinamarquês','Finlandês','Croata','Sérvio — latino','Russo [experimental]','Ucraniano [experimental]','Búlgaro [experimental]','Grego [experimental]','Vietnamita [experimental]')
    return {k:src[k] for k in keys}
