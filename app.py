import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import json, shutil, datetime, os, re, webbrowser, threading, queue, sys
from tkinter import simpledialog
from business_category import get_category
from sector_templates import issue_text, discovery_text
from telegram_api import call as tg_call, send as tg_send
ROOT=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
try:
 from tkinterdnd2 import TkinterDnD, DND_FILES
 app=TkinterDnD.Tk(); dnd=True
except (ImportError,RuntimeError,tk.TclError):
 app=tk.Tk(); dnd=False
app.title('GeoLead Manager - 0.6.8'); app.geometry('1200x850')
from upgrade_ui import theme,edit,load,show_image
theme(app)
# Physical Windows key codes also work with Cyrillic keyboard layouts.
def clipboard_action(w, action):
 if w.winfo_class() not in ('Entry','TEntry','Text','TCombobox'): return
 if action=='all':
  if isinstance(w,tk.Text): w.tag_add('sel','1.0','end-1c')
  else: w.selection_range(0,'end')
 else: w.event_generate({'paste':'<<Paste>>','copy':'<<Copy>>','cut':'<<Cut>>'}[action])
 return 'break'
def clipboard_key(e):
 action={65:'all',67:'copy',86:'paste',88:'cut'}.get(e.keycode) if os.name=='nt' else {'a':'all','c':'copy','v':'paste','x':'cut'}.get(e.keysym.lower())
 if action: return clipboard_action(e.widget,action)
def clipboard_menu(e):
 w=e.widget; w.focus_set(); m=tk.Menu(w,tearoff=False)
 for title,action in [('Вставить','paste'),('Копировать','copy'),('Вырезать','cut'),('Выделить всё','all')]:
  m.add_command(label=title,command=lambda a=action:clipboard_action(w,a))
 try:m.tk_popup(e.x_root,e.y_root)
 finally:m.grab_release()
for cls in ('Entry','TEntry','Text','TCombobox'):
 app.bind_class(cls,'<Control-KeyPress>',clipboard_key,add='+')
 app.bind_class(cls,'<Button-3>',clipboard_menu,add='+')
class PasteDialog(simpledialog.Dialog):
 def __init__(self,parent,title,prompt,secret=False):
  self.prompt=prompt; self.secret=secret; self.result=None; super().__init__(parent,title)
 def body(self,master):
  ttk.Label(master,text=self.prompt,wraplength=440).pack(anchor='w')
  self.entry=ttk.Entry(master,width=55,show='*' if self.secret else ''); self.entry.pack(fill='x',pady=6)
  ttk.Button(master,text='Вставить из буфера',command=lambda:clipboard_action(self.entry,'paste')).pack(anchor='w')
  return self.entry
 def apply(self):self.result=self.entry.get().strip()
left=ttk.Frame(app,padding=12); left.pack(side='left',fill='both',expand=True)
right=ttk.Frame(app,padding=12); right.pack(side='right',fill='both',expand=True)
fields={}
for label in ['Ссылка','Компания','Имя клиента','Сфера','Менеджер','Оценка','Контакт']:
 ttk.Label(left,text=label).pack(anchor='w'); v=tk.StringVar(value='Данила' if label=='Менеджер' else ''); fields[label]=v; ttk.Entry(left,textvariable=v).pack(fill='x')
channel=tk.StringVar(value='Telegram'); ttk.Combobox(left,textvariable=channel,values=['Telegram','MAX'],state='readonly').pack(fill='x',pady=4)
video=tk.StringVar()
def choose_video(path):
 if not path:return
 p=Path(path)
 if not p.is_file() or p.suffix.lower() not in ('.mp4','.mov','.webm','.mkv','.avi','.m4v'):
  messagebox.showwarning('Видео','Выберите существующий видеофайл.');return
 video.set(str(p.resolve()))
ttk.Button(left,text='Выбрать видео',command=lambda:choose_video(filedialog.askopenfilename(filetypes=[('Видео','*.mp4 *.mov *.webm *.mkv *.avi *.m4v')]))).pack(anchor='w')
drop=ttk.Label(left,text='Перетащите видео сюда' if dnd else 'Перетаскивание недоступно; выберите файл',relief='groove',padding=8);drop.pack(fill='x')
if dnd:
 drop.drop_target_register(DND_FILES)
 def dropped(e):
  paths=app.tk.splitlist(e.data)
  if len(paths)==1:choose_video(paths[0])
  else:messagebox.showwarning('Видео','Перетащите один файл.')
 drop.dnd_bind('<<Drop>>',dropped)
