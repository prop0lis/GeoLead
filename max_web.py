"""User-controlled MAX Web handoff; no browser automation or delivery claims."""
import tkinter as tk
from tkinter import ttk, messagebox

class MaxAssistant:
    def __init__(self,parent,recipient,company,items,idx,store,mark,clip,copy_attachment,open_chat):
        self.parent=parent; self.recipient=recipient; self.company=company
        self.items=items; self.idx=idx; self.store=store; self.mark=mark
        self.clip=clip; self.copy_attachment=copy_attachment; self.open_chat=open_chat
        self.window=None
    def open(self):
        if self.window and self.window.winfo_exists(): self.window.lift(); return
        self.store()
        w=self.window=tk.Toplevel(self.parent); w.title('MAX Web - подготовка отправки'); w.geometry('540x470')
        w.transient(self.parent); w.grab_set()
        ttk.Label(w,text=f'{self.company} | {self.recipient}',wraplength=510).pack(padx=12,pady=8)
        ttk.Button(w,text='1. Открыть MAX Web',command=self.open_chat).pack(fill='x',padx=12)
        ttk.Button(w,text='Скопировать контакт для поиска',command=lambda:self.clip(self.recipient)).pack(fill='x',padx=12)
        verified=tk.BooleanVar(value=False)
        ttk.Checkbutton(w,text='Проверил чат и согласие клиента на получение материалов',variable=verified).pack(anchor='w',padx=12,pady=8)
        status=tk.StringVar(); ttk.Label(w,textvariable=status,wraplength=510).pack(fill='x',padx=12)
        def current(): return self.items[self.idx[0]]
        def update():
            t,p,done=current(); status.set(f'Элемент {self.idx[0]+1} из {len(self.items)} | '+('Подтверждён вручную' if done else 'Ожидает')+'\n'+(p.name if p else 'Без вложения')+'\n'+t[:180])
        def guard():
            if not verified.get(): messagebox.showwarning('MAX','Сначала проверьте получателя в браузере.',parent=w); return False
            if current()[2]: messagebox.showinfo('MAX','Элемент уже отмечен отправленным.',parent=w); return False
            return True
        def text():
            if guard(): self.clip(current()[0]); hint.set('Текст в буфере. Вставьте в нужный чат или подпись к вложению.')
        def file():
            if guard():
                if not current()[1]: hint.set('У этого сообщения нет вложения.'); return
                self.copy_attachment(); hint.set('Попробуйте Ctrl+V в MAX. Если файл не принят, используйте кнопку вложения MAX и путь к файлу.')
        def path():
            if guard() and current()[1]: self.clip(str(current()[1])); hint.set('Путь скопирован. Вставьте его в диалог выбора файла MAX.')
        def confirm():
            if not guard(): return
            self.mark(); update(); hint.set('Статус изменяется только после вашего подтверждения. MAX не проверяется автоматически.')
        for label,fn in [('2. Копировать фото / видео',file),('Копировать путь для диалога вложения',path),('3. Копировать текст / подпись',text),('4. Подтвердить фактическую отправку',confirm)]:
            ttk.Button(w,text=label,command=fn).pack(fill='x',padx=12,pady=3)
        hint=tk.StringVar(value='Отправляйте вручную в MAX. Сначала вложение, затем текст. Не копируйте следующий элемент до отправки текущего.')
        ttk.Label(w,textvariable=hint,wraplength=510).pack(fill='x',padx=12,pady=8)
        ttk.Button(w,text='Остановить / закрыть помощник',command=w.destroy).pack(fill='x',padx=12)
        update()
