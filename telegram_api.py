import json, urllib.request, uuid, mimetypes
from pathlib import Path

def call(token, method, fields, file=None):
    url='https://api.telegram.org/bot'+token+'/'+method
    if file:
        key,path=file; path=Path(path); boundary=uuid.uuid4().hex
        chunks=[]
        for k,v in fields.items():
            chunks.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        filename='attachment'+path.suffix
        chunks.extend([f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"; filename="{filename}"\r\nContent-Type: {mimetypes.guess_type(filename)[0] or "application/octet-stream"}\r\n\r\n'.encode(),path.read_bytes(),f'\r\n--{boundary}--\r\n'.encode()]); data=b''.join(chunks); content='multipart/form-data; boundary='+boundary
    else:
        data=json.dumps(fields).encode(); content='application/json'
    try:
        with urllib.request.urlopen(urllib.request.Request(url,data=data,headers={'Content-Type':content}),timeout=90) as r: result=json.load(r)
    except urllib.error.HTTPError as e:
        try: detail=json.load(e).get('description','HTTP error')
        except Exception: detail='HTTP error'
        raise RuntimeError(f'{e.code}: {detail}') from None
    except Exception: raise RuntimeError('Сетевая ошибка: результат неизвестен. Проверьте чат перед повтором.') from None
    if not result.get('ok'): raise RuntimeError(result.get('description','Ошибка Telegram'))
    return result['result']

def send(token, chat, text, path):
    fields={'chat_id':chat}
    if not path: return call(token,'sendMessage',{**fields,'text':text})
    path=Path(path)
    if text: fields['caption']=text
    ext=path.suffix.lower()
    method,key=('sendPhoto','photo') if ext in ('.jpg','.jpeg','.png') else ('sendVideo','video') if ext=='.mp4' else ('sendDocument','document')
    return call(token,method,fields,(key,path))