ttk.Label(left,textvariable=video,wraplength=400).pack(anchor='w')
ttk.Button(left,text='Убрать видео',command=lambda:video.set('')).pack(anchor='w')
issues={'Низкая поисковая выдача':'По выбранному запросу карточка находится ниже конкурентов. Стоит проверить статистику Discovery и сравнить её с соседними компаниями.','Мало Discovery-переходов':'По предоставленной статистике недостаточно Discovery-переходов. Необходимо проработать привлечение целевого поискового трафика.','Пустой / полупустой профиль':'В профиле не хватает информации, которая помогает клиенту выбрать компанию.','Товары и услуги':'Блок «Товары и услуги» требует актуализации. Клиенту важно сразу видеть ассортимент и цены.','Особенности':'В блоке «Особенности» недостаточно полезной информации для выбора компании.','Фотопоток':'Фотопоток не структурирован. Фотографии формируют первое впечатление о компании, поэтому важно привести визуальное оформление в порядок.','Новости и истории':'Новости и истории требуют актуализации в доступных разделах профиля.','Ответы на отзывы':'Ответы на отзывы поступают несвоевременно или отсутствуют. Это влияет на впечатление клиентов о сервисе.','Негативные отзывы':'Негативные отзывы могут вызывать сомнения у потенциальных клиентов. Необходимо проработать замечания и обратную связь.','Мало новых отзывов':'Новых отзывов мало. Необходимо наладить регулярный сбор обратной связи от реальных клиентов.'}
issues=load(ROOT/'templates.json',issues)
prices=load(ROOT/'prices.json',{'Стартовый':['10 000','8 000'],'Стандартный':['12 000','10 000'],'Максимальный':['17 100','15 100']})
checks={}; ttk.Label(left,text='Акценты (подтвердите вручную)').pack(anchor='w')
for k in issues:
 v=tk.BooleanVar(); checks[k]=v; ttk.Checkbutton(left,text=k,variable=v).pack(anchor='w')
package=tk.StringVar(value='Стартовый'); ttk.Combobox(left,textvariable=package,values=['Без тарифа','Стартовый','Стандартный','Максимальный'],state='readonly').pack(fill='x',pady=4)
quote_first=tk.StringVar(); quote_second=tk.StringVar()
quote_bar=ttk.Frame(right);quote_bar.pack(fill='x')
for label,var in [('Цена 1-го месяца (индивидуальная)',quote_first),('Цена 2-го месяца (индивидуальная)',quote_second)]:
 box=ttk.Frame(quote_bar);box.pack(side='left',fill='x',expand=True);ttk.Label(box,text=label).pack(anchor='w');ttk.Entry(box,textvariable=var).pack(fill='x')
ttk.Label(right,text='Пустое поле = стандартная цена выбранного тарифа').pack(anchor='w')
report=tk.Text(right,height=8,wrap='word'); report.pack(fill='both'); ttk.Label(right,text='Дополнительные факты / комментарий').pack(anchor='w'); note=tk.Text(right,height=3,wrap='word'); note.pack(fill='x'); ttk.Label(right,text='Редактируемая последовательность сообщений').pack(anchor='w'); preview=tk.Text(right,wrap='word'); preview.pack(fill='both',expand=True)
def import_data(from_file=False, direct=None):
 try:
  if direct is not None:raw=json.dumps(direct)
  elif from_file:
   path=filedialog.askopenfilename(filetypes=[("Отчёт GeoLead", "*.json"),("Все файлы", "*.*")])
   if not path:return
   raw=Path(path).read_text(encoding="utf-8-sig")
  else:raw=app.clipboard_get()
  d=json.loads(raw.strip().lstrip('\ufeff'));
  if not isinstance(d,dict) or not d.get('name'): raise ValueError('В буфере нет отчёта с названием компании.')
  if any(not isinstance(d.get(k,[]),list) or any(not isinstance(i,dict) for i in d.get(k,[])) for k in ('fails','passes')): raise ValueError('Некорректные пункты отчёта')
  if direct is None and (fields['Компания'].get() or preview.get('1.0','end-1c').strip()):
   if not messagebox.askyesno('Импорт','Сохранить текущий черновик в историю и заменить его новым отчётом?'):return False
   archive_current();restore({'fields':{'Менеджер':fields['Менеджер'].get()},'channel':channel.get(),'package':package.get()})
  for k,key in [('Ссылка','url'),('Компания','name'),('Оценка','score')]:fields[k].set(str(d.get(key,'')))
  fields['Сфера'].set(get_category(d))
  report.delete('1.0','end'); report.insert('1.0',str(d.get('address',''))+'\n'+'\n'.join(str(i.get('title',''))+' - '+str(i.get('detail','')) for i in d.get('fails',[])))
  for v in checks.values():v.set(False)
  rules={'товары':'Товары и услуги','прайс':'Товары и услуги','меню':'Товары и услуги','истории':'Новости и истории','новости':'Новости и истории','особенности':'Особенности','поток отзывов':'Мало новых отзывов','ответы на отзывы':'Ответы на отзывы','негатив':'Негативные отзывы','фото компании':'Фотопоток'}
  for item in d.get('fails',[]):
   title=str(item.get('title','')).lower()
   for key,value in rules.items():
    if key in title:checks[value].set(True) if value in checks else None
  generate()
  return True
 except tk.TclError:messagebox.showerror('Импорт','Буфер обмена недоступен. Сохраните JSON в расширении и нажмите «Импорт отчёта из файла».')
 except json.JSONDecodeError as e:messagebox.showerror('Импорт',f'Источник не содержит корректный JSON (строка {e.lineno}, столбец {e.colno}). Сохраните отчёт из расширения и импортируйте файл.')
 except Exception as e:messagebox.showerror('Импорт','Ошибка обработки отчёта: '+str(e))
