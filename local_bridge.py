import json, secrets, queue, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

def start():
    from pathlib import Path
    import sys
    path=(Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent)/'bridge_code.txt'
    if path.exists():
        token=path.read_text(encoding='ascii').strip()
    else:
        token=secrets.token_urlsafe(24)
        path.write_text(token,encoding='ascii')
    if len(token)<24 or not token.isascii(): raise OSError('Invalid pairing code')
    inbox=queue.Queue(maxsize=10)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def extension_origin(self):
            origin=self.headers.get('Origin','')
            return origin if re.fullmatch(r'moz-extension://[0-9a-fA-F-]{36}',origin) else None
        def cors(self):
            origin=self.extension_origin()
            if origin:
                self.send_header('Access-Control-Allow-Origin',origin)
                self.send_header('Vary','Origin')
        def do_OPTIONS(self):
            if self.path!='/report' or not self.extension_origin():
                return self.reply(403,{'error':'Origin not allowed'})
            if self.headers.get('Access-Control-Request-Method','')!='POST':
                return self.reply(405,{'error':'Method not allowed'})
            self.send_response(204); self.cors()
            self.send_header('Access-Control-Allow-Methods','POST')
            self.send_header('Access-Control-Allow-Headers','Content-Type, X-GeoLead-Code')
            if self.headers.get('Access-Control-Request-Private-Network')=='true':
                self.send_header('Access-Control-Allow-Private-Network','true')
            self.send_header('Content-Length','0'); self.end_headers()
        def do_GET(self):
            if self.path in ('/health','/report'):
                return self.reply(200,{'ok':True,'service':'GeoLead Bridge','version':'0.6.10'})
            return self.reply(404,{'error':'Unknown path'})
        def reply(self,status,data):
            body=json.dumps(data,ensure_ascii=False).encode()
            self.send_response(status); self.cors(); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
        def do_POST(self):
            if self.path!='/report': return self.reply(404,{'error':'Unknown path'})
            if self.headers.get('Origin') and not self.extension_origin(): return self.reply(403,{'error':'Origin not allowed'})
            if not secrets.compare_digest(self.headers.get('X-GeoLead-Code','').encode(),token.encode()): return self.reply(403,{'error':'Неверный код подключения'})
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=262144: raise ValueError('Размер отчёта недопустим')
                d=json.loads(self.rfile.read(n))
                if not isinstance(d,dict) or not isinstance(d.get('name'),str) or not d['name'].strip(): raise ValueError('Нет названия компании')
                for key in ('fails','passes'):
                    if not isinstance(d.get(key,[]),list) or any(not isinstance(i,dict) for i in d.get(key,[])): raise ValueError('Некорректный список недостатков')
                inbox.put_nowait(d)
            except Exception as e: return self.reply(400,{'error':str(e) or 'Очередь заполнена'})
            self.reply(200,{'ok':True})
    server=ThreadingHTTPServer(('127.0.0.1',18765),Handler)
    Thread(target=server.serve_forever,daemon=True).start()
    return token,inbox,server
