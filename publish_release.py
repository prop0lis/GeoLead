import hashlib,sys
from pathlib import Path
from updater import version
p=Path(sys.argv[1]); v=sys.argv[2]; version(v)
if p.name != 'GeoLead_'+v+'.zip': raise ValueError('Неверное имя архива')
Path(str(p)+'.sha256').write_text(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n',encoding='ascii')