ttk.Button(left,text='Редактор шаблонов недостатков',command=lambda:edit(app,'Шаблоны',issues,ROOT/'templates.json')).pack(fill='x')
ttk.Button(left,text='Редактор стоимости тарифов',command=lambda:edit(app,'Тарифы (первый и второй месяц)',prices,ROOT/'prices.json')).pack(fill='x')
ttk.Button(left,text='Импорт из браузера',command=import_data).pack(fill='x')
ttk.Button(left,text="Импорт отчёта из файла",command=lambda:import_data(True)).pack(fill="x")
from local_bridge import start as start_bridge
bridge_status=tk.StringVar(value='Прямой импорт недоступен')
try:
 bridge_code,bridge_inbox,bridge_server=start_bridge()
 bridge_status.set('Firefox: ожидание отчёта')
 def show_code():
  app.clipboard_clear(); app.clipboard_append(bridge_code)
  messagebox.showinfo('Подключение Firefox','Код скопирован. Вставьте его в GeoLead Bridge:\n'+bridge_code)
 ttk.Button(left,text='Код подключения Firefox',command=show_code).pack(fill='x')
 pending_reports=[]
 def draft_busy():
  return bool(fields['Компания'].get() or fields['Ссылка'].get() or preview.get('1.0','end-1c').strip() or note.get('1.0','end-1c').strip() or video.get() or fields['Имя клиента'].get() or fields['Контакт'].get() or fields['Сфера'].get() or any(isinstance(w,tk.Toplevel) for w in app.winfo_children()))
 def apply_report(d):
  if import_data(direct=d):
   bridge_status.set('Firefox: импортирован '+d['name'])
 def load_pending():
  if not pending_reports:return
  d=pending_reports[0]
  if not messagebox.askyesno('Новая карточка','Заменить текущий черновик карточкой «'+d['name']+'»?'):return
  if any(isinstance(w,tk.Toplevel) for w in app.winfo_children()):
   messagebox.showinfo('Импорт','Сначала закройте окно очереди или редактора.');return
  archive_current()
  for k in ('Имя клиента','Контакт','Сфера'):fields[k].set('')
  video.set('');quote_first.set('');quote_second.set('');note.delete('1.0','end');preview.delete('1.0','end');assets.clear()
  pending_reports.pop(0);apply_report(d)
  if pending_reports:bridge_status.set(f'Firefox: ожидают {len(pending_reports)} отч.')
 ttk.Button(left,text='Загрузить отложенный отчёт',command=load_pending).pack(fill='x')
 def poll_bridge():
  try:
   d=bridge_inbox.get_nowait()
   if draft_busy() or pending_reports:
    pending_reports.append(d);bridge_status.set(f'Firefox: ожидают {len(pending_reports)} отч. (черновик сохранён)')
   else:apply_report(d)
  except queue.Empty:pass
  finally:app.after(500,poll_bridge)
 app.after(500,poll_bridge)
except OSError as e:bridge_status.set('Прямой импорт: порт занят или недоступен')
ttk.Label(left,textvariable=bridge_status,wraplength=300).pack(anchor='w')
assets=[]
generated_inputs=[None]
def generation_inputs():
 return ([fields[k].get() for k in ('Компания','Имя клиента','Менеджер','Сфера')],package.get(),quote_first.get(),quote_second.get(),video.get(),[v.get() for v in checks.values()],note.get('1.0','end-1c'))
