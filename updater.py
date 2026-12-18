"""Install trusted release archives without replacing user data."""
import hashlib, json, os, re, shutil, tempfile, zipfile, urllib.request
from pathlib import Path
VERSION='0.6.8'
FILES={'app.py','updater.py','business_category.py','sector_templates.py','upgrade_ui.py','local_bridge.py','telegram_api.py','max_web.py','max_auto.py','workspace.py','win_clipboard.py','start.bat','setup_max.bat','build_exe.bat','README.txt','version.txt','update_launcher.py','publish_release.py'}
def version(v):
 if not re.fullmatch(r'\d+\.\d+\.\d+',v): raise ValueError('Некорректная версия')
 return tuple(map(int,v.split('.')))
def fetch(url, limit):
 if not url.startswith('https://'): raise ValueError('Требуется HTTPS')
 with urllib.request.urlopen(url,timeout=15) as r:
  if not r.url.startswith('https://'): raise ValueError('Небезопасное перенаправление')
  data=r.read(limit+1)
 if len(data)>limit: raise ValueError('Файл слишком большой')
 return data
def download(url, dest):
 m=json.loads(fetch(url,65536)); v=m['version']
 if version(v)<=version(VERSION): return False
 data=fetch(m['url'],50*1024*1024)
 if hashlib.sha256(data).hexdigest()!=m['sha256'].lower(): raise ValueError('Контрольная сумма не совпадает')
 dest.write_bytes(data); return True
def install(root, archive):
 root=Path(root); backup=Path(tempfile.mkdtemp(prefix='geolead-backup-')); changed=[]
 try:
  with zipfile.ZipFile(archive) as z:
   names=z.namelist(); prefix='GeoLead/' if 'GeoLead/app.py' in names else ''
   v=z.read(prefix+'version.txt').decode().strip()
   if version(v)<=version((root/'version.txt').read_text().strip()): raise ValueError('Версия не новее установленной')
   if prefix+'app.py' not in names: raise ValueError('Нет app.py')
   selected=[n for n in FILES if prefix+n in names]
   if sum(z.getinfo(prefix+n).file_size for n in selected)>50*1024*1024: raise ValueError('Архив слишком большой')
   for n in selected:
    p=root/n
    if p.exists(): shutil.copy2(p,backup/n)
    changed.append(n)
    tmp=root/(n+'.update-tmp'); tmp.write_bytes(z.read(prefix+n)); os.replace(tmp,p)
 except Exception:
  for n in reversed(changed):
   if (backup/n).exists(): shutil.copy2(backup/n,root/n)
   else: (root/n).unlink(missing_ok=True)
  raise
 finally: shutil.rmtree(backup,ignore_errors=True)

# Private GitHub channel. Token is supplied by the local environment only.
REPO='prop0lis/GeoLead'
def github_read(path, token, limit):
 import base64
 if not token: raise ValueError('Укажите GEOLEAD_GITHUB_TOKEN')
 if not re.fullmatch(r'[A-Za-z0-9_./-]+',path) or '..' in path: raise ValueError('Некорректный путь')
 class NoRedirect(urllib.request.HTTPRedirectHandler):
  def redirect_request(self,*args,**kwargs): return None
 req=urllib.request.Request('https://api.github.com/repos/'+REPO+'/contents/'+path,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','User-Agent':'GeoLead'})
 with urllib.request.build_opener(NoRedirect()).open(req,timeout=15) as r: raw=r.read(limit*2+65536)
 obj=json.loads(raw); data=base64.b64decode(obj['content'])
 if len(data)>limit: raise ValueError('Файл слишком большой')
 return data

def github_check(token):
 m=json.loads(github_read('release.json',token,65536))
 return m if version(m['version'])>version(VERSION) else None

def github_download(token,m,dest):
 import base64
 data=base64.b64decode(github_read(m['path'],token,900000),validate=True)
 if hashlib.sha256(data).hexdigest()!=m['sha256']: raise ValueError('Контрольная сумма не совпадает')
 dest.write_bytes(data)
