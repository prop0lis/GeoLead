import json, os, datetime, uuid
from pathlib import Path

def read(path, default):
    try: return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError): return default

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    os.replace(tmp,path)

class Workspace:
    def __init__(self, root):
        self.root=Path(root)/'workspace'
    def draft(self): return read(self.root/'draft.json',{})
    def settings(self): return read(self.root/'settings.json',{})
    def save(self,draft,settings):
        write(self.root/'draft.json',draft); write(self.root/'settings.json',settings)
    def archive(self,draft):
        entry={'id':uuid.uuid4().hex,'time':datetime.datetime.now().isoformat(timespec='seconds'),'draft':draft}
        write(self.root/'clients'/(entry['id']+'.json'),entry)
        return entry
    def history(self):
        rows=[read(p,{}) for p in (self.root/'clients').glob('*.json')]
        return sorted([r for r in rows if isinstance(r,dict) and 'draft' in r],key=lambda r:r.get('time',''),reverse=True)
