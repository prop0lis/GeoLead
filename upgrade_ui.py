import tkinter as tk
from tkinter import ttk,messagebox
import json
from pathlib import Path

def theme(app):
 s=ttk.Style(app); s.theme_use('clam'); app.configure(bg='#151a17'); app.option_add('*Font','{Segoe UI} 10'); app.option_add('*Text.background','#202823'); app.option_add('*Text.foreground','#e6eee8'); app.option_add('*Text.insertBackground','#ffffff'); app.option_add('*Listbox.background','#202823'); app.option_add('*Listbox.foreground','#e6eee8'); app.option_add('*Toplevel.background','#151a17'); s.configure('.',background='#151a17',foreground='#e6eee8',fieldbackground='#202823'); s.configure('TButton',background='#304a32',foreground='#e6eee8',padding=5); s.map('TButton',background=[('active','#416944')]); s.configure('TEntry',fieldbackground='#202823',foreground='#e6eee8',insertcolor='white'); s.configure('TCombobox',fieldbackground='#202823',foreground='#e6eee8'); s.map('TCombobox',fieldbackground=[('readonly','#202823')],foreground=[('readonly','#e6eee8')]); s.configure('TCheckbutton',background='#151a17'); s.map('TCheckbutton',background=[('active','#26352a')]); s.configure('TLabel',background='#151a17'); s.configure('TFrame',background='#151a17')

def edit(parent,title,data,path):
 w=tk.Toplevel(parent); w.title(title); w.geometry('760x620'); box=tk.Text(w,wrap='word'); box.pack(fill='both',expand=True,padx=12,pady=12); box.insert('1.0',json.dumps(data,ensure_ascii=False,indent=2))
 def save():
  try:
   new=json.loads(box.get('1.0','end')); assert isinstance(new,dict) and set(new)==set(data)
   for k,v in data.items():
    assert isinstance(new[k],type(v))
    if isinstance(v,list): assert len(new[k])==len(v) and all(isinstance(x,str) for x in new[k])
   path.write_text(json.dumps(new,ensure_ascii=False,indent=2),encoding='utf-8'); data.update(new); w.destroy()
  except Exception: messagebox.showerror('Ошибка','Сохраните структуру JSON и изменяйте только значения.',parent=w)
 ttk.Button(w,text='Сохранить',command=save).pack(fill='x',padx=12,pady=8)

def load(path,defaults):
 try:
  d=json.loads(path.read_text(encoding='utf-8')); return {**defaults,**{k:v for k,v in d.items() if k in defaults and isinstance(v,type(defaults[k]))}}
 except Exception:return defaults.copy()

def show_image(parent,path):
 try:
  from PIL import Image,ImageTk
  im=Image.open(path); im.thumbnail((640,420)); w=tk.Toplevel(parent); w.title(path.name); photo=ImageTk.PhotoImage(im); label=ttk.Label(w,image=photo); label.image=photo; label.pack(padx=10,pady=10)
 except Exception as e:messagebox.showerror('Предпросмотр',str(e),parent=parent)
