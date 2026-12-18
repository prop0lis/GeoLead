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

# Image-backed ttk elements retain native keyboard navigation and commands.
_base_theme=theme
def theme(app):
 _base_theme(app)
 from PIL import Image, ImageDraw, ImageTk
 s=ttk.Style(app); images=[]
 def rounded(color,outline=None):
  im=Image.new('RGBA',(36,36)); d=ImageDraw.Draw(im);d.rounded_rectangle((0,0,35,35),radius=9,fill=color,outline=outline,width=1);photo=ImageTk.PhotoImage(im,master=app);images.append(photo);return photo
 for style,colors,fg in [('TButton',('#304a32','#416944','#263b29'),'#e6eee8'),('Accent.TButton',('#8bd52b','#a1e54b','#6eae20'),'#142007')]:
  name='Geo'+style.replace('.','')+'.surface'; normal,hover,pressed=[rounded(c) for c in colors];s.element_create(name,'image',normal,('pressed',pressed),('active',hover),border=10,sticky='nsew');s.layout(style,[(name,{'sticky':'nsew','children':[('Button.padding',{'sticky':'nsew','children':[('Button.label',{'sticky':'nsew'})]})]})]);s.configure(style,padding=(10,5),foreground=fg);s.map(style,foreground=[('disabled','#89948b'),('!disabled',fg)])
 normal=rounded('#252d28','#39463d');focus=rounded('#252d28','#8bd52b');s.element_create('GeoEntry.surface','image',normal,('focus',focus),border=10,sticky='nsew');s.layout('TEntry',[('GeoEntry.surface',{'sticky':'nsew','children':[('Entry.padding',{'sticky':'nsew','children':[('Entry.textarea',{'sticky':'nsew'})]})]})]);s.configure('TEntry',padding=(8,5));s.configure('Heading.TLabel',foreground='#8bd52b',font=('Segoe UI',12,'bold'));s.configure('TNotebook',background='#151a17',borderwidth=0);s.configure('TNotebook.Tab',padding=(14,6),background='#252d28',foreground='#e6eee8');s.map('TNotebook.Tab',background=[('selected','#304a32')],foreground=[('selected','#a1e54b')]);s.configure('TCheckbutton',padding=(0,1));app._theme_images=images