def generate():
 global assets
 f={k:v.get().strip() for k,v in fields.items()}; name=f['Имя клиента']; manager=f['Менеджер']; selected=[k for k,v in checks.items() if v.get()]; assets=[]
 blocks=[f'{name+", " if name else ""}добрейшего Вам дня! Это {manager}. Направляю информацию по Яндекс Картам.']
 if video.get(): blocks.append('[ВИДЕО]'); assets.append(('video',Path(video.get())))
 blocks.append('По карточке '+(f['Компания'] or 'Вашей компании')+':\n'+'\n\n'.join(f'{i}) {k} - {issue_text(k, issues[k], f["Сфера"])}' for i,k in enumerate(selected,1))+'\n'+note.get('1.0','end').strip())
 if any(k in selected for k in ['Низкая поисковая выдача','Мало Discovery-переходов']):
  for file,txt in [('discovery.jpg','Коротко о Discovery: это переходы в профиль из поиска по товарам, услугам и категориям, а не по названию компании.'),('advertising.jpg','Как работает реклама от Яндекса и почему мы будем более оптимальным и эффективным вариантом?\n\nПриоритетное размещение помогает повысить видимость компании в поиске и привлечь трафик в профиль.\n\nНа позиции влияют конкуренция, рекламный бюджет, расположение и наполнение карточки. Discovery-переходы помогают оценить интерес пользователей, которые находят компанию по товарам, услугам и категориям.\n\nМы со своей стороны работаем над привлечением целевого трафика и улучшением профиля в Яндекс Картах и Яндекс Бизнесе.\n\nP.S.: На скриншоте объяснение от Яндекса, почему может падать позиция при рекламе. Конкуренты могут получать больше Discovery-трафика.'),('statistics.jpg','Прикрепляю инструкцию, как посмотреть статистику Discovery в Яндекс Бизнесе.')]:
   if file == 'discovery.jpg': txt = discovery_text(txt, f['Сфера'])
   blocks.append('[МАТЕРИАЛ: '+file+']\n'+txt); assets.append((file,ROOT/'materials'/file))
 p=package.get()
 if p in prices:
  a,b=prices[p]; a=quote_first.get().strip() or a; b=quote_second.get().strip() or b; platforms='Яндекс Карты' if p=='Стартовый' else 'Яндекс Карты и 2ГИС'
  extra='\n3) Сбор реальных отзывов на Яндекс Картах и 2ГИС' if p=='Максимальный' else ''
  if not (quote_first.get().strip() or quote_second.get().strip()):
   blocks.append('[МАТЕРИАЛ: tariffs.jpg]'); assets.append(('tariffs.jpg',ROOT/'materials'/'tariffs.jpg'))
  blocks.append(f'Если по объёму и цене то:\n1) Модуль управления профилем {platforms}\n2) Дискавери переходы (500шт){extra}\n\n{p} пакет: {a} р. за первый месяц, {b} р. за второй месяц.\n\nСроки реализации: в течение 1-го месяца под ключ приведем профиль в порядок. Все делаем самостоятельно - фото, галочка, товары услуги и т.д. + еще будем обжаловать негатив при наличии оснований, пока Вы будете оставаться с нами!\nВы нам нужны для согласования в формате "нравится, не нравится", выделяем маркетолога и дизайнера на данное направление. Благодаря реальным отзывам прибавим естественную динамику, проработаем маржинальные позиции.\n\nТак же скажу, это не реклама: после завершения работы оформленный профиль и опубликованные материалы остаются в карточке, если соответствуют правилам площадки. Позиции могут меняться.')
 blocks.append(f'{name+", " if name else ""}если появятся дополнительные вопросы по продукту или нашей работе - обращайтесь, со всем подскажу!')
 preview.delete('1.0','end'); preview.insert('1.0','\n\n---\n\n'.join(blocks)); generated_inputs[0]=generation_inputs()
def copy():
 app.clipboard_clear(); app.clipboard_append(preview.get('1.0','end').strip()); app.update()
def save():
 dest=filedialog.askdirectory();
 if not dest:return
 folder=Path(dest)/('GeoLead_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')); folder.mkdir(exist_ok=True)
 (folder/'messages.txt').write_text(preview.get('1.0','end'),encoding='utf-8-sig'); (folder/'client.json').write_text(json.dumps({**{k:v.get() for k,v in fields.items()},'channel':channel.get()},ensure_ascii=False,indent=2),encoding='utf-8')
 for name,path in current_assets():
  if path.is_file():shutil.copy2(path,folder/(('video'+path.suffix) if name=='video' else name))
 messagebox.showinfo('Готово',str(folder))
