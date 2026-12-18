import subprocess, sys
from pathlib import Path
from tkinter import Tk, messagebox
from updater import install
root=Path(__file__).resolve().parent
while True:
 code=subprocess.call([sys.executable,str(root/'app.py')],cwd=root)
 if code!=42: break
 ui=Tk();ui.withdraw()
 try:
  install(root,root/'pending_update.zip'); (root/'pending_update.zip').unlink(); messagebox.showinfo('GeoLead','Обновление установлено. Программа перезапустится.')
 except Exception as e: messagebox.showerror('GeoLead',str(e)); break
 finally: ui.destroy()
