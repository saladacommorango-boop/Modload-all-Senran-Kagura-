"""Test the public entry point, not just the Adapter constructor."""
import tkinter as tk
from tkinter import ttk
from unittest.mock import patch
import ADAPTADOR
import i18n

def walk(w):
    for child in w.winfo_children():
        yield child
        yield from walk(child)

def check(root):
    root.update()
    assert i18n.LANG == 'en'
    assert root.title() == 'SENRAN KAGURA | Texture Manager — Beta'
    def labels():
        return {str(w.cget('text')):w for w in walk(root) if isinstance(w,(ttk.Button,ttk.Label,ttk.LabelFrame,ttk.Checkbutton))}
    widgets=labels()
    for text in ('TEXTURE MANAGER','SOURCE — any texture','TARGET — mod contents','Extract PNG','Extract original','Build ModLoad','Export modified files','Output resolution:','Português'):
        assert text in widgets,text
    widgets['Português'].invoke();root.update()
    assert i18n.LANG=='pt' and 'GERENCIADOR DE TEXTURAS' in labels()
    labels()['English'].invoke();root.update()
    assert i18n.LANG=='en' and 'TEXTURE MANAGER' in labels()
    for geometry in ('1360x768','1024x600','800x600'):
        root.geometry(geometry);root.update()
        for w in walk(root):
            if isinstance(w,ttk.Button) and w.winfo_ismapped():
                assert w.winfo_rootx()+w.winfo_width() <= root.winfo_rootx()+root.winfo_width()+1,(geometry,w.cget('text'))
                assert w.winfo_rooty()+w.winfo_height() <= root.winfo_rooty()+root.winfo_height()+1,(geometry,w.cget('text'))
    root.destroy()

if __name__=='__main__':
    with patch.object(tk.Tk,'mainloop',check):
        ADAPTADOR.main()
    print('PASS: English public startup, Portuguese toggle, English toggle, compact layouts')
