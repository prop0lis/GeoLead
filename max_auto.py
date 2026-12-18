"""Experimental MAX Web automation using a dedicated persistent Firefox profile."""
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
import threading, queue, json, datetime, re


def open_auto(parent, root, company, recipient, items, store, refresh, load):
    store()
    pending=[(i,t,p) for i,(t,p,done) in enumerate(items) if not done]
    if not pending: return
    if any(p and not p.is_file() for _,_,p in pending):
        return messagebox.showerror('MAX','Вложение отсутствует.',parent=parent)
    w=tk.Toplevel(parent); w.title('MAX Web — экспериментальная автоматизация'); w.geometry('720x550'); w.transient(parent); w.grab_set()
    events=queue.Queue(); commands=queue.Queue(); stop=threading.Event()
    status=tk.StringVar(value='Откройте Firefox, войдите в MAX и выберите нужный чат.')
    ttk.Label(w,text=f'{company} | {recipient}',wraplength=680).pack(pady=5)
    ttk.Label(w,text='Отдельный профиль Firefox: авторизация сохраняется. Проверьте весь комплект до запуска.',wraplength=680).pack()
    preview=tk.Text(w,height=12,wrap='word'); preview.pack(fill='both',expand=True,padx=10)
    for i,t,p in pending: preview.insert('end',f'{i+1}. {p.name if p else "Текст"}\n{t}\n\n')
    preview.configure(state='disabled')
    ttk.Label(w,textvariable=status,wraplength=680).pack(fill='x',padx=10,pady=8)
    verified=tk.BooleanVar(); ttk.Checkbutton(w,text='Проверил получателя, комплект и согласие клиента',variable=verified).pack(anchor='w',padx=10)
    def worker():
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                ctx=pw.firefox.launch_persistent_context(str(root/'max_firefox_profile'),headless=False)
                try:
                    page=ctx.pages[0] if ctx.pages else ctx.new_page(); page.goto('https://web.max.ru/',wait_until='domcontentloaded')
                    events.put(('ready',None))
                    while not stop.is_set():
                        try: cmd=commands.get(timeout=.2)
                        except queue.Empty: continue
                        if cmd=='send':
                            url=page.url
                            if not re.fullmatch(r'https://web\.max\.ru/\d+/?(?:[?#].*)?',url): raise RuntimeError('Откройте конкретный диалог MAX.')
                            events.put(('verify_url',url))
                            while not stop.is_set():
                                try: answer=commands.get(timeout=.2); break
                                except queue.Empty: continue
                            else: break
                            if answer!='yes': continue
                            for i,t,p in pending:
                                if stop.is_set(): break
                                if page.url!=url: raise RuntimeError('Диалог изменился. Очередь остановлена.')
                                events.put(('progress',i))
                                # Only use a unique visible editor and explicit accessible send button.
                                editor=page.locator('[contenteditable="true"]:visible, textarea:visible')
                                if editor.count()!=1: raise RuntimeError('Не найдено однозначное поле сообщения. Ничего не отправлено на этом шаге.')
                                if editor.evaluate('(e) => e.value || e.innerText || ""').strip(): raise RuntimeError('В поле уже есть черновик. Очистите его вручную.')
                                if p:
                                    inputs=page.locator('input[type=file]')
                                    if inputs.count()!=1: raise RuntimeError('Не найден однозначный загрузчик MAX. Вложение не отправлено.')
                                    inputs.set_input_files(str(p.resolve()))
                                    page.wait_for_timeout(1200)
                                    editor=page.locator('[contenteditable="true"]:visible, textarea:visible')
                                    if editor.count()!=1: raise RuntimeError('Не удалось однозначно определить поле подписи. Проверьте вложение вручную.')
                                if t: editor.fill(t)
                                if page.url!=url or stop.is_set(): raise RuntimeError('Отправка остановлена до нажатия кнопки.')
                                send=page.get_by_role('button',name=re.compile(r'^Отправить(?: сообщение)?$',re.I))
                                if send.count()!=1 or not send.is_visible() or not send.is_enabled(): raise RuntimeError('Кнопка отправки не распознана. Подготовленный элемент оставлен в MAX.')
                                # Record intent before click; never retry an uncertain click automatically.
                                events.put(('attempt',i))
                                send.click(timeout=5000)
                                events.put(('check',i))
                                while not stop.is_set():
                                    try: answer=commands.get(timeout=.2); break
                                    except queue.Empty: continue
                                else: break
                                if answer!='yes': raise RuntimeError('Отправка не подтверждена. Проверьте чат перед повтором.')
                                events.put(('sent',i))
                            events.put(('done',None)); break
                finally: ctx.close()
        except Exception as e: events.put(('error',str(e)))
    def start():
        launch.configure(state='disabled'); threading.Thread(target=worker,daemon=True).start(); status.set('Запуск отдельного Firefox…')
    def send():
        if not verified.get(): return messagebox.showwarning('MAX','Подтвердите получателя и комплект.',parent=w)
        go.configure(state='disabled'); commands.put('send')
    launch=ttk.Button(w,text='Открыть Firefox для MAX',command=start); launch.pack(fill='x',padx=10)
    go=ttk.Button(w,text='Начать отправку комплекта',command=send,state='disabled'); go.pack(fill='x',padx=10)
    def close(): stop.set(); status.set('Остановка…'); w.destroy()
    ttk.Button(w,text='Остановить / закрыть',command=close).pack(fill='x',padx=10); w.protocol('WM_DELETE_WINDOW',close)
    def poll():
        if not w.winfo_exists(): return
        try:
            while True:
                kind,data=events.get_nowait()
                if kind=='ready': status.set('Войдите в MAX, откройте чат и подтвердите получателя.'); go.configure(state='normal')
                elif kind=='verify_url':
                    ok=messagebox.askyesno('Проверка чата',f'Подтвердите открытый диалог:\n{data}\n{company} | {recipient}',parent=w); commands.put('yes' if ok else 'no')
                    if not ok: go.configure(state='normal')
                elif kind=='progress': status.set(f'Подготовка элемента {data+1} из {len(items)}')
                elif kind=='attempt':
                    with (root/'send_history.jsonl').open('a',encoding='utf-8') as f: f.write(json.dumps({'time':datetime.datetime.now().isoformat(),'company':company,'channel':'MAX','step':data+1,'status':'attempt_unverified'},ensure_ascii=False)+'\n')
                elif kind=='check':
                    ok=messagebox.askyesno('Проверка отправки',f'Элемент {data+1}: проверьте в MAX, что текст и вложение действительно отправлены. Продолжить?',parent=w); commands.put('yes' if ok else 'no')
                elif kind=='sent':
                    items[data][2]=True; refresh(); load()
                    with (root/'send_history.jsonl').open('a',encoding='utf-8') as f: f.write(json.dumps({'time':datetime.datetime.now().isoformat(),'company':company,'channel':'MAX','step':data+1,'status':'user_confirmed'},ensure_ascii=False)+'\n')
                elif kind in ('error','done'):
                    status.set('Остановлено: '+data if kind=='error' else 'Очередь завершена.'); return
        except queue.Empty: pass
        w.after(150,poll)
    poll()
