"""Install trusted release archives without replacing user data."""
import hashlib, json, os, re, shutil, tempfile, zipfile, urllib.request
from pathlib import Path
VERSION='0.6.14'
FILES={'telegram_credentials.py','setup_telegram.bat','app.py','updater.py','business_category.py','sector_templates.py','upgrade_ui.py','local_bridge.py','telegram_api.py','max_web.py','max_auto.py','workspace.py','win_clipboard.py','start.bat','setup_max.bat','build_exe.bat','README.txt','version.txt','update_launcher.py','publish_release.py'}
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

# Private GitHub Releases. Never forward credentials to asset storage.
REPO='prop0lis/GeoLead'
API='https://api.github.com/repos/'+REPO
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs): return None

def api_read(path,token,limit,asset=False):
 import urllib.error, urllib.parse
 if not token: raise ValueError('Укажите GEOLEAD_GITHUB_TOKEN')
 req=urllib.request.Request(API+path,headers={'Authorization':'Bearer '+token,'Accept':'application/octet-stream' if asset else 'application/vnd.github+json','User-Agent':'GeoLead','X-GitHub-Api-Version':'2022-11-28'})
 try:
  response=urllib.request.build_opener(NoRedirect()).open(req,timeout=30)
 except urllib.error.HTTPError as e:
  if asset and e.code in (301,302,303,307,308):
   url=e.headers.get('Location',''); host=urllib.parse.urlsplit(url)
   if host.scheme!='https' or host.hostname not in ('release-assets.githubusercontent.com','objects.githubusercontent.com','github-releases.githubusercontent.com'): raise ValueError('Недоверенный адрес загрузки')
   response=urllib.request.build_opener(NoRedirect()).open(url,timeout=60)
  elif e.code==404: raise ValueError('Релиз отсутствует или нет доступа к репозиторию') from None
  else: raise ValueError('GitHub HTTP '+str(e.code)) from None
 with response as r: data=r.read(limit+1)
 if len(data)>limit: raise ValueError('Файл слишком большой')
 return data

def github_check(token):
 r=json.loads(api_read('/releases/latest',token,2*1024*1024))
 v=r['tag_name'].removeprefix('v')
 if version(v)<=version(VERSION): return None
 name='GeoLead_'+v+'.zip'
 assets={a['name']:a for a in r['assets']}
 a=assets.get(name); h=assets.get(name+'.sha256')
 if not a or not h: raise ValueError('В релизе отсутствует ZIP или SHA256')
 return {'version':v,'asset':int(a['id']),'checksum':int(h['id'])}

def github_download(token,m,dest):
 digest=api_read('/releases/assets/'+str(m['checksum']),token,1024,True).decode('ascii').split()[0].lower()
 if not re.fullmatch(r'[0-9a-f]{64}',digest): raise ValueError('Некорректная SHA256')
 data=api_read('/releases/assets/'+str(m['asset']),token,50*1024*1024,True)
 if hashlib.sha256(data).hexdigest()!=digest: raise ValueError('Контрольная сумма не совпадает')
 import io
 with zipfile.ZipFile(io.BytesIO(data)) as z:
  prefix='GeoLead/' if 'GeoLead/app.py' in z.namelist() else ''
  if z.read(prefix+'version.txt').decode().strip()!=m['version']: raise ValueError('Версия архива не совпадает')
 tmp=dest.with_suffix('.tmp'); tmp.write_bytes(data); os.replace(tmp,dest)