for label,fn in [('Сформировать',generate),('Копировать текст',copy),('Сохранить комплект',save)]:ttk.Button(right,text=label,command=fn).pack(fill='x',pady=2)
def queue_window():
 if generated_inputs[0]!=generation_inputs():
  if not messagebox.askyesno('Проверка КП','Данные изменились или черновик восстановлен. Пересобрать КП? Ручные правки текста будут заменены. Если нет, проверьте текущий текст самостоятельно.'): 
   if not messagebox.askyesno('Проверка КП','Подтверждаете текущий текст, тариф и вложения без пересборки?'):return
  else:generate()
 raw=preview.get('1.0','end').strip()
 if not raw: return messagebox.showwarning('Очередь','Сначала сформируйте сообщения.')
 items=[]
 for block in re.split(r'\n\s*---\s*\n',raw):
  block=block.strip(); path=None
  if block.startswith('[ВИДЕО]'):
   path=Path(video.get()) if video.get() else None; block=block[len('[ВИДЕО]'):].strip()
   if not path or not path.is_file(): return messagebox.showerror('Видео','Выберите существующий видеофайл.')
  elif block.startswith('[МАТЕРИАЛ:'):
   m=re.match(r'\[МАТЕРИАЛ:\s*([\w.]+)\]',block)
   if not m: return messagebox.showerror('Материал','Не удалось распознать вложение.')
   path=ROOT/'materials'/m.group(1); block=block[m.end():].strip()
   if not path.is_file(): return messagebox.showerror('Материал',str(path))
  if block or path: items.append([block,path,False])
 if not items:return
 if not messagebox.askyesno('Подтверждение','Клиент согласился получить материалы? Проверьте получателя и содержание.'):return
 win=tk.Toplevel(app); win.title('Очередь - '+channel.get()); win.geometry('850x650')
 recipient=fields['Контакт'].get(); target=channel.get(); company=fields['Компания'].get()
 ttk.Label(win,text=f'{target} | {company} | {recipient}').pack(anchor='w',padx=10)
 def open_chat():
  if target=='Telegram':
   value=recipient.strip()
   if value.startswith('@') and re.fullmatch(r'@[A-Za-z0-9_]+',value): webbrowser.open('https://t.me/'+value[1:])
   elif re.fullmatch(r'\+?[0-9 ()-]+',value): webbrowser.open('tg://resolve?phone='+re.sub(r'\D','',value))
   else: webbrowser.open('tg://')
  else: webbrowser.open('https://web.max.ru/')
 ttk.Button(win,text='Открыть мессенджер (проверьте чат)',command=open_chat).pack(fill='x',padx=10)
 listing=tk.Listbox(win,height=10,exportselection=False); listing.pack(fill='x',padx=10,pady=8)
 editor=tk.Text(win,height=9,wrap='word'); editor.pack(fill='both',expand=True,padx=10)
 attachment=tk.StringVar(); ttk.Label(win,textvariable=attachment,wraplength=800).pack(anchor='w',padx=10)
 idx=[0]; api_ids={}
 def refresh():
  listing.delete(0,'end')
  for i,(t,p,done) in enumerate(items):listing.insert('end',f'{i+1}. '+(('Telegram подтвердил #'+str(api_ids[id(items[i])])+' | ') if id(items[i]) in api_ids else 'Отправлено (вручную) | ' if done else 'Ожидает | ')+(p.name+' | ' if p else '')+t.replace('\n',' ')[:65])
  listing.selection_set(idx[0]); listing.see(idx[0])
 def load():
  editor.delete('1.0','end'); editor.insert('1.0',items[idx[0]][0]); p=items[idx[0]][1]; attachment.set('Вложение: '+str(p) if p else 'Без вложения')
 def store():items[idx[0]][0]=editor.get('1.0','end-1c')
 def select(event=None):
  sel=listing.curselection()
  if sel and sel[0]!=idx[0]:store(); idx[0]=sel[0]; load()
 listing.bind('<<ListboxSelect>>',select)
 def clip(value):win.clipboard_clear(); win.clipboard_append(value); win.update()
 def copy_current():store(); clip(items[idx[0]][0])
 def open_file():
  p=items[idx[0]][1]
  if p: os.startfile(str(p.parent)) if os.name=='nt' else webbrowser.open(p.parent.as_uri())
 def copy_path():
  p=items[idx[0]][1]
  if p:clip(str(p))
 def copy_attachment():
  p=items[idx[0]][1]
  if not p or not p.is_file():return messagebox.showwarning('Вложение','Нет доступного файла.',parent=win)
  if os.name!='nt':return messagebox.showerror('Вложение','Вставка файлов поддерживается в Windows.',parent=win)
  try:
   from win_clipboard import copy_file
   copy_file(p,win.winfo_id())
   attachment.set('Файл скопирован. Перейдите в чат и нажмите Ctrl+V: '+p.name)
  except Exception as e:messagebox.showerror('Буфер обмена',str(e),parent=win)
 def mark():
  store()
  if items[idx[0]][2]:return
  if not messagebox.askyesno('Подтверждение','Вы действительно отправили этот элемент и его вложение (если есть) нужному клиенту?',parent=win):return
  items[idx[0]][2]=True
  with (ROOT/'send_history.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps({'time':datetime.datetime.now().isoformat(),'company':company,'channel':target,'step':idx[0]+1,'status':'user_confirmed'},ensure_ascii=False)+'\n')
  pending=[i for i,x in enumerate(items) if not x[2]]
  if pending:idx[0]=pending[0]
  refresh(); load()
  if not pending:messagebox.showinfo('Готово','Все элементы отмечены отправленными.',parent=win)
 def remove():
  if len(items)<=1 or items[idx[0]][2]:return
  items.pop(idx[0]); idx[0]=min(idx[0],len(items)-1); refresh(); load()
 def move(delta):
  store(); i=idx[0]; j=i+delta
  if 0<=j<len(items) and not items[i][2] and not items[j][2]:items[i],items[j]=items[j],items[i];idx[0]=j;refresh();load()
 ttk.Button(win,text='Предпросмотр фотографии',command=lambda:show_image(win,items[idx[0]][1]) if items[idx[0]][1] and items[idx[0]][1].suffix.lower() in ('.jpg','.png','.webp','.jpeg') else messagebox.showinfo('Предпросмотр','Выберите фотографию.',parent=win)).pack(fill='x',padx=10)
 for text,fn in [('Копировать текущий текст',copy_current),('Копировать фото / видео для вставки в чат',copy_attachment),('Открыть папку вложения',open_file),('Копировать путь вложения',copy_path),('Подтвердить отправку и перейти дальше',mark),('Выше',lambda:move(-1)),('Ниже',lambda:move(1)),('Удалить элемент',remove)]:ttk.Button(win,text=text,command=fn).pack(fill='x',padx=10)
 if target=='MAX':
  from max_web import MaxAssistant
  helper=MaxAssistant(win,recipient,company,items,idx,store,mark,clip,copy_attachment,open_chat)
  ttk.Button(win,text='MAX Web - помощник отправки',command=helper.open).pack(fill='x',padx=10)
  from max_auto import open_auto
  ttk.Button(win,text='MAX Web - экспериментальная автоотправка',command=lambda:open_auto(win,ROOT,company,recipient,items,store,refresh,load)).pack(fill='x',padx=10)
 if target=='Telegram':
  def bot_send():
   store()
   pending=[(i,t,p) for i,(t,p,done) in enumerate(items) if not done]
   if not pending:return
   if any(p and len(t.encode('utf-16-le'))//2>1024 for _,t,p in pending):
    if not messagebox.askyesno('Длинная подпись','Telegram ограничивает подписи к фото. Длинный текст будет отдельным сообщением сразу после фотографии. Продолжить?',parent=win):return
    for i,t,p in reversed(pending):
     if p and len(t.encode('utf-16-le'))//2>1024:items[i:i+1]=[['',p,False],[t,None,False]]
    pending=[(i,t,p) for i,(t,p,done) in enumerate(items) if not done];refresh();load()
   token=PasteDialog(win,'Telegram Bot','Токен от BotFather (не сохраняется):',True).result
   if not token:return
   if not re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]+',token):return messagebox.showerror('Telegram','Неверный формат токена.',parent=win)
   chat=PasteDialog(win,'Получатель','Числовой Chat ID личного диалога с ботом. Не номер телефона и не @username.').result
   if not chat:return
   if not re.fullmatch(r'[0-9]+',chat):return messagebox.showerror('Telegram','Нужен ID личного чата, не телефон.',parent=win)
   for i,t,p in pending:
    if (p and (not p.is_file() or p.stat().st_size>49*1024*1024 or len(t)>1024)) or (not p and (not t or len(t)>4096)):
     return messagebox.showerror('Проверка',f'Элемент {i+1}: проверьте файл, размер до 49 МБ и длину текста.',parent=win)
   events=queue.Queue(); stop=threading.Event()
   controls=[w for w in win.winfo_children() if isinstance(w,(ttk.Button,tk.Listbox,tk.Text))]
   for w in controls:w.configure(state='disabled')
   status=tk.StringVar(value='Проверка получателя…'); ttk.Label(win,textvariable=status).pack(fill='x')
   stopbtn=ttk.Button(win,text='Остановить после текущего запроса',command=stop.set);stopbtn.pack(fill='x')
   win.protocol('WM_DELETE_WINDOW',stop.set)
   def verify():
    try:events.put(('verified',tg_call(token,'getChat',{'chat_id':chat})))
    except Exception as e:events.put(('error',str(e)))
   def worker():
    try:
     for i,t,p in pending:
      if stop.is_set():break
      events.put(('progress',i))
      result=tg_send(token,chat,t,p)
      if str(result.get('chat',{}).get('id'))!=chat or not result.get('message_id'):raise RuntimeError('Ответ не подтверждает получателя или сообщение.')
      events.put(('sent',(i,result['message_id'])))
     events.put(('done',None))
    except Exception as e:events.put(('error',str(e)))
   def finish():
    for w in controls:w.configure(state='normal')
    stopbtn.destroy();win.protocol('WM_DELETE_WINDOW',win.destroy);refresh();load()
   def poll():
    try:
     while True:
      kind,data=events.get_nowait()
      if kind=='verified':
       if data.get('type')!='private' or str(data.get('id'))!=chat or stop.is_set():finish();return
       name=' '.join(str(data.get(k,'')) for k in ('first_name','last_name','username'))
       if not messagebox.askyesno('Проверка получателя',f'{name} | ID {chat}\nОтправить {len(pending)} элементов от имени бота? Клиент согласился получить материалы?',parent=win):finish();return
       threading.Thread(target=worker,daemon=True).start()
      elif kind=='progress':status.set(f'Отправка элемента {data+1}…')
      elif kind=='sent':
       i,mid=data;items[i][2]=True;api_ids[id(items[i])]=mid
       with (ROOT/'send_history.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps({'time':datetime.datetime.now().isoformat(),'company':company,'chat_id':chat,'step':i+1,'message_id':mid,'status':'telegram_confirmed'},ensure_ascii=False)+'\n')
       listing.configure(state='normal');refresh();listing.configure(state='disabled')
      elif kind in ('done','error'):
       status.set('Остановлено: '+data if kind=='error' else 'Очередь завершена или остановлена пользователем.')
       finish()
       if kind=='error':messagebox.showerror('Отправка остановлена',data,parent=win)
       return
    except queue.Empty:pass
    win.after(150,poll)
   threading.Thread(target=verify,daemon=True).start();poll()
  ttk.Button(win,text='Отправить комплект через Telegram-бота',command=bot_send).pack(fill='x',padx=10)
 refresh();load()
ttk.Button(right,text='Открыть очередь отправки',command=queue_window).pack(fill='x',pady=2)
from workspace import Workspace
ws=Workspace(ROOT)
def snapshot():
 return {'fields':{k:v.get() for k,v in fields.items()},'channel':channel.get(),'package':package.get(),'quote_first':quote_first.get(),'quote_second':quote_second.get(),'video':video.get(),'checks':{k:v.get() for k,v in checks.items()},'report':report.get('1.0','end-1c'),'note':note.get('1.0','end-1c'),'preview':preview.get('1.0','end-1c')}
def current_assets():
 result=[]
 for name in re.findall(r'\[МАТЕРИАЛ:\s*([\w.]+)\]',preview.get('1.0','end')):
  result.append((name,ROOT/'materials'/name))
 if '[ВИДЕО]' in preview.get('1.0','end') and video.get():result.append(('video',Path(video.get())))
 return result
def restore(d):
 for k,v in fields.items():v.set(d.get('fields',{}).get(k,'' if k!='Менеджер' else 'Данила'))
 for k,v in checks.items():v.set(bool(d.get('checks',{}).get(k,False)))
 for key,w in [('report',report),('note',note),('preview',preview)]:w.delete('1.0','end');w.insert('1.0',d.get(key,''))
 channel.set(d.get('channel','Telegram'));package.set(d.get('package','Стартовый'));video.set(d.get('video',''))
 quote_first.set(d.get('quote_first',''));quote_second.set(d.get('quote_second',''));generated_inputs[0]=None
 assets.clear();assets.extend(current_assets())
def archive_current():
 d=snapshot()
 if d['fields']['Компания'] or d['fields']['Ссылка'] or d['preview']:ws.archive(d)
def new_client():
 try:archive_current()
 except OSError as e:return messagebox.showerror('История',str(e))
 restore({'fields':{'Менеджер':fields['Менеджер'].get()},'channel':channel.get(),'package':package.get()});persist()
def history_window():
 win=tk.Toplevel(app);win.title('История клиентов');win.geometry('850x500')
 rows=ws.history();query=tk.StringVar();ttk.Entry(win,textvariable=query).pack(fill='x',padx=8,pady=8)
 listing=tk.Listbox(win);listing.pack(fill='both',expand=True,padx=8);shown=[]
 def refresh(*args):
  shown.clear();listing.delete(0,'end')
  for r in rows:
   f=r['draft'].get('fields',{});label=r['time']+' | '+f.get('Компания','')+' | '+f.get('Имя клиента','')+' | '+f.get('Контакт','')
   if query.get().casefold() in label.casefold():shown.append(r);listing.insert('end',label)
 def open_selected():
  sel=listing.curselection()
  if not sel:return
  if not messagebox.askyesno('История','Сохранить текущего клиента в историю и открыть выбранного?',parent=win):return
  try:archive_current();restore(shown[sel[0]]['draft']);persist();win.destroy()
  except OSError as e:messagebox.showerror('История',str(e),parent=win)
 query.trace_add('write',refresh);refresh();ttk.Button(win,text='Открыть черновик',command=open_selected).pack(fill='x')
status_save=tk.StringVar(value='Автосохранение включено');last_saved=[None]
def persist():
 d=snapshot()
 if d==last_saved[0]:return
 try:
  ws.save(d,{'manager':fields['Менеджер'].get(),'channel':channel.get(),'package':package.get()});last_saved[0]=d;status_save.set('Черновик сохранён локально')
 except OSError as e:status_save.set('Ошибка сохранения: '+str(e))
def autosave():persist();app.after(2000,autosave)
def close_app():
 persist()
 if snapshot()!=last_saved[0] and not messagebox.askyesno('Выход','Черновик не сохранён. Закрыть программу?'):return
 app.destroy()
bar=ttk.Frame(right);bar.pack(fill='x')
for label,fn in [('Новый клиент',new_client),('История клиентов',history_window),('Сохранить в историю',lambda:(archive_current(),messagebox.showinfo('История','Запись сохранена.')))]:ttk.Button(bar,text=label,command=fn).pack(side='left',expand=True,fill='x')
ttk.Label(right,textvariable=status_save).pack(anchor='w')
settings=ws.settings();draft=ws.draft()
if draft:restore(draft)
else:
 fields['Менеджер'].set(settings.get('manager','Данила'));channel.set(settings.get('channel','Telegram'));package.set(settings.get('package','Стартовый'))
app.protocol('WM_DELETE_WINDOW',close_app);app.after(2000,autosave)
def update_window():
 if getattr(sys,'frozen',False):
  messagebox.showinfo('Обновление','Для EXE пока требуется отдельная сборка.');return
 from updater import download
 win=tk.Toplevel(app);win.title('Обновление GeoLead');win.geometry('560x240')
 config=ROOT/'update_source.txt'
 url=tk.StringVar(value=config.read_text().strip() if config.exists() else '')
 ttk.Label(win,text='HTTPS-адрес файла release.json (доверенный источник)').pack(anchor='w')
 ttk.Entry(win,textvariable=url).pack(fill='x')
 def stage(path):
  if not messagebox.askyesno('Обновление','Сохранить черновик, закрыть программу и установить обновление?',parent=win):return
  persist()
  if snapshot()!=last_saved[0]:messagebox.showerror('Обновление','Не удалось сохранить черновик.');return
  if Path(path)!=ROOT/'pending_update.zip':shutil.copyfile(path,ROOT/'pending_update.zip')
  app.destroy();sys.exit(42)
 def local():
  path=filedialog.askopenfilename(parent=win,filetypes=[('GeoLead ZIP','*.zip')])
  if path:stage(path)
 def online():
  try:
   config.write_text(url.get().strip(),encoding='utf-8')
   if download(url.get().strip(),ROOT/'pending_update.zip'):stage(ROOT/'pending_update.zip')
   else:messagebox.showinfo('Обновление','Установлена актуальная версия.',parent=win)
  except Exception as e:messagebox.showerror('Обновление',str(e),parent=win)
 ttk.Button(win,text='Проверить и скачать обновление',command=online).pack(fill='x')
 ttk.Button(win,text='Установить скачанный ZIP',command=local).pack(fill='x')
 ttk.Label(win,text='Устанавливайте только доверенные архивы.').pack(anchor='w')
ttk.Button(bar,text='Обновления',command=update_window).pack(side='left')
# Check private channel asynchronously; installation always requires confirmation.
from updater import github_check, github_download
update_results=queue.Queue()
def private_check(manual=False):
 token=os.environ.get('GEOLEAD_GITHUB_TOKEN','')
 if not token:
  if manual: messagebox.showinfo('Обновление','Настройте переменную GEOLEAD_GITHUB_TOKEN (см. README).')
  return
 def worker():
  try: update_results.put(('check',github_check(token),manual))
  except Exception: update_results.put(('error',None,manual))
 threading.Thread(target=worker,daemon=True).start()
def private_poll():
 try:
  while True:
   kind,m,manual=update_results.get_nowait()
   if kind=='error':
    if manual: messagebox.showerror('Обновление','Не удалось получить обновление из закрытого репозитория.')
   elif kind=='check':
    if m and messagebox.askyesno('GeoLead','Доступна версия '+m['version']+'. Скачать?'):
     def worker(manifest=m):
      try:
       github_download(os.environ['GEOLEAD_GITHUB_TOKEN'],manifest,ROOT/'pending_update.zip');update_results.put(('ready',None,True))
      except Exception: update_results.put(('error',None,True))
     threading.Thread(target=worker,daemon=True).start()
    elif not m and manual: messagebox.showinfo('GeoLead','Установлена актуальная версия.')
   elif kind=='ready' and messagebox.askyesno('GeoLead','Сохранить черновик и установить обновление?'):
    persist()
    if snapshot()!=last_saved[0]: messagebox.showerror('GeoLead','Не удалось сохранить черновик.')
    else: app.destroy();sys.exit(42)
 except queue.Empty: pass
 app.after(500,private_poll)
if not getattr(sys,'frozen',False):
 ttk.Button(bar,text='GitHub: проверить',command=lambda:private_check(True)).pack(side='left')
 app.after(1500,private_check);app.after(500,private_poll)
app.mainloop()
